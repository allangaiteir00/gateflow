# Evidência da issue #5: quanto a revisão rende

- **Branch:** `feat/5-rendimento-da-revisao`, base `develop` (sem conflito)
- **Commits:** `2ee7d40` (entrega), `3f7cb93`, `a879e40` e `17b7b41` (ajustes da revisão), `28da83e` e `f70c4c7` (trazem a `develop`)
- **Arquivos:** `agents/multi-angle-reviewer.md`, `tools/evaluate.py`, `tools/tests/test_evaluate.py`, `skills/evaluate/SKILL.md`, `docs/architecture.md`
- **Estado:** PR liberada pelo dev em 29/11/2026.

## Veredito

**Passou a dar para saber o que o revisor rende, nas tarefas daqui para a frente.** Os dois critérios de aceite foram atendidos. No teste real, a tabela deu os mesmos números que a minha leitura manual. É uma amostra só: uma conversa, rodada no terminal.

No teste, o revisor olhou o diff desta própria tarefa:

- apontou 7 achados em 4 chamadas, e todos foram aceitos;
- 6 deles viraram 5 correções no código (um erro foi apontado nas duas rodadas) e 1 ficou só registrado;
- custou **US$ 1,23** nas chamadas do revisor, cerca de US$ 0,18 por achado aceito; a sessão inteira custou US$ 1,88 e levou cerca de 7 minutos. São estimativas pela tabela de preço de API, não cobrança.

Valeu a pena nesta amostra: três achados eram erros de contagem que os testes que eu tinha escrito não pegavam.

## Como a PR foi aberta

O dev liberou a PR sem pedir mudança. Seguem com ela:

1. Decisão escrita numa conversa bifurcada, sobre relatório anterior à bifurcação, não é ligada a ele (aparece "sem decisão").
2. O pedido da linha de decisão só foi visto funcionando numa conversa no terminal. No app e no fluxo completo, só dá para ver depois da liberação, quando o plugin instalado mudar.

## O que foi feito

### O revisor escreve em formato contável
Cada achado ganhou uma linha fixa, com número, classificação e local, e o relatório termina dizendo o ângulo e quantos achados tem:

```text
ACHADO 1.1 · impeditivo · caminho/do/arquivo:42
...
REVISÃO · ângulo 1 · achados: 1 · REQUER MUDANÇAS
```

Esse fecho e a descrição do agente pedem a quem chamou uma linha por achado, depois de conferir: `DECISÃO 1.1: aceito` ou `DECISÃO 1.1: descartado (motivo)`.

### A avaliação mostra o rendimento
Seção nova "Rendimento da revisão", por revisor e ângulo, com linha de total. A saída do teste real:

| revisor | ângulo | rodadas | chamadas | sem contagem | achados | impeditivos | aceitos | descartados | sem decisão | US$ |
|---|---|---|---|---|---|---|---|---|---|---|
| gateflow:multi-angle-reviewer | 1 | 2 | 2 | 0 | 4 | 3 | 4 | 0 | 0 | 0.72 |
| gateflow:multi-angle-reviewer | 3 | 1 | 1 | 0 | 1 | 0 | 1 | 0 | 0 | 0.31 |
| gateflow:multi-angle-reviewer | 5 | 1 | 1 | 0 | 2 | 0 | 2 | 0 | 0 | 0.20 |
| gateflow:multi-angle-reviewer | total | 2 | 4 | 0 | 7 | 3 | 7 | 0 | 0 | 1.23 |

O registro em `~/.gateflow/evaluations.jsonl` ganhou o campo `revisao` com os mesmos dados. O `formato` continua 2: os campos que já existiam não mudaram.

### Como cada coluna é contada
- **Rodada:** lote de chamadas. Abre outra quando uma chamada começa depois de outra do lote ter terminado. Três ângulos em paralelo são uma rodada.
- **Chamada:** um relatório entregue. Revisor retomado que entrega de novo conta outra; execução que não entregou relatório contável também conta uma.
- **Sem contagem:** relatório sem o fecho (formato antigo, interrompido) ou com a quantidade que não bate. Os achados dele não entram, e a linha mostra `-` quando nenhum pôde ser contado.
- **Aceitos e descartados:** só a linha de decisão da conversa principal, ligada ao relatório mais recente já entregue com aquele número, na mesma conversa. A última vale.
- **Sem decisão:** achado contado sem linha de decisão.

## Conferência dos números

**1. Tarefa com revisão local, contra a leitura manual** (critério 2). Rodei o Claude Code no terminal com o plugin desta branch, sem poder de edição, pedindo a revisão do diff. O pedido não citava a linha de decisão, e a conversa a escreveu nas duas rodadas. Li os relatórios e as respostas antes de rodar o script: as 28 contagens da tabela acima (4 linhas, 7 colunas de contagem) são iguais às minhas.

**2. Tarefas antigas.** Em 9 branches deste repositório, chamadas e rodadas conferem com os horários de início e fim de cada execução do revisor. Todas tiveram uma rodada só; achados e decisões aparecem `-`.

| Branch | Rodadas | Chamadas | Custo do revisor (US$) |
|---|---|---|---|
| `feat/3-registro-de-avaliacao` | 1 | 3 | 1,14 |
| `feat/4-origem-do-gasto` | 1 | 3 | 1,52 |
| `feat/7-evals` | 1 | 2 | 1,62 |
| `feat/11-contexto-inicial` | 1 | 2 | 0,43 |
| `feat/19-descoberta-antes-da-issue` | 1 | 3 | 0,74 |
| `fix/17-assercoes-esperam` | 1 | 2 | 0,60 |
| `fix/leitura-do-implementation-workflow` | 1 | 1 | 0,26 |
| `chore/testes-e-lint` | 1 | 2 | 1,25 |
| `docs/9-documentos-do-repositorio` | 1 | 1 | 0,56 |

