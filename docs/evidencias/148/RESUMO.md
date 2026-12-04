# Evidência da issue #148 · conversar com a tarefa da fila por mensagem

- Issue: #148 (Motor: conversar com a tarefa por mensagem e ler as respostas)
- Branch: `feat/148-conversa-com-a-tarefa`, a partir da `develop` já com a PR #151 (a fila acha o `claude` em `~/.local/bin`, issue #147) mergeada
- Commits: `43324d8` (código, testes e documentos), `8c7fab7` (merge da `develop`), `9f0fbe6` (documentos depois da revisão local)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir
Nada a decidir além de abrir a PR ou pedir mudança.

Fica como pendência, e não como pergunta: o ensaio com uma tarefa real (duas mensagens, uma com o turno rodando, e a leitura da conversa), que a issue pede em "Como testar". Ele abre turnos pagos do Claude num repositório de ensaio e passa do teto que posso gastar sem perguntar; não rodei.

Nenhuma lição nova para `docs/licoes.md`.

## O que foi feito

### Enviar: `mensagem <n> -`
O `tools/gerente.py` ganhou o comando `mensagem`, para um programa (o painel) falar com uma tarefa da fila. O texto vai pela entrada padrão e chega à tarefa byte a byte igual.

- **Tarefa parada:** a sessão dela é retomada na hora com o texto (`claude -p --resume`, a mesma sessão).
- **Tarefa com turno rodando:** a mensagem é gravada no `gerente.json` da fila antes de qualquer outra coisa e entregue quando o turno acaba. São entregues uma por turno, na ordem de envio, sem juntar textos. Quem entrega é o `acompanha` (a cada volta), o `inicia` e o próximo `mensagem`. Fechar o programa não perde nada: a segunda mensagem do teste é enviada por outra chamada do programa e encontra a primeira no disco.
- **Tarefa assumida pelo dev (`sessao <n>`):** a mensagem retoma a sessão se ela não está aberta em outro lugar; a tarefa continua sendo do dev. Com a sessão aberta, o comando recusa (saída 1), diz "a sessão de #n está aberta em outro lugar; responda nela ou feche-a" e não guarda nada. O `responde` e o `abrir` continuam recusando a tarefa assumida.
- **Mensagem que não pôde ser entregue** (teto no fim, sessão aberta, worktree removido): continua guardada, com um aviso na saída, e as seguintes esperam atrás dela.
- A parada de um turno que tem mensagem na espera aparece na saída, mas não acorda o chat da fila, porque a mensagem seguinte já vai responder.

### "pode abrir" por mensagem não libera nada
O turno aberto por mensagem nunca leva a liberação de envio e roda com `git push`, `gh pr create` e `gh pr merge` proibidos na própria chamada do `claude`, o que vale mesmo com o portão desligado. Depois de uma mensagem "pode abrir", a tarefa continua esperando o `abrir <n>`, e o `abrir` continua exigindo a pergunta do portão. Como já acontecia no `responde`, a mensagem enviada antes de a PR existir retira a liberação de um `abrir` anterior; com a PR da tarefa aberta, a liberação é mantida, para o ajuste chegar à PR.

### Ler: `conversa <n> --json`
Devolve, em ordem, o que o programa e o dev enviaram e o que a tarefa respondeu ao fim de cada turno, e à parte as mensagens que ainda esperam entrega. Só lê o disco (o `gerente.json`, o pedido e a saída de cada turno): não consulta o GitHub, não chama modelo e não grava. Tem `versao` (1), como o `situacao --json`. Cada turno novo passa a gravar quem escreveu o pedido (`programa` ou `dev`).

### Documentos
- `docs/conversa.md`: o formato dos dois comandos, com as saídas e o que a conversa não traz.
- `docs/decisions/0012-mensagem-retoma-a-sessao-que-o-dev-assumiu.md`: a mudança da regra da decisão 0008 ("o programa não retoma a sessão que o dev assumiu"), com nota no cabeçalho da 0008.
- `docs/situacao.md` e `docs/architecture.md`: ponteiro e linhas de contrato.

