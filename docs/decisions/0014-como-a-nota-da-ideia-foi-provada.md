# 0014. Como a nota do /ideia foi provada

Status: aceita · 2026-12-20

## Conclusão
- **Prova com tudo travado antes (20/12):** em 89 casos novos e limpos, a nota acertou 74% (±9), contra 53% de quem chuta sempre a classe maior.
- **Venda direta:** 83% (±11) em 46 casos novos, com a base corrigida e registrada antes. Bate com os 84% da calibragem.
- **Venda a empresas:** 65% (±14) em 43 casos novos. Caiu dos 85% da calibragem: a régua separa, mas menos do que parecia.
- **A régua travada falhou antes de ser corrigida.** A pergunta da skill era mais cética que a da calibragem e afundava as notas. Detalhes em "Prova registrada antes".
- **Ainda medido por nós,** em produtos do passado.

## Contexto
A régua da nota não foi escrita de cabeça. Cada critério, peso e etapa da leitura entrou ou saiu depois de testado em produtos
reais com resultado conhecido. Foram cerca de 15 rodadas, em mais de 200 produtos, e custaram mais de US$ 100. Este registro
guarda o método e os números. Os nomes ficam de fora: o repositório não guarda nome de empresa.

## Como se mediu
- **Casos:** produtos reais com resultado conhecido. Deu certo é quem vendeu e se manteve. Não deu é quem não vendeu, ou quem vendeu e quebrou.
- **Sem o futuro:** cada produto foi descrito sem o nome, só com o que se sabia no ano em que nasceu.
- **Vazamento:** um detector recebe só o texto e tenta dizer que empresa é. Juiz e responsável também marcam se reconheceram. Caso reconhecido é cancelado.
  O corte vale só no teste: no uso real, a ideia é avaliada inteira.
- **Juízes:** o Sonnet, sem ferramentas, dá um grau de 0 a 10 por critério seguindo uma régua escrita para 0, 5 e 10. A conta é feita por programa (`skills/ideia/nota.mjs`).
- **Prova:** os pesos são ajustados num grupo, travados e testados em casos que não serviram para ajustar.
- **Motivo:** o conferente classifica cada caso em acerto pelo motivo certo, acerto em parte, acerto por acaso, erro com motivo que fazia sentido ou erro pelo motivo errado.

## O que entrou e o que saiu
| Teste | Resultado | Decisão |
|---|---|---|
| Tabela de pontos com corte, 6 produtos | Pôs o sucesso na frente em 0 de 9 pares | Descartada |
| Nota por sinais, 13 produtos às cegas | 11 de 13 | Seguiu |
| Régua escrita com 11 critérios e pesos | 73% em 45 produtos; 60% em 20 novos | Os números de antes eram otimistas: só vale caso novo |
| Pesquisa na web por critério | 85% para 70% nos 20 nunca vistos | Fora |
| Base de 80 produtos novos | 87% a 89% nos extremos; 58% no meio | A faixa de 40 a 60 virou "risco" no relatório |
| Mais juízes, perfis diferentes, mediana de 3 | Nada passou de 75% | Juízes repetidos medem a variação, não aumentam o acerto |
| Cortar para 4 critérios | 70% para 76% em 80 | Entrou |
| Modelos maiores como juiz | 70%, contra 78% do Sonnet, a 2,5 vezes o custo | Fica o Sonnet |
| Ficha do cliente antes dos juízes | 76% para 70% | Fora |
| Respostas do dono como critério | 76% para 71% | Vão para as apostas, não para a nota |
| Leitura nova: entender, perguntar ao responsável e fechar | 61 para 67 de 80; acertos por acaso caíram de 10 para 3 | Entrou |
| Fundador e pesquisa do setor como critério | Sem ganho | Fora |
| Detector de vazamento | Venda direta: 83% nos não reconhecidos, igual ao total | O vazamento não inflou o acerto |
| Régua de venda direta em venda a empresas | 0 de 11 sucessos | Pediu uma régua própria |
| Régua de venda a empresas | 20 de 22 deixando um de fora; 17 de 19 em casos novos | Entrou, sem o peso da entrada no setor (16 de 19) |
| Um juiz no lugar de três, na prova travada | Venda direta: 97 a 101 de 137, contra 101. Venda a empresas: 37 a 38 de 56, contra 38 | Mesmo acerto. Os três ficam pelo gráfico da dúvida, que custa centavos |
| Sucesso por venda a um comprador fora da conta | Venda a empresas: 7 de 15 nas vendidas, 7 de 13 nas outras | A venda da empresa não explica a queda |
| "Canal" no lugar de "chegar" e "demanda provada" como critério | Venda direta: 36 de 46 com a régua de hoje, 30 a 36 com as novas. Venda a empresas: 36 a 40 de 56, igual à variação entre juízes | Fora |

