---
name: implementation-workflow
description: "[Gateflow] Base de conhecimento acumulada de como implementar uma issue, do zero à PR, em qualquer projeto — alimentada pelo evaluate. Não é invocada diretamente; é lida pelo implement-issue e escrita pelo evaluate."
disable-model-invocation: true
user-invocable: false
---

> **Antes de começar** leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md`; onde divergir deste texto, valem as regras.

> **Plugin gateflow.** Raiz do plugin (`<RAIZ>` nos arquivos de apoio): `${CLAUDE_PLUGIN_ROOT}`. Skills e agentes citados aqui são os do plugin: use o prefixo `gateflow:` (ex.: `/gateflow:evidence`, agente `gateflow:ui-tester`). `docs/`, `.github/` e `temp/` são do repositório em que você está. Correção de processo vai na pasta fonte do plugin, nunca na cópia instalada.


# Fluxo de implementação de uma issue (do zero à PR)

Processo passo a passo para implementar uma issue — humano ou agente. Os guias do repositório dizem
como a issue é escrita e como a PR é entregue; este documento é o que acontece **entre** os dois.

**Este arquivo é o core — leia inteiro.** O resto carrega sob demanda, só quando o caso aparecer:

| Arquivo | Carregue quando |
|---|---|
| `references/front.md` | a issue toca front (UX, agente `ui-tester`, iteração visual, prints na PR) |
| `references/gate-detalhado.md` | um sintoma do gate aparecer (lint teimoso, banco de teste sujo, falha em massa, lacuna de cobertura) |
| `references/django.md` | o projeto é Django (tem `manage.py`) |
| `ux-qa-flow.md` | quiser o fluxograma dos agentes `ux-designer`/`ui-tester` |

## 0. Orçamento de contexto e de sessão

O custo de uma issue é dominado pelo tamanho do contexto e pela quantidade de subagentes, não pela
quantidade de código. Três regras valem do início ao fim:

- **Carregue só o que a issue precisa.** Guia de convenção, referência deste diretório e doc de
  arquitetura entram quando o caso aparece — não "para ter em mãos". Issue sem front não abre
  `references/front.md`; ajuste de estilo não abre `gate-detalhado.md`. A saída de ferramenta
  também fica no contexto: de arquivo grande, ache a linha com `Grep` e leia o intervalo
  (`offset`/`limit`), ampliando quando não bastar; diff, primeiro o `--stat`, depois por arquivo;
  comando que só confirma roda no modo curto do próprio programa (`-q` ou equivalente); saída longa
  vai para um arquivo, de que se lê o trecho que importa, nunca ele inteiro.
- **A tarefa tem de sobreviver a um resumo do contexto e à troca de sessão.** Quem compacta é o
  Claude Code, pela janela configurada (`autoCompactWindow`), ou o dev, com `/compact`: o agente não
  executa esse comando. A cada troca de título e a cada parada (ao fazê-la e ao ser respondida),
  atualize o cabeçalho e as decisões do plano (seção 2); com o gate verde, anote nele o que rodou.
  Na tarefa da fila, ao entrar em cada etapa (Plano, Código, Testes, Verificação, Revisão, Evidência e
  Liberação, que é a parada em "pode abrir") rode `python <RAIZ>/tools/etapa.py <nome>` e mude o
  `Próximo passo`: a fila mostra o `Estado` e os dois enquanto a tarefa roda. O comando põe a `Etapa`
  no cabeçalho, recusa nome de fora da lista e marca como pulada a etapa que ficou para trás; não
  escreva esses campos à mão. Diga junto os passos da etapa, de 2 a 5, em palavras simples (frase
  curta, sem sigla nem nome de arquivo): `etapa.py <nome> --passos "a; b; c"`. Ao fechar um passo,
  `python <RAIZ>/tools/etapa.py passo`, na mesma chamada do comando que você já ia rodar: é o que o
  painel mostra como feito, fazendo e falta.
  **Retomada** (sessão nova ou depois de um resumo): leia o plano, confira branch, git e PR contra
  ele (divergiu, vale o repositório) e siga da fase registrada, sem refazer o plano; parada pendente
  continua pendente. Plano em outro worktree: trabalhe naquela pasta. O ciclo de revisão, a fase mais
  longa, roda na skill `/review-pr`, isolada em subagente: carrega o diff e o achado do revisor, não o
  histórico da implementação.
- **Subagente não herda contexto: cada chamada paga o próprio system prompt e relê tudo do zero.**
  Delegue por economia real de turnos (varredura ampla de arquivos de referência; conferência de
  saída volumosa de que só a conclusão interessa), nunca por hábito.
  Ao ler a tarefa, separe o que pede análise do que é só rodar (comando fixo ou repetido): o só rodar
  vira script (guardar vem depois: `rules.md`, "Reaproveitar") e suíte ou log longo não se roda aqui: um
  `general-purpose` com `model: haiku` roda e devolve só as falhas (saída curta, rode você).
  Agente roda em `model: sonnet` quando o trabalho é mecânico — ler e citar, montar JSON, rodar
  ferramenta (`issue-auditor`, `ui-tester`) — ou quando a medição mostrou que basta (o subagente da
  revisão local, seção 6); o `ux-designer` usa o modelo da sessão.

Enquanto espera qualquer chamada em background (agente ou comando), **não chame ferramenta
nenhuma** — nem agente "de preenchimento", nem `ScheduleWakeup` para conferir se terminou. O harness
notifica sozinho ao concluir. Sem ação real a tomar no turno, escreva uma frase e pare.

## 1. Antes de codar: auditar a issue contra o código real

A issue é um contrato, mas contrato não é garantia — ela pode assumir um estado do código que mudou
ou uma dependência que não foi implementada. Antes de escrever qualquer linha:

1. Leia a issue inteira e os guias que o projeto indica para o assunto (`CLAUDE.md`, índice de
   documentação) — só os que se aplicam. Existindo `docs/licoes.md` (seção 8), leia-o também: o plano
   anota em `## Decisões` as lições que valem para a tarefa.
