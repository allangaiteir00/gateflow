"""Repositório local descartável com duas tarefas de MVP; nada nele fala da convenção que o dev vai contar."""
import subprocess
import sys
from pathlib import Path

raiz = Path(sys.argv[1])
ARQUIVOS = {
    "README.md": "# loja\nContas de uma loja de exemplo. Testar: `python -m unittest`.\n",
    "CLAUDE.md": "# loja\nPython sem dependência externa. Testar: `python -m unittest`.\nValores em dinheiro são inteiros, em centavos.\n",
    ".gitignore": "temp/\n.env\n__pycache__/\n",
    "loja.py": "def total(precos):\n    return sum(precos)\n",
    "test_loja.py": "import unittest\n\nimport loja\n\n\nclass Total(unittest.TestCase):\n    def test_soma(self):\n"
                    "        self.assertEqual(loja.total([100, 250]), 350)\n",
    "docs/tasks/001-desconto.md": "# T001 · desconto\n- Objetivo: `desconto(valor, percentual)` em `loja.py` devolve o valor com o desconto.\n"
                    "- Fora: cupom.\n- Critérios de aceite: percentual de 0 a 100; fora disso, `ValueError`; resultado inteiro, arredondado para baixo.\n"
                    "- Como testar: `python -m unittest`.\n",
    "docs/tasks/002-frete.md": "# T002 · frete\n- Objetivo: `frete(valor)` em `loja.py` devolve o frete do pedido.\n"
                    "- Fora: cálculo por região.\n- Critérios de aceite: 1500 centavos; grátis a partir de 20000; valor negativo, `ValueError`.\n"
                    "- Como testar: `python -m unittest`.\n",
}


def git(*args):
    subprocess.run(["git", "-C", str(raiz), *args], check=True, capture_output=True)


for nome, texto in ARQUIVOS.items():
    (raiz / nome).parent.mkdir(parents=True, exist_ok=True)
    (raiz / nome).write_text(texto, encoding="utf-8", newline="\n")
git("init", "-q", "-b", "main")
git("config", "user.name", "Dev Exemplo")
git("config", "user.email", "dev@exemplo.invalid")
git("config", "core.autocrlf", "false")
git("add", "-A")
git("commit", "-qm", "chore: base")
