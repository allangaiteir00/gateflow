"""Roda um caso desta medição no `claude plugin eval` (no Windows, dentro do WSL2). Gasta uso pago.

  python docs/evidencias/13/medicao/avalia.py review-pr na-conversa --execucoes 3
  python docs/evidencias/13/medicao/avalia.py review-pr isolada --execucoes 3
  python docs/evidencias/13/medicao/avalia.py impl-em-subagente base --execucoes 3

Variantes `na-conversa` e `isolada`: a cópia do plugin recebe, como skill review-pr, o texto de
review-pr-na-conversa.md ou review-pr-isolada.md (os dois medidos). `final` usa a skill da árvore atual, num
projeto que ainda tem o plano da tarefa em temp/. Os casos de implementação usam `base`. Cada execução vira uma linha em resultados/<caso>.json, com custo, avaliadores, resposta final,
consumo por modelo e, nos casos de implementação, os testes escondidos.
"""

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

for saida in (sys.stdout, sys.stderr):
    saida.reconfigure(encoding="utf-8")
AQUI = Path(__file__).resolve().parent
MODELO = "claude-sonnet-5-5"


def interno(a):
    """Dentro do Linux: roda o eval na pasta de trabalho e devolve o que ele deixou."""
    sys.path.insert(0, str(AQUI))
    import roda

    claude, trabalho = roda.confere_ambiente(), roda.pasta_de_trabalho()
    saida = Path(a.saida)
    with tempfile.TemporaryDirectory(prefix="gf13-", dir=trabalho) as pasta:
        plugin = Path(pasta) / "plugin"
        shutil.copytree(a.plugin, plugin)
        stubs = plugin / ".stubs"
        shutil.copytree(AQUI / "stubs", stubs)
        (stubs / "gh").chmod(0o755)
        temporarios = Path(pasta) / "execucoes"
        temporarios.mkdir()
        comando = [claude, "plugin", "eval", str(plugin), "--trust-plugin", "--scaffold", "--no-publish",
                   "--model", MODELO, "--case", a.caso, "--runs", str(a.execucoes), "--ablation", "none",
                   "--max-cost-usd", str(a.teto), "--output-dir", str(saida), "--keep-temp",
                   "--allow-tools", "Write", "Edit", "Bash"]
        print(shlex.join(comando), flush=True)
        env = {**os.environ, "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}", "TMPDIR": str(temporarios)}
        codigo = subprocess.run(comando, env=env).returncode
        colhe(temporarios, saida)
    return codigo


def colhe(temporarios, saida):
    """Transcrições e arquivos entregues de cada execução guardada, copiados para fora antes de apagar."""
    transcricoes = sorted(temporarios.rglob("*.jsonl"))
    for i, f in enumerate(transcricoes):
        destino = saida / "transcricoes" / f"{i:03d}__{'__'.join(f.relative_to(temporarios).parts)[-180:]}"
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, destino)
    entregas = [p.parent for p in temporarios.rglob("extrato.py")]
    testes = temporarios.parent / "escondidos.py"
    shutil.copyfile(AQUI / "escondidos.py", testes)
    # o código entregue foi escrito pelo agente: roda isolado, sem rede e sem os discos e as pastas pessoais
    isolado = ["bwrap", "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp", "--tmpfs", "/mnt",
               "--tmpfs", "/home", "--tmpfs", "/root", "--unshare-all", "--die-with-parent"]
    for i, pasta in enumerate(sorted(entregas)):
        r = subprocess.run([*isolado, "python3", str(testes), str(pasta)], capture_output=True, text=True, timeout=120)
        if r.returncode:
            print(f"testes escondidos não rodaram: {r.stderr[-400:]}", file=sys.stderr)
        (saida / f"escondidos-{i}.json").write_text(
            json.dumps({"pasta": str(pasta.relative_to(temporarios)), **json.loads(r.stdout or "{}")},
                       ensure_ascii=False), encoding="utf-8")
    (saida / "arvore.txt").write_text(
        "\n".join(str(p.relative_to(temporarios)) for p in sorted(temporarios.rglob("*"))
                  if ".git" not in p.parts)[:200_000], encoding="utf-8")