## Números de hoje
| Modo | Casos limpos | Acerto | Pelo motivo | Por acaso |
|---|---|---|---|---|
| Venda direta | 47 | 39 (84%) | 38 certo ou em parte | 1 |
| Venda a empresas, prova | 19 | 16 (17 com a entrada) | 6 certo e 11 em parte, com a entrada | 0 |
| Venda a empresas, total | 41 | 35 (85%) | — | — |

Por faixa, nos produtos de referência:

| Faixa da nota | Venda direta | Venda a empresas |
|---|---|---|
| Acima de 60 | 88% | 19 de 22 |
| De 40 a 60 | 60% | 1 de 3 |
| Abaixo de 40 | 77% | 15 de 16 |

## Comparação com outros avaliadores
| Avaliador | Acerto | Quem mediu |
|---|---|---|
| Juízes de concurso de planos de negócio (McKenzie e Sansone, 2019) | Sem relação com o resultado | Terceiros |
| Modelo de linguagem sozinho (SSFF, 2024) | 26%: diz que quase tudo dá certo | Terceiros |
| Modelo de linguagem com vários agentes | 50% a 70% | Terceiros |
| Plataforma comercial de dados de investimento | 68% a 79% | A própria empresa |
| Regra simples com 37 critérios (Åstebro e Elhedhli, 2006) | 86% | Terceiros |
| `/ideia`, calibragem | 84% a 85% | Nós |
| `/ideia`, prova travada | 74% (direta 83%, empresas 65%) | Nós |

As medidas não são iguais: a plataforma prevê venda da empresa ou entrada na bolsa, e a `/ideia` prevê se o produto vendeu.

## O que ainda não está provado
- **Medimos nós.** Ninguém de fora conferiu.
- **Poucos casos limpos.** Metade foi reconhecida e cancelada. A venda direta travada tem 46 casos, e a margem é de 11 pontos.
- **Produtos do passado.** A descrição de um produto que existiu vem mais pronta que uma ideia crua.
- **Venda a empresas fraca.** 11 dos 22 que deram certo tiveram nota abaixo de 50.
- **Ponto cego na venda a empresas:** software barato de operar que ninguém comprou. Por isso a leitura pergunta quem já pagou.
- **Motivo certo só em parte.** Na prova travada, a maioria dos acertos pegou uma parte da causa real, não ela inteira.

## Para fechar a prova
- **Mais casos limpos de venda direta,** para a margem cair para uns 5 pontos.
- **Rever a régua de venda a empresas** e provar a nova em casos novos, com registro antes.
- **Registro antecipado:** cada `/ideia` guarda a nota com a data, e o resultado é conferido de 6 a 12 meses depois.
- **Avaliador de fora:** alguém com casos e resultados que nós não vemos roda a nota e conta o acerto.

## Prova registrada antes (20/12/2026, 21:34 UTC)
Escrito antes de existir qualquer caso novo. Nada abaixo muda depois de ver os resultados.
- **Régua e pesos travados:** `skills/ideia/nota.mjs` do commit `7c55705` (sha256 `93d2c001…88d2d`), com as referências do mesmo commit.
- **Casos:** cerca de 400 produtos reais novos, metade de venda direta e metade de venda a empresas. Nenhum deles foi usado antes.
  Cada caso traz o nome, o ano em que nasceu, a descrição com o que se sabia naquele ano, os fundadores, o resultado e a fonte.
