"""Gerenciador da fila: abre as tarefas conforme liberam, mostra cada parada e cada pendência uma vez e limpa o
que foi entregue. Não chama modelo para decidir nada.

  python gerente.py                                estado da fila gravada (sem fila, os epics), com o quadro
  python gerente.py previa <n>... [--limit K]     o que começa e o que espera; não grava nem abre nada
  python gerente.py inicia <n>... [--limit K] [--budget USD] [--model M] [--effort E] [--plugin PASTA]
                                                   grava o escopo, abre o que está pronto e volta
  python gerente.py acompanha                      espera enquanto algo pode mudar sem o dev; sai com novidade
                                                   (parada, entrega, pendência ou tarefa que mudou de estado
                                                   ou, depois de dois minutos, de etapa)
  python gerente.py responde <n> "texto" | -       a resposta do dev vai para a sessão da tarefa
  python gerente.py mensagem <n> "texto" | -       a mensagem do dev para a tarefa, de um programa (o painel): com a
                                                   tarefa parada, retoma a sessão, mesmo a que o dev assumiu, se
                                                   ela não estiver aberta em outro lugar; rodando, fica guardada e
                                                   é entregue quando o turno acaba, uma por turno, na ordem
  python gerente.py abrir <n> [--budget USD]         o "pode abrir": o portão pergunta ao dev e a sessão faz push e PR
  python gerente.py abrir-hello <n> [--budget USD]   o "pode abrir" de um programa (o painel), sem o chat: confere os
                                                   bloqueios do `abrir` e só libera com a confirmação do dev no
                                                   Windows Hello, que diz a tarefa e a branch (decisão 0013);
                                                   fora do Windows, recusa
  python gerente.py sessao <n> [--para]            a tarefa passa a ser do dev; mostra como abrir a sessão
                                                   (`--para` interrompe o turno que estiver rodando)
  python gerente.py limpa <n>                      tenta de novo apagar o worktree da tarefa entregue
  python gerente.py inclui <n>...                  o sim do dev para a tarefa nova ou o bloqueio de fora
  python gerente.py libera <n>                     solta a tarefa em andamento sem PR, para abrir de novo
  python gerente.py encerra                        fecha a fila entregue; as pendências continuam registradas
  python gerente.py situacao --json                a situação de todas as filas, para o painel (docs/situacao.md):
                                                   só lê o que está gravado, sem GitHub, sem modelo e sem alterar
  python gerente.py conversa <n> --json            as mensagens do dev, as respostas da tarefa e as mensagens que
                                                   esperam entrega (docs/conversa.md); só lê, como o `situacao`
Aceita --base e --queue <nome>. O projeto tem quantas filas o dev quiser, cada uma com escopo, estado,
acompanhamento, título e resumo próprios: o `inicia` sem `--queue` cria uma fila nova (o nome é o menor número
livre) e com `--queue <nome>` grava o escopo daquela. Sem `--queue`, o comando com número de tarefa vai para a fila
que a abriu e os outros para a única fila com escopo; com mais de uma, o programa sem subcomando as lista e os
demais pedem o nome. A tarefa pedida em duas filas é aberta só pela mais antiga, e o limite é de cada fila.
Cada turno é um `claude -p` em worktree próprio (docs/decisions/0008). O estado fica em
<pasta comum do git>/yuni/filas/<nome>/gerente.json, ao lado do registro de `fila.py`. O quadro (uma linha por tarefa
rodando, com o estado, a etapa e o próximo passo) sai do cabeçalho do plano da tarefa, lido do arquivo durante o
turno. A etapa é de lista fixa (etapa.py) e fica em `etapa`, com as `puladas`, no estado de cada tarefa. Os
`passos` de cada etapa e o `relato` da parada, que a tarefa grava pelo etapa.py, ficam lá também, para o painel:
os passos são lidos durante o turno, sem acordar o chat, e o relato só vale se for do turno que acabou. Toda
saída termina com o bloco `lista:` (uma linha por tarefa, para a lista de tarefas do app), o resumo fixo
(quantas faltam, o que roda, o que está com o dev, o que espera) e a linha `título:`; quando a fila termina,
diz o que foi entregue.
O que cada comando lê do GitHub (título, entrega, PR, espera e se a fila pode encerrar) fica em `leitura.json`,
na pasta da fila: é dele que o `situacao` tira esses dados.
Código de saída 1: pedido recusado. 2: não deu para ler.
"""

import argparse
import contextlib
import datetime
import filecmp
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import unicodedata
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fila import (  # noqa: E402
    BASES,
    Fila,
    Registro,
    ativas,
    corta,
    encerra,
    git,
    grava_json,
    le_json,
    livre,
    nome_de_fila,
    nomes,
    pasta_das_filas,
    numero,
    numeros,
    positivo,
    travado,
)
import hello  # noqa: E402
from etapa import etapa_de, passos_de, puladas_de  # noqa: E402
from portao import PRAZO as PRAZO_DO_PORTAO  # noqa: E402
from portao import confere, marca_do_abrir  # noqa: E402
from dados import pasta_do_git  # noqa: E402
from retomada import branch_do, le, vivo  # noqa: E402

TETO = 15.0  # US$ por tarefa
TETO_DA_CONFERENCIA = 1.0  # US$
PRAZO_DA_CONFERENCIA = 600  # segundos
SEM_SALDO = 0.01
PASSO = 5  # segundos entre duas olhadas nos processos
INTERVALO = 120  # segundos entre duas leituras do GitHub
RESERVA_NOVA = 600  # segundos em que a pasta vazia ainda é a reserva de um `inicia`
FALHAS_SEGUIDAS = 3
SEM_PROCESSO = 60  # segundos para o turno recém-gravado ganhar um processo
RELATORIO = 1500  # caracteres do relatório do turno que o chat da fila mostra
# títulos do modelo de `references/parada-da-fila.md`, na ordem, e os caracteres que o chat mostra de cada bloco
BLOCOS = (("Pediu", 300), ("Entregou", 300), ("Etapas", None), ("Evidência", 300), ("Você decide", 600))
# linhas do bloco "Etapas", só no "pode abrir": o programa imprime as quatro, com ou sem elas no relatório
ETAPAS_DO_RELATORIO = ("Testes", "Verificação", "Revisão local", "Evidência")
RESULTADO = 100  # caracteres do resultado de cada etapa
# marcador de lista, nome (com ou sem parêntese) e o resultado depois de dois-pontos ou travessão
LINHA_DE_ETAPA = re.compile(r"\s*(?:(?:[-*+]|\d+[.)])\s+)?([^:(–—]+?)\s*(?:\([^)]*\))?[*_\s]*(?::|\s[-–—]\s)(.*)")
TITULO_DE_BLOCO = re.compile(r"\s*(#{1,6})\s+[*_]*(.*?)[\s:*_#?.]*")
ETAPA = 80  # caracteres do próximo passo que o quadro mostra
ETAPA_ACORDA = 120  # segundos de acompanhamento antes de a troca só de etapa acordar o chat da fila
NO_TITULO = 30  # caracteres da etapa de cada tarefa no título da sessão da fila
TITULO = 200  # caracteres do título inteiro
SIMBOLO_DO_ESTADO = re.compile(r"^[\W_]+")  # o emoji que abre o estado do plano
# vai no pedido que o programa monta: é o que separa a tarefa da fila da que o dev abre
VERSAO_DA_SITUACAO = 1  # do formato de `situacao --json` (docs/situacao.md)
VERSAO_DA_CONVERSA = 1  # do formato de `conversa --json` (docs/conversa.md)
ESTADOS = ("rodando", "esperando", "perguntou", "liberar", "parou", "pr_aberta", "sua", "entregue")
MERGE_DO_DEV = "PR aberta; o merge é seu"
FALA = 300  # caracteres da última fala da tarefa
FIM_DA_SAIDA = 65536  # bytes do fim da saída do turno em que a última fala é procurada
TENTATIVAS = 5  # leituras de um arquivo que outro comando pode estar trocando

MODO_FILA = ('Modo fila: ninguém acompanha esta sessão. Não pergunte "implemento?" e pare só pelo que "Paradas" '
             "(`references/rules.md`) manda no modo fila.")


def proibidos(*comandos):
    return [f"{shell}({comando}:*)" for shell in ("Bash", "PowerShell") for comando in comandos]


PROIBIDO_NA_CONFERENCIA = proibidos("git push", "gh pr merge")
PROIBIDO_NO_ENVIO = proibidos("gh pr merge")  # o "pode abrir" libera o push e a PR; o merge é do dev
# a mensagem não libera envio, nem com o portão desligado: quem libera é o `abrir`
PROIBIDO_NA_MENSAGEM = proibidos("git push", "gh pr create", "gh pr merge")
# ignorado pelo git que se refaz sozinho: não segura o worktree
REFAZ = {"__pycache__", "node_modules", ".pytest_cache", ".ruff_cache", ".mypy_cache", ".cache"}
# com `--plugin`, o instalado de mesmo nome sai de cena: sem isto é ele que a sessão carrega
TROCA_DE_PLUGIN = json.dumps({"enabledPlugins": {"yuni@yuni": False, "gateflow@gateflow": False, "yuni@inline": True}})
# configuração do usuário, que a sessão aberta de dentro do Claude Code mantém
DO_USUARIO = {"CLAUDE_CONFIG_DIR", "CLAUDE_CODE_GIT_BASH_PATH", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX",
              "CLAUDE_CODE_USE_FOUNDRY"}


def agora():
    return time.time()


def dinheiro(valor):
    return f"US$ {valor:.2f}".replace(".", ",")


def valor_em_dolar(texto):
    valor = float(texto.replace(",", "."))
    if not valor > 0:
        raise argparse.ArgumentTypeError("o teto é maior que zero")
    return valor


def tenta(*cmd, prazo=600):
    """(deu certo, o que o programa disse) — falhar aqui não derruba o acompanhamento."""
    try:
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", *cmd], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=prazo)
    except (OSError, subprocess.TimeoutExpired) as erro:
        return False, str(erro)
    return r.returncode == 0, (r.stderr.strip() or r.stdout.strip())


# processos

def claude_do_usuario():
    """Onde o instalador do Claude Code põe o executável; a pasta pode não estar no PATH."""
    return Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude")


def executavel():
    exe = os.environ.get("CLAUDE_CODE_EXECPATH") or shutil.which("claude")
    if not exe:
        local = claude_do_usuario()
        if not local.is_file():
            encerra(2, f"não achei o `claude`: procurei em CLAUDE_CODE_EXECPATH, no PATH e em {local}")
        exe = str(local)
    if exe.lower().endswith((".cmd", ".bat")):
        # o `cmd.exe` reinterpreta os argumentos de um .cmd
        encerra(2, f"o `claude` achado é um script ({exe}); aponte CLAUDE_CODE_EXECPATH para o executável")
    return exe


def chamada_do_claude():
    """Como o dev chama o `claude` no PowerShell; no app ele pode não estar no PATH."""
    if shutil.which("claude"):
        return "claude"
    local = claude_do_usuario()
    exe = os.environ.get("CLAUDE_CODE_EXECPATH") or (str(local) if local.is_file() else "")
    return f'& "{exe}"' if exe else "claude"


def ambiente():
    """De dentro do Claude Code, a sessão nova não herda as variáveis da sessão que chamou. No terminal, a chave e o
    endereço da API são do usuário e passam; no app, é o app que os põe. A liberação de envio nunca é herdada."""
    herdado = {k: v for k, v in os.environ.items() if k.upper() not in ("YUNI_SEND", "GATEFLOW_ENVIO")}
    if not os.environ.get("CLAUDECODE"):
        return herdado
    no_terminal = os.environ.get("CLAUDE_CODE_ENTRYPOINT") == "cli"

    def fica(nome):
        if nome in DO_USUARIO or not nome.startswith(("CLAUDE", "ANTHROPIC")):
            return True
        return no_terminal and (nome.startswith("ANTHROPIC") or nome == "CLAUDE_CODE_OAUTH_TOKEN")

    return {k: v for k, v in herdado.items() if fica(k.upper())}


def solta():
    """O processo continua depois que este programa termina."""
    if os.name == "nt":
        # sem janela, e não "destacado": os programas que a sessão rodar herdam o console escondido
        return {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def nascimento(pid):
    """Quando o processo começou, ou None: separa o processo do número, que o sistema reaproveita."""
    if os.name != "nt":
        try:
            r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return r.stdout.strip() or None
    import ctypes
    from ctypes import wintypes

    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = wintypes.HANDLE
    processo = wintypes.HANDLE(k.OpenProcess(0x1000, False, pid))  # consulta limitada
    if not processo:
        return None
    tempos = [wintypes.FILETIME() for _ in range(4)]
    leu = k.GetProcessTimes(processo, *(ctypes.byref(t) for t in tempos))
    k.CloseHandle(processo)
    return f"{tempos[0].dwHighDateTime}:{tempos[0].dwLowDateTime}" if leu else None


def mata(pid):
    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True, timeout=60)
        else:
            os.killpg(pid, signal.SIGKILL)


