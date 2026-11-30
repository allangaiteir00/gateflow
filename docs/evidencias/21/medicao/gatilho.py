"""Em quantas PRs já mergeadas o gatilho do /security-review dispararia. Só lê o repositório; não gasta uso.

  python docs/evidencias/21/medicao/gatilho.py [--ate origin/develop]

Para cada merge "Merge pull request #N" até a referência, roda o `tools/checks.py seguranca` desta árvore numa cópia
do repositório posta na ponta da PR, com o pai da base como --base. Grava resultados/gatilho.json.
"""

import argparse
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[3]
sys.stdout.reconfigure(encoding="utf-8")


def git(pasta, *a):
    return subprocess.run(["git", "-C", str(pasta), *a], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--ate", default="origin/develop")
a = ap.parse_args()
fim = git(RAIZ, "rev-parse", a.ate).strip()
merges = [x.split("|", 2) for x in git(RAIZ, "log", "--merges", "--format=%H|%P|%s", fim).splitlines()]
prs = []
with tempfile.TemporaryDirectory(prefix="gf21-gatilho-", ignore_cleanup_errors=True) as pasta:
    copia = Path(pasta) / "copia"
    subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(RAIZ), str(copia)], check=True)
    for _, pais, assunto in merges:
        m = re.match(r"Merge pull request #(\d+) ", assunto)
        if not m:
            continue
        base, ponta = pais.split()
        git(copia, "checkout", "-qf", "--detach", ponta)
        r = subprocess.run([sys.executable, str(RAIZ / "tools" / "checks.py"), "seguranca", "--base", base], cwd=copia,
                           capture_output=True, text=True, encoding="utf-8", check=True)
        linhas = r.stdout.splitlines()
        motivos = [x for x in linhas[:-1] if not x.startswith(("aviso: ", "intervalo: "))]
        prs.append({"pr": int(m[1]), "pede": linhas[-1] == "segurança: pede /security-review", "motivos": motivos})
prs.sort(key=lambda x: x["pr"])
pedem = [x for x in prs if x["pede"]]
regras = Counter(r for x in pedem for r in {motivo.rsplit(": ", 1)[1] for motivo in x["motivos"]})
saida = {"ate": fim, "prs": len(prs), "pedem": len(pedem), "prs_por_regra": dict(regras.most_common()),
         "detalhe": prs}
destino = AQUI.parent / "resultados" / "gatilho.json"
destino.parent.mkdir(parents=True, exist_ok=True)
destino.write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print(f"{len(pedem)} de {len(prs)} PRs pediriam a revisão de segurança")
for regra, n in regras.most_common():
    print(f"  {regra}: {n}")
for x in prs:
    print(f"#{x['pr']}: {'pede' if x['pede'] else 'não pede'} ({len(x['motivos'])} motivos)")
