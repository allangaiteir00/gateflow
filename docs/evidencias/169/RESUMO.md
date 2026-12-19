# #169 · Sem plano na máquina, o gateflow diz o que falta; start.md ficou menor e ganhou limite

Issue #169 · branch `feat/169-outra-maquina` · PR contra a `develop`, aberta com o seu "pode abrir"

## O que falta você decidir
Nada a decidir. O merge é seu.

## O problema
O plano da tarefa fica só na máquina onde começou, o que se descobre sobre as ferramentas se perdia, e o `start.md` crescia sem limite escrito.

## O que foi feito
- **Retomar sem plano:** o gateflow olha branch, commits, PR e evidência, diz o que pode estar na outra máquina e pergunta se retoma.
- **Ferramentas:** o que você disser vai para `~/.gateflow/ferramentas.md`, com o seu sim.
- **Limite (pedido seu):** comando e skill com menos de 500 linhas, como a Anthropic recomenda. O `verifica.py` cobra.
- **`start.md`:** de 815 para 704 palavras. O que só vale num caso vai para arquivo lido na hora.

## O que foi conferido
Ensaio em uma cópia sem o plano (GitHub simulado): o arquivo novo da retomada foi lido; o gateflow viu a branch, listou o que faltava, pediu o que estivesse na outra máquina, não alterou nada e perguntou antes de anotar uma ferramenta.

## O que não foi conferido
- Os passos depois do "sim" à retomada.
- Pedido em texto e estados depois da PR, que mudaram de arquivo: sem ensaio.
- Outra máquina de verdade.

## Risco que continua
O limite é em linhas, e aqui cada linha é um parágrafo: ele barra pouco. O maior arquivo tem 359 linhas.

## Apêndice

### Decisões e desvios

**Desvios**
- Critério 1 (estado em comentário na issue ou PR): não feito. Decisão sua: caminho enxuto.
- Critério 2 (ler o comentário): só a reconstrução sem comentário, pelo mesmo motivo.
- Fora da issue, a seu pedido: limite de linhas e `start.md` dividido.

**Decisões tomadas**

| # | Achado | Decisão | Feito ou motivo |
|---|---|---|---|
| 1.1 | branch de outra máquina podia não ser vista | aceito | `git fetch` antes do `checks.py task` |
| 1.2 | retomada podia codar sem o "implemento?" | aceito | para se houver código por escrever |
| 1.3 | plano guardado pela fila não era procurado | aceito | inclui `temp/fila/<issue>/` |
| 1.4 | evidência só na pasta padrão | aceito | pasta do projeto, da `origin/<branch>` |
| 1.5 | regra das ferramentas só no `start.md` | descartado | é a entrada do fluxo |
| 1.6 | na fila ninguém diz "sim" | aceito | a anotação vira pendência |

O último commit (divisão e limite) veio depois da revisão local e não passou por ela.

### O que sustenta isso
- `unittest test_verifica test_preflight test_registro test_evaluate`: 285 testes, OK.
- `verifica.py`, `ruff check .`, `claude plugin validate .` (aviso já conhecido do `CLAUDE.md`), `checks.py seguranca`: OK.
- Ensaio da retomada: US$ 0,16.
- Suíte inteira: fica para o CI.
- Achado à parte, já na `develop`: dois trechos do `evals/roda.py` (em `modes.md` e `hooks.json`) não existem mais no texto. Corrigido em PR própria (branch `fix/roda-paradas`).

### Para colar

```markdown
Closes #169

## Decisões e desvios

### Desvios
- Sem publicar o estado em comentário (critério 1) e sem lê-lo na retomada (parte do critério 2): caminho enxuto, escolhido pelo dev.
- A mais, a pedido do dev: comando e skill com menos de 500 linhas (recomendação da Anthropic), cobrado pelo `verifica.py`; `start.md` dividido em arquivos lidos sob demanda.

### Decisões tomadas
- A regra das ferramentas da máquina fica só no `start.md`, a entrada do fluxo.

## O que muda
- `/gateflow:start <n>` sem plano na máquina reconstrói a tarefa, diz o que falta e pergunta antes de retomar.
- `~/.gateflow/ferramentas.md` guarda as ferramentas da máquina; o preflight só diz que existe.
- `verifica.py` reprova comando ou skill com 500 linhas ou mais.
- `start.md` de 815 para 704 palavras.

## Como foi testado
- `test_verifica`, `test_preflight`, `test_registro`, `test_evaluate` (285), `verifica.py`, `ruff check .`, `claude plugin validate .`
- Retomada ensaiada em uma cópia sem `temp/`, com o GitHub simulado.
- Sem cobertura: a divisão do `start.md` e o limite não passaram pela revisão local; os passos depois do "sim" à retomada, o pedido em texto, os estados pós-PR e uma outra máquina de verdade não foram ensaiados.

## Acompanhamento
Nenhum.

## Pendências
Nenhuma.

## Evidência
```