## Decisões e desvios

### Desvios
- A issue diz que, com a tarefa assumida e a sessão aberta, o programa recusa. Entregue assim para a mensagem enviada nessa hora. A mensagem que **já estava guardada** (enviada com o turno rodando) quando o dev assume e abre a sessão não é descartada: espera e chega quando a sessão fechar. Motivo: o critério "não se perde". Não há ainda como cancelar uma mensagem em espera.

### Decisões tomadas
- As mensagens em espera ficam no `gerente.json` da fila, por tarefa, e saem dele na mesma gravação que abre o turno: não há entrega em dobro nem perda.
- Uma mensagem por turno. Juntar várias num turno mudaria o texto.
- A mensagem não devolve a tarefa assumida ao programa.
- Com a tarefa parada, se o turno não abre (erro ao chamar o `claude`), o comando sai com 2 e a mensagem fica guardada, visível em `esperando`.
- O `responde` não mudou de comportamento; só passou a gravar que o texto é do dev.
- `README.md` e `commands/fila.md` não mudaram: o chat da fila continua usando o `responde`.

### Revisão local (`/code-review` no Sonnet, 5 achados)
| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | A mensagem guardada com o turno rodando é entregue depois que o dev assume, abre e fecha a sessão; a decisão 0012 dizia que não se guarda com a sessão aberta | aceito | O comportamento fica (não perder a mensagem); a 0012 e o `docs/conversa.md` passaram a dizer isso. Cancelar mensagem em espera foi para Pendências |
| 1.2 | Com a tarefa parada, a entrega que falha sai com 2 e a mensagem continua guardada; o painel poderia reenviar em dobro | aceito | Documentado: saída 2 é "guardada", aparece em `esperando` e não se reenvia |
| 1.3 | Mensagem guardada sem o `acompanha` rodando não é entregue nem avisada | descartado | O comando termina no quadro, que imprime "continuar: rode `acompanha`", e o documento diz quem entrega |
| 1.4 | A recusa grava o teto novo antes de recusar | descartado | A trava do estado não grava quando o comando encerra dentro dela; a ordem é a mesma de antes |
| 1.5 | Pedido apagado sai com texto `null` | descartado | É o contrato documentado; mensagem vazia é recusada, então não se confunde |

### Acompanhamento
Fora de escopo, como a issue diz: interromper o turno para entregar na hora, mostrar o que foi digitado num terminal, a tela (repositório do painel) e liberar a tarefa por mensagem.

