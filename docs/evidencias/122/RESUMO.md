# Evidência da issue #122 · estimativa de custo e tempo antes de começar

- Issue: #122 (`evaluate --estimar` dá custo e tempo em faixas antes de começar)
- Branch: `feat/122-estimar-custo-e-tempo`, saída da ponta da PR #128 (histórico por tarefa, #121), que ainda está aberta
- Commits desta tarefa: `f129425` (a entrega) e `35241f2` (correções da revisão local)
- Estado: PR aberta contra a `develop`

## O que falta você decidir

Nada a decidir. Não há lição proposta.

Um resultado para você saber antes de abrir: no ensaio do Epic 9 só com o histórico anterior a ele, o **custo estimado ficou bem abaixo do real** (US$ 14,56, faixa de 10,46 a 24,38, contra US$ 39,07 reais). O tempo da IA ficou dentro da faixa (119 min, faixa de 83 a 184, contra 101 reais). A saída avisou o motivo: não havia nenhuma tarefa do mesmo modelo antes do Epic 9. Os detalhes estão em "Ensaio do Epic 9".

## O que foi feito

### O comando
`/gateflow:evaluate --estimar <epic ou descrição>` passa a existir. A skill `evaluate` ganhou uma seção curta de três passos: a IA divide o pedido em tarefas (título, tipo, linhas esperadas e tamanho P, M ou G), grava a divisão em `temp/estimativa.json` e roda `tools/estima.py`, que faz toda a conta. A IA mostra a divisão e a saída como veio; se você ajustar a divisão, ela roda de novo. Nenhuma issue é criada.

