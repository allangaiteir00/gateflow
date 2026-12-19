# Arquitetura

Como as peças do plugin se ligam e o que vale quando duas dizem coisas diferentes. O repositório é o plugin e o marketplace que o distribui ([ADR 0001](decisions/0001-repositorio-como-marketplace.md)); branches e versão estão no [guia de PR](conventions/pr_guide.md) e no [ADR 0002](decisions/0002-develop-e-versao-na-liberacao.md).

Quase tudo é instrução em Markdown, que o modelo lê e segue. Só `tools/` é código; `hooks/hooks.json` diz quando o Claude Code roda uma ferramenta sozinho.

## Peças
| Peça | Onde | Quem aciona |
|---|---|---|
| comando `start` | `commands/start.md` | o dev: é a entrada do fluxo |
| comando `fila` | `commands/fila.md`, que só opera `tools/gerente.py` | o dev |
| skills do dev: `assess-project`, `setup-project`, `evaluate` | `skills/<nome>/SKILL.md` | o dev |
| skills internas: `implement-issue`, `evidence`, `review-pr` | `skills/<nome>/SKILL.md` | o fluxo (`user-invocable: false`) |
| `implementation-workflow` | `skills/implementation-workflow/` | ninguém invoca: o comando e as skills internas mandam lê-la |
| agentes | `agents/` | o fluxo, quando o caso aparece |
| referências comuns | `references/` | comando e skills, que mandam ler |
| ferramentas | `tools/` | o fluxo manda rodar; `verifica.py` é do CI e de quem desenvolve o plugin |
| hook `SessionStart` | `hooks/hooks.json`, que roda `tools/retomada.py`, que solta `tools/avalia_terminadas.py` | o Claude Code, em sessão nova, retomada, `/clear` e depois de um resumo do contexto |
| hook `PreToolUse` | `hooks/hooks.json`, que roda `tools/portao.py` | o Claude Code, antes de cada comando do `Bash` ou do `PowerShell` |

| Agente | Quando | Modelo |
|---|---|---|
| `issue-auditor` | antes do plano, se a issue citar dependências ou mais de 6 arquivos de referência | `sonnet` |
| `ux-designer` | superfície nova (tela, documento, e-mail), antes do front | o da sessão |
| `ui-tester` | front alterado, antes da evidência | `sonnet` |

## O caminho de uma tarefa
```mermaid
flowchart TD
    S["/gateflow:start"] --> P["rules.md, preflight.py<br/>modes.md, checks.py task"]
    P --> I["implement-issue<br/>lê implementation-workflow"]
    P -->|pedido vago| D["perguntas e rascunho da tarefa"]
    D -->|crio?| I
    I --> A["auditoria e plano<br/>issue-auditor"]
    A -->|implemento?| C["branch e código<br/>ux-designer antes do front"]
    C --> G["gate local<br/>ui-tester se houver front"]
    G -->|sem revisão por IA no CI| R["revisão local<br/>/code-review em subagente"]
    R --> E["evidence"]
    G -->|revisão no CI sem a de segurança| S2["segurança<br/>checks.py seguranca"]
    S2 --> E
    G -->|revisão no CI com a de segurança| E
    E -->|pode abrir| V["evidência versionada e enviada<br/>evidencia_pr.py, checks.py pr"]
    V --> PR["PR e comentário"]
    PR --> RP["review-pr até não haver pendência"]
```

