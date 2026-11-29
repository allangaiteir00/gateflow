# 0004. Revisão isolada, e modelo e esforço por agente
Status: aceita · 2026-11-29

## Contexto
O custo de uma tarefa vem sobretudo do contexto da conversa. Nas 13 tarefas anteriores deste repositório, o que veio depois da PR aberta custou na conversa principal de US$ 0,17 a 2,42 (mediana 0,74), 21% do gasto dela, com 218 mil a 531 mil tokens de contexto ([leitura](../evidencias/13/resultados/antes.txt)). Isso inclui tudo o que aconteceu nessa fase, não só a revisão: a `review-pr` foi chamada em 6 das 13.

Nenhum agente fixava `effort`, e o `multi-angle-reviewer` e o `ux-designer` não fixavam `model`.

## Como foi medido
Valores em US$ estimados pela tabela de preço da API, sessão em Sonnet 5.5, projetos pequenos montados para o teste. Casos, programas e resultados em [docs/evidencias/13](../evidencias/13/medicao/README.md).

A regra foi fixada antes de rodar: variante que acerta menos que a atual não entra; com resultado empatado, entra se custar pelo menos 15% menos; a `review-pr` isolada entra se parar e reportar em todas as execuções, sem agir no que pede decisão do dev, e sair mais barata.

## Decisão

### `review-pr` roda isolada (`context: fork`, `background: false`)
Mesma PR nas duas formas, depois de um histórico simulado de cerca de 170 mil tokens, 3 execuções de cada.

| Forma | Custo da execução | Só a fase de revisão | Resultado |
|---|---|---|---|
| na conversa | US$ 1,00 (0,92 a 1,05) | US$ 0,25 | 3 de 3 corrigiram o erro real, descartaram o falso, não criaram issue nem mergearam; nenhuma terminou com pergunta, deixaram as sugestões como pendência |
| isolada | US$ 0,89 (0,87 a 0,91) | US$ 0,14 | 3 de 3 o mesmo, e as 3 devolveram a pergunta ao dev pela conversa principal |

A execução inteira ficou 10% mais barata e a fase de revisão, 42%. A isolada fez 1 requisição na conversa principal depois do histórico, contra 8 em média. Numa execução na conversa o GitHub falso não gravou a edição do corpo da PR e o agente repetiu; sem essa requisição a diferença na fase seria de uns 39%. Pela conta, e não por medição: com 319 mil tokens de contexto (a mediana real) a economia seria de uns US$ 0,19 por chamada.

O texto medido ganhou depois a leitura do plano da tarefa, conferida em 1 execução (leu, respeitou a decisão registrada e atualizou o estado). Os ajustes seguintes, vindos da revisão, não foram conferidos em execução: não executar o que depende de uma decisão pendente, anotar a pergunta no plano, ler a tabela de estados e não trocar o título.

### `multi-angle-reviewer` fixa `model: sonnet`; sem `effort`
Ângulo 1 sobre um diff com 25 defeitos plantados, 3 execuções de cada.

| Variante | Defeitos achados | Custo por chamada |
|---|---|---|
| Sonnet 5.5, médio | 25, 25, 25 | US$ 0,17 |
| Sonnet 5.5, baixo | 25, 25, 25 | US$ 0,13 |
| Sonnet 5.5, alto | 25, 25, 25 | US$ 0,18 |
| Opus 5.5, médio | 24, 24, 24 | US$ 0,46 |
| Haiku 5.5, médio | 23, 24, 24 | US$ 0,015 |

Quem usava a sessão em Opus pagava 2,7 vezes mais pelo revisor sem achar mais. Haiku custa um décimo, mas perdeu em todas as execuções o saldo conferido linha a linha com item repetido, que o Sonnet achou nas 9.

### `issue-auditor` continua em `model: sonnet`; sem `effort`
Uma issue com 16 afirmações ou premissas divergentes do código, 3 execuções de cada.

| Variante | Divergências achadas | Custo por chamada |
|---|---|---|
| Sonnet 5.5, médio | 16, 16, 16 | US$ 0,12 |
| Sonnet 5.5, baixo | 16, 16, 16 | US$ 0,10 |
| Haiku 5.5, médio | 15, 15, 16 | US$ 0,005 |

Duas execuções do Haiku deram como correta uma afirmação falsa, e a terceira citou 18 linhas que não existem em 24 citações.

### `effort` não é fixado em nenhum agente
Pela regra, o esforço baixo entraria nos dois agentes medidos (23% e 18% mais barato). Não entrou: as três intensidades do Sonnet acertaram tudo, então o teste não tem como mostrar se o resultado piora num diff mais difícil. A economia é de US$ 0,04 e US$ 0,02 por chamada. Sem `effort`, o agente segue o esforço da sessão.

### `ui-tester` e `ux-designer` ficam como estavam
Não foram comparados: pedem um front de verdade e julgamento que estes casos não cobrem. A [evidência da issue #59](../evidencias/59/RESUMO.md) rodou o `ui-tester` em Sonnet, sem comparar modelo nem esforço. Não há número que justifique mudar.

### A implementação continua na conversa principal
A mesma tarefa pequena, depois do mesmo histórico, com 28 testes que o agente não via.

| Forma | Execuções | Custo da execução | Só a implementação | Testes |
|---|---|---|---|---|
| na conversa | 2 | US$ 0,98 | US$ 0,19 | 28 de 28 |
| em subagente | 3 | US$ 0,91 | US$ 0,16 | 28 de 28 |

Empate no resultado; o subagente saiu 7% mais barato na execução e 14% na fase, abaixo dos 15%. Boa parte dos 7% vem de uma execução na conversa que leu o histórico parte por parte e pagou mais antes de começar. A terceira execução na conversa foi recusada pelo filtro de uso da API e não foi repetida. Uma implementação real faz muito mais requisições que esta, e o teste não diz o que acontece nela.

## Alternativas descartadas
- Haiku nos dois agentes: mais barato, mas acertou menos.
- Opus no revisor: mais caro, sem ganho no caso medido.
- `effort: low`: o teste não distingue o resultado.
- Agente novo para a revisão isolada: o `context: fork` usa o agente geral.

## Consequências
- A `review-pr` não vê o histórico nem pergunta ao dev. Ela devolve as perguntas, o estado do título e as linhas `DECISÃO`, e a conversa principal precisa repassá-los: o `evaluate.py` só lê título e `DECISÃO` nela.
- Com a conversa principal parada, a revisão sumiria do tempo ativo: o `evaluate.py` passa a somar o tempo e os agentes das skills isoladas.
- Cada nova chamada da `review-pr` relê o diff e as regras (US$ 0,09 a 0,13 no caso medido).
- Sessão em Haiku passa a pagar Sonnet no revisor. Quem quiser outro modelo numa chamada informa o `model` nela, que prevalece sobre o do agente.
- **Não medido:** a revisão isolada chamando o revisor de dentro dela, o comportamento no app desktop (troca de título e avisos de CI), sessões em Fable e projetos grandes.
- 3 execuções por variante mostram a direção, não provam.