### A conta (`tools/estima.py`, novo)
Lê o histórico por tarefa (`~/.gateflow/historico.jsonl`, da #121) e, para cada tarefa da divisão, procura as tarefas entregues mais parecidas:

- **Base:** só tarefa entregue (com merge reconhecido) e com consumo medido. As demais são contadas como "de fora".
- **Parecida** é, nesta ordem: mesmo projeto, modelo, tipo e tamanho; projeto, modelo e tamanho; projeto e modelo; mesmo modelo em qualquer projeto; projeto e tamanho de outros modelos; projeto; tudo. Vale o primeiro grupo com pelo menos 5 casos. Sem nenhum, vale tudo o que houver, dito como "poucos casos".
- **Tamanho** da tarefa do histórico sai das linhas adicionadas (código, teste e texto): P até 100, M até 500, G acima.
- **Modelo** da tarefa do histórico é o principal dela: o de maior preço de saída entre os que ela usou (o Sonnet aparece em quase todas, como subagente).
- **Faixa:** mediana, com o 1º e o 3º quartil. Com poucos casos, da metade do menor ao maior mais 50%. O total soma as medianas e as pontas.
- **Avisos:** poucos casos, base de outro projeto e base de outro modelo, cada um com o número de tarefas afetadas e "o erro tende a ser maior".
- **Sem histórico:** a tarefa e o total saem "não estimado"; não há número.
- **Prazo no calendário:** linha à parte, pelo tempo corrido das conversas das mesmas tarefas, com a suposição escrita (uma tarefa por vez, dev respondendo no ritmo da base). Sem tempo corrido na base, "não estimado, por falta de base".
- **Fecho da saída:** o que não está incluído (coordenação da fila, revisão do CI, sessões na nuvem, horas de pessoa, retrabalho depois do merge) e a frase de que o custo é estimativa em US$ por preço de API.
- **`--salva`** grava a estimativa em `~/.gateflow/estimativas.jsonl` (divisão, base e faixas); a mesma estimativa (projeto e nome) substitui a anterior.
- **`--antes <data>`** usa só as tarefas mergeadas antes da data: é o que permite estimar algo já feito sem olhar para ele.

### O que mudou no que já existia
A tabela de preço por modelo saiu do `tools/evaluate.py` e foi para o `tools/historico.py`, que o `evaluate.py` já importava. Nenhum preço mudou; o `historico.py` ganhou duas funções pequenas (a família do modelo na tabela e o modelo principal da tarefa). O README e o `docs/architecture.md` descrevem o comando e o arquivo novo.

### Ensaio do Epic 9 (#89: o gateflow aprende com as próprias tarefas, 4 tarefas)
Divisão com os tamanhos que as issues diziam antes de começar (M, M, P e M, todas `feat`), modelo Fable 5.2, e `--antes 2026-12-01T19:31` (o primeiro commit do epic). Base: 45 tarefas entregues antes dele. Rodado duas vezes, a saída foi idêntica.

| | Estimado (só com o histórico anterior) | Real |
|---|---|---|
| Custo da IA | US$ 14,56 (10,46 a 24,38) | US$ 39,07 |
| Tempo da IA | 119 min (83 a 184) | 101 min |
| Prazo no calendário | 3,6 h corridas (1,9 a 5,2), uma tarefa por vez | 5,5 h somando o tempo corrido das quatro conversas |

Por tarefa: as três M saíram em US$ 3,88 (3,20 a 6,35) e 32 min (25 a 50), com 19 tarefas de base; a P, em US$ 2,92 (0,86 a 5,33) e 23 min (7 a 35), com 16. O real por tarefa foi de US$ 8,49 a 11,08 e de 20 a 28 min.

Por que o custo errou, e o que a saída disse:
- Antes do Epic 9 não havia nenhuma tarefa do Fable 5.2. A saída avisou: "Sem tarefas do modelo fable-5-2 que sirvam em 4 tarefa(s): custo e tempo vêm de outros modelos e o erro tende a ser maior."
- Os tamanhos declarados estavam errados: as quatro tarefas tiveram de 395 a 807 linhas (uma M e três G pela régua do script). Com as quatro como G, o mesmo histórico dá US$ 36,60 (31,40 a 63,16), que contém o real, mas 246 min, bem acima dos 101.
- Com o histórico de hoje (59 tarefas, 9 delas do Fable 5.2, incluindo as do próprio epic), a mesma divisão dá US$ 33,96 (28,72 a 40,44) e 86 min (80 a 109). Não vale como prova: o epic está na base.

Conclusão honesta: a ferramenta faz a conta certa e diz quando a base é fraca, mas a estimativa só é tão boa quanto o histórico do mesmo modelo e o tamanho que a IA atribui a cada tarefa. Isso bate com o que a issue já dizia (erro mediano de 36% a 48% por tarefa).

## Decisões e desvios

### Desvios
- **"O dev vê a divisão e pode ajustar":** a divisão e a estimativa aparecem juntas, e o ajuste faz a conta rodar de novo, em vez de uma parada antes da conta. A conta é instantânea e sem custo, então a parada só atrasaria.
- **"Mostrado ao lado do real":** o lado a lado do Epic 9 está nesta evidência, montado à mão com os números do histórico. O script não compara com o realizado, que a issue põe fora do escopo.

### Decisões tomadas
- Script novo (`estima.py`) com arquivo de teste próprio, como pede o guia de testes, em vez de crescer o `historico.py`.
- O "Tamanho" escrito nas issues não serve de base: das 9 issues conferidas, 8 dizem M, com tarefas de 395 a 1 969 linhas. O tamanho do histórico sai das linhas.
- Só tarefa entregue entra na base: a que ainda está aberta tem consumo parcial e puxaria a estimativa para baixo.
- Mínimo de 5 casos para um grupo servir de base.
- A tabela de preço mudou de arquivo para o modelo principal poder ser calculado sem duplicá-la.
- A mesma estimativa substitui a anterior, para valer a divisão que você ajustou.

Revisão local (`code-review` em subagente Sonnet, 5 achados):

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | O aviso de outro projeto e de outro modelo aparecia quando a base caía em "tudo o que há", mesmo com casos só do projeto e do modelo | aceito | O aviso passou a sair dos casos que entraram na base, com teste |
| 1.2 | Com menos de 5 casos parecidos, a base passa a tudo o que há e a faixa pode não alargar | descartado | É a regra escrita (grupo com pelo menos 5 casos); nesse caso a saída já diz que a base é de outros modelos ou projetos e que o erro tende a ser maior |
| 1.3 | O total e o prazo ficam "não estimado" se uma tarefa não tem base | descartado | Soma parcial pareceria o total; custo e tempo só ficam sem base com o histórico vazio, e o prazo diz "por falta de base" |
| 1.4 | Linha do histórico com `datas` fora do formato derrubava a estimativa | aceito | A linha fica de fora da base, com teste |
| 1.5 | `tipo` e `modelo` da divisão não eram conferidos | aceito | Divisão com `tipo` ou `modelo` que não é texto sai como inválida, com teste |

### Acompanhamento
- Comparar a estimativa guardada com o realizado (fora do escopo da issue).
- O histórico não guarda o custo por modelo: o "modelo principal" é deduzido pelo preço de tabela.
- Tamanho pelas linhas adicionadas ignora as removidas.

## O que sustenta isso

Escopo tirado do diff contra a ponta da #121: `tools/estima.py` e o teste dele (novos), `tools/historico.py` e `tools/evaluate.py` (tabela de preço), a skill `evaluate`, o README e a arquitetura. 510 linhas adicionadas e 16 removidas em 7 arquivos.

- `python -m unittest test_estima test_historico` (em `tools/tests`): 34 testes, OK, 36 s na primeira rodada; depois das correções da revisão, `test_estima` sozinho: 16 testes, OK, 6 s. Os testes rodam o script pela linha de comando, com histórico escrito em pasta temporária.
- `python -m unittest test_evaluate test_registro test_avalia_terminadas` (pela mudança da tabela de preço): 232 testes, OK, 185 s. Rodou antes das correções da revisão, que só tocaram o `estima.py` e o teste dele.
- `ruff check .`: limpo, com o ruff 0.15.4 da máquina (o CI usa o 0.17.6).
- `python tools/verifica.py`: ok. `claude plugin validate .`: passou.
- Ensaio do Epic 9 com o histórico real desta máquina, duas rodadas com saída idêntica.

Não rodou, e por quê:
- A suíte inteira (`unittest discover`): passa de 40 minutos nesta máquina (lição do projeto); fica para o CI.
- O biome e o teste do `ux-check`: nenhum JavaScript mudou.
- O comando pela skill, de ponta a ponta (a IA dividindo um epic): a skill instalada é a 0.12.0, sem o `--estimar`. A divisão do ensaio foi escrita à mão.
- `--salva` no histórico real: provado só nos testes, para não deixar estimativa de ensaio no seu arquivo.
- Passo de segurança à parte: não se aplica, a revisão local é a única sobre o diff.

## Para colar (apêndice)

```markdown
Closes #122

Depende da #121 (histórico por tarefa), que está na PR #128, ainda aberta: esta branch recebeu a ponta dela por merge. O merge vai na ordem, a #128 primeiro; até lá o diff desta PR mostra também o que é dela.

## Decisões e desvios

### Desvios
- A divisão em tarefas e a estimativa aparecem juntas, e o ajuste do dev faz a conta rodar de novo, em vez de uma parada antes da conta: ela é instantânea e sem custo.
- O lado a lado do Epic 9 com o real está na evidência, montado à mão; o script não compara com o realizado, que a issue põe fora do escopo.
- Risco aceito: no ensaio do Epic 9 só com o histórico anterior, o custo saiu em US$ 14,56 (10,46 a 24,38) contra US$ 39,07 reais, porque não havia tarefa do mesmo modelo e os tamanhos declarados estavam abaixo do real. A saída avisou que o erro tende a ser maior. O tempo da IA ficou na faixa (119 min, de 83 a 184, contra 101).

### Decisões tomadas
- Script novo, `tools/estima.py`, com teste próprio.
- Tamanho da tarefa do histórico pelas linhas adicionadas (P até 100, M até 500, G acima): o "Tamanho" escrito nas issues diz M para tarefas de 395 a 1 969 linhas.
- Modelo da tarefa do histórico é o de maior preço de saída entre os dela; para isso a tabela de preço foi do `evaluate.py` para o `historico.py`, sem mudar preço.
- Só tarefa entregue e com consumo medido entra na base; grupo parecido precisa de 5 casos.
- A mesma estimativa (projeto e nome) substitui a anterior no arquivo.
- Revisão local, 5 achados: 3 aceitos e corrigidos com teste (aviso de base alheia que aparecia sem motivo; linha do histórico fora do formato; `tipo` e `modelo` da divisão sem conferência) e 2 mantidos (com menos de 5 casos parecidos vale tudo o que há, que é a regra escrita e vem com aviso; total "não estimado" quando uma tarefa não tem base, porque soma parcial pareceria o total).

## O que muda

- `/gateflow:evaluate --estimar <epic ou descrição>`: a IA divide o pedido em tarefas e `tools/estima.py` devolve custo (US$, por preço de API) e tempo da IA em faixas, por tarefa e total, com quantas tarefas serviram de base, os avisos, o prazo no calendário separado e o que não está incluído.
- Sem histórico, sai "não estimado". Com poucos casos, sem tarefa do mesmo modelo ou sem histórico do projeto, a saída avisa.
- `--salva` guarda a estimativa em `~/.gateflow/estimativas.jsonl`; `--antes <data>` corta o histórico.
- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `test_estima.py`: 16 testes pela linha de comando (faixas e base, mesmo resultado em duas rodadas, sem histórico, corte por data, poucos casos, outro projeto, outro modelo, prazo, gravação, divisão inválida).
- `test_historico`, `test_evaluate`, `test_registro` e `test_avalia_terminadas`: 250 testes, OK.
- `ruff check .`, `tools/verifica.py` e `claude plugin validate .`: limpos.
- Ensaio do Epic 9 com `--antes`, duas rodadas idênticas.
- Não rodou: a suíte inteira (fica para o CI) e o comando pela skill de ponta a ponta (a versão instalada ainda não tem o `--estimar`).

## Acompanhamento

- Comparar a estimativa guardada com o realizado.
- O histórico não guarda o custo por modelo; o modelo principal é deduzido pela tabela de preço.

## Pendências

- [ ] ação do dev · dev · na liberação, registrar em qual tarefa do portfólio a versão com o `--estimar` entrou
- [ ] conferência · agente · rodar `/gateflow:evaluate --estimar` de ponta a ponta num epic, com a versão liberada instalada

## Evidência
```
