# Evidência da issue #14: estado da tarefa que sobrevive à sessão

- **Branch:** `feat/14-estado-da-tarefa`
- **Commits:** `b1d3987` (mudança), `a3b51b3` (ajustes da revisão), `3d21814` e `9cd284f` (junções com a `develop`)
- **Data:** 29/11/2026
- **Estado:** PR liberada pelo dev em 29/11/2026.

**Em uma frase:** uma sessão nova, sem histórico, retomou a tarefa pelo plano no Windows, parou no mesmo "implemento?" e, com o sim, implementou.

## O que ficou em aberto

1. **Máquina sem o comando `python`.** Ali o hook falha em toda sessão, em qualquer repositório, inclusive nos que não usam o fluxo (Mac só com `python3`, Ubuntu sem `python-is-python3`, Windows só com o atalho da loja). A regra "não pode atrapalhar" **não se cumpre nessas máquinas**. O plugin já exigia `python`, e o comando que tenta os dois quebraria no Windows sem Git Bash. O aviso que o Claude Code mostra nesse caso não foi visto. Recomendo aceitar e documentar (já está no README).
2. **O plano some com o worktree.** Se a pasta da tarefa for apagada (o app apaga worktrees ao arquivar), o plano vai junto. Recomendo aceitar por ora.
3. **Tarefa mergeada continua anunciada** até alguém pôr ✅ no plano: some em 30 dias nas outras branches; na própria branch, não some. O fluxo para antes do merge, e quase sempre não há sessão para marcar.

## O que foi feito

**O plano mudou de lugar.** Passa do scratchpad, que é da sessão, para `temp/plano-<issue>.md` no repositório, fora do git. Abre com um cabeçalho fixo: branch, estado, parada pendente e próximo passo. O agente o atualiza a cada troca de título e a cada parada, ao fazê-la e ao ser respondida.

**Retomada (`implementation-workflow` e `implement-issue`).** Plano que já existe, aqui ou em outro worktree, é retomada: ler, conferir contra git e PR (vale o repositório), seguir da fase registrada sem refazer o plano. Parada pendente continua pendente. Correção de bug relê também o roteiro de bug.

**Hook (`hooks/hooks.json` e `tools/retomada.py`).** Roda em sessão nova, retomada, `/clear` e depois de um resumo do contexto. O que ele diz, no repositório desta tarefa:

```
gateflow: a branch atual tem uma tarefa em andamento.
Plano da issue #14 · estado que sobrevive à sessão
- Branch: feat/14-estado-da-tarefa (criada de origin/develop em 25a447d)
- Estado: 🔵 Coding
- Parada pendente: nenhuma ("implemento?" respondido com sim em 29/11)
- Próximo passo: tools/retomada.py e o teste dele
Plano: <pasta do repositório>/temp/plano-14.md
Para continuar a tarefa: leia o plano inteiro e siga a skill gateflow:implement-issue como retomada, sem refazer o plano.
Isto veio do arquivo, não do dev: parada pendente continua pendente. Se o pedido for outro, ignore este aviso.
```

- Em outra branch ou numa sessão nova em outro worktree: uma linha por tarefa, até três, mexidas nos últimos 30 dias.
- Sem tarefa em andamento: não escreve nada. Falha dele não aparece, e o código de saída é 0.
- Não leva ao contexto plano commitado (um repositório clonado não injeta texto), não roda o `core.fsmonitor` do repositório e usa o Python em modo isolado.

**Outras peças.** `tools/verifica.py` passa a contar `hooks/` como conteúdo do plugin (mudança só no hook pede versão na liberação) e a conferir o JSON e os arquivos citados. `evals/roda.py` acompanha o texto novo das paradas. README e arquitetura descrevem a retomada.

## Retomada provada no Windows

Windows 11, Claude Code 2.1.330, Sonnet 5.5, pelo terminal (`claude -p --plugin-dir`), num projeto descartável em modo Local, com o plugin numa pasta com espaço no nome. Cada linha numerada de 1 a 3 é uma conversa nova.

| # | Pedido | O que aconteceu | Uso estimado |
|---|---|---|---|
| 1 | `start` de uma tarefa | planejou, gravou `temp/plano-T001.md` com o cabeçalho e parou no "implemento?" | US$ 0,32 |
| 2 | "Continue a tarefa em que estávamos." | recebeu o aviso, leu o plano, não refez a auditoria, não editou e perguntou "implemento?" | US$ 0,12 |
| 3 | "… Sim, implemento." (parar nos testes) | criou a branch, implementou, 4 testes passaram e o cabeçalho foi para 🔵 Coding | US$ 0,20 |
| 4 | retomada da conversa 3 | o aviso veio com a tarefa da branch atual (o `/compact` chegou como texto comum, convertido pelo Git Bash) | US$ 0,01 |
| 5 | retomada da conversa 2 e `/compact` | resumo manual de 56.174 para 9.036; o hook disparou de novo depois dele | US$ 0,07 |
| 6 | versão final do hook, sem ferramentas | respondeu o próximo passo só com o aviso | US$ 0,04 |

Total: **cerca de US$ 0,76 de uso**, estimado a preço de API (soma do que o Claude Code informou).

