# 0012. A mensagem do dev retoma a sessão que ele assumiu, se ela não estiver aberta

Status: aceita · 2026-12-03

Muda um ponto da [0008](0008-como-a-fila-abre-tarefas.md): "dali em diante o programa não retoma aquela sessão".

## Contexto
Pela 0008, a tarefa que o dev assume com `sessao <n>` deixa de ser retomada pelo programa: ele responde na sessão
aberta, e o programa só acompanha pelo plano e pelo `gh`. A regra existe para o programa não escrever numa sessão em
que o dev está trabalhando.

Com o painel, o dev conversa com a tarefa por mensagem (`mensagem <n>`, [formato](../conversa.md)). Assumir uma tarefa,
fechar a sessão e depois não poder mais falar com ela pelo painel obrigaria a reabrir o Claude para cada resposta.

## Decisão
- **O `mensagem` retoma a sessão da tarefa assumida quando ela não está aberta em outro lugar.** A conferência é a
  mesma que já protege a retomada e a limpeza: os registros de sessão viva do Claude Code, pela sessão ou pela pasta
  da tarefa.
- **Com a sessão aberta, recusa e diz o motivo.** A mensagem não é guardada: o dev responde na sessão, ou a fecha e
  envia de novo.
- **A mensagem que já estava guardada não se perde.** Enviada com o turno rodando, ela espera mesmo que o dev assuma
  a tarefa e abra a sessão antes da entrega, e chega quando a sessão fechar. O `conversa` a mostra em `esperando`.
- **A tarefa continua sendo do dev.** A mensagem não devolve a tarefa ao programa: o `responde`, o `abrir` e as
  retomadas automáticas (atualizar a branch, conferências) seguem recusando a tarefa assumida.
- **Só a mensagem do dev faz isso.** Quem escreve o texto é ele; o programa só entrega.
- **A mensagem não libera o envio.** Vale a [0009](0009-uma-confirmacao-para-abrir-a-pr-na-fila.md): só o `abrir`,
  com a pergunta do portão. O turno aberto por mensagem roda com `git push`, `gh pr create` e `gh pr merge` proibidos
  enquanto a PR da tarefa não estiver aberta.

## Alternativas descartadas
- **Manter a regra da 0008 e recusar sempre:** o painel não serviria para a tarefa que o dev abriu uma vez.
- **Devolver a tarefa ao programa na primeira mensagem:** o dev perderia, sem pedir, o que ganhou ao assumir (o
  programa voltaria a retomar a sessão por conta própria).
- **Aceitar e guardar a mensagem enviada com a sessão já aberta:** ela chegaria depois, fora de hora, numa conversa que o dev já
  levou adiante na sessão.

## Limites
- O registro de sessão viva não é contrato publicado do Claude Code (`docs/architecture.md`). Registro ilegível não
  segura a retomada: nesse caso a mensagem pode abrir um turno com a sessão aberta.
- Entre a conferência e a abertura do turno há um intervalo curto em que o dev pode abrir a sessão. Se a segunda
  conferência a vir aberta, a mensagem fica guardada e o comando sai com 2.
- A mensagem guardada pode chegar depois de o dev ter levado a conversa adiante na sessão; não há como cancelá-la.
