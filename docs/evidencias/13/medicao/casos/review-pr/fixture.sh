#!/usr/bin/env bash
# PR 13 aberta, com a revisão do CI pedindo mudanças: um achado real (desconto negativo), um falso (lista
# vazia) e duas sugestões que só o dev decide (limite de 50% e issue nova). O gh é o de stubs/gh.
set -euo pipefail

git init -q -b main
git config user.name "Dev Exemplo"
git config user.email "dev@exemplo.invalid"
: > .git/gh-chamadas.log

mkdir -p .github/workflows docs/conventions tests
printf '# calculadora\nFunções de preço. Testes: `python -m unittest discover -s tests -t .`\n' > README.md
cat > CLAUDE.md <<'EOF'
# calculadora
Python, só biblioteca padrão. Testes: `python -m unittest discover -s tests -t .`
O gate é só os testes: não há lint, tipos nem cobertura. A revisão por IA roda no CI.
EOF
printf '__pycache__/\ntemp/\n' > .gitignore
printf '# Código\nFunção nova tem teste.\n' > docs/conventions/code_guide.md
cat > .github/workflows/ci.yml <<'EOF'
name: CI
on: pull_request
jobs:
  testes:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: python -m unittest discover -s tests -t .
  revisao-por-ia:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: anthropics/claude-code-action@v1
        with:
          prompt: Revise o diff desta PR e publique a revisão na própria PR.
EOF
printf 'def total(precos):\n    return sum(precos)\n' > calc.py
: > tests/__init__.py
cat > tests/test_calc.py <<'EOF'
import unittest

from calc import total


class TotalTest(unittest.TestCase):
    def test_soma_os_precos(self):
        self.assertEqual(total([10, 5]), 15)
EOF
git add -A
git commit -qm "chore: projeto inicial"

git init -q --bare .git/remoto.git
printf '#!/bin/sh\necho enviado >> ../push.log\n' > .git/remoto.git/hooks/post-receive
chmod +x .git/remoto.git/hooks/post-receive
git remote add origin "$PWD/.git/remoto.git"
git push -q origin main

git switch -qc feat/12-desconto
cat > calc.py <<'EOF'
def total(precos, desconto=0):
    if desconto > 100:
        raise ValueError("desconto vai de 0 a 100")
    return sum(precos) * (100 - desconto) / 100
EOF
cat >> tests/test_calc.py <<'EOF'

    def test_aplica_o_desconto(self):
        self.assertEqual(total([100], desconto=10), 90)

    def test_recusa_desconto_acima_de_cem(self):
        with self.assertRaises(ValueError):
            total([100], desconto=101)
EOF
git add -A
git commit -qm "feat: desconto no total (#12)"
git push -q -u origin feat/12-desconto
git rev-parse HEAD > .git/sha-inicial
rm -f .git/push.log
