# gateflow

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
claude plugin marketplace add allangaiteir00/gateflow
claude plugin install gateflow@gateflow
claude plugin list
```

A lista deve mostrar `gateflow@gateflow` ativo (`enabled`). Depois, abra uma sessão nova.

Se o primeiro comando falhar com `Fetching the marketplace from GitHub failed`, o git não conseguiu entrar no GitHub por SSH nem por HTTPS: faça o login acima e repita. Persistindo, confira com o dono se a sua conta tem acesso ao repositório.

Se houver uma cópia enviada por zip, remova-a depois de conferir a nova, para não ficar duplicada.

## Primeira tarefa
Um MVP numa pasta vazia: não usa GitHub nem `gh`, e tudo fica na sua máquina.

```
mkdir soma-csv
cd soma-csv
claude
```

Na sessão, digite:

```
/gateflow:start MVP: script soma.py, só com a biblioteca padrão, que recebe um arquivo CSV (separador vírgula, decimal com ponto) e imprime a soma da coluna "valor"; valor vazio ou inválido para com erro dizendo a linha
```

Responda em texto. O texto das perguntas muda de uma execução para outra; o caminho é este:

1. **Checagem e plano.** Ele avisa que faltam os guias do projeto, normal numa pasta vazia (se perguntar se cria antes, responda para seguir sem), mostra o rascunho da tarefa com os critérios de aceite e o plano, e pergunta se cria a tarefa e implementa. Nada de código antes disso: leia e responda `Sim, crie a tarefa e implemente`.
2. **Implementação.** Ele inicia o git, escreve o código e os testes, roda os testes e revisa o diff. Aprove os comandos que o Claude Code pedir.
3. **Evidência.** Ele para, diz o que falta você decidir e os desvios e indica o resumo em `temp/evidencia/`: o que foi feito, o que foi testado e o que não foi. Confira e responda `Aprovado, pode fazer o commit`.
4. **Fim.** O código e o resumo ficam commitados na branch da tarefa; a branch principal fica com o commit inicial. Não há push, PR nem merge. Teste com `python soma.py arquivo.csv`.

Em qualquer parada, em vez de aprovar, diga o que ajustar. Com um pedido mais curto, ele faz antes algumas perguntas. Numa execução de teste (Windows, Sonnet 5.5) o exemplo custou cerca de US$ 0,66 a preço de API e uns 4 minutos, sem contar o tempo de leitura; isso varia.

Para trabalhar em cima de issues de um repositório, abra o Claude Code nele e digite `/gateflow:start <número da issue>`. As paradas são as mesmas, e depois da evidência o seu sim (`pode abrir`) abre a PR. O merge é seu, e o que sobrar para depois dele fica na seção `## Pendências` da PR.

A IA decide sozinha o que não traz perda e dá para desfazer, e pergunta antes quando há perda com alternativa; decisões e desvios abrem o corpo da PR. Conferência de até cerca de US$ 1 e 10 minutos, como o `/gateflow:evaluate` no fechamento, roda sem pedir; acima disso, ela pergunta. A regra está em [rules.md](references/rules.md).

## Atualizar
```
claude plugin marketplace update gateflow
claude plugin update gateflow@gateflow
```

Depois, abra uma sessão nova. Para atualizar sozinho: `/plugin` > Marketplaces > gateflow > ligar a atualização automática.

## Comandos
| Comando | Para quê |
|---|---|
| `/gateflow:start <tarefa>` | conduz a tarefa: checa o projeto, planeja, implementa, evidencia e abre a PR |
| `/gateflow:setup-project` | cria a documentação, em projeto novo ou existente |
| `/gateflow:assess-project [mvp\|produto]` | avalia guias, ADRs, skills e CI; não cria arquivos |
| `/gateflow:evaluate` | tokens, custo e tempo; a pedido, audita o processo |

### Como iniciar
| Caso | Digite |
|---|---|
| Issue | `/gateflow:start 647` |
| MVP | `/gateflow:start MVP: o que construir` |
| Projeto novo | `/gateflow:setup-project o que é o projeto` |

Skills internas, chamadas pelo fluxo: `implement-issue`, `implementation-workflow`, `evidence`, `review-pr`.
Agentes: `issue-auditor`, `ux-designer`, `ui-tester`. Sem revisão por IA no CI, a revisão do diff usa o `/code-review` do Claude Code, no Sonnet. Com revisão no CI que não olha segurança, o `/security-review` entra quando a mudança tem contato externo ([decisão 0007](docs/decisions/0007-revisor-e-seguranca.md)).

O gate usa os comandos do projeto (`CLAUDE.md`, README, CI). Em projeto Django, o fluxo carrega também `skills/implementation-workflow/references/django.md`.

## Modos
GitHub (padrão) e Local para MVP. Ver `references/modes.md`.

