"""Confirmação do dev pelo Windows Hello (PIN, digital ou rosto), para quem não tem o chat do Claude Code.

  from hello import confirma
  confirma("texto que a janela mostra", prazo)  ->  CONFIRMADO, CANCELADO, INDISPONIVEL, SEM_RESPOSTA ou ERRO
Abre a janela "Segurança do Windows" pela API UserConsentVerifier, chamada pelo PowerShell que vem com o
Windows: sem terminal e sem nada a instalar. Só CONFIRMADO vale; qualquer outra resposta, saída estranha ou
falha é recusa. Fora do Windows não há confirmação: INDISPONIVEL.
Não lê variável, opção nem arquivo: nada além da resposta do Windows muda o resultado (docs/decisions/0013).
"""

import base64
import os
import re
import subprocess

CONFIRMADO, CANCELADO, INDISPONIVEL, SEM_RESPOSTA, ERRO = "confirmado", "cancelado", "indisponível", "sem resposta", "erro"
PRAZO = 120  # segundos que a janela espera o dev
FOLGA = 30  # segundos a mais para o PowerShell abrir e fechar
TEXTO = 400  # caracteres da mensagem; a maior não é cortada, é recusada

# o texto (em base64) e o prazo chegam pela entrada padrão, uma linha cada: nada do pedido entra no código do script
SCRIPT = r"""
$ErrorActionPreference = 'Stop'
try {
    $texto = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadLine()))
    $prazo = [int][Console]::In.ReadLine()
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    [void][Windows.Security.Credentials.UI.UserConsentVerifier, Windows.Security.Credentials.UI, ContentType = WindowsRuntime]
    $metodo = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 2 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' -and
        $_.GetParameters()[1].ParameterType.Name -eq 'CancellationToken'
    } | Select-Object -First 1
    $fonte = New-Object System.Threading.CancellationTokenSource
    function Espera($operacao, $tipo, $ms) {
        $tarefa = $metodo.MakeGenericMethod($tipo).Invoke($null, @($operacao, $fonte.Token))
        if ($tarefa.Wait($ms)) { return [string]$tarefa.Result }
        $fonte.Cancel()  # fecha a janela que ficou aberta
        try { [void]$tarefa.Wait(5000) } catch {}
        return 'SemResposta'
    }
    $pode = Espera ([Windows.Security.Credentials.UI.UserConsentVerifier]::CheckAvailabilityAsync()) ([Windows.Security.Credentials.UI.UserConsentVerifierAvailability]) 15000
    Write-Output "gateflow-hello disponibilidade=$pode"
    if ($pode -eq 'Available') {
        $r = Espera ([Windows.Security.Credentials.UI.UserConsentVerifier]::RequestVerificationAsync($texto)) ([Windows.Security.Credentials.UI.UserConsentVerificationResult]) ($prazo * 1000)
        Write-Output "gateflow-hello resultado=$r"
    }
} catch {
    Write-Output 'gateflow-hello erro'
}
"""


def no_windows():
    return os.name == "nt"


def powershell():
    """O PowerShell da pasta do sistema, pelo próprio Windows: o do PATH ou de uma variável poderia ser outro."""
    import ctypes

    pasta = ctypes.create_unicode_buffer(260)
    if not ctypes.windll.kernel32.GetSystemDirectoryW(pasta, 260):
        raise OSError("sem a pasta do sistema")
    return os.path.join(pasta.value, "WindowsPowerShell", "v1.0", "powershell.exe")


def le(saida):
    """O resultado que a saída do script diz; fora do formato exato, ERRO."""
    linhas = [linha.strip() for linha in saida.splitlines() if linha.strip()]
    if not linhas or any(not linha.startswith("gateflow-hello ") for linha in linhas):
        return ERRO
    achado = re.fullmatch(r"gateflow-hello disponibilidade=(\w+)", linhas[0])
    if not achado:
        return ERRO
    if achado[1] != "Available":
        return SEM_RESPOSTA if achado[1] == "SemResposta" else INDISPONIVEL
    if len(linhas) != 2:
        return ERRO
    return {"gateflow-hello resultado=Verified": CONFIRMADO, "gateflow-hello resultado=Canceled": CANCELADO,
            "gateflow-hello resultado=SemResposta": SEM_RESPOSTA}.get(linhas[1], ERRO)


def confirma(mensagem, prazo=PRAZO):
    """Pede a confirmação ao dev e espera até `prazo` segundos. Só CONFIRMADO libera."""
    if not no_windows():
        return INDISPONIVEL
    texto = " ".join(mensagem.split())
    if not texto or len(texto) > TEXTO:  # cortada, a janela esconderia parte do que o dev confirma
        return ERRO
    codigo = base64.b64encode(SCRIPT.encode("utf-16-le")).decode("ascii")
    try:
        r = subprocess.run(
            [powershell(), "-NoLogo", "-NoProfile", "-NonInteractive", "-EncodedCommand", codigo],
            input=base64.b64encode(texto.encode("utf-8")) + f"\n{int(prazo)}\n".encode("ascii"), capture_output=True, timeout=prazo + FOLGA,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        return SEM_RESPOSTA
    except (OSError, ValueError):
        return ERRO
    if r.returncode:
        return ERRO
    return le(r.stdout.decode("utf-8", "replace"))
