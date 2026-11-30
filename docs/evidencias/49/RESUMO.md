# Evidência · #49 · Script da fila: escopo, dependências e o que pode começar

- Branch: `feat/49-script-da-fila`, criada de `origin/develop` em `182e47a`
- Commits: `b9dfd52` (ferramenta), `3f9fb19` (achados da revisão local)
- Estado: **PR aprovada pelo dev em 30/11/2026** ("Pode abrir"), contra a `develop`, sem subir a versão

## O que falta você decidir

1. **A PR abre?** Sim.
2. **Caixa da PR #77.** "alinhar na #49 o nome da seção" já foi feita com o seu sim (o texto da #49 foi editado), mas a caixa segue aberta e a fila a mostra como pendência. Marco?
3. **#23 em andamento.** Só branches a mantêm assim (a PR #69 foi mergeada com `Refs #23`), e por "Evitar ao mesmo tempo" ela segura a #50. `fila.py libera 23` solta, só com o seu sim; não rodei.
4. **Dois achados aceitos só em parte** (estão em "Desvios"): um nome de branch que traz o número com outro sentido ainda marca a tarefa como em andamento; e uma linha "Evitar" ilegível numa tarefa em andamento é avisada, mas não segura as outras.

Sem lição para `docs/licoes.md` e sem proposta ao plugin.

## O que foi feito

### A ferramenta

`tools/fila.py` responde, sem modelo, quais tarefas de um escopo podem começar. O escopo são epics, tarefas soltas, ou os dois; o epic se abre nas sub-issues. Sem escopo, sai uma linha por epic com pendência e a contagem de tarefas soltas.

| Comando | O que faz |
|---|---|
| `fila.py` · `epics` | estado do escopo gravado · epics com pendência |
| `escopo <n>... [--limite K]` · `limite <K>` | grava o escopo · ajusta o limite (padrão 5) |
| `abriu <n>` · `libera <n>` · `inclui <n>...` | registra a sessão · solta a tarefa sem PR · aceita sub-issue nova ou bloqueio de fora |
| `pedido <n>` | o texto de abertura da sessão, só para tarefa pronta |

Cada tarefa pendente aparece uma vez: **pronta** (em ordem de prioridade), **em andamento** (com o sinal: PR, sessão registrada ou branch) ou **esperando** (com o motivo). Linha de "Bloqueada por" ou "Evitar ao mesmo tempo" que não dá para ler sem ambiguidade deixa a tarefa fora das prontas, com o link; bloqueio fechado sem PR com `Closes` aparece como tal.

Depois do merge, a saída lista uma linha por pendência com o link: CI do commit de merge vermelho ou rodando, commit da branch que não chegou à base (`git cherry`, que cobre squash e o que outra branch levou) e caixa aberta em `## Pendências`, com aviso quando o `depois de #N` se cumpre. A fila só se diz concluída sem tarefa pendente e sem pendência.

### O que a ferramenta lê e escreve

Consulta o GitHub por GraphQL (sem mutation), faz `git fetch` e pergunta ao remoto quais branches existem. Escreve só o registro, em `<pasta comum do git>/gateflow/fila.json`, que vale para todos os worktrees do clone: escopo, base, limite, sub-issues conhecidas, sessões abertas e branches liberadas. A gravação é feita sob um arquivo de trava, relendo o registro antes.

### No que já existia

- `tools/checks.py` virou importável (o bloco final passou para `principal()`) e ganhou a constante `SECAO_DE_PENDENCIAS`; o comportamento não mudou.
- `docs/architecture.md` descreve a ferramenta, o contrato das linhas de dependência e o registro.

### Rodada real neste repositório (30/11/2026)

