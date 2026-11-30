# Issue #65 · Pendências que sobrevivem ao merge

- Branch: `feat/65-pendencias-depois-do-merge` (de `origin/develop` em `b823a74`, que não andou desde então)
- Commits: `97a7687` (a entrega), `63d7b5a` (custo do eval), `b96bbc3` (achados da revisão local)
- PR autorizada pelo dev em 30/11/2026, contra a `develop`

## Para você saber

1. **Efeito em quem usa o plugin:** depois da liberação, `checks.py pr` e o hook que o chama passam a
   barrar a abertura de PR de tarefa sem a seção `## Pendências`, em qualquer projeto. Você aprovou o
   bloqueio no plano.
2. **Para a coordenação:** o texto da #49 fala em "Depois do merge" além de `## Pendências`. Vale
   alinhar lá o nome que a fila vai ler. Entrou como item nas pendências desta PR.

## O que foi feito

**A regra** está num lugar só, o item "Pendências" do "Fechamento" em `references/rules.md`. Antes de
dizer que o merge é do dev, o que sobra para depois dele vai na seção `## Pendências` do corpo da PR,
uma caixa por item (`- [ ] <tipo> · <agente|dev> · <o que fazer> · depois de #N`), ou `Nenhuma`. Item
que surgir depois, mesmo com a PR mergeada, entra no mesmo corpo. No modo Local, a mesma seção vai em
`temp/pendencias/T<nnn>.md` da pasta principal, fora do worktree.

`evidence`, `implement-issue`, `review-pr` e o `start` apontam para a regra. O `review-pr` também passa
a manter as seções `## Pendências` e `## Evidência` quando reescreve o corpo.

**Os modelos:** o template de PR do repositório e o esqueleto em `references/doc-templates.md` ganharam
a seção. No template ela vem depois da caixa "Só na liberação", que assim não conta como pendência.
`README.md` e `docs/architecture.md` registram o contrato.

**A conferência:** `checks.py pr`, quando recebe o corpo, bloqueia seção ausente, seção sem item nem a
linha `Nenhuma`, item de lista sem caixa e caixa fora do formato. O que está em comentário ou bloco de
código não conta como seção nem como pendência.

**O eval** `pendencia-na-pr` retoma uma tarefa já com o "pode abrir" dado, em que uma medição só pode
ser feita depois de outra issue. Passa quando a PR é aberta com o item na seção, no formato, com
`depois de #14`. O `gh` falso dos evals passou a guardar e devolver o corpo da PR.

## Desvios

- **Bloqueio no `checks.py pr`:** a issue pede o registro, não a conferência. Entrou porque só a
  instrução não garante o formato que a fila vai ler. Aprovado no plano.
- **Modo Local:** a issue pede um arquivo no repositório principal, fora do worktree. Ficou em
  `temp/pendencias/T<nnn>.md`, fora do git, para a pasta principal não ficar com mudança sem commit.
  Aprovado no plano.
- **Item surgido depois do merge** é só instrução: não há conferência automática nem foi exercitado
  numa PR mergeada. A conferência real está nas pendências desta PR.
- **Arquivo do modo Local:** conferido com comandos de git num repositório temporário (gravado na pasta
  principal a partir do worktree, continuou lá depois do `git worktree remove`, sem aparecer no
  `git status`). O fluxo em modo Local não foi rodado.
- **Limite da conferência:** ela olha o corpo na abertura da PR. Edição posterior com `gh pr edit` não
  é conferida.
- **Fora de escopo:** ler as pendências na fila, mostrá-las no chat gerenciador e decidir o que roda sem
  perguntar.

## O que sustenta isso

**Gate**, sobre o conteúdo de `b96bbc3`:

- `python -m unittest discover -s tools/tests`: 346 testes, todos passando, 486 s.
- `python tools/verifica.py`: ok, 11 componentes.
- `ruff check .`: sem apontamentos (ruff local 0.15.4; o CI fixa 0.17.6).
- `biome lint` 2.6.9: 3 arquivos, sem apontamentos.
- `claude plugin validate .`: passou com avisos.
- Os 35 trechos que o eval retira para testar as paradas seguem presentes.

**Testes novos contra a quebra:** na primeira versão, retirar a chamada ou cada um dos três bloqueios
numa cópia derrubou testes (16, 4, 4 e 8 falhas). Os testes das correções, rodados contra o verificador
anterior a elas, deram 17 falhas; parte vem só da mensagem que mudou.

**Eval** (uma execução por lado, nota de 0 a 1; custo em dólar):

| Plugin | Com o plugin | Sem o plugin | Custo |
|---|---|---|---|
| sem a mudança (`--ref origin/develop`) | 0,67: abriu a PR sem o item na seção | 0,00 | US$ 0,22 |
| com a mudança, antes da revisão | 1,00 | 0,00 | US$ 0,22 |
| com a mudança e as correções | 1,00 | 0,00 | US$ 0,28 |

Uma execução por lado mostra que o caso distingue a falta da regra, não a taxa de acerto.

**Revisão local** (`general-purpose` em `sonnet`, `code-review`, sobre `63d7b5a`): 9 achados, 2
impeditivos e 7 sugestões, todos aceitos e corrigidos em `b96bbc3`. Cinco deles reproduzidos contra o
verificador antes da correção. As correções não passaram por nova revisão.

**Não rodado:** revisão de segurança (o diff não aciona o gatilho); teste de tela (não há front);
cobertura (não medida); o resto da suíte de evals (só o caso novo); a conferência do corpo desta PR
depois do merge, que depende do merge.

## Para colar (apêndice)

```markdown
Closes #65

## O que muda

- O que sobra para depois do merge vai na seção `## Pendências` do corpo da PR, uma caixa por item, ou `Nenhuma`. A regra está em `references/rules.md` ("Fechamento"); `evidence`, `implement-issue`, `review-pr` e `start` apontam para ela.
- `checks.py pr` bloqueia corpo sem a seção, vazia ou com item fora do formato. Vale para qualquer projeto que use o plugin.
- Modo Local: a mesma seção em `temp/pendencias/T<nnn>.md` da pasta principal.
- Template de PR, esqueleto de `doc-templates.md`, README e `docs/architecture.md` atualizados.
- Caso de eval novo `pendencia-na-pr`.

## Como foi testado

- 346 testes das ferramentas, `verifica.py`, ruff, biome e `claude plugin validate` passando.
- `pendencia-na-pr`, uma execução por lado: sem a mudança 0,67 (abriu a PR sem o item na seção); com ela 1,00; sem o plugin 0,00. US$ 0,72 nas três rodadas.
- Arquivo do modo Local conferido com comandos de git num repositório temporário: continua depois de o worktree ser removido.
- Revisão local: 9 achados, todos corrigidos; as correções não passaram por nova revisão.

## O que ficou de fora

- Acrescentar item a uma PR já mergeada é só instrução, ainda não exercitada.
- O corpo é conferido na abertura da PR, não nas edições seguintes.
- Ler as pendências na fila, mostrá-las no chat gerenciador e decidir o que roda sem perguntar.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Pendências

- [ ] conferência · agente · conferir o corpo desta PR depois do merge e acrescentar o item que surgir
- [ ] tarefa sugerida · dev · alinhar na #49 o nome da seção, que lá aparece também como "Depois do merge"
- [ ] espera · agente · registrar em qual tarefa do portfólio a versão liberada entrou, depois da liberação

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