- **Fluxo:** o mesmo da skill. Leitura (`LER`), responsável no papel do fundador naquele ano e sem o nome, fechamento (`FECHA`) e 3 juízes com `pergunta(frente)`. A nota é a de `avalia()`.
- **Frente:** um classificador decide pela descrição, com a regra do `SKILL.md`, se é venda a empresas. O rótulo da base só serve para conferir.
- **Cancelamento:** o caso é cancelado quando o detector acerta o nome, algum juiz diz que reconheceu ou o responsável diz que não separou o que sabia na época.
- **Medida principal:** acerto pelo lado do 50 (deu certo com nota de 50 ou mais), nos casos limpos, por modo e no total, com a margem de 95%.
- **Medidas secundárias:** acerto por faixa (acima de 60, de 40 a 60, abaixo de 40), acerto de quem chuta sempre a classe maior, e motivo conferido às cegas numa amostra.

### Primeira metade: a régua travada reprovou
- Em 187 casos julgados, 91 de venda direta ficaram limpos. A régua acertou 52% (±10), o mesmo que chutar sempre "não deu". Deu nota abaixo de 50 a todos os 44 que deram certo.
- A ordem continuou boa: num par com um que deu certo e um que não deu, a nota maior foi a do que deu certo em 74% dos pares.
- **Causa:** a pergunta que a skill manda é mais cética que a da calibragem. Os 80 casos antigos, julgados de novo com ela, mantiveram a ordem (0,88 contra 0,89), mas a nota do meio dos que deram certo caiu de 76 para 38.

### Correção registrada antes da segunda metade (20/12/2026)
- Só a base da venda direta mudou, de -2.027 para -0.18. Ela foi ajustada nos 80 casos antigos julgados com a pergunta de hoje. Os pesos e a venda a empresas ficaram iguais.
- `referencia.json` passou a ter esses 80 casos, com a nota na escala nova.
- A correção foi feita depois de ver a primeira metade. Por isso a primeira metade não conta como prova dela: aplicada a esses casos, daria 69% (±9,5), um número só indicativo.
- **Prova da correção:** os 186 casos ainda não julgados, com `nota.mjs` sha256 `3ce07d79…158b6`. A lista dos 187 já vistos foi guardada antes (sha256 `a024c70c…46f2f`). A medida principal e as secundárias são as de cima.

### Resultado da segunda metade
181 casos julgados, 92 cancelados por vazamento, 89 limpos. US$ 43 na prova toda.

| Modo | Casos limpos | Acerto | Chute da maioria | Deram certo acertados | Não deram acertados |
|---|---|---|---|---|---|
| Venda direta | 46 | 38 (83% ±11) | 54% | 19 de 25 | 19 de 21 |
| Venda a empresas | 43 | 28 (65% ±14) | 51% | 11 de 22 | 17 de 21 |
| Total | 89 | 66 (74% ±9) | 53% | 30 de 47 | 36 de 42 |

| Faixa da nota | Casos | Deram certo |
|---|---|---|
| Acima de 60 | 27 | 21 |
| De 40 a 60 | 18 | 12 |
| Abaixo de 40 | 44 | 14 |

Motivo, conferido às cegas nos 89 casos limpos: um conferente recebeu o caso real e o porquê dos juízes, sem saber que régua era.

| Modo | Acerto pelo motivo certo | Acerto, motivo em parte | Acerto por acaso | Erro com motivo que fazia sentido | Erro pelo motivo errado |
|---|---|---|---|---|---|
| Venda direta | 6 | 31 | 1 | 6 | 2 |
| Venda a empresas | 6 | 21 | 1 | 10 | 5 |

## Onde estão os dados
- `skills/ideia/referencia.json` e `skills/ideia/referencia-b2b.json`: nota, graus e resultado de cada caso, sem nome.
- `skills/ideia/nota.mjs`: régua, pesos e conta.
- `skills/ideia/teste.mjs`: testes da conta.
- As bases com nome de empresa ficam fora do repositório.
