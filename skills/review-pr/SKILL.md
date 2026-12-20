---
user-invocable: false
name: review-pr
description: "[Gateflow] Conduz o ciclo de revisão de uma PR já aberta — lê a revisão do CI e a humana, verifica cada achado, corrige o que é real e responde — carregando só o diff, o corpo da PR e os achados."
argument-hint: "<número da PR (ou vazio, para a PR da branch atual)>"
context: fork
background: false
---

> **Antes de começar** leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md`; onde divergir deste texto, valem as regras.

> **Plugin gateflow.** Raiz do plugin (`<RAIZ>` nos arquivos de apoio): `${CLAUDE_PLUGIN_ROOT}`. Skills e agentes citados aqui são os do plugin: use o prefixo `gateflow:` (ex.: `/gateflow:evidence`, agente `gateflow:ui-tester`). `docs/`, `.github/` e `temp/` são do repositório em que você está. Correção de processo vai na pasta fonte do plugin, nunca na cópia instalada.


Conduza o ciclo de revisão da PR $ARGUMENTS (sem número: a PR da branch atual, via
`gh pr view --json number,title,url`) até ela estar pronta para o merge do dono do repositório —
**nunca mergeie**.

O ciclo pós-PR é a fase mais longa de uma issue e a que menos precisa de contexto: ele precisa do
diff, do corpo da PR e do achado do revisor — não dos relatórios de auditoria, das leituras de
arquivo nem das saídas de teste que produziram o código.

Por isso esta skill **roda isolada**: sem o histórico da conversa e sem perguntar direto ao dev.

**Projeto sem revisão por IA no CI:** os achados vêm das pessoas e dos checks; pule o diagnóstico da
revisão do CI (passo 1) e siga o resto do ciclo.

## Contexto que você carrega (e só ele)

1. `gh pr view <n> --json title,body,headRefName,reviews,statusCheckRollup` — o contrato entregue.
2. `gh pr diff <n>` — o que está em revisão.
3. `${CLAUDE_PLUGIN_ROOT}/skills/implementation-workflow/SKILL.md` **seções 6, 7, 8 e 9** — como diagnosticar a
   revisão do CI, verificar achado, corrigir e responder. Leia o core inteiro só se precisar reabrir
   o gate de teste (seção 5); `references/front.md` só se o achado for de front.
4. A issue (`gh issue view`) apenas quando o achado questionar o **contrato** (critério de aceite),
   não para achado de código.
5. `temp/plano-<issue>.md`, quando existir (aqui ou em outro worktree): o cabeçalho e `## Decisões`.
   Atualize-o quando o estado mudar.

Não releia a implementação para "se situar" — o diff é a fonte de verdade do que foi entregue.

## O ciclo

1. **Diagnostique o estado real do CI antes de reagir** (seção 6): `gh run list --branch <branch>
   --limit 3 --json headSha,conclusion` para saber se existe achado pendente de um push anterior, e
   `gh run view <id> --json jobs` para saber qual *step* falhou. Step que posta a revisão pulado é
   falha de infra (reproduza com **um** agente, com o prompt do job); job vermelho com a revisão em
   `gh pr view --json reviews` costuma ser só o pedido de mudanças.
2. **Verifique cada achado antes de agir** — rode o experimento, compare com o padrão de referência,
   descarte falso positivo com evidência. Não corrija só porque a IA disse (seção 6).
3. **Antes de considerar um achado resolvido, procure o mesmo padrão na branch inteira** — achado
   pontual costuma ser padrão repetido (seção 9).
4. **Corrija o que é real e está no escopo**, relendo o texto exato da restrição antes de descartar
   qualquer coisa como "fora de escopo". Comentário que viola o guia: **remova** a frase, quando não
   for essencial.
5. **Reabra só o gate que a correção exige**: correção puramente textual (comentário/docstring/
   vocabulário, confirmada por `git diff --stat`) roda só lint e tipos. Correção com linha executável
   roda os testes no escopo do diff (seção 5) — nunca a suíte inteira por reflexo.
6. **Commit novo (nunca amend), push, e leia a rodada que esse push abriu** antes do próximo commit.
7. **Sugestão não-bloqueante vira comentário na PR**, não issue nova — issue só com pedido explícito
   do usuário ou depois de perguntar (seção 10).
8. **Se o corpo da PR não descreve mais o diff** (correções mudaram a entrega), reescreva o corpo
   antes que um revisor gaste um round inteiro apontando isso, mantendo as seções `## Acompanhamento`,
   `## Pendências` e `## Evidência` e pondo em dia `## Decisões e desvios` (`rules.md`, "Decisões").
   Enquanto a PR muda, vale o rascunho (`rules.md`, "Fechamento", item 4).

## Onde você para

Quando não houver achado pendente e o CI estiver verde, feche as pendências no corpo da PR
(`rules.md`, "Fechamento", item 6; os links e o `evaluate` são de quem chamou), tire a PR do rascunho
se nenhuma resposta que a afete está em aberto e **pare e reporte** — resumo do que foi corrigido, do
que foi mantido de propósito e com que justificativa, e o estado dos checks. O merge é decisão do
dono do repositório; o fluxo do agente termina na PR pronta, nunca no merge.

O que a regra de decisões manda perguntar (`rules.md`, "Decisões"; aí entram a ação destrutiva fora
do fluxo, como reset, force-push ou apagar branch, e a etapa que não pode rodar), e o que pede sim do
dev (issue nova, mudança do contrato), **não é executado, nem o que depende dele** (sem o gate que a
correção exige, não há commit nem push): siga só com o que for independente, anote a pergunta em
`## Decisões` do plano e leve-a no relatório.

O relatório termina com o bloco **Para quem chamou**, que traz:
- as perguntas, cada uma inteira, para repassar ao dev (a resposta vai para o plano antes de uma nova
  chamada);
- a lição que a revisão deixou, se houver, com o texto exato (seção 8 do core): você não a grava; quem
  chamou mostra ao dev e só com o sim grava, commita e envia;
- o estado do título, com o nome da tabela de `${CLAUDE_PLUGIN_ROOT}/references/session-states.md` (leia-a antes
  de escrever o bloco). Não troque o título: quem troca é quem chamou;
- as decisões sobre os achados do revisor, quando ele rodou (`<número>: aceito|descartado · <o que foi
  achado> · <o que foi feito ou o motivo>`), para quem chamou gravá-las com `checks.py decisao`
  (`implementation-workflow` §6).
