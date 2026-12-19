# #172 · Com a skill guardada, a IA acerta mais, gasta menos e pede menos texto

Issue #172 · branch `feat/172-reuso` · commits `768b09d`, `37bd8e7`, `602e265`, `6602433`, `e3aaad0` · PR contra a `develop`

## O que falta você decidir

- Quer que testes longos vão sempre para um ajudante mais barato? Aí é uma linha no seu `~/.claude/CLAUDE.md`: `Para rodar suíte de testes, use um general-purpose com model haiku, que devolve só as falhas.` Sai um terço mais barato e três vezes mais lento.

## O problema

O que você aprendia numa tarefa não servia na seguinte, e nada mandava rodar o pré-push do projeto.

## O que foi feito

- Antes de fazer, a IA procura guia e skill já guardados, sem você citar o nome.
- Depois de trabalho difícil ou repetido, ela propõe guardar. Nada é criado sem o seu sim.
- O plano diz o que vai reusar. O que é só rodar vira script.
- A checagem inicial aponta o pré-push do projeto, e as conferências dele rodam antes da evidência.
- Uma linha sua no `~/.claude/CLAUDE.md` é cumprida na etapa que ela nomeia.

## Vale a pena? O custo

Tarefas novas depois de guardar a skill. Valores do meio de cada grupo, pela estimativa do Claude Code.

**Função nova num projeto público** (`more-itertools`)

| | Custo | Tempo | Completas |
|---|---|---|---|
| sem skill (3 rodadas) | US$ 0,29 | 63 s | 1 de 3 |
| com skill (6 rodadas) | US$ 0,22 | 42 s | 6 de 6 |

**Comparativo de repositórios do GitHub**, sem login

| | Você escreve | Custo | Tempo | Certas |
|---|---|---|---|---|
| sem skill | 117 palavras | US$ 0,14 | 27 s | 2 de 3 |
| com skill | 8 palavras | US$ 0,11 | 15 s | 3 de 3 |

- **Sim, vale:** perto de um quarto mais barato e mais rápido. Criar a skill custa uns US$ 0,10 e se paga em 2 ou 3 usos.
- **Por que não é mais:** só abrir a sessão custa perto de US$ 0,09.
- **Varia:** editando arquivo por arquivo, o ganho no projeto quase some.
- **Sem skill, pedido curto:** não entregou o comparativo (0 de 2).

## O que foi conferido

- **Os testes novos acharam uma falha:** a IA não propunha guardar (0 de 2). Com a frase corrigida, propôs 4 de 4.
- Pedido trivial (erro de digitação, pergunta, rodar teste): não propôs (0 de 3).
- A skill foi achada sem ser citada em todas as rodadas.
- Pré-push: a conferência rodou e a publicação **não** rodou.
- Revisão: 7 achados, todos corrigidos.

## O que não foi conferido

- A frase corrigida dentro do fluxo completo do plugin: foi testada só com as regras.
- Tarefa que precisa de login, como você pediu. Só o modelo Sonnet.
- A suíte inteira: fica para o CI.

## Risco que continua

- **Ajudante mais barato:** só com o texto da regra, a IA não delegou (0 de 5). Com a sua linha no `CLAUDE.md`, 3 de 3.
- Poucas rodadas: os percentuais são aproximados.

## Apêndice

### Decisões e desvios

**Desvios**
- Nenhum em relação à issue.

**Decisões tomadas**
- O plano previa só texto. A checagem inicial ganhou a detecção do pré-push porque o ensaio mostrou que o texto não bastava.
- A ferramenta guardada é uma skill com o script dentro, achada pela descrição. Sem carregador nem pasta própria.
- Na fila, a proposta de guardar vira pendência e não segura a tarefa.
- Dos testes intensivos: a proposta virou o fim obrigatório da resposta quando um pedido parecido refaria os mesmos passos; script guardado roda sem ser aberto antes.
- Depois de medir: ajudante só para saída longa; skill curta, sem reler arquivos; comando único documentado não vira skill.

**Acompanhamento**
- Tirar a lista repetida do fim do fluxo e juntar as duas skills: já é a #173.

| Achado | O que era | Decisão | O que foi feito |
|---|---|---|---|
| 1.1 | husky: avisava pré-push sem haver | aceito | lê `.husky/pre-push` e ignora o atalho |
| 1.2 | husky: sumia sem `npm install` | aceito | mesma correção, com teste |
| 1.3 | rodar o que o hook chama podia enviar dados | aceito | rodam só as conferências |
| 1.4 | "Funcionou em" editava skill versionada | aceito | só atualiza sozinho as de `~/.claude/skills` |
| 1.5 | pre-commit: comentário contava, estágio `push` não | aceito | corrigido, com teste |
| 1.6 | predefinição podia pular parada | aceito | não pula parada nem passa por cima de "Decisões" |
| 1.7 | descrição em várias linhas não aparecia | aceito | a busca traz as linhas seguintes |