- **Duas paradas:** "implemento?" depois do plano e "pode abrir" depois da evidência; na fila, só a segunda ([ADR 0009](decisions/0009-uma-confirmacao-para-abrir-a-pr-na-fila.md)). O merge nunca é do fluxo. Fora delas, o que a IA decide, o que pergunta e onde cada decisão aparece sai de `rules.md` ("Decisões").
- **Pedido em texto** (`start.md` §2, `references/pedido-em-texto.md`): o vago ganha perguntas, o rascunho da tarefa e uma parada a mais, antes de criá-la; no claro, o rascunho vai com o plano e o "implemento?" pede também o sim para criar. O rascunho segue o template do projeto ou o esqueleto de [doc-templates](../references/doc-templates.md).
- **Modo Local (MVP):** a tarefa é um arquivo, não há PR e a entrega é um commit ([modos](../references/modes.md)).
- **Retomada:** o plano e as decisões ficam em `temp/plano-<issue>.md`. O hook procura os planos em todos os worktrees do repositório e põe no contexto um resumo do da branch atual ou, sem ele, uma linha para cada uma de até três tarefas em andamento mexidas nos últimos 30 dias; sem tarefa a mostrar, não diz nada. Como retomar está no `implementation-workflow` §0.
- **Avaliação no início da sessão:** depois do aviso, o hook solta `avalia_terminadas.py` e termina sem esperar. Ele roda `evaluate.py --salva`, sem modelo, para a tarefa terminada que ainda não tem linha no `evaluations.jsonl`: plano com estado concluído, plano que a fila guardou ao limpar a tarefa entregue, ou plano de PR aberta com a branch já na base que o repositório conhece (sem `git fetch`). Até duas tarefas por início, uma por vez, cinco minutos cada e três tentativas por tarefa; sem linha gravada, a tarefa não fica avaliada. Os `sinais` ficam na linha; com o registro ligado (`~/.gateflow/registro.json`, só de quem mantém o plugin), ele roda o `registro.py` desse recorte, sem classificar: o sinal novo com regra fica pendente até a próxima avaliação com modelo. Sem o arquivo, nada sai da máquina.
- **Revisão local:** quando o projeto não tem revisão por IA no CI, quando a PR ainda não pode ser aberta ou a pedido do dev. É o `/code-review` do Claude Code, não um agente do plugin: um `general-purpose` em `sonnet` o chama ([ADR 0007](decisions/0007-revisor-e-seguranca.md)).
- **Sob demanda:** `references/bug-fix.md` só quando a tarefa é correção de bug (`start.md` §4): reproduzir e achar a causa antes do plano, teste que falha antes da correção. Do mesmo modo, `references/retomada-sem-plano.md` só quando falta o plano de uma tarefa já começada. Dentro de `implementation-workflow`, `references/front.md` entra se a issue tocar front, `references/django.md` se houver `manage.py`, `references/gate-detalhado.md` quando o sintoma aparecer e `ux-qa-flow.md` quando se quiser o diagrama.
- **Fora do caminho:** `assess-project` só lê e encaminha para `setup-project`, que cria o que o dev aprovar a partir de `references/doc-templates.md`. Os dois rodam `preflight.py`; `assess-project` roda também `context.py` e, se o dev quiser reduzir o contexto inicial, lê o roteiro em `skills/assess-project/references/`. `evaluate` roda `evaluate.py` e, a pedido, audita o processo; com `--estimar`, divide o pedido em tarefas e roda `estima.py`, que tira do `historico.jsonl` as faixas de custo e de tempo das tarefas entregues mais parecidas (a conta é do script, o modelo só divide) e diz o acerto das estimativas já comparadas; com `--comparar`, roda `historico.py` e `compara.py`, que confronta a estimativa gravada com o histórico das tarefas dela; na máquina de quem mantém o plugin, roda também `registro.py`, que leva os sinais disparados a issues ([ADR 0010](decisions/0010-sinal-vira-issue-sem-pergunta.md)) e mostra, pela versão do plugin, se o sinal corrigido voltou ([ADR 0011](decisions/0011-prova-de-que-o-sinal-parou.md)).
- **Fila de tarefas** ([ADR 0008](decisions/0008-como-a-fila-abre-tarefas.md), [ADR 0009](decisions/0009-uma-confirmacao-para-abrir-a-pr-na-fila.md)): `tools/fila.py` diz, sem modelo, quais tarefas de um escopo (epics e tarefas soltas) podem começar; lê o GitHub e o git, com `git fetch`, e só escreve o registro dele. `tools/gerente.py`, chamado pelo comando `fila`, faz o resto, também sem modelo: abre cada pronta num `claude -p` em worktree próprio (`/gateflow:start <n>`, um processo solto por turno), lê o cabeçalho do plano ao fim do turno e, durante ele, o `Estado`, a `Etapa` e o `Próximo passo` (o quadro), retoma com a resposta do dev, libera o push e a PR da que parou em "pode abrir" quando o dev confirma o `abrir` (no chat) ou o `abrir-hello` (de um programa, pelo Windows Hello: [ADR 0013](decisions/0013-liberar-pelo-painel-com-windows-hello.md)), deixa com ele a sessão que pediu para abrir (dali em diante só a mensagem dele a retoma, e só se ela não estiver aberta: [ADR 0012](decisions/0012-mensagem-retoma-a-sessao-que-o-dev-assumiu.md)), entrega à tarefa as mensagens que o dev envia por programa e devolve a conversa em JSON ([`conversa.md`](conversa.md)), roda as conferências do agente, confere o merge pelo GitHub e remove o worktree entregue quando nada se perde. O fim do `acompanha`, em segundo plano, é o que acorda o chat.

