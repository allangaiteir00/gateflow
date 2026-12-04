# 0009. Na fila, a confirmação do `abrir` vale pelo "pode abrir"

Status: aceita · 2026-11-30 · substituída em parte pela [0013](0013-liberar-pelo-painel-com-windows-hello.md)

Substitui em parte a [0008](0008-como-a-fila-abre-tarefas.md): quem responde o "pode abrir" na fila, e a alternativa
"o portão aceitar uma aprovação gravada", que ela deixava para o caso de o dev pedir. Muda o que o portão fazia (#15).

## Contexto
Para abrir a PR de uma tarefa da fila, o dev abria a sessão dela, respondia "pode abrir" e confirmava o `git push` e o
`gh pr create`, e depois cada envio de correção. Em 30/11 ele reclamou de confirmar comando básico, disse que dentro da
fila o "implemento?" não é preciso e que a parada na abertura da PR continua. Num `claude -p` o pedido de confirmação do
portão vira recusa, então uma confirmação só exigia mudar o portão. Mudança numa trava pede o sim dele, dado no mesmo
dia, só para a fila.

## Decisão
- Na fila não há "implemento?". Antes do "pode abrir" a tarefa para só quando há o que escolher, quando a regra de
  decisões manda perguntar ou quando a issue está errada na base. Desvio de caminho único segue e vai para a PR.
- O "pode abrir" vira `gerente.py abrir <n>`, rodado pelo chat da fila. O portão lê esse comando e o confere contra a
  base da fila: com bloqueio do `checks.py pr`, nega; sem bloqueio, pede a confirmação no app, dizendo que ela vale
  como o "pode abrir" e onde está a evidência. Se a linha inteira vai a essa pergunta, grava uma marca
  (`<pasta comum do git>/gateflow/abrir-<n>.json`) com a sessão, o turno e a branch.
- O programa só libera a parada escrita exatamente "pode abrir", com a marca dela, e a gasta; o fim de cada turno
  apaga a marca anterior à parada. O `abrir` não aceita `--base`, opção abreviada nem número em outro formato. Retoma
  a sessão da tarefa com `GATEFLOW_ENVIO=<n>:<branch>:<base>` e sem `gh pr merge`.
- Com a variável, o portão se cala só se tudo na linha é dessa tarefa e escrito inteiro,
  `git push -u origin <branch>:<branch>` sem forçar ou `gh pr create --head <branch> --base <base>`, e nada tem
  bloqueio. Sem o destino, a configuração do git (`remote.<nome>.push`) pode levar o envio a outra branch. No resto,
  pergunta ou nega como antes, e num `-p` a pergunta é recusa.
- Aberta a PR dessa branch, no próprio repositório, a liberação segue na tarefa, e as correções dela sobem sem nova
  pergunta. Sem PR aberta, a próxima resposta do dev à tarefa a retira.
- Fora da fila, e numa sessão da fila que o dev abriu, nada muda. O merge é dele.

## Como foi medido
30/11/2026, Claude Code 2.1.330, Windows 11, repositório descartável com remoto local, três sessões `claude -p` em modo
auto, US$ 0,15 ao todo a preço de API: sem a variável, o push foi recusado; com ela e `--force`, recusado; com ela e
`git push -u origin <branch da tarefa>`, chegou ao remoto. Depois, a revisão local passou a exigir o destino e a base;
essa forma é conferida pelos testes.

## Alternativas descartadas
- **O dev digitar "pode abrir" no chat da fila, sem caixa:** nada técnico impede o modelo do chat de entender mal ou de
  passar um sim que o dev não deu.
- **Deixar como estava:** mantém abrir a sessão, as confirmações do push e da PR e uma por correção.
- **O programa enviar a branch e abrir a PR ele mesmo:** o corpo, os commits da evidência e a revisão são trabalho da
  sessão da tarefa.

## O que não cobre
- A caixa de confirmação do `abrir` não foi vista em todo modo de permissão.
- Com o portão desligado, ou com o comando escrito de um jeito que ele não lê, não há marca e o `abrir` recusa: resta
  abrir a sessão (`sessao <n>`).
- Negada a caixa, a marca fica até o turno seguinte da tarefa. Só uma chamada que o portão não lê a usaria.
- Se a sessão abre a PR e deixa a parada escrita, o aviso do fim do turno ainda oferece o `abrir`; o resumo já diz
  que a PR está aberta.
- Começar uma tarefa dependente com a anterior ainda em PR.

## Consequências
- Duas a três confirmações viram uma.
- O push e a PR rodam na sessão da tarefa, sem ninguém olhando; o dev os vê pela PR.
- Quem puser a variável à mão desliga a pergunta para aquela tarefa e branch, como `GATEFLOW_PORTOES=0` desliga o
  portão.
- A caixa aberta segura o chat da fila até a resposta; o programa continua rodando.