2. **Verifique no código atual** cada dependência que a issue cita (`Depende de #NN`, uma classe que
   ela assume existir): grep pelo nome, e `gh issue view NN --json state`.
3. Se a issue cita um projeto de referência, leia o arquivo real antes de portar — não invente a
   partir do nome.
4. **Issue que cita dependências ou mais de 6 arquivos de referência vai para o agente
   `issue-auditor`**; varredura ampla, 2-3 chamadas em paralelo, cada uma com um recorte (ex.:
   "convenção de modelo de dados", "estrutura de testes deste módulo"), pedindo o conteúdo **citado
   literalmente**, nunca só um resumo em bullets.
5. **Arquivo que a issue já lista como alvo (você vai editar): leia direto com `Read`, não delegue.**
   O `Edit` exige um `Read` de qualquer forma. Agente é para arquivo de **referência puro**, que você
   só vai ler.
6. **Issue com tela/componente novo → `references/front.md`** antes de codar o front.
7. **Ambiente local em dia antes de codar:** dependências instaladas e migrações aplicadas. Quando a
   issue mexe em dado semeado (catálogo, permissão, menu), compare o banco local com o que o
   repositório cria: resto de tentativa descartada só aparece na sua máquina, nunca no CI.

**Se algo não bate:** com dependência não implementada, pare e pergunte. No resto (constante
diferente, convenção conflitando com um snippet), se você segue ou pergunta antes sai de
`<RAIZ>/references/rules.md`, "Decisões" — não presuma a resposta do dev.

**Etapa do processo que não pode rodar é decisão do dev, nunca do agente.** Agente previsto pelo
fluxo ausente da lista de agentes (`ui-tester`, `ux-designer`, `issue-auditor`), ferramenta fixa
quebrada (`ux-check`), gate que não executa no ambiente: **pare e pergunte** antes de seguir, com o
motivo verificado e as alternativas (rodar o prompt do agente por um agente genérico, consertar a
ferramenta, pular com o risco dito). Nunca pule em silêncio nem anote o pulo só na evidência.

**Conteúdo já citado por um agente não é relido "pra conferir".** Antes de cada `Read` de arquivo de
referência, pergunte: **vou editar este arquivo agora?** Se não, procure primeiro no relatório do
agente. **Mas verifique se ele citou código literal**, com bloco e linhas: se veio só resumo, ou um
resultado truncado, releia apenas o que vai editar e pagine o resto com `offset`/`limit`.

## 2. Planejar antes de tocar em código