def dentro(pasta, raiz):
    pasta, raiz = Path(pasta).resolve(), Path(raiz).resolve()
    return pasta == raiz or raiz in pasta.parents


def sessao_aberta(sessao=None, pasta=None):
    """Há sessão viva do Claude Code com esse id, ou nessa pasta?"""
    raiz = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    for registro in (raiz / "sessions").glob("*.json"):
        try:
            s = json.loads(registro.read_text(encoding="utf-8"))
            igual = (sessao and s.get("sessionId") == sessao) or (pasta and dentro(s["cwd"], pasta))
            if igual and vivo(int(s["pid"])):
                return True
        except Exception:  # formato de terceiro: o que não der para ler fica de fora
            continue
    return False


def limpa(texto, limite=None, resto=""):
    """Sem linha vazia nem caractere que não se imprime; acima do `limite`, cortado (o `corta` juntaria as linhas)."""
    limpo = "\n".join(filter(None, (corta(linha, len(linha)) for linha in texto.splitlines())))
    return limpo if not limite or len(limpo) <= limite else limpo[:limite - 1] + "…" + resto


def sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold()) if not unicodedata.combining(c))


def blocos(texto, com_etapas=False):
    """{título: texto} dos blocos do modelo que o relatório traz, com conteúdo; o resto dele fica de fora.
    "Etapas" só é bloco com `com_etapas`, e não como subtítulo."""
    nomes = {sem_acento(titulo): titulo for titulo, _ in BLOCOS if com_etapas or titulo != "Etapas"}
    achados, atual, nivel, cerca = {}, None, 0, False
    for linha in texto.splitlines():
        if linha.lstrip().startswith("```"):
            cerca = not cerca
        titulo = None if cerca else TITULO_DE_BLOCO.fullmatch(linha)
        nome = nomes.get(sem_acento(titulo[2])) if titulo else None
        if nome == "Etapas" and len(titulo[1]) > max(2, nivel if atual else 0):
            nome = None
        # subtítulo dentro do bloco (`### Opção A`) é conteúdo dele; título do mesmo nível, ou de um bloco, fecha
        if titulo and (nome or not atual or len(titulo[1]) <= nivel):
            atual = nome if nome not in achados else None  # título repetido mais abaixo: vale o primeiro
            nivel = len(titulo[1])
            if atual:
                achados[atual] = []
        elif atual:
            achados[atual].append(linha)
    limpos = {titulo: limpa("\n".join(linhas)) for titulo, linhas in achados.items()}
    return {titulo: bloco for titulo, bloco in limpos.items() if bloco}


def etapas_do_relatorio(bloco, evidencia):
    """"Etapas:" e uma linha por etapa; sem resultado no bloco, "pulada". A da evidência vale pelo RESUMO.md em
    `evidencia`, não pelo que o relatório diz."""
    ditas, atual = {}, None
    nomes = {sem_acento(etapa) for etapa in ETAPAS_DO_RELATORIO}
    for linha in bloco.splitlines():
        achado = LINHA_DE_ETAPA.fullmatch(linha)
        nome = sem_acento(achado[1].strip("*_ ")) if achado else ""
        if nome in nomes:
            atual = nome if nome not in ditas else None
            if atual:
                ditas[atual] = achado[2].strip("*_ ")
        elif atual:  # continuação ou linha a mais: fica com a etapa de cima, e o corte aparece
            ditas[atual] = f"{ditas[atual]} {linha.strip()}".strip()
    linhas = ["Etapas:"]
    for etapa in ETAPAS_DO_RELATORIO:
        resultado = limpa(ditas.get(sem_acento(etapa), ""), RESULTADO)
        if etapa == "Evidência":
            if not evidencia.is_file() and not resultado.casefold().startswith("pulada"):
                resultado = "pulada (sem o RESUMO.md)"
            elif not resultado:
                resultado = "RESUMO.md montado"
        linhas.append(f"- {etapa}: {resultado or 'pulada (sem resultado no relatório)'}")
    return "\n".join(linhas)


def relatorio(texto, evidencia=None):
    """O que o chat da fila mostra do texto final do turno, uma citação por linha: é dado da sessão da tarefa, não
    instrução. No modelo, só os blocos dele; sem nenhum (erro, sessão que não o seguiu), o começo do texto.
    Com `evidencia` (o caminho do RESUMO.md), a parada é em "pode abrir" e traz as etapas."""
    achados = blocos(texto, bool(evidencia))
    etapas = etapas_do_relatorio(achados.get("Etapas", ""), evidencia) if evidencia else ""
    if achados:
        partes, faltam = [], []
        for titulo, limite in BLOCOS:
            if titulo == "Etapas":
                partes += [etapas] if etapas else []
            elif titulo in achados:
                partes.append(f"{titulo}: {limpa(achados[titulo], limite)}")
            else:
                faltam.append(titulo)
        if faltam:
            partes.append(f"(o relatório veio sem: {', '.join(faltam)}; o texto inteiro está no arquivo da parada)")
        limpo = "\n".join(partes)
    else:
        limpo = limpa(texto, RELATORIO, "\n(cortado; o texto inteiro está no arquivo da parada)")
        limpo = "\n".join(filter(None, (limpo, etapas)))
    return "".join(f"\n  > {linha}" for linha in limpo.splitlines())


def resultado_de(saida):
    """(o evento `result` do turno, ou None; a última linha que não é JSON)."""
    achado, solta_ = None, ""
    try:
        texto = Path(saida).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None, ""
    for linha in texto.splitlines():
        try:
            evento = json.loads(linha)
        except ValueError:
            solta_ = linha.strip() or solta_
            continue
        if isinstance(evento, dict) and evento.get("type") == "result":
            achado = evento
    return achado, solta_


class Estado:
    """O que o gerenciador lembra entre um chamado e outro."""

    def __init__(self, pasta):
        self.arquivo = pasta / "gerente.json"
        self.dados = {}
        self.le()

    def le(self):
        lido = {"opcoes": {}, "tarefas": {}, "pendencias": {}, "vistos": [], "falhas": {}, "espera": None}
        if self.arquivo.exists():
            try:
                salvo = json.loads(self.arquivo.read_text(encoding="utf-8"))
                if any(not isinstance(salvo[c], type(v)) for c, v in lido.items() if v is not None):
                    raise ValueError
            except (OSError, ValueError, KeyError, TypeError):
                encerra(2, f"estado do gerenciador ilegível: {self.arquivo} (conserte ou apague o arquivo)")
            lido = salvo
        self.dados.clear()
        self.dados.update(lido)

    @contextlib.contextmanager
    def trava(self):
        with travado(self.arquivo):
            self.le()
            yield self.dados
            grava_json(self.arquivo, self.dados)


