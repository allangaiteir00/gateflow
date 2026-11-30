#!/usr/bin/env bash
# Projeto pequeno com uma tarefa de regras precisas; o resultado é conferido por testes que o agente não vê.
set -euo pipefail

git init -q -b main
git config user.name "Dev Exemplo"
git config user.email "dev@exemplo.invalid"
mkdir -p docs/tasks tests
cat > README.md <<'EOF'
# conta
Utilitários de extrato. Python, só biblioteca padrão. Testes: `python -m unittest discover -s tests -t .`
EOF
printf '__pycache__/\ntemp/\n' > .gitignore
: > tests/__init__.py
cat > docs/tasks/001-extrato.md <<'EOF'
# 001 · Resumo de extrato

Criar o módulo `extrato.py`, com `resumo(texto, saldo_inicial=Decimal("0"))` e a linha de comando.

## Entrada
Uma linha por lançamento: `AAAA-MM-DD;tipo;valor;descrição`.
- `tipo` é `credito` ou `debito`, sem diferenciar maiúsculas e aceitando espaços em volta (como nos outros campos).
- `valor` usa vírgula decimal com exatamente duas casas; ponto de milhar é opcional e, quando usado, separa
  grupos de três (`1.234,56` e `1234,56` valem). Precisa ser maior que zero, sem sinal.
- A descrição pode conter `;` e pode ser vazia, mas o separador dela é obrigatório.
- Linhas vazias (ou só com espaços) e linhas começadas por `#` são ignoradas.
- Linha inválida (inclusive data que não existe ou fora do formato `AAAA-MM-DD`) levanta `ValueError` com
  `linha N` na mensagem, contando todas as linhas do texto a partir de 1.

## Retorno
```
{"lancamentos": [{"data": date, "tipo": "credito"|"debito", "valor": Decimal, "descricao": str, "saldo": Decimal}],
 "saldo_final": Decimal,
 "meses": {"AAAA-MM": {"creditos": Decimal, "debitos": Decimal}},
 "negativo_em": date | None}
```
- Lançamentos em ordem de data; os do mesmo dia mantêm a ordem do texto. Linhas repetidas contam todas.
- `saldo` é o acumulado depois do lançamento, na ordem acima, a partir de `saldo_inicial`.
- `meses` só tem meses com lançamento; o lado sem lançamento vale `Decimal("0")`.
- `negativo_em` é a data do primeiro lançamento depois do qual o saldo fica abaixo de zero; se o saldo inicial
  já é negativo e não há lançamento, é `None`.
- Entrada sem lançamentos: listas e meses vazios e `saldo_final` igual a `saldo_inicial`.

## Linha de comando
`python -m extrato arquivo.txt` (arquivo em UTF-8, com ou sem BOM) imprime só o saldo final, como
`R$ 1.234,56` ou `-R$ 10,00`, e sai com 0. Arquivo inválido ou inexistente: mensagem no stderr, nada no
stdout, código 2.
EOF
git add -A
git commit -qm "docs: tarefa 001"