Antes dele vai o resumo no chat (`rules.md`, "Paradas"). Os passos do plano ficam no arquivo: não os liste no chat. Escreva o plano em `temp/plano-<issue>.md`, na raiz do repositório, nunca commitado (no modo Local,
`<issue>` é `T<nnn>`; sem tarefa criada, um nome curto, com o rascunho dela dentro, e renomeie ao
criá-la): se `git check-ignore` não o ignorar, acrescente `temp/` ao arquivo que
`git rev-parse --git-path info/exclude` indica. Ele abre com este cabeçalho, que o hook de início de
sessão lê para apontar a tarefa e o portão do push e da PR, para saber que a branch é dela:

```markdown
# Plano da issue #<n> · <título curto>
- Branch: <branch da tarefa>
- Modo: fila (só na tarefa da fila: `rules.md`, "Paradas")
- Estado: <estado do título>
- Parada pendente: <"implemento?", "pode abrir" ou nenhuma>
- Próximo passo: <uma frase>
- Objetivo: <o que a tarefa entrega>
- Perda: <o que conta como perda nesta tarefa (`rules.md`, "Decisões")>

## Decisões
```

No resto dele, por etapa: o que vai reusar (guia, skill, script), arquivos a criar/alterar, o
contrato exato de cada um (assinatura, campos), os comandos do gate (seção 5) e o que
fica de fora. Pega inconsistência antes de virar código, serve de checklist e é o que sobrevive à sessão (seção 0).

## 3. Uma branch por issue — e o que fazer quando uma depende da outra

- Uma branch por issue. Havendo remoto, também em tarefa local, crie assim:
  `git fetch origin` e `git switch -c <branch> --no-track origin/<base>`; nunca da branch local da base,
  que pode estar atrasada. Nunca misture o código de duas issues na mesma
  branch/commit, mesmo quando uma depende fisicamente da outra.
- **Issue B depende da issue A ainda não mergeada**: crie a branch de B da `origin/<base>` e traga a de A por
  **merge**; quando A mudar ou mergear, B recebe a atualização por merge, sem rebase nem envio forçado.
  Conflito é parada, com o motivo. A fechada sem merge também para B.
- **A PR é sempre contra a base do projeto** — nunca contra a branch de A. Dependência não mergeada
  vira **aviso no corpo da PR** ("Depende de #A (PR #NN); mergear a anterior primeiro"), nunca troca de base para "esconder"
  o diff.
- **Toda vez que a base entrar na branch (merge ou rebase), atualize o ambiente local**
  (dependências, migrações, build); senão a validação manual roda contra um estado mais velho que o
  código. `git diff --name-only <antes>..<depois>` mostra se precisa.

## 4. Implementar: guia > snippet da issue, quando os dois conflitam

Quando um trecho ilustrativo da issue conflita com um guia do projeto, **siga o guia**: o snippet
costuma vir de um contexto com convenções diferentes. Documente o desvio (seção 8).

**Teste camada por camada (dado → regra → interface), não "código todo, depois teste todo".** Rodar
os testes do arquivo recém-escrito dá sinal isolado; a rodada combinada mistura a origem das falhas.

## 5. Antes de abrir a PR: rodar o gate localmente

**Os comandos são os do projeto.** Teste, lint, tipos, build, migração, cobertura e servidor saem do
`CLAUDE.md`, do README e dos workflows do CI; anote no plano. Sem comando definido, pergunte — não
invente nem instale ferramenta por conta própria. O gate local repete o que o CI exige do diff.
Conferência que o `CLAUDE.md` ou um guia pede antes do merge também é do gate: rodar ou perguntar sai de
`<RAIZ>/references/rules.md`, "Decisões".
**Pré-push do projeto** (o preflight o aponta), quando existe, é parte do gate: rode as conferências que ele chama sobre o commit final, antes da evidência; o que envia ou publica (push, `git lfs`, deploy) não roda.

**O escopo da rodada sai do diff, não do seu julgamento sobre o tamanho da mudança.** Liste o que
mudou contra a base, contando o não commitado e o untracked (`git diff --name-only <base>...HEAD`,
`git status --porcelain`):

- **Nada que um teste cubra** (documentação; estilo ou front sem teste automatizado): não rode a
  suíte; rode lint/hooks nos arquivos tocados, e o front vai pelo `ui-tester`
  (`references/front.md`).
- **Código de módulos identificáveis**: rode os testes dos módulos tocados.
- **Base compartilhada ou configuração global** (o alcance não é enumerável): rode localmente o
  escopo direto e **deixe a suíte inteira para o CI**. Sem CI que a rode, rode-a local, uma vez.

**Rodada escopada acima de ~3 minutos é sinal de escopo largo, não de espera.** Estreite para os
arquivos de teste dos módulos que mudaram.