```text
$ fila.py epics
#29 · 2 pendentes, 1 prontas · Epic 6 · Provar que é produto
#54 · 4 pendentes, 0 prontas · Epic 7 · Fila de tarefas
#55 · 2 pendentes, 0 prontas · Epic 8 · Autonomia nas decisões
tarefas soltas pendentes: 0

$ fila.py escopo 26 29 54 55
Fila de #26, #29, #54, #55 · base develop · 5 de 5 em andamento
em andamento #23 · branch claude/23-preparar-para-terceiros-0bfe30 e mais 1 · G21 · …
em andamento #48 · branch claude/48-teste-abertura-fila-46486e e mais 1 · G23 · …
em andamento #49 · branch claude/49-script-fila-175add e mais 1 · G24 · …
em andamento #51 · branch claude/51-custo-coordenacao-8787fa e mais 1 · G26 · …
em andamento #52 · branch feat/52-regra-de-decisoes · G27 · …
esperando #22 · limite de 5 sessões · G20 · …
esperando #50 · espera #48, #49; evitar junto de #23, em andamento · G25 · …
esperando #53 · espera #50, #52 · G28 · …
entregues: com pendência #65; concluídas #10, #11, #12, #13
pendência: tarefa sugerida · #65 · dev · alinhar na #49 … · …/pull/77
pendência: espera · #65 · agente · registrar em qual tarefa do portfólio … · …/pull/77

$ fila.py escopo 29      → 1 de 5 em andamento; pronta #22; em andamento #23
$ fila.py pedido 22
/gateflow:start 22
Parta da `origin/develop` atualizada, num worktree próprio. PR contra a `develop`, com `Closes #22`
e a seção `## Pendências`. Siga as regras de PR do repositório (docs/conventions/pr_guide.md).
```

Saídas encurtadas aqui nos títulos e links. Cada comando levou de 5 a 7 s. Conferi à mão com as sub-issues dos epics #26, #29, #54 e #55, as linhas de dependência das oito tarefas pendentes, o bloqueio nativo de #22 e #23 e as branches locais: os estados e motivos batem. O registro criado foi apagado.

## Desvios

- **Texto da #49.** A linha "Entregue com pendência" dizia também "Depois do merge" para a seção da PR. Editada com o seu sim; o código lê só `## Pendências`.
- **Bloqueio nativo do GitHub** (`blockedBy`) soma aos bloqueios do texto. A issue falava só das linhas.
- **Outro repositório.** Bloqueio ou sub-issue aberta lá fora segura a tarefa e aparece com link; fechada, deixa de segurar, como no GitHub. Não há como ver a entrega.
- **Entregue vale só na base.** Correção mergeada direto na `main` aparece como "fechada sem PR mergeada na develop".
- **"O que acabou de entrar"** são as issues do último merge na base que tem `Closes`.
- **`checks.py`** mudou além do previsto no plano (só a guarda de execução): ganhou `principal()` e a constante.
- **"Só com o sim do dev"** (`libera`, `inclui`) está escrito na ferramenta, mas o código não tem como conferir: cabe a quem chama, na #50.
- **Revisão, em parte:** branch de fork e de bot deixam de contar pelo nome, mas não fixei a posição do número no nome (a convenção muda por projeto, é a regra do `checks.py`, e `libera` solta o falso positivo). O aviso de "Evitar" ilegível aparece na tarefa em andamento, sem segurar as outras (seria adivinhar conflito).
- **Branch apagada no remoto:** a ferramenta pergunta ao remoto em vez de rodar `fetch --prune`, para não apagar referência local.
- **Fora do escopo, para a #50:** comando e chat gerenciador, avisar pendência só quando é nova, encerrar a fila com pendência aberta e README.

### Riscos conhecidos

- CI vermelho no commit do merge só sai da pendência com nova execução daquele CI.
- No Windows, gravar o registro pode falhar com erro de permissão se outro comando, só de leitura, estiver com o arquivo aberto naquele instante; não há nova tentativa. Não reproduzi.
- Comando interrompido pode deixar o arquivo de trava; a mensagem seguinte diz qual apagar.

## O que sustenta isso

Escopo tirado do diff: `tools/fila.py` e `tools/tests/test_fila.py` (novos), `tools/checks.py` e `docs/architecture.md`.

