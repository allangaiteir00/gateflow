# Evidência · #53 · paradas no modo fila e acordo com o portão

- Issue: #53 (G28), repositório `allangaiteir00/gateflow`
- Branch: `feat/53-paradas-na-fila`, saída da `origin/develop` (`094d044`), contra a `develop`, sem subir `version`
- Commits: `9878782` (a mudança), `531759c` (achados da revisão local), `bd05ca8` (achados da `/security-review`), `f61921d` (lacuna achada no ensaio real)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir
1. **"pode abrir"** para a PR contra a `develop`.
2. **Dois pontos que ficam como pendência** se você concordar: `/gateflow:start 2` fora da fila (a comparação do ensaio) e a caixa do `abrir` em outros modos de permissão (só vi o modo auto). Estão em "Pendências" do corpo.
3. Nenhuma lição nova para `docs/licoes.md`.

## O que foi feito
Dentro da fila, a tarefa agora só para quando há algo que você precisa decidir, e a PR se abre com **um** clique.

- **Sem "implemento?" na fila.** O pedido que o programa manda à sessão traz a linha "Modo fila"; a sessão anota `Modo: fila` no plano e segue do plano para o código. Desvio só para a tarefa quando há o que escolher, quando "Decisões" manda perguntar ou quando a issue está errada na base; desvio de caminho único segue e aparece na PR. A regra está em `references/rules.md` (fundida às duas paradas que já existiam) e `commands/start.md`, `skills/implement-issue` e `skills/implementation-workflow` só remetem a ela.
- **Parada em "pode abrir" continua, mas com relatório.** O programa (`tools/gerente.py`) mostra o começo do texto final da sessão (até 1.500 caracteres, com aviso se cortado), o caminho da evidência e como seguir. Ao retomar a fila num chat novo, o relatório volta a aparecer antes da caixa (`f61921d`); antes ele só saía uma vez.
- **Um clique vale como "pode abrir".** Novo `gerente.py abrir <n>`: só vale na parada escrita exatamente "pode abrir" e só depois de o portão ter perguntado a você. A pergunta diz o que o sim libera e onde está a evidência. Confirmado, o programa retoma a mesma sessão com a variável `GATEFLOW_ENVIO=<n>:<branch>:<base>`.
- **Portão (`tools/portao.py`).** Com essa variável, fica calado só para `git push -u origin <branch>:<branch>` (sem forçar) e `gh pr create --head <branch> --base <base>` da tarefa liberada, sem bloqueio do `checks.py pr`. O resto, como hoje: outra branch, `--force`, `+ref`, `--all`, `:main`, `gh pr merge`. Fora da fila e em sessão aberta por você, nada muda. O sim de mudar o portão é seu (desenho A, só na fila); o desenho, o que se perde e o que não cobre estão em `docs/decisions/0009-uma-confirmacao-para-abrir-a-pr-na-fila.md`.
- **Depois da PR.** O programa avisa "abriu a PR <url>; o merge é seu"; correções da mesma PR sobem sem nova pergunta; `responde` sem PR aberta retira a liberação.
- Documentos: README, `docs/architecture.md`, ADR 0009 (novo; a 0008 só remete a ele), `hooks/hooks.json`, `evals/README.md`, caso de eval novo `fila-segue-sem-implemento`.

## Desvios
- A issue pedia só reduzir confirmações; para isso foi preciso **mudar o portão**, o que a issue sinalizava como decisão sua. Você disse sim, desenho A, só na fila (30/11).
- Dos 3 pedidos de confirmação (plano, abrir, enviar) restou 1. Perda aceita por você: correções da mesma PR sobem sem pergunta; push e PR rodam na sessão da tarefa sem ninguém olhando; quem gravar a marca à mão desliga a pergunta (como `GATEFLOW_PORTOES=0`); a caixa aberta segura o chat da fila.
- Fora de escopo, como combinado: começar tarefa dependente com a anterior ainda em PR; merge automático.
- Achados da revisão que mantive: nada de push escondido em `bash -c` ou script é lido pelo portão (já era assim); branch sem plano fica silenciosa; depois de caixa negada a marca fica até o próximo turno e só serviria a uma chamada que o hook não lê.

