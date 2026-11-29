"""Resume uma rodada: ferramentas usadas, prints abertos, negações, tokens e o relatório.

Uso: python le_rodada.py <arquivo.jsonl> [--sem-relatorio]
"""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
eventos = [json.loads(x) for x in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines() if x.startswith("{")]
for e in eventos:
    if e.get("type") == "system" and e.get("subtype") == "init":
        print("modelo:", e.get("model"), "| plugins:", [(p.get("name"), p.get("path")) for p in e.get("plugins", [])])
    if e.get("type") == "assistant":
        for b in e["message"]["content"]:
            if b.get("type") == "tool_use":
                i = b["input"]
                alvo = i.get("file_path") or i.get("command") or i.get("pattern") or ""
                print(" ", b["name"], str(alvo).replace("\n", " ")[:170])
    if e.get("type") == "user" and isinstance(e["message"]["content"], list):
        for b in e["message"]["content"]:
            if b.get("type") == "tool_result" and b.get("is_error"):
                print("    ERRO:", str(b.get("content"))[:200])
fim = next(e for e in reversed(eventos) if e.get("type") == "result")
for modelo, u in fim.get("modelUsage", {}).items():
    print(modelo, {k: u[k] for k in ("inputTokens", "outputTokens", "cacheReadInputTokens",
                                     "cacheCreationInputTokens", "costUSD") if k in u})
print("negadas:", [d.get("tool_input", {}).get("command", d.get("tool_name")) for d in fim.get("permission_denials", [])])
if "--sem-relatorio" not in sys.argv:
    print("\n----- RELATÓRIO -----\n" + str(fim.get("result")))
