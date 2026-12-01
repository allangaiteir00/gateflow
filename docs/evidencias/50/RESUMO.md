# Evidência da issue #50 · comando `/gateflow:fila`

- Issue: #50 (G25, epic #54)
- Branch: `feat/50-comando-fila`, base `develop` (`fb784e2`)
- Commits: `537eae0`, `e222466`, `c861020`, `40f9dac`
- PR autorizada pelo dev em 30/11/2026 ("pode abrir"), contra a `develop`

**Veredito:** a fila funcionou num ensaio real até a terceira tarefa abrir: abriu o que estava livre, repassou as paradas, percebeu os merges, rodou a conferência sozinha e limpou o que foi entregue. **Não foi ensaiada até "fila concluída".** Em cada tarefa você ainda digita "pode abrir" na sessão dela e confirma o push e a abertura da PR.

## O que falta você decidir

O "pode abrir" abriu a PR com o desvio do item 2 registrado. Os itens 3 a 5 não foram autorizados: nada marcado na PR 79, nada comentado na #53, nenhuma lição gravada.

2. **Resposta do chat maior que a pedida.** A issue pede que o chat acordado responda em uma linha. No ensaio, o Haiku respondeu em 4 linhas e o Sonnet em 12 (repetiu os comandos de abrir a sessão em blocos). O comando já manda "uma linha por acontecimento, sem comentário"; os modelos não seguiram à risca. Aceitar assim, ou apertar o texto e ensaiar de novo (no ensaio, uma conversa custou até US$ 0,15)?
3. **PR 79 (#48):** três conferências do agente que esperavam a #50 foram atendidas neste ensaio e seguem desmarcadas. Marco lá, depois de abrir a PR? Desmarcadas, uma fila que inclua a #48 manda um agente refazê-las.
4. **#53:** comento lá o que você disse no ensaio (digitar "pode abrir" na fila "é paia", e as confirmações a mais incomodam)? Nada foi publicado.
5. **Lição** para `docs/licoes.md` (só entra se você aprovar o texto):
   `- Para testar a cópia local com o plugin instalado, desligue o instalado pelo --settings (enabledPlugins: gateflow@gateflow falso, gateflow@inline verdadeiro): o --plugin-dir sozinho não o troca (#50)`

## O que foi feito

### O comando
`/gateflow:fila <epics ou tarefas>` é novo. Sem argumento, mostra os epics com pendência e pergunta quais; com uma fila já gravada, pergunta se retoma. Com o escopo, mostra o que começa e o que espera, com o motivo, e faz uma pergunta só, "abro?". Nada é aberto antes do sim. O chat só opera o programa: não lê código nem conversa de tarefa, não faz merge e não responde parada por conta própria.

### O programa (`tools/gerente.py`, novo)
Roda sem modelo. Abre cada tarefa pronta num `claude -p`, em modo de permissão `auto`, num worktree próprio, com teto de gasto por tarefa (US$ 15; `--teto` muda). A reserva da sessão é gravada antes de o processo abrir, uma a uma, para uma retomada não abrir a mesma tarefa duas vezes.

- **Paradas:** cada uma aparece uma vez, com o arquivo do texto e a forma de responder. A resposta volta para a mesma sessão. Sessão aberta por você não é retomada pelo programa. "pode abrir" passa a tarefa para você.
- **Pendências:** cada uma aparece uma vez. Só a `conferência · agente`, com a espera cumprida e em PR deste repositório, roda sozinha, numa sessão nova, com teto de US$ 1 e 10 minutos. As outras só aparecem.
- **Limpeza:** confirmado o merge, copia o plano e a evidência para `temp/fila/<n>/` e remove o worktree e a branch local. Mantém, dizendo o motivo, o que tiver mudança sem commit, commit fora da PR, arquivo ignorado que não se refaz, trava ou sessão aberta.
- **Fim:** a fila só é dada como concluída sem tarefa nem pendência aberta, ou quando você manda encerrar; as pendências continuam nas PRs.

O fim do acompanhamento, que roda em segundo plano, é o que acorda o chat.

### O que mudou no que já existia
- `tools/fila.py`: lê as caixas de pendência inteiras (o corte em 150 caracteres podia engolir o `depois de #N`), lista a tarefa do escopo fechada sem entrega e não declara a fila concluída com ela.
- A conferência de processo vivo saiu do `preflight.py` para o `retomada.py`, e os dois programas a usam.
- `README.md`, `commands/start.md` e `docs/architecture.md` descrevem o comando, o programa e os limites.

### Modelo do chat
Recomendado no README: **Sonnet com esforço baixo**. Preço de API, uma rodada por modelo:

| Modelo do chat | O que fez | US$ por conversa |
|---|---|---|
| Haiku | listou, fez a prévia, abriu e repassou paradas; errou uma opção na prévia e corrigiu; não repassou resposta | 0,004 e 0,009 |
| Sonnet, esforço baixo | o mesmo, mais retomar a fila e repassar duas respostas | 0,081, 0,083 e 0,153 |

## Desvios

- **Uma linha ao acordar:** não cumprido à risca no ensaio (decisão 2).
- **Registro da sessão:** a issue pede gravar logo após a abertura; é gravada antes, e desfeita se a abertura falhar.
- **"pode abrir"** é respondido na sessão aberta, não pelo chat da fila: no `claude -p` o portão recusa o push (ADR 0008).
- **Limpeza mais cautelosa** que o pedido ("só se não houver mudança sem commit"): também mantém nos casos listados acima. Com a sessão fechada sem o fechamento no plano, remove mesmo assim (sua decisão).
- **O que o agente pode rodar** ficou em `conferência · agente`, sempre em sessão nova, nunca na da tarefa.
- **Comandos:** `inicia` roda um ciclo e volta, e quem espera é o `acompanha`. `inclui` e `libera` não estavam no plano e vieram da revisão.
- **Ensaio:** parou quando a terceira tarefa abriu, como você decidiu. As respostas de "implemento?" do ensaio fui eu que dei, como operador do teste; os "pode abrir" e os merges foram seus.

## O que sustenta isso

### Gate (Windows, Python 3.14; o CI roda em Ubuntu, Python 3.11)

| Checagem | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 492 testes em 657 s: OK, 1 pulado (link simbólico no Windows) |
| `python tools/verifica.py` | ok: 12 componentes |
| `claude plugin validate .` | passou, com o aviso que já existia |
| ruff 0.15.4 (o CI usa 0.17.6), padrão e alvo py311 | sem achado |
| biome 2.6.9 | sem achado |

- `tools/tests/test_gerente.py` tem 45 testes, com `claude` falso e git de verdade. Quebrei 25 regras do `gerente.py` de propósito e algum teste falhou em todas.
- **Revisão local:** `/code-review` em esforço médio, num subagente Sonnet: 20 achados, todos aceitos, corrigidos no código ou documentados (o bloqueio de push e merge na conferência é por começo de comando e ficou no README como limite). Os commits `c861020` (troca do plugin) e `40f9dac` (README) vieram depois e não passaram por nova revisão.
- **Segurança:** o repositório não tem revisão por IA no CI, então a revisão local é a única sobre o diff e não rodei `/security-review` (roteiro §6). O `checks.py seguranca` aponta "execução de comando" no `gerente.py`. Há contato externo: ele lê issues e PRs do GitHub e manda o texto de uma `conferência · agente` para uma sessão em modo `auto`. A trava é só aceitar PR mergeada deste repositório (não de fork), com teto e sem `git push` nem `gh pr merge` por começo de comando. Quem pode editar o corpo de uma PR do repositório influencia o que essa sessão faz.

### Ensaio real (repositório privado, três tarefas, uma dependendo de outra)

- Nada abriu antes do sim; cada parada apareceu uma vez; um chat novo perguntou se retomava a fila gravada.
- Respostas dadas pela fila chegaram à mesma sessão.
- Duas tarefas chegaram à PR; o `claude --desktop --resume` abriu as duas no app.
- O chat do app vigiou por 17 min, percebeu os dois merges, manteve os dois worktrees (sessão aberta neles, com o motivo), abriu a terceira tarefa, listou uma pendência sua sem tocá-la e rodou a conferência: passou, caixa marcada na PR, US$ 0,10.
- Num chat `claude -p`, a espera passou de 33 min.
- Arquivados os dois chats do app, `limpa` removeu os worktrees e as branches locais.
- A sessão de uma tarefa com a PR já mergeada foi retomada por `claude -p --resume`, com o contexto.
- **Custo medido:** cerca de US$ 2,5 a preço de API (aprovado: US$ 4 a 6). Os turnos de uma das tarefas no app não foram medidos.

### O que não foi rodado

- "Fila concluída" e o `encerra` no real (só em teste automatizado).
- `/gateflow:fila` num chat do app, e a troca do título: o comando só rodou em chats `claude -p`, sem ferramenta de título. No app, rodei o programa direto, em segundo plano.
- Nas sessões abertas no app, o plugin era o instalado (0.9.0), não o desta branch.
- macOS e Linux; fechar o app ou o terminal com tarefa rodando; passar `ANTHROPIC_*` do terminal para as tarefas.
- Cobertura: o projeto não mede. `ui-tester`: não há tela.

## Para colar

```markdown
Closes #50

## Decisões e desvios

### Desvios
- O chat acordado respondeu em mais de uma linha no ensaio (Haiku 4, Sonnet 12), apesar de o comando mandar uma linha por acontecimento.
- A sessão é gravada no registro antes de o processo abrir (e desfeita se falhar), não depois.
- "pode abrir" é respondido na sessão da tarefa, aberta pelo dev: no `claude -p` o portão recusa o push (ADR 0008).
- A limpeza também mantém worktree com commit fora da PR, arquivo ignorado que não se refaz, trava ou sessão aberta. Com a sessão fechada sem o fechamento no plano, remove (decisão do dev).
- Só a `conferência · agente` roda sozinha, em sessão nova.
- Risco aceito: o texto dessa conferência vem do corpo de uma PR mergeada deste repositório e vai para uma sessão em modo `auto`; o bloqueio de `git push` e `gh pr merge` é por começo de comando.

### Decisões tomadas
- Programa próprio (`tools/gerente.py`), separado do `fila.py`, que segue sem abrir sessão.
- Um processo `claude -p` por turno, em worktree destacado `.claude/worktrees/fila-<n>`.
- Teto de US$ 15 por tarefa (decisão do dev); conferência com US$ 1 e 10 minutos.
- `inicia` roda um ciclo e volta; quem espera é o `acompanha`. `inclui` e `libera` vieram da revisão local.
- Modelo recomendado para o chat da fila: Sonnet com esforço baixo.

## O que muda
Comando novo `/gateflow:fila`: com um sim sobre o escopo, um programa sem modelo abre cada tarefa quando ela libera, repassa paradas e pendências uma vez, roda as conferências do agente e remove o worktree do que foi entregue. O `fila.py` passa a ler as pendências inteiras e a não dar por concluída a fila com tarefa fechada sem entrega.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- Suíte: 492 testes, OK, 1 pulado. `verifica.py`, `plugin validate`, ruff e biome sem erro (local, Windows).
- `/code-review` médio: 20 achados, todos tratados. 25 quebras de regra propositais, todas pegas por teste.
- Ensaio real com três tarefas e uma dependência: do comando até a terceira abrir, com dois merges, conferência automática e limpeza. "pode abrir" e merges pelo dev; "implemento?" respondido por quem operou o teste. Cerca de US$ 2,5 a preço de API.
- Não testado: "fila concluída" e `encerra` no real, o comando num chat do app (e o título), macOS, Linux, fechar o app com tarefa rodando.

## Acompanhamento
- Paradas no modo fila e o acordo com o portão: #53.
- Na liberação, registrar em qual tarefa da carteira a versão entrou.

## Pendências
- [ ] conferência · dev · ensaiar a fila até "fila concluída" e o encerramento com pendência · depois de #50
- [ ] conferência · dev · rodar /gateflow:fila num chat do app e ver o título mudar · depois de #50
- [ ] ação do dev · dev · apagar o repositório de ensaio e a pasta local dele · depois de #50
- [ ] decisão · dev · levar para a #53 o pedido de menos confirmações no "pode abrir" · depois de #50

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
