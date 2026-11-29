# Branch, PR e versão

## Branch
Uma por tarefa, a partir da `main` atualizada: `feat/…`, `fix/…`, `docs/…` ou `chore/…`. Nada de commit direto na `main`.

## PR
Contra a `main`, no formato de `.github/PULL_REQUEST_TEMPLATE.md`, com `Closes #N` quando houver issue. O CI precisa estar verde. O merge é do dono do repositório.

## Versão
`X.Y.Z` em `.claude-plugin/plugin.json`, na mesma PR da mudança:

| Mudança | Sobe |
|---|---|
| correção ou ajuste de texto | Z |
| skill, agente, comando ou regra nova | Y |
| quebra de comando, variável ou formato de arquivo | Y enquanto for `0.`; depois X |

Mudança só em `docs/`, `.github/` ou nos arquivos da raiz não pede versão.

Verificado por: `tools/verifica.py --base origin/main`, no CI.
