"""Contexto inicial das conversas deste projeto: o que o primeiro pedido já carrega. Lê ~/.claude/projects.

  python context.py [--ultimas N]

Rodar na pasta do projeto; os worktrees em .claude/worktrees entram. A conversa atual sempre aparece.
Não imprime conteúdo de conversa.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--ultimas", type=int, default=5)
a = ap.parse_args()


def apelido(caminho):
    """Nome da pasta que o Claude Code dá às conversas de um caminho."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(caminho)).lower()


def primeiro_pedido(arquivo):
    for linha in arquivo.open(encoding="utf-8", errors="ignore"):
        try:
            e = json.loads(linha)
            if e.get("type") != "assistant" or e.get("isSidechain"):
                continue
            m = e["message"]
            u = m["usage"]
            tokens = sum(u.get(c) or 0 for c in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
            quando = datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).astimezone()
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
        if tokens:
            return {"id": m.get("id") or arquivo.stem, "tokens": tokens, "quando": quando,
                    "onde": e.get("entrypoint") or "?", "modelo": m.get("model") or "?"}
    return None


git = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True,
                     text=True, encoding="utf-8")
raiz = Path(git.stdout.strip()).parent if git.returncode == 0 else Path.cwd()
projeto, aqui = apelido(raiz), apelido(Path.cwd())
atual = os.environ.get("CLAUDE_CODE_SESSION_ID")

# cópia de uma conversa (outra pasta ou bifurcação) repete o primeiro pedido: conta uma vez, a atual na frente
conversas = {}
arquivos = (Path.home() / ".claude/projects").glob("*/*.jsonl")
for f in sorted(arquivos, key=lambda f: f.stem != atual):
    pasta = f.parent.name.lower()
    if f.stem != atual and pasta not in (projeto, aqui) and not pasta.startswith(projeto + "--claude-worktrees-"):
        continue
    p = primeiro_pedido(f)
    if p:
        conversas.setdefault(p["id"], p | {"conversa": f.stem})

ordem = sorted(conversas.values(), key=lambda c: c["quando"], reverse=True)
mostra = [c for i, c in enumerate(ordem) if i < a.ultimas or c["conversa"] == atual]
print(f"## Contexto inicial: {raiz.name}\n")
if atual and not any(c["conversa"] == atual for c in mostra):
    print("A conversa atual não foi encontrada.")
if not mostra:
    print("Nenhuma conversa deste projeto com pedido registrado.")
    sys.exit(0)
print("| conversa | quando | onde | modelo | tokens |\n|---|---|---|---|---|")
for c in mostra:
    marca = " (esta)" if c["conversa"] == atual else ""
    tokens = f"{c['tokens']:,}".replace(",", ".")
    print(f"| {c['conversa'][:8]}{marca} | {c['quando']:%Y-%m-%d %H:%M} | {c['onde']} | {c['modelo']} | {tokens} |")
print("\nTokens do primeiro pedido (entrada, cache escrito e cache lido): o que já estava carregado, mais a "
      "primeira mensagem.")
