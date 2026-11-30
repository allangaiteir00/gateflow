"""Roda um turno do Claude Code pelo terminal (`claude -p`) e resume o que saiu.

Tira do ambiente as variáveis do app desktop, para valer o que um terminal comum teria.
"""

import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time


def ambiente():
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("pedido")
    p.add_argument("--pasta", default=".")
    p.add_argument("--retoma", help="id da sessão a retomar")
    p.add_argument("--modelo", default="haiku")
    p.add_argument("--teto", type=float, default=0.3, help="US$ máximos do turno")
    p.add_argument("--saida", required=True, help="arquivo .jsonl com o fluxo inteiro")
    p.add_argument("extra", nargs="*", help="opções repassadas ao claude, depois de --")
    a = p.parse_args()

    exe = os.environ.get("CLAUDE_CODE_EXECPATH") or shutil.which("claude")
    cmd = [exe, "-p", a.pedido, "--model", a.modelo, "--max-budget-usd", str(a.teto),
           "--output-format", "stream-json", "--verbose", *a.extra]
    if a.retoma:
        cmd += ["--resume", a.retoma]
    inicio = time.monotonic()
    r = subprocess.run(cmd, cwd=a.pasta, env=ambiente(), stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=590)
    pathlib.Path(a.saida).write_text(r.stdout, encoding="utf-8")

    eventos = []
    for linha in r.stdout.splitlines():
        try:
            eventos.append(json.loads(linha))
        except json.JSONDecodeError:
            pass
    ini = next((e for e in eventos if e.get("type") == "system" and e.get("subtype") == "init"), {})
    usos = [b["name"] for e in eventos if e.get("type") == "assistant"
            for b in e["message"]["content"] if b.get("type") == "tool_use"]
    fim = [e for e in eventos if e.get("type") == "result"]

    print(f"saída {r.returncode} em {time.monotonic() - inicio:.0f} s")
    if r.stderr.strip():
        print("stderr:", r.stderr.strip()[:600])
    if ini:
        tools = ini.get("tools", [])
        print("modo:", ini.get("permissionMode"), "| modelo:", ini.get("model"), "| versão:", ini.get("claude_code_version"))
        print("plugins:", [x.get("name") for x in ini.get("plugins", [])], "| erros:", ini.get("plugin_errors"))
        print("comandos do gateflow:", [c for c in ini.get("slash_commands", []) if "gateflow" in c])
        print("ferramentas:", len(tools), "| do app (ccd_):", sum("ccd_" in t for t in tools),
              "| de fila:", [t for t in tools if t in ("SendMessage", "ListAgents", "Agent", "Task", "CronCreate", "Monitor", "AskUserQuestion", "ScheduleWakeup")])
    print("ferramentas usadas:", usos)
    for e in fim:
        print("resultado:", e.get("subtype"), "| sessão:", e.get("session_id"), "| turnos:", e.get("num_turns"),
              "| US$", round(e.get("total_cost_usd") or 0, 4))
        negadas = e.get("permission_denials") or []
        if negadas:
            print("negadas:", [(n.get("tool_name"), json.dumps(n.get("tool_input"), ensure_ascii=False)[:120]) for n in negadas])
        print("texto:", (e.get("result") or "")[:1500])


if __name__ == "__main__":
    main()
