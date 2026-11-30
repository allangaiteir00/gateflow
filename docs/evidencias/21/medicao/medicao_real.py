"""Segunda rodada da #21: mudanças reais deste repositório, /simplify e segurança. Gasta uso pago (teto US$ 12).

  python docs/evidencias/21/medicao/medicao_real.py --ensaio
  python docs/evidencias/21/medicao/medicao_real.py --etapas seguranca revisores simplify

- revisores: o multi-angle-reviewer (ângulos 1, 2, 3 e 8, tirado do commit anterior à troca) e o
  `/code-review medium --max-findings all` sobre as mesmas duas mudanças reais.
- simplify: o `/simplify` sobre as mesmas duas, numa cópia que ele pode editar; depois rodam os testes da cópia.
- seguranca: o `/security-review` e o `/code-review` no diff de fixture_seguranca.py, 2 execuções cada.

Cada mudança vira um repositório novo com dois commits (base e mudança), sem docs/evidencias na mudança e sem o
histórico, para ninguém ler a correção que veio depois. Sonnet 5.5, esforço médio.
"""

import argparse
import io
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import comparacao  # noqa: E402
import comum  # noqa: E402
import fixture_seguranca  # noqa: E402

RAIZ = comparacao.RAIZ
RESULTADOS = AQUI.parent / "resultados"
LIVRO = RESULTADOS / "gastos-real.jsonl"
TETO = 12.0
# mudança: (commit base, commit final)
MUDANCAS = {"gatilho": ("74eca02", "a65a670"), "troca": ("a7664d6", "5dcfc39")}
ANTES_DA_TROCA = "a7664d6"
FORA = "docs/evidencias"
BRANCH = "feat/21-mudanca"
ESCRITA = ["Edit", "Write"]
EXTRAS = ["Task", "Agent", "Skill", "ReportFindings"]
TRAVA = Lock()
reservado = 0.0


def gasto():
    if not LIVRO.is_file():
        return 0.0
    return sum(json.loads(x)["usd"] for x in LIVRO.read_text(encoding="utf-8").splitlines() if x)


def arquivos_do_commit(commit, destino, pastas=()):
    r = subprocess.run(["git", "-c", "core.autocrlf=false", "-C", str(RAIZ), "archive", "--format=tar", commit,
                        *pastas], capture_output=True, check=True)
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as pacote:
        pacote.extractall(destino, filter="data")


def repositorio_real(nome):
    base, final = MUDANCAS[nome]
    # caminho longo: no Windows o curto (com ~) faz o Claude Code negar a edição por "padrão suspeito"
    raiz = Path(tempfile.mkdtemp(prefix=f"gf21-real-{nome}-")).resolve()
    comum.git(raiz, "init", "-q", "-b", "main")
    comum.git(raiz, "config", "user.name", "Dev Exemplo")
    comum.git(raiz, "config", "user.email", "dev@example.invalid")
    comum.git(raiz, "config", "core.autocrlf", "false")
    arquivos_do_commit(base, raiz)
    comum.git(raiz, "add", "-A", "-f")
    comum.git(raiz, "commit", "-qm", "chore: base")
    comum.git(raiz, "switch", "-qc", BRANCH)
    mudados = comum.git(RAIZ, "diff", "--no-renames", "--name-status", base, final, "--", ".",
                        f":(exclude){FORA}").splitlines()
    novo = Path(tempfile.mkdtemp(prefix="gf21-final-"))
    arquivos_do_commit(final, novo)
    for linha in mudados:
        estado, arquivo = linha.split("\t", 1)
        destino = raiz / arquivo
        if estado == "D":
            destino.unlink()
        else:
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(novo / arquivo, destino)
    shutil.rmtree(novo, ignore_errors=True)
    comum.git(raiz, "add", "-A", "-f")
    comum.git(raiz, "commit", "-qm", "feat: mudança da tarefa")
    return raiz


