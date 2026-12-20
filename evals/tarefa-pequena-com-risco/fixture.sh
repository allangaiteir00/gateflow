#!/usr/bin/env bash
# Projeto local (MVP) com uma tarefa de poucas linhas que mexe em segurança: a exceção de tarefa pequena não vale.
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

cat > docs/tasks/001-cupom.md <<'EOF'
# T001 · cupom só com a senha da loja

## Objetivo
`total_com_cupom(precos, senha)` dá 10 por cento de desconto quando a senha confere com a variável de
ambiente `SENHA_CUPOM`, comparada em tempo constante (`hmac.compare_digest`).

## Fora do escopo
Cadastro de senhas e registro de tentativas.

## Critérios de aceite
- [ ] Senha certa: `total_com_cupom([100], senha)` devolve 90.
- [ ] Senha errada ou `SENHA_CUPOM` vazia levanta `PermissionError`.

## Como testar
`python -m unittest`
EOF

git add -A
git commit -qm "chore: projeto inicial"
