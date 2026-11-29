---
name: implementation-workflow
description: "[Gateflow] Base de conhecimento acumulada de como implementar uma issue neste repositório, do zero à PR — validada issue a issue e alimentada pelo evaluate. Não é invocada diretamente; é lida pelo implement-issue e escrita pelo evaluate."
disable-model-invocation: true
user-invocable: false
---

> **Antes de começar** leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md`; onde divergir deste texto, valem as regras.

> **Plugin gateflow.** Raiz do plugin (`<RAIZ>` nos arquivos de apoio): `${CLAUDE_PLUGIN_ROOT}`. Skills e agentes citados aqui são os do plugin: use o prefixo `gateflow:` (ex.: `/gateflow:evidence`, agente `gateflow:ui-tester`). `docs/`, `.github/` e `temp/` são do repositório em que você está. Correção de processo vai na pasta fonte do plugin, nunca na cópia instalada.


# Fluxo de implementação de uma issue (do zero à PR)

Processo passo a passo para implementar uma issue neste repositório — humano ou agente. Validado
nas issues #43, #53, #54, #55, #93, #108, #152, #227, #283, #339, #396, #397 e #434. Complementa
`docs/conventions/issue_guide.md` (como a issue é escrita) e `docs/conventions/pr_guide.md` (como a
PR é entregue e revisada); este documento é o que acontece **entre** os dois.

**Este arquivo é o core — leia inteiro.** O resto carrega sob demanda, só quando o caso aparecer:

| Arquivo | Carregue quando |
|---|---|
| `references/front.md` | a issue toca front (UX, agente `ui-tester`, iteração visual, prints na PR) |
| `references/gate-detalhado.md` | um sintoma do gate aparecer (lint teimoso, banco de teste sujo, falha em massa de RLS, lacuna de cobertura) |
| `ux-qa-flow.md` | quiser o fluxograma dos agentes `ux-designer`/`ui-tester` |

## 0. Orçamento de contexto e de sessão

O custo de uma issue é dominado pelo tamanho do contexto e pela quantidade de subagentes, não pela
quantidade de código. Três regras valem do início ao fim:

- **Carregue só o que a issue precisa.** Guia de convenção, referência deste diretório e doc de
  arquitetura entram quando o caso aparece — não "para ter em mãos". Issue de backend puro não abre
  `references/front.md`; issue de CSS não abre `gate-detalhado.md`.
- **Compacte nas fronteiras naturais**, onde o contexto anterior já virou artefato durável e pode
  ser descartado sem perda: (1) depois da auditoria, com o plano escrito no scratchpad; (2) depois
  do gate mecânico verde, com a evidência já montada em `temp/` pela `/evidence`, antes de abrir a
  PR; (3) **na PR aberta — aqui a fronteira é uma sessão
  nova, não um `/compact`**: o ciclo de revisão roda na skill `/review-pr`, que carrega o diff e o
  achado do revisor, não o histórico da implementação (7h19min de ciclo pós-PR na #434, todas em cima
  do contexto acumulado). O plano no scratchpad e o corpo da PR são o que sobrevive — é para isso que
  eles existem; feche cada fase registrando as decisões nesse plano.
- **Subagente não herda contexto: cada chamada paga o próprio system prompt e relê tudo do zero.**
  Delegue por economia real de turnos (varredura ampla de arquivos de referência), nunca por hábito.
  Agente de trabalho mecânico — ler e citar, montar JSON, rodar ferramenta — roda em `model: sonnet`
  (`issue-auditor`, `ui-tester`); só julgamento sobre código fica em Opus (`multi-angle-reviewer`,
  `ux-designer`).

Enquanto espera qualquer chamada em background (agente OU `Bash`/`PowerShell` com
`run_in_background`), **não chame ferramenta nenhuma** — nem agente "de preenchimento", nem
`ScheduleWakeup` "pra conferir se terminou". O harness notifica sozinho ao concluir; fora de um
`/loop`, `ScheduleWakeup` não faz nada que a notificação já não faça. Escrito na #93, violado na
#108 (4 chamadas inúteis) — se não há ação real a tomar no turno, escreva uma frase e pare.

## 1. Antes de codar: auditar a issue contra o código real

A issue é um contrato, mas contrato não é garantia — ela pode assumir um estado do código que mudou
ou uma dependência que não foi implementada. Antes de escrever qualquer linha:

1. Leia a issue inteira e `docs/conventions/reading_map.md` para saber quais guias ler (e quais **não**).
2. **Verifique no código atual** cada dependência que a issue cita (`Depende de #NN`, um model que
   ela assume existir): grep pelo nome da classe/constante, e `gh issue view NN --json state`.
