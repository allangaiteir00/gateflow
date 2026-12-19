---
user-invocable: false
name: implement-issue
description: "[Gateflow] Implementa uma issue do GitHub seguindo o fluxo local (${CLAUDE_PLUGIN_ROOT}/skills/implementation-workflow/SKILL.md) do zero até a PR, parando para aprovação no plano e na evidência."
argument-hint: <número da issue>
---

> **Antes de começar** leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md`; onde divergir deste texto, valem as regras.

> **Plugin gateflow.** Raiz do plugin (`<RAIZ>` nos arquivos de apoio): `${CLAUDE_PLUGIN_ROOT}`. Skills e agentes citados aqui são os do plugin: use o prefixo `gateflow:` (ex.: `/gateflow:evidence`, agente `gateflow:ui-tester`). `docs/`, `.github/` e `temp/` são do repositório em que você está. Correção de processo vai na pasta fonte do plugin, nunca na cópia instalada.


Implemente a issue #$ARGUMENTS deste repositório seguindo
`${CLAUDE_PLUGIN_ROOT}/skills/implementation-workflow/SKILL.md` — leia o **core** inteiro antes de começar. Ele
já contém as convenções de auditoria, planejamento, branch, migrations, gate de CI e
auto-revisão; não repita aqui o que já está lá.

Os arquivos de `implementation-workflow/references/` carregam **sob demanda**, nunca por rotina:
`front.md` só se a issue tocar front, `gate-detalhado.md` só quando o sintoma do gate aparecer,
`django.md` só em projeto com `manage.py`.
O plano é `temp/plano-<issue>.md` (seção 2 do core). Já existindo aqui ou em outro worktree (`git
worktree list`; o aviso do início da sessão dá o caminho), é **retomada** (seção 0 do core):
releia-o, com as seções do core e da referência que valem para a fase (em correção de bug, também
`${CLAUDE_PLUGIN_ROOT}/references/bug-fix.md`), e pule a auditoria e o plano já feitos.
Conferência do projeto ainda sem resultado neste código vem antes da evidência (seção 5 do core).

**Título da sessão (sempre).** Siga a seção 3 de `${CLAUDE_PLUGIN_ROOT}/commands/start.md`, mesmo
quando esta skill for chamada sem passar pelo `/gateflow:start`: `<estado> · #<issue> · <título curto>`,
com `set_session_title` (carregue com ToolSearch se precisar) a **cada mudança de fase**, inclusive em
🔴 Blocked e ao retomar. As trocas de título marcam as etapas da tarefa: uma que ficou sem troca não se
recupera depois.

**Ao iniciar, antes da auditoria** (na retomada, o título é o do estado registrado):
1. Ponha o título em ⚪ Planning.
2. Atribua a issue a mim: `gh issue edit $ARGUMENTS --add-assignee @me`.

Audite a issue contra o código real, mande o resumo (`rules.md`, "Paradas"), escreva o plano (seção 2 do core) e **pare e pergunte
"implemento?"** (na fila, não há essa pergunta: `rules.md`, "Paradas"). Com o sim, siga numa passada só, sem parar para confirmar cada commit: branch a
partir da base do projeto atualizada, implementação, migrations, testes, gate local (comandos do
projeto, escopo tirado do diff — seção 5 do core) e a seção 6 do core: sem revisão por IA no CI, a
revisão do diff; com ela e sem a de segurança, o passo de segurança.

**A passada para na evidência, não na PR.** Fechado o gate, rode `/evidence` e **pare**: ela
monta `temp/evidencia/evidencia-<issue>/RESUMO.md` (o que foi feito, os desvios, os prints que ajudam
a entender, o que o gate provou e o corpo da PR pronto). Eu reviso a evidência e decido:
**aprovo ou não** seguir para a PR. Sem o meu "pode abrir", nada de PR. A mensagem da parada é a de `rules.md`, "Paradas".

**Depois do "pode abrir":**
1. Versione a evidência e abra a PR contra a base do projeto com ela **visível no corpo**:
   - grave em `docs/licoes.md` só as lições que a evidência mostrou, como o dev as deixou (seção 8
     do core), deixe o `RESUMO.md` com o mesmo texto e leve o arquivo no commit abaixo (no modo
     Local, no commit final);
   - copie `temp/evidencia/evidencia-<issue>/` para a pasta versionada (a que o processo do
     projeto definir; sem definição, `docs/evidencias/<issue>/`), commite (`docs: evidência da issue
     #<issue>`) e faça o push;
   - gere a seção com `python ${CLAUDE_PLUGIN_ROOT}/tools/evidencia_pr.py <pasta>` e ponha no corpo,
     no lugar da seção `## Evidência`: link absoluto para o `RESUMO.md` e os prints embutidos, no
     commit da evidência. Caminho como texto (`temp/…`, `docs/…/RESUMO.md`) não abre na PR;
   - antes do `gh pr create`, escreva o corpo em `temp/corpo-pr-$ARGUMENTS.md` (ao lado do plano), rode `python
     ${CLAUDE_PLUGIN_ROOT}/tools/checks.py pr --issue $ARGUMENTS --body-file temp/corpo-pr-$ARGUMENTS.md`
     e resolva os bloqueios. O `gh pr create` vai em outro comando, com esse caminho por extenso: o
     portão confere o arquivo antes de a linha rodar e não lê variável (`$TEMP/…`);
   - commit novo na pasta depois da PR aberta (medição, link da PR): rode o `evidencia_pr.py` de novo
     com `--pr <n>`.
2. Comente na PR o que foi testado e o que não foi.
3. Rode a revisão com a skill `/review-pr <n>` — o ciclo de revisão (a do CI, quando existir, e a
   humana) até não haver achado pendente e o CI estar verde.
4. **Revisão aprovada** (CI verde, sem achado pendente): feche as pendências (`rules.md`,
   "Fechamento"; o que surgir depois entra lá, mesmo com a PR mergeada), rode o `/gateflow:evaluate`
   aqui, na conversa principal, e pare. O merge não é seu. Lição que a revisão deixou vai nesse
   relatório com o texto exato: grave, commite e envie só com o sim, com a PR ainda aberta (mergeada,
   por branch nova), e volte ao passo 3.
Antes de encerrar, deixe no plano um **registro das decisões** — o que divergiu da
issue e por quê, o que foi mantido de propósito, o que ficou fora de escopo. Esse registro alimenta o
corpo da PR (seção 8) e sobrevive a um resumo do contexto; sem ele, a fase seguinte reconstrói tudo
de memória.

Fora dessas duas paradas, só me interrompa pelo que a regra de decisões manda perguntar (`rules.md`,
"Decisões"). Ação destrutiva fora do fluxo (reset, force-push, apagar branch) e etapa que não pode
rodar (seção 1 do core) entram aí: nunca registre o pulo só na evidência.
