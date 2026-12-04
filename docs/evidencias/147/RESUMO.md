# Evidência da issue #147 · a fila acha o claude em ~/.local/bin

- Issue: #147 (Motor: achar o claude em ~/.local/bin)
- Branch: `feat/147-claude-em-local-bin`, a partir da `origin/develop` (dc74185)
- Commits: e565495 `feat: a fila acha o claude em ~/.local/bin (#147)`
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

Nada a decidir. Não há lição proposta.

## O que foi feito

### Busca do executável (`tools/gerente.py`)

O programa da fila procurava o `claude` em dois lugares: a variável `CLAUDE_CODE_EXECPATH` e o PATH. Agora, quando não acha em nenhum dos dois, olha também `~/.local/bin` (`claude.exe` no Windows, `claude` fora dele), que é onde o instalador do Claude Code põe o executável. A ordem ficou: variável, PATH, pasta do usuário. Quem já tinha a variável ou o PATH não vê diferença.

Sem o executável em nenhum dos três, o programa encerra com código 2 e a mensagem passou a dizer onde procurou:

```
não achei o `claude`: procurei em CLAUDE_CODE_EXECPATH, no PATH e em <pasta do usuário>/.local/bin/claude.exe
```

### Comando impresso ao dev

O comando que `sessao <n>` e a parada da fila imprimem para retomar a conversa saía como `claude --resume …` quando não havia variável nem PATH, e esse comando não rodava. Agora, nesse caso, sai com o caminho da pasta do usuário, na forma que o PowerShell executa: `& "<pasta do usuário>/.local/bin/claude.exe" --resume <sessão>`. Com o `claude` no PATH continua saindo só `claude`; com a variável e sem PATH, o caminho da variável, como antes.

### Testes (`tools/tests/test_gerente.py`)

Três casos novos, todos pela entrada do programa (`inicia` e `sessao`), com PATH e pasta do usuário de ensaio: os três lugares juntos (vale a variável; sem ela, o PATH); só a pasta do usuário (a tarefa abre por ela e o comando de `sessao` sai com o caminho); nenhum (código 2 e a mensagem com os três lugares). O apoio dos testes passou a aceitar mais de um executável falso e a anotar qual foi chamado.

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- O comando impresso ao dev manteve a ordem que já tinha (PATH primeiro, depois a variável) e ganhou a pasta do usuário por último. Mudar essa ordem trocaria o comando de quem já tem o `claude` no PATH.
- A decisão 0008 (como a fila abre tarefas) cita só a variável e o PATH e não foi editada, por ser registro de decisão.

Revisão local (`code-review`, nível medium, em subagente Sonnet): 3 sugestões, nenhum impeditivo.

| Nº | O que foi achado | Decisão | Motivo |
|---|---|---|---|
| 1.1 | A fila roda pela ordem variável, PATH, pasta do usuário; o comando impresso ao dev segue PATH, variável, pasta do usuário | descartado | Já era assim antes da tarefa; mudar o comando de quem tem o `claude` no PATH é a perda que o plano veda. Vai para Acompanhamento |
| 1.2 | A busca na pasta do usuário só confere se o arquivo existe, não se é executável | descartado | Arquivo que não executa já cai na falha de abrir a tarefa, que o programa relata e desfaz; no Windows a conferência não distingue nada |
| 1.3 | `Path.home()` falha sem pasta do usuário definida | descartado | O programa já usa `Path.home()` sem proteção no caminho normal (`sessao_aberta`); nesse ambiente ele já não roda |

### Acompanhamento

- Alinhar a ordem de busca do comando impresso ao dev com a ordem que a fila usa para rodar (achado 1.1 da revisão): com a variável apontando para um executável e outro `claude` no PATH, o dev retoma a sessão por um binário diferente do que a fila usou. Anterior a esta tarefa.

## O que sustenta isso

- Escopo tirado do diff: `tools/gerente.py` e `tools/tests/test_gerente.py` (2 arquivos, 55 linhas a mais, 4 a menos). Rodada: `python -m unittest test_gerente`, em `tools/tests`: **130 testes, OK, 1 pulado, 485 s**.
- Lint: `python -m ruff check .` sem erro, com o ruff 0.15.4 desta máquina (o CI usa o 0.17.6).
- Conferência do plugin: `python tools/verifica.py` respondeu `ok: gateflow 0.14.0, 12 componentes`.
- Conferência real nesta máquina, que tem o `claude.exe` só em `~/.local/bin`: sem a variável e sem o `claude` no PATH, o programa montou `& "<pasta do usuário>\.local\bin\claude.exe"`, e esse comando com `--version` rodou no PowerShell e respondeu `2.1.335 (Claude Code)`, saída 0.

Não foi rodado:

- A suíte inteira (`python -m unittest discover -s tools/tests`): passa de 40 minutos nesta máquina; fica para o CI.
- O caminho sem `.exe` (Linux e macOS) só pelos testes do CI, que roda em Linux.
- Um turno de verdade da fila aberto pelo executável da pasta do usuário, e o painel chamando o motor: nos testes o turno é um `claude` falso.
- Os testes novos não foram rodados contra o código antigo para vê-los falhar.
- Passo de segurança à parte: não se aplica, porque sem revisão por IA no CI a revisão local é a única sobre o diff.

## Para colar (apêndice)

```markdown
Closes #147

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- O comando impresso ao dev (`sessao <n>` e a parada da fila) manteve a ordem que já tinha, PATH e depois `CLAUDE_CODE_EXECPATH`, e ganhou `~/.local/bin` por último: mudar a ordem trocaria o comando de quem já tem o `claude` no PATH.
- A decisão 0008 (como a fila abre tarefas) não foi editada, por ser registro de decisão.
- Revisão local (`code-review`): 3 sugestões, nenhum impeditivo, as três mantidas como estão. A busca confere só se o arquivo existe, não se é executável (o que não executa já cai na falha de abrir a tarefa, que o programa relata); `Path.home()` sem pasta do usuário definida já derrubava o programa antes; a terceira está em Acompanhamento.

## O que muda

- A fila procura o `claude` em `CLAUDE_CODE_EXECPATH`, no PATH e, por último, em `~/.local/bin` (`claude.exe` no Windows).
- Com o `claude` só em `~/.local/bin`, o comando de retomar a sessão sai com o caminho, na forma que o PowerShell executa: `& "<caminho>" --resume <sessão>`.
- Sem o executável em nenhum dos três, o erro diz onde foi procurado.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `python -m unittest test_gerente` (em `tools/tests`): 130 testes, OK, 1 pulado. Três casos novos pela entrada do programa: os três lugares juntos, só `~/.local/bin`, e nenhum.
- `python -m ruff check .` e `python tools/verifica.py` sem erro.
- Numa máquina com o `claude.exe` só em `~/.local/bin`, sem a variável e sem PATH: o comando montado pelo programa rodou no PowerShell com `--version`.
- Não rodou: a suíte inteira (fica para o CI) e um turno de verdade da fila aberto por esse executável.

## Acompanhamento

- Alinhar a ordem do comando impresso ao dev (PATH, variável) com a que a fila usa para rodar (variável, PATH): com os dois apontando para executáveis diferentes, o dev retoma a sessão por outro binário. Anterior a esta tarefa.

## Pendências

- [ ] conferência · agente · com a versão liberada e instalada, rodar a fila sem `CLAUDE_CODE_EXECPATH` e sem o `claude` no PATH e ver a tarefa abrir pelo executável de `~/.local/bin` · depois da liberação que levar esta mudança

## Evidência
```