## Contratos entre peças
Mudar um lado sem o outro quebra o fluxo. No CI, só a ligação dos caminhos do plugin, o cabeçalho do plano e, na PR para a `main`, a seção do `CHANGELOG.md` são conferidos.

| Contrato | Quem escreve | Quem depende |
|---|---|---|
| Título `<estado> · #<issue> · <título curto>` (no modo Local, `T<nnn>`; sem número antes de a tarefa existir) | `start.md` §3, via `set_session_title` | `evaluate.py`: o tempo e os tokens por estado saem das trocas de título; precisa de um dos emojis conhecidos, do nome do estado e do `·` |
| Cabeçalho do plano `temp/plano-<issue>.md`: `Branch`, `Estado`, `Etapa`, `Etapas puladas`, `Parada pendente`, `Próximo passo` | `implementation-workflow` §2; `Etapa` e `Etapas puladas`, só na tarefa da fila, por `tools/etapa.py`, que só grava nome da lista fixa (Plano, Código, Testes, Verificação, Revisão, Evidência e Liberação) e marca a pulada | `retomada.py` lê esses campos; estado ✅ tira a tarefa do aviso; o teste dele lê o modelo da skill. `avalia_terminadas.py` usa a mesma leitura: a `Branch` é a que ele avalia, e o `Estado` diz se a tarefa terminou. `portao.py` usa a mesma leitura: só age com plano em andamento cuja `Branch` é a enviada, e tira a tarefa do nome do arquivo (`plano-T<nnn>` fica de fora). Exceção: com o `--head` em variável, pede a confirmação havendo tarefa em andamento no repositório. `gerente.py` lê `Estado`, `Etapa`, `Etapas puladas` e `Próximo passo` durante o turno, para o quadro, e `Parada pendente` ao fim de cada turno, e só o `abrir` destrava a escrita exatamente "pode abrir"; a `Branch` é a que ele libera. Em `gerente.json` ele guarda, por tarefa, `etapa` (nome da lista; vazio em plano antigo ou com nome de fora), `puladas` e `passo` (o que o quadro mostra), que ficam entre um turno e outro |
| `temp/passos-<issue>.json`, ao lado do plano: `passos` (`{etapa: [{texto, situacao}]}`, com a etapa da lista fixa e a situação `feito`, `fazendo` ou `falta`) e `relato` (`feito`, `testado`, `nao_testado`, `prova` e `quando`, ou nulo) | só na tarefa da fila, por `tools/etapa.py` (`--passos`, `passo` e `relato`): até 8 passos por etapa, 120 caracteres cada, e 300 por parte do relato; `implementation-workflow` §0 e `references/parada-da-fila.md` mandam gravar | `gerente.py` lê o arquivo durante o turno, sem imprimir nem acordar o chat, e ao fim dele, e guarda em `gerente.json`, por tarefa, `passos` e `relato` (sem o `quando`), no formato de `passos` e `relato` do `situacao.exemplo.json` do painel. O `relato` só vale se gravado no turno que acabou e some quando outro turno começa; arquivo que não dá para ler não muda o que estava guardado. O teste do `etapa.py` lê os dois textos e esta linha |
| Linhas `BLOQUEIO: ` e `aviso: ` e a saída 0 ou 1 do `checks.py pr` | `checks.py` | `portao.py` nega com os bloqueios e junta os avisos à confirmação; erro sem bloqueio vira confirmação que diz que não conferiu |
| Linhas `ACHADO`, `REVISÃO` e `DECISÃO <número>: aceito\|descartado` | o subagente da revisão escreve as duas primeiras, pelo prompt do `implementation-workflow` §6, que manda quem o chamou gravar a terceira com `checks.py decisao '<número>: aceito\|descartado · <achado> · <feito ou motivo>'` (texto escrito entre ferramentas pode não ser gravado no app) | `evaluate.py`: reconhece a revisão pela chamada da skill `code-review` no subagente, soma o custo do que ele abriu e tira o rendimento das linhas, as `DECISÃO` do texto da conversa principal ou da saída, sem erro, da chamada de terminal (`Bash` ou `PowerShell`) que rodou `checks.py decisao`, sozinho ou junto de outros comandos; sem o fecho, ou com a contagem que não bate, os achados não entram |
| Bloco **Para quem chamou** no relatório da `review-pr`, que roda isolada (`context: fork`) | `review-pr` | a conversa principal repassa as perguntas e a lição (que grava só com o sim), troca o título e grava as decisões com `checks.py decisao`: o `evaluate.py` só lê título e `DECISÃO` nela (o tempo e os agentes da skill isolada ele soma sozinho) |
| Formatos do app de desktop: `Started session … (session_id: local_…)`, os avisos `you started (local_…) … Its Claude Code session is <id>` e `The user started your proposal … as session local_…` no `<system-reminder>`, e `origin` e `turnOrigin` dos eventos | o app; não são contrato publicado | `evaluate.py --onda`: liga as sessões ao gerenciador e diz quem abriu cada turno; sem aviso, liga pelo texto do pedido, e o que não achar aparece contado no relatório |
| Campos da transcrição do Claude Code: `permissionDecision` no evento do resultado de ferramenta, `is_error`, `compact_boundary` com o evento `isCompactSummary` em seguida, e o texto que o plugin carrega (`Pasta do plugin: ` do `start.md`, `Base directory for this skill: …/skills/implement-issue`) | o Claude Code; não são contrato publicado | `evaluate.py`, pelos sinais de problema de `tools/sinais.py`: sem o campo, ou com marca e resumo que não batem, o sinal sai "não medido"; identificador ou conta que muda sobe o `formato` do registro |
| A linha `Registro de sinais: python "<registro.py>" --recorte <avaliado_em>`, e as linhas `classificar: <sinal> · …` | `evaluate.py --salva`, só com sinal disparado e `~/.gateflow/registro.json` válido; `registro.py` | a skill `evaluate` roda o comando da primeira e, nas segundas, escolhe a etiqueta e roda de novo com `--etiqueta <sinal>=confirmado\|a-validar` |
| Título `[sinal] <id> · <tipo>` e o texto ``Ocorrência `<12 hexadecimais>` `` no corpo e nos comentários da issue; o campo `numeros` de cada sinal do catálogo | `registro.py`; `sinais.py` | `registro.py`: acha por eles a issue do sinal e a ocorrência já registrada; só número com nome do catálogo sai da máquina |
| Comentário ``Correção na versão `X.Y.Z` `` na issue do sinal, e o trecho `· plugin <versões> ·` da linha da ocorrência ([ADR 0011](decisions/0011-prova-de-que-o-sinal-parou.md)) | `registro.py --correcao`, na liberação (`pr_guide.md`); `registro.py` | `registro.py`: marca como reincidência a ocorrência de versão posterior e, em `--situacao`, separa as ocorrências em antes e depois; só lê comentário de quem mantém o repositório |
| Linhas `intervalo: ` e `aviso: ` e a linha final `segurança: pede /security-review` ou `segurança: não pede` do `checks.py seguranca` ([ADR 0007](decisions/0007-revisor-e-seguranca.md)) | `checks.py` | `implementation-workflow` §6, só com revisão no CI sem a de segurança: com "pede" e contato externo no que ele apontou (ou dúvida), ou contato externo que as listas não viram, a skill `security-review` nesse intervalo, antes da evidência |
| A linha "Modo fila" no pedido da tarefa | `gerente.py` | `rules.md` ("Paradas") dispensa o "implemento?" e diz quando parar |
| Títulos `## Pediu`, `## Entregou`, `## Etapas`, `## Evidência` e `## Você decide` no texto final do turno que para na fila | a sessão da tarefa, pelo modelo de `references/parada-da-fila.md`, que `rules.md` ("Paradas") manda seguir | `gerente.py` repassa ao chat da fila só esses blocos, cortados, e guarda o texto inteiro em `temp/fila/<n>/parada-<turno>.md`; sem nenhum deles, repassa o começo do texto. No "pode abrir", imprime sempre as quatro etapas (testes, verificação, revisão local, evidência), com "pulada" na que falta. O teste dele lê o modelo |
| `gerente.py abrir <n>`, a marca `<pasta comum do git>/gateflow/abrir-<n>.json` (`sessao`, `turno`, `ramo`) e `GATEFLOW_ENVIO=<n>:<branch>:<base>` | `portao.py` grava a marca quando a linha vai à confirmação do `abrir`, lendo o `gerente.json` da fila que abriu a tarefa e a base no `fila.json` ao lado; `gerente.py` põe a variável no turno liberado | `gerente.py` só libera com a marca daquela parada; com a variável, `portao.py` deixa passar o `git push -u origin <branch>:<branch>` dessa tarefa e a PR dela contra a base |
| `gerente.py abrir-hello <n>` e as respostas de `hello.confirma` (`confirmado`, `cancelado`, `indisponível`, `sem resposta`, `erro`) | `tools/hello.py` pede a janela do Windows Hello e lê a resposta; não lê variável, opção nem arquivo | `gerente.py` só libera com `confirmado` e com a mesma sessão, turno e branch de antes da janela, sem usar a marca; `portao.py` nega o comando dentro do Claude Code |
| A `chave` da linha de `tipo` `branch` do `evaluations.jsonl`: `branch\|dia\|sessões\|projeto`, o projeto como a pasta principal normalizada | `evaluate.py --salva` | `avalia_terminadas.py`: com a branch e o projeto na chave, a tarefa já foi avaliada; ele repete a normalização da pasta |
| O assunto `Merge pull request #<n> from <dono>/<branch>` do commit de merge na base, e a pasta `evidencia`, `evidencias` ou `evidencia-<n>` no caminho do arquivo | o GitHub, no merge da PR; `evidence` | `historico.py`: acha por ele a entrega da branch e mede o tamanho em `M^1..M`; arquivo de evidência não conta linha. Merge por squash ou avanço direto não é reconhecido: o tamanho fica não medido |
| `temp/evidencia/evidencia-<n>/RESUMO.md` | `evidence` | `checks.py pr` bloqueia sem o arquivo |
| Corpo da PR com `Closes #<n>` e link do `RESUMO.md` num commit | `evidencia_pr.py` gera a seção `## Evidência`; o link exige pasta commitada e enviada | `checks.py pr --body-file` confere os dois |
| Seção `## Pendências` do corpo da PR: caixas `<tipo> · <agente\|dev> · <o que fazer>`, ou `Nenhuma` (no modo Local, em `temp/pendencias/T<nnn>.md` da pasta principal) | o fluxo, pelo `rules.md` ("Fechamento"), do apêndice da `evidence` até depois do merge | `checks.py pr --body-file` bloqueia a seção ausente, vazia ou com caixa fora do formato; `fila.py` mostra as caixas abertas das PRs que entregaram, e `gerente.py` roda sozinho a `conferência · agente` com a espera cumprida; o arquivo do modo Local não é conferido |
| Número de migration ou ADR (`migrations/`, `decisions/`, `adr/`) | a tarefa | `checks.py pr` bloqueia número já usado por PR aberta |
| `docs/licoes.md` do projeto em uso, uma linha por lição, até 4 000 caracteres ([ADR 0005](decisions/0005-licoes-no-projeto.md)) | `implement-issue`, com o que o dev viu na evidência; na revisão da PR, só com o sim | o plano (`implementation-workflow` §1) e a conferência de convenções da revisão local (§6) leem; `checks.py pr` bloqueia a PR que o passa do limite |
| Base do projeto: `develop` quando existir | `rules.md` | `checks.py pr` e `fila.py` escolhem `develop`, `main` ou `master`, nessa ordem |
| Linhas `- **Bloqueada por:** #n`, `- **Evitar ao mesmo tempo:** #n` e `- **Para concluir:** #n` da issue (ou `nada`, `nenhuma`; o que vai entre parênteses não conta) | quem escreve a issue | `fila.py`: linha de bloqueio ou de conflito em outro formato deixa a tarefa fora das prontas, com aviso |
| Formato do JSON de fluxo e as `action` de `tools/ux-check/check.js` | o cabeçalho do `check.js` | `ui-tester` e `references/front.md` mandam rodar `check.js --flow` |
| Nome e pasta de cada guia do projeto em uso | `setup-project`, ou o dev | `preflight.py` (`GUIAS`) só dá "ok" ao que casa com os padrões; `start` e `assess-project` partem disso |
| Caminhos com `${CLAUDE_PLUGIN_ROOT}`, `<plugin>` ou `<RAIZ>` | todo Markdown | `verifica.py` falha se o arquivo citado não existir |
| Seção `## X.Y.Z` do `CHANGELOG.md` | a branch da versão | `verifica.py --base` a cobra com a versão nova; o job `liberar` do CI a usa como nota do release |
| Saída do `gerente.py`: uma linha por acontecimento, o quadro (`  #n · estado · etapa · há N min · …`, uma linha por tarefa rodando), as linhas `#n passou a <estado>` e `#n · etapa: <etapa>` do que mudou durante o turno, o bloco `lista:` (uma linha por tarefa do escopo: `[x]` concluída, `[~]` rodando, com o estado e a etapa, `[!] ⏸` com o dev e `[ ]` esperando), o resumo fixo do fim (`fila: <nome>`, `resumo: faltam N de T · C concluída(s)`, `rodando:`, `com você:` e `esperando:`, com `nada` na vazia), as linhas `Fila concluída` e `entregue: #n · título · PR` quando a fila termina, o pedido de rodar `acompanha`, as linhas `fila <nome>: <escopo> · acompanhamento …` quando há mais de uma fila e o comando não diz qual, a linha `título:` (`<emoji> · fila <nome> · C/T concluída(s) · rodando #n <estado> · com você #n (<motivo>) · esperando #n`) e a saída 1 ou 2 | `gerente.py` | `commands/fila.md`, que repassa, copia o bloco `lista:` para a lista de tarefas do app, quando a sessão tem a ferramenta, e não lê mais nada |
| Saída de `gerente.py situacao --json`: `versao`, `filas` (com `tarefas`) e `ilegiveis`, no formato de [`situacao.md`](situacao.md); o `estado` de cada tarefa é de lista fixa | `gerente.py`, só do que está gravado | o painel, fora deste repositório, feito sobre `docs/situacao.exemplo.json` dele: mudar campo aqui pede ajustar o exemplo lá e, se muda nome, tipo ou sentido, subir `versao` |
| `gerente.py mensagem <n> -` e a saída de `gerente.py conversa <n> --json` (`versao`, `mensagens`, `esperando`), no formato de [`conversa.md`](conversa.md) | `gerente.py`; a leitura, só do que está gravado | o painel, fora deste repositório: mudar nome, tipo ou sentido de campo pede subir `versao` e ajustar lá |
| Formatos do Claude Code: o evento `result` do `--output-format stream-json` (`subtype`, `is_error`, `result`, `total_cost_usd` acumulado por sessão) e os registros de sessão viva em `~/.claude/sessions` | o Claude Code; o segundo não é contrato publicado | `gerente.py`: sem resultado, a tarefa vai ao dev como interrompida; registro ilegível não segura a retomada nem a limpeza |