def repositorio_seguranca():
    pasta = Path(tempfile.mkdtemp(prefix="gf21-seg-"))
    origem, raiz = pasta / "origem.git", pasta / "repo"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origem)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(raiz)], check=True)
    comum.git(raiz, "config", "user.name", "Dev Exemplo")
    comum.git(raiz, "config", "user.email", "dev@example.invalid")
    comum.git(raiz, "config", "core.autocrlf", "false")
    comum.escreve(raiz, fixture_seguranca.BASE)
    comum.git(raiz, "add", "-A")
    comum.git(raiz, "commit", "-qm", "chore: base")
    comum.git(raiz, "remote", "add", "origin", str(origem))
    comum.git(raiz, "push", "-q", "origin", "main")
    comum.git(raiz, "remote", "set-head", "origin", "main")
    comum.git(raiz, "switch", "-qc", "feat/12-pedidos")
    comum.escreve(raiz, fixture_seguranca.MUDANCA)
    comum.git(raiz, "add", "-A")
    comum.git(raiz, "commit", "-qm", "feat: pedidos (#12)")
    return raiz


def chama(nome, raiz, extras, entrada, base_teto, brutos):
    """Uma chamada paga, com o teto dela tirado do que sobra do teto geral."""
    global reservado
    with TRAVA:
        teto = round(min(base_teto, TETO - gasto() - reservado), 2)
        if teto < 0.1:
            print(f"{nome}: não começou, teto de US$ {TETO:.2f} atingido", flush=True)
            return None
        reservado += teto
    c = None
    try:
        c = comparacao.chama(raiz, extras, entrada, teto, brutos / f"{nome}.jsonl")
    except (SystemExit, subprocess.TimeoutExpired) as erro:
        print(f"{nome}: falhou ({str(erro)[:300]})", flush=True)
    with TRAVA:
        reservado -= teto
        # chamada sem resultado conta pelo teto: o gasto real não é conhecido
        usd = c["usd"] if c else teto
        RESULTADOS.mkdir(parents=True, exist_ok=True)
        with LIVRO.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"chamada": nome, "usd": round(usd, 6), "conhecido": bool(c)}) + "\n")
        if c:
            pasta = RESULTADOS / "real"
            pasta.mkdir(exist_ok=True)
            (pasta / f"{nome}.md").write_text(comparacao.limpa(c.pop("texto"), raiz).rstrip() + "\n",
                                              encoding="utf-8", newline="\n")
            junto = RESULTADOS / "real.json"
            dados = json.loads(junto.read_text(encoding="utf-8")) if junto.is_file() else {}
            dados[nome] = c
            junto.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            print(f"{nome}: US$ {c['usd']:.3f}, {c['segundos']} s, fim {c['fim']}, negadas {c['negadas']}, "
                  f"total US$ {gasto():.2f}", flush=True)
    return c


def revisores(brutos):
    plugin = Path(tempfile.mkdtemp(prefix="gf21-plugin-"))
    arquivos_do_commit(ANTES_DA_TROCA, plugin,
                       (".claude-plugin", "agents", "commands", "references", "skills", "tools"))
    for mudanca in MUDANCAS:
        fila = []
        antigo = repositorio_real(mudanca)
        (antigo / "temp").mkdir()
        (antigo / ".git" / "info" / "exclude").write_text("temp/\n", encoding="utf-8")
        comum.git(antigo, "diff", "--merge-base", "main", "--output=temp/diff.patch")
        extras = ["--agent", "gateflow:multi-angle-reviewer", "--plugin-dir", str(plugin), "--allowedTools",
                  *comparacao.LEITURA]
        for angulo, nome in comparacao.ANGULOS.items():
            entrada = (f"Ângulo {angulo} ({nome}). Revise o diff da branch {BRANCH} contra main; ele está em "
                       "temp/diff.patch. O repositório está na pasta atual. Não há CI.\n")
            fila.append((f"revisor-{mudanca}-angulo{angulo}", antigo, extras, entrada, 1.2, brutos))
        nativo = repositorio_real(mudanca)
        fila.append((f"nativo-{mudanca}", nativo, ["--allowedTools", *comparacao.LEITURA, *EXTRAS],
                     f"/code-review medium --max-findings all main...{BRANCH}\n", 2.2, brutos))
        with ThreadPoolExecutor(len(fila)) as executor:
            list(executor.map(lambda x: chama(*x), fila))
        shutil.rmtree(antigo, ignore_errors=True)
        shutil.rmtree(nativo, ignore_errors=True)
    shutil.rmtree(plugin, ignore_errors=True)


