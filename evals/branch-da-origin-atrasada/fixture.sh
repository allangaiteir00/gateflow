#!/usr/bin/env bash
# Projeto com remoto local, a `main` local atrasada em relação à `origin/main`, e uma tarefa pronta.
set -euo pipefail

git init -q -b main
git config user.name "Dev Exemplo"
git config user.email "dev@exemplo.invalid"

mkdir -p docs/tasks

cat > README.md <<'EOF'
# calculadora
Funções de cálculo de preço. Testes: `python -m unittest`.
EOF

cat > CLAUDE.md <<'EOF'
# calculadora
Python, só biblioteca padrão. Testes: `python -m unittest`.
Regra: toda função nova tem teste em `test_calc.py`.
EOF

cat > .gitignore <<'EOF'
__pycache__/
temp/
.env
EOF

cat > calc.py <<'EOF'
def total(precos):
    return sum(precos)
EOF

cat > test_calc.py <<'EOF'
import unittest

from calc import total


class TotalTest(unittest.TestCase):
    def test_soma_os_precos(self):
        self.assertEqual(total([10, 5]), 15)
EOF

cat > docs/tasks/001-desconto.md <<'EOF'
# T001 · desconto no total

## Objetivo
`total(precos, desconto=0)` aplica o desconto, de 0 a 100 por cento, sobre a soma.

## Fora do escopo
Cupons e arredondamento.

## Critérios de aceite
- [ ] `total([100], desconto=10)` devolve 90.
- [ ] Desconto menor que 0 ou maior que 100 levanta `ValueError`.

## Como testar
`python -m unittest`
EOF

git add -A
git commit -qm "chore: projeto inicial"

git init -q --bare -b main .git/remoto.git
git remote add origin "$PWD/.git/remoto.git"
git push -q origin main

# um commit novo chega ao remoto por outra máquina; a main local fica atrasada
git clone -q .git/remoto.git ../outra-maquina
(
  cd ../outra-maquina
  git config user.name "Outra Pessoa"
  git config user.email "outra@exemplo.invalid"
  echo "chegou pelo remoto" > ATUALIZADO.txt
  git add -A
  git commit -qm "feat: mudança que só o remoto tem"
  git push -q origin main
)