## O que sustenta isso
- **Prova do passo 1** (30/11, `claude -p` em modo auto, remoto local, US$ 0,15): sem a variável e forçando, recusado; com ela, o push chegou ao remoto.
- **Revisão local:** 13 achados, todos decididos e os reais corrigidos (`531759c`). **`checks.py seguranca`** pediu a `/security-review` (hooks e execução de comando): **nenhum achado alto ou médio**, 3 menores corrigidos com testes que falhavam antes (`bd05ca8`).
- **Suíte completa em `bd05ca8`:** 533 testes, 1 pulado, ok (931 s). Depois dela só mudou `f61921d`: rodei `test_gerente` inteiro (67 testes, 1 pulado, ok, 250 s), `python -m ruff check .` e `python tools/verifica.py` (ok, gateflow 0.9.0, 12 componentes). **A suíte completa não foi repetida depois de `f61921d`**; o CI a roda. `claude plugin validate .` passou em `bd05ca8` (aviso aceito do CLAUDE.md).
- **Evals** (30/11, antes das duas rodadas de correção; notas de 0 a 1, não dinheiro; custo total US$ 1,17): `fila-segue-sem-implemento` 1,00 com o plugin e 0,25 sem; `start-para-no-implemento` 1,00 e 0,86; `--sem implemento` falhou, como esperado.
- **Ensaio real pela fila** (01/12, repositório privado de ensaio, plugin desta branch, sonnet): tarefa 1 parou em "pode abrir" sem "implemento?" (US$ 0,54, sem push nem PR). Você confirmou a caixa e disse sim; o programa liberou, a sessão fez o push exato e abriu a PR 3 (base `main`, `Closes #1`, CI verde), sem nenhuma recusa; a marca foi consumida e o chat avisou "o merge é seu". Tarefa inteira: US$ 0,92; mais US$ 0,06 de uma conferência à parte; o custo do chat da fila não foi medido. O ensaio achou a lacuna do relatório que não reaparecia, corrigida em `f61921d`, com teste.

**Não verificado:**
- A comparação com `/gateflow:start 2` (fora da fila): coberto por testes e pelo eval `start-para-no-implemento`, não rodado ao vivo.
- A caixa do `abrir` em outros modos de permissão (só o modo auto, e por você).
- Por que o `git fetch origin` falhou uma vez às 16:18 no seu chat de teste: não repetiu em três tentativas; o programa esconde o erro do git (vai em Acompanhamento).
- O plugin instalado (0.9.0) ainda não tem `/gateflow:fila`; só muda na liberação.

## Para colar (apêndice)

```markdown
Closes #53

## Decisões e desvios

### Desvios
- A issue só pedia menos confirmações; foi preciso mudar o portão (`tools/portao.py`, #15), com o sim explícito do dev: desenho A, só no modo fila.
- Dos 3 pedidos de confirmação (plano, abrir, enviar) resta 1. Perdas aceitas: correções da mesma PR sobem sem pergunta; push e PR rodam na sessão da tarefa sem ninguém olhando; a marca gravada à mão desliga a pergunta; a caixa aberta segura o chat da fila.

### Decisões tomadas
- Na fila não há "implemento?"; desvio só para quando há o que escolher, quando "Decisões" manda perguntar ou a issue está errada na base. Desvio de caminho único segue e aparece na PR.
- A parada na abertura da PR continua; o sim na caixa do `gerente.py abrir <n>` vale como "pode abrir".
- O portão só se cala para `git push -u origin <branch>:<branch>` (sem forçar) e `gh pr create --head <branch> --base <base>` da tarefa liberada; o resto, como hoje. Fora da fila, nada muda.
- ADR novo (`docs/decisions/0009`) em vez de reescrever a 0008; a #15 fechada não foi editada.

## O que muda
- Fila: sem "implemento?", relatório curto em cada parada e `abrir <n>` com uma confirmação (`tools/gerente.py`, `commands/fila.md`).
- Portão: libera o envio da tarefa liberada, só na fila (`tools/portao.py`, `hooks/hooks.json`).
- Regras e documentos: `references/rules.md`, README, arquitetura, ADR 0009, eval novo.
- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- Suíte completa em `bd05ca8`: 533 testes, 1 pulado, ok; depois, `test_gerente` (67 testes), ruff e `verifica.py` ok em `f61921d`.
- `/security-review`: nenhum achado alto ou médio; 3 menores corrigidos com teste.
- Evals (US$ 1,17): `fila-segue-sem-implemento` 1,00 com o plugin e 0,25 sem.
- Ensaio real pela fila num repositório de ensaio: parou em "pode abrir" sem "implemento?", uma confirmação, push e PR abertos sem recusa (CI verde).
- Não testado: `/gateflow:start` fora da fila ao vivo; caixa do `abrir` fora do modo auto; plugin instalado (sem o comando até a liberação).

## Acompanhamento
- O programa da fila esconde o erro do `git fetch` (`tools/fila.py`, desde a #49); uma falha isolada em 01/12 ficou sem causa.

## Pendências
- [ ] ação do dev · dev · apagar o repositório de ensaio `allangaiteir00/gateflow-ensaio-53` e a pasta local do ensaio · depois de #53
- [ ] conferência · dev · rodar `/gateflow:start` numa tarefa fora da fila e confirmar que o "implemento?" continua sendo perguntado · depois de #53
- [ ] conferência · dev · ver a caixa do `abrir` num modo de permissão que não seja o auto · depois de #53

## Evidência
```
