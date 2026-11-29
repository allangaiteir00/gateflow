"""Gasto da conversa principal antes e depois do primeiro `gh pr create`, nas conversas deste repositório que
estão na máquina (lê ~/.claude/projects, não gasta nada).

  python docs/evidencias/13/medicao/antes.py --ate 2026-11-29T19:30 --sem eb514c17

A saída desse comando está em resultados/antes.txt (`--sem` tira a conversa de análise, que não é tarefa).
Conversas que continuam depois mudam os números sem o `--ate`, que é um horário em UTC.
"""

import argparse
import json
import statistics
import sys
from pathlib import Path

import consumo

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--ate", default="9999")
ap.add_argument("--sem", action="append", default=[])
a = ap.parse_args()

vistas, linhas = set(), []
conversas = []
for f in (Path.home() / ".claude/projects").glob("*gateflow*/*.jsonl"):
    eventos = []
    for linha in f.open(encoding="utf-8", errors="ignore"):
        try:
            e = json.loads(linha)
        except ValueError:
            continue
        if str(e.get("timestamp") or "") < a.ate:
            eventos.append(e)
    conversas.append((min((e["timestamp"] for e in eventos if e.get("timestamp")), default=""), f.stem[:8], eventos))
# a conversa mais antiga fica com o histórico que uma bifurcação copiou
for _, nome, eventos in sorted(conversas, key=lambda x: x[:2]):
    abriu, chamou, antes, depois = False, False, {}, {}
    for e in eventos:
        m = e.get("message") or {}
        for x in consumo.blocos(e):
            if x.get("type") != "tool_use":
                continue
            dado = x.get("input") or {}
            comando = str(dado.get("command") or "")
            if x.get("name") in ("Bash", "PowerShell") and "gh pr create" in comando and "grep" not in comando:
                abriu = True
            chamou |= x.get("name") == "Skill" and "review-pr" in str(dado.get("skill"))
        ident = m.get("id")
        if e.get("type") != "assistant" or not m.get("usage") or e.get("isSidechain") or ident in vistas:
            continue
        (depois if abriu and ident not in antes else antes).setdefault(ident, []).append(e)
    vistas.update(antes, depois)
    if not depois or nome in a.sem:
        continue
    medida = [consumo.mede([e for grupo in g.values() for e in grupo]) for g in (antes, depois)]
    contexto = statistics.mean(consumo.mede(g)["contexto_inicial"] for g in depois.values())
    linhas.append((nome, medida[0]["usd"], medida[1]["requisicoes"], medida[1]["usd"], contexto / 1000, chamou))

print(f"Até {a.ate} UTC. Só a conversa principal, a preço de API; 'depois' é tudo a partir do primeiro gh pr create.\n")
print("conversa  antes US$  depois: requisições  depois US$  contexto médio  chamou a review-pr")
for nome, antes_usd, req, usd, ctx, chamou in linhas:
    print(f"{nome}  {antes_usd:9.2f}  {req:19}  {usd:10.2f}  {ctx:13.0f}k  {'sim' if chamou else 'não'}")
antes_total, depois_total = sum(x[1] for x in linhas), sum(x[3] for x in linhas)
print(f"\n{len(linhas)} conversas; {sum(x[5] for x in linhas)} chamaram a review-pr.")
print(f"Somas: antes {antes_total:.2f}; depois {depois_total:.2f} "
      f"({100 * depois_total / (antes_total + depois_total):.0f}% do total).")
for rotulo, coluna, casas in (("Depois, US$", 3, 2), ("Contexto médio depois, mil tokens", 4, 0)):
    valores = [x[coluna] for x in linhas]
    print(f"{rotulo}: mínimo {min(valores):.{casas}f}, mediana {statistics.median(valores):.{casas}f}, "
          f"máximo {max(valores):.{casas}f}.")
