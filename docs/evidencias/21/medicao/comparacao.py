"""Compara o multi-angle-reviewer com o /code-review nos mesmos diffs. Gasta uso pago.

  python docs/evidencias/21/medicao/comparacao.py --bracos revisor nativo --diffs linha loja --execucoes 2

Uma execução do "revisor" são quatro chamadas em paralelo (ângulos 1, 2, 3 e 8), como na revisão local do fluxo,
com o diff num arquivo. Uma execução do "nativo" é um `/code-review medium main...<branch>`; o "nativo-todos" passa
também `--max-findings all`, que tira o limite de achados. Todos em Sonnet 5.5, esforço médio, com as mesmas
ferramentas de leitura. Cada execução usa um repositório novo. O texto de cada
chamada fica em resultados/<braco>/, o consumo em resultados/execucoes.json e o gasto em resultados/gastos.jsonl.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

AQUI = Path(__file__).resolve().parent
RESULTADOS = AQUI.parent / "resultados"
RAIZ = AQUI.parents[3]
sys.path.insert(0, str(AQUI.parents[1] / "13" / "medicao"))
import comum  # noqa: E402
import fixture_loja  # noqa: E402
import fixture_revisor  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
TETO = 8.0
MODELO, ESFORCO = "claude-sonnet-5-5", "medium"
ANGULOS = {1: "linha a linha: o hunk e a função ao redor", 2: "comportamento removido", 3: "rastreamento cross-file",
           8: "convenções do CLAUDE.md e dos guias"}
LEITURA = ["Read", "Grep", "Glob", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)", "Bash(git status:*)",
           "Bash(git ls-files:*)", "Bash(git grep:*)", "Bash(git blame:*)", "Bash(git rev-parse:*)",
           "Bash(git merge-base:*)", "Bash(git branch:*)", "Bash(ls:*)"]
TRAVA = Lock()


def gasto():
    livro = RESULTADOS / "gastos.jsonl"
    if not livro.is_file():
        return 0.0
    return sum(json.loads(x)["usd"] for x in livro.read_text(encoding="utf-8").splitlines() if x)


def limpa(texto, raiz):
    """Tira do texto o caminho da máquina: o repositório vira <repo> e o nome da pasta pessoal some."""
    texto = re.sub(r"(?:[A-Za-z]:|/[a-z])?[\\/]+Users[\\/]+[^\s`'\"()]*?" + re.escape(raiz.name), "<repo>", texto)
    nomes = {Path.home().name}
    partes = Path(tempfile.gettempdir()).parts
    if len(partes) > 2 and partes[1].lower() == "users":  # no Windows, o nome curto da pasta pessoal
        nomes.add(partes[2])
    for nome in nomes:
        texto = re.sub(re.escape(nome), "<usuario>", texto, flags=re.I)
    return texto


def monta(diff):
    if diff == "linha":
        raiz, gabarito = fixture_revisor.monta()
        return raiz, "feat/12-pedidos", gabarito
    return fixture_loja.monta()


def copia_do_plugin():
    destino = Path(tempfile.mkdtemp(prefix="gf21-plugin-"))
    for pasta in (".claude-plugin", "agents", "commands", "references", "skills", "tools"):
        shutil.copytree(RAIZ / pasta, destino / pasta,
                        ignore=shutil.ignore_patterns("node_modules", "__pycache__", "screenshots"))
    return destino


def chama(raiz, extras, entrada, teto, bruto):
    comando = [comum.claude(), "-p", *extras, "--setting-sources", "project", "--model", MODELO, "--effort", ESFORCO,
               "--output-format", "stream-json", "--verbose", "--max-budget-usd", str(teto)]
    r = subprocess.run(comando, cwd=raiz, env=comum.ambiente(), input=entrada, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=1200)
    if bruto:
        bruto.write_text(r.stdout, encoding="utf-8")
    textos, relatos, ferramentas, fim = [], [], [], {}
    for linha in r.stdout.splitlines():
        try:
            e = json.loads(linha)
        except ValueError:
            continue
        if e.get("type") == "assistant":
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use":
                    ferramentas.append(b["name"])
                    if b["name"] == "ReportFindings":
                        relatos.append(json.dumps(b["input"], ensure_ascii=False, indent=1))
                elif b.get("type") == "text" and not e.get("parent_tool_use_id"):
                    textos.append(b["text"])
        elif e.get("type") == "result":
            fim = e
    if not fim:
        raise SystemExit(f"sem resultado (código {r.returncode}): {r.stderr[-800:]}")
    final = str(fim.get("result") or "") or "\n".join(textos)
    if relatos:
        final += "\n\n## ReportFindings\n\n```json\n" + "\n".join(relatos) + "\n```"
    return {"texto": final, "usd": fim.get("total_cost_usd") or 0, "erro": bool(fim.get("is_error")),
            "fim": fim.get("subtype"), "turnos": fim.get("num_turns"),
            "segundos": round((fim.get("duration_ms") or 0) / 1000, 1),
            "ferramentas": {f: ferramentas.count(f) for f in sorted(set(ferramentas))},
            "negadas": [x.get("tool_name") for x in fim.get("permission_denials") or []],
            "tokens": {m: {k: u.get(k) for k in ("inputTokens", "outputTokens", "cacheReadInputTokens",
                                                 "cacheCreationInputTokens", "costUSD")}
                       for m, u in (fim.get("modelUsage") or {}).items()}}


def roda(braco, diff, n, brutos):
    if gasto() >= TETO:
        print(f"{braco} {diff} #{n}: não começou, teto de US$ {TETO:.2f} atingido", flush=True)
        return
    raiz, branch, gabarito = monta(diff)
    bruto = (lambda nome: brutos / f"{nome}.jsonl") if brutos else (lambda nome: None)
    if braco == "revisor":
        (raiz / "temp").mkdir()
        (raiz / ".git" / "info" / "exclude").write_text("temp/\n", encoding="utf-8")
        comum.git(raiz, "diff", "--merge-base", "main", "--output=temp/diff.patch")
        plugin = copia_do_plugin()
        extras = ["--agent", "gateflow:multi-angle-reviewer", "--plugin-dir", str(plugin), "--allowedTools", *LEITURA]

        def um(angulo):
            entrada = (f"Ângulo {angulo} ({ANGULOS[angulo]}). Revise o diff da branch {branch} contra main; ele está "
                       "em temp/diff.patch. O repositório está na pasta atual. Não há CI nem testes.\n")
            return chama(raiz, extras, entrada, 0.8, bruto(f"{braco}-{diff}-{n}-angulo{angulo}"))

        with ThreadPoolExecutor(len(ANGULOS)) as executor:
            chamadas = dict(zip((f"angulo{a}" for a in ANGULOS), executor.map(um, ANGULOS), strict=True))
        shutil.rmtree(plugin, ignore_errors=True)
    else:
        extras = ["--allowedTools", *LEITURA, "Task", "Agent", "Skill", "ReportFindings"]
        limite, teto = ("--max-findings all ", 0.3) if braco == "nativo-todos" else ("", 2.0)
        chamadas = {"revisao": chama(raiz, extras, f"/code-review medium {limite}main...{branch}\n", teto,
                                     bruto(f"{braco}-{diff}-{n}"))}
    usd = sum(c["usd"] for c in chamadas.values())
    pasta = RESULTADOS / braco
    with TRAVA:
        pasta.mkdir(parents=True, exist_ok=True)
        for nome, c in chamadas.items():
            sufixo = "" if nome == "revisao" else f"-{nome}"
            (pasta / f"{diff}-{n}{sufixo}.md").write_text(limpa(c.pop("texto"), raiz).rstrip() + "\n",
                                                         encoding="utf-8", newline="\n")
        with (RESULTADOS / "gastos.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"braco": braco, "diff": diff, "execucao": n, "usd": round(usd, 6)}) + "\n")
        junto = RESULTADOS / "execucoes.json"
        dados = json.loads(junto.read_text(encoding="utf-8")) if junto.is_file() else {"gabaritos": {}, "execucoes": []}
        dados["gabaritos"][diff] = gabarito
        dados["execucoes"] = [x for x in dados["execucoes"]
                              if (x["braco"], x["diff"], x["execucao"]) != (braco, diff, n)]
        dados["execucoes"].append({"braco": braco, "diff": diff, "execucao": n, "usd": round(usd, 6),
                                   "segundos": max(c["segundos"] for c in chamadas.values()), "chamadas": chamadas})
        junto.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"{braco} {diff} #{n}: US$ {usd:.3f}, {max(c['segundos'] for c in chamadas.values())} s, "
              f"fins {[c['fim'] for c in chamadas.values()]}, gasto total US$ {gasto():.2f}", flush=True)
    shutil.rmtree(raiz, ignore_errors=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bracos", nargs="+", choices=("revisor", "nativo", "nativo-todos"),
                    default=["revisor", "nativo"])
    ap.add_argument("--diffs", nargs="+", choices=("linha", "loja"), default=["linha", "loja"])
    ap.add_argument("--execucoes", type=int, default=1)
    ap.add_argument("--primeira", type=int, default=1)
    ap.add_argument("--paralelo", type=int, default=2)
    ap.add_argument("--brutos", type=Path, help="pasta fora do repositório para a saída completa de cada chamada")
    a = ap.parse_args()
    if "revisor" in a.bracos and not (RAIZ / "agents" / "multi-angle-reviewer.md").is_file():
        ap.error("o braço `revisor` precisa de agents/multi-angle-reviewer.md, que saiu na #21: rode num commit "
                 "anterior à troca ou use --bracos nativo nativo-todos")
    if a.brutos:
        a.brutos.mkdir(parents=True, exist_ok=True)
    fila = [(b, d, n, a.brutos) for n in range(a.primeira, a.primeira + a.execucoes)
            for d in a.diffs for b in a.bracos]
    with ThreadPoolExecutor(a.paralelo) as executor:
        for tarefa in [executor.submit(roda, *x) for x in fila]:
            tarefa.result()
