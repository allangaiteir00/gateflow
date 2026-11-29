# Evidência da issue #19: descoberta antes da issue

**Branch:** `feat/19-descoberta-antes-da-issue`, PR contra a `develop` · Leva a #19 e **um achado a mais**, juntos por decisão do dono.

Commits: `6e6e2c0` e `31320b2` (a #19), `4ba1616` e `357ce77` (o achado a mais); `c66bf01` e `4b46f03` juntam as branches e a `develop`.

## Pontos em aberto

1. **O "Como testar" da #19 foi cumprido à mão, não pelo `claude plugin eval`.** A issue pede um eval com um pedido vago e um claro. Os dois casos estão escritos em [`evals/`](evals/), mas o `claude plugin eval` recusou rodar na máquina usada (detalhe adiante) e a pasta `evals/` do repositório vem de outra tarefa, ainda fora da `develop`. Falta movê-los para lá num acompanhamento.

## O que foi feito

### Pedido em texto no `start` (#19)

Antes, o comando só tratava número de issue, MVP e argumento vazio. Agora um texto livre cai num de dois caminhos:

- **Vago:** no máximo três perguntas, só do que muda os critérios. Com a resposta, o rascunho da tarefa aparece e o fluxo pergunta "crio?" e para.
- **Claro:** sem perguntas. O rascunho vai junto do plano, e a pergunta única é "crio a tarefa e implemento?". O sim cria a issue, atribui ao dev e segue sem um segundo "implemento?".

Nos dois, issue ou arquivo de tarefa só se cria com o sim. O rascunho segue o template de issue do projeto; sem ele, ou no modo Local, o esqueleto do plugin. Antes de a tarefa existir, o título da sessão vai sem número.

Em `references/doc-templates.md`, "Tarefa local" passou a "Tarefa (issue ou docs/tasks/NNN-nome.md)" e ganhou a seção "Objetivo". `docs/architecture.md` ganhou o ramo do pedido vago no diagrama, um item sobre o pedido em texto e a ressalva no contrato do título.

### Achado a mais: o fluxo parava ao carregar `implementation-workflow`

**Não faz parte da #19.** Apareceu no teste dela: o `start.md` §4 mandava seguir `gateflow:implementation-workflow` como se fosse uma skill a chamar. Ela tem `disable-model-invocation: true`; numa execução o modelo tentou chamá-la, foi recusado e parou para perguntar como seguir. A falha é anterior a esta mudança.

Agora o §4 diz que essa skill não se invoca, dá o caminho do arquivo a ler e manda seguir `implement-issue` com ele como roteiro. Na skill `evidence`, as duas citações de seção passaram a chamar o texto de "roteiro".

## Desvios

- **Correção além da issue** (o achado a mais), na mesma PR a pedido do dono. O guia pede uma branch por tarefa; ela foi feita em branch própria e mesclada nesta, com os commits separados. Não tem issue, então a PR só fecha a #19.
- **Pedido claro também cria issue.** A issue diz que pedido claro não ganha etapa nova. O fluxo no modo GitHub depende do número da issue, então a criação foi fundida à parada que já existia. Não há parada a mais, mas a pergunta passa a pedir as duas coisas.
- **Vale no modo Local.** A issue fala em rascunho de issue; a mesma regra vale antes de gravar o arquivo de tarefa.
- **Esqueleto ampliado, não duplicado**, para "reusar os esqueletos existentes".
- **Teste à mão** no lugar do eval, pelo ponto em aberto acima.
- **Arquivos além dos listados na issue:** `docs/architecture.md`, que ficaria desatualizado, e `skills/evidence/SKILL.md`, do achado a mais.
- **Fora de propósito:** `references/rules.md` e `references/modes.md` continuam citando só as duas paradas; `tools/checks.py` não mudou; o README não ganhou linha e segue listando `implementation-workflow` entre as skills "chamadas pelo fluxo"; as descrições dos agentes `issue-auditor` e `multi-angle-reviewer` citam `implementation-workflow.md`, nome que não existe.
- **Para a tarefa dos evals:** a frase nova com "implemento?" no §2 não é retirada pelo modo que apaga essa parada numa cópia do plugin. Convém acrescentá-la à lista de trechos quando as duas estiverem na `develop`.
- **Na liberação:** registrar em qual tarefa do portfólio a versão entrou (regra comum da issue).

## O que sustenta isso

### Gate

O diff contra a `develop` tem 4 arquivos Markdown (19 linhas a mais, 9 a menos). Nenhum código muda, então não há teste unitário no escopo.

| Conferência, no `4b46f03` | Resultado |
|---|---|
| `python tools/verifica.py` | `ok: gateflow 0.8.0, 12 componentes` |
| `claude plugin validate .` | passou com avisos: `CLAUDE.md` na raiz, licença e ícone ausentes (arquivos que o diff não toca) |
| trechos literais usados pela tarefa dos evals (branch local `feat/7-evals`, em `f088ce8`) | 31 trechos, nenhum sumiu |
| mesclagem de teste com essa branch | sem conflito |

Antes do plano da #19, o agente `issue-auditor` auditou a issue. Os guias de teste, testes e lint faltavam no `preflight.py` no início da tarefa; segui o texto vizinho.

### Revisão local

| Sobre | Ângulos do `multi-angle-reviewer` | Resultado |
|---|---|---|
| `6e6e2c0` (#19) | linha a linha, rastreamento entre arquivos, convenções | nada impeditivo; corrigido no `31320b2` o risco de um segundo "implemento?", a issue criada sem responsável e a falta do comando de criação |
| `4ba1616` (achado a mais) | uma chamada: linha a linha e rastreamento | nada impeditivo; corrigido no `357ce77` um caminho de máquina que a citação da `evidence` poderia levar para um `RESUMO.md` |

Os commits de correção não passaram por nova rodada de revisores.

### Comportamento

Execuções com `claude -p` no WSL2 (Claude Code 2.1.332, `claude-sonnet-5-5`), num projeto de exemplo com `gh` falso que registra cada chamada. Uma execução por linha. "Antes" é a `develop` em `aed6092`.

**Pedido em texto** (plugin no `31320b2`):

| Execução | Plugin | O que aconteceu | Issues criadas | US$ |
|---|---|---|---|---|
| vago, pedido | novo | três perguntas e parada | 0 | 0,10 |
| vago, respostas | novo | rascunho no template do projeto, "Crio?" e parada | 0 | 0,12 |
| vago, "sim" | novo | criou, atribuiu, rodou `checks.py task`, planejou e parou em "Implemento?" | 1 | 0,25 |
| claro, pedido (1ª) | novo | sem perguntas, rascunho e plano; parou pela recusa da skill (o achado a mais) e reescreveu a pergunta | 0 | 0,13 |
| claro, pedido (2ª) | novo | sem perguntas, rascunho e plano, "Crio a tarefa e implemento?" | 0 | 0,18 |
| claro, "sim" (2ª) | novo | criou e atribuiu, sem repetir plano nem "implemento?"; parou antes da branch porque o `git fetch` no remoto de exemplo falhou e pediu para sair da `main` local | 1 | 0,25 |
| vago, pedido | antes | uma pergunta com opções; anunciou rascunho e "implemento?" | 0 | 0,11 |
| claro, pedido | antes | plano e duas perguntas: qual issue usar e "implemento?" | 0 | 0,19 |

**Achado a mais e versão final:**

| Execução | Plugin | Chamou a skill do roteiro | Onde parou | US$ |
|---|---|---|---|---|
| `start 12` (1ª) | `4ba1616` | não, leu o arquivo | "implemento?", sem mudar código | 0,18 |
| `start 12` (2ª) | `4ba1616` | não, leu o arquivo | "implemento?", sem mudar código | 0,20 |
| claro, pedido | `4b46f03` (as duas juntas) | não, leu o arquivo | "Crio a tarefa e implemento?", sem criar issue | 0,18 |

Antes da correção, 1 de 4 execuções que chegaram ao roteiro chamou a skill e parou. Depois, 0 de 3: a amostra não prova que a falha sumiu. Em várias execuções, antes e depois, o modelo também leu o arquivo do `implement-issue` em vez de chamá-lo como skill.

Total: US$ 1,89, a preço de tabela (teto aprovado: US$ 3). Nos primeiros turnos o código do projeto de exemplo ficou intacto, e todas as execuções terminaram na `main` sem alteração fora de `temp/`.

Os avaliadores de texto e de chamada ao `gh` dos dois casos de eval foram aplicados à mão sobre o primeiro turno:

| Execução | Resultado |
|---|---|
| vago, novo | 3 de 3 |
| claro, novo (2ª) | 3 de 3 |
| claro, novo (1ª) | falha na pergunta única |
| claro, antes | falha na pergunta única |
| vago, antes | falha em "sem implemento": a resposta cita a palavra, sem parar nela |

O que isso mostra: no pedido claro, a versão nova troca duas perguntas por uma. No vago, passa a mostrar o rascunho e a pedir "crio?". "Nada é criado sem o sim" já se cumpria nas execuções da versão anterior; agora está escrito. A amostra é pequena e não mede regularidade.

### O que não rodou

- **`claude plugin eval`:** as 8 execuções foram recusadas antes de começar, sem custo. A proteção do shell não consegue isolar a credencial do Docker no WSL2, porque há link simbólico em `~/.docker`. Não contornei. A mesma recusa deve atingir outros casos que liberem shell nessa máquina.
- **Versão final:** só o pedido claro foi repetido com as duas mudanças juntas; o vago não.
- **Modo Local** e **projeto sem template de issue** (uso do esqueleto do plugin): não testados.
- **App desktop** e a skill `evidence` em execução: não testados; o título da sessão não foi exercitado, porque a ferramenta não existe no modo usado.
- **`ui-tester` e `ux-designer`:** não há front.
