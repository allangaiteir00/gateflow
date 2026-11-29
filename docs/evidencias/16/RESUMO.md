# Evidência da issue #16: isolar trabalho paralelo

Branch `feat/16-trabalho-paralelo`, base `develop` · commits `8d09149` (entrega), `16a341f` (ajustes da revisão) e `3142deb` (merge da `develop`) · 2026-11-29 · PR liberada pelo dev em 29/11/2026.

## Pontos apresentados antes de liberar a PR

1. **O texto da regra mudou depois do plano aprovado.** A revisão mostrou dois furos, e a regra agora manda rodar o `preflight` (antes só reagia ao aviso) e criar o worktree em `../<nome>`. Texto final:
   > **Uma tarefa por pasta**: rode `python <plugin>/tools/preflight.py`; com aviso de mudança sem commit ou de outra sessão na pasta, mostre ao dev antes de seguir. Se for de outra tarefa, trabalhe num worktree próprio (`git worktree add ../<nome> -b <branch> <base>`) e não leve, commite nem descarte o que é dela.
2. **Documentação fora dos arquivos desta tarefa ficou incompleta** e não foi tocada: a linha do `preflight.py` no `README.md`, as tabelas "Contratos entre peças" e "O que fica fora do repositório do plugin" em `docs/architecture.md` (o `preflight` passa a ler `~/.claude/sessions/`) e a lista do que mostrar ao dev em `commands/start.md` §1. A regra no `rules.md` já manda mostrar o aviso.

## O que foi feito

### Preflight
A saída ganhou a seção **Trabalho na pasta**, logo depois do modo. O código de saída não mudou: é aviso, não bloqueio. Reprodução do caso da issue num repositório descartável (arquivo alterado na tarefa A, troca para a tarefa B, arquivo novo):

```
## Trabalho na pasta
- AVISO: 2 arquivo(s) sem commit na branch `feat/tarefa-b`: versao.txt, novo.txt
  - pode ser de outra branch (data de quando a pasta estava em `feat/tarefa-a`): versao.txt
```

- **Mudança sem commit:** modificado, preparado, novo, apagado e renomeado, na pasta toda (também quando chamado de uma subpasta). Mostra até cinco nomes e a contagem do resto. Arquivo ignorado e worktree em `.claude/worktrees/` não contam.
- **De outra branch:** quando a data do arquivo é de um período em que a pasta estava em outra branch, pelo reflog do HEAD.
- **Outra sessão:** sessão do Claude Code com processo vivo cuja pasta é o mesmo worktree, com nome e estado. A sessão atual fica de fora. Num worktree novo, nada aparece:

```
## Trabalho na pasta
- sem mudança pendente nem outra sessão detectada
```

- **Continua só lendo:** o `git status` comum regrava o índice do git; o `preflight` usa `--no-optional-locks`, e há teste que compara todos os arquivos antes e depois.
- Se o git não responder, a saída diz que não conseguiu conferir, em vez de dar a pasta por limpa.

### Regra
Um item em `references/rules.md`, na seção "Antes de sugerir ou começar uma tarefa" (texto acima). Os trechos que `evals/roda.py` cita (`PARADAS`) não mudaram.

## Desvios e limites

- **"De outra branch" é indício, não fato.** O git não registra em qual branch uma mudança sem commit foi feita; a issue já pedia "quando for detectável". Rename, mudança de permissão e cópia mantêm a data antiga e podem ser apontados sem serem de outra branch. Rebase e branch renomeada podem trazer o nome errado. Arquivo regravado depois da troca não é apontado, e arquivo apagado não tem data.
- **"Outra sessão" depende de um formato interno do Claude Code** (`~/.claude/sessions/<pid>.json`), sem documentação. Se mudar, o aviso de sessão some sem erro; o de mudança sem commit continua. Só enxerga sessões do Claude Code nesta máquina, pela pasta registrada: editor ou terminal comum não aparecem, e uma sessão que passou a trabalhar em outro worktree pode continuar contada na pasta de origem (não testado).
- **Sessão parada também avisa:** tarefa encerrada com a conversa ainda aberta na pasta aparece como `idle`.
- **Processo com número reaproveitado** pode gerar aviso de sessão que não existe. Mantido: conferir a hora de início exigiria outro campo interno, diferente em cada sistema.
- **O preflight não sabe qual é a tarefa.** Na retomada da mesma tarefa, o aviso de mudança pendente aparece também; quem lê decide se é dela.
- **Fora do recorte:** o `preflight` não bloqueia nem cria worktree. `setup-project`, que roda o `preflight` de novo ao terminar, passará a mostrar como aviso os arquivos recém-criados.