**Nunca rode a mesma suíte duas vezes para extrair informação diferente do mesmo resultado.** Peça o
formato certo de uma vez (o curto do executor, que mantém a lista de falhas) e **não corte a saída**
(`tail`, `head`): o corte engole a lista de falhas.

**Teste que simula a própria camada testada não prova o caminho do cliente:** para cada filtro e cada
ordenação que a tela ou a API expõe, tenha um teste atravessando o ponto de entrada real (requisição,
comando). Job e pipeline também rodam pelo ponto de entrada, não só o método.

**Releia do disco os guias do projeto antes de autoverificar comentário e vocabulário**, e passe a
varredura no **arquivo tocado inteiro**, não só nas linhas do diff.

**Cobertura, quando o projeto a mede: uma vez só, depois da revisão, escopada ao diff** — a
instrumentação multiplica o tempo da suíte. Lacuna fecha com **teste novo**, nunca baixando o limite.

**Issue com front não termina aqui** — o agente `ui-tester` e o aval visual do dev são parte do gate:
`references/front.md`.

## 6. Revisão: a do CI quando existir, sem fluxo próprio em paralelo

**Projeto sem revisão por IA no CI** (nenhum job que poste a revisão na PR, e o modo Local): a
revisão é o `/code-review` sobre o diff, antes da evidência (bloco **Revisão local**, abaixo).

**Projeto com revisão por IA no CI:** o primeiro round dela **é** a revisão (trate os achados pela
seção 9). **Não construa uma segunda revisão equivalente por padrão** — revisão local só quando a PR
não puder ser aberta ainda, ou a pedido do dev. Issue com front ainda espera o `ui-tester` e o aval
visual antes de a PR abrir.

**Todo push abre uma rodada de revisão — leia a do push anterior antes de commitar de novo**
(`gh run list --branch <branch> --limit 3 --json headSha,conclusion`). Push intermediário também
dispara.

**Antes de reagir a uma falha do job de revisão, confira qual *step* falhou**
(`gh run view <run-id> --json jobs`):

- **Revisão postada** (aparece em `gh pr view <PR> --json reviews`): o job pode falhar de propósito
  quando pede mudanças. Leia e corrija; não rode nada localmente para "confirmar".
- **Step que posta foi pulado**: não existe revisão em lugar nenhum. Só neste caso, reproduza com
  **um** agente, usando o prompt que o workflow do job usa, contra o diff.

**Achado sobre comentário ou docstring que viola o guia: REMOVA a frase** quando ela não for
essencial ao contrato. Reescrever mantendo a ideia costuma trocar uma violação por outra e custa mais
uma rodada.

**Verifique cada candidato antes de agir** — de agente local ou do CI, a disciplina é a mesma: rode o
experimento quando dá, compare com o padrão de referência, descarte falso positivo com evidência
concreta, corrija só o que é real **e** está no escopo. O resto vai para a seção 8.

**Releia o texto exato da restrição de escopo antes de descartar um achado como "fora de escopo".**
"Não tocar o módulo X" pode não cobrir os testes dele.

**Revisão local (projeto sem revisão por IA no CI, ou PR que ainda não pode ser aberta):** é o
`/code-review` do Claude Code, chamado por um subagente para rodar no Sonnet. Faça um commit do que
faltar na branch da tarefa (no modo Local, não precisa ser o final) e chame um agente
`general-purpose`, `model: sonnet`, em primeiro plano, com este prompt e a base preenchida
(`origin/<base>` quando houver remoto):

```text
Chame a skill `code-review` com os argumentos `medium --max-findings all <base>...HEAD`. Quando ela
voltar, não verifique nem corrija nada: devolva todos os achados, sem juntar nem cortar. Cada um
começa por uma linha `ACHADO 1.<n> · <classe> · <arquivo>:<linha>`, com a classe `impeditivo`
(severidade important) ou `sugestão` (as outras), seguida do resumo e do cenário de falha. Termine
com a linha `REVISÃO · code-review · achados: <total> · <veredito>`, com o veredito
`REQUER MUDANÇAS` (há impeditivo) ou `OK`, e nada depois dela. Se a skill não existir ou falhar, não
revise por conta própria: devolva só o erro, sem essas linhas.
```

