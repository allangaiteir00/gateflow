# Branch, PR e versão

## Branches
| Branch | Papel |
|---|---|
| `main` | o que está liberado: branch padrão e origem do marketplace |
| `develop` | onde as tarefas se juntam até a liberação |

Uma branch por tarefa, a partir da `develop` atualizada: `feat/…`, `fix/…`, `docs/…` ou `chore/…`. Nada de commit direto na `main` ou na `develop`.

## PR
Contra a `develop`, no formato de `.github/PULL_REQUEST_TEMPLATE.md`, com `Closes #N` quando houver issue. Sem subir a versão. O CI precisa estar verde. O merge é do dono do repositório, um por vez, com a branch atualizada.

## Liberação
1. Branch `chore/versao-X.Y.Z` a partir da `develop`, subindo `version` em `.claude-plugin/plugin.json`; PR contra a `develop`.
2. PR da `develop` para a `main`, com um `Closes #N` para cada issue entregue: o GitHub só fecha a issue no merge para a branch padrão. Antes, rode os evals (`evals/README.md`); sem o ambiente, diga na PR quais casos não rodaram.
3. Depois do merge, traga a `main` de volta para a `develop`.

Correção urgente na versão liberada: branch a partir da `main`, PR contra a `main` com a versão nova, e depois a `main` volta para a `develop`.

## Versão
`X.Y.Z`, pela maior mudança que entra na liberação:

| Mudança | Sobe |
|---|---|
| correção ou ajuste de texto | Z |
| skill, agente, comando ou regra nova | Y |
| quebra de comando, variável ou formato de arquivo | Y enquanto for `0.`; depois X |

Mudança só em `docs/`, `.github/` ou nos arquivos da raiz não pede versão.

Verificado por: `tools/verifica.py --base origin/main`, no CI das PRs contra a `main`.
