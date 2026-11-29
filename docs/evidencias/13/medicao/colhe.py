"""Completa as linhas de resultados/<caso>.json com o que está no bruto de cada execução. Não gasta nada.

  python docs/evidencias/13/medicao/colhe.py PASTA_COM_OS_BRUTOS

Para cada execução: consumo por transcrição, custo da fase, testes escondidos e resposta final. A fase é o
que vem depois do histórico: as requisições da conversa principal posteriores à primeira que recebe as oito
partes lidas (ela fica de fora, porque paga a gravação do histórico), mais todos os subagentes.
"""

import json
import re
import sys
from pathlib import Path

import consumo

PARTES = 8
HISTORICO = re.compile(r"temp/historico/parte-(\d)\.md$")


def fase_da_principal(eventos):
    """Eventos das requisições depois da que recebe o histórico completo; None se ele não chegou inteiro."""
    pedidas, recebidas, absorve, depois = {}, set(), None, []
    for e in eventos:
        m = e.get("message") or {}
        for bloco in consumo.blocos(e):
            if bloco.get("type") == "tool_use":
                r = HISTORICO.search(str((bloco.get("input") or {}).get("file_path") or ""))
                if r:
                    pedidas[bloco["id"]] = r[1]
            elif bloco.get("type") == "tool_result" and bloco.get("tool_use_id") in pedidas:
                recebidas.add(pedidas[bloco["tool_use_id"]])
        if e.get("type") != "assistant" or not m.get("usage") or len(recebidas) < PARTES:
            continue
        # resposta sintética de erro não tem consumo e não absorve nada
        if absorve is None and sum(v for k, v in m["usage"].items() if k.endswith("input_tokens")):
            absorve = m["id"]
        elif m["id"] != absorve:
            depois.append(e)
    return None if absorve is None else depois


def grupos(bruto):
    """Transcrições de cada execução guardada, na ordem em que as execuções começaram."""
    por_execucao = {}
    for f in sorted((bruto / "transcricoes").glob("*.jsonl")):
        if f.name.endswith("trace.jsonl"):
            continue
        execucao = re.search(r"(\w{6})__config", f.name)[1]
        eventos = [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x]
        por_execucao.setdefault(execucao, []).append(("subagente" if "subagents" in f.name else "principal", eventos))
    return sorted(por_execucao.values(), key=lambda g: min(e.get("timestamp", "9") for _, ev in g for e in ev))


def completa(linhas, bruto):
    """Preenche as linhas que vieram deste bruto (a pasta de uma chamada do eval)."""
    destas = sorted((x for x in linhas if x["bruto"] == bruto.name), key=lambda x: x["execucao"])
    runs = json.loads((bruto / "aggregate-result.json").read_text(encoding="utf-8"))["cases"][0]["arms"]["with"]
    for x, run, grupo in zip(destas, runs, grupos(bruto), strict=True):
        if abs((run.get("costUsd") or 0) - x["usd"]) > 1e-5:
            raise SystemExit(f"{bruto.name}: a ordem das execuções não bate com os custos")
        x["outros"] = {"durationSeconds": run.get("durationSeconds"), "turns": run.get("turns")}
        x["consumo"], fase, final = {}, 0.0, ""
        for nome, eventos in grupo:
            m = consumo.mede(eventos)
            x["consumo"].setdefault(nome, []).append(m)
            if nome == "subagente":
                fase += m["usd"]
                continue
            textos = [b["text"] for e in eventos if e.get("type") == "assistant" for b in consumo.blocos(e)
                      if b.get("type") == "text" and b["text"].strip()]
            final = textos[-1] if textos else ""
            depois = fase_da_principal(eventos)
            if depois is not None:
                parte = consumo.mede(depois)
                fase += parte["usd"]
                x["requisicoes_da_fase_na_principal"] = parte["requisicoes"]
        x["usd_da_fase"] = None if x["erro"] else round(fase, 6)
        x["resposta_final"] = re.sub(r"/srv/gateflow-evals/\S*?/(home/cwd|plugin)/", "", final)
    # o bruto guarda os testes numerados por pasta; com uma execução por chamada, o arquivo é dela
    testes = sorted(bruto.glob("escondidos-*.json"))
    if testes and len(destas) == 1:
        t = json.loads(testes[0].read_text(encoding="utf-8"))
        destas[0]["escondidos"] = [t["passou"], t["total"], t["falhas"]]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    import comum

    base = Path(sys.argv[1])
    for junto in sorted(comum.RESULTADOS.glob("*.json")):
        dados = json.loads(junto.read_text(encoding="utf-8"))
        if not isinstance(dados, list):
            continue
        for nome in sorted({x["bruto"] for x in dados}):
            completa(dados, base / nome)
        junto.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        for x in dados:
            print(junto.stem, x["variante"], x["execucao"], f"US$ {x['usd']:.3f}", "fase", x["usd_da_fase"],
                  x.get("requisicoes_da_fase_na_principal"))