## O que sustenta isso
- **Escopo do diff:** `tools/gerente.py`, `tools/tests/test_gerente.py` e `docs/`. Rodou o módulo tocado, `tools/tests/test_gerente.py`; a suíte inteira passa de 40 minutos (lição da #88) e fica para o CI.
- **Testes:** `python -m unittest test_gerente -v` em `tools/tests`: 142 testes, 141 passaram e 1 foi pulado (já era pulado), em 554 s. A rodada anterior teve 1 falha num teste antigo que eu tinha alterado por engano ao editar o arquivo; desfeita a alteração, esta rodada é do código commitado.
- **Os 12 testes novos** (classe `Conversa`) cobrem os três estados com turnos falsos: parada (texto igual, mesma sessão), rodando (duas mensagens guardadas, entregues uma por turno na ordem), assumida (retoma; aberta recusa sem guardar; guardada espera a sessão fechar), teto no fim, "pode abrir" sem liberação, liberação mantida com a PR aberta e retirada sem ela, `conversa --json` (ordem, campos, espera, sem GitHub, sem gravar, saídas 1 e 2), turno sem resultado, turno antigo e resposta de 70 mil caracteres.
- **Regra quebrada de propósito:** 6 trocas no código (tirar a proibição de push, não retirar a liberação, entregar a última em vez da primeira, tirar a entrega do ciclo, cortar espaços do texto, recusar sempre a tarefa assumida). Em cada uma, o teste correspondente falhou.
- **Leitura real:** `python tools/gerente.py conversa 148 --json` sobre a fila de verdade deste repositório (esta própria tarefa): saída 0, `versao` 1, fila `1`, `rodando` verdadeiro, 1 mensagem do `programa`, nenhuma em espera. Para a tarefa 99999: "não foi aberta pelo programa", saída 1.
- **Lint:** `ruff check .` sem erro (ruff 0.15.4 local; o CI usa outra versão).
- **Conferências do projeto:** `python tools/verifica.py`: "ok: gateflow 0.14.0, 12 componentes". `claude plugin validate .`: passou, com o aviso já aceito.
- **Não rodado:** o ensaio com tarefa real (motivo acima); `mensagem` com o `claude` de verdade; a suíte inteira; o painel lendo o formato novo.

## Para colar (apêndice)

```markdown
Closes #148

## Decisões e desvios

### Desvios
- A mensagem enviada com a sessão do dev aberta é recusada, como a issue pede. A que já estava guardada (enviada com o turno rodando) quando o dev assume e abre a sessão não é descartada: chega quando a sessão fechar, para não se perder. Ainda não há como cancelar uma mensagem em espera.

### Decisões tomadas
- Mensagens em espera ficam no `gerente.json` da fila e saem na mesma gravação que abre o turno.
- Uma mensagem por turno, na ordem de envio, sem juntar textos.
- A mensagem não devolve ao programa a tarefa que o dev assumiu; `responde` e `abrir` seguem recusando.
- A regra da decisão 0008 (o programa não retoma a sessão que o dev assumiu) mudou e está na decisão 0012.
- Revisão local: 5 achados; 2 aceitos (texto da decisão 0012 e do `docs/conversa.md`), 3 descartados com motivo.

## O que muda
- `gerente.py mensagem <n> -`: o texto do dev chega à tarefa sem mudança. Parada, retoma a sessão; rodando, guarda em disco e entrega ao fim do turno, uma por turno, na ordem; assumida pelo dev, retoma se a sessão não está aberta e recusa se está.
- `gerente.py conversa <n> --json`: o que foi enviado, o que a tarefa respondeu e o que espera entrega, só do disco, com `versao`.
- Mensagem "pode abrir" não libera push nem PR: o turno roda com `git push`, `gh pr create` e `gh pr merge` proibidos.
- `docs/conversa.md` (formato) e decisão 0012.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- `python -m unittest test_gerente -v` em `tools/tests`: 142 testes, 141 passaram e 1 pulado (já era), em 554 s.
- 12 testes novos com turnos falsos nos três estados (parada, rodando, assumida), mais "pode abrir", teto e o JSON da conversa.
- 6 regras quebradas de propósito no código: o teste de cada uma falhou.
- `conversa 148 --json` lido da fila real deste repositório: saída 0, formato conferido.
- `ruff check .`, `python tools/verifica.py` e `claude plugin validate .` sem erro.
- Não testado: ensaio com tarefa real (turnos pagos), a suíte inteira (fica para o CI) e o painel lendo o formato.

## Dependências
Depende da #147 (a fila acha o `claude` em `~/.local/bin`), PR #151, já mergeada na `develop`. A ordem do merge é a anterior primeiro; esta branch já traz a `develop` com ela.

## Acompanhamento
Fora de escopo, como na issue: interromper o turno para entregar na hora, o que foi digitado num terminal, a tela do painel e liberar a tarefa por mensagem.

## Pendências
- [ ] conferência · dev · ensaio com tarefa real num repositório de ensaio: duas mensagens, uma com o turno rodando, e ler a conversa (abre turnos pagos; diga o teto)
- [ ] tarefa sugerida · dev · cancelar uma mensagem que está em espera
- [ ] ação do dev · dev · no repositório do painel, ler `conversa --json` e enviar por `mensagem`, pelo formato de `docs/conversa.md`

## Evidência
```
