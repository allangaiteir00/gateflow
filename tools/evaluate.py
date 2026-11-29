"""Tokens, custo estimado e tempo das conversas de uma entrega. Lê ~/.claude/projects.

  python evaluate.py [--branch NOME | --dia AAAA-MM-DD [--projeto TRECHO] | --sessao ID] [--salva]
"""

import argparse
import collections
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
# US$ por milhão de tokens: entrada, saída, cache 5 min, cache 1 h, cache lido. Atualize quando mudar.
PRECO = {"opus": (4, 20, 5, 8, 0.2), "sonnet": (2, 10, 2.5, 4, 0.1),
         "haiku": (0.1, 0.5, 0.125, 0.2, 0.01), "fable": (8, 40, 10, 16, 0.2)}
EMOJIS = "⚪🔵🟣🟡🟠🟢✅🔴"
CAMPOS = ("entrada", "saída", "cache escrito", "cache lido")

ap = argparse.ArgumentParser()
ap.add_argument("--branch")
ap.add_argument("--dia")
ap.add_argument("--projeto")
ap.add_argument("--sessao")
ap.add_argument("--salva", action="store_true")
a = ap.parse_args()
if not (a.branch or a.dia or a.sessao):
    a.branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
    if a.branch in ("", "main", "master", "develop"):
        sys.exit("na branch base: informe --branch, --dia ou --sessao")
if a.dia and not a.projeto:
    a.projeto = Path.cwd().name


def le(p):
    for linha in p.open(encoding="utf-8", errors="ignore"):
        try:
            yield json.loads(linha)
        except ValueError:
            pass


linhas, estados, semprec = [], collections.defaultdict(collections.Counter), set()
for f in (Path.home() / ".claude/projects").glob("*/*.jsonl"):
    if a.sessao and not f.stem.startswith(a.sessao):
        continue
    if a.dia and a.projeto.lower() not in f.parent.name.lower():
        continue
    if a.branch and f'"gitBranch":"{a.branch}"' not in f.read_text(encoding="utf-8", errors="ignore"):
        continue
    s = collections.Counter()
    titulo, estado, anterior, vistos, agentes = f.stem[:8], "sem estado", None, set(), collections.Counter()
    for sec, arq in [(False, f)] + [(True, x) for x in f.with_suffix("").glob("subagents/*.jsonl")]:
        for ev in le(arq):
            titulo = ev.get("customTitle") or ev.get("aiTitle") or titulo
            try:
                t = datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00")).astimezone()
            except (KeyError, ValueError):
                continue
            if a.dia and t.date().isoformat() != a.dia:
                continue
            if not sec:
                if anterior and (t - anterior).total_seconds() < 300:
                    s["ativo"] += (t - anterior).total_seconds()
                    estados[estado]["ativo"] += (t - anterior).total_seconds()
                anterior = t
            m = ev.get("message") or {}
            for x in m.get("content") if isinstance(m.get("content"), list) else []:
                if not isinstance(x, dict):
                    continue
                i = x.get("input") or {}
                if x.get("type") == "tool_use" and str(x.get("name")).endswith("set_session_title"):
                    r = re.match(rf"\s*([{EMOJIS}] [^·]+?)\s*·", str(i.get("title")))
                    estado = r[1] if r else estado
                elif x.get("type") == "tool_use" and x.get("name") in ("Agent", "Task"):
                    agentes[str(i.get("subagent_type") or "geral")] += 1
                elif x.get("type") == "tool_result" and x.get("is_error") and "hook" in json.dumps(x.get("content")).lower():
                    s["barrados"] += 1
            u = m.get("usage")
            if ev.get("type") != "assistant" or not u or m.get("id") in vistos:
                continue
            vistos.add(m.get("id"))
            h1 = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
            escrito = u.get("cache_creation_input_tokens") or 0
            v = (u.get("input_tokens") or 0, u.get("output_tokens") or 0, escrito, u.get("cache_read_input_tokens") or 0)
            p = next((v_ for k, v_ in PRECO.items() if k in str(m.get("model"))), None)
            custo = 0.0
            if p:
                custo = (v[0] * p[0] + v[1] * p[1] + (escrito - h1) * p[2] + h1 * p[3] + v[3] * p[4]) / 1e6
            elif sum(v):
                semprec.add(str(m.get("model")))
            for alvo in (s, estados[estado]):
                alvo.update(dict(zip(CAMPOS, v)))
                alvo["usd"] += custo
            if not sec:
                s["contexto"] = max(s["contexto"], v[0] + v[2] + v[3])
    if s["ativo"] or s["saída"]:
        linhas.append((titulo[:60], s, agentes))

if not linhas:
    sys.exit("nenhuma conversa encontrada")


def fmt(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1000 else str(n)


def linha(nome, s):
    return f"| {nome} | " + " | ".join(fmt(s[c]) for c in CAMPOS) + f" | {s['usd']:.2f} | {s['ativo'] / 60:.0f} |"


total = collections.Counter()
for _, s, _ in linhas:
    total.update({k: v for k, v in s.items() if k != "contexto"})
alvo = a.branch or a.dia or a.sessao
cab = "| " + " | ".join(("", *CAMPOS, "US$", "min")) + " |\n" + "|---" * 7 + "|"
saida = [f"## Avaliação: {alvo} ({datetime.now():%Y-%m-%d %H:%M})", "", cab, linha("**Total**", total), "",
         "### Por conversa", cab]
for titulo, s, ag in sorted(linhas, key=lambda x: -x[1]["usd"]):
    saida.append(linha(titulo.replace("|", "/"), s))
saida += ["", "### Por estado do título", cab]
saida += [linha(e, s) for e, s in sorted(estados.items(), key=lambda x: -x[1]["usd"])]
agentes = sum((ag for _, _, ag in linhas), collections.Counter())
saida += ["", f"Conversas: {len(linhas)} | maior contexto: {fmt(max(s['contexto'] for _, s, _ in linhas))} | "
          f"agentes: {dict(agentes) or 'nenhum'} | comandos barrados por hook: {total['barrados']}",
          "Custo estimado por tabela de API; revisão do CI e sessões na nuvem ficam de fora."]
if semprec:
    saida.append(f"Sem preço na tabela (custo não somado): {', '.join(sorted(semprec))}")
texto = "\n".join(saida)
print(texto)
if a.salva:
    destino = Path.home() / ".gateflow/evaluations.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("a", encoding="utf-8") as fh:
        fh.write(texto + "\n\n")
    print(f"\nsalvo em {destino}")
