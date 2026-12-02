# Evidência da issue #87 · avaliar no início da sessão a tarefa terminada sem avaliação

- Issue: #87 (G35)
- Branch: `feat/87-avaliar-no-inicio`, saída da `develop`
- Commits: `a36cdd7` (código, testes e documentação), `a5feffd` (merge da `develop`, que recebeu a PR #98), `8d4b0e7` (correções da revisão local), `401c3a5` (merge da `develop` com a #86 e a ligação ao registro dos sinais)
- Estado: aprovada para abrir em 02/12/2026 ("pode abrir")

## O que falta você decidir
Nada a decidir.

Lição gravada em `docs/licoes.md`, como foi mostrada:
- `--plugin-dir` não troca o plugin instalado de mesmo nome: o hook que roda é o instalado. Para ensaiar hook desta pasta, declare o comando no `.claude/settings.json` do repositório de ensaio (#87)

## O que foi feito

### No início da sessão
O hook `SessionStart` continua rodando `tools/retomada.py`. Ele imprime o aviso de retomada como antes e, se o repositório tem algum plano, solta `tools/avalia_terminadas.py` em segundo plano e termina sem esperar. O programa solto não tem janela nem saída, e erro ao soltá-lo não muda o aviso.

### O programa novo
`avalia_terminadas.py` roda `evaluate.py --salva`, sem modelo, para a tarefa terminada que ainda não tem linha no `~/.gateflow/evaluations.jsonl`.

- Terminada: plano com estado concluído; plano que a fila guardou ao limpar a tarefa entregue; ou plano de PR aberta (🟣 🟡 🟠 🟢) cuja branch já está na base que o repositório conhece, sem `git fetch`.
- Já avaliada: existe linha de branch com a branch e a pasta principal do projeto na chave.
- Fica de fora: plano sem `Branch`, com branch de base, commitado, ou sem mexida há mais de 30 dias.
- Limites: duas tarefas por início, uma por vez, cinco minutos cada, três tentativas por tarefa. Uma trava deixa uma só rodada dessas por máquina, porque o `--salva` regrava o arquivo inteiro.
- Falha (sem transcrição, ilegível, prazo estourado): nenhuma linha é gravada, e a tarefa não fica avaliada. Só a tentativa é contada, em `~/.gateflow/avaliacao-no-inicio.json`.
- A linha gravada leva os `sinais` da #85.
- Com o registro dos sinais ligado (`~/.gateflow/registro.json`, só de quem mantém o plugin), o programa roda o `registro.py` da #86 para o recorte gravado, com as proteções dele e sem classificar: sinal que já tem issue ganha a ocorrência, sinal novo sem regra vira issue `a validar`, e sinal novo com regra fica pendente até a próxima avaliação com modelo. Sem o arquivo, que é o padrão, nada sai da máquina.

### Documentação
`hooks/hooks.json` (descrição), `docs/architecture.md` (peça, caminho, dois contratos, arquivos de `~/.gateflow/` e limites) e `README.md` (retomada e limites).

## Decisões e desvios

### Desvios
- Mudança depois do "pode abrir": a #86 (registro dos sinais em issues) entrou na `develop` enquanto esta tarefa esperava. Em vez de deixar o critério "o sinal chega ao registro" como pendência, a ligação foi feita aqui (9 linhas no programa, 2 testes). O que a issue pede e não foi visto ao vivo: uma ocorrência chegando a uma issue por esse caminho; vai como pendência.
- A issue pede um ensaio com tarefa terminada sem avaliação. Feito em parte: uma sessão real do Claude Code rodou o hook desta pasta num repositório de ensaio com plano concluído e sem conversa. O hook terminou em 0,5 s, o programa solto seguiu depois dele, contou a tentativa e soltou a trava. O ensaio com conversa, que grava a linha, não rodou numa sessão real: gravaria uma linha de ensaio no seu histórico. Esse caminho é coberto pelo teste que roda o comando do hook no PowerShell e no Git Bash.

### Decisões tomadas
- Programa em arquivo próprio, e não dentro do `retomada.py`: erro na avaliação não alcança o aviso.
- Estado de PR só conta como terminado com a branch na base: branch nova sem commit também está contida na base.
- A tentativa conta antes de rodar: a avaliação que derruba o processo também gasta a vez.
- Merge por squash sem ✅ no plano não é reconhecido. Está nos limites do README.

Revisão local (`/code-review`, nível medium, em subagente Sonnet): 5 achados, nenhum impeditivo.

| Nº | Achado | Decisão | O que foi feito ou motivo |
|---|---|---|---|
| 1.1 | tentativa contada mesmo sem conversa a avaliar | descartado | o limite de três evita rodar para sempre com a transcrição apagada; a conversa já existe quando o plano fica concluído |
| 1.2 | tarefa avaliada uma só vez, com a conversa talvez ainda aberta | aceito | reavaliar está fora do escopo da issue; limite registrado no README |
| 1.3 | erro ao apagar a trava velha subia sem tratamento | aceito | `trava()` devolve False quando não consegue apagar |
| 1.4 | git que passa do prazo num worktree derrubava a rodada inteira | aceito | o prazo vale como sem resposta e os outros worktrees seguem, com teste |
| 1.5 | branch sem commit próprio com estado de PR seria lida como entregue | descartado | estado de PR só existe depois do push com commits |

### Acompanhamento
- A linha gravada com a conversa ainda aberta fica com o consumo até ali; `/gateflow:evaluate` refaz a conta.
- O título da sessão não foi trocado nesta tarefa: a ferramenta `set_session_title` não existe nesta sessão.

## O que sustenta isso
- Escopo do diff: `tools/retomada.py`, `tools/avalia_terminadas.py`, os dois testes, `hooks/hooks.json`, `docs/architecture.md`, `README.md` (7 arquivos, 620 linhas a mais, 13 a menos).
- `python -m unittest test_avalia_terminadas test_retomada`: 54 testes, OK, 59 s (22 do programa novo, 5 novos no hook), já com a `develop` de 02/12.
- Suíte inteira (`python -m unittest discover -s tools/tests`): 635 testes, OK, 1 pulado, 18 min 20 s, com a `develop` de 02/12 e a ligação ao registro.
- Mutação: 12 regras quebradas no programa novo, uma por vez; o teste de cada uma falhou.
- `python -m ruff check .`: sem achados. `python tools/verifica.py`: ok, 12 componentes.
- `claude plugin validate .`: passou com um aviso, o do `CLAUDE.md` na raiz, que já existia. Com `--strict` o aviso vira falha nesta pasta; o CI valida uma cópia do plugin.
- Tempo do hook na sessão real: 510 ms, contra 506 ms do instalado na mesma sessão.
- Não rodado: o ensaio com conversa numa sessão real (motivo acima); macOS e Linux; o teste do `ux-check` (o diff não toca front).

## Para colar (apêndice)

```markdown
Closes #87

## Decisões e desvios

### Desvios
- A #86 (registro dos sinais em issues) entrou na `develop` durante a tarefa: a ligação ao registro foi feita aqui, depois da evidência aprovada. Com o registro ligado, o recorte gravado vai ao `registro.py`, sem classificar; ver uma ocorrência chegar a uma issue por esse caminho está nas pendências.
- Ensaio em sessão real feito sem conversa: o hook terminou em 0,5 s e o programa solto seguiu depois dele. Com conversa, o caminho é coberto pelo teste que roda o comando do hook no PowerShell e no Git Bash; numa sessão real gravaria linha de ensaio no histórico.

### Decisões tomadas
- Terminada: plano com estado concluído, plano que a fila guardou ao limpar a tarefa entregue, ou plano de PR aberta com a branch já na base local (sem `git fetch`).
- Já avaliada: linha de branch no `evaluations.jsonl` com a branch e a pasta principal na chave.
- Duas tarefas por início, uma por vez, cinco minutos cada, três tentativas por tarefa, uma trava por máquina.
- Programa em arquivo próprio (`tools/avalia_terminadas.py`): erro na avaliação não alcança o aviso de retomada.
- Revisão local: 5 achados, nenhum impeditivo; 3 aceitos (trava que não sai, git lento num worktree, limite da avaliação única no README) e 2 descartados.

## Dependências
Dependia da #85 (sinais de problema no evaluate), PR #98, e da #86 (registro dos sinais em issues), PR #101. A ordem era as anteriores primeiro, e as duas já estão na `develop`, que esta branch recebeu por merge: nada a mergear antes desta.

## O que muda
- O hook de início de sessão imprime o aviso de retomada como antes e solta, sem esperar, a avaliação da tarefa que terminou sem avaliação.
- `tools/avalia_terminadas.py` roda `evaluate.py --salva`, sem modelo; a linha gravada leva os `sinais`. Com o registro ligado, roda o `registro.py` do recorte; sem ele, nada sai da máquina.
- Falha não marca a tarefa como avaliada; só conta a tentativa em `~/.gateflow/avaliacao-no-inicio.json`.
- `docs/architecture.md`, `README.md` e a descrição do `hooks/hooks.json` atualizados.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- `python -m unittest discover -s tools/tests`: 635 testes, OK, 1 pulado, 18 min 20 s, com a `develop` de 02/12 e a ligação ao registro.
- 22 testes novos do programa e 5 do hook, um deles pelo comando real do hook no PowerShell e no Git Bash.
- Mutação: 12 regras quebradas, uma por vez; o teste de cada uma falhou.
- `ruff check .` e `python tools/verifica.py` sem achados.
- Sessão real do Claude Code num repositório de ensaio: hook em 510 ms, programa solto concluído depois.

## Acompanhamento
- Merge por squash sem ✅ no plano não é reconhecido como terminado.
- A linha gravada com a conversa ainda aberta fica com o consumo até ali; `/gateflow:evaluate` refaz a conta.

## Pendências
- [ ] conferência · agente · com a versão que levar esta PR instalada, terminar uma tarefa sem avaliar, abrir outra sessão no mesmo repositório e ver a linha no `evaluations.jsonl` e, havendo sinal disparado, a ocorrência no registro
- [ ] ação do dev · dev · na liberação, registrar em qual tarefa do portfólio a versão entrou (a issue muda o fluxo)

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
