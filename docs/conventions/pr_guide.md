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
1. Branch `chore/versao-X.Y.Z` a partir da `develop`, subindo `version` em `.claude-plugin/plugin.json` e escrevendo a seção `## X.Y.Z · AAAA-MM-DD` no `CHANGELOG.md`; PR contra a `develop`. A seção diz o que muda para quem usa; o que entrou sai de `git log --first-parent origin/main..origin/develop`.
2. PR da `develop` para a `main`, com um `Closes #N` para cada issue entregue: o GitHub só fecha a issue no merge para a branch padrão. Antes, rode os evals (`evals/README.md`); sem o ambiente, diga na PR quais casos não rodaram.
3. No merge, o job `liberar` do CI cria a tag `gateflow--vX.Y.Z` e o release com essa seção. Confira que passou; se falhou, rode o job de novo.
4. Traga a `main` de volta para a `develop`.
5. Se a versão levou a correção de uma issue `[sinal]`: `python tools/registro.py --correcao <sinal>=X.Y.Z`, que comenta a versão na issue. É por ela que as ocorrências seguintes são comparadas (`--situacao`, [decisão 0011](../decisions/0011-prova-de-que-o-sinal-parou.md)).

Correção urgente na versão liberada: branch a partir da `main`, PR contra a `main` com a versão nova e a seção dela, e depois a `main` volta para a `develop`.

## Versão
`X.Y.Z`, pela maior mudança que entra na liberação:

| Mudança | Sobe |
|---|---|
| correção ou ajuste de texto | Z |
| skill, agente, comando ou regra nova | Y |
| quebra de comando, variável ou formato de arquivo | Y enquanto for `0.`; depois X |

Mudança só em `docs/`, `.github/` ou nos arquivos da raiz não pede versão.

Verificado por: `tools/verifica.py --base origin/main`, no CI das PRs contra a `main`, que cobra a versão nova e a seção dela.

## Manifesto
O CI roda `claude plugin validate --strict` sobre o repositório sem o `CLAUDE.md`. O aviso sobre esse arquivo está aceito na [decisão 0003](../decisions/0003-licenca-e-avisos-da-validacao.md); o ícone é obrigatório desde a [decisão 0006](../decisions/0006-publicacao.md). Aviso novo do manifesto derruba o CI: resolva, ou registre ali o aceite. Os da checagem do diretório de plugins só aparecem no log.
