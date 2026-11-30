"""O /code-review chamado pelo modelo, como no fluxo: onde roda, em que modelo e o que deixa na máquina. Gasta uso.

  python docs/evidencias/21/medicao/sonda_fluxo.py --modelo claude-opus-5-5 --brutos <pasta fora do repositório>

Uma sessão, num repositório novo com o diff de 15 defeitos, chama a skill `code-review` pela ferramenta Skill com
`medium --max-findings all main...<branch>`. Mostra o resultado, o consumo por modelo, as ferramentas chamadas
dentro e fora da conversa principal e quantas chaves `codeReview*` a configuração global tem antes e depois.
Com `--via-agente <modelo>`, quem chama a skill é um subagente `general-purpose` nesse modelo. Com
`--prompt-do-fluxo`, o subagente é em Sonnet e recebe o texto escrito no `implementation-workflow` §6, com a base
`main`; no fim, o `tools/evaluate.py` lê a conversa e mostra o rendimento da revisão.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parents[1] / "13" / "medicao"))
import comum  # noqa: E402
import comparacao  # noqa: E402
import fixture_loja  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")


def prompt_do_fluxo():
    texto = (comparacao.RAIZ / "skills" / "implementation-workflow" / "SKILL.md").read_text(encoding="utf-8")
    return re.search(r"```text\n(Chame a skill `code-review`.*?)\n```", texto, re.S)[1].replace("<base>", "main")


def chaves_gravadas():
    config = Path.home() / ".claude.json"
    return sorted(re.findall(r'"(codeReview\w*)"', config.read_text(encoding="utf-8"))) if config.is_file() else []


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modelo", default="claude-opus-5-5")
    ap.add_argument("--teto", type=float, default=0.8)
    ap.add_argument("--brutos", type=Path, required=True)
    ap.add_argument("--via-agente", choices=("sonnet", "opus", "haiku"))
    ap.add_argument("--prompt-do-fluxo", action="store_true")
    a = ap.parse_args()
    if a.prompt_do_fluxo:
        a.via_agente = "sonnet"
    a.brutos.mkdir(parents=True, exist_ok=True)
    raiz, branch, gabarito = fixture_loja.monta()
    antes = chaves_gravadas()
    chamada = (f"Chame a ferramenta Skill com a skill `code-review` e os argumentos `medium --max-findings all "
               f"main...{branch}`.")
    if a.via_agente:
        chamada = (f"Chame a ferramenta Agent com subagent_type `general-purpose`, model `{a.via_agente}`, em primeiro "
                   f"plano, e este prompt: \"{chamada} Devolva o relato inteiro, sem resumir.\"")
    pedido = f"{chamada} Quando ela voltar, responda só com a quantidade de achados.\n"
    if a.prompt_do_fluxo:
        pedido = ("Chame a ferramenta Agent com subagent_type `general-purpose`, model `sonnet`, em primeiro plano, e "
                  f"como prompt exatamente o texto entre as marcas, sem as marcas:\n<<<\n{prompt_do_fluxo()}\n>>>\n"
                  "Quando ele voltar, responda com o relato inteiro, sem mudar nada.\n")
    comando = [comum.claude(), "-p", "--setting-sources", "project", "--model", a.modelo, "--effort", "low",
               "--output-format", "stream-json", "--verbose", "--max-budget-usd", str(a.teto), "--allowedTools",
               *comparacao.LEITURA, "Task", "Agent", "Skill", "ReportFindings"]
    r = subprocess.run(comando, cwd=raiz, env=comum.ambiente(), input=pedido, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=600)
    nome = a.modelo.split("-")[1] + (f"-via-{a.via_agente}" if a.via_agente else "")
    nome += "-prompt-do-fluxo" if a.prompt_do_fluxo else ""
    (a.brutos / f"sonda-fluxo-{nome}.jsonl").write_text(r.stdout, encoding="utf-8")
    sessao = None
    for linha in r.stdout.splitlines():
        try:
            e = json.loads(linha)
        except ValueError:
            continue
        onde = "dentro" if e.get("parent_tool_use_id") else "principal"
        if e.get("type") in ("assistant", "user") and isinstance(e.get("message", {}).get("content"), list):
            for b in e["message"]["content"]:
                if b.get("type") == "tool_use":
                    print(f"[{onde}] {e['message'].get('model')} chama {b['name']} "
                          f"{comparacao.limpa(json.dumps(b['input'], ensure_ascii=False), raiz)[:200]}")
                elif b.get("type") == "tool_result":
                    texto = b.get("content")
                    texto = texto if isinstance(texto, str) else json.dumps(texto, ensure_ascii=False)
                    print(f"[{onde}] volta {len(texto)} caracteres: {comparacao.limpa(texto, raiz)[:300]!r}")
        elif e.get("type") == "result":
            print("RESULTADO", e.get("subtype"), "erro", e.get("is_error"), "US$", e.get("total_cost_usd"),
                  "ms", e.get("duration_ms"), "negadas",
                  [x.get("tool_name") for x in e.get("permission_denials") or []])
            print(comparacao.limpa(str(e.get("result")), raiz)[:6000 if a.prompt_do_fluxo else 600])
            sessao = e.get("session_id")
            for modelo, u in (e.get("modelUsage") or {}).items():
                tokens = sum(u.get(k) or 0 for k in ("inputTokens", "outputTokens", "cacheReadInputTokens",
                                                      "cacheCreationInputTokens"))
                print(f"modelo {modelo}: {tokens} tokens, US$ {u.get('costUSD')}")
    print("código", r.returncode, r.stderr[-500:])
    if a.prompt_do_fluxo and sessao:
        avalia =[sys.executable, str(comparacao.RAIZ / "tools" / "evaluate.py"), "--sessao", sessao]
        lido = subprocess.run(avalia, capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(comparacao.limpa(lido.stdout + lido.stderr[-800:], raiz))
    print("chaves codeReview* antes:", antes, "| depois:", chaves_gravadas())
    shutil.rmtree(raiz, ignore_errors=True)
