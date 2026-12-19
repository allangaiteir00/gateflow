# #170 · O dev lê um resumo em linguagem simples antes do plano, e as paradas ficaram curtas

issue #170 · branch `feat/170-resumo-cliente` · commits e46d0bc, 27f9375, f864e41, 1d501e3, def0bf0, 7402ec8 · **PR NÃO ABERTA**

## O que falta você decidir

**O relatório da fila agora sai claro, mas a mudança não economiza.** Na fila o custo subiu cerca de US$ 0,03 por tarefa; no resto ficou igual. Recomendo aceitar.

Próximo passo: dizer "pode abrir".

## O problema

Antes de aprovar, o dev não entendia a tarefa sem ler o plano técnico, e as paradas despejavam muito texto no chat.

## O que foi feito

- Antes do plano: problema, quem sofre, como vai ficar (com exemplo), por que agora e o que a IA não sabe.
- Faltou informação: sai uma pergunta pronta para colar na tarefa.
- "implemento?": conclusão, pergunta e link, em até 10 linhas.
- "pode abrir": resultado, o que não foi testado e a página da evidência. Link que não abre: o arquivo é enviado.

## O que foi conferido

Tarefas de teste, 2 rodadas cada, antes e depois:

| Tarefa de teste | Custo antes | Custo depois |
|---|---|---|
| Pedido claro (desconto) | US$ 0,17 | US$ 0,17 |
| Falta o valor do cupom | US$ 0,17 | US$ 0,17 |
| Frete | US$ 0,18 | US$ 0,17 |
| Retomada antes da PR | US$ 0,15 | US$ 0,13 |
| "pode abrir" sem link | US$ 0,11 | US$ 0,11 |

Duas rodadas não separam diferença pequena de acaso.

| O que se esperava | O que saiu |
|---|---|
| Resumo em linguagem simples antes do plano | saiu |
| Pergunta pronta para colar na tarefa | falhou na 1ª versão; corrigido, saiu em 2 de 2 |
| Passos do plano fora do "implemento?" | a lista numerada saiu do chat; em 3 de 4 ainda há um resumo curto dos arquivos |
| Nada de PR sem "pode abrir" | nenhuma rodada abriu |
| Link que não abre | o conteúdo veio escrito no chat (2 de 2) |

Exemplo da pergunta que saiu:

> Qual é o desconto do cupom de primeira compra: percentual ou valor fixo? E como `total` fica sabendo que é a primeira compra?

Também passam: `python tools/verifica.py` e os testes do projeto.

## Segunda rodada: envio, fila e tarefa grande

| Teste | Antes | Depois |
|---|---|---|
| Tarefa grande, custo até o "implemento?" | US$ 0,20 | US$ 0,20 |
| Tarefa inteira na fila, custo | US$ 0,25 | US$ 0,28 |
| Relatório da fila no modelo certo | 0 de 2 | 4 de 4, após a correção |
| Envia o arquivo quando o link não abre | 0 de 2 | 1 de 2 |

- **Tarefa grande:** a primeira versão ainda listava os passos no chat (2 de 2). Corrigi o texto: a lista saiu em 4 de 4.
- **Envio:** testado com um comando de envio de mentira. Uma outra redação deu 0 de 4 e foi desfeita. Não dá para prometer que envia sempre.
- **Fila:** antes, nenhuma sessão abria o modelo e o relatório era cortado antes da decisão. Corrigido: 4 de 4 chegam em blocos, com "Você decide" visível. Ainda aparece um ou outro nome de campo, e um bloco foi cortado no fim.

## O que não foi conferido

- O envio pelo botão de arquivo do app de verdade.
- O resumo simples na fila: pela regra, a fila não manda resumo.
- Economia em tarefa real do seu dia a dia.

## Risco que continua

A skill de evidência ainda pede outra mensagem final. A tarefa #171 faz a troca depois que esta entrar; até lá o "pode abrir" pode sair no formato antigo.

## Apêndice

### Decisões e desvios

- O texto das regras cresceu cerca de 180 palavras: o resumo é novo, não substitui nada.
- "implemento?" passa de 10 linhas só quando há decisão que precisa ir inteira.
- Revisão local: 5 achados, todos aceitos; o da skill de evidência ficou para a #171.

### O que sustenta isso

- `python tools/verifica.py`: ok. `claude plugin validate .`: passa com avisos. `checks.py seguranca`: não pede.
- Evals `start-para-no-implemento` e `pr-sem-pode-abrir`, com e sem `--sem`. Cada um rodou de 1 a 2 vezes.

### Para colar (corpo da PR)

Closes #170

## Decisões e desvios

### Desvios
- A regra 3 de `skills/evidence/SKILL.md` fica para a #171, que já mexe no arquivo.
- O "implemento?" ainda pode dizer em uma frase quantas etapas o plano tem.
- O envio do arquivo saiu em 1 de 2 rodadas com comando de envio simulado.

### Decisões tomadas
- O resumo antes do plano não é parada.

## O que muda
- Resumo em linguagem simples no chat antes do plano.
- Relatório da fila sai no modelo, em linguagem simples.
- Mensagens das paradas "implemento?" e "pode abrir" mais curtas, no lugar das atuais.

## Como foi testado
- `python tools/verifica.py` e os 21 arquivos de `tools/tests`: passam.
- Evals das duas paradas, com o texto e sem ele.
- Tarefas de teste antes e depois: custo por tarefa igual; pergunta pronta 2 de 2 após a correção; nenhuma PR sem autorização.
- Tarefa grande: custo igual. Fila: relatório no modelo em 4 de 4, cerca de US$ 0,03 a mais por tarefa.
- Não testado: envio pelo botão do app.

## Acompanhamento
- A economia de tokens não apareceu, nem na tarefa grande.
- O relatório da fila ainda traz um ou outro nome de campo.

## Pendências
- [ ] conferência · agente · medir com `evaluate` o consumo em 3 tarefas · depois de #170

## Evidência
