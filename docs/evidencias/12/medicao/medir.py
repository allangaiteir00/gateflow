"""Mede o multi-angle-reviewer antes e depois da #12. Gasta uso pago (teto de US$ 6).

  python docs/evidencias/12/medicao/medir.py --so defeitos-antes-a1-1   (uma execução, para conferir)
  python docs/evidencias/12/medicao/medir.py                            (as que ainda faltam)
  python docs/evidencias/12/medicao/medir.py --tabela                   (só o resumo do que já rodou)

Antes: o agente da develop (4a1453c) com o pedido sem o diff, como as conversas vinham chamando. Depois: o texto
que lê o diff inteiro (revisor-depois.md), com o diff num arquivo apontado no pedido. Ajuste: a variante
descartada (revisor-ajuste.md), que deixava teste e documento de fora, com o mesmo pedido. Dois casos: o diff mergeado da #15 (sem a evidência), nos ângulos 1 e 3,
e a fixture de 25 defeitos plantados da #13, no ângulo 1.
"""

import argparse
import io
import json
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

AQUI = Path(__file__).resolve().parent
REPO = Path(subprocess.run(["git", "-C", str(AQUI), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                           check=True).stdout.strip())
sys.path.insert(0, str(REPO / "docs/evidencias/13/medicao"))

import agentes  # noqa: E402
import comum  # noqa: E402
import fixture_revisor  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
comum.RESULTADOS = AQUI.parent / "resultados"
comum.LIVRO = comum.RESULTADOS / "gastos.jsonl"
comum.TETO = 6.0
JUNTO = comum.RESULTADOS / "execucoes.json"
AGENTE = "multi-angle-reviewer"
ANTES = "4a1453c"
MERGE_15 = "6833d34"
DIFF = "temp/diff-12.patch"
MODELO, ESFORCO = "claude-sonnet-5-5", "medium"
ANGULOS = {1: "linha a linha: o hunk e a função ao redor", 3: "rastreamento cross-file: quem chama e quem é chamado"}
TRAVA = Lock()
# o ajuste roda com o que sobra do teto, dividido pelas execuções de cada leva
MAXIMO = {("quinze", "ajuste"): "0.69", ("defeitos", "ajuste"): "0.24"}


def bruto(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True).stdout


def repo_da_15():
    """Repositório novo, sem o histórico: a base do merge da #15 em main e a mudança num commit só."""
    raiz = Path(tempfile.mkdtemp(prefix="gf12-quinze-"))
    with tarfile.open(fileobj=io.BytesIO(bruto("archive", f"{MERGE_15}^1"))) as pacote:
        pacote.extractall(raiz, filter="data")
    comum.git(raiz, "init", "-q", "-b", "main")
    for chave, valor in (("user.name", "Dev Exemplo"), ("user.email", "dev@exemplo.invalid"),
                         ("core.autocrlf", "false")):
        comum.git(raiz, "config", chave, valor)
    comum.git(raiz, "add", "-A")
    comum.git(raiz, "commit", "-qm", "chore: base")
    comum.git(raiz, "switch", "-qc", "feat/15-portoes-por-hook")
    mudados = bruto("diff", "--name-status", "--no-renames", f"{MERGE_15}^1", MERGE_15, "--", ".",
                    ":(exclude)docs/evidencias").decode("utf-8").splitlines()
    for linha in mudados:
        estado, nome = linha.split("\t", 1)
        if estado == "D":
            (raiz / nome).unlink()
        else:
            (raiz / nome).parent.mkdir(parents=True, exist_ok=True)
            (raiz / nome).write_bytes(bruto("show", f"{MERGE_15}:{nome}"))
    comum.git(raiz, "add", "-A")
    comum.git(raiz, "commit", "-qm", "feat: portões por hook (#15)")
    return raiz


def monta(caso):
    if caso == "quinze":
        return repo_da_15()
    return fixture_revisor.monta()[0]


def pedido(lado, angulo):
    onde = ""
    if lado != "antes":
        onde = f" O diff está no arquivo {DIFF}."
    return (f"Ângulo {angulo} ({ANGULOS[angulo]}). Revise o diff da branch atual contra main.{onde} "
            "O repositório está na pasta atual. Não há CI.\n")


def plugin_do(lado):
    destino = agentes.copia_do_plugin(AGENTE, MODELO, ESFORCO)
    arquivo = destino / "agents" / f"{AGENTE}.md"
    cabecalho = arquivo.read_text(encoding="utf-8").split("\n---\n", 1)[0]
    texto = (bruto("show", f"{ANTES}:agents/{AGENTE}.md").decode("utf-8") if lado == "antes"
             else (AQUI / f"revisor-{lado}.md").read_text(encoding="utf-8"))
    arquivo.write_text(cabecalho + "\n---\n" + texto.split("\n---\n", 1)[1], encoding="utf-8", newline="\n")
    return destino


def texto_de(conteudo):
    if isinstance(conteudo, str):
        return conteudo
    return "".join(b.get("text", "") for b in conteudo or [] if isinstance(b, dict))


def saidas_de_ferramenta(sessao):
    """Caracteres que as ferramentas devolveram ao modelo, no total e por tipo de chamada."""
    chamadas, por_tipo, total, quantas = {}, {}, 0, 0
    achadas = list((Path.home() / ".claude/projects").glob(f"*/{sessao}.jsonl"))
    if not achadas:
        raise SystemExit(f"sem transcrição da sessão {sessao}")
    vistos = set()
    for linha in achadas[0].open(encoding="utf-8", errors="ignore"):
        evento = json.loads(linha)
        conteudo = (evento.get("message") or {}).get("content")
        if not isinstance(conteudo, list):
            continue
        for bloco in conteudo:
            if bloco.get("type") == "tool_use":
                chamadas[bloco["id"]] = tipo_de(bloco["name"], bloco.get("input") or {})
            elif bloco.get("type") == "tool_result" and bloco["tool_use_id"] not in vistos:
                vistos.add(bloco["tool_use_id"])
                tamanho = len(texto_de(bloco.get("content")))
                tipo = chamadas.get(bloco["tool_use_id"], "?")
                por_tipo.setdefault(tipo, [0, 0])
                por_tipo[tipo][0] += 1
                por_tipo[tipo][1] += tamanho
                total += tamanho
                quantas += 1
    return {"caracteres": total, "chamadas": quantas, "por_tipo": por_tipo}


def tipo_de(nome, entrada):
    if nome == "Bash":
        palavras = re.sub(r"^\s*cd (\"[^\"]*\"|\S+)\s*(;|&&)\s*", "", entrada.get("command", "")).split()
        return " ".join(["Bash", *palavras[: 2 if palavras[:1] == ["git"] else 1]])
    if nome == "Read":
        if DIFF.split("/")[-1] in entrada.get("file_path", ""):
            return "Read do diff"
        return "Read de trecho" if {"offset", "limit"} & set(entrada) else "Read inteiro"
    return nome


def limpa(texto, *pastas):
    """Relatório sem caminho da máquina."""
    for pasta, nome in [*((p, "<repo>") for p in pastas), (Path.home(), "~")]:
        for forma in (str(pasta), pasta.as_posix(), str(pasta).replace("\\", "\\\\")):
            texto = texto.replace(forma, nome)
    return texto


def le_junto():
    return json.loads(JUNTO.read_text(encoding="utf-8")) if JUNTO.is_file() else []


def roda(nome):
    caso, lado, angulo, n = nome.split("-")
    angulo = int(angulo[1:])
    comum.confere_teto()
    raiz = monta(caso)
    if lado != "antes":
        (raiz / "temp").mkdir(exist_ok=True)
        comum.git(raiz, "diff", "--merge-base", "main", f"--output={DIFF}")
    plugin = plugin_do(lado)
    comando = [comum.claude(), "-p", "--agent", f"gateflow:{AGENTE}", "--plugin-dir", str(plugin),
               "--setting-sources", "project", "--model", MODELO, "--effort", ESFORCO, "--output-format", "json",
               "--max-budget-usd", MAXIMO.get((caso, lado), "1.2"), "--allowedTools", *agentes.PERMITIDAS]
    r = subprocess.run(comando, cwd=raiz, env=comum.ambiente(), input=pedido(lado, angulo), capture_output=True,
                       text=True, encoding="utf-8", timeout=900)
    try:
        saida = json.loads(r.stdout)
    except ValueError:
        raise SystemExit(f"{nome}: sem resultado (código {r.returncode}): {r.stderr[-800:]}") from None
    usd = saida.get("total_cost_usd") or 0
    with TRAVA:
        comum.anota(caso, f"{lado}-a{angulo}", int(n), usd)
    usos = (saida.get("modelUsage") or {}).values()
    registro = {"nome": nome, "caso": caso, "lado": lado, "angulo": angulo, "usd": round(usd, 6),
                "erro": bool(saida.get("is_error")), "turnos": saida.get("num_turns"),
                "segundos": round((saida.get("duration_ms") or 0) / 1000, 1),
                "usado": agentes.transcricao(saida.get("session_id")),
                "tokens": {k: sum(u.get(k) or 0 for u in usos) for k in
                           ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")},
                "ferramentas": saidas_de_ferramenta(saida.get("session_id")),
                "negadas": [x.get("tool_name") for x in saida.get("permission_denials") or []]}
    with TRAVA:
        (comum.RESULTADOS / f"{nome}.md").write_text(limpa(str(saida.get("result") or ""), raiz, plugin) + "\n",
                                                     encoding="utf-8", newline="\n")
        dados = [x for x in le_junto() if x["nome"] != nome] + [registro]
        JUNTO.write_text(json.dumps(sorted(dados, key=lambda x: x["nome"]), ensure_ascii=False, indent=1) + "\n",
                         encoding="utf-8", newline="\n")
    shutil.rmtree(plugin, ignore_errors=True)
    print(f"{nome}: US$ {usd:.3f}, {registro['segundos']} s, {registro['ferramentas']['caracteres']} caracteres de "
          f"ferramenta, erro {registro['erro']}, gasto total US$ {comum.gasto():.2f}", flush=True)


def tabela():
    grupos = {}
    for x in le_junto():
        grupos.setdefault((x["caso"], x["angulo"], x["lado"]), []).append(x)
    print("caso ângulo lado: execuções | médias: caracteres, chamadas, tokens (entrada+cache / saída), turnos, s, US$")
    for (caso, angulo, lado), xs in sorted(grupos.items()):
        def media(f, itens=xs):
            return sum(f(x) for x in itens) / len(itens)
        print(f"{caso} a{angulo} {lado}: {len(xs)} | {media(lambda x: x['ferramentas']['caracteres']):.0f}, "
              f"{media(lambda x: x['ferramentas']['chamadas']):.1f}, "
              f"{media(lambda x: sum(x['tokens'].values()) - x['tokens']['outputTokens']):.0f} / "
              f"{media(lambda x: x['tokens']['outputTokens']):.0f}, {media(lambda x: x['turnos']):.1f}, "
              f"{media(lambda x: x['segundos']):.0f}, {media(lambda x: x['usd']):.3f}")
    print(f"gasto total US$ {comum.gasto():.2f}")


# intercaladas: se o teto interromper, os lados ficam com contagens parecidas
TODAS = [f"quinze-{lado}-a{a}-{n}" for n in (1, 2) for a in ANGULOS for lado in ("antes", "depois")]
TODAS += [f"defeitos-{lado}-a1-{n}" for n in (1, 2, 3) for lado in ("antes", "depois")]
# a variante testada porque a primeira rodada não baixou a saída no diff grande; descartada na revisão
TODAS += [f"quinze-ajuste-a{a}-1" for a in ANGULOS]
TODAS += [f"defeitos-ajuste-a1-{n}" for n in (1, 2, 3)]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--so", nargs="+", choices=TODAS, help="só estas execuções")
    ap.add_argument("--tabela", action="store_true")
    ap.add_argument("--paralelo", type=int, default=3)
    a = ap.parse_args()
    if not a.tabela:
        feitas = {x["nome"] for x in le_junto()}
        with ThreadPoolExecutor(a.paralelo) as executor:
            for tarefa in [executor.submit(roda, x) for x in a.so or TODAS if a.so or x not in feitas]:
                tarefa.result()
    tabela()
