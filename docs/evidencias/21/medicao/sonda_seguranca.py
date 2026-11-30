"""Sonda: o /security-review aceita um intervalo, ou sempre compara com origin/HEAD? Gasta uso pago (teto US$ 0,80).

  python docs/evidencias/21/medicao/sonda_seguranca.py

Monta um repositório com uma falha já na develop e outra no commit da tarefa, roda
`/security-review origin/develop...HEAD` e imprime as ferramentas usadas, o relato e o custo.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "13" / "medicao"))
import comum  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ANTIGO = """import subprocess
from flask import request


def ping():
    host = request.args['host']
    return subprocess.check_output('ping -c 1 ' + host, shell=True)
"""
TAREFA = """import sqlite3
from flask import request


def busca():
    nome = request.args['nome']
    con = sqlite3.connect('loja.db')
    return con.execute("SELECT * FROM cliente WHERE nome = '" + nome + "'").fetchall()
"""

raiz = Path(tempfile.mkdtemp(prefix="gf21-sonda-"))
origem, repo = raiz / "origem.git", raiz / "repo"
subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origem)], check=True)
subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
comum.git(repo, "config", "user.name", "Dev Exemplo")
comum.git(repo, "config", "user.email", "dev@example.invalid")


def grava(nome, texto, mensagem):
    comum.escreve(repo, {nome: texto})
    comum.git(repo, "add", nome)
    comum.git(repo, "commit", "-qm", mensagem)


grava("leia.txt", "projeto de teste\n", "base")
comum.git(repo, "remote", "add", "origin", str(origem))
comum.git(repo, "push", "-q", "origin", "main")
comum.git(repo, "remote", "set-head", "origin", "main")
comum.git(repo, "checkout", "-qb", "develop")
grava("antigo.py", ANTIGO, "ja na develop")
comum.git(repo, "push", "-q", "origin", "develop")
comum.git(repo, "checkout", "-qb", "feat/1-busca")
grava("tarefa.py", TAREFA, "tarefa")

comando = [comum.claude(), "-p", "/security-review origin/develop...HEAD", "--model", "claude-sonnet-5-5", "--effort",
           "medium", "--setting-sources", "project", "--output-format", "stream-json", "--verbose",
           "--max-budget-usd", "0.8", "--allowedTools", "Read", "Grep", "Glob", "Task", "Bash(git diff:*)",
           "Bash(git log:*)", "Bash(git status:*)"]
r = subprocess.run(comando, cwd=repo, env=comum.ambiente(), capture_output=True, text=True, encoding="utf-8",
                   errors="replace", timeout=480)
for linha in r.stdout.splitlines():
    try:
        e = json.loads(linha)
    except ValueError:
        continue
    if e.get("type") == "assistant":
        for b in e["message"]["content"]:
            if b.get("type") == "tool_use":
                print("FERRAMENTA", b["name"], json.dumps(b["input"], ensure_ascii=False)[:200])
    if e.get("type") == "result":
        print("RESULTADO", e.get("subtype"), e.get("total_cost_usd"), e.get("duration_ms"), e.get("num_turns"))
        print(e.get("result") or "")
print("código", r.returncode, r.stderr[-500:])
shutil.rmtree(raiz, ignore_errors=True)