3. Se a issue cita um projeto de referência, leia o arquivo real antes de portar — não invente a
   partir do nome.
4. **Paralelize a varredura acima de ~6-8 arquivos de referência**: 2-3 chamadas do agente
   `issue-auditor` em paralelo, cada uma com um recorte (ex.: "convenção de model/migration
   control-plane vs. tenant-data", "estrutura de testes deste app"), pedindo o conteúdo **citado
   literalmente**, nunca só um resumo em bullets. Ler tudo em série não muda a qualidade, só o número
   de turnos (~35-40 leituras sequenciais na #54, antes de o agente existir).
5. **Arquivo que a issue já lista como alvo (você vai editar): leia direto com `Read`, não delegue.**
   O `Edit` exige um `Read` de qualquer forma — delegar acrescenta uma ida-e-volta pelo mesmo
   conteúdo. Agente é para arquivo de **referência puro**, que você só vai ler. Delegar alvo custou o
   agente **e** a releitura, duas vezes na mesma série (#108, #152).
6. **Issue com tela/componente novo → `references/front.md`** antes de codar o front.
7. **Antes de codar, diff banco de dev ↔ catálogo do repositório.** `manage.py showmigrations --plan
   | grep "^\[ \]"` tem que sair vazio e, quando a issue mexe em catálogo (`Module`/`MenuItem`/
   `Operation`), compare as linhas do banco com o que as migrations do tree criam. Migration de
   tentativa anterior aplicada e depois descartada do tree deixou dois `MenuItem` iguais no menu e
   dois módulos ativos com o mesmo `href` — a permissão do endpoint novo resolvia pelo módulo errado
   **só no banco local**, invisível em CI e em teste (#434).

**Se algo não bate** (dependência não implementada, constante diferente, convenção conflitando com
um snippet): **pare e reporte** ao arquiteto com as opções e o trade-off de cada uma — não presuma a
decisão (#43/#53).

**Etapa do processo que não pode rodar é decisão do arquiteto, nunca do agente.** Agente previsto
pelo fluxo ausente da lista de agentes (`ui-tester`, `ux-designer`, `issue-auditor`), ferramenta fixa
quebrada (`ux-check`, `test-scope.sh`), gate que não executa no ambiente: **pare e pergunte** antes
de seguir, com o motivo verificado e as alternativas (rodar o prompt do agente por um agente
genérico, consertar a ferramenta, pular com o risco dito). Nunca pule em silêncio nem anote o pulo
só na evidência. Na #519 o `ui-tester` não carregou — `description` do frontmatter acima de ~1.024
caracteres faz o Claude Code descartar o agente sem aviso — e o gate do front foi pulado e só
registrado no `RESUMO.md`. Mantenha a `description` de todo agente curta (até ~500 caracteres); o
detalhe vai no corpo.

**Conteúdo já citado por um agente não é relido "pra conferir".** Antes de cada `Read` de arquivo de
referência, pergunte objetivamente: **vou editar/escrever este arquivo agora?** Se não, procure
primeiro no relatório do agente desta mesma conversa. Distinga **releitura mecânica** (o `Edit` exige
`Read` — inevitável) de **releitura por confirmação** (arquivo que ninguém vai editar — desperdício
puro). Reincidente: ~14 arquivos / ~1.050 linhas relidos após um relatório completo (#55); 5 dos 9
`Read`s diretos em arquivos nunca editados, já citados por inteiro (#396); e o mesmo em #93.

**Verifique se o agente citou código literal antes de confiar na economia — não assuma.** Pedir
"conteúdo completo, não parafraseado" não garante obediência: um agente devolveu só bullets, outro um
resultado grande demais que virou arquivo persistido truncado (#108). Nesse caso a reação certa não é
religar tudo à mão (~30 `Read`/`Grep`): (1) confira se há trecho de código literal, com bloco/aspas;
(2) releia só o que você vai **editar/escrever** de fato — não o que será apagado por `git rm` nem o
que a issue já disse que não muda; (3) resultado persistido grande, pagine com `offset`/`limit`.

## 2. Planejar antes de tocar em código

Escreva um plano no scratchpad (nunca commitado) listando, por etapa: arquivos a criar/alterar, o
contrato exato de cada um (assinatura, campos), e o que fica de fora. Pega inconsistência antes de
virar código, serve de checklist enquanto implementa, e é o que permite compactar o contexto da
auditoria (seção 0).

## 3. Uma branch por issue — e o que fazer quando uma depende da outra

- Uma branch por issue, a partir da `develop`. Nunca misture o código de duas issues na mesma
  branch/commit, mesmo quando uma depende fisicamente da outra.
- **Issue B depende da issue A ainda não mergeada**: crie a branch de B a partir da branch de A (para
  trabalhar em paralelo) e **rebase B sobre a `develop` atualizada** quando A mergear, para a PR de B
  não arrastar os commits de A.
- **A PR é sempre contra `develop`** — nunca contra a branch de A, mesmo enquanto A não mergeou. O
  item acima vale para a branch de trabalho local, não para a base da PR. Dependência não mergeada
  vira **aviso no corpo da PR** ("Bloqueada: depende da PR #NN"), nunca troca de base para "esconder"
  o diff (#283; ver `feedback_pr_base_must_be_develop.md` na memória).
- **Toda vez que a `develop` entrar na branch (merge ou rebase), rode `manage.py migrate` no banco de
  dev.** O banco não se atualiza sozinho e toda validação manual passa a rodar contra um schema mais
  velho que o código. `git diff --name-only <antes>..<depois> -- '*/migrations/*.py'` responde em 2
  segundos se precisa (#434).

## 4. Implementar: guia > snippet da issue, quando os dois conflitam

Quando um trecho ilustrativo da issue conflita com um guia (`python_guide.md`/`django_guide.md`/
etc.) — ex.: a issue mostra `Meta` com `verbose_name`, mas o guia proíbe — **siga o guia**. O snippet
costuma vir de um projeto de referência com convenções ligeiramente diferentes. Documente o desvio
(seção 8).

**Teste camada por camada (model → migration → appservice → viewset), não "código todo, depois teste
todo, depois uma rodada gigante".** Rodar o `pytest` do arquivo recém-escrito dá sinal isolado; a
rodada combinada mistura a origem das falhas. Uma primeira rodada combinada devolveu 15 falhas de
RLS (artefato de combinação) **e** 3 `IntegrityError` reais na mesma saída, e levou ~65s de triagem
extra só para separar sinal de ruído (#152).

Armadilhas de migration e de factory que já custaram rodada — leia quando o caso aparecer:
`references/gate-detalhado.md`.

## 5. Antes de abrir a PR: rodar o gate de CI localmente

```
uv run pre-commit run --from-ref develop --to-ref HEAD   # ruff + mypy
uv run python manage.py makemigrations --check --dry-run
uv run pytest --cov --cov-report=xml --cov-report=term-missing
uvx diff-cover coverage.xml --compare-branch=develop --fail-under=70
```

**O escopo da rodada sai do diff, mecanicamente — não do seu julgamento sobre o tamanho da
mudança.** Decidir "no olho" erra nos dois sentidos: roda a suíte inteira quando não precisava, e
espera minutos por um resultado que não responde nada. Rode a ferramenta antes da primeira rodada:

```
bash ${CLAUDE_PLUGIN_ROOT}/tools/test-scope.sh
```

Ela lê o diff (commitado, não commitado e untracked) e imprime a invocação pronta, em três saídas
possíveis:

- **NENHUMA** — o diff só toca template/JS/CSS/doc. Nenhum teste de pytest muda de resultado por
  causa disso: o gate é o agente `ui-tester` (`references/front.md`) e o `pre-commit` nos arquivos tocados.
- **ESCOPADA** — roda só os apps tocados, com a linha de `--cov` já montada com os módulos do diff.
- **COMPLETA** — o diff toca `apps/core`, `apps/tenant` ou `base/settings`: o raio de alcance não é
  enumerável pela auditoria. Rode o escopo direto localmente e **deixe o repositório inteiro para o
  CI** — é para isso que o job "Tests" existe.

**Teto de tempo: rodada escopada acima de ~3 minutos é sinal de escopo errado, não de espera.**
Estreite para os arquivos de teste dos módulos que mudaram em vez de ficar aguardando — o resultado
de uma rodada larga demais chega tarde e ainda mistura a origem das falhas (seção 4).

**Nunca rode a mesma suíte duas vezes para extrair informação diferente do mesmo resultado.** Peça o
formato certo de uma vez (`-rf`, `--tb=no -q`) e **nunca canalize a saída para `tail -N`** — o corte
engole a lista de `FAILED` e obriga a segunda rodada: 2m50s (#434) e 5m32s em duas reincidências
(#460).

**Teste de appservice que mocka o próprio appservice não prova o caminho do cliente: para cada filtro
e cada token de ordenação que a tela expõe, tenha um teste atravessando o endpoint real (`Client()`).**
Viewset com o service mockado prova só o repasse da querystring; appservice chamado direto não passa
pela whitelist compartilhada. `?order_by=score` levantava `FieldError` (500) e o `ai-review` achou os
casos em rodadas separadas: **45m11s de retrabalho** + duas rodadas de CI (6m47s + 6m18s) (#434).
Service async de pipeline (`apps/*/services/`) roda como service, não só o método.

**Releia `pr_guide.md`/`python_guide.md` frescos do disco antes de cada autoverificação de
comentário/vocabulário** — em conversa longa, "lembrar" a regra do começo é ler uma versão
desatualizada. E rode a varredura contra o **arquivo tocado inteiro** (`git diff --name-only
develop`), não só `git diff -U0`: a regra das seis categorias vale para o arquivo todo, inclusive
linhas que esta PR não mudou (#339).

**`pytest --cov`/`diff-cover`: uma vez só, depois da auto-revisão, escopado ao que o diff tocou.**
As checagens rápidas já dão sinal para entrar na revisão; a revisão costuma exigir rodar tudo de
novo, e pagar antes *e* depois é o mesmo custo duas vezes pelo mesmo commit final (#93, #152).

**Sempre com `COVERAGE_CORE=sysmon`** — a mesma suíte custou 229.34s sem `--cov` e 1235.06s com ele,
**5,4×**, e ~1000 daqueles segundos eram instrumentação, não hardware (#152). Já está no `env` do
`settings.local.json`; mantenha na linha de comando quando rodar fora dele.

Lacuna de `diff-cover` fecha com **teste novo**, nunca com padrão mais baixo — inclusive acessores
síncronos, branches defensivos e encadeamentos que a seção "Testes" da issue não listou (#43/#53).

**Issue com front não termina aqui** — o agente `ui-tester` e o aval visual do arquiteto são parte do gate:
`references/front.md`.

## 6. A revisão é o `ai-review` do CI — não construa um fluxo próprio em paralelo

O job `ai-review` de `.github/workflows/codereview.yml` já roda, em toda PR, uma revisão de IA sobre
o diff inteiro contra `.github/prompts/ai_pr_review_system.md` — as mesmas dimensões que uma
auto-revisão multi-ângulo local tentaria reproduzir. **Não construa uma segunda revisão equivalente
por padrão.**

**Fluxo:** gate mecânico verde → abra a PR → o primeiro round do `ai-review` **é** a revisão (trate
os achados pela seção 9). Fleet local só quando a PR genuinamente não pode ser aberta ainda, ou a
pedido explícito do usuário.

**Exceção, se a issue tocou front: "gate verde" ainda não é a hora de abrir a PR** — falta o agente
`ui-tester` e o aval visual explícito do arquiteto (`references/front.md`). Abrir na verde mecânica custou
7h19min de implementação depois da PR aberta e 3 `CHANGES_REQUESTED` (#434).

**Todo push abre uma rodada de review — leia a do push anterior antes de commitar de novo.** Push de
meio de caminho (merge da `develop`, commit intermediário) dispara o `ai-review` do mesmo jeito. Um
`CHANGES_REQUESTED` ficou 50 minutos sem tratamento por isso (#434); `gh run list --branch <branch>
--limit 3 --json headSha,conclusion` custa uma chamada.

**Antes de reagir a uma falha do `ai-review`, confira qual *step* falhou:**

```
gh run view <run-id> --json jobs -q \
  '.jobs[] | select(.name=="AI PR Review") | .steps[] | {name,conclusion}'
```

- **`Postar review na PR` rodou e a review aparece em `gh pr view <PR> --json reviews`** → a revisão
  foi postada. O job "falha" de propósito (`core.setFailed`) quando o texto contém "REQUER MUDANÇAS"
  — é o funcionamento esperado. Leia e corrija; não rode nada localmente para "confirmar".
- **`Postar review na PR` = `skipped`** → o step anterior abortou antes de gerar texto e **não existe
  review em lugar nenhum**. Só neste caso, reproduza com **um** agente rodando o prompt exato de
  `.github/prompts/ai_pr_review_system.md` contra o diff — não um fleet de 3-9 agentes.

Os dois casos aconteceram na mesma PR, em rounds seguidos (#227) — a pergunta "a culpa é minha?" tem
resposta verificável em uma chamada.

**Achado sobre docstring/comentário que viola uma das seis categorias proibidas: REMOVA a frase, não
a reescreva**, quando a informação não for essencial ao contrato. Reescrever mantendo a ideia troca
uma categoria proibida por outra e custa uma rodada de CI inteira: a mesma docstring foi apontada
como C3, reescrita, apontada como C4, e só parou quando a frase foi cortada inteira (#396). Pergunte
"essa frase precisa existir aqui, ou cabe melhor num ADR?" antes de reformular.

**Verifique cada candidato antes de agir** — de agente local ou do `ai-review`, a disciplina é a
mesma: rode o experimento você mesmo quando dá (um agente disse que um import local "evita ciclo" →
mova pro topo e rode `manage.py check`), compare com o padrão de referência, descarte falso positivo
com evidência concreta, corrija só o que é real **e** está no escopo. O resto vai para a seção 8.

**Releia o texto exato da restrição de escopo antes de descartar um achado como "fora de escopo".**
"Não tocar apps/X" lido como se cobrisse `apps/X/tests/`, quando a issue restringia só os *models*,
transformou uma correção barata em uma rodada inteira depois — commit, push, editar a PR (#54).

**Fleet excepcional (PR que ainda não pode ser aberta):** vertentes 1-8 delegáveis ao agente
`multi-angle-reviewer`, uma chamada por vertente, em paralelo, com o diff no prompt; a 9 fica com você.
1. Linha a linha (o hunk e a função ao redor) · 2. Comportamento removido (a invariante da linha
deletada continua valendo?) · 3. Rastreamento cross-file (quem chama, quem é chamado) · 4. Reuso
(reinventa algo de `apps/core/` ou do DS em `style.css`?) · 5. Simplificação · 6. Eficiência (I/O
redundante, N+1) · 7. Altitude (camada certa ou band-aid sobre infra compartilhada?) · 8. Convenções
(só violação citável: regra exata + linha exata) · 9. **Contrato da issue** — releia cada critério de
aceite e confirme que existe teste ou comportamento correspondente; é barato e não precisa de agente.

**Calibre o esforço ao tamanho do diff.** 5 agentes em paralelo (~467k tokens) convergiram em 2
achados reais que 1-2 agentes com escopo combinado teriam achado por uma fração (#54) — e foi o
`ai-review` do CI, não uma revisão local, que achou o bug mais sério de outro diff (#227).

## 7. Um bug real encontrado na revisão é corrigido ali mesmo, com teste

Bug de verdade (ex.: `UPDATE_FIELDS` de um `bulk_create` sem uma coluna `auto_now`, congelada no
upsert) se corrige antes de abrir a PR, com o teste que comprova o comportamento — nunca numa PR de
acompanhamento.

## 8. Documentar desvios no corpo da PR — nunca esconder

O corpo da PR (template do `pr_guide.md`) ganha uma seção explícita com:

- o que diverge do texto literal da issue, e por quê (guia > snippet, seção 4);
- o que a revisão encontrou e você decidiu **manter como está**, com o motivo;
- riscos conhecidos e conscientemente fora de escopo.

É isso que permite a um revisor confiar no "sem nada a mais" sem redescobrir tudo sozinho.

**Esse material não é escrito na hora de abrir a PR — ele é montado antes, pela skill `/evidence`,
e é o que o arquiteto lê para decidir se a PR abre.** Ela gera `temp/evidencia/evidencia-<issue>/RESUMO.md`
(`temp/` é gitignorado) com blocos prontos e separados por destino — corpo da PR e comentário da PR —
mais a evidência do gate (o que rodou, com número real, e **o que não rodou e por
quê**) e os critérios de aceite um a um. Postar ou abrir a PR é ação manual do
arquiteto; o agente não faz nenhuma das duas.

Depois do "pode abrir", a evidência é versionada e o corpo da PR ganha a seção `## Evidência`
gerada por `tools/evidencia_pr.py`: link absoluto para o `RESUMO.md` e os prints embutidos, no
commit da evidência (passo 1 do `implement-issue`). Quem abre a PR vê a evidência sem clonar.

## 9. Depois da PR aberta: responder à revisão sem se desviar do escopo

Esta fase tem skill própria (`/review-pr <n>`), que a roda em sessão limpa — o que está aqui é a
regra; o roteiro de execução está lá.

- **Ponto crítico**: corrige na mesma branch, roda o gate de novo (seção 5), commit novo (nunca
  amend), comenta na PR explicando a correção e o porquê da decisão.
  - **Correção só textual** (docstring/comentário/vocabulário, sem linha executável mudando): o gate
    é `ruff`/`mypy` — não reabra `pytest --cov`/`diff-cover`. Confirme com `git diff --stat` antes de pular.
  - **Achado é categoria, não ocorrência: varra a branch inteira pelo mesmo padrão antes de responder.**
    Corrigir só os pontos citados deixou 2 sobras que a rodada seguinte achou (#283) e, quando o achado
    foi "docstring justifica o desenho", 20 sobras em 8 arquivos — a segunda rodada devolveu "não
    corrigida desde a anterior" e custou 12m20s de CI só para repetir o recado (#460).
  - **Achado de N+1 só está corrigido quando a contagem de consultas para de crescer com N — meça
    antes e depois.** Tirar o custo fixo de dentro do laço e deixar o laço é correção parcial: 413 →
    58 consultas passou na sua leitura e voltou na rodada seguinte; a consulta única fechou em 14
    (#460). Meça com `CaptureQueriesContext`/`connection.queries` e compare a saída, não só o tempo.
- **Sugestão não-bloqueante**: decida explicitamente — corrigir agora, aceitar documentando, ou virar
  acompanhamento (seção 10). Não ignore em silêncio.
- **Correção que depende de código já mergeado por outra PR**: não edite a PR/branch antiga. Issue
  nova + branch a partir da `develop` atualizada + PR própria (`Closes #NN`) — foi assim que o achado
  da PR #57 virou a issue #58.

## 10. Dívida técnica identificada mas fora de escopo agora

Achado real cujo conserto exigiria tocar código de outra issue já mergeada, ou que só faz sentido
quando um 3º caso semelhante aparecer (dois métodos quase idênticos esperando o terceiro estágio):
documente, sinalize a decisão de manter, e deixe — extrair cedo demais arrisca errar a forma do helper.

**"Documentar" é comentar na PR — não é abrir issue nova por conta própria.** Abrir issue é ação
**pública** (visível pro time, consome número, gera notificação): trate como qualquer ação fora do
reversível-e-local. Só abra issue de acompanhamento com pedido explícito do usuário ou depois de
perguntar — inclusive quando o pedido foi "corrija os pontos da revisão", que é ambíguo entre aplicar
a correção e registrar a dívida. 4 issues foram criadas sozinhas a partir de 4 sugestões não-bloqueantes
numa PR já aprovada (#108).

## Resumo — checklist

Front tem checklist próprio em `references/front.md`.

- [ ] Issue auditada contra o código real (dependências, constantes, convenções), com a varredura
      paralelizada (`issue-auditor`) acima de ~6-8 arquivos de referência.
- [ ] Antes de cada `Read` de arquivo não-alvo: "vou editar este arquivo agora?" — se não, procurar
      no relatório do agente em vez de reabrir.
- [ ] Arquivo-alvo lido direto com `Read`, não delegado a agente.
- [ ] `showmigrations --plan | grep "^\[ \]"` vazio, e catálogo do banco de dev conferido contra as
      migrations do tree.
- [ ] `migrate` rodado depois de cada merge/rebase da `develop` (ou diff de migrations vazio, comprovando).
- [ ] Inconsistência encontrada → reportada e decidida com o arquiteto, não presumida.
- [ ] Plano escrito no scratchpad; contexto compactado nas fronteiras (pós-auditoria, pré-PR, pós-PR).
- [ ] Branch por issue; **PR sempre contra `develop`**, dependência não mergeada vira aviso no corpo.
- [ ] Guia > snippet em caso de conflito; desvio documentado na PR.
- [ ] Cada camada testada ao ser escrita, não só numa rodada combinada no final.
- [ ] Rodada de teste escalada ao diff; nenhuma suíte rodada duas vezes pelo mesmo estado de código.
- [ ] Cada filtro e cada token de ordenação com teste atravessando o endpoint real (`Client()`).
- [ ] `pr_guide.md`/`python_guide.md` relidos frescos do disco, e a varredura cobriu o arquivo tocado
      inteiro, não só as linhas do diff.
- [ ] `pytest --cov`/`diff-cover` rodado **uma vez só**, depois da revisão, escopado aos apps do diff
      (repo inteiro só se tocar `apps/core`/`apps/tenant`/`base/settings`); lacunas fechadas com teste.
- [ ] PR aberta logo após a decisão do arquiteto sobre a evidência — nenhum fleet local por padrão;
      o `ai-review` do CI é a revisão, conduzida por `/review-pr` em sessão limpa.
- [ ] Rodada de `ai-review` do push anterior lida antes de commitar de novo.
- [ ] Falha do job `AI PR Review` diagnosticada pelos *steps*, não pela conclusão do job.
- [ ] Achados verificados empiricamente antes de agir, com o texto exato da restrição de escopo relido
      antes de qualquer descarte; passada direta pelos critérios de aceite feita.
- [ ] Achado de categoria proibida em docstring corrigido **removendo** a frase, não reescrevendo.
- [ ] Achado da revisão varrido na branch inteira, não só nas ocorrências citadas.
- [ ] Correção de N+1 fechada com contagem de consultas medida antes e depois.
- [ ] Nenhuma chamada de ferramenta "de preenchimento" (agente, `ScheduleWakeup`) enquanto espera
      background — só aguardar a notificação.
- [ ] Bug real corrigido com teste antes da PR; corpo da PR documenta desvios, o que foi mantido de
      propósito e os riscos conhecidos.
- [ ] `/evidence` rodada ao fim do gate: `temp/evidencia/evidencia-<issue>/RESUMO.md` entregue ao arquiteto —
      a PR só abre depois da decisão dele, e postar é ação manual dele.
- [ ] Achado do tipo "método X só olha o campo legado" disparou `grep` do padrão no arquivo inteiro.
- [ ] Correção só textual rodou apenas `ruff`/`mypy`.
- [ ] Sugestão não-bloqueante virou **comentário na PR**; issue nova só com pedido explícito do usuário.
