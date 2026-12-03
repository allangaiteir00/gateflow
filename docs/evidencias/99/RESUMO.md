# Evidência da issue #99 · sinal `decisao-sem-registro`

- Issue: #99, `[sinal] decisao-sem-registro · regra descumprida`, etiqueta `a validar`, cinco ocorrências
- Branch: `fix/99-decisao-junto-de-outro-comando`, a partir da `origin/develop` (4dd2898)
- Commits: `64dba0a` (correção e testes) e `b8d5ce6` (ajuste da revisão local)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

Nada a decidir. Não há lição proposta.

## O que foi feito

### Validação do sinal

A issue pedia validar antes de corrigir: abrir o relatório da revisão e procurar a linha `DECISÃO` de cada achado. Nas cinco tarefas em que o sinal apareceu (registro dos sinais, avaliar no início, quadro da fila, resumo da fila e relatório de parada), a conversa principal decidiu cada achado e gravou com `checks.py decisao`, sem erro, com todas as linhas no formato. A regra do §6 foi cumprida. O defeito é do registro: o `evaluate` não lia essas gravações, e por isso contava todos os achados como sem decisão.

### Como reproduzir

`python tools/evaluate.py --branch <branch>`, sem `--salva`, no código da `develop`. O sinal dispara em quatro das cinco tarefas (a do registro dos sinais já estava coberta pela correção anterior da leitura das decisões):

| Tarefa | Antes | Depois |
|---|---|---|
| avaliar no início (`feat/87-avaliar-no-inicio`) | 5 achados, 5 sem decisão | 5 achados, 3 aceitos, 2 descartados, 0 sem decisão |
| quadro da fila (`feat/107-quadro-da-fila`) | 5 e 5 | 4 aceitos, 1 descartado, 0 sem decisão |
| resumo da fila (`feat/112-resumo-da-fila`) | 4 e 4 | 4 aceitos, 0 sem decisão |
| relatório de parada (`feat/108-relatorio-de-parada`) | 5 e 5 | 3 aceitos, 2 descartados, 0 sem decisão |
| registro dos sinais (`feat/86-registro-dos-sinais`) | não disparava | 5 aceitos, 1 descartado, 0 sem decisão |

### Causa

Duas, em `tools/evaluate.py`:

1. A saída do comando só contava se **todas** as linhas fossem `DECISÃO`. Quando a gravação ia na mesma chamada de outro comando (`git commit && git log && checks.py decisao`, ou um script antes), a linha do outro comando anulava todas as decisões. Foi o caso de quatro tarefas.
2. Só a ferramenta `Bash` era lida. No Windows a sessão também grava pelo `PowerShell`, que era ignorado. Foi o caso do relatório de parada (que tinha as duas causas).

Procurei o mesmo filtro por nome de ferramenta no resto de `tools/`: só existia nesse ponto.

### Correção

O `evaluate` agora lê a gravação feita pelo `Bash` ou pelo `PowerShell`, sozinha ou junto de outros comandos. Da saída, sem erro, conta a linha `DECISÃO` no formato do comando cujo número e decisão (`1.1: aceito ·`) estão no texto da chamada; a linha que outro comando imprimiu (um `grep` no plano, por exemplo) fica de fora. Uma linha `DECISÃO` fora do formato continua anulando a saída inteira, e chamada com erro continua não contando. `docs/architecture.md` descreve a leitura nova. O formato do registro não mudou.

### Teste antes e depois

Antes da correção, `python -m unittest discover -s tools/tests -p test_evaluate.py -k RendimentoDaRevisao`:

```
FAIL: test_decisao_gravada_junto_de_outro_comando_conta
AssertionError: Tuples differ: (1, 0, 0, 0, 1) != (1, 0, 1, 0, 0)
FAIL: test_decisao_gravada_pelo_powershell_conta
AssertionError: Tuples differ: (1, 0, 0, 0, 1) != (1, 0, 1, 0, 0)
Ran 31 tests in 13.555s
FAILED (failures=2)
```

Depois, com o terceiro teste que a revisão pediu:

```
Ran 32 tests in 13.725s
OK
```

## Decisões e desvios

### Desvios

- A issue aponta `skills/implementation-workflow/SKILL.md` como o arquivo do plugin. A validação mostrou que a regra foi seguida; a correção foi em `tools/evaluate.py`, que lê o registro. O texto da skill não mudou.

### Decisões tomadas

- Aceitar a gravação junto de outros comandos, em vez de mandar a skill rodar o comando sozinho: a leitura fica certa também nas conversas já gravadas, e não depende de o modelo obedecer.
- A etiqueta da issue (`a validar`) não foi trocada nesta tarefa: fica nas pendências, como ação do dev.
- Revisão local (`code-review`, no Sonnet): 4 achados, 2 impeditivos.

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | linha `DECISÃO` impressa por outro comando da mesma chamada (`grep`, `cat`) passaria a contar | aceito | só conta a linha cujo número e decisão estão no texto da chamada, com teste |
| 1.2 | linha com BOM do PowerShell seria perdida, e linha de erro sem `DECISÃO` não anula | descartado | a saída real do PowerShell, na transcrição do relatório de parada, chega sem BOM e conta; o `checks.py decisao` é tudo ou nada, então no erro não imprime linha `DECISÃO` |
| 1.3 | o erro da chamada inteira descarta a decisão gravada quando um comando posterior falha | descartado | comportamento anterior à mudança, coberto por teste que exige não contar chamada com erro; nenhuma das cinco ocorrências caiu nisso |
| 1.4 | comando só citado em texto (mensagem de commit) marcava a chamada como gravação | aceito | resolvido pelo ajuste do 1.1: sem o argumento da decisão no texto da chamada a linha não conta, com teste |

