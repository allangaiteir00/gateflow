# Regras do fluxo

Valem para toda skill e todo agente do gateflow. Onde o repositório tiver regra escrita diferente, vale a do repositório; avise o dev da diferença.

## Modo da tarefa
Descubra o modo antes de começar (`references/modes.md`): **GitHub** (padrão) ou **Local (MVP)**.

## Antes de sugerir ou começar uma tarefa
- Consulte **na hora**; não reaproveite lista de antes.
- Rode `python <plugin>/tools/checks.py task <issue>`: responsável, estado, PR e branch já existentes.
- Com outra pessoa, ou com PR aberta de outra pessoa: pare e avise. PR sua já aberta: é retomada; confirme com o dev.
- **Uma tarefa por pasta**: rode `python <plugin>/tools/preflight.py`; com aviso de mudança sem commit ou de outra sessão na pasta, mostre ao dev antes de seguir. Se for de outra tarefa, trabalhe num worktree próprio (`git worktree add ../<nome> -b <branch> <base>`) e não leve, commite nem descarte o que é dela.

## Antes de planejar
- Número repetido (migration, ADR): veja os arquivos das PRs abertas (`gh pr list --json number,files`) e avise antes de escrever código.
- **Base do projeto**: `develop` quando existir; sem ela, a branch principal. A branch sai dela atualizada e a PR volta para ela.

## Antes de abrir PR
- Rode `python <plugin>/tools/checks.py pr --issue <n> --body-file <arquivo>`. Antes da evidência ele sempre bloqueia. O hook do `gh pr create` confere o mesmo arquivo: escreva-o num comando anterior e passe o caminho literal.
- Com revisão por IA no CI que não faz a de segurança, rode antes da evidência o passo de segurança (`implementation-workflow` §6).

## Paradas
- **"implemento?"** depois do plano. Plano aprovado não é autorização para codar.
- **"pode abrir"** depois da evidência. Esse sim vale para o push e a PR; não peça de novo no chat. O hook do plugin ainda pede confirmação no app, e a negativa dele se resolve, não se contorna.

## Depois de abrir a PR
- Ligue o Auto-fix da sessão sem perguntar, quando a ferramenta existir. Nunca ligue auto-merge nem faça merge.

## Publicar
- Só publique onde o dev pediu. Mensagem para uma pessoa só com pedido explícito.
- Comentário curto, que diga o que foi feito. Um aviso não pode parecer bloqueio quando não é.
- SQL em produção: antes de comentar, confirme que o deploy não resolve sozinho; se precisar mesmo, registre a necessidade e o arquivo.

## Testes longos
- Antes de rodada longa, diga o que vai rodar e quanto deve levar.
- Dados de teste: banco reduzido. Nunca remova o limite de tempo de consulta para "fazer passar".

## Agentes
| Agente | Quando |
|---|---|
| `gateflow:issue-auditor` | antes do plano, se a issue citar dependências ou mais de 6 arquivos de referência |
| `gateflow:ux-designer` | tela, componente, PDF, e-mail ou planilha nova, antes do front |
| `gateflow:ui-tester` | qualquer front alterado, antes da evidência |

Sem revisão por IA no CI (inclui o modo Local), a revisão do diff é o `/code-review` do Claude Code,
chamado como diz o `implementation-workflow` §6.

Se um agente obrigatório não rodar, diga qual e por quê na evidência.

## Fechamento (confira item por item)
1. Evidência em `temp/evidencia/evidencia-<n>/RESUMO.md`, versionada depois do "pode abrir" e
   visível no corpo da PR: seção `## Evidência` de `tools/evidencia_pr.py` (link absoluto e prints
   embutidos no commit da evidência).
2. Comentário na PR com o que foi testado e o que não foi.
3. **Pendências**, antes de dizer que o merge é do dev: o que sobra para depois dele vai na seção
   `## Pendências` do corpo da PR, uma caixa por item; sem item, `Nenhuma`.
   - `- [ ] <tipo> · <agente|dev> · <o que fazer> · depois de #N`. Tipo: conferência, espera,
     tarefa sugerida, decisão ou ação do dev.
   - `depois de #N` só quando o item espera uma issue ou PR; outra condição vai escrita no item.
   - Item que surgir depois, mesmo com a PR mergeada, entra no mesmo corpo
     (`gh pr edit <n> --body-file`), mantendo o resto.
   - Marque a caixa só com o item feito, com o resultado na linha (o dev pode marcar à mão). Caixa
     fora da seção não conta.
   - Modo Local: a mesma seção em `temp/pendencias/T<nnn>.md` da pasta principal (a primeira do
     `git worktree list`), nunca no worktree; se o git não ignorar `temp/` ali, ponha no `info/exclude`.
4. Entregue os links da PR e do comentário.
5. Ofereça `/gateflow:evaluate`.

Não há aviso de contexto nem de troca de sessão neste fluxo.
