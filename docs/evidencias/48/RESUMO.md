# Evidência da issue #48 · o que acorda a fila

- Issue: #48 · Branch: `docs/48-teste-abertura-fila` · base: `develop` (182e47a)
- Commits: `abdbc45`, `9a1777f` (o ADR), `8b11f9f` (achados da revisão local)
- PR autorizada pelo dev em 30/11/2026, contra a `develop`
- Corrigida em 30/11, depois do merge: o `total_cost_usd` de um `--resume` é o acumulado da sessão, e eu o tinha lido
  como o do turno. Mudaram o custo do turno retomado (US$ 0,34, não 0,58), o gasto dos testes (US$ 1,08, não 1,35) e a
  frase sobre o `evaluate`, que conta o planejamento. O apêndice e a seção "O que sustenta isso" ficam como estavam
- Correção em PR própria (branch `docs/48-corrige-custo-acumulado`, base `develop` em `6926ad7`, commit `7689e83`),
  autorizada pelo dev em 30/11. Conferido nela: o gasto refeito a partir dos registros; três turnos no Haiku, que
  mostraram o `--max-budget-usd` de um turno retomado valendo só sobre o turno (uma observação); `verifica.py`,
  `claude plugin validate .`, ruff 0.15.4 e `git diff --check`. Não rodados ali: `tools/tests` (nada em `tools/` mudou;
  ficam com o CI)
- Revisão local da correção, rodada depois de a PR abrir (o fluxo a pede antes da evidência): `code-review` médio, por
  subagente no Sonnet, 7 sugestões e nenhum impeditivo. Seis aceitas e corrigidas: duas já existentes no `sessao.py`
  (Ctrl+C fora do Windows deixava o turno rodando; a dica de retomada saía com `None`) e quatro de texto no ADR (teto
  por tarefa, duas lacunas em "O que não cobre" e a condição para o `evaluate` contar o planejamento). Descartada a do
  apêndice, que fica como estava; o item dele sobre o planejamento está respondido nesta correção
- `sessao.py` depois das mudanças: com processo simulado, o Ctrl+C encerra o turno e a dica sai certa com e sem id; de
  verdade, um prazo estourado (saída 124) e um turno no Haiku (US$ 0,0035, rótulo "US$ da sessão"). O Ctrl+C em macOS
  ou Linux não foi testado

## O que foi posto para o dev decidir

- **"pode abrir" não passa pela fila.** Num turno `claude -p`, o portão pede uma confirmação que ninguém pode
  responder, e o envio é recusado mesmo sem bloqueio. O ADR ficou assim: a fila leva a tarefa até "pode abrir" e, dali
  em diante (incluindo cada envio seguinte), você responde na sessão aberta. O portão não muda. As duas alternativas (o
  programa enviar a branch ele mesmo, ou o portão aceitar uma aprovação gravada) mudam onde você confirma o envio: só
  com pedido seu, se abrir a sessão pesar.
- **Critérios sem teste.** O merge numa fila, a retomada de uma sessão com PR já mergeada e a espera longa (o máximo
  medido foi de 90 s) ficam registrados como não testados. Também não vi a resposta a "pode abrir" numa sessão `-p`
  aberta por você, até a PR. Aceito assim, vão para a #50 como pendências; essa última é a que a decisão acima supõe.
- **Texto das issues.** Os critérios da #48 e da #50 foram reescritos para o gerenciador-programa. Os originais da #48
  continuam dentro dela, recolhidos; os da #50 ficam no histórico de edições do GitHub.
- **A #50 cresceu.** O programa que abre as sessões passou para ela, porque a #49 deixa abrir sessões fora do escopo.

## O que foi feito

