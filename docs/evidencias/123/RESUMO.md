# Evidência da issue #123 · previsto contra realizado ao terminar o epic

- Issue: #123, "Estimativa: previsto contra realizado ao terminar o epic"
- Branch: `feat/123-previsto-contra-realizado`, saída da `develop`
- Commits: `345d51b` (a comparação) e `bdbedf8` (achados da revisão local)
- Estado: PR #134 aberta contra a `develop`

## O que falta você decidir

Nada a decidir. Não há lição proposta para `docs/licoes.md` nem proposta ao plugin.

## O que foi feito

### A comparação (`tools/compara.py`, novo)

Terminado um epic que foi estimado, `/gateflow:evaluate --comparar <epic ou nome>` mostra o previsto contra o realizado. A saída começa pelo veredito, em uma linha para o custo e outra para o tempo da IA: se o real ficou dentro, acima ou abaixo da faixa prevista e em quanto (em valor além da ponta da faixa e em percentual contra a mediana). Depois vem a tabela por tarefa e o total, com custo, tempo da IA e linhas: previsto, real e erro.

O previsto de cada tarefa casa com o realizado pelo número da issue. Estimativa feita antes de as issues existirem recebe os números na hora, com `--issue <posição>=<número>`.

Tarefa sem medição (sem issue, sem registro no histórico, sem merge ou sem consumo medido) aparece como "não medida", com o motivo, e nunca como zero. Nesse caso o veredito vale só para as tarefas medidas, e a saída diz que o total está incompleto.

Tarefa criada depois da estimativa (mesmo epic, issue fora da divisão) aparece em seção própria. O consumo dela entra no realizado do veredito, porque o epic custou isso, mas não na linha de total da tabela, que compara só o que foi estimado.

Com `--salva`, o resultado é gravado em `~/.gateflow/comparacoes.jsonl`, um registro por estimativa; comparar de novo substitui o anterior.

### A estimativa seguinte (`tools/estima.py`)

Cada estimativa nova passa a dizer quantos epics do projeto já foram comparados, em quantos o custo e o tempo reais ficaram dentro da faixa e o erro do custo de cada um. Com menos de 3 epics comparados, diz que ainda não dá para confiar na estimativa para orçar; com nenhum, diz isso também. Só comparação completa (todas as tarefas medidas) entra nessa conta.

Os números da estimativa não mudam por causa do erro: ajuste automático está fora do escopo da issue. O que "pesa nas próximas" é que as tarefas entregues entram no histórico (o passo novo roda o `historico.py` antes de comparar) e que o erro das anteriores fica à vista.

### O fluxo (`skills/evaluate/SKILL.md`, `README.md`, `docs/architecture.md`)

A seção de estimativa do evaluate ganhou um passo, o de comparar ao terminar, e o pedido de `epic` e `issue` na divisão das tarefas. Nenhum agente novo, nenhuma regra nova em `references/rules.md`. O README e a arquitetura citam a comparação e o arquivo novo.

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- Script novo (`compara.py`) em vez de opção no `estima.py`: estimar e comparar leem entradas diferentes e o segundo já tem 300 linhas.
- O casamento é pela issue, com `--issue` para estimativa antiga sem issues.
- O realizado do veredito inclui as tarefas criadas depois; a tabela das estimadas, não.
- Com tarefa não medida, o veredito compara só as medidas e avisa que o total está incompleto.
- No acerto das estimativas, conta só comparação completa e só do próprio projeto; o mínimo para confiar é 3 epics.
- "Pesar nas próximas estimativas" foi entregue como histórico atualizado mais erro exibido, sem mexer na conta.
- O ensaio com dados reais rodou em pasta de usuário temporária, com cópia do histórico: nada foi gravado no `~/.gateflow` desta máquina.

Revisão local (`/code-review medium`, em subagente), seis achados:

| Nº | Achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | A nota das tarefas criadas depois lia o total de tempo, que pode vir vazio | aceito | a nota soma direto das tarefas criadas depois, com teste |
| 1.2 | Branch sem merge da mesma issue ficava fora do realizado, em silêncio | aceito | o consumo dela soma no da tarefa e a saída diz qual branch, com teste |
| 1.3 | Issue repetida em duas tarefas contava o realizado em dobro | aceito | vira erro e nada é gravado, com teste |
| 1.4 | Erro abaixo de 0,5% saía como "0% acima da mediana" | aceito | passa a dizer "menos de 1%", com teste |
| 1.5 | A comparação do próprio epic, ou de estimativa refeita depois, contaria no acerto | descartado | com `--antes`, a comparação terminada depois do corte já fica de fora (teste e ensaio); a estimativa refeita é feita sem ver o epic |
| 1.6 | Importar a classe de apoio do `test_estima` rodaria os testes dele duas vezes | descartado | a classe importada não tem método de teste: o `test_compara` sozinho roda só os dele |

### Acompanhamento

- Ajuste automático da estimativa pelo erro e relatório de vários projetos: fora do escopo, como a issue diz.
- A divisão do Epic 9 não tinha linhas esperadas, então a coluna de linhas previstas do ensaio saiu vazia; o caminho com linhas previstas está coberto só por teste.

## O que sustenta isso