### Acompanhamento

- Decisão gravada numa chamada em que um comando posterior falha não é contada (achado 1.3). Não apareceu em nenhuma ocorrência; se aparecer, o sinal volta a disparar e mostra.

## O que sustenta isso

- Escopo tirado do diff: `tools/evaluate.py`, `tools/tests/test_evaluate.py` e `docs/architecture.md` (36 linhas a mais, 15 a menos). Módulo identificável: rodei os testes dele e os de `test_registro.py`, que monta à mão a conversa lida pelos sinais.
- `python -m unittest discover -s tools/tests -p test_evaluate.py`: 160 testes, 76,6 s, OK (commit `b8d5ce6`).
- `python -m unittest discover -s tools/tests -p test_registro.py`: 50 testes, 2,8 s, OK.
- `python -m ruff check .`: sem erro. `python tools/verifica.py`: `ok: gateflow 0.12.0, 12 componentes`.
- Reprodução refeita depois da correção nas cinco tarefas: o sinal não dispara em nenhuma (tabela acima).
- Segurança: o projeto não tem revisão por IA no CI; a revisão local é a única sobre o diff, sem passo à parte.

Não rodou:

- A suíte inteira (`python -m unittest discover -s tools/tests`): passa de 40 minutos nesta máquina e fica para o CI.
- O lint do biome e `claude plugin validate`: o diff não toca JavaScript nem o manifesto.
- Os evals: a mudança é em script, não em texto de skill.
- Título da sessão: a ferramenta não existe na tarefa da fila; o estado ficou no cabeçalho do plano.

## Para colar (apêndice)

```markdown
Closes #99

## Decisões e desvios

### Desvios

- A issue aponta `skills/implementation-workflow/SKILL.md`. A validação mostrou que a regra do §6 foi cumprida nas cinco ocorrências: as decisões foram tomadas e gravadas com `checks.py decisao`. O defeito era a leitura do `evaluate`, e a correção foi em `tools/evaluate.py`; o texto da skill não mudou.

### Decisões tomadas

- Aceitar a gravação junto de outros comandos, em vez de mandar a skill rodar o comando sozinho: vale também para as conversas já gravadas e não depende de o modelo obedecer.
- Revisão local (`code-review`): 4 achados, 2 aceitos e 2 descartados.
  - 1.1, aceito: linha `DECISÃO` impressa por outro comando da mesma chamada passaria a contar. Só conta a linha cujo número e decisão estão no texto da chamada, com teste.
  - 1.2, descartado: linha com BOM do PowerShell seria perdida. A saída real do PowerShell chega sem BOM e conta; no erro, o `checks.py decisao` não imprime linha `DECISÃO`.
  - 1.3, descartado: o erro da chamada inteira descarta a decisão quando um comando posterior falha. É o comportamento anterior, coberto por teste, e nenhuma ocorrência caiu nisso.
  - 1.4, aceito: comando só citado em texto marcava a chamada como gravação. Resolvido pelo ajuste do 1.1, com teste.

## O que muda

O `evaluate` deixava de contar a decisão da revisão local em dois casos, e o sinal `decisao-sem-registro` disparava com todos os achados sem decisão:

- gravação na mesma chamada de outro comando (`git commit && git log && checks.py decisao`): a linha do outro comando anulava a saída inteira;
- gravação pelo `PowerShell`: só o `Bash` era lido.

Agora ele lê as duas ferramentas e conta, da saída sem erro, a linha `DECISÃO` cujo número e decisão estão no texto da chamada. Linha `DECISÃO` fora do formato segue anulando a saída, e chamada com erro segue sem contar.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- Reprodução com `python tools/evaluate.py --branch <branch>` nas cinco tarefas das ocorrências: antes, o sinal disparava em quatro (5, 5, 4 e 5 achados sem decisão); depois, em nenhuma, com todos os achados decididos.
- Testes novos falharam antes da correção (`(1, 0, 0, 0, 1) != (1, 0, 1, 0, 0)`) e passam depois.
- `test_evaluate.py`: 160 testes OK. `test_registro.py`: 50 OK. `ruff check .` e `tools/verifica.py` sem erro.
- Não rodou aqui: a suíte inteira, que fica para o CI.

## Acompanhamento

- Decisão gravada numa chamada em que um comando posterior falha não é contada. Não apareceu em nenhuma ocorrência.

## Pendências

- [ ] ação do dev · dev · trocar a etiqueta da issue #99 de `a validar` para `confirmado`: a validação mostrou defeito do registro, corrigido aqui
- [ ] ação do dev · dev · na liberação que levar esta correção, rodar `python tools/registro.py --correcao decisao-sem-registro=X.Y.Z`, para as ocorrências seguintes serem comparadas com a versão

## Evidência
```