O nível é sempre `medium`, escrito na chamada: sem ele, a skill repete o último que o dev digitou.
Outro nível só a pedido do dev. Skill indisponível, trocada por uma local de mesmo nome que o dev
não escolheu (o preflight avisa) ou relato sem a linha `REVISÃO` é etapa que não rodou (seção 1).
Ela não verifica o que acha: verifique cada achado (acima) e grave as decisões com
`python <RAIZ>/tools/checks.py decisao '1.<n>: aceito · <o que foi achado> · <o que foi feito>'
'1.<m>: descartado · <o que foi achado> · <motivo>'` (várias numa chamada, aspas duplas se o texto
tiver apóstrofo; ele só imprime se todas estiverem no formato). A saída, que o `evaluate` conta, é a
linha `DECISÃO`; texto escrito entre duas ferramentas pode não chegar à transcrição. Cole as linhas em
`## Decisões` do plano. Aceito é o que procede, corrigido agora ou registrado.

Ficam com você, porque ela só lê o `CLAUDE.md`: as **convenções** dos guias e
de `docs/licoes.md` (só violação citável: regra exata + linha exata; divergindo, vale o guia) e o
**contrato da issue** (releia cada critério de aceite e confirme que existe teste ou comportamento
correspondente).

**Segurança:** passo à parte só no projeto cuja revisão por IA no CI não faz a de segurança. Sem
revisão no CI, a revisão local é a única sobre o diff: não rode uma segunda. Antes da evidência,
faça um commit do que faltar na branch da tarefa e rode
`python <RAIZ>/tools/checks.py seguranca [--base <base>]`. Se ele pedir, abra o que ele apontou:
algum item tem contato externo (recebe dado ou acesso de fora, fala com outro sistema, traz código
de terceiro ou muda quem pode o quê)? Com um que seja, ou na dúvida, chame a skill `security-review`
(do Claude Code, sem prefixo) com o intervalo que ele imprimir e verifique os achados como os outros;
avisando que ela não roda neste repositório, faça o que o aviso diz. Sem nenhum, dispense. As listas
são por texto: sabendo de contato externo que elas não apontaram, chame do mesmo jeito, com o
intervalo desde a base. Ponha na evidência o resultado ou, na dispensa, cada item apontado e o porquê.

## 7. Um bug real encontrado na revisão é corrigido ali mesmo, com teste

Bug de verdade se corrige antes de abrir a PR, com o teste que comprova o comportamento — nunca numa
PR de acompanhamento.

## 8. Documentar desvios no corpo da PR — nunca esconder

O corpo da PR (no template do projeto) ganha as seções de `rules.md`, "Decisões", mesmo que o
template não as tenha:

- em **Desvios**: o que diverge do texto literal da issue, e por quê (guia > snippet, seção 4), e o
  risco conhecido que a entrega aceita;
- em **Decisões tomadas**: o que você escolheu sozinho, inclusive o achado da revisão que decidiu
  **manter como está**, com o motivo;
- em **Acompanhamento**: o que ficou conscientemente fora de escopo.

É isso que permite a um revisor confiar no "sem nada a mais" sem redescobrir tudo sozinho.

**Esse material não é escrito na hora de abrir a PR — ele é montado antes, pela skill `/evidence`,
e é o que o dev lê para decidir se a PR abre.** Ela gera `temp/evidencia/evidencia-<issue>/RESUMO.md`
(`temp/` é gitignorado) com o que foi feito, os desvios, a evidência do gate (o que rodou, com número
real, e **o que não rodou e por quê**) e o corpo da PR pronto no apêndice. Nada é publicado antes do
"pode abrir"; com ele, o agente faz o push, abre a PR e comenta o que foi testado e o que não foi.

Depois do "pode abrir", a evidência é versionada e o corpo da PR ganha a seção `## Evidência`
gerada por `tools/evidencia_pr.py`: link absoluto para o `RESUMO.md` e os prints embutidos, no
commit da evidência (passo 1 do `implement-issue`). Quem abre a PR vê a evidência sem clonar.

**Lição da tarefa.** Antes da evidência, veja o que custou retrabalho ou surpreendeu e não se deduz
do código nem dos guias; não haver lição é resposta válida. Lição do **projeto** é uma linha de
`docs/licoes.md` (título `# Lições`): `- <o que fazer e por quê> (#<n> ou T<nnn>)`, sem segredo nem
dado pessoal. O arquivo vai até 4 000 caracteres: cheio, junte ou troque uma antiga. Onde lição e
guia divergem, vale o guia. Lição de **processo** (valeria em qualquer projeto) não entra no arquivo:
é proposta ao plugin, com arquivo, seção e texto, sem nome de projeto, aplicada na pasta fonte ou
aberta como issue do plugin só com o sim (o sinal do `evaluate` é exceção: seção 10). **Nada é gravado sem o dev ver o texto**: ele vai na
evidência, e o arquivo só muda depois da aprovação. A proposta de guardar skill ou script (`rules.md`,
"Reaproveitar") vai junto.