- Escopo do diff: 6 arquivos, +651 −14 (`tools/compara.py`, `tools/estima.py`, `tools/tests/test_compara.py`, `skills/evaluate/SKILL.md`, `README.md`, `docs/architecture.md`).
- Testes: `python -m unittest test_compara test_estima`, em `tools/tests`: 36 testes em cerca de 13 s, todos passando (20 novos em `test_compara.py`). Cinco regras foram quebradas de propósito no código e, nas cinco, um teste caiu.
- `python -m ruff check .`: sem achado.
- `python tools/verifica.py`: "ok: gateflow 0.12.0, 12 componentes".
- `claude plugin validate .`: passou, com o único aviso já aceito (o do `CLAUDE.md` na raiz, decisão 0003).
- Segurança: `checks.py seguranca --base origin/develop` respondeu "segurança: não pede".
- Ensaio do Epic 9 (4 tarefas, issues #85 a #88), com a estimativa refeita só com o histórico anterior a 01/12/2026 19:31 (45 tarefas na base). Arquivos nesta pasta: `epic9.json`, `1-estimativa.txt`, `2-comparacao.txt`, `3-estimativa-seguinte.txt`.
  - Custo da IA: real US$ 39,07 contra previsto US$ 14,56 (faixa de 10,46 a 24,38). Acima da faixa: US$ 14,69 além do teto, 168% acima da mediana.
  - Tempo da IA: real 101 min contra previsto 119 min (faixa de 83 a 184). Dentro da faixa, 15% abaixo da mediana.
  - 4 de 4 tarefas medidas; rodar de novo deu a mesma saída.
  - A estimativa seguinte mostrou "1 epic(s)", custo dentro da faixa em 0, tempo em 1, erro de +168%, e o aviso de poucos epics comparados.
  - Os números batem com os que foram montados à mão na evidência da tarefa anterior (#122, estimativa em faixas).

Não foi rodado:

- a suíte inteira de testes (passa de 40 minutos; fica para o CI);
- `test_historico` e `test_verifica` (os arquivos deles não foram tocados);
- os evals (são da liberação);
- a comparação gravada no `~/.gateflow` real: o ensaio usou pasta temporária.

## Para colar (apêndice)

```markdown
Closes #123

## Decisões e desvios

### Desvios
Nenhum.

### Decisões tomadas
- Script novo (`tools/compara.py`) em vez de opção no `estima.py`.
- Previsto e realizado casam pela issue; estimativa antiga sem issues recebe `--issue <posição>=<número>`.
- O realizado do veredito inclui as tarefas criadas depois da estimativa; a tabela das estimadas, não.
- Com tarefa não medida, o veredito compara só as medidas e diz que o total está incompleto.
- No acerto das estimativas conta só comparação completa do próprio projeto; com menos de 3 epics, a estimativa avisa que não dá para orçar.
- O erro das anteriores é mostrado, mas não muda os números da estimativa (ajuste automático está fora do escopo).
- Revisão local: 6 achados, 4 corrigidos com teste (total de tempo vazio na nota das criadas depois; branch sem merge fora do realizado; issue repetida contada em dobro; erro pequeno escrito como "0% acima") e 2 descartados (o corte `--antes` já tira a comparação do próprio epic; a classe de apoio importada não duplica testes).

## Dependências
Depende da estimativa em faixas (#122, PR #129), que já está mergeada na `develop`. A ordem do merge é a anterior primeiro, e ela já entrou: esta PR não espera nenhuma outra.

## O que muda
- `/gateflow:evaluate --comparar <epic ou nome>`: terminado um epic estimado, mostra o previsto contra o realizado. Veredito primeiro (dentro, acima ou abaixo da faixa, e em quanto), depois custo, tempo da IA e linhas por tarefa e no total.
- Tarefa sem medição fica "não medida", com o motivo, e o total diz que está incompleto.
- Tarefa criada depois da estimativa aparece à parte.
- Cada estimativa nova diz quantos epics já foram comparados, em quantos o real ficou na faixa e o erro de cada um; com menos de 3, avisa que ainda não dá para confiar para orçar.
- Arquivo novo na máquina de quem usa: `~/.gateflow/comparacoes.jsonl`.

- [ ] Só na liberação: versão nova e seção no `CHANGELOG.md` (esta PR não sobe a versão)

## Como foi testado
- `python -m unittest test_compara test_estima` (em `tools/tests`): 36 testes, cerca de 13 s, todos passando; 5 regras quebradas de propósito derrubaram teste.
- `python -m ruff check .`, `python tools/verifica.py` e `claude plugin validate .`: sem achado (o aviso do `CLAUDE.md` é o aceito na decisão 0003).
- Ensaio com o Epic 9 (issues #85 a #88), estimativa refeita só com o histórico anterior: custo real US$ 39,07 contra US$ 14,56 previstos (faixa de 10,46 a 24,38), acima da faixa; tempo da IA 101 min contra 119 (faixa de 83 a 184), dentro.
- Não rodado: a suíte inteira (mais de 40 min, fica para o CI), `test_historico`, `test_verifica` e os evals.

## Acompanhamento
- Ajuste automático da estimativa pelo erro e relatório de vários projetos: fora do escopo da issue.

## Pendências
- [ ] ação do dev · dev · na liberação, registrar em qual tarefa do portfólio a versão liberada entrou (a issue pede; a versão não é desta PR)

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
