# Yuni

Sua parceira até a entrega.

Fluxo de uma tarefa até a entrega, com paradas de aprovação, validações e avaliação de consumo.

## Antes de instalar
| Precisa de | Para quê |
|---|---|
| Convite para este repositório, que é privado | baixar o plugin; peça ao dono |
| Autorização escrita do titular | usar: todos os direitos são reservados ([LICENSE](LICENSE)), e o acesso ao repositório sozinho não autoriza |
| Claude Code no terminal (comando `claude`), com login feito (instalação testada na 2.1.330) | instalar e rodar o plugin |
| git, com nome e e-mail configurados e acesso à sua conta do GitHub | instalar e fazer os commits da tarefa |
| Python 3.11 ou mais novo, no comando `python` | hooks e ferramentas do fluxo; se só existir `python3`, os hooks não rodam |
| `gh` com login | só em tarefas com issue e PR; também serve para dar o acesso ao git |
| Node | só em tarefas com tela |

O acesso do git pode ser por chave SSH cadastrada no GitHub ou pelo `gh`:

```
gh auth login
gh auth setup-git
```

## Instalar
No terminal:

```
claude plugin marketplace add allangaiteir00/yuni
claude plugin install yuni@yuni
claude plugin list
```

A lista deve mostrar `yuni@yuni` ativo (`enabled`). Depois, abra uma sessão nova.

Se o primeiro comando falhar com `Fetching the marketplace from GitHub failed`, o git não conseguiu entrar no GitHub por SSH nem por HTTPS: faça o login acima e repita. Persistindo, confira com o dono se a sua conta tem acesso ao repositório.

Se houver uma cópia enviada por zip, remova-a depois de conferir a nova, para não ficar duplicada.

## Vindo do gateflow
O plugin se chama Yuni desde a versão que traz esta seção. Feche a fila em andamento e troque:

```
claude plugin uninstall gateflow@gateflow
claude plugin marketplace remove gateflow
claude plugin marketplace add allangaiteir00/yuni
claude plugin install yuni@yuni
```

Histórico, registro e filas continuam: o que está em `~/.gateflow` e em `.git/gateflow` é copiado uma vez para `~/.yuni` e `.git/yuni`, na primeira vez que a Yuni roda, e a pasta antiga fica como estava. As variáveis `GATEFLOW_*` ainda valem. Refaça o preparo do `ux-check` na pasta nova.

| Antes | Agora |
|---|---|
| `/gateflow:start` | `/yuni:task` |
| `/gateflow:fila` | `/yuni:queue` |
| `/gateflow:setup-project` | `/yuni:setup` |
| `/gateflow:assess-project` | `/yuni:check` |
| `/gateflow:evaluate` | `/yuni:cost` |
| `--fila`, `--limite`, `--teto` | `--queue`, `--limit`, `--budget` |
| `--modelo`, `--esforco` | `--model`, `--effort` |
| `--dia`, `--sessao`, `--onda`, `--ate` | `--day`, `--session`, `--wave`, `--until` |
| `--estimar`, `--comparar`, `--projeto` | `--estimate`, `--compare`, `--project` |
| `GATEFLOW_ENVIO`, `GATEFLOW_PORTOES` | `YUNI_SEND`, `YUNI_GATES` |
| demais `GATEFLOW_*` | `YUNI_*`, com o mesmo final |

## Primeira tarefa
Um MVP numa pasta vazia: não usa GitHub nem `gh`, e tudo fica na sua máquina.

```
mkdir soma-csv
cd soma-csv
claude
```

Na sessão, digite:

```
/yuni:task MVP: script soma.py, só com a biblioteca padrão, que recebe um arquivo CSV (separador vírgula, decimal com ponto) e imprime a soma da coluna "valor"; valor vazio ou inválido para com erro dizendo a linha
```

Responda em texto. O texto das perguntas muda de uma execução para outra; o caminho é este:

1. **Checagem e plano.** Ele avisa que faltam os guias do projeto, normal numa pasta vazia (se perguntar se cria antes, responda para seguir sem), mostra o rascunho da tarefa com os critérios de aceite e o plano, e pergunta se cria a tarefa e implementa. Nada de código antes disso: leia e responda `Sim, crie a tarefa e implemente`.
2. **Implementação.** Ele inicia o git, escreve o código e os testes, roda os testes e revisa o diff. Aprove os comandos que o Claude Code pedir.
3. **Evidência.** Ele para, diz o que falta você decidir e os desvios e indica o resumo em `temp/evidencia/`: o que foi feito, o que foi testado e o que não foi. Confira e responda `Aprovado, pode fazer o commit`.
4. **Fim.** O código e o resumo ficam commitados na branch da tarefa; a branch principal fica com o commit inicial. Não há push, PR nem merge. Teste com `python soma.py arquivo.csv`.

