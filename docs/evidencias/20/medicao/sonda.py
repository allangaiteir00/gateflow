"""Roda o CLI sem as variáveis da sessão que chama, no repositório descartável, e resume o stream."""
import json
import os
import subprocess
import sys
from pathlib import Path

aqui = Path(__file__).resolve().parent
nome, teto, pedido = sys.argv[1], sys.argv[2], sys.argv[3]
env = {k: v for k, v in os.environ.items() if not k.upper().startswith("CLAUDE")}
cmd = [os.environ["CLAUDE_CODE_EXECPATH"], "-p", pedido, "--plugin-dir", str(aqui / "plugin"),
       "--setting-sources", "project,local", "--model", "claude-sonnet-5-5", "--output-format", "stream-json",
       "--verbose", "--permission-mode", "default", "--max-budget-usd", teto,
       "--allowedTools", "Agent", "Task", "Read", "Grep", "Glob", "Bash(git diff:*)", "Bash(git log:*)",
       "Bash(git show:*)", "Bash(git status:*)"]
r = subprocess.run(cmd, cwd=aqui / "repo", env=env, capture_output=True, text=True, encoding="utf-8",
                   errors="replace", stdin=subprocess.DEVNULL, timeout=540)
(aqui / f"{nome}.jsonl").write_text(r.stdout, encoding="utf-8")
for linha in r.stdout.splitlines():
    try:
        e = json.loads(linha)
    except ValueError:
        continue
    if e.get("type") == "system" and e.get("subtype") == "init":
        print("init plugins:", [p.get("name") for p in e.get("plugins", [])], "| versão:", e.get("claude_code_version"),
              "| memory_paths:", e.get("memory_paths"))
    corpo = e.get("message", {}).get("content") if isinstance(e.get("message"), dict) else None
    for c in corpo if isinstance(corpo, list) else []:
        quem = "sub" if e.get("parent_tool_use_id") else "main"
        if c.get("type") == "tool_use":
            print(quem, "->", c["name"], json.dumps(c.get("input"), ensure_ascii=False)[:260])
        elif c.get("type") == "tool_result" and c.get("is_error"):
            print(quem, "erro:", json.dumps(c.get("content"), ensure_ascii=False)[:300])
    if e.get("type") == "result":
        print("RESULTADO:", e.get("subtype"), "| US$", e.get("total_cost_usd"), "| negados:",
              [(d.get("tool_name"), d.get("tool_input", {}).get("file_path")) for d in e.get("permission_denials", [])])
        print(e.get("result", "")[:2500])
if r.returncode:
    print("código", r.returncode, r.stderr[-1500:])