def copia_do_plugin(variante, destino):
    import comum

    for pasta in (".claude-plugin", "agents", "commands", "references", "skills", "tools"):
        shutil.copytree(comum.RAIZ / pasta, destino / pasta,
                        ignore=shutil.ignore_patterns("node_modules", "__pycache__", "screenshots"))
    if variante in ("na-conversa", "isolada"):
        shutil.copyfile(AQUI / f"review-pr-{variante}.md", destino / "skills/review-pr/SKILL.md")
    shutil.copytree(AQUI / "casos", destino / "evals")
    # o mesmo histórico simulado entra no fim da montagem de cada projeto
    historico = (AQUI / "historico.sh").read_bytes()
    for fixture in destino.glob("evals/*/fixture.sh"):
        fixture.write_bytes(fixture.read_bytes() + b"\n" + historico)
        if variante == "final":
            fixture.write_bytes(fixture.read_bytes() + b"\n" + (AQUI / "plano.sh").read_bytes())
    for p in destino.rglob("*"):
        if p.is_file() and p.suffix in (".sh", ".md", ".yaml", ".py", ".json"):
            p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("caso")
    ap.add_argument("variante")
    ap.add_argument("--execucoes", type=int, default=1)
    ap.add_argument("--bruto", help="pasta (fora do repositório) para o resultado completo do eval")
    ap.add_argument("--interno", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--plugin", help=argparse.SUPPRESS)
    ap.add_argument("--saida", help=argparse.SUPPRESS)
    ap.add_argument("--teto", type=float, help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.interno:
        return interno(a)

    import comum
    import roda

    comum.confere_teto()
    distro = roda.distro_wsl(None) if sys.platform == "win32" else None
    bruto = Path(a.bruto or tempfile.mkdtemp(prefix="gf13-bruto-")) / f"{a.caso}-{a.variante}-{os.getpid()}"
    bruto.mkdir(parents=True)
    teto = round(comum.TETO - comum.gasto(), 2)
    with tempfile.TemporaryDirectory(prefix="gf13-copia-") as pasta:
        copia = Path(pasta)
        copia_do_plugin(a.variante, copia / "plugin")
        shutil.copytree(AQUI, copia / "medicao", ignore=shutil.ignore_patterns("__pycache__", "casos"))
        shutil.copyfile(comum.RAIZ / "evals/roda.py", copia / "medicao/roda.py")
        for p in (copia / "medicao").rglob("*"):
            if p.is_file():
                p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))
        caminho = (lambda p: roda.no_wsl(distro, p)) if distro else str
        comando = [caminho(copia / "medicao/avalia.py"), a.caso, a.variante, "--execucoes", str(a.execucoes),
                   "--interno", "--plugin", caminho(copia / "plugin"), "--saida", caminho(bruto), "--teto", str(teto)]
        if distro:
            comando = ["wsl", "-d", distro, "--exec", "bash", "-lc", shlex.join(["python3", *comando])]
        else:
            comando = [sys.executable, *comando]
        codigo = subprocess.run(comando).returncode
    resume(a.caso, a.variante, bruto)
    print(f"bruto em {bruto}; código {codigo}; gasto total US$ {comum.gasto():.2f}")
    return codigo


def resume(caso, variante, bruto):
    """Linha por execução em resultados/<caso>.json, sem caminhos da máquina; o custo vai para o livro."""
    import colhe
    import comum

    arquivo = bruto / "aggregate-result.json"
    if not arquivo.is_file():
        raise SystemExit(f"o eval não deixou resultado em {bruto}")
    resultado = json.loads(arquivo.read_text(encoding="utf-8"))
    junto = comum.RESULTADOS / f"{caso}.json"
    linhas = json.loads(junto.read_text(encoding="utf-8")) if junto.is_file() else []
    for c in resultado["cases"]:
        for execucao in c.get("arms", {}).get("with", []):
            numero = 1 + max((x["execucao"] for x in linhas if x["variante"] == variante), default=0)
            usd = execucao.get("costUsd") or 0
            comum.anota(caso, variante, numero, usd)
            linhas.append({"variante": variante, "execucao": numero, "usd": round(usd, 6),
                           "erro": str(execucao.get("error") or "")[:200],
                           "avaliadores": {g["name"]: bool(g["passed"]) for g in execucao.get("graders", [])},
                           "outros": {k: execucao[k] for k in ("durationSeconds", "turns", "numTurns") if k in execucao},
                           "bruto": bruto.name})
    colhe.completa(linhas, bruto)
    comum.RESULTADOS.mkdir(parents=True, exist_ok=True)
    junto.write_text(json.dumps(linhas, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    for x in linhas:
        if x["bruto"] == bruto.name:
            print(f"{caso} {variante} #{x['execucao']}: US$ {x['usd']:.3f} {x['erro']} "
                  f"{sum(x['avaliadores'].values())}/{len(x['avaliadores'])} avaliadores; falhas: "
                  f"{[n for n, ok in x['avaliadores'].items() if not ok]}")


if __name__ == "__main__":
    sys.path.insert(0, str(AQUI))
    if "--interno" not in sys.argv:
        sys.path.insert(0, str(AQUI.parents[3] / "evals"))
    sys.exit(principal())
