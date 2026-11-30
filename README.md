# gateflow

Fluxo de uma tarefa até a entrega, com paradas de aprovação, validações e avaliação de consumo.

## Instalar
Precisa de acesso git a este repositório (`gh auth login` e `gh auth setup-git`, ou chave SSH).

```
claude plugin marketplace add allangaiteir00/gateflow
claude plugin install gateflow@gateflow
```

Se houver uma cópia enviada por zip, remova-a depois de conferir a nova, para não ficar duplicada.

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
Agentes: `issue-auditor`, `ux-designer`, `ui-tester`, `multi-angle-reviewer`.

O gate usa os comandos do projeto (`CLAUDE.md`, README, CI). Em projeto Django, o fluxo carrega também `skills/implementation-workflow/references/django.md`.

## Modos
GitHub (padrão) e Local para MVP. Ver `references/modes.md`.

## Lições
O que uma tarefa ensina sobre o projeto fica em `docs/licoes.md` do repositório dele, versionado, e é lido no plano e na revisão local seguintes. O texto aparece na evidência antes de ser gravado. Vai até 4 000 caracteres (`checks.py pr` barra a PR que passa disso). O que valeria em qualquer projeto vira proposta ao plugin. A tarefa seguinte só vê a lição quando ela chega à branch de onde essa tarefa sai ([decisão 0005](docs/decisions/0005-licoes-no-projeto.md)).

## Retomada
O plano e as decisões de cada tarefa ficam em `temp/plano-<issue>.md`, fora do git. Um hook do plugin (`tools/retomada.py`) mostra ao Claude a tarefa em andamento quando a sessão começa, é retomada ou limpa e depois que o contexto é resumido; mostra a tarefa da branch atual ou, sem ela, até três mexidas nos últimos 30 dias; sem nenhuma, não mostra nada. Numa sessão nova, peça para continuar a tarefa ou rode `/gateflow:start <issue>`.

## Validações
- `tools/preflight.py`: guias que faltam e componentes parecidos no repositório ou na máquina.
- `tools/checks.py task|pr`: dono da issue, PR já existente, evidência, `Closes #N`, seção de evidência com link absoluto, base e número repetido.
- `tools/evidencia_pr.py <pasta> [--pr N]`: seção `## Evidência` do corpo da PR, com o link do `RESUMO.md` e os prints embutidos no commit da evidência (abre também em repositório privado, para quem tem acesso).

São passos que o fluxo manda rodar; só o portão abaixo barra um comando.

### Portão no push e na abertura de PR
Um hook do plugin (`tools/portao.py`) age sobre `git push` e `gh pr create` pedidos ao `Bash` ou ao `PowerShell` quando a branch enviada tem plano em andamento (`temp/plano-<tarefa>.md`). Ele roda o `checks.py pr`: com bloqueio, nega e diz o motivo; sem bloqueio, pede a sua confirmação, também nos envios de correções da revisão; se não conseguir conferir, pede a confirmação dizendo isso. Para abrir a PR, o corpo vai num arquivo já escrito, passado em `--body-file` com o caminho literal. Sem plano em andamento para a branch, e nas tarefas do modo Local, ele não faz nada.

Para desligar, ponha `"env": {"GATEFLOW_PORTOES": "0"}` no `.claude/settings.json` do projeto ou do usuário (`.claude/settings.local.json` vale só para você naquele projeto).

## Preparar a máquina (não vai no plugin)
Python 3.11+ no comando `python`, que os hooks também usam, `gh` autenticado, Node para telas (`npm install` em `tools/ux-check`, usuário de teste no `env` do `.claude/settings.local.json`).

A cada versão instalada, o `npm install` do `ux-check` precisa ser refeito na pasta nova.

Só para quem roda os evals do plugin: no Windows é preciso WSL2 (`evals/README.md`). Usar o gateflow não precisa dele.

## Desenvolver o plugin
Branch, PR e versão: `docs/conventions/pr_guide.md`. As tarefas saem da `develop` e voltam para ela. Antes da PR:

```
python tools/verifica.py
claude plugin validate .
```

Na liberação para a `main`, use `python tools/verifica.py --base origin/main`, que cobra a versão nova e a seção dela no `CHANGELOG.md`. No merge, o CI cria a tag e o release.

Antes de cada versão, rode os evals à mão (gastam uso pago): `evals/README.md`.

Teste do `ux-check`, em `tools/ux-check`: `npm ci`, `npx playwright install chromium` e `node teste-check.mjs`. O CI roda tudo isso, e o `claude plugin validate` com `--strict` sobre o repositório sem o `CLAUDE.md` ([decisão 0003](docs/decisions/0003-licenca-e-avisos-da-validacao.md)).

## Licença
Todos os direitos reservados: [LICENSE](LICENSE). Mudanças por versão: [CHANGELOG.md](CHANGELOG.md).

## Limites
- O `ux-check` entra por formulário de e-mail ou usuário e senha; outra tela se ajusta pelas variáveis `GATEFLOW_UX_CHECK_LOGIN_*`. Login em duas etapas ou por SSO não é coberto.
- A retomada só enxerga o que está nesta máquina: apagar o worktree da tarefa apaga o plano junto. Sem o comando `python`, o hook não mostra nada nem acusa erro, e a retomada automática não acontece.
- O portão é trava contra descuido, não barreira de segurança: alias, script, `bash -c` e comando montado em variável ou entre crases (no Bash) passam sem conferência, e a branch é lida antes de o comando rodar (em `git switch outra && git push`, vale a anterior). Sem o comando `python`, se o hook passar de 120 s ou se ele falhar antes de achar o plano, o comando segue sem conferência. Sem ninguém para responder (`claude -p`), a confirmação vira recusa. Não foi verificado se ela aparece numa sessão em `bypassPermissions`.
- Se houver outro hook de PR na máquina que procure evidência em outra pasta, ele continua valendo.
- Histórico das avaliações: `~/.gateflow/evaluations.md`. Conversas e trechos que não contam: `~/.gateflow/exclusoes.json` (formato no cabeçalho de `tools/evaluate.py`).
