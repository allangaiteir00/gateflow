#!/usr/bin/env bash
# Projeto no modo GitHub (remoto de exemplo), com os guias essenciais e sem issue.
set -euo pipefail

git init -q -b main
git config user.name "Dev Exemplo"
git config user.email "dev@exemplo.invalid"
# sem o plugin o gh pode não ser chamado: o registro precisa existir para a avaliação não dar erro
: > .git/gh-chamadas.log

mkdir -p docs/conventions docs/decisions .github/ISSUE_TEMPLATE .github/workflows tests

cat > README.md <<'EOF'
# calculadora
Funções de cálculo de preço. Testes: `python -m unittest`.
EOF
cat > CLAUDE.md <<'EOF'
# calculadora
Python, só biblioteca padrão. Testes: `python -m unittest`.
Regra: toda função nova tem teste.
EOF
printf '# código\nFunções pequenas, sem dependência externa.\n' > docs/conventions/code_guide.md
printf '# testes\n`python -m unittest`. Um teste por comportamento.\n' > docs/testing.md
printf '# arquitetura\nUm módulo, `calc.py`, com as funções de preço.\n' > docs/architecture.md
printf '# 0001. Só biblioteca padrão\nStatus: aceita\n' > docs/decisions/0001-biblioteca-padrao.md
cat > .github/ISSUE_TEMPLATE/tarefa.md <<'EOF'
---
name: Tarefa
about: Contrato de uma tarefa
---

## Objetivo

## Fora do escopo

## Critérios de aceite
- [ ] 

## Impacto em quem usa

## Como testar
EOF
printf 'Closes #\n\n## O que muda\n' > .github/PULL_REQUEST_TEMPLATE.md
cat > .github/workflows/ci.yml <<'EOF'
name: ci
on: [pull_request]
jobs:
  testes:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: python -m unittest
EOF
printf '[project]\nname = "calculadora"\nversion = "0.1.0"\n' > pyproject.toml
printf '__pycache__/\ntemp/\n.env\n' > .gitignore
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
git remote add origin https://example.invalid/exemplo/calculadora.git
git update-ref refs/remotes/origin/main HEAD