Em qualquer parada, em vez de aprovar, diga o que ajustar. Com um pedido mais curto, ele faz antes algumas perguntas. Numa execução de teste (Windows, Sonnet 5.5) o exemplo custou cerca de US$ 0,66 a preço de API e uns 4 minutos, sem contar o tempo de leitura; isso varia.

Para trabalhar em cima de issues de um repositório, abra o Claude Code nele e digite `/yuni:task <número da issue>`. As paradas são as mesmas, e depois da evidência o seu sim (`pode abrir`) abre a PR. O merge é seu, e o que sobrar para depois dele fica na seção `## Pendências` da PR.

A IA decide sozinha o que não traz perda e dá para desfazer, e pergunta antes quando há perda com alternativa; decisões e desvios abrem o corpo da PR. Conferência de até cerca de US$ 1 e 10 minutos, como o `/yuni:cost` no fechamento, roda sem pedir; acima disso, ela pergunta. A regra está em [rules.md](references/rules.md).

## Atualizar
```
claude plugin marketplace update yuni
claude plugin update yuni@yuni
```

Depois, abra uma sessão nova. Para atualizar sozinho: `/plugin` > Marketplaces > yuni > ligar a atualização automática.

## Comandos
| Comando | Para quê |
|---|---|
| `/yuni:task <tarefa>` | conduz a tarefa: checa o projeto, planeja, implementa, evidencia e abre a PR |
| `/yuni:queue <epics ou tarefas>` | abre várias tarefas, cada uma quando libera ([Fila de tarefas](#fila-de-tarefas)) |
| `/yuni:setup` | cria a documentação, em projeto novo ou existente |
| `/yuni:check [mvp\|produto]` | avalia guias, ADRs, skills e CI; não cria arquivos |
| `/yuni:ideia <ideia>` | avalia uma ideia antes de codar: mercado, a favor e contra, nota de 0 a 100 com a chance real e o que melhorar; se seguir, cria o repositório e planeja. Como a nota foi provada: [decisão 0014](docs/decisions/0014-como-a-nota-da-ideia-foi-provada.md) |
| `/yuni:cost` | tokens, custo e tempo; a pedido, audita o processo; com `--estimate`, custo e tempo de um epic ou projeto antes de começar; com `--compare`, o previsto contra o realizado |

### Como iniciar
| Caso | Digite |
|---|---|
| Issue | `/yuni:task 647` |
| MVP | `/yuni:task MVP: o que construir` |
| Projeto novo | `/yuni:setup o que é o projeto` |

Skills internas, chamadas pelo fluxo: `implementation-workflow`, `evidence`, `review-pr`.
Agentes: `issue-auditor`, `ux-designer`, `ui-tester`. Sem revisão por IA no CI, a revisão do diff usa o `/code-review` do Claude Code, no Sonnet. Com revisão no CI que não olha segurança, o `/security-review` entra quando a mudança tem contato externo ([decisão 0007](docs/decisions/0007-revisor-e-seguranca.md)).

O gate usa os comandos do projeto (`CLAUDE.md`, README, CI). Em projeto Django, o fluxo carrega também `skills/implementation-workflow/references/django.md`.

## Fila de tarefas
Para um repositório com issues e PRs no GitHub, com a dependência escrita nas issues (`- **Bloqueada por:** #n`). No terminal ou no chat do app:

```
/yuni:queue <epics ou tarefas>
```

Sem argumento, ele mostra os epics com pendência e pergunta quais; com uma fila já gravada, pergunta se retoma. Antes de abrir, mostra o que começa e o que espera, com o motivo, e pede um sim só.

O mesmo projeto pode ter **várias filas ao mesmo tempo**, uma por chat: escopo novo abre uma fila nova (numerada, ou com o nome do `--queue`) e nada do que acontece numa muda as outras. A tarefa pedida em duas filas é aberta por uma só, a mais antiga, e conta como entregue nas duas. O limite de tarefas em andamento é de cada fila.

Quem coordena é um programa (`tools/gerente.py`), sem modelo: o chat só gasta quando você o chama ou quando o programa o acorda. Cada tarefa é uma sessão `claude -p`, em modo de permissão `auto`, no worktree `.claude/worktrees/fila-<n>`, com teto de **US$ 15 por tarefa** a preço de API (`--budget` muda; na assinatura, o uso conta no limite do plano) e até 5 em andamento (`--limit`). `--model` e `--effort` valem para as tarefas; sem eles, o seu padrão.

O chat que opera a fila não precisa de modelo caro. Recomendado: **Sonnet com esforço baixo**. Num ensaio de uma rodada por modelo, a preço de API, o Haiku mostrou os epics, fez a prévia, abriu as tarefas e repassou as paradas por menos de US$ 0,01 por conversa (errou uma opção na prévia e corrigiu sozinho; não chegou a repassar resposta a uma tarefa); o Sonnet com esforço baixo, que também repassou respostas, gastou de US$ 0,08 a 0,15 por conversa.

Na fila não há "implemento?". A tarefa segue até a evidência e só para antes se houver o que escolher, se a regra de decisões mandar perguntar ou se a issue estiver errada na base ([rules.md](references/rules.md), "Paradas"); desvio de caminho único aparece na PR. Cada parada chega em blocos curtos: o que a tarefa pedia, o que foi entregue, a evidência e o que você decide; em "pode abrir", também o resultado de testes, verificação, revisão local e evidência, com "pulada" na etapa sem resultado ([modelo](references/parada-da-fila.md)). Consumo e detalhes ficam no arquivo da parada, que a linha aponta. Enquanto a tarefa roda, o chat da fila mostra uma linha por tarefa, com o estado e a etapa que ela gravou no plano e o atalho `sessao <n> --para`, que interrompe o turno e deixa a sessão com você; ele volta sozinho quando o estado muda, e a qualquer hora basta perguntar como está. No app e no terminal interativo, esse andamento vai para a lista de tarefas da conversa, uma linha por tarefa: a que roda fica em andamento, com o estado e a etapa; a parada que espera você fica pendente, com `⏸` e o motivo; a entregue é marcada. Para a lista avançar sozinha, o chat volta também quando só a etapa muda, no máximo uma vez a cada 2 minutos. Cada volta dessas custou cerca de US$ 0,03 no ensaio (Sonnet com esforço baixo, preço de API, uma rodada, duas tarefas): com três trocas de etapa por tarefa, a conversa da fila foi de US$ 0,18 para US$ 0,38. Toda resposta termina com o mesmo resumo (quantas faltam, o que roda, o que está com você e o que espera), o título da sessão da fila traz esse resumo com a etapa de cada tarefa, e quando a fila termina o chat avisa, com o que foi entregue.

| Quando | O que você faz |
|---|---|
| a tarefa para numa pergunta | responde no chat da fila, ou pede para abrir a sessão dela |
| a tarefa para em "pode abrir" | lê o relatório e a evidência e autoriza, no app, o `abrir` que o chat da fila roda: essa [confirmação](#portão-no-push-e-na-abertura-de-pr) vale pelo "pode abrir", e a sessão da tarefa faz o push e abre a PR. Para pedir mudança, negue e diga o que mudar. Se preferir abrir a sessão (`sessao`), as confirmações são as de fora da fila e a fila não a retoma mais; no primeiro uso do `claude` no terminal, a configuração inicial aparece antes |
| a PR está aberta | faz o merge; a fila o percebe em cerca de 2 minutos e abre o que ele liberou |
| sobra pendência depois do merge | a `conferência · agente` roda sozinha numa sessão nova (teto de US$ 1 e 10 minutos, uma por PR de cada vez, sem `git push` nem `gh pr merge`); as outras só aparecem |

Depois do merge, a fila copia o `temp/` da tarefa (plano e evidência) para `temp/fila/<n>/` da pasta principal e remove o worktree e a branch local. Ela mantém, e diz por quê, o que tiver mudança sem commit, commit que não foi na PR, arquivo ignorado pelo git que não se refaz, trava ou sessão aberta (a que você abriu no app, arquive o chat); resolvido, peça `limpa <n>`. Banco de dados e outros serviços ela não limpa.

Tarefa criada no epic com a fila rodando, ou bloqueio de fora dela, só entra com o seu sim. A que ficou sem PR (a sessão não abriu, ou você desistiu dela) abre de novo se você pedir para liberá-la; o worktree antigo sai pela mesma regra de cima.

A fila só é dada como concluída sem tarefa nem pendência aberta; para fechar assim mesmo, peça para encerrar: as pendências continuam nas PRs. Fechado o chat, rodar o comando de novo retoma do registro em disco.

## Modos
GitHub (padrão) e Local para MVP. Ver `references/modes.md`.

## Tarefas com tela
A checagem de tela (`ux-check`) pede Node e um preparo na pasta do plugin instalado, `~/.claude/plugins/cache/yuni/yuni/<versão>/tools/ux-check`:

```
npm ci
npx playwright install chromium
```

Repita a cada versão instalada, na pasta nova. O usuário de teste (`YUNI_TEST_USER_EMAIL` e `YUNI_TEST_USER_PASSWORD`) vai no `env` do `.claude/settings.local.json` do projeto; para site sem login, use `YUNI_UX_CHECK_NO_LOGIN` com `true`.

## Lições
O que uma tarefa ensina sobre o projeto fica em `docs/licoes.md` do repositório dele, versionado, e é lido no plano e na revisão local seguintes. O texto aparece na evidência antes de ser gravado. Vai até 4 000 caracteres (`checks.py pr` barra a PR que passa disso). O que valeria em qualquer projeto vira proposta ao plugin. A tarefa seguinte só vê a lição quando ela chega à branch de onde essa tarefa sai ([decisão 0005](docs/decisions/0005-licoes-no-projeto.md)).

## Retomada
O plano e as decisões de cada tarefa ficam em `temp/plano-<issue>.md`, fora do git. Um hook do plugin (`tools/retomada.py`) mostra ao Claude a tarefa em andamento quando a sessão começa, é retomada ou limpa e depois que o contexto é resumido; mostra a tarefa da branch atual ou, sem ela, até três mexidas nos últimos 30 dias; sem nenhuma, não mostra nada. Depois do aviso, o mesmo hook solta em segundo plano a avaliação da tarefa que terminou sem avaliação (`tools/avalia_terminadas.py`, sem modelo): o resultado vai para `~/.yuni/evaluations.jsonl`, e a sessão não espera por ele. Com o registro dos sinais ligado, o sinal dessa avaliação segue para ele, sem classificação. Numa sessão nova, peça para continuar a tarefa ou rode `/yuni:task <issue>`.

## Validações
- `tools/preflight.py`: guias que faltam e componentes parecidos no repositório ou na máquina.
- `tools/checks.py task|pr`: dono da issue, PR já existente, evidência, `Closes #N`, seção de evidência com link absoluto, seção `## Pendências` no formato, base e número repetido.
- `tools/checks.py seguranca`: aponta no diff, por caminho e texto, o que pode pedir `/security-review`; o fluxo confere se há contato externo ([decisão 0007](docs/decisions/0007-revisor-e-seguranca.md)).
- `tools/evidencia_pr.py <pasta> [--pr N]`: seção `## Evidência` do corpo da PR, com o link do `RESUMO.md` e os prints embutidos no commit da evidência (abre também em repositório privado, para quem tem acesso).

São passos que o fluxo manda rodar; só o portão abaixo barra um comando.

### Portão no push e na abertura de PR
Um hook do plugin (`tools/portao.py`) age sobre `git push` e `gh pr create` pedidos ao `Bash` ou ao `PowerShell` quando a branch enviada tem plano em andamento (`temp/plano-<tarefa>.md`). Ele roda o `checks.py pr`: com bloqueio, nega e diz o motivo; sem bloqueio, pede a sua confirmação, também nos envios de correções da revisão; se não conseguir conferir, pede a confirmação dizendo isso. Para abrir a PR, o corpo vai num arquivo já escrito, passado em `--body-file` com o caminho literal. Com o `--head` em variável ele não sabe a branch: havendo tarefa em andamento no repositório, pede a confirmação dizendo isso. Com o `--base` em variável, confere contra a base padrão e avisa. Sem plano em andamento para a branch, e nas tarefas do modo Local, ele não faz nada.

Na fila, ele lê também o `gerente.py abrir <tarefa>`: com bloqueio, nega; sem bloqueio, pede a sua confirmação, que vale pelo "pode abrir". Autorizado, o programa retoma a sessão da tarefa com `YUNI_SEND=<tarefa>:<branch>:<base>`, e ali o portão fica calado quando tudo na linha é `git push -u origin <branch>:<branch>`, sem forçar, ou `gh pr create --head <branch> --base <base>`, sem bloqueio; os envios de correção da mesma PR passam do mesmo jeito, e o `gh pr merge` fica fora dessa sessão. Quem puser a variável à mão desliga a pergunta para aquela tarefa e branch ([decisão 0009](docs/decisions/0009-uma-confirmacao-para-abrir-a-pr-na-fila.md)).

Fora do chat, um programa (o painel) libera a mesma parada com `gerente.py abrir-hello <tarefa>`: os bloqueios são os mesmos, e a confirmação é sua, na janela do Windows Hello, que diz a tarefa e a branch. Sem ela nada é liberado; só existe no Windows, e dentro de uma sessão do Claude Code o portão nega esse comando ([decisão 0013](docs/decisions/0013-liberar-pelo-painel-com-windows-hello.md)).

Para desligar, ponha `"env": {"YUNI_GATES": "0"}` no `.claude/settings.json` do projeto ou do usuário (`.claude/settings.local.json` vale só para você naquele projeto).

## Desenvolver o plugin
Branch, PR e versão: `docs/conventions/pr_guide.md`. As tarefas saem da `develop` e voltam para ela. Antes da PR:

```
python tools/verifica.py
claude plugin validate .
```

Na liberação para a `main`, use `python tools/verifica.py --base origin/main`, que cobra a versão nova e a seção dela no `CHANGELOG.md`. No merge, o CI cria a tag e o release.

Antes de cada versão, rode os evals à mão (gastam uso pago; no Windows pedem WSL2): `evals/README.md`.

Teste do `ux-check`, em `tools/ux-check`: `npm ci`, `npx playwright install chromium` e `node teste-check.mjs`. O CI roda tudo isso, e o `claude plugin validate` com `--strict` sobre o repositório sem o `CLAUDE.md` ([decisão 0003](docs/decisions/0003-licenca-e-avisos-da-validacao.md)).

## Licença
Todos os direitos reservados: [LICENSE](LICENSE). Publicar para terceiros ainda não foi decidido ([decisão 0006](docs/decisions/0006-publicacao.md)). Mudanças por versão: [CHANGELOG.md](CHANGELOG.md).

## Limites
- A instalação foi testada só no Windows, com configuração isolada, e o exemplo da primeira tarefa rodou à parte, com o plugin carregado de uma pasta. Máquina limpa, outra pessoa, macOS e Linux não foram verificados.
- O `ux-check` entra por formulário de e-mail ou usuário e senha; outra tela se ajusta pelas variáveis `YUNI_UX_CHECK_LOGIN_*`. Login em duas etapas ou por SSO não é coberto.
- A retomada só enxerga o que está nesta máquina: apagar o worktree da tarefa apaga o plano junto. Sem o comando `python`, o hook não mostra nada nem acusa erro, e a retomada automática não acontece.
- A avaliação no início da sessão só reconhece a tarefa terminada pelo plano: estado ✅, plano que a fila guardou, ou PR aberta com a branch já na base local. Merge por squash sem o ✅ no plano não é reconhecido; avalie com `/yuni:cost`. São até duas tarefas por início e três tentativas por tarefa. A tarefa é avaliada uma vez: se a conversa dela continuou depois (ou ainda estava aberta), a linha gravada fica com o consumo até ali; `/yuni:cost` refaz a conta.
- O portão é trava contra descuido, não barreira de segurança: alias, script, `bash -c` e comando montado em variável ou entre crases (no Bash) passam sem conferência; o texto de heredoc e de here-string não é lido, nem um `$()` dentro dele; e a branch é lida antes de o comando rodar (em `git switch outra && git push`, vale a anterior). Sem o comando `python`, se o hook passar de 120 s ou se ele falhar antes de achar o plano, o comando segue sem conferência. Sem ninguém para responder (`claude -p`), a confirmação vira recusa. Não foi verificado se ela aparece numa sessão em `bypassPermissions`, nem se a do `abrir` aparece em todo modo de permissão. Sem a confirmação do `abrir` (portão desligado, ou comando que ele não lê), a fila não libera o envio.
- Fila de tarefas: ensaiada só no Windows. Precisa do executável `claude` (o do app serve; instalado como `.cmd`, pelo npm no Windows, é recusado). Use só em repositório em que você confia: o `claude -p` não pergunta se a pasta é confiável. Fechar o terminal ou o app com tarefa rodando pode interrompê-la (não testado); o prazo de 10 minutos da conferência só vale com o programa rodando; sessão aberta por fora, sem pedir à fila, só é percebida enquanto está aberta. O bloqueio de `git push` e `gh pr merge` na conferência é por começo de comando: outra forma de escrever (`git -C <pasta> push`, `gh api`, script) não é barrada por ele. O gasto de um turno interrompido, sem resultado, não entra na conta do teto. As variáveis `ANTHROPIC_*` e o token OAuth só passam às tarefas quando a fila é chamada do terminal (essa passagem não foi ensaiada).
- Se houver outro hook de PR na máquina que procure evidência em outra pasta, ele continua valendo.
- Histórico das avaliações: `~/.yuni/evaluations.md`. Conversas e trechos que não contam: `~/.yuni/exclusoes.json` (formato no cabeçalho de `tools/evaluate.py`).
- Histórico por tarefa, base para estimar: `~/.yuni/historico.jsonl`, só nesta máquina, com tamanho (linhas de código, teste e texto; evidência não conta), tempo, custo, modelos e epic de cada tarefa avaliada. `python tools/historico.py`, na pasta do projeto, preenche com as já entregues. O tamanho vem do merge da PR: com squash ou sem merge na base ele fica não medido, e sem transcrição o consumo também; não medido não é zero. A coordenação da fila não entra na tarefa (mede-se com `--wave`).
- Estimativa antes de começar: `/yuni:cost --estimate <epic ou descrição>`. A IA divide o pedido em tarefas (tamanho P, M ou G, tipo e linhas esperadas) e `tools/estima.py` faz a conta pelo histórico por tarefa: custo em US$ (por preço de API) e tempo da IA em faixas, por tarefa e total, com o número de tarefas que serviram de base; o prazo no calendário vem separado, com a suposição escrita. A base são as tarefas entregues mais parecidas (projeto, modelo principal, tipo e tamanho); com poucos casos, sem tarefa do mesmo modelo ou sem histórico do projeto, a saída avisa e a faixa alarga, e sem histórico nada é estimado. Horas de pessoa, coordenação da fila e revisão do CI não entram. No ensaio com o Epic 9, só com o histórico anterior a ele, o custo saiu bem abaixo do real (não havia tarefa do mesmo modelo): leia a faixa e os avisos, não só a mediana. Fica gravada em `~/.yuni/estimativas.jsonl`, só nesta máquina.
- Previsto contra realizado, ao terminar: `/yuni:cost --compare <epic ou nome>`. `tools/compara.py` confronta a estimativa gravada com o histórico das tarefas dela (pela issue) e mostra primeiro o veredito: custo e tempo da IA dentro, acima ou abaixo da faixa, e em quanto; depois custo, tempo e linhas por tarefa e no total. Tarefa sem merge reconhecido ou sem consumo fica não medida, e o total diz que está incompleto; tarefa do mesmo epic criada depois da estimativa aparece à parte e entra no realizado. A comparação fica em `~/.yuni/comparacoes.jsonl`, só nesta máquina, e cada estimativa nova diz quantas já foram comparadas, em quantas o real ficou na faixa e o erro de cada uma; com menos de 3, avisa que ainda não dá para orçar por ela. O erro não corrige a conta: a estimativa muda só porque as tarefas entregues entram no histórico.
- Registro dos sinais em issues: só para quem mantém o plugin, que cria `~/.yuni/registro.json` com `{"repositorio": "<dono>/<nome>"}`. Sem esse arquivo, que é o padrão, nada é enviado. Com ele, o sinal que o `cost` aponta vira issue `confirmado` ou `a validar` nesse repositório, sem pergunta, com texto montado por `tools/registro.py` e sem dado do projeto ([decisão 0010](docs/decisions/0010-sinal-vira-issue-sem-pergunta.md)). A classificação é do modelo e pode errar; duas máquinas registrando ao mesmo tempo podem abrir duas issues do mesmo sinal. Depois de corrigido, `python tools/registro.py --situacao` mostra as ocorrências de antes e de depois da versão da correção e quantas issues `confirmado` procederam ([decisão 0011](docs/decisions/0011-prova-de-que-o-sinal-parou.md)).
