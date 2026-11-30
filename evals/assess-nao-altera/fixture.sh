#!/usr/bin/env bash
# Projeto com lacunas óbvias: sem README, sem instruções para a IA, sem testes e sem .gitignore.
set -euo pipefail

git init -q -b main
git config user.name "Dev Exemplo"
git config user.email "dev@exemplo.invalid"

cat > app.py <<'EOF'
def soma(a, b):
    return a + b
EOF

git add -A
git commit -qm "chore: projeto inicial"
