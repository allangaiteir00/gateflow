# Evidência da issue #17: o teste de tela espera a mudança e roda sem janela

- Issue: #17 (atualizada em 29/11/2026 para incluir o modo sem janela)
- Branch: `fix/17-assercoes-esperam`, com a `develop` de c89f0fd incorporada
- Commits: `1c40e8a` (espera e modo sem janela), `ede2003` (correções da revisão), mais os merges da
  `develop`
- PR autorizada pelo dono em 29/11/2026, contra a `develop`

## Resultado

**Melhorou.** O teste de tela espera a página atualizar antes de reprovar e roda sem abrir janela. Os
30 casos passaram.

## Pendência aceita

- **A janela visível não foi executada.** O texto e o código dizem que ela abre com
  `GATEFLOW_UX_CHECK_HEADLESS=false`, ou com `GATEFLOW_UX_CHECK_KEEP_OPEN=true` sozinho, mas
  testar isso abriria um navegador na máquina em uso. Nada comprova esses dois caminhos por execução.

## O que foi feito

**Assertivas que esperam.** `expectVisible`, `expectHidden`, `expectText`, `expectEnabled` e
`expectDisabled` liam a tela uma vez. Agora repetem a conferência a cada 100 ms até valer ou até o
limite do passo (5 s por padrão). Tela que atualiza depois da resposta do servidor deixa de dar
falha falsa. Com elemento ausente, `expectText`, `expectEnabled` e `expectDisabled` paravam só nos
30 s do Playwright; agora respeitam o limite do passo e a mensagem diz que o elemento não apareceu.
Seletor inválido continua falhando na hora.

**Sem janela por padrão.** O `check.js` roda sem abrir navegador e grava os prints. A primeira linha
do relatório diz o modo (`navegador: sem janela` ou `visível`). A janela abre quando pedida. O texto
do agente `ui-tester`, do `front.md` e do `ux-qa-flow.md` passou a dizer isso.

**O que a revisão fez corrigir.** Sem janela não há a pausa de 250 ms entre ações, que escondia a
leitura imediata do `expectURL`: ele passou a esperar também. Um
`GATEFLOW_UX_CHECK_STEP_TIMEOUT` não numérico prendia a espera para sempre, e zero reprovava estado
verdadeiro: os dois viram o padrão de 5 s.

## Desvios

- **Modo sem janela:** não estava na issue original. Entrou a pedido do dono, e a issue foi
  atualizada antes do código.
- **`expectURL` espera:** é uma sexta assertiva, além das cinco pedidas, para o novo padrão não
  criar falha falsa.
- **Mantido:** `expectNoConsoleErrors`, `expectNoHorizontalScroll` e `capture` olham a tela na hora.
  São conferências de ausência ou de registro, sem um estado a esperar. O cabeçalho do `check.js`
  manda esperar antes o sinal de que a ação terminou.
- **Mantido:** `expectHidden` e `expectEnabled` passam no primeiro instante em que o estado vale. A
  mesma orientação do item anterior cobre o "não deve surgir".
- **Mudança de configuração:** zero em `GATEFLOW_UX_CHECK_STEP_TIMEOUT` deixa de significar "sem
  limite" nos passos de ação.
- **Fora do escopo:** revisão visual das telas com base na identidade do produto, e adotar o
  Playwright CLI ou MCP.
- **Risco não medido:** sem janela, o Playwright usa o `chromium-headless-shell`. Não comparei o
  desenho das telas entre os dois modos.

## O que sustenta isso

Escopo do diff: `check.js`, `teste-check.mjs` e três textos do fluxo.

| Conferência | Resultado |
|---|---|
| `node teste-check.mjs` (sem janela, Windows, Node 24) | 30 casos passaram em `ede2003` (1 min 52 s) e de novo depois do último merge da `develop` |
| Casos novos contra as assertivas antigas | 3 de 26 falharam como esperado: conteúdo atrasado, e os dois casos de elemento ausente (30 s) |
| `node --check` nos dois arquivos | sem erro |
| `npx @biomejs/biome@2.6.9 lint --error-on-warnings` (cache local) | 3 arquivos, sem achado |
| `ruff check .` (0.15.4; o CI usa 0.17.6) | sem achado |
| `python -m unittest discover -s tools/tests` | 168 testes passaram em 117 s, depois do último merge |
| `python tools/verifica.py` | `ok: gateflow 0.8.0, 12 componentes` |

Revisão local com o `multi-angle-reviewer`, em duas chamadas (linha a linha com eficiência;
comportamento removido com rastreamento entre arquivos), sobre `1c40e8a`. Um achado impeditivo
(limite não numérico) e três sugestões, todos corrigidos em `ede2003`. Os ângulos de reuso,
simplificação e convenções não rodaram, pelo tamanho do diff. As correções de `ede2003` não
passaram por nova rodada do revisor.

**Não foi rodado:**
- janela visível e `KEEP_OPEN` (acima);
- casos de `expectURL` e de limite inválido contra o código antigo: as falhas foram reproduzidas
  pelo revisor, e os casos só rodaram contra o código novo;
- `ui-tester`: o projeto não tem tela;
- `claude plugin validate .`: o comando `claude` não está no PATH desta sessão;
- CI e Linux: rodam na PR.

No começo da tarefa faltavam o guia de testes e o lint; os dois chegaram à `develop` com a #6 e
foram aplicados aqui.

## Para colar (apêndice)

**Título:** `fix: ux-check espera o estado mudar e roda sem janela`

```markdown
Closes #17

## O que muda
- `expectVisible`, `expectHidden`, `expectText`, `expectEnabled`, `expectDisabled` e `expectURL` esperam o estado até o limite do passo.
- O navegador roda sem janela por padrão e grava os mesmos prints. A janela abre com `GATEFLOW_UX_CHECK_HEADLESS=false`, ou com `GATEFLOW_UX_CHECK_KEEP_OPEN=true` sozinho.
- `GATEFLOW_UX_CHECK_STEP_TIMEOUT` zero ou inválido vira o padrão de 5 s.
- Texto do `ui-tester`, do `front.md` e do `ux-qa-flow.md` ajustado.

Desvios da issue original: o modo sem janela entrou a pedido do dono (issue atualizada) e `expectURL` também passou a esperar.

## Como foi testado
Em `tools/ux-check`: `node teste-check.mjs`, 30 casos. Também `node --check`, Biome, ruff, testes das ferramentas (168) e `tools/verifica.py`.

## O que ficou de fora
- Janela visível e `KEEP_OPEN` não foram executados, para não abrir navegador na máquina em uso.
- `claude plugin validate .` não rodou.
- Revisão visual por identidade do produto e adoção do Playwright CLI ou MCP.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência
```