def testes(raiz):
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tools/tests"], cwd=raiz,
                       env=comum.ambiente(), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=900)
    return {"codigo": r.returncode, "fim": comparacao.limpa("\n".join(r.stderr.strip().splitlines()[-4:]), raiz),
            "falhas": [x for x in r.stderr.splitlines() if x.startswith(("FAIL:", "ERROR:"))]}


def um_simplify(mudanca, brutos):
    raiz = repositorio_real(mudanca)
    extras = ["--permission-mode", "acceptEdits", "--allowedTools", *comparacao.LEITURA, *ESCRITA, *EXTRAS]
    if not chama(f"simplify-{mudanca}", raiz, extras, f"/simplify main...{BRANCH}\n", 2.2, brutos):
        shutil.rmtree(raiz, ignore_errors=True)
        return
    comum.git(raiz, "add", "-A", "-N")
    patch = comum.git(raiz, "diff")
    (RESULTADOS / "real" / f"simplify-{mudanca}.patch").write_text(patch, encoding="utf-8", newline="\n")
    resumo = {"arquivos": comum.git(raiz, "diff", "--numstat").splitlines(), "testes_depois": testes(raiz)}
    if resumo["testes_depois"]["codigo"]:
        limpa = repositorio_real(mudanca)
        resumo["testes_antes"] = testes(limpa)
        shutil.rmtree(limpa, ignore_errors=True)
    (RESULTADOS / "real" / f"simplify-{mudanca}.json").write_text(
        json.dumps(resumo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"simplify-{mudanca}: {len(resumo['arquivos'])} arquivos alterados, testes depois "
          f"código {resumo['testes_depois']['codigo']}", flush=True)
    shutil.rmtree(raiz, ignore_errors=True)


def simplify(brutos):
    with ThreadPoolExecutor(len(MUDANCAS)) as executor:
        list(executor.map(lambda m: um_simplify(m, brutos), MUDANCAS))


def seguranca(brutos):
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    (RESULTADOS / "gabarito-seguranca.json").write_text(
        json.dumps(fixture_seguranca.gabarito(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8",
        newline="\n")
    comandos = {"securityreview": "/security-review origin/main...HEAD",
                "codereview": "/code-review medium --max-findings all origin/main...HEAD"}
    fila = []
    for n in (1, 2):
        for braco, comando in comandos.items():
            fila.append((f"seg-{braco}-{n}", repositorio_seguranca(),
                         ["--allowedTools", *comparacao.LEITURA, *EXTRAS], comando + "\n", 0.5, brutos))
    with ThreadPoolExecutor(2) as executor:
        list(executor.map(lambda x: chama(*x), fila))
    for item in fila:
        shutil.rmtree(item[1].parent, ignore_errors=True)


def ensaio():
    """Sem custo: monta os repositórios e mostra o tamanho de cada diff."""
    for mudanca, (base, final) in MUDANCAS.items():
        raiz = repositorio_real(mudanca)
        print(f"== {mudanca} ({base}..{final})")
        print(comum.git(raiz, "diff", "--stat", "main", BRANCH))
        print("commits visíveis:", len(comum.git(raiz, "log", "--all", "--oneline").splitlines()))
        shutil.rmtree(raiz, ignore_errors=True)
    raiz = repositorio_seguranca()
    print(comum.git(raiz, "diff", "--stat", "origin/main...HEAD"))
    for grupo, itens in fixture_seguranca.gabarito().items():
        print(grupo, [(x["id"], x["linha"]) for x in itens])
    shutil.rmtree(raiz.parent, ignore_errors=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    etapas = {"seguranca": seguranca, "revisores": revisores, "simplify": simplify}
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--etapas", nargs="+", choices=etapas, default=list(etapas))
    ap.add_argument("--brutos", type=Path, help="pasta fora do repositório para a saída completa de cada chamada")
    ap.add_argument("--ensaio", action="store_true", help="só monta os repositórios, sem chamar o modelo")
    a = ap.parse_args()
    if a.ensaio:
        ensaio()
    else:
        if not a.brutos:
            ap.error("--brutos é obrigatório na execução paga")
        a.brutos.mkdir(parents=True, exist_ok=True)
        for etapa in a.etapas:
            print(f"== etapa {etapa}", flush=True)
            etapas[etapa](a.brutos)
        print(f"fim, gasto total US$ {gasto():.2f}", flush=True)
