"""Resume o ensaio de uma variante: custo e tokens do resultado de cada turno, as chamadas ao gerente e as
listas gravadas. O custo do segundo turno vem somado com o do primeiro (decisão 0008)."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
base = Path(sys.argv[1])
resumo = {"variante": base.name, "turnos": []}
for arquivo in sorted(base.glob("turno-*.jsonl")):
    final, ferramentas = None, {}
    for linha in arquivo.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            evento = json.loads(linha)
        except ValueError:
            continue
        if not isinstance(evento, dict):
            continue
        if evento.get("type") == "assistant":
            for parte in evento["message"].get("content", []):
                if parte.get("type") == "tool_use":
                    ferramentas[parte["name"]] = ferramentas.get(parte["name"], 0) + 1
        if evento.get("type") == "result":
            final = evento
    if not final:
        resumo["turnos"].append({"arquivo": arquivo.name, "erro": "sem resultado"})
        continue
    uso = final.get("usage", {})
    resumo["turnos"].append({
        "arquivo": arquivo.name, "tipo": final.get("subtype"), "custo_da_sessao_usd": final.get("total_cost_usd"),
        "pedidos_ao_modelo": final.get("num_turns"), "ferramentas": ferramentas,
        "tokens": {k: uso.get(k) for k in ("input_tokens", "cache_creation_input_tokens",
                                           "cache_read_input_tokens", "output_tokens")},
        "texto_final": (final.get("result") or "")[:600]})
chamadas = base / "plugin" / "tools" / "chamadas.log"
resumo["chamadas_ao_gerente"] = chamadas.read_text(encoding="utf-8").splitlines() if chamadas.exists() else []
listas = base / "listas.jsonl"
linhas = listas.read_text(encoding="utf-8").splitlines() if listas.exists() else []
resumo["listas_gravadas"] = len(linhas)
resumo["ultima_lista"] = json.loads(linhas[-1]) if linhas else None
(base / "resultado.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(resumo, ensure_ascii=False, indent=1))
