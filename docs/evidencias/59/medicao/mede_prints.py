"""Quanto o contexto cresceu nos pedidos que trouxeram prints, e quanto isso passa do estimado.

Uso: python mede_prints.py <pasta com os .jsonl> <rodada> [rodada...]
Contexto de um pedido = entrada + cache lido + cache criado. O crescimento depois de um Read de PNG,
menos a saída do pedido que o chamou, é o que as imagens (e o resultado do Read) ocuparam.
"""
import json
import math
import struct
import sys
from pathlib import Path

pasta, *rodadas = sys.argv[1:]
for nome in rodadas:
    pedidos, prints = {}, {}
    ordem = []
    for linha in (Path(pasta) / f"{nome}.jsonl").read_text(encoding="utf-8").splitlines():
        if not linha.startswith("{"):
            continue
        e = json.loads(linha)
        if e.get("type") != "assistant":
            continue
        m = e["message"]
        if m["id"] not in pedidos:
            ordem.append(m["id"])
        u = m["usage"]
        pedidos[m["id"]] = u["input_tokens"] + u["cache_read_input_tokens"] + u["cache_creation_input_tokens"]
        for b in m["content"]:
            if b.get("type") == "tool_use" and str(b["input"].get("file_path", "")).endswith(".png"):
                prints.setdefault(m["id"], []).append(Path(b["input"]["file_path"]))
    abertos = [p for lista in prints.values() for p in lista]
    estimado = 0
    for p in abertos:
        largura, altura = struct.unpack(">II", p.read_bytes()[16:24])
        estimado += math.ceil(largura / 28) * math.ceil(altura / 28)
    ids = list(prints)
    if not ids:
        print(f"{nome}: nenhum print")
        continue
    antes = pedidos[ids[0]]
    depois = pedidos[ordem[ordem.index(ids[-1]) + 1]]
    print(f"{nome}: {len(abertos)} prints em {len(ids)} pedido(s); contexto {antes} -> {depois} "
          f"(+{depois - antes}); imagens pela fórmula: {estimado}")
