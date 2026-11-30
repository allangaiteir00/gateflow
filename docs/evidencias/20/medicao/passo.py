"""Um turno do dev numa sessão do CLI com o plugin do worktree: python passo.py <nome> <repo> <plugin> <pedido> [sessão]."""
import json
import os
import subprocess
import sys
from pathlib import Path

TETO_TOTAL, TETO_PASSO, JA_GASTO = 6.0, 1.5, 0.21  # JA_GASTO: a sonda do memory: project
aqui = Path(__file__).resolve().parent
nome, repo, plugin, pedido = sys.argv[1:5]
sessao = sys.argv[5] if len(sys.argv) > 5 else None
livro = aqui / "gastos.jsonl"
antes = [json.loads(x) for x in livro.read_text(encoding="utf-8").splitlines()] if livro.is_file() else []
# o custo que o CLI devolve numa sessão retomada é o acumulado dela: vale o maior por sessão
por_sessao = {}
for x in antes:
    por_sessao[x["sessao"]] = max(por_sessao.get(x["sessao"], 0.0), x["usd"])
gasto = JA_GASTO + sum(por_sessao.values())
if gasto >= TETO_TOTAL:
    raise SystemExit(f"teto atingido: US$ {gasto:.2f}")
env = {k: v for k, v in os.environ.items() if not k.upper().startswith("CLAUDE")}
env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] = "1"
cmd = [os.environ["CLAUDE_CODE_EXECPATH"], "-p", pedido, "--plugin-dir", plugin, "--setting-sources", "project,local",
       "--model", "claude-sonnet-5-5", "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
       "--max-budget-usd", f"{min(TETO_PASSO, TETO_TOTAL - gasto):.2f}", "--add-dir", plugin,
       "--allowedTools", "Agent", "Task", "Skill", "ToolSearch", "Read", "Grep", "Glob", "Edit", "Write",
       "Bash(git:*)", "Bash(python:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(mkdir:*)", "Bash(cp:*)",
       "--disallowedTools", "PowerShell", f"Edit({plugin}/**)"]
if sessao:
    cmd += ["--resume", sessao]
r = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                   stdin=subprocess.DEVNULL, timeout=590)
(aqui / f"{nome}.jsonl").write_text(r.stdout, encoding="utf-8")
for linha in r.stdout.splitlines():
    try:
        e = json.loads(linha)
    except ValueError:
        continue
    if e.get("type") == "system" and e.get("subtype") == "init":
        print("plugins:", [(p.get("name"), p.get("path", "")[-30:]) for p in e.get("plugins", [])
                           if not p.get("name", "").startswith("cc-plugin")])
    corpo = e.get("message", {}).get("content") if isinstance(e.get("message"), dict) else None
    for c in corpo if isinstance(corpo, list) else []:
        quem = "  sub" if e.get("parent_tool_use_id") else "main"
        if c.get("type") == "tool_use" and not e.get("parent_tool_use_id"):
            print(quem, "->", c["name"], json.dumps(c.get("input"), ensure_ascii=False)[:150])
    if e.get("type") == "result":
        usd = e.get("total_cost_usd") or 0.0
        uso = {m: round(v.get("costUSD", 0), 4) for m, v in (e.get("modelUsage") or {}).items()}
        with livro.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"passo": nome, "usd": usd, "porModelo": uso, "sessao": e.get("session_id")}) + "\n")
        print("RESULTADO:", e.get("subtype"), "| US$", round(usd, 4), uso, "| turnos", e.get("num_turns"),
              "| sessão", e.get("session_id"))
        print("negados:", [(d.get("tool_name"), str(d.get("tool_input"))[:100]) for d in e.get("permission_denials", [])])
        print(e.get("result", "")[:3500])
print(f"gasto total antes deste passo: US$ {gasto:.2f}")
if r.returncode:
    print("código", r.returncode, r.stderr[-1500:])
