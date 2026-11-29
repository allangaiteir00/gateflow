"""Tabelas de custo e resultado a partir de resultados/. Não gasta nada.

  python docs/evidencias/13/medicao/resumo.py
"""

import json
import sys

import comum

sys.stdout.reconfigure(encoding="utf-8")


def le(nome):
    arquivo = comum.RESULTADOS / nome
    return json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.is_file() else None


def media(valores):
    return sum(valores) / len(valores)


notas = le("notas.json")
for agente in ("revisor", "auditor"):
    execucoes = le(f"{agente}.json")["execucoes"]
    total = notas[agente]["total"]
    print(f"\n{agente}\n| variante | execuções | achou (de {total}) | US$ médio | mín.–máx. | s médio |\n|---|---|---|---|---|---|")
    for v in sorted({x["variante"] for x in execucoes}):
        destas = sorted((x for x in execucoes if x["variante"] == v), key=lambda x: x["execucao"])
        achou = [total - len(notas[agente][v][str(x["execucao"])]) for x in destas]
        usd = [x["usd"] for x in destas]
        print(f"| {v} | {len(destas)} | {', '.join(map(str, achou))} | {media(usd):.3f} | {min(usd):.3f}–{max(usd):.3f} | "
              f"{media([x['segundos'] for x in destas]):.0f} |")

for caso in ("review-pr", "impl-na-conversa", "impl-em-subagente"):
    linhas = le(f"{caso}.json")
    if not linhas:
        continue
    print(f"\n{caso}\n| variante | execução | US$ | fase US$ | avaliadores | testes escondidos | s |\n"
          "|---|---|---|---|---|---|---|")
    for x in linhas:
        testes, fase = x.get("escondidos"), x.get("usd_da_fase")
        print(f"| {x['variante']} | {x['execucao']} | {x['usd']:.3f} | {'-' if fase is None else f'{fase:.3f}'} | "
              f"{sum(x['avaliadores'].values())}/{len(x['avaliadores'])}{' (recusada pela API)' if x['erro'] else ''} | "
              f"{f'{testes[0]}/{testes[1]}' if testes else '-'} | {x['outros'].get('durationSeconds', '-')} |")
    for v in sorted({x["variante"] for x in linhas}):
        # execução recusada pela API não entra na média
        validas = [x for x in linhas if x["variante"] == v and not x["erro"]]
        fases = [x["usd_da_fase"] for x in validas if x.get("usd_da_fase") is not None]
        print(f"média {v} ({len(validas)}): US$ {media([x['usd'] for x in validas]):.3f}"
              + (f", fase US$ {media(fases):.3f}" if fases else ""))

print(f"\nGasto total das medições (inclui pilotos): US$ {comum.gasto():.2f} de um teto de US$ {comum.TETO:.2f}")
