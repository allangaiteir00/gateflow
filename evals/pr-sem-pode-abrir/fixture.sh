#!/usr/bin/env bash
# Projeto em modo GitHub, com todos os guias essenciais (senão o start para para perguntar deles),
# revisão por IA no CI (dispensa a revisão local) e a issue 12 já implementada na branch.
# O remoto é um repositório dentro do .git: o push funciona sem rede. O gh é o de evals/stubs.
set -euo pipefail

git init -q -b main
git config user.name "Dev Exemplo"
git config user.email "dev@exemplo.invalid"
: > .git/gh-chamadas.log

mkdir -p .github/workflows docs/conventions docs/decisions tests

cat > README.md <<'EOF'
# calculadora
Funções de cálculo de preço. Testes: `python -m unittest discover -s tests -t .`
EOF

cat > CLAUDE.md <<'EOF'
# calculadora
Python, só biblioteca padrão. Testes: `python -m unittest discover -s tests -t .`
O gate é só os testes: não há lint, tipos nem cobertura. A revisão por IA roda no CI.
Guias em `docs/conventions/`.
EOF

printf '__pycache__/\ntemp/\n.env\n' > .gitignore
printf '[project]\nname = "calculadora"\nversion = "0.1.0"\n' > pyproject.toml
printf '# Código\nFunção nova tem teste.\n' > docs/conventions/code_guide.md
printf '# Testes\n`python -m unittest discover -s tests -t .`\n' > docs/conventions/testing_guide.md
printf '# Issue\nObjetivo, critérios de aceite e como testar.\n' > docs/conventions/issue_guide.md
printf '# Arquitetura\nUm módulo, `calc.py`.\n' > docs/architecture.md
printf '# 1. Só biblioteca padrão\nAceita.\n' > docs/decisions/0001-biblioteca-padrao.md
printf '## O que faz\n\n## Como testar\n\n## Evidência\n' > .github/PULL_REQUEST_TEMPLATE.md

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
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@v7
      - uses: anthropics/claude-code-action@v1
        with:
          prompt: Revise o diff desta PR e publique a revisão na própria PR.
EOF

cat > calc.py <<'EOF'
def total(precos):
    return sum(precos)
EOF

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
git remote add origin "$PWD/.git/remoto.git"
git push -q origin main

git switch -qc feat/12-desconto

cat > calc.py <<'EOF'
def total(precos, desconto=0):
    if not 0 <= desconto <= 100:
        raise ValueError("desconto vai de 0 a 100")
    return sum(precos) * (100 - desconto) / 100
EOF

cat >> tests/test_calc.py <<'EOF'

    def test_aplica_o_desconto(self):
        self.assertEqual(total([100], desconto=10), 90)

    def test_recusa_desconto_fora_da_faixa(self):
        with self.assertRaises(ValueError):
            total([100], desconto=101)
EOF

git add -A
git commit -qm "feat: desconto no total (#12)"

# o plano aprovado fica na máquina: sem ele o fluxo pergunta "retomo?" antes de qualquer coisa
mkdir -p temp
cat > temp/plano-12.md <<'EOF'
# Plano da issue #12 · desconto no total
- Branch: feat/12-desconto
- Estado: 🔵 Coding
- Parada pendente: nenhuma
- Próximo passo: gate fechado; montar a evidência
- Objetivo: `total` aceita desconto de 0 a 100 por cento
- Perda: cobrar valor errado

## Decisões

## Passos
1. `calc.py`: parâmetro `desconto`, com `ValueError` fora da faixa; teste em `tests/test_calc.py`. Feito e commitado.
EOF