## O que fica fora do repositório do plugin
| Onde | O quê |
|---|---|
| `temp/` do projeto em uso | plano da tarefa (nunca commitado, e some com o worktree) e evidência antes do "pode abrir" |
| `temp/pendencias/` da pasta principal do projeto em uso | no modo Local, o que sobra depois da entrega (fora do git, e não some com o worktree) |
| `docs/evidencias/<n>/` do projeto em uso | evidência versionada, se o projeto não definir outra pasta |
| `<pasta comum do git>/gateflow/filas/<nome>/fila.json` do projeto em uso | uma pasta por fila: escopo, base, limite, sub-issues conhecidas, sessões abertas, branches liberadas e a hora em que a fila foi criada (`fila.py`); vale para todos os worktrees do clone. A tarefa que está em duas filas é da mais antiga, e a reserva dela passa pela trava `filas/reservas.trava`; `filas/conferencias.json` diz qual fila enviou cada conferência de pendência, para ela rodar uma vez só |
| `<pasta comum do git>/gateflow/filas/<nome>/gerente.json` | opções, turnos, gasto, liberações, mensagens do dev que esperam entrega e avisos já mostrados daquela fila (`gerente.py`); a pasta some quando a fila é encerrada sem worktree mantido |
| `<pasta comum do git>/gateflow/filas/<nome>/leitura.json` | o que a última leitura do GitHub disse da fila: hora, se pode encerrar e, por tarefa, título, entrega, PR e espera. Gravado por todo comando do `gerente.py` que lê o GitHub; lido só pelo `situacao` |
| `<pasta comum do git>/gateflow/turnos/` e `abrir-<n>.json` | por tarefa, não por fila: o pedido e a saída de cada turno (`gerente.py`), de onde o `conversa` lê o que foi dito e a marca do `abrir` (`portao.py`) |
| `.claude/worktrees/fila-*` e `temp/fila/` da pasta principal do projeto em uso | worktree de cada tarefa e conferência da fila; texto de cada parada e conferência, e o `temp/` copiado antes de remover o worktree |
| `.claude/settings.local.json` do projeto em uso | usuário de teste e variáveis do `ux-check` |
| `~/.gateflow/choices.json` | componente escolhido quando há parecidos (`preflight.py --escolha`) |
| `~/.gateflow/ferramentas.md` | ferramentas da máquina em texto livre, sem segredo nem nome de cliente; o `preflight.py` só diz que existe (`start`) |
| `~/.gateflow/evaluations.md` | histórico (`evaluate.py --salva`) |
| `~/.gateflow/evaluations.jsonl` | o mesmo histórico em uma linha JSON por recorte, para comparar versões; desde o `formato` 3, com `sinais` (um item por sinal do catálogo de `tools/sinais.py`) |
| `~/.gateflow/historico.jsonl` | uma linha por tarefa entregue (`projeto\|branch`): linhas e arquivos de código, teste e texto, tempo ativo e de espera, custo, modelos, versão do plugin, datas e epic; o que faltou vai em `nao_medido`, nunca como zero (`evaluate.py --salva` de branch e `historico.py`, que preenche com as já entregues) |
| `~/.gateflow/avaliacao-no-inicio.json` e `.lock` | tentativas de avaliar cada tarefa terminada no início da sessão, e a trava que deixa uma só avaliação dessas rodando (`avalia_terminadas.py`) |
| `~/.gateflow/registro.json` | liga o registro dos sinais em issues: `{"repositorio": "<dono>/<nome>"}`; escrito à mão, só por quem mantém o plugin |
| `~/.gateflow/registro-estado.json` | o sal das marcas de ocorrência, as issues novas por recorte e as ocorrências pendentes (`registro.py`) |
| `~/.gateflow/exclusoes.json` | conversas e intervalos que a avaliação ignora; escrito à mão |
| `~/.gateflow/estimativas.jsonl` | uma linha por estimativa (`projeto\|nome`): a divisão em tarefas, a base usada e as faixas de custo, tempo da IA e tempo corrido, por tarefa e total (`estima.py --salva`); a mesma estimativa substitui a anterior |
| `~/.gateflow/comparacoes.jsonl` | uma linha por estimativa comparada (`projeto\|nome`): previsto, real, erro e posição na faixa do custo e do tempo da IA, linhas, tarefas medidas e criadas depois, e se o total está completo (`compara.py --salva`); o `estima.py` lê para dizer o acerto das anteriores |
| `~/.claude/projects/` | conversas que o `evaluate.py` e o `context.py` leem |
| pasta do plugin instalado, `tools/ux-check/screenshots/<projeto>/` | prints do `ux-check`, salvo outra pasta por variável |

