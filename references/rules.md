# Regras do fluxo

Valem para toda skill e todo agente do gateflow. Onde o repositório tiver regra escrita diferente, vale a do repositório; avise o dev da diferença. Predefinição do dev no `~/.claude/CLAUDE.md` (ex.: "antes da PR, conferir os guias da equipe") é cumprida na etapa que ela nomeia e entra no plano; não pula parada nem passa por cima de "Decisões".

## Reaproveitar (qualquer etapa, branch e worktree)
- Antes de fazer, procure o que já existe: os guias do projeto e as skills de `.claude/skills` e `~/.claude/skills` (`Grep` por `^description:`, com `-A 2`, nos `SKILL.md`), sem esperar o dev citar o nome. Script guardado: rode sem abrir; leia só se falhar. Usou uma de `~/.claude/skills`: atualize o `Funcionou em:`; nas demais, e na que falhar, proponha a mudança. Gravação barrada: diga na entrega, sem contornar.
- Ao entregar, se um pedido parecido (outro item, outro assunto) refaria os mesmos passos ou a mesma descoberta, **termine a resposta perguntando** se guarda e onde (padrão `~/.claude/skills/<nome>/`; na fila, vira pendência): caso que pede julgamento vira skill; passos fixos, script dentro dela. Comando único já documentado não paga a guarda. Nada é criado sem o sim.
- A skill tem `description` de uma linha, o projeto no nome se for só dele, `Nasceu em:` e `Funcionou em:`; o corpo diz o comando e o que olhar se falhar, e o script imprime o resumo, sem reler arquivos. Vai para `.claude/skills` do projeto só a pedido, por PR, sem segredo, dado pessoal, nome de cliente ou caminho da máquina.

## Modo da tarefa
Descubra o modo antes de começar (`references/modes.md`): **GitHub** (padrão) ou **Local (MVP)**.

## Antes de sugerir ou começar uma tarefa
- Consulte **na hora**; não reaproveite lista de antes.
- Rode `python <plugin>/tools/checks.py task <issue>`: responsável, estado, PR e branch já existentes.
- Com outra pessoa, ou com PR aberta de outra pessoa: pare e avise. PR sua já aberta: é retomada; confirme com o dev.
- **Uma tarefa por pasta**: rode `python <plugin>/tools/preflight.py`; com aviso de mudança sem commit ou de outra sessão na pasta, mostre ao dev antes de seguir. Se for de outra tarefa, trabalhe num worktree próprio (`git worktree add ../<nome> -b <branch> <base>`) e não leve, commite nem descarte o que é dela.

## Antes de planejar
- Número repetido (migration, ADR): veja os arquivos das PRs abertas (`gh pr list --json number,files`) e avise antes de escrever código.
- **Base do projeto**: `develop` quando existir; sem ela, a branch principal. A branch sai da `origin/<base>` depois do `git fetch` (nunca da local, que pode estar
  atrasada) e a PR volta para ela.
- **Tarefa que depende de outra em PR aberta** pode começar: a branch recebe por merge a da anterior e a PR diz de quais
  depende; o merge vai na ordem, anterior primeiro. Anterior fechada sem merge: pare.

## Antes de abrir PR
- Rode `python <plugin>/tools/checks.py pr --issue <n> --body-file <arquivo>`. Antes da evidência ele sempre bloqueia. O hook do `gh pr create` confere o mesmo arquivo: escreva-o num comando anterior e passe o caminho literal.

## Decisões
O plano diz o objetivo da tarefa e o que conta como perda nela. Cabendo em duas linhas, vale a de baixo.

| Situação | A IA | Onde aparece |
|---|---|---|
| Serve ao objetivo, sem perda, e dá para desfazer | decide | "Decisões tomadas" na PR |
| Conferência que é só rodar (CI, evaluate, teste antes ou depois do merge, registro), dentro do teto | roda sem perguntar | resultado na conversa e na PR |
| Um único caminho cumpre a tarefa, mesmo com perda ou diferente da issue, e dá para desfazer | faz | "Desvios" no topo da PR e uma linha na conversa |
| Há perda (desempenho, comportamento, escopo, custo) e existe alternativa | pergunta antes, com recomendação | na conversa, com as opções |
| Fora do objetivo da tarefa | não faz | "Acompanhamento" na PR |
| Irreversível, público, segredo, gasto acima do teto, dado legal ou de identidade, pular etapa do fluxo | pergunta sempre | na conversa |