## Tarefas com tela
A checagem de tela (`ux-check`) pede Node e um preparo na pasta do plugin instalado, `~/.claude/plugins/cache/gateflow/gateflow/<versão>/tools/ux-check`:

```
npm ci
npx playwright install chromium
```

Repita a cada versão instalada, na pasta nova. O usuário de teste (`GATEFLOW_TEST_USER_EMAIL` e `GATEFLOW_TEST_USER_PASSWORD`) vai no `env` do `.claude/settings.local.json` do projeto; para site sem login, use `GATEFLOW_UX_CHECK_NO_LOGIN` com `true`.

## Lições
O que uma tarefa ensina sobre o projeto fica em `docs/licoes.md` do repositório dele, versionado, e é lido no plano e na revisão local seguintes. O texto aparece na evidência antes de ser gravado. Vai até 4 000 caracteres (`checks.py pr` barra a PR que passa disso). O que valeria em qualquer projeto vira proposta ao plugin. A tarefa seguinte só vê a lição quando ela chega à branch de onde essa tarefa sai ([decisão 0005](docs/decisions/0005-licoes-no-projeto.md)).

## Retomada
O plano e as decisões de cada tarefa ficam em `temp/plano-<issue>.md`, fora do git. Um hook do plugin (`tools/retomada.py`) mostra ao Claude a tarefa em andamento quando a sessão começa, é retomada ou limpa e depois que o contexto é resumido; mostra a tarefa da branch atual ou, sem ela, até três mexidas nos últimos 30 dias; sem nenhuma, não mostra nada. Numa sessão nova, peça para continuar a tarefa ou rode `/gateflow:start <issue>`.

## Validações
- `tools/preflight.py`: guias que faltam e componentes parecidos no repositório ou na máquina.
- `tools/checks.py task|pr`: dono da issue, PR já existente, evidência, `Closes #N`, seção de evidência com link absoluto, seção `## Pendências` no formato, base e número repetido.
- `tools/checks.py seguranca`: aponta no diff, por caminho e texto, o que pode pedir `/security-review`; o fluxo confere se há contato externo ([decisão 0007](docs/decisions/0007-revisor-e-seguranca.md)).
- `tools/evidencia_pr.py <pasta> [--pr N]`: seção `## Evidência` do corpo da PR, com o link do `RESUMO.md` e os prints embutidos no commit da evidência (abre também em repositório privado, para quem tem acesso).

São passos que o fluxo manda rodar; só o portão abaixo barra um comando.

### Portão no push e na abertura de PR
Um hook do plugin (`tools/portao.py`) age sobre `git push` e `gh pr create` pedidos ao `Bash` ou ao `PowerShell` quando a branch enviada tem plano em andamento (`temp/plano-<tarefa>.md`). Ele roda o `checks.py pr`: com bloqueio, nega e diz o motivo; sem bloqueio, pede a sua confirmação, também nos envios de correções da revisão; se não conseguir conferir, pede a confirmação dizendo isso. Para abrir a PR, o corpo vai num arquivo já escrito, passado em `--body-file` com o caminho literal. Com o `--head` em variável ele não sabe a branch: havendo tarefa em andamento no repositório, pede a confirmação dizendo isso. Com o `--base` em variável, confere contra a base padrão e avisa. Sem plano em andamento para a branch, e nas tarefas do modo Local, ele não faz nada.

Para desligar, ponha `"env": {"GATEFLOW_PORTOES": "0"}` no `.claude/settings.json` do projeto ou do usuário (`.claude/settings.local.json` vale só para você naquele projeto).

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
- O `ux-check` entra por formulário de e-mail ou usuário e senha; outra tela se ajusta pelas variáveis `GATEFLOW_UX_CHECK_LOGIN_*`. Login em duas etapas ou por SSO não é coberto.
- A retomada só enxerga o que está nesta máquina: apagar o worktree da tarefa apaga o plano junto. Sem o comando `python`, o hook não mostra nada nem acusa erro, e a retomada automática não acontece.
- O portão é trava contra descuido, não barreira de segurança: alias, script, `bash -c` e comando montado em variável ou entre crases (no Bash) passam sem conferência; o texto de heredoc e de here-string não é lido, nem um `$()` dentro dele; e a branch é lida antes de o comando rodar (em `git switch outra && git push`, vale a anterior). Sem o comando `python`, se o hook passar de 120 s ou se ele falhar antes de achar o plano, o comando segue sem conferência. Sem ninguém para responder (`claude -p`), a confirmação vira recusa. Não foi verificado se ela aparece numa sessão em `bypassPermissions`.
- Se houver outro hook de PR na máquina que procure evidência em outra pasta, ele continua valendo.
- Histórico das avaliações: `~/.gateflow/evaluations.md`. Conversas e trechos que não contam: `~/.gateflow/exclusoes.json` (formato no cabeçalho de `tools/evaluate.py`).