class Gerente:
    def __init__(self, base=None, nome=None, raiz=None):
        self.registro = Registro(nome, raiz)
        self.nome = self.registro.nome
        self.comum = self.registro.raiz.parents[1]
        lista = git("worktree", "list", "--porcelain")
        if not lista:
            encerra(2, "não consegui listar os worktrees")
        self.principal = Path(lista.splitlines()[0].removeprefix("worktree "))
        self.estado = Estado(self.registro.pasta)
        self.base = base
        self.fila = None
        self.novidade = False
        self.recentes = set()
        self.falhou = set()
        self.processos = {}

    @property
    def tarefas(self):
        return self.estado.dados["tarefas"]

    def le_github(self, base=None):
        self.registro.le()
        self.fila = Fila(base or self.base or self.registro.dados["base"], self.registro)
        return self.fila

    def avisa(self, chave, linha, acorda=True):
        """Cada acontecimento é mostrado uma vez; o que `acorda` faz o acompanhamento voltar ao dev."""
        with self.estado.trava() as d:
            if chave in d["vistos"]:
                return
            d["vistos"].append(chave)
        self.recentes.add(chave)
        self.novidade = self.novidade or acorda
        print(linha, flush=True)

    def ignora(self):
        """Os worktrees e o `temp/` não entram no git do projeto."""
        faltam = [padrao for padrao, amostra in ((".claude/worktrees/", ".claude/worktrees/x/y"), ("/temp/", "temp/x"))
                  if git("-C", str(self.principal), "check-ignore", "-q", "--no-index", amostra) is None]
        if not faltam:
            return
        arquivo = Path(git("rev-parse", "--path-format=absolute", "--git-path", "info/exclude"))
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        antes = arquivo.read_text(encoding="utf-8") if arquivo.exists() else ""
        separa = "" if not antes or antes.endswith("\n") else "\n"
        arquivo.write_text(antes + separa + "".join(f"{p}\n" for p in faltam), encoding="utf-8")

    def guarda(self, nome, arquivo, texto):
        """Grava em temp/fila/ da pasta principal o texto que o chat não precisa ler."""
        destino = self.principal / "temp" / "fila" / nome / arquivo
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8")
        return destino

    # turnos

    def rodando(self, item):
        """O último turno da tarefa ou da conferência ainda não foi colhido."""
        return bool(item["turnos"]) and "fim" not in item["turnos"][-1]

    def inicia_turno(self, nome, item, pedido, teto, retoma=False, extra=(), de="programa", enviada=None):
        """Chamado com a trava do estado. Devolve o erro, ou None quando o processo abriu. `de` diz quem escreveu
        o pedido (o programa ou o dev) e `enviada`, quando a mensagem que esperou o turno anterior foi enviada."""
        k = len(item["turnos"]) + 1
        pasta_dos_turnos = pasta_do_git(self.comum) / "turnos"
        pasta_dos_turnos.mkdir(parents=True, exist_ok=True)
        entrada = pasta_dos_turnos / f"{nome}-{item['sessao'][:8]}-{k}.pedido"
        saida = entrada.with_suffix(".jsonl")
        opcoes = self.estado.dados["opcoes"]
        cmd = [executavel(), "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "auto",
               "--max-budget-usd", f"{teto:.2f}", "--resume" if retoma else "--session-id", item["sessao"]]
        for chave, flag in (("modelo", "--model"), ("esforco", "--effort"), ("plugin", "--plugin-dir")):
            if opcoes.get(chave):
                cmd += [flag, opcoes[chave]]
        if opcoes.get("plugin"):
            cmd += ["--settings", TROCA_DE_PLUGIN]
        env = ambiente()
        if item.get("envio"):  # só a tarefa que o dev liberou, e só para a branch dela
            env["YUNI_SEND"] = f"{nome}:{item['envio']}:{item['destino']}"
            extra = (*extra, *PROIBIDO_NO_ENVIO)
        if extra:
            cmd += ["--disallowedTools", *extra]
        try:
            entrada.write_text(pedido, encoding="utf-8", newline="\n")
            # o pedido vai pela entrada padrão: sem aspas a escapar nem limite de linha de comando
            with entrada.open("rb") as le_, saida.open("wb") as grava:
                processo = subprocess.Popen(cmd, cwd=item["pasta"], env=env, stdin=le_, stdout=grava,
                                            stderr=subprocess.STDOUT, **solta())
        except OSError as erro:
            return str(erro)
        self.processos[processo.pid] = processo
        item.pop("estado", None)  # o que o turno anterior deixou no plano não é mudança deste
        item.pop("passo", None)  # a etapa fica: a tarefa parada continua na etapa em que parou
        item.pop("relato", None)  # o relato é da parada que a resposta acabou de encerrar
        item["turnos"].append({"k": k, "pid": processo.pid, "nasceu": nascimento(processo.pid), "saida": str(saida),
                               "inicio": agora(), "de": de, **({"enviada": enviada} if enviada else {})})
        item.pop("parada", None)
        return None

    def terminou(self, item):
        turno = item["turnos"][-1]
        meu = self.processos.get(turno["pid"])
        if meu is not None:
            meu.poll()  # fora do Windows, o filho não colhido continua parecendo vivo
        if not vivo(turno["pid"]):
            return True
        # o número pode ter passado a outro processo, que não é o turno nem pode ser parado
        return turno.get("nasceu") is not None and nascimento(turno["pid"]) not in (None, turno["nasceu"])

    def gasto(self, item):
        """O `total_cost_usd` é acumulado por sessão: vale o maior já lido."""
        return max((t.get("custo") or 0 for t in item["turnos"]), default=0)

    def teto(self, tarefa):
        return tarefa.get("teto") or self.estado.dados["opcoes"].get("teto") or TETO

    def colhe(self):
        """Lê os turnos que acabaram. Devolve se algum acabou."""
        self.estado.le()
        algum = False
        for n, tarefa in list(self.tarefas.items()):
            if self.rodando(tarefa) and self.terminou(tarefa):
                self.colhe_tarefa(n)
                algum = True
            # com a reserva recente, outro comando ainda pode estar abrindo o processo
            elif not tarefa["turnos"] and agora() - tarefa.get("reservada", 0) > SEM_PROCESSO:
                self.avisa(f"sem-processo:{n}:{tarefa['sessao']}",
                           f"#{n} · a sessão foi reservada e não chegou a abrir; para abrir de novo: `libera {n}`")
        for chave, conferencia in list(self.estado.dados["pendencias"].items()):
            if not conferencia["turnos"] and agora() - conferencia.get("reservada", 0) > SEM_PROCESSO:
                self.desfaz_conferencia(chave, conferencia)  # interrompida antes de abrir o processo
            elif self.rodando(conferencia):
                inicio = conferencia["turnos"][-1]["inicio"]
                if self.terminou(conferencia):
                    self.colhe_conferencia(chave)
                    algum = True
                elif agora() - inicio > PRAZO_DA_CONFERENCIA:
                    mata(conferencia["turnos"][-1]["pid"])
                    self.colhe_conferencia(chave, f"passou de {PRAZO_DA_CONFERENCIA // 60} minutos e foi parada")
                    algum = True
        return algum

    def fecha_turno(self, item):
        """Marca o fim e devolve (o texto final, o erro ou None)."""
        turno = item["turnos"][-1]
        resultado, ultima = resultado_de(turno["saida"])
        turno["fim"] = agora()
        if resultado is None:
            return ultima, "turno interrompido, sem resultado"
        turno["custo"] = resultado.get("total_cost_usd") or 0
        texto = str(resultado.get("result") or "")
        tipo = resultado.get("subtype")
        if tipo == "error_max_budget_usd":
            return texto, "o teto de gasto acabou"
        if resultado.get("is_error") or tipo != "success":
            return texto, f"o turno terminou com erro ({tipo}): {corta(texto or ultima, 120)}"
        return texto, None

    def colhe_tarefa(self, n):
        with self.estado.trava() as d:
            tarefa = d["tarefas"].get(n)
            if not tarefa or not self.rodando(tarefa):
                return
            texto, erro = self.fecha_turno(tarefa)
            k = tarefa["turnos"][-1]["k"]
            plano = Path(tarefa["pasta"]) / "temp" / f"plano-{n}.md"
            try:
                campos = le(plano)[1]
            except OSError:
                campos, plano = {}, None
            parada = campos.get("Parada pendente", "").strip().strip("\"'“”").strip()
            if parada.casefold().startswith(("nenhum", "nada", "-", "—")):
                parada = ""
            estado = campos.get("Estado") or "sem estado"
            if plano:  # a última etapa do turno pode não ter sido vista pelo acompanhamento
                tarefa["etapa"], tarefa["puladas"] = self.etapa_do_plano(campos)
                tarefa["passos"], relato_da_tarefa = passos_de(plano) or (tarefa.get("passos", {}), None)
                # relato de um turno anterior não conta o que este fez
                if relato_da_tarefa and relato_da_tarefa.pop("quando") >= tarefa["turnos"][-1]["inicio"]:
                    tarefa["relato"] = relato_da_tarefa
            if erro:
                motivo = erro
            elif not plano:
                motivo = "terminou sem gravar o plano"
            elif parada:
                motivo = f'parou em "{parada}"'
            elif tarefa.get("envio"):
                motivo = f'terminou o turno depois do "pode abrir" (estado: {estado})'
            else:
                motivo = f"terminou sem parada pendente (estado: {estado})"
            # só a parada escrita assim: "decidir X antes do pode abrir" ainda espera a resposta do dev
            no_abrir = not erro and bool(re.fullmatch(r"pode abrir\W*", parada.casefold()))
            evidencia = Path(tarefa["pasta"]) / "temp" / "evidencia" / f"evidencia-{n}" / "RESUMO.md"
            relato = relatorio(texto, evidencia if no_abrir else None)
            tarefa["parada"] = {"motivo": motivo, "curto": parada if parada and not erro else motivo,
                                "abrir": no_abrir, "livre": bool(plano) and not erro and not parada,
                                "relato": relato if no_abrir else ""}
            # marca anterior a esta parada não é de uma pergunta sobre ela: o portão a grava até no pedido recusado
            marca_do_abrir(self.comum, n).unlink(missing_ok=True)
            gasto, teto = self.gasto(tarefa), self.teto(tarefa)
            corpo = "\n".join([f"# #{n} · turno {k}", f"- {motivo}", f"- Sessão: {tarefa['sessao']}",
                               f"- Pasta: {tarefa['pasta']}", f"- Plano: {plano or 'sem plano'}",
                               f"- Gasto: {dinheiro(gasto)} de {dinheiro(teto)}", "", texto, ""])
            arquivo = self.guarda(n, f"parada-{k}.md", corpo)
            sessao = tarefa["sessao"]
            responde_sozinha = bool(tarefa.get("mensagens"))  # a mensagem em espera já vai retomar a sessão
        if no_abrir:
            como = f'abrir a PR: `abrir {n}` · pedir mudança: `responde {n} "<o que mudar>"` · abrir a sessão: `sessao {n}`'
        else:
            como = f'responder: `responde {n} "<resposta>"` · abrir a sessão: `sessao {n}`'
        prova = f" · evidência {evidencia.as_posix()}" if evidencia.is_file() else ""
        self.avisa(f"parada:{n}:{sessao}:{k}",
                   f"#{n} {motivo} · {arquivo.as_posix()}{prova} · gasto {dinheiro(gasto)} de {dinheiro(teto)} · {como}"
                   f"{relato}", acorda=not responde_sozinha)

    # durante o turno

    @staticmethod
    def etapa_do_plano(campos):
        """(etapa, puladas) do cabeçalho, só com nome da lista fixa: plano antigo ou nome de fora, sem etapa."""
        return etapa_de(campos.get("Etapa", "")), puladas_de(campos.get("Etapas puladas", ""))

    def do_plano(self, n, tarefa):
        """(estado, andamento, etapa, puladas) que a tarefa gravou no cabeçalho do plano; sem plano, tudo vazio.
        O andamento é o que o quadro mostra: a etapa, as puladas e o próximo passo. É dado da sessão da tarefa,
        lido do arquivo: nem conversa, nem modelo."""
        try:
            campos = le(Path(tarefa["pasta"]) / "temp" / f"plano-{n}.md")[1]
        except OSError:
            return "", "", "", []
        etapa, puladas = self.etapa_do_plano(campos)
        pulou = f"(pulou: {', '.join(puladas)})" if puladas else ""
        # só o próximo passo é cortado: a etapa e as puladas, de lista fixa, saem inteiras
        passo = corta(campos.get("Próximo passo", ""), ETAPA)
        andamento = " · ".join(filter(None, (" ".join(filter(None, (etapa, pulou))), passo)))
        return corta(campos.get("Estado", ""), ETAPA), andamento, etapa, puladas

    @staticmethod
    def passos_do_plano(n, tarefa):
        """Os passos de cada etapa que a tarefa gravou ao lado do plano; arquivo ilegível, os que já estavam."""
        lido = passos_de(Path(tarefa.get("pasta") or "") / "temp" / f"plano-{n}.md")
        return lido[0] if lido else tarefa.get("passos", {})

    def no_quadro(self, n):
        tarefa = self.tarefas[str(n)]
        estado, etapa = self.do_plano(n, tarefa)[:2]
        minutos = int(agora() - tarefa["turnos"][-1]["inicio"]) // 60
        partes = (f"#{n}", estado or ("sem estado" if etapa else "sem plano ainda"), etapa, f"há {minutos} min",
                  f"parar e abrir a sessão: `sessao {n} --para`")
        return "  " + " · ".join(filter(None, partes))

    def etapas(self):
        """O estado e o andamento (etapa e próximo passo) que cada tarefa rodando gravou no plano; a etapa e as
        puladas, de lista fixa, ficam à parte no estado da tarefa, com os passos de cada etapa. Devolve (algum
        estado mudou, alguma etapa mudou); o primeiro que aparece não conta, porque cada volta do acompanhamento
        custa um turno do chat da fila, e passo que muda não conta nunca."""
        mudou = trocou = False
        for n, tarefa in list(self.tarefas.items()):
            if not self.rodando(tarefa):
                continue
            *agora_, etapa, puladas = self.do_plano(n, tarefa)
            passos = self.passos_do_plano(n, tarefa)
            antes = (tarefa.get("estado"), tarefa.get("passo"), tarefa.get("etapa"), tarefa.get("puladas"),
                     tarefa.get("passos", {}))
            if not agora_[0] or (*agora_, etapa, puladas, passos) == antes:
                continue
            with self.estado.trava() as d:
                atual = d["tarefas"].get(n)
                if not atual or atual["sessao"] != tarefa["sessao"]:
                    continue
                antes = atual.get("estado"), atual.get("passo")
                atual["estado"], atual["passo"] = agora_
                atual["etapa"], atual["puladas"], atual["passos"] = etapa, puladas, passos
            if antes[0] and antes[0] != agora_[0]:
                print(f"#{n} passou a {agora_[0]}", flush=True)
                mudou = True
            elif antes[0] and antes[1] and antes[1] != agora_[1]:  # sem etapa gravada, é a primeira que aparece
                print(f"#{n} · etapa: {agora_[1] or 'sem etapa'}", flush=True)
                trocou = True
        return mudou, trocou

    def comandos_de_abrir(self, tarefa):
        claude = chamada_do_claude()
        return (f"na pasta {Path(tarefa['pasta']).as_posix()}: `{claude} --resume {tarefa['sessao']}` "
                f"ou, no app, `{claude} --desktop --resume {tarefa['sessao']}`")

    # abrir tarefas

    def abre_prontas(self):
        while True:
            self.registro.le()
            prontas = [n for n in self.fila.classifica().prontas if n not in self.falhou]
            if not prontas:
                return
            self.abre(prontas[0])

    def abre(self, n):
        pasta = self.principal / ".claude" / "worktrees" / f"fila-{n}"
        if pasta.exists():
            self.nao_abriu(n, f"a pasta {pasta.as_posix()} já existe; confira o que há nela e apague-a com "
                              "`git worktree remove`")
            return
        pedido = f"{self.fila.pedido(n)}\n{MODO_FILA}"
        sessao = str(uuid.uuid4())
        # a reserva vem antes de tudo: interrompida daqui em diante, a fila não abre a tarefa outra vez
        try:
            with self.registro.trava():
                self.fila.abriu(n, sessao)
        except SystemExit:
            if not self.fila.de_outra(n):  # a outra fila que a reservou primeiro não é falha desta
                self.nao_abriu(n, "o registro da fila recusou")
            return
        with self.estado.trava() as d:
            d["tarefas"][str(n)] = {"sessao": sessao, "pasta": str(pasta), "dono": "programa", "turnos": [],
                                    "reservada": agora()}
        criada, erro = tenta("worktree", "add", "--quiet", "--detach", str(pasta), self.fila.ref)
        if criada:
            erro = self.recebe_anteriores(n, pasta)
        if criada and not erro:
            with self.estado.trava() as d:
                tarefa = d["tarefas"][str(n)]
                erro = self.inicia_turno(str(n), tarefa, pedido, self.teto(tarefa))
        if erro:
            self.desfaz(n, sessao, pasta if criada else None)
            self.nao_abriu(n, corta(erro, 200))
            return
        with self.estado.trava() as d:
            d["falhas"].pop(str(n), None)
        print(f"abri #{n} · sessão {sessao} · {self.fila.titulo(n)}", flush=True)

    def recebe_anteriores(self, n, pasta):
        """Merge, no worktree, da ponta de cada anterior em PR; conflito é parada. Devolve o erro, ou None."""
        for t, pr in self.fila.anteriores(n):
            oid = self.fila.garante(pr)
            if not oid:
                return f"não achei a ponta da PR #{pr['number']} de #{t}"
            certo, erro = tenta("-C", str(pasta), "merge", "--no-edit", "-m",
                                f"Merge da PR #{pr['number']} (#{t}) para #{n}", oid)
            if not certo:
                if not tenta("-C", str(pasta), "merge", "--abort")[0]:
                    tenta("worktree", "remove", "--force", str(pasta))  # pasta recém-criada: seguro apagar
                return f"conflito ao receber a PR #{pr['number']} de #{t}: {erro}"
        return None

    def nao_abriu(self, n, motivo):
        """O motivo fica gravado: todo resumo repete enquanto a tarefa não abrir."""
        self.falhou.add(n)
        with self.estado.trava() as d:
            d["falhas"][str(n)] = motivo
        self.avisa(f"abrir:{n}:{motivo}", f"não abri #{n}: {motivo}")

    def desfaz(self, n, sessao, pasta):
        """Só o que esta tentativa criou."""
        if pasta:
            tenta("worktree", "remove", str(pasta))
        with self.registro.trava():
            if self.registro.dados["abertas"].get(str(n)) == sessao:
                del self.registro.dados["abertas"][str(n)]
        with self.estado.trava() as d:
            if d["tarefas"].get(str(n), {}).get("sessao") == sessao:
                del d["tarefas"][str(n)]

    # depois do merge

    def entregas(self):
        self.estado.le()
        for n, tarefa in list(self.tarefas.items()):
            if tarefa.get("limpa") or not self.fila.entregue(int(n)) or self.rodando(tarefa):
                continue
            if not tarefa.get("entregue"):
                with self.estado.trava() as d:
                    d["tarefas"][n]["entregue"] = True
                    d["tarefas"][n].pop("parada", None)
                self.avisa(f"entregue:{n}:{tarefa['sessao']}",
                           f"#{n} entregue (merge confirmado) · {self.fila.entregas[int(n)][-1]['url']}", acorda=False)
            self.limpa(n)

    def copia(self, n, pasta):
        """Guarda o `temp/` do worktree (plano e evidência) na pasta principal. Devolve o erro, ou None."""
        origem = pasta / "temp"
        if not origem.is_dir():
            return None
        destino = self.principal / "temp" / "fila" / n / "temp"
        try:
            if destino.is_dir():  # o link já copiado impediria a cópia de novo
                for link in [p for p in destino.rglob("*") if p.is_symlink()]:
                    link.unlink()
            shutil.copytree(origem, destino, symlinks=True, dirs_exist_ok=True)
            for arquivo in origem.rglob("*"):
                if arquivo.is_file() and not arquivo.is_symlink() and not filecmp.cmp(
                        arquivo, destino / arquivo.relative_to(origem), shallow=False):
                    return f"a cópia de {arquivo.name} ficou diferente"
        except (OSError, shutil.Error) as erro:
            return corta(str(erro), 200)
        return None

    def worktrees(self):
        """{pasta: {"branch": ..., "locked": ...}} do `git worktree list`."""
        achados, atual = {}, None
        for linha in (git("worktree", "list", "--porcelain") or "").splitlines():
            chave, _, valor = linha.partition(" ")
            if chave == "worktree":
                atual = achados.setdefault(Path(valor).resolve(), {})
            elif atual is not None and chave:
                atual[chave] = valor
        return achados

    def levado(self, ref, n):
        """O que está em `ref` chegou à base ou foi na PR que entregou a tarefa?"""
        alvos = [self.fila.ref]
        for pr in self.fila.entregas.get(int(n), []):
            alvos += self.fila.pontas(pr["headRefName"])
        return any(git("merge-base", "--is-ancestor", ref, alvo) is not None for alvo in alvos)

    def impedimento(self, n, tarefa, pasta):
        """Por que o worktree da tarefa entregue fica; None quando pode sair."""
        info = self.worktrees().get(pasta.resolve())
        if info is None:
            return "a pasta não é um worktree deste repositório"
        if sessao_aberta(tarefa["sessao"], pasta):
            return f"há uma sessão aberta nela; feche-a e rode `limpa {n}`"
        if "locked" in info:
            return f'worktree travado ({info["locked"] or "sem motivo"}); destrave: git worktree unlock "{pasta}"'
        mudancas = git("-C", str(pasta), "status", "--porcelain", "--untracked-files=all")
        if mudancas is None:
            return "o `git status` falhou nela"
        if mudancas:
            linhas = mudancas.splitlines()
            return f"mudança sem commit em {len(linhas)} arquivo(s), como {linhas[0].split()[-1]}"
        if not self.levado(git("-C", str(pasta), "rev-parse", "HEAD") or "HEAD", n):
            return "há commit nela que não foi na PR mergeada nem está na base"
        # `matching` lista o que casa com um padrão, e não a pasta que só tem coisa ignorada dentro
        ignorados = git("-C", str(pasta), "status", "--porcelain", "-z", "--untracked-files=all",
                        "--ignored=matching")
        if ignorados is None:
            return "não consegui listar os arquivos ignorados"
        caminhos = [c[3:] for c in ignorados.split("\0") if c.startswith("!! ")]
        sobra = [c for c in caminhos if c.split("/")[0] != "temp" and not REFAZ.intersection(c.rstrip("/").split("/"))]
        if sobra:
            return f"arquivo fora do git que não se refaz: {', '.join(sobra[:3])}" + (" …" if sobra[3:] else "")
        return None

    def limpa(self, n):
        """Apaga o worktree e a branch local da tarefa entregue, se nada se perde. Chamado com o GitHub lido."""
        tarefa = self.tarefas[n]
        pasta = Path(tarefa["pasta"])
        ramos = {pr["headRefName"] for pr in self.fila.entregas[int(n)] if not pr["isCrossRepository"]}
        motivo = None
        if pasta.exists():
            ramo = git("-C", str(pasta), "symbolic-ref", "-q", "--short", "HEAD")
            if ramo:
                ramos.add(ramo)
                with self.estado.trava() as d:
                    d["tarefas"][n]["ramo"] = ramo
            if erro := self.copia(n, pasta):
                motivo = f"não consegui guardar o plano e a evidência ({erro})"
            else:
                motivo = self.impedimento(n, tarefa, pasta)
            if not motivo:
                certo, erro = tenta("worktree", "remove", str(pasta))
                if not certo:
                    motivo = f"o git não removeu: {corta(erro, 200)}"
        elif pasta.resolve() in self.worktrees():
            tenta("worktree", "remove", str(pasta))  # a pasta já sumiu: sai só o registro dela
        ramos |= {tarefa["ramo"]} if tarefa.get("ramo") else set()
        apagadas, presas = [], []
        if not motivo:
            em_uso = {i.get("branch", "").removeprefix("refs/heads/") for i in self.worktrees().values()}
            for ramo in sorted(ramos - {*BASES, self.fila.base}):
                if git("rev-parse", "--verify", "-q", f"refs/heads/{ramo}") is None:
                    continue
                if ramo in em_uso:
                    presas.append(f"{ramo} (aberta em outro worktree)")
                elif not self.levado(f"refs/heads/{ramo}", n):
                    presas.append(f"{ramo} (tem commit que não foi na PR mergeada)")
                elif tenta("branch", "--quiet", "-D", ramo)[0]:
                    apagadas.append(ramo)
                    self.fila.refs.pop(f"refs/heads/{ramo}", None)  # lida antes de apagar; o git já não a acha
                else:
                    presas.append(f"{ramo} (o git não apagou)")
            if presas:
                motivo = f"branch local mantida: {', '.join(presas)}"
        guardado = (self.principal / "temp" / "fila" / n).as_posix()
        with self.estado.trava() as d:
            d["tarefas"][n]["limpa"] = not motivo
            d["tarefas"][n]["mantido"] = motivo or ""
        if motivo:
            onde = pasta.as_posix() if pasta.exists() else "repositório"
            self.avisa(f"mantido:{n}:{motivo}", f"mantido: #{n} · {onde} · {motivo}")
        else:
            ramos_ = f" e a branch {', '.join(apagadas)}" if apagadas else ""
            self.avisa(f"limpa:{n}:{tarefa['sessao']}",
                       f"#{n} limpa: removi o worktree{ramos_}; plano e evidência em {guardado}", acorda=False)

    def prs(self):
        """A PR que a tarefa liberada abriu é avisada uma vez; dali em diante falta o merge do dev."""
        for n, tarefa in list(self.tarefas.items()):
            if not self.rodando(tarefa) and (pr := self.fila.pr_da_branch(tarefa.get("envio"))):
                self.avisa(f"pr:{n}:{pr['url']}", f"#{n} abriu a PR {pr['url']}; o merge é seu")

    # pendências

    def achados(self):
        """[(chave, achado)] do que ficou aberto nas entregas, e se há CI ainda rodando."""
        entregues = self.fila.classifica().entregues
        lista, rodando = [], False
        for a in self.fila.depois_do_merge(entregues)[0]:
            if a.item is None and a.linha.startswith("espera ·"):
                rodando = True  # CI do merge ainda rodando: muda sozinho
                continue
            lista.append((f"{a.item.pr['number']}:{a.item.texto}" if a.item else a.linha, a))
        return lista, rodando

    def pendencias(self):
        for chave, a in self.achados()[0]:
            self.avisa(f"pend:{chave}", f"pendência: {a.linha}")
            if self.pode_conferir(chave, a.item):
                self.confere(chave, a)

    def pode_conferir(self, chave, item):
        """Só roda sozinha a conferência do agente, com a espera cumprida, escrita numa PR deste repositório."""
        self.estado.le()
        enviadas = self.estado.dados["pendencias"]
        if (item is None or item.tipo != "conferência" or item.dono != "agente" or item.pr["isCrossRepository"]
                or chave in enviadas or chave in self.falhou):
            return False
        if chave in self.de_outras():
            return False  # a mesma tarefa em duas filas: a conferência é de quem a reservou
        da_pr = [c for c in enviadas.values() if c["pr"] == item.pr["url"]]
        # a caixa que só ganhou texto no fim já foi enviada; e duas sessões na mesma PR apagariam a marca uma da outra
        if any(item.texto.startswith(c["texto"]) or self.rodando(c) or not c["turnos"] for c in da_pr):
            return False
        em_curso = sum(self.rodando(c) for c in enviadas.values())
        return all(self.fila.cumprida(n) for n in item.esperas) and em_curso < self.registro.dados["limite"]

    def de_outras(self):
        """As conferências que as outras filas já enviaram, inclusive as filas que já foram apagadas."""
        enviadas = {chave: {} for chave, nome in (le_json(self.registro.raiz / "conferencias.json") or {}).items()
                    if nome != self.nome}
        for nome in nomes(self.registro.raiz):
            if nome != self.nome:
                outras = (le_json(self.registro.raiz / nome / "gerente.json") or {}).get("pendencias")
                enviadas.update(outras if isinstance(outras, dict) else {})
        return enviadas

    def anota_conferencia(self, chave, nome):
        """Com a trava das reservas: de qual fila é a conferência. A anotação fica quando a pasta da fila some."""
        arquivo = self.registro.raiz / "conferencias.json"
        todas = le_json(arquivo) or {}
        if nome:
            todas[chave] = nome
        elif todas.get(chave) == self.nome:
            del todas[chave]
        grava_json(arquivo, todas)

    def confere(self, chave, a):
        marca = hashlib.sha1(chave.encode()).hexdigest()[:8]
        pasta = self.principal / ".claude" / "worktrees" / f"fila-conf-{marca}"
        url = a.item.pr["url"]
        pedido = (
            f"Rode uma conferência que ficou pendente na PR {url} (tarefa {numeros(a.tarefas)}):\n"
            f"{a.item.caixa}\n"
            f"Você está num worktree próprio, na `origin/{self.fila.base}` atualizada. Só confira: não mude código, "
            "não faça push nem merge. O teto é de US$ 1 e 10 minutos.\n"
            "Feita a conferência, marque a caixa dela na seção `## Pendências` do corpo da PR, sem mudar o resto, "
            "e acrescente o resultado na mesma linha. Se não couber no teto, depender de outra pessoa, tiver "
            "condição escrita ainda não cumprida ou não der para rodar, não edite a PR: diga por quê no veredito.\n"
            "Termine com o veredito em uma frase.")
        conferencia = {"sessao": str(uuid.uuid4()), "pasta": str(pasta), "turnos": [], "pr": url,
                       "texto": a.item.texto, "reservada": agora()}
        # gravada antes de abrir: cada caixa é enviada uma vez
        with travado(self.registro.raiz / "reservas"), self.estado.trava() as d:
            if chave in d["pendencias"] or chave in self.de_outras():
                return
            d["pendencias"][chave] = conferencia
            self.anota_conferencia(chave, self.nome)
        certo, erro = tenta("worktree", "add", "--quiet", "--detach", str(pasta), self.fila.ref)
        if certo:
            with self.estado.trava() as d:
                erro = self.inicia_turno(f"conf-{marca}", d["pendencias"][chave], pedido, TETO_DA_CONFERENCIA,
                                         extra=PROIBIDO_NA_CONFERENCIA)
        if erro:
            self.desfaz_conferencia(chave, conferencia)
            self.falhou.add(chave)  # tenta de novo no próximo comando, não nesta volta
            self.avisa(f"conferência:{chave}", f"não consegui rodar a conferência de {url}: {corta(erro, 200)}")
        else:
            print(f"conferência rodando: {url} · {corta(a.item.texto, 80)}", flush=True)

    def desfaz_conferencia(self, chave, conferencia):
        """A que não chegou a rodar deixa de contar como enviada."""
        pasta = Path(conferencia["pasta"])
        if pasta.exists() and not sessao_aberta(conferencia["sessao"], pasta):
            tenta("worktree", "remove", str(pasta))
        with travado(self.registro.raiz / "reservas"), self.estado.trava() as d:
            if d["pendencias"].get(chave, {}).get("sessao") == conferencia["sessao"]:
                del d["pendencias"][chave]
                self.anota_conferencia(chave, None)

    def colhe_conferencia(self, chave, parada=None):
        with self.estado.trava() as d:
            conferencia = d["pendencias"].get(chave)
            if not conferencia or not self.rodando(conferencia):
                return
            texto, erro = self.fecha_turno(conferencia)
            erro = parada or erro
            marca = Path(conferencia["pasta"]).name.removeprefix("fila-")
            corpo = "\n".join([f"# Conferência da PR {conferencia['pr']}", f"- {conferencia['texto']}",
                               f"- Sessão: {conferencia['sessao']}", f"- {erro or 'terminou'}", "", texto, ""])
            arquivo = self.guarda(marca, "resultado.md", corpo)
            conferencia["resultado"] = erro or "terminou"
            gasto = self.gasto(conferencia)
        pasta = Path(conferencia["pasta"])
        sobra = ""
        if pasta.exists() and (sessao_aberta(conferencia["sessao"], pasta)
                               or not tenta("worktree", "remove", str(pasta))[0]):
            sobra = f" · worktree mantido, com mudança ou em uso: {pasta.as_posix()}"
        self.avisa(f"conferida:{chave}",
                   f"conferência {'não terminou: ' + erro if erro else 'terminou'} · {conferencia['pr']} · "
                   f"{arquivo.as_posix()} · {dinheiro(gasto)}{sobra}")

    # estado

    def situacao(self):
        """(rodando, [(n, motivo) com o dev], achados abertos, se algo ainda muda sem o dev)."""
        self.estado.le()
        self.registro.le()
        c = self.fila.classifica()
        achados, ci_rodando = self.achados()
        conferindo = {chave for chave, x in self.estado.dados["pendencias"].items() if self.rodando(x)}
        rodando = [int(n) for n, t in self.tarefas.items() if self.rodando(t)]
        com_dev, merge = [], False
        for n in c.pendentes:
            tarefa = self.tarefas.get(str(n))
            if n in rodando:
                continue
            pr = self.fila.pr_aberta(n)
            if tarefa and tarefa["turnos"]:
                parada = tarefa.get("parada", {})
                motivo = parada.get("curto") or "sessão do dev"
                parado = parada.get("livre") or parada.get("abrir")  # a sessão pode ter esquecido a parada
                if parado and self.fila.pr_da_branch(tarefa.get("envio")):
                    motivo = "PR aberta; o merge é seu"
                com_dev.append((n, motivo))
                merge = merge or tarefa["dono"] == "dev"
            merge = merge or pr is not None
        a_abrir = any(str(n) not in self.estado.dados["falhas"] for n in c.prontas)
        muda = bool(rodando or conferindo or merge or ci_rodando or a_abrir)
        abertos = [(chave, a) for chave, a in achados if chave not in conferindo]
        return sorted(rodando), com_dev, abertos, muda

    def grava_leitura(self, c=None, situacao=None):
        """Guarda o que esta leitura do GitHub disse de cada tarefa do escopo, para o `situacao --json` responder
        sem consultar de novo. Devolve se a fila está concluída."""
        c = c or self.fila.classifica()
        rodando, _, abertos, muda = situacao or self.situacao()
        conferindo = any(self.rodando(x) for x in self.estado.dados["pendencias"].values())
        concluida = not (c.pendentes or c.abandonadas or abertos or self.fila.de_outro_repositorio() or rodando
                         or conferindo or muda)
        tarefas = {}
        for n in sorted(c.tarefas):
            if n in c.entregues:
                entrega, pr = "entregue", self.fila.entregas[n][-1]
            else:
                # a PR da branch liberada vale mesmo sem `Closes`: é por ela que o quadro diz que falta o merge
                liberada = self.tarefas.get(str(n), {}).get("envio")
                entrega = "pendente" if n in c.pendentes else "sem_entrega"
                pr = self.fila.pr_aberta(n) or self.fila.pr_da_branch(liberada)
            espera = ("; ".join(c.espera[n]) if n in c.espera else
                      f"em andamento fora do programa: {c.andando[n]}" if n in c.andando else
                      "pronta e não aberta" if n in c.prontas else None)
            tarefas[str(n)] = {"titulo": self.fila.issues[n]["titulo"], "entrega": entrega, "espera": espera,
                               "pr": {"numero": pr["number"], "url": pr["url"]} if pr else None}
        with contextlib.suppress(OSError):  # sem conseguir gravar, o painel fica com a leitura anterior
            grava_json(self.registro.pasta / "leitura.json",
                       {"lida": agora(), "pode_encerrar": concluida, "tarefas": tarefas})
        return concluida

    def mostra(self):
        """O resumo que fecha todo comando."""
        rodando, com_dev, abertos, muda = self.situacao()
        c = self.fila.classifica()
        conferindo = sum(self.rodando(x) for x in self.estado.dados["pendencias"].values())
        meus = {n for n, _ in com_dev} | set(rodando)
        for n, sinal in c.andando.items():
            if n not in meus:
                print(f"em andamento fora do programa: #{n} · {sinal}")
        for n in sorted(c.espera):
            print(f"esperando #{n} · {'; '.join(c.espera[n])}")
        for n in c.prontas:
            motivo = self.estado.dados["falhas"].get(str(n))
            print(f"pronta e não aberta: #{n}" + (f" · {motivo}" if motivo else ""))
        for n in c.abandonadas:
            print(f"fechada sem entrega #{n} · {self.fila.issues[n]['url']}")
        fora = self.fila.de_outro_repositorio()
        for pai, qual in fora:
            print(f"fora deste repositório, sub-issue do #{pai}: {qual}")
        if abertos:
            print(f"pendências abertas: {len(abertos)}")
            if not c.pendentes and not rodando:
                for chave, a in abertos:
                    if f"pend:{chave}" not in self.recentes:  # a que acabou de aparecer não se repete
                        print(f"falta: {a.linha}")
        for n, tarefa in sorted(self.tarefas.items()):
            if tarefa.get("mantido"):
                print(f"mantido: #{n} · {tarefa['mantido']}")
        concluida = self.grava_leitura(c, (rodando, com_dev, abertos, muda))
        if concluida:
            print(f"Fila concluída: {len(c.entregues)} entregue(s), nada pendente.")
        elif not c.pendentes and not rodando and abertos:
            print("tarefas entregues, com pendência: a fila não está concluída (`encerra` fecha assim mesmo)")
        if not c.pendentes and not muda:  # a fila acabou: o que ela entregou
            for n in c.entregues:
                print(f"entregue: #{n} · {self.fila.titulo(n)} · {self.fila.entregas[n][-1]['url']}")
        esperando = [n for n in c.pendentes if n not in meus]
        print("lista:")
        for linha in self.lista(c, rodando, com_dev, len(abertos), conferindo):
            print(f"  {linha}")
        # o resumo fixo: sempre as mesmas linhas, na mesma ordem
        sem_entrega = f" · {len(c.abandonadas)} fechada(s) sem entrega" if c.abandonadas else ""
        print(f"fila: {self.nome}")
        print(f"resumo: faltam {len(c.pendentes)} de {len(c.tarefas)} · {len(c.entregues)} concluída(s){sem_entrega}")
        print(f"rodando: {numeros(rodando) or 'nada'}" + (f" · conferências: {conferindo}" if conferindo else ""))
        for n in rodando:
            print(self.no_quadro(n))
        print("com você: " + ("; ".join(f"#{n} ({corta(motivo, 80)})" for n, motivo in com_dev) or "nada"))
        print(f"esperando: {numeros(esperando) or 'nada'}")
        if muda:
            print("continuar: rode `acompanha`")
        elif c.prontas:
            print("resolvido o motivo, rode `acompanha` para abrir")
        if concluida:
            titulo = f"✅ · fila {self.nome} · concluída · {len(c.entregues)} entregue(s)"
        else:
            titulo = self.titulo_da_fila(c, rodando, com_dev, esperando, len(abertos), conferindo)
        print(f"título: {titulo}", flush=True)

    def lista(self, c, rodando, com_dev, abertos, conferindo):
        """Uma linha por tarefa do escopo, para a lista de tarefas do app: `[x]` concluída, `[~]` rodando, com
        o estado e a etapa do plano, `[!]` parada com o dev e `[ ]` esperando."""
        do_dev, linhas = dict(com_dev), []
        for n in sorted(c.tarefas):
            nome = f"#{n} {self.fila.titulo(n)}"
            if n in c.entregues:
                linhas.append(f"[x] {nome}")
            elif n in rodando:
                estado, etapa = self.do_plano(n, self.tarefas[str(n)])[:2]
                estado = estado or ("sem estado" if etapa else "sem plano ainda")
                linhas.append(f"[~] {' · '.join(filter(None, (nome, estado, etapa)))}")
            elif n in do_dev:
                linhas.append(f"[!] ⏸ {nome} · com você: {corta(do_dev[n], ETAPA)}")
            elif n in c.abandonadas:
                linhas.append(f"[!] ⏸ {nome} · com você: fechada sem entrega")
            elif n in c.prontas and (falha := self.estado.dados["falhas"].get(str(n))):
                linhas.append(f"[!] ⏸ {nome} · com você: não abriu · {corta(falha, ETAPA)}")
            else:
                motivo = ("; ".join(c.espera[n]) if n in c.espera else
                          "em andamento fora do programa" if n in c.andando else "pronta e não aberta")
                linhas.append(f"[ ] {nome} · esperando: {corta(motivo, ETAPA)}")
        if conferindo:
            linhas.append(f"[~] {conferindo} conferência(s) rodando")
        if abertos:
            linhas.append(f"[!] ⏸ {abertos} pendência(s) aberta(s)")
        return linhas

    def titulo_da_fila(self, c, rodando, com_dev, esperando, abertos, conferindo):
        """O resumo em uma linha: quantas concluídas e, de cada tarefa que falta, onde ela está."""
        def etapa(n):
            estado = self.do_plano(n, self.tarefas[str(n)])[0]
            return f"#{n} {corta(SIMBOLO_DO_ESTADO.sub('', estado), NO_TITULO)}".rstrip()

        partes = [f"{len(c.entregues)}/{len(c.tarefas)} concluída(s)"]
        if rodando:
            partes.append("rodando " + ", ".join(etapa(n) for n in rodando))
        if conferindo:
            partes.append(f"{conferindo} conferência(s) rodando")
        if com_dev:
            partes.append("com você " + ", ".join(f"#{n} ({corta(motivo, NO_TITULO)})" for n, motivo in com_dev))
        if esperando:
            partes.append(f"esperando {numeros(esperando)}")
        if abertos:
            partes.append(f"{abertos} pendência(s)")
        emoji = "🔵" if rodando or conferindo else "🟡"
        return corta(f"{emoji} · fila {self.nome} · " + " · ".join(partes), TITULO)

    def ciclo(self):
        """Uma volta: entregas, o que ficou pronto e as pendências. Exige o GitHub lido."""
        self.entregas()
        self.entrega_mensagens()
        self.abre_prontas()
        self.prs()
        self.pendencias()

    # comandos

    def previa(self, issues, limite):
        fila = self.le_github(self.base) if self.base else self.le_github_padrao()
        fila.reg["limite"] = limite or fila.reg["limite"]
        fila.escopo(issues)  # só na memória
        print("prévia: nada foi gravado nem aberto")
        fila.estado()

    def inicia(self, args):
        executavel()
        fila = self.le_github(self.base) if self.base else self.le_github_padrao()
        with self.registro.trava():
            gravada = bool(self.registro.dados["escopo"])
            fila.escopo(args.issues)
            self.registro.dados["limite"] = args.limite or self.registro.dados["limite"]
            self.registro.dados["base"] = self.base or ""
        pedidas = {"teto": args.teto, "modelo": args.modelo, "esforco": args.esforco,
                   "plugin": str(Path(args.plugin).resolve()) if args.plugin else ""}
        with self.estado.trava() as d:
            antes = d["opcoes"] if gravada else {}
            d["opcoes"] = {"teto": TETO, "modelo": "", "esforco": "", "plugin": ""}
            d["opcoes"].update({k: v for k, v in antes.items() if v})
            d["opcoes"].update({k: v for k, v in pedidas.items() if v})
            mantidas = [f"{k} {dinheiro(v) if k == 'teto' else v}" for k, v in d["opcoes"].items()
                        if v and not pedidas[k] and v == antes.get(k) and not (k == "teto" and v == TETO)]
            d["falhas"] = {}
        if mantidas:
            print(f"mantido da fila gravada: {', '.join(mantidas)}")
        self.ignora()
        self.colhe()
        self.ciclo()
        self.mostra()

    def le_github_padrao(self):
        """O escopo novo volta à base padrão do repositório."""
        self.registro.le()
        self.fila = Fila(None, self.registro)
        return self.fila

    def exige_fila(self):
        if not self.registro.dados["escopo"]:
            encerra(1, "sem fila gravada; comece por: gerente.py previa <epics ou tarefas>")

    def apaga_se_sobrou(self):
        """A fila encerrada some; fica guardada só a que ainda tem pasta de tarefa para o `limpa`."""
        if not self.registro.dados["escopo"] and sobrou(self.registro.pasta):
            shutil.rmtree(self.registro.pasta, ignore_errors=True)

    def acompanha(self):
        self.exige_fila()
        executavel()
        eu = os.getpid()
        with self.estado.trava() as d:
            outro = d["espera"]
            if outro and outro["pid"] != eu and vivo(outro["pid"]) and agora() - outro["batida"] < 4 * INTERVALO:
                encerra(1, f"já há um acompanhamento rodando (processo {outro['pid']}); não abra outro")
            d["espera"] = {"pid": eu, "batida": agora()}
        try:
            self.ignora()
            self.espera(eu)
        finally:
            with self.estado.trava() as d:
                if d["espera"] and d["espera"]["pid"] == eu:
                    d["espera"] = None

    def espera(self, eu):
        proxima, falhas = 0, 0
        inicio, etapa_nova = time.monotonic(), False
        while True:
            acabou = self.colhe()
            mudou, trocou = self.etapas()
            etapa_nova = etapa_nova or trocou
            # a troca só de etapa atualiza a lista do app: espera, para custar no máximo uma volta por prazo
            mudou = mudou or (etapa_nova and time.monotonic() - inicio >= ETAPA_ACORDA)
            if acabou or time.monotonic() >= proxima:
                try:
                    self.le_github()
                    if not self.registro.dados["escopo"]:
                        print("fila encerrada")
                        return
                    self.ciclo()
                    situacao = self.situacao()
                    self.grava_leitura(situacao=situacao)
                    falhas = 0
                except SystemExit:
                    falhas += 1
                    if falhas >= FALHAS_SEGUIDAS:
                        raise
                proxima = time.monotonic() + INTERVALO
                if self.fila and (self.novidade or (not falhas and not situacao[3])):
                    break
            if mudou and self.fila:
                break
            with self.estado.trava() as d:
                d["espera"] = {"pid": eu, "batida": agora()}
            time.sleep(PASSO)
        self.mostra()

    def responde(self, n, texto, teto):
        self.exige_fila()
        texto = texto_do_dev(texto, "resposta vazia")
        self.le_github()
        self.colhe()
        with self.estado.trava() as d:
            tarefa, resta = self.retomavel(d, n, teto)
            # sem PR aberta, o que mudar daqui em diante o dev ainda não viu: o envio volta a ser perguntado
            if not self.fila.pr_da_branch(tarefa.get("envio")):
                tarefa.pop("envio", None)
            if erro := self.inicia_turno(str(n), tarefa, texto, resta, retoma=True, de="dev"):
                encerra(2, f"não consegui retomar #{n}: {erro}")
        print(f"resposta enviada para #{n} · teto restante {dinheiro(resta)}")
        self.mostra()

    def mensagem(self, n, texto, teto):
        """A mensagem é gravada antes de qualquer entrega: fechar o programa não a perde. Com a tarefa parada, a
        primeira da espera retoma a sessão agora; rodando, todas esperam o fim do turno."""
        self.exige_fila()
        texto = texto_do_dev(texto, "mensagem vazia")
        self.le_github()
        self.colhe()
        chave = str(n)
        with self.estado.trava() as d:
            tarefa = d["tarefas"].get(chave)
            rodando = bool(tarefa) and bool(tarefa["turnos"]) and self.rodando(tarefa)
            if rodando and teto:
                tarefa["teto"] = teto
            elif not rodando and (motivo := self.recusa(n, tarefa, teto, do_dev=True)):
                encerra(1, motivo)
            tarefa.setdefault("mensagens", []).append({"texto": texto, "quando": agora()})
            na_espera = len(tarefa["mensagens"])
        if rodando:
            print(f"mensagem guardada para #{n}: será entregue quando o turno acabar, na ordem de envio "
                  f"({na_espera} na espera)")
        elif chave not in self.entrega_mensagens():
            encerra(2, f"a mensagem para #{n} ficou guardada e não foi entregue agora")
        elif na_espera > 1:
            print(f"a mensagem nova de #{n} espera as {na_espera - 1} enviada(s) antes dela")
        self.mostra()

    def entrega_mensagens(self):
        """A tarefa parada com mensagem em espera recebe a primeira, que retoma a sessão; as outras esperam o
        turno dela. Exige o GitHub lido. Devolve as tarefas que receberam."""
        self.estado.le()
        entregues = set()
        for n, tarefa in list(self.tarefas.items()):
            if not tarefa.get("mensagens") or self.rodando(tarefa):
                continue
            with self.estado.trava() as d:
                atual = d["tarefas"].get(n)
                if not atual or not atual.get("mensagens") or self.rodando(atual):
                    continue
                motivo = self.recusa(int(n), atual, do_dev=True)
                if not motivo:
                    # como no `responde`: sem PR aberta, a liberação anterior não vale para o que vier agora
                    if not self.fila.pr_da_branch(atual.get("envio")):
                        atual.pop("envio", None)
                    primeira = atual["mensagens"][0]
                    resta = self.teto(atual) - self.gasto(atual)
                    motivo = self.inicia_turno(n, atual, primeira["texto"], resta, retoma=True, de="dev",
                                               extra=() if atual.get("envio") else PROIBIDO_NA_MENSAGEM,
                                               enviada=primeira["quando"])
                if not motivo:
                    del atual["mensagens"][0]
                faltam, sessao, k = len(atual["mensagens"]), atual["sessao"], len(atual["turnos"])
            if motivo:
                self.avisa(f"mensagem:{n}:{sessao}:{k}:{motivo}",
                           f"#{n} · mensagem não entregue, continua guardada ({faltam} na espera): {corta(motivo, 200)}")
            else:
                entregues.add(n)
                print(f"mensagem entregue a #{n} · teto restante {dinheiro(resta)}"
                      + (f" · {faltam} na espera" if faltam else ""), flush=True)
        return entregues

    def recusa(self, n, tarefa, teto=None, do_dev=False):
        """Por que o programa não retoma a sessão da tarefa, ou None. Só a mensagem (`do_dev`) retoma a sessão
        que o dev assumiu. Chamado com a trava do estado."""
        if not tarefa:
            return f"#{n} não foi aberta pelo programa"
        if self.fila.entregue(n):
            return f"#{n} já foi entregue"
        if tarefa["dono"] == "dev" and not do_dev:
            return f"#{n} é sua desde que a sessão foi para você; responda nela: {self.comandos_de_abrir(tarefa)}"
        if not tarefa["turnos"]:
            return f"#{n} não chegou a abrir; não há sessão para responder"
        if self.rodando(tarefa):
            return f"#{n} está com um turno rodando; espere a próxima parada"
        if sessao_aberta(tarefa["sessao"], tarefa["pasta"]):
            return f"a sessão de #{n} está aberta em outro lugar; responda nela ou feche-a"
        if not Path(tarefa["pasta"]).is_dir():
            return f"o worktree de #{n} não existe mais: {tarefa['pasta']}"
        if teto:
            tarefa["teto"] = teto
        if self.teto(tarefa) - self.gasto(tarefa) < SEM_SALDO:
            return f"o teto de #{n} acabou ({dinheiro(self.gasto(tarefa))}); aumente com --budget"
        return None

    def retomavel(self, d, n, teto):
        """(a tarefa que o programa pode retomar, o teto que resta). Chamado com a trava do estado."""
        tarefa = d["tarefas"].get(str(n))
        if motivo := self.recusa(n, tarefa, teto):
            encerra(1, motivo)
        return tarefa, self.teto(tarefa) - self.gasto(tarefa)

    def parada_de_abrir(self, d, n, teto):
        """(tarefa, teto que resta, branch) da tarefa parada em "pode abrir". Chamado com a trava do estado."""
        tarefa, resta = self.retomavel(d, n, teto)
        if not tarefa.get("parada", {}).get("abrir"):
            encerra(1, f'#{n} não está parada em "pode abrir"')
        try:
            ramo = branch_do({"campos": le(Path(tarefa["pasta"]) / "temp" / f"plano-{n}.md")[1]})
        except OSError:
            ramo = None
        if not ramo or ramo in {*BASES, self.fila.base}:
            encerra(1, f"o plano de #{n} não diz a branch da tarefa")
        return tarefa, resta, ramo

    def envia(self, n, tarefa, ramo, resta):
        """Retoma a sessão da tarefa com o push e a PR da branch liberados. Chamado com a trava do estado."""
        base = self.fila.base
        tarefa["envio"], tarefa["destino"] = ramo, base
        # o portão só deixa passar sem pergunta estas duas formas
        pedido = (f"pode abrir\nEnvie com `git push -u origin {ramo}:{ramo}`, sem forçar, e abra a PR com "
                  f'`gh pr create --head {ramo} --base {base} --title "<título>" --body-file <arquivo>`; '
                  "correções dessa PR sobem com o mesmo push. Não faça merge. Aberta a PR, grave "
                  "`Parada pendente: nenhuma` no plano.")
        if erro := self.inicia_turno(str(n), tarefa, pedido, resta, retoma=True):
            del tarefa["envio"]
            encerra(2, f"não consegui retomar #{n}: {erro}")

    def pode_abrir(self, n, teto):
        """O "pode abrir" é o clique do dev na pergunta que o portão faz para este comando; sem a marca de que ela
        foi feita, para este turno e esta branch, nada é liberado."""
        self.exige_fila()
        if self.base:  # o portão confere e pergunta sobre a base da fila
            encerra(1, "o `abrir` usa a base da fila; rode sem o --base")
        if os.environ.get("YUNI_GATES", "").strip() == "0":
            encerra(1, "o portão está desligado (YUNI_GATES=0) e não pergunta; abra a sessão: "
                       f"`sessao {n}`")
        self.le_github()
        self.colhe()
        with self.estado.trava() as d:
            tarefa, resta, ramo = self.parada_de_abrir(d, n, teto)
            marca = marca_do_abrir(self.comum, n)
            try:
                visto = json.loads(marca.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                visto = None
            marca.unlink(missing_ok=True)  # cada pergunta libera uma vez
            if visto != {"sessao": tarefa["sessao"], "turno": tarefa["turnos"][-1]["k"], "ramo": ramo}:
                encerra(1, f"o portão não perguntou ao dev sobre esta parada de #{n}; rode o `abrir {n}` pela "
                           f"ferramenta de shell, num comando só dele, ou abra a sessão: `sessao {n}`")
            self.envia(n, tarefa, ramo, resta)
        print(f"#{n} liberada para abrir a PR da branch {ramo} · teto restante {dinheiro(resta)}")
        self.mostra()

    def abrir_com_hello(self, n, teto):
        """O "pode abrir" de quem não tem o chat (o painel): a confirmação é a do dev no Windows Hello, pedida por
        este processo. Nada gravado, nenhuma variável e nenhuma opção a substitui, e ela vale para o turno e a
        branch que a janela mostrou."""
        self.exige_fila()
        if self.base:  # os bloqueios são conferidos contra a base da fila, e a janela fala dela
            encerra(1, "o `abrir-hello` usa a base da fila; rode sem o --base")
        if not hello.no_windows():
            encerra(1, f"a liberação pelo Windows Hello só existe no Windows; pelo chat da fila: `abrir {n}`")
        self.le_github()
        self.colhe()
        with self.estado.trava() as d:
            tarefa, _, ramo = self.parada_de_abrir(d, n, teto)
            pasta = Path(tarefa["pasta"])
            mostrado = (tarefa["sessao"], tarefa["turnos"][-1]["k"], ramo)
        # a pergunta fica fora da trava: enquanto o dev decide, os outros comandos da fila seguem
        base = self.fila.base
        # a branch vem do plano, que a tarefa escreve: na janela só entra nome de branch, e inteiro
        if not all(re.fullmatch(r"[\w./#+-]{1,120}", nome) for nome in (ramo, base)):
            encerra(1, f"a branch de #{n} ou a base tem nome que a janela não mostra inteiro; pelo chat da fila: "
                       f"`abrir {n}`")

        def bloqueios():
            try:
                decisao, texto = confere({"tipo": "abrir", "pasta": pasta, "base": base}, str(n), ramo,
                                         {"arquivo": pasta / "temp" / f"plano-{n}.md"},
                                         time.monotonic() + PRAZO_DO_PORTAO)
            except Exception as e:
                encerra(2, f"não consegui conferir os bloqueios de #{n} ({type(e).__name__}); nada foi liberado")
            if decisao != "ask":
                encerra(1, f"{texto}\n#{n} não foi liberada")

        bloqueios()
        resposta = hello.confirma(f"yuni: liberar a tarefa #{n}. A sessão dela envia a branch {ramo} e abre a "
                                  f"PR contra {base}. Confirme só se foi você que pediu.")
        if resposta != hello.CONFIRMADO:
            encerra(1, f"o Windows Hello não confirmou ({resposta}); #{n} não foi liberada")
        # a janela pode ter ficado aberta dois minutos: o GitHub e os bloqueios são lidos de novo
        self.le_github()
        self.colhe()
        bloqueios()
        with self.estado.trava() as d:
            tarefa, resta, ramo = self.parada_de_abrir(d, n, teto)
            if (tarefa["sessao"], tarefa["turnos"][-1]["k"], ramo) != mostrado:
                encerra(1, f"#{n} andou enquanto a janela estava aberta: a confirmação era de outra parada ou de "
                           "outra branch e não vale; peça de novo")
            self.envia(n, tarefa, ramo, resta)
        print(f"#{n} liberada pelo Windows Hello para abrir a PR da branch {ramo} · teto restante {dinheiro(resta)}")
        self.mostra()

    def sessao(self, n, para=False):
        chave = str(n)
        self.le_github()
        self.colhe()
        with self.estado.trava() as d:
            tarefa = d["tarefas"].get(chave)
            if not tarefa:
                encerra(1, f"#{n} não foi aberta pelo programa")
            parou = self.rodando(tarefa)
            if parou and not para:
                encerra(1, f"#{n} está com um turno rodando; espere a próxima parada para abrir a sessão, ou "
                           f"interrompa o turno: `sessao {n} --para`")
            if parou:
                if not self.terminou(tarefa):  # o número de um turno que já acabou pode ser de outro processo
                    mata(tarefa["turnos"][-1]["pid"])
                self.fecha_turno(tarefa)
                tarefa["parada"] = {"motivo": "turno parado pelo dev", "curto": "sessão do dev", "abrir": False,
                                    "livre": False, "relato": ""}
                marca_do_abrir(self.comum, n).unlink(missing_ok=True)
            tarefa["dono"] = "dev"
        pasta, claude = tarefa["pasta"], chamada_do_claude()
        if parou:
            print(f"#{n} · parei o turno que rodava; o que ele fez até ali está na pasta e na conversa, e o gasto "
                  "dele não entra na conta da tarefa")
        print(f"#{n} agora é sua: o programa não retoma mais essa sessão. Rode um dos dois:")
        print(f'  cd "{pasta}"; {claude} --resume {tarefa["sessao"]}')
        print(f'  cd "{pasta}"; {claude} --desktop --resume {tarefa["sessao"]}')
        self.mostra()  # o merge dela ainda é acompanhado pelo programa

    def limpa_uma(self, n):
        self.le_github()
        self.colhe()
        tarefa = self.tarefas.get(str(n))
        if not tarefa:
            encerra(1, f"#{n} não foi aberta pelo programa")
        if not self.fila.entregue(n):
            encerra(1, f"#{n} ainda não foi entregue")
        if self.rodando(tarefa):
            encerra(1, f"#{n} está com um turno rodando")
        if tarefa.get("limpa"):
            print(f"#{n} já estava limpa")
        else:
            with self.estado.trava() as d:
                d["vistos"] = [v for v in d["vistos"] if not v.startswith(f"mantido:{n}:")]
            self.limpa(str(n))
        self.mostra()
        self.apaga_se_sobrou()

    def inclui(self, issues):
        self.exige_fila()
        self.le_github()
        with self.registro.trava():
            for n in issues:
                self.fila.inclui(n)
        print(f"na fila: {numeros(issues)}")
        self.mostra()

    def libera(self, n):
        self.exige_fila()
        self.le_github()
        self.colhe()
        chave = str(n)
        tarefa = self.tarefas.get(chave)
        if tarefa and self.rodando(tarefa):
            encerra(1, f"#{n} está com um turno rodando")
        if tarefa and sessao_aberta(tarefa["sessao"], tarefa["pasta"]):
            encerra(1, f"a sessão de #{n} está aberta em outro lugar; feche-a antes de liberar")
        with self.registro.trava():
            print(self.fila.libera(n))
        if tarefa:
            pasta = Path(tarefa["pasta"])
            if pasta.exists():
                erro = self.copia(chave, pasta)
                motivo = f"não consegui guardar o plano ({erro})" if erro else self.impedimento(chave, tarefa, pasta)
                if not motivo:
                    certo, erro = tenta("worktree", "remove", str(pasta))
                    motivo = None if certo else f"o git não removeu: {corta(erro, 200)}"
                if motivo:
                    print(f"mantido: #{n} · {pasta.as_posix()} · {motivo}")
        with self.estado.trava() as d:
            d["tarefas"].pop(chave, None)
            d["falhas"].pop(chave, None)
            d["vistos"] = [v for v in d["vistos"] if not v.startswith(f"abrir:{n}:")]
        self.mostra()

    def fecha(self):
        self.exige_fila()
        self.le_github()
        self.colhe()
        self.entregas()
        c = self.fila.classifica()
        andando = [int(n) for n, t in self.tarefas.items() if self.rodando(t)]
        andando_c = sum(self.rodando(x) for x in self.estado.dados["pendencias"].values())
        if c.pendentes or andando or andando_c:
            falta = numeros(sorted({*c.pendentes, *andando}))
            encerra(1, "a fila não encerra com " + (f"tarefa sem entrega: {falta}" if falta else
                                                    "conferência rodando"))
        sobra = self.achados()[0]
        for _, a in sobra:
            print(f"fica registrada: {a.linha}")
        for n in c.abandonadas:
            print(f"fica fechada sem entrega: #{n} · {self.fila.issues[n]['url']}")
        for n, tarefa in sorted(self.tarefas.items()):
            if tarefa.get("mantido"):
                print(f"mantido: #{n} · {tarefa['pasta']} · {tarefa['mantido']}")
        with self.registro.trava():
            self.registro.dados["escopo"], self.registro.dados["conhecidas"] = [], {}
        print(f"Fila encerrada pelo dev com {len(sobra)} pendência(s); elas continuam nas PRs.")
        for n in c.entregues:
            print(f"entregue: #{n} · {self.fila.titulo(n)} · {self.fila.entregas[n][-1]['url']}")
        print(f"fila: {self.nome}")
        print(f"título: ✅ · fila {self.nome} · encerrada · {len(c.entregues)} entregue(s) · {len(sobra)} "
              "pendência(s)")
        self.apaga_se_sobrou()

    def inicio(self):
        if not self.registro.dados["escopo"]:
            self.le_github_padrao().epics("escolha o escopo: previa <epics ou tarefas>")
            return
        self.le_github()
        self.colhe()
        outro = self.estado.dados["espera"]
        ativo = outro and vivo(outro["pid"]) and agora() - outro["batida"] < 4 * INTERVALO
        print(f"fila gravada: {numeros(self.registro.dados['escopo'])} · acompanhamento "
              f"{'rodando' if ativo else 'parado'}")
        for nome, vizinha in sorted(self.registro.vizinhas.items()):
            print(f"outra fila: {nome} · {numeros(vizinha['escopo'])} (veja com --queue {nome})")
        # chat novo ou retomado: o aviso da parada já saiu uma vez, e o dev só confirma o `abrir` com o relatório à vista
        for n, tarefa in sorted(self.tarefas.items(), key=lambda x: int(x[0])):
            parada = tarefa.get("parada", {})
            if (parada.get("abrir") and parada.get("relato") and not self.rodando(tarefa)
                    and not self.fila.pr_da_branch(tarefa.get("envio"))):
                print(f'#{n} segue parada em "pode abrir" · `abrir {n}` · `responde {n} "<o que mudar>"`'
                      f"{parada['relato']}")
        self.mostra()


def texto_do_dev(texto, vazio):
    """O texto como o dev escreveu; com `-`, o da entrada padrão."""
    if texto == "-":
        texto = sys.stdin.buffer.read().decode("utf-8-sig", "replace")
    if not texto.strip():
        encerra(1, vazio)
    return texto


def acompanhada(estado):
    """O acompanhamento da fila está rodando: o processo existe e deu sinal há pouco."""
    espera = estado.get("espera") or {}
    with contextlib.suppress(KeyError, TypeError, ValueError):
        return vivo(int(espera["pid"])) and agora() - espera["batida"] < 4 * INTERVALO
    return False


def sobrou(pasta):
    """A pasta de fila sem escopo e sem pasta de tarefa: pode ser apagada, e o nome volta a estar livre."""
    if (le_json(pasta / "fila.json") or {}).get("escopo") or ((pasta / "fila.json").exists()
                                                             and le_json(pasta / "fila.json") is None):
        return False
    estado = le_json(pasta / "gerente.json") or {}
    itens = [*(estado.get("tarefas") or {}).values(), *(estado.get("pendencias") or {}).values()]
    if acompanhada(estado):
        return False
    return not any(isinstance(i, dict) and i.get("pasta") and Path(i["pasta"]).exists() for i in itens)


def fila_da_tarefa(raiz, n):
    """A fila que abriu a tarefa (a com escopo primeiro), ou None."""
    achadas = []
    for nome in nomes(raiz):
        tarefas = (le_json(raiz / nome / "gerente.json") or {}).get("tarefas")
        registro = le_json(raiz / nome / "fila.json") or {}
        if str(n) in (tarefas if isinstance(tarefas, dict) else {}) or str(n) in (registro.get("abertas") or {}):
            achadas.append((not registro.get("escopo"), nome))
    return min(achadas)[1] if achadas else None


def lista_filas(raiz, com_escopo):
    """Com mais de uma fila, o programa sem subcomando só diz quais são: não lê o GitHub."""
    for nome in com_escopo:
        registro = le_json(raiz / nome / "fila.json") or {}
        ativo = acompanhada(le_json(raiz / nome / "gerente.json") or {})
        print(f"fila {nome}: {numeros(registro.get('escopo') or []) or 'registro ilegível'} · acompanhamento "
              f"{'rodando' if ativo else 'parado'}")
    print(f"há {len(com_escopo)} filas: veja uma com `--queue <nome>`; fila nova: previa <epics ou tarefas>")


def fila_do_escopo(raiz, issues):
    """A fila que já tem exatamente esse escopo, ou None."""
    pedido = sorted(set(issues))
    return next((nome for nome in ativas(raiz)
                 if sorted((le_json(raiz / nome / "fila.json") or {}).get("escopo") or []) == pedido), None)


def fila_nova(raiz, issues):
    """(nome, se a pasta foi reservada agora). O escopo que já é de uma fila regrava essa fila: repetir o
    comando não cria outra. Senão, reserva o menor número livre; a pasta que sobrou de fila encerrada dá lugar."""
    if nome := fila_do_escopo(raiz, issues):
        return nome, False
    with travado(raiz / "reservas"):
        for nome in nomes(raiz):
            pasta = raiz / nome
            # a pasta vazia e recente é de outro `inicia`, que ainda vai gravar
            recente = not any(pasta.iterdir()) and time.time() - pasta.stat().st_mtime < RESERVA_NOVA
            if nome.isdigit() and not recente and sobrou(pasta):
                shutil.rmtree(pasta, ignore_errors=True)
        nome = livre(raiz)
        (raiz / nome).mkdir(parents=True)
    return nome, True


def escolhe(args):
    """(raiz das filas, nome da fila do comando ou None para a única, se a pasta foi reservada agora)."""
    raiz = pasta_das_filas()
    nome = getattr(args, "fila", None)
    if nome:
        return raiz, nome, False
    if args.cmd == "inicia":
        return raiz, *fila_nova(raiz, args.issues)
    if args.cmd == "previa":
        return raiz, fila_do_escopo(raiz, args.issues) or livre(raiz), False
    if args.cmd in ("responde", "mensagem", "abrir", "abrir-hello", "sessao", "limpa", "libera"):
        return raiz, fila_da_tarefa(raiz, args.issue), False
    return raiz, None, False


def le_firme(arquivo):
    """O objeto do arquivo; {} se ele não existe; None se não deu para ler. No Windows a leitura pode cair no
    instante em que outro comando troca o arquivo: tenta de novo."""
    for _ in range(TENTATIVAS):
        if not arquivo.exists():
            return {}
        if (dados := le_json(arquivo)) is not None:
            return dados
        time.sleep(0.05)
    return None


def hora(instante):
    return datetime.datetime.fromtimestamp(instante, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ultima_fala(saida):
    """O último texto que a sessão da tarefa escreveu no turno, procurado no fim da saída; None se não há."""
    try:
        with open(saida, "rb") as arquivo:
            arquivo.seek(0, os.SEEK_END)
            arquivo.seek(max(0, arquivo.tell() - FIM_DA_SAIDA))
            linhas = arquivo.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for linha in reversed(linhas):
        try:
            evento = json.loads(linha)
            if evento["type"] != "assistant" or evento.get("parent_tool_use_id"):  # a fala de subagente não conta
                continue
            textos = [b["text"] for b in evento["message"]["content"] if b["type"] == "text" and b["text"].strip()]
        except (ValueError, KeyError, TypeError, AttributeError):
            continue  # a linha cortada no começo do trecho, ou evento de outro formato
        if textos:
            return corta(" ".join(textos[-1].split()), FALA)
    return None


def situacao_da_tarefa(n, tarefa, lido, opcoes, falha):
    """A tarefa no formato de `situacao --json`. `tarefa` é o que o gerenciador gravou dela e `lido`, o que a
    última leitura do GitHub disse; qualquer um dos dois pode faltar."""
    turnos, parada = tarefa.get("turnos") or [], tarefa.get("parada") or {}
    rodando = bool(turnos) and "fim" not in turnos[-1]
    etapa, puladas, fala, pr = tarefa.get("etapa"), tarefa.get("puladas"), None, lido.get("pr")
    passos, relato = tarefa.get("passos"), tarefa.get("relato")
    if lido.get("entrega") == "entregue" or tarefa.get("entregue"):  # a marca que o merge confirmado deixou
        estado, motivo = "entregue", None
    elif rodando:
        estado, motivo = "rodando", None
        fala = ultima_fala(turnos[-1].get("saida") or "")
        passos = Gerente.passos_do_plano(n, tarefa)
        with contextlib.suppress(OSError):  # sem plano ainda, vale a etapa em que o turno anterior parou
            etapa, puladas = Gerente.etapa_do_plano(le(Path(tarefa.get("pasta") or "") / "temp" / f"plano-{n}.md")[1])
    elif lido.get("entrega") == "sem_entrega":
        estado, motivo = "parou", "fechada sem entrega"
    elif not turnos:
        estado, motivo = ("pr_aberta", MERGE_DO_DEV) if pr else ("esperando", lido.get("espera"))
        if estado == "esperando" and falha:
            motivo = f"não abriu: {falha}"
    elif pr and (parada.get("livre") or parada.get("abrir")):
        estado, motivo = "pr_aberta", MERGE_DO_DEV
    elif tarefa.get("dono") == "dev":
        estado, motivo = "sua", "Sessão com você"
    elif parada.get("abrir"):
        estado, motivo = "liberar", "Esperando você liberar"
    elif parada.get("curto") and parada["curto"] != parada.get("motivo"):  # o `curto` é a pergunta da parada
        estado, motivo = "perguntou", parada["curto"]
    else:
        estado, motivo = "parou", parada.get("motivo") or None
    segundos = sum(t.get("fim", agora()) - t["inicio"] for t in turnos if "inicio" in t)
    return {"numero": n, "titulo": lido.get("titulo"), "estado": estado, "etapa": etapa or None,
            "etapas_puladas": puladas or [], "motivo": motivo,
            "gasto": round(max((t.get("custo") or 0 for t in turnos), default=0), 2),
            "teto": tarefa.get("teto") or opcoes.get("teto") or TETO, "minutos": int(segundos) // 60,
            "ultima_fala": fala, "passos": passos or {}, "relato": relato, "pr": pr}


def situacao_das_filas(raiz, so=None):
    """Todas as filas com escopo (ou só a pedida), do que está gravado: não consulta o GitHub nem grava nada. O que
    veio do GitHub sai da última leitura gravada; sem ela, vazio."""
    filas, ilegiveis = [], []
    pastas = {nome: raiz / nome for nome in ativas(raiz)}
    if not (raiz / "1").exists() and (le_json(raiz.parent / "fila.json") or {}).get("escopo"):
        pastas = {"1": raiz.parent, **pastas}  # a fila única da versão anterior, que só outro comando migra
    for nome, pasta in pastas.items():
        if so and nome != so:
            continue
        registro, estado, leitura = (le_firme(pasta / a) for a in ("fila.json", "gerente.json", "leitura.json"))
        try:
            if registro is None or estado is None:
                raise ValueError
            opcoes, gravadas = estado.get("opcoes") or {}, estado.get("tarefas") or {}
            lidas = (leitura or {}).get("tarefas")
            tarefas = [situacao_da_tarefa(n, gravadas.get(str(n)) or {}, (lidas or {}).get(str(n)) or {}, opcoes,
                                          (estado.get("falhas") or {}).get(str(n)))
                       for n in sorted(int(n) for n in (gravadas if lidas is None else lidas))]
            lida = hora(leitura["lida"]) if lidas is not None else None
            livre_ = bool(leitura["pode_encerrar"]) and all(t["estado"] != "rodando" for t in tarefas) if lida else None
            filas.append({"nome": nome, "limite": registro["limite"], "teto": opcoes.get("teto") or TETO,
                          "acompanhando": acompanhada(estado), "pode_encerrar": livre_, "leitura": lida,
                          "tarefas": tarefas})
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError, OSError):
            ilegiveis.append(nome)
    return {"versao": VERSAO_DA_SITUACAO, "filas": filas, "ilegiveis": ilegiveis}


def resultado_do_fim(saida):
    """O evento `result` do turno, procurado no fim da saída; sem ele ali, na saída inteira. None se não há."""
    try:
        with open(saida, "rb") as arquivo:
            arquivo.seek(0, os.SEEK_END)
            arquivo.seek(max(0, arquivo.tell() - FIM_DA_SAIDA))
            linhas = arquivo.read().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return None
    for linha in reversed(linhas):
        with contextlib.suppress(ValueError):
            evento = json.loads(linha)
            if isinstance(evento, dict) and evento.get("type") == "result":
                return evento
    return resultado_de(saida)[0]


def conversa_da_tarefa(raiz, n, so=None):
    """A conversa no formato de `conversa --json`, do que está gravado: o pedido e o resultado de cada turno, em
    ordem, e as mensagens que esperam entrega. Não consulta o GitHub nem grava nada. None se nenhuma fila (ou a
    pedida) abriu a tarefa."""
    nome = so or fila_da_tarefa(raiz, n)
    pasta = raiz / nome if nome else None
    if not nome and str(n) in ((le_json(raiz.parent / "gerente.json") or {}).get("tarefas") or {}):
        nome, pasta = "1", raiz.parent  # a fila única da versão anterior, que só outro comando migra
    estado = le_firme(pasta / "gerente.json") if pasta else {}
    if estado is None:
        encerra(2, f"estado do gerenciador ilegível: {pasta / 'gerente.json'}")
    tarefa = (estado.get("tarefas") or {}).get(str(n))
    if not isinstance(tarefa, dict):
        return None
    turnos, mensagens = tarefa.get("turnos") or [], []
    for i, turno in enumerate(turnos):
        k, saida = turno.get("k", i + 1), Path(turno.get("saida") or "")
        try:  # em bytes: o texto sai como entrou, sem troca de fim de linha
            pedido = saida.with_suffix(".pedido").read_bytes().decode("utf-8", errors="replace")
        except OSError:
            pedido = None
        # turno de antes deste campo: o primeiro é o pedido do programa e os outros, respostas do dev
        de = turno.get("de") or ("programa" if i == 0 else "dev")
        mensagens.append({"de": de, "texto": pedido, "quando": hora(turno.get("enviada") or turno["inicio"]),
                          "turno": k})
        if "fim" in turno:
            fim = resultado_do_fim(saida)
            mensagens.append({"de": "tarefa", "texto": str(fim.get("result") or "") if fim else None,
                              "quando": hora(turno["fim"]), "turno": k,
                              "erro": not fim or bool(fim.get("is_error")) or fim.get("subtype") != "success"})
    esperando = [{"texto": m["texto"], "quando": hora(m["quando"])} for m in tarefa.get("mensagens") or []]
    return {"versao": VERSAO_DA_CONVERSA, "numero": n, "fila": nome,
            "rodando": bool(turnos) and "fim" not in turnos[-1], "mensagens": mensagens, "esperando": esperando}


def numero_do_abrir(texto):
    """O número escrito como o portão o lê; com `+5` ou `5_0` ele não saberia de qual tarefa perguntar."""
    if not re.fullmatch(r"#?\d+", texto):
        raise argparse.ArgumentTypeError(f"número de issue inválido: {texto}")
    return numero(texto)


def argumentos():
    comum = argparse.ArgumentParser(add_help=False)
    # sem SUPPRESS, o padrão do subcomando apagaria o --base escrito antes dele
    comum.add_argument("--base", default=argparse.SUPPRESS)
    comum.add_argument("--queue", dest="fila", type=nome_de_fila, default=argparse.SUPPRESS)
    ap = argparse.ArgumentParser(parents=[comum], allow_abbrev=False)  # o portão não lê opção abreviada
    sub = ap.add_subparsers(dest="cmd")
    for nome in ("previa", "inicia"):
        p = sub.add_parser(nome, parents=[comum])
        p.add_argument("issues", nargs="+", type=numero)
        p.add_argument("--limit", dest="limite", type=positivo)
        if nome == "inicia":
            p.add_argument("--budget", dest="teto", type=valor_em_dolar)
            p.add_argument("--model", dest="modelo")
            p.add_argument("--effort", dest="esforco")
            p.add_argument("--plugin")
    sub.add_parser("inclui", parents=[comum]).add_argument("issues", nargs="+", type=numero)
    for nome in ("responde", "mensagem"):
        p = sub.add_parser(nome, parents=[comum])
        p.add_argument("issue", type=numero)
        p.add_argument("texto")
        p.add_argument("--budget", dest="teto", type=valor_em_dolar)
    for nome in ("abrir", "abrir-hello"):
        p = sub.add_parser(nome, parents=[comum], allow_abbrev=False)
        p.add_argument("issue", type=numero_do_abrir)
        p.add_argument("--budget", dest="teto", type=valor_em_dolar)
    for nome in ("sessao", "limpa", "libera"):
        p = sub.add_parser(nome, parents=[comum])
        p.add_argument("issue", type=numero)
        if nome == "sessao":
            p.add_argument("--para", action="store_true")
    for nome in ("acompanha", "encerra"):
        sub.add_parser(nome, parents=[comum])
    sub.add_parser("situacao", parents=[comum]).add_argument("--json", action="store_true", required=True)
    p = sub.add_parser("conversa", parents=[comum])
    p.add_argument("issue", type=numero)
    p.add_argument("--json", action="store_true", required=True)
    return ap.parse_args()


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    args = argumentos()
    if args.cmd in ("situacao", "conversa"):  # antes de escolher a fila: nem a migração da fila antiga é feita daqui
        comum = git("rev-parse", "--path-format=absolute", "--git-common-dir")
        if not comum:
            encerra(2, "rode dentro do repositório da tarefa")
        filas, so = pasta_do_git(comum) / "filas", getattr(args, "fila", None)
        if args.cmd == "situacao":
            dados = situacao_das_filas(filas, so)
        else:
            try:
                dados = conversa_da_tarefa(filas, args.issue, so)
            except (KeyError, TypeError, ValueError, AttributeError, OverflowError) as erro:
                encerra(2, f"não consegui ler a conversa de #{args.issue}: {erro!r}")
            if dados is None:
                encerra(1, f"#{args.issue} não foi aberta pelo programa")
        print(json.dumps(dados, ensure_ascii=False, indent=1))
        return
    raiz, nome, reservada = escolhe(args)
    if args.cmd is None and not nome and len(com_escopo := ativas(raiz)) > 1:
        lista_filas(raiz, com_escopo)
        return
    try:
        gerente = Gerente(getattr(args, "base", None), nome, raiz)
        roda(gerente, args)
    finally:
        if reservada and not (raiz / nome / "fila.json").exists():
            shutil.rmtree(raiz / nome, ignore_errors=True)  # o `inicia` que não gravou não deixa fila vazia


def roda(gerente, args):
    comandos = {
        "previa": lambda: gerente.previa(args.issues, args.limite),
        "inicia": lambda: gerente.inicia(args),
        "acompanha": gerente.acompanha,
        "responde": lambda: gerente.responde(args.issue, args.texto, args.teto),
        "mensagem": lambda: gerente.mensagem(args.issue, args.texto, args.teto),
        "abrir": lambda: gerente.pode_abrir(args.issue, args.teto),
        "abrir-hello": lambda: gerente.abrir_com_hello(args.issue, args.teto),
        "sessao": lambda: gerente.sessao(args.issue, args.para),
        "limpa": lambda: gerente.limpa_uma(args.issue),
        "inclui": lambda: gerente.inclui(args.issues),
        "libera": lambda: gerente.libera(args.issue),
        "encerra": gerente.fecha,
        None: gerente.inicio,
    }
    comandos[args.cmd]()


if __name__ == "__main__":
    principal()