- **Teto:** cerca de US$ 1 e 10 minutos por conferência; o projeto pode fixar outro no `CLAUDE.md` ou num guia. Custo dentro dele não conta como perda.
- **A pergunta vai inteira na conversa:** o que é, as opções, a recomendação e a perda de cada uma. Apontar um arquivo não é perguntar. Decisão, achado ou tarefa citados pelo número vão sempre com o resumo (o que é e o que ficou decidido), na conversa também.
- O que uma parada já autorizou não se pergunta de novo, e a aprovação que o fluxo já pede (visual, lição, issue nova) continua. Push, corpo e comentário que o fluxo prevê numa PR já aberta não contam como público. O merge é sempre do dev.
- **Única exceção ao "público pergunta sempre":** sinal de problema do `evaluate` vira issue do plugin sem pergunta, só na máquina de quem o mantém (`~/.gateflow/registro.json`; sem o arquivo, nada é enviado). Quem monta é `tools/registro.py`, sem texto livre nem dado do projeto, com limite por tarefa. Issue com texto livre, correção e PR seguem pedindo o sim.
- O plano guarda em `## Decisões` o que divergiu da issue e por quê, o que foi mantido de propósito e o que ficou fora: é o que alimenta o corpo da PR.
- Na PR, `## Decisões e desvios` (**Desvios**, com o risco aceito, depois **Decisões tomadas**) vem logo abaixo do `Closes`, e `## Acompanhamento` lista o que ficou fora do objetivo. Sem PR (modo Local), vão na evidência.

## Paradas
O chat mostra pouco: o detalhe fica no plano e na evidência. Link que não abre para o dev, envie o arquivo. Fora das paradas, só interrompa pelo que "Decisões" manda perguntar; ação destrutiva fora do fluxo (reset, force-push, apagar branch) e etapa que não pode rodar entram aí.
- **Resumo antes do plano** (na fila, não). **Tarefa pequena não tem resumo:** meça primeiro pela exceção de `implementation-workflow` e, cabendo nela, o chat leva só o plano curto. Nas demais, lidos a tarefa e o código, mande no chat `Problema`, `Quem sofre`, `Como vai ficar` (com um exemplo), `Por que agora` e `O que não sei`, uma ou duas frases cada, em português simples, sem nome de arquivo, de função ou de código. Não é parada: o dev corrige quando quiser, e o pedido vago segue `pedido-em-texto.md`. Falta informação que muda a entrega: acrescente `Para colar na tarefa:` e, em citação (`>`), a pergunta para quem abriu a tarefa, completa por si só e sem a sua recomendação.
- **"implemento?"** depois do plano. Plano aprovado não é autorização para codar. Depois do resumo vão três coisas, em até 10 linhas: a conclusão numa frase, o link do plano e a pergunta. Nem passos, nem arquivos ou camadas: quem quiser ver abre o plano. A decisão que "Decisões" manda perguntar vai inteira, mesmo passando. Tarefa ainda em rascunho vai junto, em arquivo.
- **"pode abrir"** depois da evidência. A mensagem traz o resultado, o que não foi testado, o que falta decidir (lição proposta com o texto), uma linha por desvio e o link da página da evidência (`evidencia_html.py`). Esse sim vale para o push e a PR; não peça de novo no chat. O hook do plugin ainda pede confirmação no app, e a negativa dele se resolve, não se contorna.
- **Na fila** (o pedido da tarefa diz "Modo fila"; anote `- Modo: fila` no cabeçalho do plano) não há "implemento?". Antes do "pode abrir", pare só se houver o que escolher, se "Decisões" mandar perguntar ou se a issue estiver errada na base; desvio de caminho único segue e vai para a PR. Grave a parada em `Parada pendente` (`pode abrir`, escrito assim, só sem nada a escolher) e termine com o relatório de `references/parada-da-fila.md`, que você **lê antes de escrever**: nada antes dos títulos `## Pediu`, `## Entregou`, `## Etapas` (só em "pode abrir"), `## Evidência`, `## Você decide` (com os desvios e, havendo, a lição proposta) e `## Detalhes`. Só o que vem antes de "Detalhes" chega ao dev, em linguagem simples. O "pode abrir" chega retomando a sessão, depois da confirmação dele no `gerente.py abrir`.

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
| `gateflow:issue-auditor` | antes do plano, se a issue citar dependências ou mais de 6 arquivos de referência; não na tarefa pequena (`implementation-workflow`) |
| `gateflow:ux-designer` | tela, componente, PDF, e-mail ou planilha nova, antes do front |
| `gateflow:ui-tester` | qualquer front alterado, antes da evidência |

