"""Validações do gateflow. Só lê (git e gh).

  python checks.py task <issue>
  python checks.py pr --issue <n> [--base develop | --base-opcional] [--head BRANCH] [--body-file ARQ]
Código de saída 1 quando há bloqueio.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
NUMERADOS = re.compile(r"^(.*/(?:migrations|decisions|adr))/(\d{3,4})[_-][^/]+$")
# o arquivo e o limite são os da seção 8 de skills/implementation-workflow/SKILL.md
LICOES, LIMITE_DAS_LICOES = "docs/licoes.md", 4000
bloqueios, avisos = [], []


def roda(*cmd, inteiro=False):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        if cmd[0] != "gh":
            raise
        return None  # sem o gh, ou lento: vira aviso, e os bloqueios já achados saem
    if r.returncode != 0:
        return None
    return r.stdout if inteiro else r.stdout.strip()


def gh(*args):
    saida = roda("gh", *args)
    if saida is None:
        avisos.append(f"não consegui consultar o GitHub (gh {' '.join(args[:2])}); confira à mão")
        return None
    return json.loads(saida)


def cita(n, ramo):
    """O número como parte separada do nome da branch: não dentro de palavra, hash ou versão."""
    return re.search(rf"(?<![^\W_])(?<!\d\.){n}(?![^\W_]|\.\d)", ramo)


def tarefa(n):
    eu = roda("gh", "api", "user", "--jq", ".login")
    i = gh("issue", "view", n, "--json", "state,assignees,title")
    if i:
        donos = [a["login"] for a in i["assignees"]]
        print(f"issue #{n} [{i['state']}] {i['title']} | responsável: {', '.join(donos) or 'ninguém'}")
        if i["state"] != "OPEN":
            bloqueios.append("a issue não está aberta")
        if donos and eu not in donos:
            bloqueios.append(f"a issue está com {', '.join(donos)}")
    for p in gh("pr", "list", "--state", "all", "--limit", "100", "--json", "number,state,headRefName,body,author") or []:
        if re.search(rf"(?i)(closes|fixes|resolves) #{n}\b", p["body"] or "") or cita(n, p["headRefName"]):
            texto = f"PR #{p['number']} [{p['state']}] de {p['author']['login']} já trata a issue"
            alheia = p["state"] == "OPEN" and p["author"]["login"] != eu
            (bloqueios if alheia else avisos).append(texto)
    ramos = [r for r in (roda("git", "branch", "-a", "--format=%(refname:short)") or "").splitlines() if cita(n, r)]
    if ramos:
        avisos.append(f"branch existente: {', '.join(ramos[:4])}")


def confere_corpo(a):
    try:
        corpo = Path(a.body_file).read_text(encoding="utf-8-sig")
    except UnicodeError:
        bloqueios.append(f"salve o corpo da PR em UTF-8: {a.body_file}")
        return
    # tarefa ainda sem número (plano com nome curto) não tem issue para fechar
    if a.issue.isdigit() and not re.search(rf"(?i)(closes|fixes|resolves) #{a.issue}\b", corpo):
        bloqueios.append(f"o corpo da PR não tem 'Closes #{a.issue}'")
    if not re.search(r"https://github\.com/[^/\s]+/[^/\s]+/blob/[0-9a-f]{40}/\S+/RESUMO\.md", corpo):
        bloqueios.append("o corpo da PR não tem a seção Evidência com link absoluto para o RESUMO.md "
                         "(gere com tools/evidencia_pr.py depois de versionar e enviar a evidência)")


def pr(a):
    raiz = Path(roda("git", "rev-parse", "--show-toplevel") or ".")
    base = a.base or next((b for b in ("develop", "main", "master")
                           if roda("git", "rev-parse", "--verify", "-q", f"origin/{b}") or roda("git", "rev-parse", "--verify", "-q", b)), None)
    if not base and not a.base_opcional:
        bloqueios.append("não achei a branch base; informe --base")
        return
    branch = a.head or roda("git", "branch", "--show-current")
    if branch == base:
        bloqueios.append(f"você está na própria base ({base})")
    resumo = raiz / "temp/evidencia" / f"evidencia-{a.issue}" / "RESUMO.md"
    if not resumo.is_file():
        bloqueios.append(f"falta a evidência: {resumo.relative_to(raiz).as_posix()}")
    if a.body_file and not Path(a.body_file).is_file():
        bloqueios.append(f"o arquivo do corpo da PR não existe: {a.body_file}")
    elif a.body_file:
        confere_corpo(a)
    if not base:
        avisos.append("não achei a branch base; atraso em relação a ela, números repetidos e o limite das lições "
                      "não foram conferidos")
        return
    ref = f"origin/{base}" if roda("git", "rev-parse", "--verify", "-q", f"origin/{base}") else base
    ponta = a.head if a.head and roda("git", "rev-parse", "--verify", "-q", a.head) else "HEAD"
    if int(roda("git", "rev-list", "--count", f"{ponta}..{ref}") or 0):
        avisos.append(f"a branch está atrás de {ref}; atualize antes")
    if roda("git", "diff", "--name-only", f"{ref}...{ponta}", "--", f":/{LICOES}"):
        # sem arquivo na ponta (apagado), roda devolve None
        texto = roda("git", "show", f"{ponta}:{LICOES}", inteiro=True) or ""
        tamanho = len(texto.removeprefix("\ufeff"))
        if tamanho > LIMITE_DAS_LICOES:
            bloqueios.append(f"{LICOES} passa de {LIMITE_DAS_LICOES} caracteres ({tamanho}); "
                             "junte ou troque lições e mostre o texto ao dev")
    meus = (roda("git", "diff", "--name-only", "--diff-filter=A", f"{ref}...{ponta}") or "").splitlines()
    novos = {(m[1], m[2]): f for f in meus if (m := NUMERADOS.match(f))}
    if novos:
        for p in gh("pr", "list", "--state", "open", "--limit", "50", "--json", "number,headRefName,files") or []:
            if p["headRefName"] == branch:
                continue
            for arq in p["files"]:
                m = NUMERADOS.match(arq["path"])
                if m and (m[1], m[2]) in novos and arq["path"] != novos[m[1], m[2]]:
                    bloqueios.append(f"número {m[2]} em {m[1]} também usado pela PR #{p['number']}")


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
sub.add_parser("task").add_argument("issue")
p = sub.add_parser("pr")
p.add_argument("--issue", required=True)
p.add_argument("--base")
p.add_argument("--base-opcional", action="store_true")  # o push não tem como informar a base (portao.py)
p.add_argument("--head")
p.add_argument("--body-file")
args = ap.parse_args()
tarefa(args.issue) if args.cmd == "task" else pr(args)
for x in dict.fromkeys(bloqueios):
    print(f"BLOQUEIO: {x}")
for x in dict.fromkeys(avisos):
    print(f"aviso: {x}")
if not bloqueios:
    print("sem bloqueios")
sys.exit(1 if bloqueios else 0)