## O que sustenta isso

Diff contra a `develop`: `tools/preflight.py`, `tools/tests/test_preflight.py` e `references/rules.md` (350 linhas a mais, 2 a menos). Como a ferramenta é código Python, rodou a suíte inteira, no Windows com Python 3.14, depois do merge da `develop`:

| Verificação | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 217 testes, OK, 144 s |
| testes do `preflight` | 44 (eram 17) |
| `python -m ruff check .` | sem achados, com ruff 0.15.4 (o CI usa 0.17.6) |
| `python tools/verifica.py` | ok, 12 componentes |
| `claude plugin validate .` (2.1.330, sem `--strict`) | passou com avisos |

- **Os testes pegam a regra quebrada:** quebrando uma regra por vez numa cópia da ferramenta, 24 de 24 quebras fizeram algum teste falhar (script descartável, fora do repositório; rodado antes do merge, que não tocou nesses arquivos).
- **"Como testar" da issue, no repositório real:** neste worktree limpo, sem aviso. Na pasta principal, o `preflight` apontou três outras sessões abertas ali (nomes omitidos). O índice do git ficou com o mesmo conteúdo e a mesma data depois da execução: nas duas pastas com a primeira versão (`8d09149`) e, com a versão final, no repositório descartável com mudança pendente. Uma execução completa da primeira versão levou 0,7 s.
- **Revisão local** (`multi-angle-reviewer`, três ângulos): linha a linha pediu mudança porque a frase "outra branch" saía falsa num rename ou numa cópia, corrigido. Também corrigidos: registro de sessão corrompido derrubava o `preflight`; nome de sessão com quebra de linha; HEAD solto impresso com o commit inteiro; sinal recusado fora do Windows tratado como processo morto; regra sem mandar rodar o `preflight` e sem dizer onde criar o worktree. Convenções e cross-file: nada impeditivo; removido um teste redundante. Não houve segunda rodada de revisão sobre os ajustes.

**Não rodado:**
- Linux, macOS e Python 3.11: ficam para o CI. Fora do Windows, a checagem de processo vivo só foi exercitada aqui com o sinal simulado.
- Sessões abertas pelo terminal ou em modo `-p`: só foi verificado o app desktop 2.1.330.
- Comportamento do modelo diante da regra nova: os evals são pagos e entram na liberação.
- Troca de `stat` por `lstat` (link simbólico): sem teste.
- Biome (nenhum JavaScript mudou), teste do `ux-check`, `ui-tester` e cobertura (o projeto não mede).

## Para colar (apêndice)

Título: `feat: preflight avisa de trabalho pendente e outra sessão na pasta (#16)`

```markdown
Closes #16

## O que muda
- O `preflight` ganha a seção "Trabalho na pasta": avisa de arquivos sem commit, aponta os que podem ter vindo de outra branch e as outras sessões do Claude Code abertas na pasta. Continua só lendo.
- `references/rules.md`: uma tarefa por pasta, com worktree próprio quando o aviso for de outra tarefa.

Limites: "de outra branch" é indício pelas datas dos arquivos; a detecção de sessões usa um formato interno do Claude Code, verificado só no desktop 2.1.330 no Windows.

## Como foi testado
- 217 testes (44 do `preflight`), ruff 0.15.4, `verifica.py` e `claude plugin validate` no Windows com Python 3.14.
- 24 de 24 regras quebradas de propósito fizeram algum teste falhar.
- No repositório real: sem aviso num worktree limpo, aviso de outras sessões na pasta principal e índice do git intacto.
- Não rodado: evals, terminal e modo `-p`; Linux e Python 3.11 ficam para o CI.

## O que ficou de fora
- `README.md`, `docs/architecture.md` e `commands/start.md` §1 não citam a seção nova.
- Na liberação, registrar em qual tarefa do portfólio a versão entrou.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
```