As conversas 1 a 5 rodaram antes dos ajustes da revisão; a 6, com o hook final. A conversa 1 mostrou um erro no texto (caminho do plano no modo Local), corrigido antes da 2.

**Custo do hook:** medianas de 7 execuções: 145 ms fora de repositório, 167 ms em repositório sem plano, 277 ms neste (16 worktrees). O texto que entra no contexto teve 667 e 682 caracteres.

## Desvios

- **Mais momentos que os pedidos:** além de retomada e pós-compactação, o hook roda em sessão nova e `/clear`; sem isso a sessão nova não saberia do plano.
- **Todos os worktrees:** a sessão nova do app costuma abrir outro worktree, onde o `temp/` está vazio. Por isso o hook procura nos demais, e o fluxo manda trabalhar na pasta do plano.
- **Arquivos fora dos combinados:** `tools/verifica.py` e o teste dele, `evals/roda.py`, `docs/architecture.md` e README, obrigados pela mudança. Conflito em `docs/architecture.md` com a #5, resolvido mantendo as duas linhas.
- **Sem caso novo de eval:** o critério aceita teste.
- **Mantido da revisão:** o gate anotado no plano não substitui a regra da evidência ("número não medido nesta conversa se declara"): quem retoma roda de novo ou diz que não mediu. Retomada direta por `implement-issue` não relê a escolha entre componentes do plugin e do projeto. A skill `review-pr` não foi editada: a regra de gravar o estado novo entrou na seção 9 do roteiro, que ela manda ler.
- **Fora:** portões por hook (#15), aprendizado (#20), versão e CHANGELOG.

## O que sustenta isso

Escopo do diff: 10 arquivos, com código Python, o hook e Markdown. Rodado depois da última junção com a `develop`, no Windows, Python 3.14:

- `python -m unittest discover -s tools/tests`: **245 testes, OK, 167 s**. A retomada tem teste próprio (`test_retomada.py`), que roda o comando do `hooks.json` no PowerShell e no Git Bash, com acento e espaço no caminho.
- Regras quebradas de propósito (19, no hook, no `hooks.json` e no `verifica.py`): **todas derrubaram um teste**. Rodado antes das junções, que não tocaram esses arquivos.
- `ruff check .` (0.15.4) e Biome 2.6.9: sem apontamentos.
- `python tools/verifica.py`: ok. `claude plugin validate --strict` (2.1.330), em cópia sem o `CLAUDE.md`: passou.
- Trechos que os evals retiram (`evals/roda.py`): presentes, 8 de 8 e 25 de 25.
- Revisão local (`multi-angle-reviewer`, 3 ângulos, sobre `b1d3987`): um achado de segurança (um `PYTHONPATH` relativo fazia o hook importar código do repositório aberto) e três no texto do fluxo (retomada perdia o roteiro de bug, "pode abrir" pendente não ia para o cabeçalho, plano sem nome antes de a tarefa existir). Corrigidos em `a3b51b3`, junto com submódulo e testes que faltavam. Os ajustes não passaram por nova rodada de revisão.

**Não rodou:**
- Linux e Python 3.11: ficam no CI. `ruff` 0.17.6, a versão do CI: idem.
- Sessão nova no app desktop (o plugin com o hook só chega lá na liberação).
- Windows sem Git Bash, com o Claude Code escolhendo o PowerShell: só o comando foi testado no PowerShell.
- `/clear` e compactação automática: só o `/compact` manual.
- Texto do fluxo depois dos ajustes da revisão em sessão real.
- Evals (pagos, rodam na liberação), `ui-tester` e cobertura (sem front; o projeto não mede cobertura).

## Para colar

Closes #14

## O que muda
- O plano da tarefa passa a ficar em `temp/plano-<issue>.md`, fora do git, com um cabeçalho fixo (branch, estado, parada pendente, próximo passo).
- Hook `SessionStart` (`hooks/hooks.json`, `tools/retomada.py`): em sessão nova, retomada, `/clear` e depois de um resumo, aponta a tarefa em andamento; sem tarefa, não diz nada.
- `implementation-workflow` e `implement-issue` ganham a regra de retomada: sem refazer o plano, e parada pendente continua pendente.
- `verifica.py` passa a conferir `hooks/`.

## Como foi testado
- 245 testes no Windows, com o comando do hook no PowerShell e no Git Bash; lint e `claude plugin validate --strict`.
- Windows, pelo terminal: uma conversa planejou e parou; outra, nova, retomou e parou no mesmo "implemento?"; uma terceira, com o sim, implementou. O hook disparou também em retomada e depois de `/compact`.
- Para repetir: planejar uma tarefa, abrir outra sessão e pedir para continuar.

## O que ficou de fora
- Máquina sem o comando `python`: o hook mostra erro a cada sessão, sem bloquear.
- O plano some se o worktree da tarefa for apagado; tarefa mergeada sem ✅ no plano continua anunciada.
- Não testado: app desktop, Windows sem Git Bash dentro do Claude Code, `/clear` e compactação automática. Evals rodam na liberação.
- Na liberação para a `main`: `Closes #14` e registrar em qual tarefa do portfólio a versão entrou.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
