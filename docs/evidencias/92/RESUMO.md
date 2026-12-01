# Evidência · #92 · Decisões da revisão local gravadas e mostradas com resumo

- Issue: #92 (G38). Branch: `fix/92-registro-das-decisoes`, base `develop`.
- Commits: 88222e7 (comando e leitura no `evaluate`), 4362463 (correções da revisão local).
- Estado: **PR NÃO ABERTA**.

## O que falta você decidir
Nada a decidir. A versão não sobe (regra do repositório: só na liberação), então `verifica.py --base origin/main` acusa "versão não subiu"; isso é esperado nesta tarefa.

## O que foi feito
**Causa.** No app desktop, o texto escrito entre duas ferramentas pode não chegar à transcrição, e o `evaluate` só lia texto. Nas branches #49 e #50 ele mostrava 0 aceitos e 0 descartados, embora as decisões tivessem sido tomadas.

**Comando novo.** `python tools/checks.py decisao '1.1: aceito · <achado> · <feito>' '1.2: descartado · <achado> · <motivo>'` imprime uma linha `DECISÃO` por entrada. Se qualquer linha estiver fora do formato, sai com erro e não imprime nenhuma. A saída de uma ferramenta é sempre gravada, então a decisão deixa de se perder.

**`evaluate`.** Conta a saída, sem erro, das chamadas desse comando feitas pela conversa principal, e só se toda linha da saída for uma `DECISÃO` no formato. Aceita prefixo (`cd x && ...`), `2>&1` e apóstrofo. Chamada com erro, outro comando e chamada de subagente não contam. Linhas `DECISÃO` em texto gravado seguem contando.

**Textos do fluxo.** `implementation-workflow` §6 e `review-pr` mandam gravar com o comando e colar as linhas em `## Decisões` do plano. A `evidence` monta a tabela dos achados a partir delas. `references/rules.md` manda citar decisão, achado ou tarefa sempre com o resumo, na conversa também. `docs/architecture.md` descreve o contrato.

## Decisões e desvios
**Desvios:** nenhum.

**Decisões tomadas** (revisão local, `code-review medium`; linhas gravadas pelo próprio comando):

| Nº | Achado | Decisão | Feito ou motivo |
|---|---|---|---|
| 1.1 | regex do comando estrita demais | aceito | agora procura o comando e exige saída só com linhas `DECISÃO` |
| 1.2 | decisões vêm de duas fontes e vale a última | descartado | o critério da issue manda o texto gravado continuar contando; "a última vale" já era a regra |
| 1.3 | regra do resumo em item isolado em `rules.md` | aceito | fundida à linha "A pergunta vai inteira na conversa" |
| 1.4 | linha longa em `implementation-workflow` §6 | aceito | parágrafo requebrado, com a instrução de colar em `## Decisões` |
| 1.5 | evidência não dizia de onde vem a tabela | aceito | manda ler as linhas `DECISÃO` do plano |

**Acompanhamento:** detecção de sinais (#85), registro de issues (#86), reincidência (#88) e recuperação de tarefas antigas ficam fora. Tarefas antigas continuam "sem decisão".

## O que sustenta isso
- `python tools/verifica.py`: ok (gateflow 0.9.0, 12 componentes). Com `--base origin/main`: erro de versão, esperado (acima).
- `python -m ruff check .`: passou.
- Suíte inteira (antes das correções da revisão): 541 testes OK, 1 pulado, 890 s. Depois delas, `test_evaluate` e `test_checks`: 210 testes OK, 225 s. A suíte inteira não foi rodada de novo depois das correções, que só tocaram `evaluate.py`, seus testes e textos.
- `claude plugin validate .`: passou com avisos (rodado antes das correções).
- `checks.py seguranca`: não pede passo de segurança.
- Medido: `python tools/evaluate.py --branch fix/92-registro-das-decisoes` mostra 5 achados, 1 impeditivo, 4 aceitos, 1 descartado, 0 sem decisão. Custo da revisão: US$ 0,37.
- **Não rodado:** `ui-tester` (sem front); revisão por IA no CI (o projeto não tem, vale a local); suíte inteira depois das correções.

## Para colar (apêndice)
```
Closes #92

## Decisões e desvios
**Desvios:** nenhum.
**Decisões tomadas:** o comando `checks.py decisao` grava as decisões como saída de ferramenta; o `evaluate` conta essa saída só se toda linha for `DECISÃO` no formato. Revisão local: 5 achados, 4 aceitos, 1 descartado.

## O que a PR faz
Decisões da revisão local passam a ser gravadas por `checks.py decisao`, contadas pelo `evaluate` e mostradas com resumo na evidência; a regra de citar com resumo entra em `rules.md`.

## Como testar
`python tools/verifica.py`; `python tools/checks.py decisao '1.1: aceito · a · b'`; testes em `tools/tests`.

## Acompanhamento
Detecção de sinais (#85), registro de issues (#86), reincidência (#88).

## Pendências
Nenhuma

## Evidência
```