O [ADR 0008](../../../docs/decisions/0008-como-a-fila-abre-tarefas.md) registra o mecanismo: o gerenciador da fila é um
programa que abre cada tarefa com `claude -p` numa worktree própria. O fim do processo acorda a fila, o programa lê a
parada no plano da tarefa e a resposta do dev volta por `--resume`. Coordenar não gasta token de modelo. Pelo chat do
desktop, o comando da fila chama o mesmo programa. Para entrar numa tarefa, o dev pede à fila, que a marca como dele e
dá o comando que abre a sessão no terminal ou no app.

A tarefa mudou no meio: ela pedia o teste das ferramentas de sessão do app e do Projects. Com o requisito de funcionar
fora do desktop, os dois saíram sem ser testados.

Junto vai o [`sessao.py`](../../../docs/evidencias/48/sessao.py), que roda um turno `claude -p` e resume o resultado,
para repetir os testes. Ele grava o registro enquanto o turno roda, não sobrescreve um registro anterior, encerra o turno
que passa do prazo e sai com o código do `claude`.

## Critérios da issue: o que foi observado

30/11/2026, Claude Code 2.1.330, app desktop 6.28899.6, Windows 11, gateflow 0.9.0, repositório privado de ensaio.

| Critério | Observado |
|---|---|
| Parada de tarefa e volta da resposta | `/gateflow:start 1` parou em "implemento?" (49 s, US$ 0,24); o plano trouxe `Parada pendente`. `--resume` com "implemento": implementou, revisou e parou em "pode abrir" (76 s, US$ 0,34; a sessão somava US$ 0,58), sem permissão negada. O envio depois dessa parada é recusado no `-p` |
| O que faz a fila seguir depois do merge | **Não testado.** Decisão do ADR: o programa confere o merge pelo `gh` |
| Paralelo, turnos seguidos e teto | `/gateflow:start 3` e `4` juntas: 48 s, saída 0; a 3 parou em "implemento?" (US$ 0,23), a 4 como bloqueada, sem plano (US$ 0,15). Teto estourado: saída 1, `error_max_budget_usd`. Limite de turnos seguidos: não há conversa coordenadora que o app possa deixar de acordar; um limite do plano não foi testado |
| Espera em segundo plano | No terminal, o `-p` esperou 15 s e 90 s e se acordou. Pelo chat do desktop, o chat foi acordado ao fim de turnos de 49 s a 78 s. **Espera longa não testada** |
| Pergunta não repetida na coordenadora | A sessão `-p` não tem nenhuma ferramenta de sessão do app, então não manda recado a um chat pai |
| Sessão com PR mergeada | **Não testado.** `--resume` manteve o contexto, inclusive chamado de outra pasta, sem PR |
| Terminal, chat do desktop e abrir no app | Plugin e comandos carregados no `-p`; o chat do desktop chamou o `claude -p` por `CLAUDE_CODE_EXECPATH`. `claude --desktop --resume <id>` num terminal abriu no app a sessão parada em "pode abrir", com histórico, worktree, branch e modelo, sem título |
| ADR com o que não cobre | ADR 0008, seção "O que não cobre" |
| O que a #50 usa, e o consumo | Mecanismo próprio. Projects: a documentação não o oferece no terminal. Ferramentas do app: só no desktop. Consumo: coordenar não chama modelo; pelo chat do desktop há o gasto dos turnos do chat |

## Desvios

- A issue pedia o teste no app (o que acorda o chat gerenciador, o que o app deixa abrir) e o do Projects. Nenhum foi
  feito, por decisão do dev de 30/11; o texto da issue foi ajustado.
- O "Como testar" fala numa onda de duas tarefas. Uma foi até "pode abrir"; outras duas rodaram juntas só até a
  primeira parada. Nenhuma abriu PR nem teve merge.
- O gasto somou cerca de US$ 1,08 a preço de API (um turno encerrado por prazo não informou o custo), em conferências de
  menos de US$ 1 cada. Com o login da assinatura, conta no limite do plano, sem cobrança à parte. A conferência do teto,
  feita na correção, somou menos de US$ 0,01 e não entra nesse total.