| Conferência | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` (depois das correções) | 422 testes ok, 619,7 s |
| `test_fila.py` | 76 testes ok, 219,5 s |
| Quebra proposital: cada regra desfeita numa cópia | 44 regras, 0 sem teste que falhe |
| `python -m ruff check .` (0.15.4 local) | sem erros |
| `python tools/verifica.py` | ok, 11 componentes |
| `claude plugin validate .` | passa, com um aviso sobre o `CLAUDE.md` na raiz, arquivo que a branch não altera |
| `code-review` local, uma rodada | 13 achados: 11 aceitos inteiros e 2 em parte, todos com teste |

A revisão achou principalmente falhas para o lado permissivo: bloqueio de outro repositório ignorado, linha em outro formato lida como "sem bloqueio", tarefa bloqueada por epic esperando para sempre, fork e branch de bot contando como andamento, gravações simultâneas perdendo dados. Dois ajustes além dela: branch apagada no remoto também não conta como "commit fora", e tarefa fechada sem entrega debaixo de um epic bloqueador é nomeada.

**Não foi rodado:**

- CI e Linux: a PR ainda não existe.
- Python 3.11 (o do projeto): a máquina tem o 3.14.3.
- ruff 0.17.6, a versão do CI: não baixei.
- Segunda revisão sobre as correções, e passo de segurança separado: o fluxo prevê uma rodada de revisão local quando não há revisão por IA no CI.
- `ui-tester` e prints: não há front.
- Cobertura do diff e checagem de tipos: o projeto não tem.
- Na rodada real não houve CI vermelho nem commit fora da base, e `abriu`, `inclui` e `libera` não foram rodados: esses casos só têm teste com dados inventados.

## Para colar

```markdown
Closes #49

## O que muda

`tools/fila.py` diz, sem gastar tokens de modelo, quais tarefas de um escopo (epics, tarefas soltas, ou os dois) podem começar: prontas em ordem de prioridade, em andamento e esperando com o motivo, mais as pendências das entregues (CI do merge, commit fora da base, caixas de `## Pendências`). Só lê o GitHub e o git, e escreve o registro em `<pasta comum do git>/gateflow/fila.json`. `tools/checks.py` vira importável, sem mudar de comportamento. Nenhum comando chama a ferramenta ainda.

Pontos além do texto da issue:
- bloqueio nativo do GitHub soma aos do texto; bloqueio ou sub-issue aberta de outro repositório segura e aparece com link;
- entregue vale só na base: correção direto na `main` aparece como "fechada sem PR mergeada";
- o "sim do dev" de `libera` e `inclui` cabe a quem chama;
- mantido como está: número no nome da branch conta em qualquer posição (fora fork e bot), e linha "Evitar" ilegível em tarefa em andamento é avisada sem segurar as outras.

Riscos conhecidos: CI vermelho no merge só sai com nova execução; no Windows, gravar o registro pode falhar se outro comando o estiver lendo no mesmo instante (não reproduzido).

## Como foi testado

- `python -m unittest discover -s tools/tests`: 422 testes ok (76 da fila).
- Cada uma de 44 regras desfeita numa cópia: algum teste falha em todas.
- `ruff check .` (0.15.4 local), `python tools/verifica.py`, `claude plugin validate .`.
- Revisão local com `code-review`, uma rodada: 13 achados, 11 aceitos e 2 em parte.
- Rodada real neste repositório, conferida à mão com as issues.
- Não rodado localmente: Python 3.11, ruff 0.17.6 e Linux.

## O que ficou de fora

Comando e chat gerenciador, abrir sessões, rodar conferências, modo Local, README e o aviso de pendência nova (ficam com a #50).

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Pendências

- [ ] decisão · dev · decidir se a #23 é liberada na fila: só branches a mantêm em andamento, e ela segura a #50

🤖 Generated with [Claude Code](https://claude.com/claude-code)

## Evidência
```