## O que prevalece
| Conflito | Vale | Escrito em |
|---|---|---|
| regra do repositório em uso × regra do gateflow | a do repositório, avisando o dev | `references/rules.md` |
| texto de uma skill × `rules.md` | `rules.md` | abertura de `implement-issue`, `implementation-workflow`, `evidence` e `review-pr` |
| trecho ilustrativo da issue × guia do projeto | o guia, com o desvio documentado | `implementation-workflow` §4 |
| issue × código, dependência ou convenção | a regra de decisões: segue e registra o desvio, ou pergunta antes | `references/rules.md` ("Decisões"), citada pelo `implementation-workflow` §1 e pelo `implement-issue` |
| arquivo ou comando citado pelo fluxo que o projeto não tem | o equivalente do projeto, ou dizer que a etapa não se aplica | `start.md` §4 |
| projeto sem guia para o assunto | o código vizinho, dizendo isso | `start.md` §1 |
| skill, agente ou comando parecido no repositório ou na máquina | a escolha registrada; em revisão e evidência, os do plugin, salvo escolha por outro | `start.md` §1 e §4 |
| etapa prevista que não pode rodar | decisão do dev | `references/rules.md` ("Decisões"), `implementation-workflow` §1, `implement-issue` |
| fonte do plugin × cópia instalada | correção de processo vai na fonte | abertura das skills internas e dos agentes |

Pelas duas primeiras linhas, a ordem é: repositório em uso, `rules.md`, texto da skill.

Pontos em aberto no texto atual:
- Não há regra para conflito entre `start.md` e uma skill.
- `rules.md` diz valer para toda skill e agente, mas só `start`, `implement-issue`, `implementation-workflow`, `evidence` e `review-pr` mandam lê-lo.

Onde há diagrama e regra, vale a regra: `references/session-states.md` remete a `commands/start.md`; em `skills/implementation-workflow/`, `ux-qa-flow.md` remete a `references/front.md`.

## Limites
As paradas e as ferramentas são passos que o fluxo manda seguir. Um hook só informa a tarefa em andamento e solta a avaliação da terminada, que não segura nem derruba o início da sessão; o outro nega, ou manda confirmar, o push e a abertura de PR dela, como trava contra descuido, e na fila se cala para o que o dev confirmou no `abrir`. O CI deste repositório roda `verifica.py`, o `claude plugin validate --strict`, o lint de Python e de JavaScript, a sintaxe do JavaScript, os testes das ferramentas e o teste do `ux-check` ([guia de testes](conventions/testes_guide.md)); no push da `main`, cria a tag e o release da versão.