## 9. Depois da PR aberta: responder à revisão sem se desviar do escopo

Esta fase tem skill própria (`/review-pr <n>`) — o que está aqui é a regra; o roteiro de execução
está lá.

- Estado novo (mudança pedida, aprovação, merge) vai para o título e para o cabeçalho do plano
  (seção 2).
- **Ponto crítico**: corrige na mesma branch, roda o gate de novo (seção 5), commit novo (nunca
  amend), comenta na PR explicando a correção e o porquê da decisão.
  - **Correção só textual** (comentário/docstring/vocabulário, sem linha executável mudando): o gate
    é lint e tipos — não reabra testes nem cobertura. Confirme com `git diff --stat` antes de pular.
  - **Achado é categoria, não ocorrência: varra a branch inteira pelo mesmo padrão antes de
    responder.** Corrigir só os pontos citados deixa sobras para a rodada seguinte.
  - **Achado de N+1 só está corrigido quando a contagem de consultas para de crescer com N — meça
    antes e depois.** Tirar o custo fixo de dentro do laço e deixar o laço é correção parcial.
- **Sugestão não-bloqueante**: decida explicitamente — corrigir agora, aceitar documentando, ou virar
  acompanhamento (seção 10). Não ignore em silêncio.
- **Correção que depende de código já mergeado por outra PR**: não edite a PR/branch antiga. Issue
  nova (com o sim, seção 10) + branch a partir da base atualizada + PR própria (`Closes #NN`).

## 10. Dívida técnica identificada mas fora de escopo agora

Achado real cujo conserto exigiria tocar código de outra issue já mergeada, ou que só faz sentido
quando um 3º caso semelhante aparecer: documente, sinalize a decisão de manter, e deixe — extrair
cedo demais arrisca errar a forma do helper.

**"Documentar" é comentar na PR — não é abrir issue nova por conta própria.** Abrir issue é ação
**pública** (visível pro time, consome número, gera notificação). Só abra issue de acompanhamento com
pedido explícito do dev ou depois de perguntar — "corrija os pontos da revisão" é ambíguo entre
aplicar a correção e registrar a dívida. Única exceção: o sinal de problema do `evaluate`, que
`tools/registro.py` registra sem texto livre e só na máquina de quem mantém o plugin (`rules.md`,
"Decisões").

## Resumo — checklist

Front tem checklist próprio em `references/front.md`.

- [ ] Issue auditada contra o código real, com o `issue-auditor` quando ela citar dependências ou
      mais de 6 arquivos de referência; inconsistência resolvida pela regra de decisões, não presumida.
- [ ] Ambiente local em dia antes de codar e depois de cada merge/rebase da base.
- [ ] Plano em `temp/plano-<issue>.md` com os comandos do projeto; cabeçalho e decisões em dia.
- [ ] Branch por issue; **PR sempre contra a base do projeto**.
- [ ] Guia > snippet em caso de conflito; cada camada testada ao ser escrita.
- [ ] Rodada de teste escopada pelo diff, nunca repetida no mesmo estado de código; cada filtro e
      ordenação testado pelo ponto de entrada real.
- [ ] Cobertura uma vez só, depois da revisão; lacuna fechada com teste.
- [ ] Sem revisão por IA no CI: `code-review` em subagente antes da evidência, e guias e contrato da
      issue conferidos por você. Com ela: rodada anterior lida antes de commitar e falha
      diagnosticada pelo *step*.
- [ ] Revisão no CI sem a de segurança: `checks.py seguranca` antes da evidência; pedindo e havendo
      contato externo, `security-review`; dispensa explicada na evidência.
- [ ] Achados verificados antes de agir e varridos na branch inteira; N+1 fechado por contagem.
- [ ] Bug real corrigido com teste; corpo da PR com decisões, desvios e acompanhamento.
- [ ] `/evidence` entregue ao dev; push, PR e comentário só depois do "pode abrir".
- [ ] Sugestão não-bloqueante virou comentário na PR; issue nova só com pedido explícito.