- Observado fora do escopo: no `-p` o título da sessão não existe, e o `evaluate.py --branch` mostra "sem estado"
  (anotado para a #51). O planejamento ele conta, na conversa que chegou à branch da tarefa. O `checks.py task` não lê "Bloqueada por" (anotado para a #49).
  O portão do gateflow barrou, nesta tarefa, um `git push` feito no repositório de ensaio.

## O que sustenta isso

- `python tools/verifica.py`: ok, gateflow 0.9.0, 11 componentes.
- `claude plugin validate .`: passou, com o aviso já existente sobre o `CLAUDE.md` na raiz.
- `python -m unittest discover -s tools/tests`: 346 testes, OK, 340 s.
- `python -m ruff check .`: sem achado (ruff 0.15.4 local; o CI usa 0.17.6). `git diff --check`: limpo.
- Triagem de segurança (`checks.py seguranca`): não pede.
- Revisão local: `code-review` médio, por subagente no Sonnet, 10 achados (3 impeditivos, 7 sugestões), todos aceitos e
  corrigidos no `8b11f9f`. O 1.7 (o script tira todas as variáveis `CLAUDE*` e `ANTHROPIC*`) é intencional e virou só
  documentação. O 1.2 (argumentos depois de `--` no Python 3.11) foi corrigido sem reproduzir no 3.11, que não está
  instalado. Não houve segunda rodada.
- Impeditivo 1.1, reproduzido num repositório descartável com remoto local: o portão respondeu `deny` sem evidência e
  `ask` com ela; o `git push` num `-p` em modo auto foi recusado e o remoto continuou vazio (7 s, US$ 0,07; repetido com
  o script corrigido, US$ 0,01).
- `sessao.py` corrigido: registro existente recusado (saída 1); prazo de 8 s encerrado com saída 124, registro gravado,
  nenhum processo sobrando e a sessão retomada depois; teto estourado, saída 1; sem pedido, saída 2.
- Não rodado: testes do `ux-check` e biome (nenhum JavaScript mudou); não há front. macOS e Linux.
- Os registros crus dos testes ficam fora do repositório: trazem caminhos da máquina.

## Para colar (apêndice)

```markdown
Closes #48

## O que muda
Registra no ADR 0008 como a fila abre tarefas: um programa chama `claude -p`, uma worktree por tarefa; o fim do processo
acorda a fila e a resposta do dev volta por `--resume`. Funciona no terminal e pelo chat do desktop. "pode abrir" e os
envios seguintes o dev responde na sessão aberta, porque no `-p` o portão recusa o envio; o portão não muda. Inclui o
`sessao.py`, que repete os testes.

## Como foi testado
Turnos `claude -p` num repositório privado de ensaio (seção "Como foi medido" do ADR), `python tools/verifica.py`,
`claude plugin validate .`, 346 testes de `tools/tests`, ruff e revisão local. Para repetir: "Como repetir" no ADR.

## O que ficou de fora
Merge numa fila, retomada de sessão com PR mergeada, espera longa, ferramentas de sessão do app, Projects, macOS e
Linux. A fila em si é da #49 e da #50.

## Pendências
- [ ] conferência · agente · testar a fila seguindo depois de um merge e retomar a sessão de uma tarefa com a PR já mergeada · depois de #50
- [ ] conferência · agente · medir uma espera longa, além de 90 s no terminal e de 78 s pelo chat do desktop · depois de #50
- [ ] conferência · agente · responder "pode abrir" numa sessão `-p` aberta pelo dev e ver a confirmação do portão até a PR · depois de #50
- [ ] conferência · agente · ver se a ferramenta da fila lê "Bloqueada por" da issue, que o `checks.py task` não lê · depois de #49
- [ ] conferência · agente · ver se o `evaluate` mostra o estado de uma sessão `-p` e conta o planejamento feito antes da branch · depois de #51
- [ ] ação do dev · dev · apagar o repositório de ensaio e a pasta local dele quando a #50 não precisar mais · depois de #50

## Evidência
```
