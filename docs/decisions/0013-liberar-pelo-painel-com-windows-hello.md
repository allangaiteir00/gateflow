# 0013. Fora do chat, o "pode abrir" é confirmado no Windows Hello

Status: aceita · 2026-12-03

Substitui em parte a [0009](0009-uma-confirmacao-para-abrir-a-pr-na-fila.md): ela dizia que o "pode abrir" da fila só
vinha pelo `abrir <n>`, com a pergunta do portão no app. Passa a existir um segundo caminho, para quem não está no
chat. O `abrir` do chat, a marca dele e o `GATEFLOW_ENVIO` continuam como a 0009 descreve.

## Contexto
O painel da fila mostra as tarefas paradas em "pode abrir", mas para liberar uma o dev tinha de voltar ao chat do
Claude Code: a confirmação da 0009 é uma caixa do app, e programa de fora não a abre. Um botão que só chamasse o
programa liberaria com um clique, e qualquer processo, inclusive uma tarefa, poderia dar esse clique (#149).

## Decisão
- `gerente.py abrir-hello <n>` é o "pode abrir" de um programa (o painel). Ele confere a parada e os bloqueios com a
  mesma função que o portão usa antes do `abrir`, e só então pede a confirmação.
- A confirmação é a janela "Segurança do Windows" (PIN, digital ou rosto), pedida pela API `UserConsentVerifier` por
  meio do PowerShell que vem com o Windows (`tools/hello.py`). O texto da janela diz a tarefa, a branch e a base.
- Só a resposta "verificado" libera. Cancelado, sem Windows Hello configurado, sem resposta em 120 s, saída fora do
  formato ou falha do processo: nada é liberado. Fora do Windows o comando recusa.
- A confirmação vale uma vez, para a sessão, o turno e a branch lidos antes da janela. Depois da resposta o programa
  lê de novo o GitHub, os bloqueios e, com a trava do estado, a parada: se algo mudou ou há bloqueio, recusa.
- A branch vem do plano, que a tarefa escreve. Na janela só entra nome de branch (letras, números e `. / # + -`, até
  120 caracteres), e o texto que passa de 400 caracteres não é cortado: o comando recusa.
- Nada substitui a janela: o comando não tem opção para isso, não lê variável nem arquivo de confirmação, e a marca
  do `abrir` não vale aqui. O PowerShell é o da pasta do sistema, achada pelo Windows, não o do `PATH`.
- Liberada, a tarefa fica como no `abrir`: mesmo pedido à sessão, mesma variável, mesmo `gh pr merge` proibido.
- Numa sessão do Claude Code o portão nega o `abrir-hello`, em qualquer posição entre os argumentos do `gerente.py`:
  ali quem abriria a janela é a IA. No chat, vale o `abrir`.

## Como foi medido
03/12/2026, Windows 11 Pro 10.0.26300, PowerShell 5.1, Python 3.11, conta com PIN do Hello.
- Processo sem terminal (`pythonw`, sem console, entrada que não é terminal) chamando o PowerShell sem janela: a
  janela do Hello abriu visível e na frente em cerca de 0,6 s e devolveu "verificado" nas três vezes em que o dev
  pôs o PIN.
- Sem toque e com prazo de 8 s: a janela fechou sozinha e a resposta foi "sem resposta", em cerca de 13 s.
- Antes de o dev criar o PIN: a API respondeu que não havia Windows Hello, sem abrir janela.
- Os demais casos (cancelado, parada trocada, bloqueio, fora do Windows) são conferidos pelos testes, com a resposta
  do Windows trocada dentro do teste.

05/12/2026, plugin 0.15.0 instalado, tarefa de ensaio parada em "pode abrir" (GitHub simulado), com o `abrir-hello`
rodado pelo dev num PowerShell fora do Claude, duas vezes:
- Janela preenchida: a tarefa foi liberada e a sessão dela recebeu o "pode abrir". Ela viu que o ensaio não tinha o
  que publicar, não enviou nada e continuou parada em "pode abrir".
- Janela cancelada pelo dev: a resposta foi "cancelado", nada foi liberado e nenhum turno foi aberto.

## Alternativas descartadas
- **Só o clique no painel:** qualquer processo da máquina libera, sem o dev.
- **Senha própria do gateflow:** teria de ser guardada em algum lugar que a tarefa também lê.
- **Aprovação gravada em arquivo ou variável:** quem escreve o arquivo se libera; a 0009 já recusava isso.
- **Biblioteca de Python para o WinRT:** dependência a instalar; o PowerShell do Windows já alcança a API.
- **O programa abrir a PR ele mesmo:** segue descartado como na 0009.

## O que não cobre
- Quem controla a máquina como o usuário pode mudar o estado gravado da fila, o plano ou o código do programa, ou
  enviar a branch por fora. A janela protege o caminho do programa, não a máquina.
- O dev que confirma por hábito. No ensaio ele pôs o PIN em janelas cujo texto pedia para cancelar. A janela diz a
  tarefa e a branch, e mais nada impede.
- Fechar a janela por programa não funcionou: o cancelamento na janela real só foi conferido à mão.
- O texto que a janela mostra não foi lido por máquina: a mensagem enviada à API é conferida nos testes, a tela não.
- macOS e Linux: o comando recusa. Windows sem PIN, digital ou rosto: também.
- A sessão do Claude que roda com o portão desligado (`GATEFLOW_PORTOES=0`) chega a abrir a janela; ainda é o dev
  quem tem de confirmar.
- O portão não lê alias, script nem comando montado em variável (README, "Limites"): por esses caminhos a sessão
  também chega à janela.
- Issue fechada com a tarefa parada não segura a liberação, como no `abrir`; o programa só avisa.
- O merge, que continua do dev, e o botão na tela, que é do painel.

## Consequências
- O dev libera a PR sem abrir o chat, com um toque a mais no Windows.
- A fila tem dois caminhos de liberação a manter iguais; por isso a conferência e o envio são as mesmas funções.
- A janela aparece na frente de tudo sem aviso prévio se algum programa chamar o comando: o texto dela é o que diz
  de onde veio.
