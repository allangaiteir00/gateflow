# Conversa com uma tarefa da fila

Dois comandos do `tools/gerente.py` deixam um programa (o painel) falar com uma tarefa sem abrir o Claude: `mensagem` envia e `conversa` lê. O chat da fila continua usando o `responde`.

## Enviar: `mensagem <n> -`
O texto vai pela entrada padrão e chega à tarefa sem mudança. `--teto USD` aumenta o teto da tarefa. A fila é achada pelo número da tarefa.

| A tarefa | O que acontece | Saída |
|---|---|---|
| parada | a sessão dela é retomada agora com o texto | 0 |
| com turno rodando | a mensagem é guardada e entregue quando o turno acabar | 0 |
| assumida pelo dev (`sessao <n>`), sem sessão aberta | a sessão é retomada com o texto; a tarefa continua sendo do dev | 0 |
| assumida pelo dev, com a sessão aberta em outro lugar | recusa e diz o motivo; nada é guardado | 1 |
| não aberta pelo programa, já entregue, sem worktree ou com o teto no fim | recusa e diz o motivo; nada é guardado | 1 |
| texto vazio | recusa | 1 |
| o turno não pôde ser aberto (erro ao chamar o `claude`, ou a sessão foi aberta no instante do envio) | a mensagem fica guardada e aparece em `esperando`: não envie de novo | 2 |

Regras da entrega:
- **Uma mensagem por turno, na ordem de envio.** Os textos não são juntados. A segunda espera o turno da primeira acabar.
- **Guardada em disco antes de qualquer entrega**, no `gerente.json` da fila: fechar o programa não perde a mensagem.
- **Quem entrega a mensagem guardada** é o `acompanha` (a cada volta), o `inicia` e o próximo `mensagem`. Sem nenhum deles rodando, ela espera.
- A que não pôde ser entregue (teto no fim, sessão aberta em outro lugar, worktree removido) continua guardada, com um aviso na saída, e as seguintes esperam atrás dela. Resolvido o motivo, a próxima volta entrega.
- A mensagem guardada com o turno rodando continua guardada se o dev assumir a tarefa e abrir a sessão antes da entrega: ela chega quando a sessão fechar. Ainda não há como cancelar uma mensagem em espera.
- A parada de um turno que tem mensagem na espera aparece na saída, mas não acorda o chat da fila: a mensagem seguinte já responde.

### A mensagem não libera a PR
Texto como "pode abrir" é só texto. O envio continua sendo liberado apenas pelo `abrir <n>`, com a pergunta do portão ([decisão 0009](decisions/0009-uma-confirmacao-para-abrir-a-pr-na-fila.md)), ou pelo `abrir-hello <n>`, com a confirmação do dev no Windows Hello ([decisão 0013](decisions/0013-liberar-pelo-painel-com-windows-hello.md)). O turno aberto por mensagem não leva a liberação e roda com `git push`, `gh pr create` e `gh pr merge` proibidos. Como no `responde`, a mensagem enviada antes de a PR existir retira a liberação que um `abrir` anterior deu. Com a PR da tarefa já aberta, a liberação é mantida, para o ajuste pedido chegar à PR.

## Ler: `conversa <n> --json`
Só lê arquivos do disco: não consulta o GitHub, não chama modelo e não grava nada. Pode ser chamado a cada poucos segundos. Com `--fila <nome>`, procura só nela. Sem o `--json`, saída 2. Tarefa que o programa não abriu: saída 1. Registro ilegível: saída 2.

```json
{
 "versao": 1,
 "numero": 148,
 "fila": "1",
 "rodando": true,
 "mensagens": [
  {"de": "programa", "texto": "/gateflow:start 148\n…", "quando": "2026-12-03T14:00:02Z", "turno": 1},
  {"de": "tarefa", "texto": "Parei em …", "quando": "2026-12-03T14:21:40Z", "turno": 1, "erro": false},
  {"de": "dev", "texto": "troque a opção B", "quando": "2026-12-03T14:25:10Z", "turno": 2}
 ],
 "esperando": [
  {"texto": "e rode os testes de novo", "quando": "2026-12-03T14:26:00Z"}
 ]
}
```

| Campo | Sentido |
|---|---|
| `versao` | `1`. Sobe quando um campo muda de nome, de tipo ou de sentido. Campo novo não sobe: quem lê ignora o que não conhece |
| `numero`, `fila` | a tarefa e a fila que a abriu |
| `rodando` | há um turno que ainda não foi colhido. Como no [`situacao --json`](situacao.md), quem colhe é o `acompanha` |
| `mensagens` | em ordem. Cada turno dá o que foi enviado e, depois de terminar, a resposta |
| `mensagens[].de` | `programa` (o pedido que abriu a tarefa, ou o que o `abrir` enviou), `dev` (texto do `mensagem` ou do `responde`) ou `tarefa` (a resposta final do turno) |
| `mensagens[].texto` | o texto inteiro. `null` no pedido cujo arquivo não existe mais e na resposta do turno que terminou sem resultado |
| `mensagens[].quando` | hora UTC. Texto do `mensagem`: quando foi enviado. Outro enviado: quando o turno começou. Resposta: quando o turno foi colhido. A ordem é a da lista, não a da hora: a mensagem que esperou o turno anterior tem hora menor que a da resposta que vem antes dela |
| `mensagens[].turno` | o número do turno, a partir de 1 |
| `mensagens[].erro` | só na resposta: o turno terminou com erro, foi interrompido ou não deixou resultado |
| `esperando` | mensagens guardadas, ainda não entregues, na ordem em que serão |

O que a conversa não traz: o que a tarefa escreveu no meio do turno (só a resposta final), o que o dev digitou na sessão aberta num terminal ou no app, e a resposta de um turno que ainda roda. Turno gravado por versão anterior não diz quem escreveu: o primeiro sai como `programa` e os outros como `dev`.

Mudar um campo aqui pede ajustar quem lê, no repositório do painel.