Sem revisão por IA no CI (inclui o modo Local), a revisão do diff é o `/code-review` do Claude Code,
chamado como diz o `implementation-workflow` §6.

Se um agente obrigatório não rodar, diga qual e por quê na evidência.

## Fechamento: depois do "pode abrir" (confira item por item)
1. Evidência em `temp/evidencia/evidencia-<n>/RESUMO.md`. Grave em `docs/licoes.md` só as lições que ela mostrou, como o dev as deixou, com o mesmo texto no `RESUMO.md`. Copie a pasta para a versionada (a do processo do projeto; sem definição, `docs/evidencias/<n>/`), commite junto da lição (`docs: evidência da issue #<n>`) e faça o push. No modo Local não há PR: tudo vai no commit final.
2. PR contra a base do projeto, com a evidência **visível no corpo**: seção `## Evidência` de `python <plugin>/tools/evidencia_pr.py <pasta>` (link absoluto e prints embutidos no commit da evidência; caminho como texto não abre na PR). Escreva o corpo em `temp/corpo-pr-<n>.md`, rode `checks.py pr` ("Antes de abrir PR") e só então `gh pr create`, em outro comando, com o caminho por extenso: o portão lê o arquivo antes de a linha rodar e não lê variável. Commit novo na pasta com a PR aberta: rode o `evidencia_pr.py` de novo com `--pr <n>`.
3. Comentário na PR com o que foi testado e o que não foi.
4. Ligue o Auto-fix da sessão sem perguntar, quando a ferramenta existir. Nunca ligue auto-merge nem faça merge. PR que ainda vai mudar, ou que espera resposta que a afeta, fica em rascunho (`gh pr ready <n> --undo`) e volta com `gh pr ready <n>` quando isso passa, ou antes de um push cuja revisão ou check do CI ignore rascunho; onde o plano do GitHub não permitir rascunho, avise o dev.
5. `/review-pr <n>` (a revisão do CI, quando houver, e a humana) até não haver achado pendente e o CI estar verde.
6. **Pendências**, antes de dizer que o merge é do dev: rode a conferência dentro do teto que já
   pode rodar e pergunte a decisão que muda a PR (`Decisões`); nenhuma das duas fica para depois. O que
   sobra para depois do merge vai na seção `## Pendências` do corpo da PR, uma caixa por item; sem
   item, `Nenhuma`.
   - `- [ ] <tipo> · <agente|dev> · <o que fazer> · depois de #N`. Tipo: conferência, espera,
     tarefa sugerida, decisão ou ação do dev.
   - `depois de #N` só quando o item espera uma issue ou PR; outra condição vai escrita no item.
   - Item que surgir depois, mesmo com a PR mergeada, entra no mesmo corpo
     (`gh pr edit <n> --body-file`), mantendo o resto.
   - Marque a caixa só com o item feito, com o resultado na linha (o dev pode marcar à mão). Caixa
     fora da seção não conta.
   - Modo Local: a mesma seção em `temp/pendencias/T<nnn>.md` da pasta principal (a primeira do
     `git worktree list`), nunca no worktree; se o git não ignorar `temp/` ali, ponha no `info/exclude`.
7. Entregue os links da PR e do comentário.
8. Rode `/gateflow:evaluate` na conversa principal (é conferência, `Decisões`) e pare: o merge é do dev. Lição que a revisão deixou vai nesse relatório com o texto exato: grave, commite e envie só com o sim, com a PR ainda aberta (mergeada, por branch nova), e volte ao item 5.

Não há aviso de contexto nem de troca de sessão neste fluxo.
