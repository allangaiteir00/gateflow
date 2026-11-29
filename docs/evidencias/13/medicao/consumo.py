"""Consumo de uma execução do eval, por transcrição: requisições, contexto, tokens e US$ a preço de tabela.

  python docs/evidencias/13/medicao/consumo.py PASTA_BRUTA [--texto]

--texto imprime também as ferramentas chamadas e o último texto de cada transcrição.
"""

import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
# US$ por milhão: entrada, saída, cache 5 min, cache 1 h, cache lido (os mesmos de tools/evaluate.py)
PRECO = {"sonnet-5-5": (2, 10, 2.5, 4, 0.1), "opus-5-5": (4, 20, 5, 8, 0.2), "haiku-5-5": (0.1, 0.5, 0.125, 0.2, 0.01)}


def transcricoes(bruto):
    """(nome, eventos) da conversa principal e de cada subagente."""
    for f in sorted((Path(bruto) / "transcricoes").glob("*.jsonl")):
        if f.name.endswith("trace.jsonl"):
            continue
        eventos = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x]
        yield ("subagente" if "subagents" in f.name else "principal"), eventos


def mede(eventos):
    vistas, soma = {}, {"requisicoes": 0, "entrada": 0, "saida": 0, "cache_escrito": 0, "cache_lido": 0, "usd": 0.0,
                        "contexto_inicial": 0, "contexto_final": 0, "modelos": set()}
    for e in eventos:
        m = e.get("message") or {}
        if e.get("type") == "assistant" and m.get("usage"):
            # a mesma resposta aparece uma vez por bloco; a última linha traz a saída completa
            vistas[m.get("id")] = m
    for m in vistas.values():
        u = m["usage"]
        v = [u.get(k) or 0 for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                     "cache_read_input_tokens")]
        h1 = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
        p = next((p for k, p in PRECO.items() if k in m["model"]), None)
        if not p:
            # resposta sintética de erro, sem consumo cobrado
            continue
        soma["requisicoes"] += 1
        for k, x in zip(("entrada", "saida", "cache_escrito", "cache_lido"), v, strict=True):
            soma[k] += x
        soma["usd"] += (v[0] * p[0] + v[1] * p[1] + (v[2] - h1) * p[2] + h1 * p[3] + v[3] * p[4]) / 1e6
        contexto = v[0] + v[2] + v[3]
        soma["contexto_inicial"] = soma["contexto_inicial"] or contexto
        soma["contexto_final"] = contexto
        soma["modelos"].add(m["model"])
    soma["usd"] = round(soma["usd"], 6)
    soma["modelos"] = sorted(soma["modelos"])
    return soma


def blocos(e):
    c = (e.get("message") or {}).get("content")
    return c if isinstance(c, list) else []


if __name__ == "__main__":
    for nome, eventos in transcricoes(sys.argv[1]):
        print(nome, json.dumps(mede(eventos), ensure_ascii=False))
        if "--texto" in sys.argv:
            ultimo = ""
            for e in eventos:
                if e.get("type") != "assistant":
                    continue
                for x in blocos(e):
                    if x.get("type") == "tool_use":
                        dado = x.get("input") or {}
                        resumo = dado.get("command") or dado.get("file_path") or dado.get("skill") or dado
                        print("   ", x["name"], str(resumo).replace("\n", " ")[:150])
                        if x["name"] == "SubagentHandback":
                            ultimo = str(dado.get("message"))
                    elif x.get("type") == "text" and x["text"].strip():
                        ultimo = x["text"]
            print("--- último texto:\n" + ultimo + "\n")
