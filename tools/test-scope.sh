#!/usr/bin/env bash
# Ferramenta local do Claude Code — não faz parte do projeto.
#
# Deriva do diff, mecanicamente, QUAL rodada de teste este trabalho pede — em vez de decidir
# "no olho" o que rodar. Imprime a invocação pronta de pytest (ou diz que não é para rodar
# nenhuma). Uso:
#
#   bash .claude/tools/test-scope.sh              # compara com develop
#   bash .claude/tools/test-scope.sh origin/develop
#
# As três saídas possíveis:
#   NENHUMA   — o diff só toca template/JS/CSS/doc: o gate é o agente `ui-tester` + ruff, não pytest.
#   ESCOPADA  — roda só os apps tocados.
#   COMPLETA  — o diff toca base compartilhada (apps/core, apps/tenant, base/settings): o raio
#               de alcance não é enumerável, e essa rodada é trabalho do CI, não sua.
set -euo pipefail

BASE="${1:-develop}"
git rev-parse --verify --quiet "$BASE" >/dev/null || BASE="origin/develop"

FILES="$(git diff --name-only "$BASE"...HEAD; git diff --name-only; git ls-files --others --exclude-standard)"
FILES="$(printf '%s\n' "$FILES" | grep -v '^$' | sort -u)"

if [ -z "$FILES" ]; then
  echo "Nenhum arquivo alterado contra $BASE."
  exit 0
fi

# Código que muda comportamento em runtime. Template/JS/CSS/md ficam de fora de propósito:
# nenhum teste de pytest muda de resultado por causa deles (o gate deles é o agente `ui-tester`).
PY_FILES="$(printf '%s\n' "$FILES" | grep -E '\.py$' | grep -vE '/migrations/' || true)"
MIGRATIONS="$(printf '%s\n' "$FILES" | grep -E '/migrations/.*\.py$' || true)"
SHARED="$(printf '%s\n' "$FILES" | grep -E '^apps/(core|tenant)/|^base/settings' || true)"
APPS="$(printf '%s\n' "$FILES" | grep -E '^apps/[^/]+/' | cut -d/ -f2 | sort -u || true)"

echo "Base de comparação: $BASE"
echo "Arquivos alterados: $(printf '%s\n' "$FILES" | wc -l | tr -d ' ')"
echo "Apps tocados: ${APPS:-nenhum}" | tr '\n' ' '; echo
echo

if [ -n "$SHARED" ]; then
  echo "== COMPLETA =="
  echo "O diff toca base compartilhada (apps/core, apps/tenant ou base/settings) — o raio de"
  echo "alcance não é enumerável pela auditoria. Essa rodada é do CI: rode localmente só o escopo"
  echo "direto abaixo e deixe o repositório inteiro para o push."
  echo
  echo "  uv run pytest $(printf 'apps/%s ' $APPS) --create-db -q"
  exit 0
fi

if [ -z "$PY_FILES" ] && [ -z "$MIGRATIONS" ]; then
  echo "== NENHUMA =="
  echo "O diff só toca template/JS/CSS/doc. Nenhum teste de pytest muda de resultado por isso —"
  echo "o gate aqui é o agente \`ui-tester\` (references/front.md) mais:"
  echo
  echo "  uv run pre-commit run --files $(printf '%s ' $FILES)"
  exit 0
fi

if [ -z "$APPS" ]; then
  echo "== ESCOPADA =="
  echo "Nenhum app identificado; rode o pre-commit nos arquivos e decida na mão."
  echo
  echo "  uv run pre-commit run --files $(printf '%s ' $FILES)"
  exit 0
fi

MODULES="$(printf '%s\n' "$PY_FILES" | grep -v '/tests\?/' | sed 's|/|.|g; s|\.py$||' | paste -sd, - || true)"

echo "== ESCOPADA =="
echo "1. Sinal rápido, enquanto implementa (uma camada por vez):"
echo
echo "  uv run pytest $(printf 'apps/%s ' $APPS) -q --create-db"
echo
echo "2. Cobertura do diff — UMA vez só, depois da revisão (seção 5 do SKILL.md)."
echo "   COVERAGE_CORE=sysmon usa o sys.monitoring do Python 3.12+: sem ele, a instrumentação"
echo "   custa ~5x o tempo da mesma suíte (229s -> 1235s medidos na #152)."
echo
if [ -n "$MODULES" ]; then
  echo "  COVERAGE_CORE=sysmon uv run pytest $(printf 'apps/%s ' $APPS) \\"
  echo "    --cov=$MODULES --cov-report=xml --cov-report=term-missing --create-db"
else
  echo "  COVERAGE_CORE=sysmon uv run pytest $(printf 'apps/%s ' $APPS) \\"
  echo "    --cov --cov-report=xml --cov-report=term-missing --create-db"
fi
echo
echo "  uvx diff-cover coverage.xml --compare-branch=$BASE --fail-under=70"
echo
if [ -n "$MIGRATIONS" ]; then
  echo "Migration no diff — rode também:"
  echo "  uv run python manage.py makemigrations --check --dry-run"
  echo
fi
echo "Teto de tempo: rodada escopada acima de ~3 min é sinal de escopo errado, não de espera."
echo "Estreite para os arquivos de teste dos módulos que mudaram — não fique esperando."