Somadas, são 19 chamadas a US$ 8,12: cerca de US$ 0,43 por chamada (a issue citava US$ 0,28, medido em outro conjunto de tarefas).

## Desvios

**Em relação à issue**
- A issue diz "Muda o fluxo: não", mas quem chama o revisor passa a escrever uma linha por achado. Sem isso, aceitar ou descartar não fica registrado em lugar nenhum. O pedido ficou no próprio agente, sem tocar o `implementation-workflow`.
- "Por revisor" virou agente e ângulo, com total por agente.
- A `description` do agente foi reescrita para caber o pedido (515 de 550 caracteres): saiu a lista "arquivo/linha/resumo/cenário de falha".
- Entraram uma linha em "Contratos entre peças" da arquitetura e uma frase na skill `evaluate`.

**Achados da revisão mantidos**
- Decisão em conversa bifurcada (o item 1 de "Como a PR foi aberta"): ficou escrito no cabeçalho do script.

**Limites**
- Nenhum achado foi descartado no teste real: `descartados` só foi exercitado com transcrições inventadas.
- A leitura manual foi minha, que escrevi o script.
- No teste real os relatórios saíram como texto. A entrega pela ferramenta que o app usa foi testada com transcrições inventadas e, para chamadas e rodadas, nas tarefas antigas.
- "Aceito" é o que a conversa anotou; não prova que o achado procede. O mesmo problema apontado em duas rodadas conta duas vezes.
- Tarefas anteriores a esta mudança não têm achados recontados.
- `/code-review`, `ui-tester`, o ângulo 9 feito por quem chama, CI e revisão de pessoa não entram. A #21, que compara revisores, precisa contar o `/code-review` de outro jeito.

## O que sustenta isso

**Gate**, repetido depois de trazer a `develop` pela última vez. Escopo tirado do diff: um script e o teste dele, um agente, uma skill e uma linha de documento.

| Verificação | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 190 testes, 190 passaram, 131 s (Python 3.14, Windows) |
| `ruff check .` | sem apontamentos (ruff 0.15.4; o CI fixa a 0.17.6) |
| `python tools/verifica.py` | ok, 0.8.0, 12 componentes |
| `claude plugin validate --strict`, sem o `CLAUDE.md`, como no CI | passou; 1 aviso da checagem do diretório de plugins, que o guia diz só aparecer no log |
| Regra quebrada de propósito | 27 quebras, uma por vez; algum teste falhou em todas. Duas só passaram a ser pegas depois de teste novo |

**Revisão.** `gateflow:issue-auditor` antes do plano. `multi-angle-reviewer` desta branch, no terminal: ângulos 1, 3 e 5 sobre `2ee7d40` e, depois dos ajustes, ângulo 1 de novo. O critério da issue (ângulo 9) conferi eu.

- Corrigidos, com teste: revisões antigas em sequência contavam como uma rodada; revisor retomado era ordenado antes de chamadas que vieram primeiro; relatório só em texto depois de uma retomada sumia.
- Corrigidos nos testes: parâmetros sem uso e um `replace` desnecessário.

**O que não rodou**
- **Revisão sobre `17b7b41`**, o último ajuste: passou pelos testes e pelas quebras.
- **Experimentos dos revisores:** a sessão no terminal só liberava leitura do git, testes e lint; os achados saíram principalmente de leitura de código.
- **Biome e `ux-check`:** o diff desta tarefa não tem JavaScript.
- **Python 3.11 e Linux:** só no CI da PR.
- **`ui-tester` e `ux-designer`:** não há front.
- **Evals e a skill `evaluate` com o texto novo:** os evals são da liberação; o plugin instalado só muda nela.

**Guias:** `pr_guide.md` e `testes_guide.md` seguidos.

## Para colar (apêndice)

```markdown
Closes #5

## O que muda
- O `multi-angle-reviewer` numera os achados em linhas fixas, fecha o relatório com o ângulo e a quantidade e pede a quem chamou uma linha `DECISÃO <número>: aceito|descartado` por achado.
- A avaliação ganhou "Rendimento da revisão": rodadas, chamadas, achados, impeditivos, aceitos, descartados, sem decisão e custo, por revisor e ângulo. O registro JSON ganha `revisao` (continua `formato: 2`).
- Tarefas antigas mostram só chamadas, rodadas e custo.
- Uma frase na skill `evaluate` e um contrato novo em `docs/architecture.md`.

## Como foi testado
- `python -m unittest discover -s tools/tests`: 190 testes (Python 3.14, Windows); `ruff check .`, `python tools/verifica.py` e `claude plugin validate --strict`.
- 27 regras quebradas de propósito: algum teste falhou em todas.
- Revisão real do diff desta tarefa, no terminal, com o agente novo: 2 rodadas, 4 chamadas, 7 achados aceitos; as contagens da tabela são iguais à leitura manual.
- Em 9 branches antigas, chamadas e rodadas conferem com os horários das execuções.
- O último ajuste da revisão não passou por novo revisor.

## O que ficou de fora
- Decisão escrita em conversa bifurcada sobre relatório anterior à bifurcação.
- O pedido da linha de decisão não foi testado no app nem no fluxo completo.
- `descartados` só foi testado com transcrições inventadas.
- `/code-review`, `ui-tester`, ângulo 9, CI e revisão de pessoa não entram na contagem.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
```
