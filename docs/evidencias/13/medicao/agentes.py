"""Roda um agente do plugin direto (claude -p --agent), variando modelo e esforço. Gasta uso pago.

  python docs/evidencias/13/medicao/agentes.py revisor sonnet-medio opus-medio --execucoes 3
  python docs/evidencias/13/medicao/agentes.py auditor haiku-medio --execucoes 3

Cada execução usa uma fixture nova e uma cópia do plugin com o model e o effort da variante no agente. O
relatório de cada uma fica em resultados/<agente>/<variante>-<n>.md, com o consumo em resultados/<agente>.json.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import comum
import fixture_auditor
import fixture_revisor

sys.stdout.reconfigure(encoding="utf-8")
AGENTES = {"revisor": ("multi-angle-reviewer", fixture_revisor), "auditor": ("issue-auditor", fixture_auditor)}
MODELOS = {"sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5", "haiku": "claude-haiku-5-5"}
ESFORCOS = {"baixo": "low", "medio": "medium", "alto": "high"}
PERMITIDAS = ["Read", "Grep", "Glob", "Bash(git diff:*)", "Bash(git log:*)", "Bash(git show:*)",
              "Bash(git status:*)", "Bash(ls:*)"]
TRAVA = Lock()


def copia_do_plugin(agente, modelo, esforco):
    destino = Path(tempfile.mkdtemp(prefix="gf13-plugin-"))
    for pasta in (".claude-plugin", "agents", "commands", "references", "skills", "tools"):
        shutil.copytree(comum.RAIZ / pasta, destino / pasta,
                        ignore=shutil.ignore_patterns("node_modules", "__pycache__", "screenshots"))
    arquivo = destino / "agents" / f"{agente}.md"
    cabecalho, corpo = arquivo.read_text(encoding="utf-8").split("\n---\n", 1)
    linhas = [x for x in cabecalho.splitlines() if not x.startswith(("model:", "effort:"))]
    linhas += [f"model: {modelo}", f"effort: {esforco}"]
    arquivo.write_text("\n".join(linhas) + "\n---\n" + corpo, encoding="utf-8", newline="\n")
    return destino


def transcricao(sessao):
    """Modelos e esforços que a execução de fato usou."""
    usados = set()
    for f in (Path.home() / ".claude/projects").glob(f"*/{sessao}.jsonl"):
        for linha in f.open(encoding="utf-8", errors="ignore"):
            e = json.loads(linha)
            if e.get("type") == "assistant":
                usados.add(f"{e['message'].get('model')} {e.get('effort')}")
    return sorted(usados)


def roda(nome, variante, n):
    agente, fixture = AGENTES[nome]
    familia, nivel = variante.split("-")
    comum.confere_teto()
    raiz, gabarito = fixture.monta()
    plugin = copia_do_plugin(agente, MODELOS[familia], ESFORCOS[nivel])
    comando = [comum.claude(), "-p", "--agent", f"gateflow:{agente}", "--plugin-dir", str(plugin),
               "--setting-sources", "project", "--model", MODELOS[familia], "--effort", ESFORCOS[nivel],
               "--output-format", "json", "--max-budget-usd", "1.5", "--allowedTools", *PERMITIDAS]
    r = subprocess.run(comando, cwd=raiz, env=comum.ambiente(), input=fixture.pedido(raiz), capture_output=True,
                       text=True, encoding="utf-8", timeout=900)
    try:
        saida = json.loads(r.stdout)
    except ValueError:
        raise SystemExit(f"{variante} #{n}: sem resultado (código {r.returncode}): {r.stderr[-800:]}") from None
    usd = saida.get("total_cost_usd") or 0
    registro = {"variante": variante, "execucao": n, "usd": round(usd, 6), "erro": bool(saida.get("is_error")),
                "turnos": saida.get("num_turns"), "segundos": round((saida.get("duration_ms") or 0) / 1000, 1),
                "usado": transcricao(saida.get("session_id")),
                "tokens": {m: {k: u.get(k) for k in ("inputTokens", "outputTokens", "cacheReadInputTokens",
                                                     "cacheCreationInputTokens", "costUSD")}
                           for m, u in (saida.get("modelUsage") or {}).items()},
                "negadas": [x.get("tool_name") for x in saida.get("permission_denials") or []]}
    with TRAVA:
        comum.anota(nome, variante, n, usd)
        pasta = comum.RESULTADOS / nome
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / f"{variante}-{n}.md").write_text(str(saida.get("result") or "") + "\n", encoding="utf-8", newline="\n")
        junto = comum.RESULTADOS / f"{nome}.json"
        dados = json.loads(junto.read_text(encoding="utf-8")) if junto.is_file() else {"gabarito": gabarito, "execucoes": []}
        dados["gabarito"] = gabarito
        dados["execucoes"] = [x for x in dados["execucoes"]
                              if (x["variante"], x["execucao"]) != (variante, n)] + [registro]
        junto.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    shutil.rmtree(plugin, ignore_errors=True)
    print(f"{nome} {variante} #{n}: US$ {usd:.3f}, {registro['segundos']} s, usado {registro['usado']}, "
          f"gasto total US$ {comum.gasto():.2f}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("agente", choices=AGENTES)
    ap.add_argument("variantes", nargs="+", help="<sonnet|opus|haiku>-<baixo|medio|alto>")
    ap.add_argument("--execucoes", type=int, default=1)
    ap.add_argument("--primeira", type=int, default=1, help="número da primeira execução")
    ap.add_argument("--paralelo", type=int, default=3)
    a = ap.parse_args()
    # intercaladas: se o teto interromper, as variantes ficam com contagens parecidas
    fila = [(a.agente, v, n) for n in range(a.primeira, a.primeira + a.execucoes) for v in a.variantes]
    with ThreadPoolExecutor(a.paralelo) as executor:
        for tarefa in [executor.submit(roda, *x) for x in fila]:
            tarefa.result()
