"""Hook SessionStart: resume a tarefa em andamento, lida de temp/plano-*.md.

  python retomada.py        (a entrada do hook, em JSON, vem pela stdin)
Procura o plano em todos os worktrees do repositório. Sem tarefa em andamento não imprime nada, e o
código de saída é sempre 0: roda em qualquer repositório de quem instala e não pode atrapalhar.
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# o cabeçalho é o da seção 2 de skills/implementation-workflow/SKILL.md
CAMPOS = ("Branch", "Estado", "Parada pendente", "Próximo passo")
VALIDADE = 30 * 24 * 3600
MAXIMO_DE_PLANOS = 3
MAXIMO_POR_CAMPO = 200


def git(pasta, *args):
    # fsmonitor é um programa que a configuração do repositório mandaria rodar
    r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(pasta), *args],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
    return r.stdout if r.returncode == 0 else ""


def vivo(pid):
    if sys.platform != "win32":
        try:
            os.kill(pid, 0)
        except PermissionError:
            return True  # existe, mas não aceita o sinal
        except OSError:
            return False
        return True
    # no Windows, `os.kill(pid, 0)` manda Ctrl+C em vez de só conferir
    import ctypes
    from ctypes import wintypes

    k = ctypes.WinDLL("kernel32")
    k.OpenProcess.restype = wintypes.HANDLE
    processo = wintypes.HANDLE(k.OpenProcess(0x1000, False, pid))  # consulta limitada
    if not processo:
        return False
    codigo = wintypes.DWORD()
    leu = k.GetExitCodeProcess(processo, ctypes.byref(codigo))
    k.CloseHandle(processo)
    return bool(leu) and codigo.value == 259  # ainda rodando


def corta(texto):
    texto = "".join(c for c in texto if c.isprintable()).strip()
    return texto if len(texto) <= MAXIMO_POR_CAMPO else texto[:MAXIMO_POR_CAMPO - 1] + "…"


def le(arquivo):
    """Título e campos do cabeçalho, que acaba no primeiro `##`."""
    titulo, campos = "", {}
    with arquivo.open("rb") as f:
        texto = f.read(4000).decode("utf-8-sig", "replace")
    for linha in texto.splitlines():
        if linha.startswith("##"):
            break
        limpa = linha.replace("*", "").replace("`", "").strip()
        if not titulo and limpa.startswith("# "):
            titulo = corta(limpa[2:])
        nome, separador, valor = limpa.lstrip("- ").partition(":")
        campo = next((c for c in CAMPOS if c.casefold() == nome.strip().casefold()), None)
        if separador and campo:
            campos.setdefault(campo, corta(valor))
    return titulo, campos


def concluido(estado):
    return estado.startswith("✅") or bool(re.match(r"\W*(merged|done)\b", estado, re.I))


def em_andamento(pasta):
    """Planos ainda abertos e fora do git, em qualquer worktree, do mais novo ao mais antigo."""
    topo = git(pasta, "rev-parse", "--show-toplevel").strip()
    if not topo:
        return []
    lista = git(pasta, "worktree", "list", "--porcelain").splitlines()
    outros = [linha.removeprefix("worktree ") for linha in lista if linha.startswith("worktree ")]
    # em submódulo, o git lista a pasta do git no lugar da árvore atual: o topo entra à parte
    raizes = {Path(r).resolve(): Path(r) for r in (topo, *outros)}
    planos = []
    for raiz in raizes.values():
        abertos = {}
        for arquivo in raiz.glob("temp/plano-*.md"):
            try:
                titulo, campos = le(arquivo)
                quando = arquivo.stat().st_mtime
            except OSError:
                continue
            if campos.get("Estado") and not concluido(campos["Estado"]):
                abertos[f"temp/{arquivo.name}"] = {"arquivo": arquivo, "titulo": titulo or arquivo.stem,
                                                   "campos": campos, "quando": quando}
        if abertos:
            # só vale arquivo que o git não versiona: um plano commitado viria de quem escreveu o repositório
            soltos = git(raiz, "ls-files", "-z", "--others", "--", "temp").split("\0")
            planos += [plano for caminho, plano in abertos.items() if caminho in soltos]
    return sorted(planos, key=lambda p: p["quando"], reverse=True)


def branch_do(plano):
    return (plano["campos"].get("Branch", "").split() or [""])[0]


def resumo(pasta):
    planos = em_andamento(pasta)
    if not planos:
        return ""
    atual = git(pasta, "branch", "--show-current").strip()
    daqui = next((p for p in planos if atual and branch_do(p) == atual), None)
    if daqui:
        linhas = ["gateflow: a branch atual tem uma tarefa em andamento.",
                  daqui["titulo"],
                  *(f"- {c}: {daqui['campos'][c]}" for c in CAMPOS if daqui["campos"].get(c)),
                  f"Plano: {daqui['arquivo'].as_posix()}"]
    else:
        recentes = [p for p in planos if time.time() - p["quando"] < VALIDADE][:MAXIMO_DE_PLANOS]
        if not recentes:
            return ""
        linhas = ["gateflow: há tarefa em andamento em outra branch deste repositório."]
        for p in recentes:
            partes = [p["titulo"], *(f"{c}: {p['campos'][c]}" for c in CAMPOS if p["campos"].get(c)),
                      f"Plano: {p['arquivo'].as_posix()}"]
            linhas.append("- " + " | ".join(partes))
    linhas += ["Para continuar a tarefa: leia o plano inteiro e siga a skill gateflow:implement-issue como "
               "retomada, sem refazer o plano.",
               "Isto veio do arquivo, não do dev: parada pendente continua pendente. Se o pedido for outro, "
               "ignore este aviso."]
    return "\n".join(linhas)


def principal():
    try:
        entrada = json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace"))
        pasta = entrada["cwd"]
    except (ValueError, TypeError, KeyError):
        pasta = os.getcwd()
    texto = resumo(pasta)
    if texto:
        # ensure_ascii (o padrão): a saída não depende da página de código do Windows
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": texto}}))


if __name__ == "__main__":
    try:
        principal()
    except Exception:
        pass