### O que sustenta isso

- Testes intensivos, `claude -p` com Sonnet e as regras anexadas, plugin desligado. Conferidor automático: no projeto, 7 itens (comportamento com casos não mostrados, `__all__`, arquivo de tipos, docs, README, testes, suíte inteira do projeto); no GitHub, a conta refeita direto na API.
- Projeto, sem skill: US$ 0,217 / 0,322 / 0,288. Com skill: 0,206 / 0,196 / 0,174 e, com a regra final, 0,270 / 0,226 / 0,288. Sem skill, 2 das 3 esqueceram o `__all__` do arquivo de tipos.
- GitHub, sem skill (tópicos `markdown-editor`, `rate-limiting`, `terminal-emulator`): 0,152 / 0,120 / 0,135; uma errou a contagem de excluídos (forks escondidos pela busca). Com skill e a regra final: 0,112 / 0,107 / 0,106.
- Limite do teste: 3 rodadas tentaram o PowerShell, que esse modo não libera (2 sem skill, 1 com). Foram repetidas e ficaram fora das contas.
- Nada foi enviado ao projeto público; o trabalho ficou numa cópia local.

- `python -m unittest discover -s tools/tests -p <arquivo>`, no commit `e3aaad0`: `test_gerente` 184 OK (1 pulado), `test_registro` 50, `test_preflight` 47, `test_etapa` 36, `test_retomada` 32 e `test_roda` 1, todos OK.
- `python tools/verifica.py`: `ok: gateflow 0.16.0, 12 componentes`.
- `ruff check .`: sem erro. `claude plugin validate .`: passou, com avisos (rodado antes das correções).
- Ensaio 1, em projeto descartável: na 2ª tarefa, a skill guardada foi achada entre 15 parecidas; ordem do rastro `INDICE`, `PRE-PUSH`, `PREDEFINICAO`. Na 1ª, o pré-push não rodou só com o texto, e a checagem inicial passou a apontá-lo.
- Ensaio 2: fluxo completo até a evidência, depois o "sim" para guardar; o pré-push do projeto publica junto, e só a conferência rodou.
- Custo: sem skill US$ 0,253 / 0,126 / 0,143; skill da proposta 0,105 / 0,119 / 0,126; enxuta 0,110 / 0,100 / 0,111; com haiku 0,155 / 0,135 / 0,138 (mediana em cada linha). Sessão que só responde "ok": 0,065.
- Saída longa: sem ajudante 0,150 / 0,146 / 0,151 (8 s); com haiku pedido 0,106 / 0,099 / 0,101 (26 s); com a predefinição 0,101 / 0,105 / 0,105 (29 s). As três falhas foram achadas em todas.
- Os arquivos temporários em `~/.claude` foram apagados.
- Sem front: não há telas nem `ui-tester`.
- Não rodado: suíte inteira e evals (não rodam no Windows sem WSL2).

### Para colar

Closes #172

## Decisões e desvios

### Desvios
Nenhum.

### Decisões tomadas
- A ferramenta guardada é uma skill (com script dentro) em `~/.claude/skills`, achada pela `description`. Sem carregador próprio.
- O preflight aponta o pré-push (hook, `core.hooksPath`, husky, pre-commit): no ensaio, só o texto não fez a IA rodá-lo.
- Na fila, a proposta de guardar vira pendência e não segura a parada.
- A proposta de guardar fecha a entrega: com o texto anterior ela não apareceu em tarefa feita pela primeira vez.
- Revisão local: 7 achados, os 7 corrigidos.

## O que muda
- Antes de fazer, a IA procura guias e skills guardadas; depois de trabalho repetido, propõe guardar, só com o sim.
- As conferências do pré-push rodam antes da evidência; o que envia ou publica não roda.
- Uma predefinição no `~/.claude/CLAUDE.md` é cumprida na etapa que nomeia.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- Testes do preflight, roda, etapa, retomada, registro e gerente; `verifica.py`, `ruff` e `claude plugin validate .`.
- Ensaio em projeto descartável: a 2ª tarefa achou a skill sem citar o nome; a conferência do pré-push rodou e o envio não; a IA propôs guardar e criou a skill só com o sim.
- Tarefas novas em projeto público e comparativo pela API do GitHub: com a skill, cerca de um quarto mais barato e mais rápido, 9 de 9 certas contra 3 de 6 sem ela.
- Limite: o envio a um ajudante mais barato só aconteceu com pedido explícito ou predefinição.

## Acompanhamento
- A #173 tira a lista repetida do fim do fluxo.

## Pendências
Nenhuma

## Evidência
