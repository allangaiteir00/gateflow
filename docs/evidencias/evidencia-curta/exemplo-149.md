# #149 · O painel libera a tarefa com Windows Hello; falta você testar o cancelar

Issue #149 · branch `feat/149-liberar-com-windows-hello` · commits `3fc6fc3` e `4da46cf` · Estado: **PR NÃO ABERTA**

## O que falta você decidir

1. **Pode abrir a PR?** Ela vai contra a `develop`. A PR #152 (a tarefa de que esta dependia) já está lá.
2. **Teste que só você pode fazer** (vai nas Pendências da PR): numa tarefa de ensaio parada em "pode abrir", rodar
   `gerente.py abrir-hello <n>` fora do Claude, **cancelar** a janela numa e **confirmar** em outra. Só a confirmada
   pode abrir PR. O cancelar na janela de verdade não foi provado: fechar a janela por programa não funcionou.
3. **Lição para `docs/licoes.md`:**
   `- Janela do Windows Hello não fecha por programa: o caminho "cancelado" só se prova com o dev na frente; nos testes, troque a resposta dentro do teste (#149)`

## O que foi feito

- Comando novo: `python tools/gerente.py abrir-hello <n>`. Faz o mesmo que o `abrir` do chat, mas quem confirma é a
  janela do Windows Hello (PIN, digital ou rosto).
- A janela diz a tarefa, a branch e a base. Exemplo: `liberar a tarefa #149 ... envia a branch X e abre a PR contra develop`.
- Cancelado, sem Hello, sem resposta em 120 s, erro ou fora do Windows: nada é liberado.
- Depois da resposta, o programa confere de novo os bloqueios e o GitHub. Se a tarefa andou, recusa.
- Dentro do Claude Code o comando é negado, para a IA não abrir a janela na sua frente.
- Não há opção, variável nem arquivo que pule a janela.
- O `abrir` do chat se comporta como antes.
- Decisão nova, a 0013: diz o que essa proteção não cobre.

## O que foi conferido

- 259 testes dos três módulos tocados: nenhuma falha, 1 pulado.
- Aceitando qualquer resposta do Hello de propósito, os testes falham (8 falhas).
- Revisão: 5 achados, todos corrigidos.
- A janela real abriu e confirmou com o PIN.
- **Não rodou:** suíte inteira (passa de 40 minutos; o CI roda), `claude plugin validate`, teste do `ux-check` (sem tela), o comando
  numa fila de verdade e o cancelar na janela real.
- Desvio: o "cancelado" só foi visto nos testes.
- Desvio: o texto da janela não foi lido por máquina; o teste confere a mensagem enviada ao Windows.

## Apêndice

(Aqui vão as decisões e desvios completos, a tabela da revisão, os comandos com números e o texto para colar, como no
[resumo original](../149/RESUMO.md), sem mudança.)
