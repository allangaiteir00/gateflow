"""Seção "## Evidência" do corpo da PR, com link e prints que abrem no GitHub.

  python evidencia_pr.py <pasta> [--pr N]

<pasta>: a evidência versionada, relativa à raiz do repositório (ex.: docs/evidencias/12).
Sem --pr, imprime a seção para colar no corpo. Com --pr, troca (ou acrescenta) a seção no corpo da PR.

Os links apontam para o último commit que mexeu na pasta, e não para a branch: mostram a evidência
como foi aprovada e continuam abrindo depois que a branch é apagada. Em repositório privado, quem tem
acesso vê as imagens com a própria sessão do GitHub. Código de saída 1 quando há bloqueio.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
IMAGEM = re.compile(r"!?\[([^\]]*)\]\(([^)\s]+\.(?:png|jpe?g|gif|webp))\)", re.I)
SECAO = re.compile(r"\n## Evidência\n.*?(?=\n## |\n🤖|\Z)", re.S)
ASSINATURA = "🤖 Generated with"


def roda(*cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return r.stdout.strip() if r.returncode == 0 else None


def para(msg):
    print(f"BLOQUEIO: {msg}")
    sys.exit(1)


def secao(pasta: str) -> str:
    raiz = Path(roda("git", "rev-parse", "--show-toplevel") or para("fora de um repositório git"))
    pasta = pasta.strip("/").replace("\\", "/")
    dir_ = raiz / pasta
    if not (dir_ / "RESUMO.md").is_file():
        para(f"não achei {pasta}/RESUMO.md")
    if roda("git", "status", "--porcelain", "--", pasta):
        para(f"{pasta} tem mudança sem commit; commite antes")
    sha = roda("git", "log", "-1", "--format=%H", "--", pasta) or para(f"{pasta} não está em nenhum commit")
    if not roda("git", "branch", "-r", "--contains", sha):
        para(f"o commit {sha[:7]} ainda não foi enviado; faça o push antes")
    repo = json.loads(roda("gh", "repo", "view", "--json", "nameWithOwner") or para("gh sem acesso ao repositório"))
    base = f"https://github.com/{repo['nameWithOwner']}"

    resumo = (dir_ / "RESUMO.md").read_text(encoding="utf-8-sig")
    textos = {}
    for texto, arq in IMAGEM.findall(resumo):
        textos.setdefault(Path(arq).name, re.sub(r"[`<>\[\]]", "", texto).strip())
    imagens = sorted(p.name for p in dir_.iterdir() if IMAGEM.match(f"[]({p.name})"))

    linhas = [
        "## Evidência",
        f"[RESUMO.md]({base}/blob/{sha}/{pasta}/RESUMO.md) · "
        f"[pasta da evidência]({base}/tree/{sha}/{pasta}) (commit `{sha[:7]}`)",
        "",
    ]
    for nome in imagens:
        texto = textos.get(nome) or Path(nome).stem
        linhas += [f"![{texto}]({base}/raw/{sha}/{pasta}/{nome})", ""]
    if not imagens:
        linhas += ["Sem prints: a entrega não tem tela.", ""]
    return "\n".join(linhas).rstrip() + "\n"


def no_corpo(corpo: str, nova: str) -> str:
    corpo = corpo.replace("\r\n", "\n")
    corpo = SECAO.sub("", corpo)
    i = corpo.find(ASSINATURA)
    if i < 0:
        return corpo.rstrip() + "\n\n" + nova
    return corpo[:i].rstrip() + "\n\n" + nova + "\n" + corpo[i:]


ap = argparse.ArgumentParser()
ap.add_argument("pasta")
ap.add_argument("--pr", type=int)
a = ap.parse_args()
nova = secao(a.pasta)
if not a.pr:
    print(nova, end="")
    sys.exit(0)
atual = roda("gh", "pr", "view", str(a.pr), "--json", "body") or para(f"não consegui ler a PR #{a.pr}")
corpo = no_corpo(json.loads(atual)["body"], nova)
with tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="\n", suffix=".md", delete=False) as f:
    f.write(corpo)
if roda("gh", "pr", "edit", str(a.pr), "--body-file", f.name) is None:
    para(f"não consegui editar a PR #{a.pr}")
Path(f.name).unlink(missing_ok=True)
print(f"PR #{a.pr}: seção Evidência atualizada")
