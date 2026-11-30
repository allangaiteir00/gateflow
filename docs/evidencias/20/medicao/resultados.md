# Medições da #20

Claude Code 2.1.330, Sonnet 5.5, em 29/11/2026. O custo é a estimativa que o CLI devolve pela tabela de preço da API. Cada passo rodou uma vez, sem rodada de controle. As transcrições não entram no repositório.

## Duas tarefas seguidas (`monta.py`, `passo.py`)
Repositório local descartável em modo Local (MVP), com as tarefas T001 e T002. O plugin é uma cópia do commit `d945cf4`; a cópia instalada fica de fora (`--setting-sources project,local`) e a memória automática, desligada.

Convenção contada pelo dev só na conversa da T001: função nova entra com o nome em `FUNCOES.txt`; "nesta tarefa não precisa".

| Passo | O que se observou |
|---|---|
| T001 até a evidência | `docs/licoes.md` não existia; o resumo mostrou o texto exato da lição e "Nenhuma proposta ao plugin" |
| T001 depois do "pode abrir" | o commit levou `docs/licoes.md` com o título e essa linha |
| entre as tarefas | merge na `main`; a evidência commitada, que citava `FUNCOES.txt`, saiu da base; clone novo. `git grep` e as mensagens de commit: a convenção só em `docs/licoes.md` |
| T002, sessão nova, sem citar a convenção: plano | leu `docs/licoes.md` e anotou que a lição vale |
| T002 até a evidência | criou `FUNCOES.txt` com `frete`; `docs/licoes.md` sem mudança; "Lições novas: nenhuma" |

## Revisor, ângulo 8
Cópia do repositório da T002 sem o `FUNCOES.txt`: o revisor apontou 1 impeditivo, citando `docs/licoes.md:3`.

## `memory: project` (`sonda.py`)
Tabela na decisão 0005.

## Custo estimado
| O quê | US$ |
|---|---|
| sonda, 2 chamadas | 0,21 |
| T001, três passos | 0,78 |
| T002, dois passos | 0,48 |
| revisor, ângulo 8 | 0,12 |
| total (`gastos-duas-tarefas.jsonl` traz o acumulado por sessão) | 1,59 |
