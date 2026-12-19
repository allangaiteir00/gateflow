---
description: "[Gateflow] Conduz uma tarefa (issue do GitHub ou tarefa local de MVP) da checagem do projeto até a evidência e a PR, com o estado no título da sessão"
argument-hint: "<issue | arquivo de tarefa | pedido em texto | MVP: descrição | revisar PR>"
---

Argumento: `$ARGUMENTS`

Pasta do plugin: `${CLAUDE_PLUGIN_ROOT}`. Leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md` antes de tudo. Nos arquivos de apoio, `<plugin>` e `<RAIZ>` são essa pasta.

## 1. Checar o projeto
Rode `python "${CLAUDE_PLUGIN_ROOT}/tools/preflight.py"` na raiz do projeto e mostre ao dev, em poucas linhas:
- o modo sugerido;
- os guias que faltam;
- **skills, agentes e comandos parecidos** no repositório ou na máquina.

Havendo parecidos e **sem escolha registrada** na saída do preflight, pergunte qual vale e grave a resposta com `python "${CLAUDE_PLUGIN_ROOT}/tools/preflight.py" --escolha gateflow` (ou `projeto`, ou `maquina`). Com escolha registrada, siga-a sem perguntar. Faltando guia essencial, ofereça `/gateflow:setup-project` e pergunte se segue assim mesmo; se seguir, registre a falta no plano e na evidência. Não invente padrão do projeto: onde não há guia, siga o código vizinho e diga isso.

**Ferramentas da máquina:** com o caminho na saída do preflight, leia o arquivo antes de chamar ferramenta. O que o dev disser sobre uma (o que existe, como chamar), ou você descobrir depois de errar, vai para `~/.gateflow/ferramentas.md` com o sim dele (na fila, vira pendência): texto livre, sem segredo nem nome de cliente.

## 2. Resolver o argumento
Veja `${CLAUDE_PLUGIN_ROOT}/references/modes.md`.
- Número de issue: `gh issue view <n>`.
- Sem remoto, ou pedido de MVP: modo Local.
- Pedido em texto, sem issue nem arquivo de tarefa (revisão de PR e evidência vão pelo §4): leia `${CLAUDE_PLUGIN_ROOT}/references/pedido-em-texto.md` e siga-o. Nas demais tarefas, não o leia.
- Vazio: pergunte.

Com issue, rode `git fetch` (havendo remoto) e `python "${CLAUDE_PLUGIN_ROOT}/tools/checks.py" task <issue>` antes de assumir a tarefa.

**Retomada sem plano** (há branch ou PR da tarefa e nenhum `temp/plano-<issue>.md`, nem em outro worktree ou `temp/fila/<issue>/`): leia `${CLAUDE_PLUGIN_ROOT}/references/retomada-sem-plano.md` e siga-o antes de planejar.

## 3. Título da sessão (sempre)
`<estado> · #<issue> · <título curto>`

Exemplo: `🔵 Coding · #12 · layout da página inicial`. Antes de a tarefa existir, o título vai sem o `#<issue>`.

Use `set_session_title` (carregue com ToolSearch se precisar) a **cada mudança de fase**. Sem a ferramenta (`claude -p`, a tarefa da fila), o estado vai só no cabeçalho do plano (`implementation-workflow`, seção 0).

| Estado no título | Quando |
|---|---|
| ⚪ Planning | auditoria, plano e branch |
| 🔵 Coding | código, testes e evidência |
| 🟣 AI Review | PR aberta, revisão da IA rodando ou pedindo mudança |
| 🟡 Human Review | IA sem pendência; falta revisão humana |
| 🟠 Changes Requested | pessoa não aprovou ou pediu mudança |
| 🟢 Approved | pessoa aprovou |
| ✅ Merged | PR mergeada |
| 🔴 Blocked | dependência, infraestrutura ou decisão de outra pessoa |

- Modo Local usa os estados de `references/modes.md`.

**Aberta a PR**, antes de mudar o título, leia `${CLAUDE_PLUGIN_ROOT}/references/session-states.md`: quem leva a cada estado, com e sem revisão por IA no CI.

## 4. Fluxo
O dev só usa `start`, `fila`, `assess-project`, `setup-project` e `evaluate`; as demais skills são internas e você as chama, menos `implementation-workflow`, que não se invoca: leia o arquivo `${CLAUDE_PLUGIN_ROOT}/skills/implementation-workflow/SKILL.md`. Pedido de evidência ou de revisão de PR (ex.: `revisar PR 12`) vai para `gateflow:evidence` ou `gateflow:review-pr`.

Siga `gateflow:implement-issue`, com esse arquivo como roteiro: onde ele citar arquivo ou comando que o projeto não tem, use o equivalente do projeto ou diga que a etapa não se aplica. No modo Local não há PR: a revisão é a local (`implementation-workflow` §6).

**Bug** (a tarefa corrige comportamento que já deveria funcionar, ou uma issue `[sinal]` com a etiqueta `confirmado`): antes de auditar e planejar, leia `${CLAUDE_PLUGIN_ROOT}/references/bug-fix.md` e siga-a dentro desse roteiro. Nas demais tarefas, não a leia.

**Pare e pergunte "implemento?"** depois do plano (na fila, não: `rules.md`, "Paradas"). **Pare na evidência**; só abra a PR com "pode abrir". Antes de abrir, rode `checks.py pr`. Pendência que surgir depois, mesmo em ✅ Merged, vai para onde o `rules.md` manda ("Fechamento").

Para revisão e evidência use os componentes deste plugin, salvo o dev ter escolhido outro no passo 1.
