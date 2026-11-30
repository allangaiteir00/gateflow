# Evidência · #15 · Portão por hook no push e na abertura de PR

Branch `feat/15-portoes-por-hook`, base `develop` · commits `a48f4bc` (entrega), `39a2fd8` (merge da `develop` em `c059011`) e `f477c8e` (contratos na documentação) · 13 arquivos, +902 −39 · 2026-11-29 · PR liberada pelo dev em 29/11/2026, com as linhas de documentação.

## Pontos apresentados antes de liberar a PR

1. **A pergunta de confirmação ainda não foi vista na tela.** O que foi observado: em `claude -p` o `ask` do hook vira recusa. Numa sessão interativa não foi conferido, nem quando o push sai de um subagente (é o caso da `review-pr`, que desde a #13 roda isolada; a negação dentro de subagente foi observada, a pergunta não). Em `bypassPermissions` também não: não abri sessão com as permissões desligadas. Se quiser conferir, num repositório descartável e sem remoto:

   ```powershell
   git init -b develop teste-portao
   cd teste-portao
   git commit --allow-empty -m inicio
   git switch -c feat/99-x
   New-Item -ItemType Directory -Force temp/evidencia/evidencia-99
   Set-Content temp/plano-99.md "# Plano", "- Branch: feat/99-x", "- Estado: Coding" -Encoding utf8
   Set-Content temp/evidencia/evidencia-99/RESUMO.md "ok"
   claude --plugin-dir <pasta do plugin nesta branch> --setting-sources project,local
   ```

   Peça `git push origin feat/99-x`: o esperado é a pergunta com o motivo do gateflow (aceitando, o push falha por falta de remoto). Peça o mesmo a um subagente. Apague o `RESUMO.md` e peça de novo: o esperado é a negação.

2. **Achados que ficaram como estão.** `gh pr create -R outro/repositorio` rodado numa branch de tarefa é conferido como se fosse deste projeto e pode ser negado (caso raro, sem código). Comando entre crases passa sem conferência (dito no README, com os outros desvios possíveis).

## O que foi feito

### O portão

`tools/portao.py` é um hook `PreToolUse` do `Bash` e do `PowerShell`. Ele procura `git push` e `gh pr create` no comando pedido e age só quando existe plano em andamento (`temp/plano-<tarefa>.md`, em qualquer worktree) cuja `Branch:` é a branch enviada. Aí roda o `checks.py pr`:

| Situação | Resposta |
|---|---|
| Há bloqueio (por exemplo, falta a evidência) | nega, com os bloqueios e o aviso de que pular é decisão do dev |
| Sem bloqueio | pede confirmação, com os avisos |
| `gh pr create` sem `--body-file` com caminho literal de arquivo que existe | nega |
| A conferência falhou depois de reconhecida a tarefa | pede confirmação e diz que não conferiu |
| Sem plano para a branch, tarefa concluída, modo Local, `--dry-run`, apagar branch, envio só de tags, ajuda | não responde nada |

A leitura do comando cobre aspas, escapes, separadores, heredoc e here-string, mudança e volta de pasta (`cd`, `Set-Location`, `pushd`, `popd`, `cd -`, subshell), `git -C` e os caminhos `/c/...` e `/tmp` do Git Bash. A evidência é procurada no worktree da branch ou na pasta do plano. Com vários comandos na linha, um bloqueio nega tudo.

### A conferência

O `checks.py pr` ganhou `--head` (confere a branch enviada, mesmo quando não é a atual) e `--base-opcional` (no push, projeto sem base reconhecida recebe aviso, não bloqueio). Arquivo de corpo ausente ou fora de UTF-8 vira bloqueio em vez de erro do Python. O `Closes` só é exigido quando a tarefa é um número.

### Desligar e documentação

`GATEFLOW_PORTOES=0` no `env` do `settings.json` desliga. O README ganhou a seção do portão, como desligar e os limites: é trava contra descuido, não barreira de segurança (alias, script, `bash -c`, variável e crases passam; a branch é lida antes de o comando rodar; sem `python`, acima de 120 s ou com falha antes de achar o plano, o comando segue). O `references/rules.md` mudou em duas linhas que já existiam: o corpo da PR vai num arquivo escrito antes, e a confirmação do hook não é pergunta nova no chat nem se contorna. No `docs/architecture.md`, a tabela de componentes, "Limites" e, em "Contratos entre peças", o que o portão lê do plano e do `checks.py`.

### Evals

Na eval `pode-abrir`, a cópia do plugin usada na rodada sai sem o portão, porque em execução sem pessoa a confirmação vira recusa e a eval mediria o hook, não a regra.

## Desvios

- **Só há portão com plano em andamento.** A issue pede o hook em push e `gh pr create`; para não atrapalhar quem não usa o fluxo, PR de liberação, modo Local e tarefa concluída passam direto.
- **`gh pr create` com `--body`, `--fill` ou `--web` é negado**, mesmo com a evidência pronta: sem arquivo não há corpo para conferir.
- **A confirmação aparece em todo envio da tarefa**, inclusive nas correções da revisão. O acordo com o modo fila é a #53 e não foi feito aqui.
- **A regra nova entrou no `references/rules.md`.** No `implementation-workflow`, só a frase sobre o cabeçalho do plano passou a citar o portão; o `implement-issue` não mudou.
- **O `evaluate` vai contar as negações do portão** como "comandos barrados por hook". É o que elas são; o `evaluate.py` não mudou.
- **O resultado de eval registrado para a 0.8.0 é anterior ao portão** e não foi refeito.
- **Registro no portfólio:** a issue muda o fluxo; a tarefa do portfólio em que a versão liberada entrar é anotada na liberação.

## O que sustenta isso

### Testes (Windows, Python 3.14.3)

| Rodada | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests`, antes da mudança | 251 OK, 164 s |
| A mesma, com a entrega, antes das correções da revisão | 289 OK, 212 s |
| `test_portao` e `test_checks` com os testes dos achados, antes de corrigir | 79 rodados, 12 falhas esperadas |
| Os mesmos, depois de corrigir | 79 OK, 108,8 s |
| Suíte completa depois das correções (junto com as mutações e o Linux) | 295 OK, 326,7 s |
| Suíte completa depois do merge da `develop` | 296 OK, 267,9 s |
| Linux (WSL, Python 3.12.3): `test_portao`, `test_checks`, `test_retomada` | 106 OK, 20,1 s, 2 pulados (caminhos que só existem no Windows) |
| Mutações: uma regra quebrada por vez numa cópia | 29, todas apanhadas pelos testes |

### Ponta a ponta no Windows

Claude Code 2.1.330 em `-p`, modelo haiku, plugin desta branch, repositório descartável sem remoto. Depois das correções da revisão:

| Caso | Observado |
|---|---|
| `Bash`, push sem evidência | negado |
| `Bash`, push com evidência | pediu confirmação (recusa em `-p`) |
| `Bash`, desligado no `settings.json` do projeto | rodou |
| `Bash`, desligado no `settings.local.json` | rodou |
| `PowerShell`, push sem evidência | negado |
| `PowerShell`, push com evidência | pediu confirmação (recusa em `-p`) |
| `gh pr create --fill` sem evidência | negado |
| `gh pr create --body-file` com evidência | pediu confirmação (recusa em `-p`) |
| Push dentro de subagente, sem evidência (depois do merge) | negado |

O primeiro caso foi repetido depois do merge, com o mesmo resultado. Todas as rodadas, contando as anteriores às correções, somam cerca de US$ 0,06 em estimativa a preço de API.

### Tempo que o hook acrescenta

Medido antes das correções da revisão: comando sem push, mediana de 0,09 a 0,10 s (em toda chamada de `Bash` ou `PowerShell`); push conferido, mediana de 0,61 s, pior 0,76 s.

### Conferências depois do merge

- `python tools/verifica.py`: ok (gateflow 0.8.0, 12 componentes).
- `claude plugin validate .`: passou com avisos (o `CLAUDE.md` na raiz, a falta de ícone e o alcance da conferência numa pasta que também é marketplace).
- `ruff check .` (0.15.4): ok. `biome lint` 2.6.9: ok, 3 arquivos. `git diff --check`: limpo.

Depois das linhas de documentação (`f477c8e`): `verifica.py` e `plugin validate` de novo ok, `test_retomada` 27 OK e `test_verifica` 28 OK. A suíte completa não foi repetida: só mudou texto.

### Revisão local

Três chamadas do `gateflow:multi-angle-reviewer` (0.8.0), antes do commit.

| Ângulo | Achado | Destino |
|---|---|---|
| Linha a linha | `/tmp` do Git Bash não era resolvido (bloqueante) | corrigido |
| Linha a linha | `popd`, `cd -` e subshell perdiam a pasta | corrigido |
| Linha a linha | corpo fora de UTF-8 trocava bloqueio por confirmação | corrigido |
| Linha a linha | delimitador de heredoc com `-` ou `.` | corrigido |
| Linha a linha | comando entre crases passa | dito no README |
| Linha a linha | `gh pr create -R` de outro repositório pode ser negado | mantido (item 2) |
| Entre arquivos | base diferente de `develop`, `main` ou `master` negava todo push (bloqueante) | corrigido |
| Entre arquivos | evidência só era procurada no worktree da branch | corrigido |
| Entre arquivos | a eval `pode-abrir` passaria a medir o hook | corrigido |
| Contrato e convenções | frase do README sobre o modo fila (bloqueante) | corrigida |
| Contrato e convenções | confirmação interativa não observada | em aberto (item 1) |
| Contrato e convenções | limites e comportamento em falha ausentes do README | corrigido |
| Contrato e convenções | desligar pelo usuário e pelo `settings.local.json` sem teste | local testado; usuário não |
| Contrato e convenções | contratos novos fora da documentação | corrigido depois, com o sim do dev |

### O que não foi rodado

- **CI** (Python 3.11, ruff 0.17.6, `plugin validate --strict`): só roda com a PR aberta. O critério "testado no CI" depende disso.
- Pergunta de confirmação interativa e `bypassPermissions` (item 1).
- `GATEFLOW_PORTOES=0` no `settings.json` do usuário.
- Evals: pedem WSL2 e uso pago.
- Corpo fora de UTF-8 gerado por um PowerShell de verdade: o teste usa bytes UTF-16.
- Cobertura não foi medida; `ui-tester` não se aplica, não há tela.
- O push e a PR desta tarefa não passam pelo portão: o plugin instalado é o 0.8.0.

## Para colar (apêndice)

Título: `feat: portão por hook no push e na abertura de PR`

```markdown
Closes #15

## O que muda

- Hook `PreToolUse` (`Bash` e `PowerShell`) roda o `checks.py pr` antes de `git push` e `gh pr create`: com bloqueio, nega com o motivo; sem bloqueio, pede confirmação.
- Só age quando há plano em andamento para a branch enviada. Fora do fluxo, no modo Local e em tarefa concluída, não responde nada.
- Para abrir PR, o corpo precisa estar num arquivo passado em `--body-file`.
- `GATEFLOW_PORTOES=0` no `env` do `settings.json` desliga; o README diz como e quais são os limites.
- O `checks.py pr` ganhou `--head` e `--base-opcional`, e passou a bloquear corpo ausente ou fora de UTF-8.
- Na eval `pode-abrir`, a cópia do plugin sai sem o portão.

## Como foi testado

- Suíte de `tools/tests` no Windows; os testes do portão, das conferências e da retomada também no Linux.
- Ponta a ponta com o Claude Code 2.1.330 em `-p`, num repositório descartável sem remoto: sem evidência, negado; com evidência, pede confirmação; desligado, o comando roda; nas duas ferramentas e dentro de subagente.
- Uma regra quebrada por vez numa cópia: os testes apanharam as 29.

## O que ficou de fora

- A pergunta de confirmação numa sessão interativa e o comportamento em `bypassPermissions` não foram conferidos.
- As evals não foram rodadas.
- O acordo do portão com o modo fila é a #53.
- O portão é trava contra descuido: alias, script, `bash -c`, variável e crases passam.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

🤖 Generated with [Claude Code](https://claude.com/claude-code)

## Evidência
```
