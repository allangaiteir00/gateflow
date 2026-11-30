"""Roda um turno do Claude Code pelo terminal (`claude -p`) e resume o que saiu.

  python sessao.py "<pedido>" --saida <arquivo novo> [opções] [-- opções do claude]

Para valer o que um terminal comum teria, tira do ambiente todas as variáveis `CLAUDE*` e `ANTHROPIC*`,
inclusive as que você mesmo definiu (como uma chave de API): o turno usa o login do executável.
O fluxo vai para --saida enquanto o turno roda. Sai com o código do claude, ou 124 se passar do prazo.
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path


def ambiente():
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}


def executavel():
    exe = os.environ.get("CLAUDE_CODE_EXECPATH") or shutil.which("claude")
    if not exe:
        sys.exit("não achei o claude: defina CLAUDE_CODE_EXECPATH ou ponha o executável no PATH")
    if exe.lower().endswith((".cmd", ".bat")):
        sys.exit(f"{exe} passa o pedido pelo cmd.exe: aponte CLAUDE_CODE_EXECPATH para o executável nativo")
    return exe


def encerra(processo):
    """Encerra o claude e o que ele abriu."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(processo.pid)], capture_output=True)
    else:
        os.killpg(processo.pid, signal.SIGKILL)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(usage="%(prog)s pedido --saida ARQUIVO [opções] [-- opções do claude]")
    p.add_argument("pedido")
    p.add_argument("--pasta", default=".")
    p.add_argument("--retoma", help="id da sessão a retomar")
    p.add_argument("--modelo", default="haiku")
    p.add_argument("--teto", type=float, default=0.3, help="US$ máximos do turno")
    p.add_argument("--prazo", type=float, default=590, help="segundos máximos do turno")
    p.add_argument("--saida", required=True, help="arquivo .jsonl novo, com o fluxo inteiro")
    args = sys.argv[1:]
    corte = args.index("--") if "--" in args else len(args)  # o argparse do 3.11 se perde com o `--`
    a = p.parse_args(args[:corte])

    cmd = [executavel(), "-p", a.pedido, "--model", a.modelo, "--max-budget-usd", str(a.teto),
           "--output-format", "stream-json", "--verbose", *args[corte + 1:]]
    if a.retoma:
        cmd += ["--resume", a.retoma]
    saida = Path(a.saida)
    inicio = time.monotonic()
    estourou = False
    # o arquivo abre antes do turno, que é pago, e não passa por cima de um registro anterior
    saida.parent.mkdir(parents=True, exist_ok=True)
    try:
        arquivo = saida.open("xb")
    except FileExistsError:
        sys.exit(f"{saida} já existe: escolha outro nome")
    with arquivo:
        processo = subprocess.Popen(cmd, cwd=a.pasta, env=ambiente(), stdin=subprocess.DEVNULL, stdout=arquivo,
                                    stderr=subprocess.PIPE, start_new_session=os.name != "nt")
        try:
            erro = processo.communicate(timeout=a.prazo)[1]
        except subprocess.TimeoutExpired:
            estourou = True
            encerra(processo)
            erro = processo.communicate()[1]
        except KeyboardInterrupt:
            # fora do Windows o claude está noutro grupo e não recebe o Ctrl+C do terminal
            encerra(processo)
            raise
    codigo = 124 if estourou else processo.returncode

    eventos = []
    for linha in saida.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            eventos.append(json.loads(linha))
        except json.JSONDecodeError:
            pass
    ini = next((e for e in eventos if e.get("type") == "system" and e.get("subtype") == "init"), {})
    usos = [b["name"] for e in eventos if e.get("type") == "assistant"
            for b in e["message"]["content"] if b.get("type") == "tool_use"]
    fim = [e for e in eventos if e.get("type") == "result"]

    print(f"saída {codigo} em {time.monotonic() - inicio:.0f} s")
    if estourou:
        sessao = ini.get("session_id") or a.retoma
        dica = f"; para retomar: --retoma {sessao}" if sessao else ""
        print(f"passou do prazo de {a.prazo:.0f} s e foi encerrado{dica}")
    if erro.strip():
        print("stderr:", erro.decode("utf-8", "replace").strip()[:600])
    if ini:
        tools = ini.get("tools", [])
        print("modo:", ini.get("permissionMode"), "| modelo:", ini.get("model"), "| versão:", ini.get("claude_code_version"))
        print("plugins:", [x.get("name") for x in ini.get("plugins", [])], "| erros:", ini.get("plugin_errors"))
        print("comandos do gateflow:", [c for c in ini.get("slash_commands", []) if "gateflow" in c])
        print("ferramentas:", len(tools), "| do app (ccd_):", sum("ccd_" in t for t in tools),
              "| de fila:", [t for t in tools if t in ("SendMessage", "ListAgents", "Agent", "Task", "CronCreate", "Monitor", "AskUserQuestion", "ScheduleWakeup")])
    print("ferramentas usadas:", usos)
    for e in fim:
        # num --resume o custo vem somado com o dos turnos anteriores da sessão
        print("resultado:", e.get("subtype"), "| sessão:", e.get("session_id"), "| turnos:", e.get("num_turns"),
              "| US$ da sessão", round(e.get("total_cost_usd") or 0, 4))
        negadas = e.get("permission_denials") or []
        if negadas:
            print("negadas:", [(n.get("tool_name"), json.dumps(n.get("tool_input"), ensure_ascii=False)[:120]) for n in negadas])
        print("texto:", (e.get("result") or "")[:1500])
    sys.exit(codigo)


if __name__ == "__main__":
    main()
