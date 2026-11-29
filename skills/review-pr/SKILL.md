---
user-invocable: false
name: review-pr
description: "[Gateflow] Conduz o ciclo de revisão de uma PR já aberta — lê o ai-review do CI, verifica cada achado, corrige o que é real e responde — numa sessão de contexto próprio, sem carregar o histórico da implementação."
argument-hint: "<número da PR (ou vazio, para a PR da branch atual)>"
---

> **Antes de começar** leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md`; onde divergir deste texto, valem as regras.

> **Plugin gateflow.** Raiz do plugin (`<RAIZ>` nos arquivos de apoio): `${CLAUDE_PLUGIN_ROOT}`. Skills e agentes citados aqui são os do plugin: use o prefixo `gateflow:` (ex.: `/gateflow:evidence`, agente `gateflow:ui-tester`). `docs/`, `.github/` e `temp/` são do repositório em que você está. Correção de processo vai na pasta fonte do plugin, nunca na cópia instalada.


Conduza o ciclo de revisão da PR $ARGUMENTS (sem número: a PR da branch atual, via
`gh pr view --json number,title,url`) até ela estar pronta para o merge do chefe — **nunca mergeie**.

Esta skill existe para rodar **separada** da implementação. O ciclo pós-PR é a fase mais longa de
uma issue (7h19min na #434) e a que menos precisa de contexto: ela precisa do diff, do corpo da PR e
do achado do revisor — não dos relatórios de auditoria, das leituras de arquivo nem das saídas de
pytest que produziram o código. Rodar aqui, em sessão limpa, é o que impede esse ciclo de acontecer
em cima de 150k+ de contexto já gasto.

## Contexto que você carrega (e só ele)

1. `gh pr view <n> --json title,body,headRefName,reviews,statusCheckRollup` — o contrato entregue.
2. `gh pr diff <n>` — o que está em revisão.
3. `${CLAUDE_PLUGIN_ROOT}/skills/implementation-workflow/SKILL.md` **seções 6, 7, 8 e 9** — como diagnosticar o
   `ai-review`, verificar achado, corrigir e responder. Leia o core inteiro só se precisar reabrir
   o gate de teste (seção 5); `references/front.md` só se o achado for de front.
4. A issue (`gh issue view`) apenas quando o achado questionar o **contrato** (critério de aceite),
   não para achado de código.

Não releia a implementação para "se situar" — o diff é a fonte de verdade do que foi entregue.

## O ciclo

1. **Diagnostique o estado real do CI antes de reagir** (seção 6): `gh run list --branch <branch>
   --limit 3 --json headSha,conclusion` para saber se existe achado pendente de um push anterior, e
   `gh run view <id> --json jobs` para saber qual *step* falhou. `Postar review na PR` = `skipped` é
   falha de infra (reproduza com **um** agente rodando `.github/prompts/ai_pr_review_system.md`);
   `failure` com a review presente em `gh pr view --json reviews` é "REQUER MUDANÇAS" normal.
2. **Verifique cada achado antes de agir** — rode o experimento, compare com o padrão de referência,
   descarte falso positivo com evidência. Não corrija só porque a IA disse (seção 6).
3. **Antes de considerar um achado resolvido, grep o arquivo inteiro pelo mesmo padrão** — achado do
   tipo "método X só olha o campo legado" é quase sempre padrão repetido (seção 9, #283).
4. **Corrija o que é real e está no escopo**, relendo o texto exato da restrição antes de descartar
   qualquer coisa como "fora de escopo" (#54). Achado de categoria proibida em docstring: **remova**
   a frase, não reescreva (#396).
5. **Reabra só o gate que a correção exige**: correção puramente textual (docstring/comentário/
   vocabulário, confirmada por `git diff --stat`) roda só `ruff`/`mypy`. Correção com linha
   executável roda `bash ${CLAUDE_PLUGIN_ROOT}/tools/test-scope.sh` e a rodada que ele indicar — nunca a suíte
   inteira por reflexo.
6. **Commit novo (nunca amend), push, e leia a rodada que esse push abriu** antes do próximo commit.
7. **Sugestão não-bloqueante vira comentário na PR**, não issue nova — issue só com pedido explícito
   do usuário ou depois de perguntar (seção 10).
8. **Se o corpo da PR não descreve mais o diff** (correções mudaram a entrega), reescreva o corpo
   antes que um revisor gaste um round inteiro apontando isso (#434).

## Onde você para

Quando não houver achado pendente e o CI estiver verde, **pare e reporte** — resumo do que foi
corrigido, do que foi mantido de propósito e com que justificativa, e o estado dos checks. O merge é
decisão do chefe do usuário; o fluxo do agente termina na PR pronta, nunca no merge.
