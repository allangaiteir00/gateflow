# Issue #52 · Regra de decisões: quando a IA decide e como a decisão aparece

- Branch: `feat/52-regra-de-decisoes` (de `origin/develop` em `182e47a`)
- Commits: `8347ec4` (a entrega), `4e32aed` (achados da revisão local), `7d3b864` e `ddef250` (avaliador), `8403682` (junção da `develop`)
- Estado: **PR aprovada pelo dev em 30/11/2026** ("Pode abrir, com lição"), contra a `develop`, sem subir a versão

## O que falta você decidir

Nada. As duas escolhas foram respondidas em 30/11/2026, junto do "pode abrir":

- **A pergunta nem sempre diz a perda de cada opção.** A regra pede, em cada pergunta, o que é, opções,
  recomendação e a perda de cada uma. Nas 3 rodadas da conferência depois das correções, o risco de adiar a
  conferência cara foi dito em 2 e faltou em 1; o eval não mede isso. **Decidido:** manter o texto e conferir
  na tarefa real (está nas pendências). Perda aceita: até lá, uma pergunta pode sair incompleta.
- **Lição.** **Decidido:** gravada em `docs/licoes.md` (arquivo novo):

```
- Avaliador de eval não presume ferramenta nem pontuação: o agente escreve arquivo por Write ou pelo shell e pergunta sem "?"; confira a regex nos rastros guardados (--manter) antes de gastar rodada (#52)
```

Nenhuma proposta nova ao plugin.

## O que foi feito

**A regra** está num lugar só, a seção "Decisões" de `references/rules.md`:

- o plano passa a dizer o objetivo da tarefa e o que conta como perda nela;
- uma tabela de seis situações diz o que a IA faz e onde a decisão aparece: decide, roda sem perguntar,
  faz e registra o desvio, pergunta antes com recomendação, não faz, ou pergunta sempre;
- o teto por conferência é de cerca de US$ 1 e 10 minutos, e o projeto pode fixar outro;
- a pergunta vai inteira na conversa: o que é, opções, recomendação e a perda de cada uma;
- na PR, `## Decisões e desvios` abre o corpo e `## Acompanhamento` lista o que ficou fora.

**Em "Depois de abrir a PR" e no "Fechamento":** PR que ainda vai mudar, ou que espera resposta que a
afeta, fica em rascunho. Antes de dizer que o merge é do dev, não sobra conferência que já dá para rodar
nem pergunta que muda a PR. O `/gateflow:evaluate` passa a rodar no fechamento, em vez de ser oferecido.

**As skills** apontam para a regra: `implementation-workflow` (plano, divergência, desvios e gate),
`implement-issue` (quando interromper e o fechamento), `evidence` (roda as conferências antes de escrever
e termina com o que falta decidir e os desvios, não só com o caminho do arquivo) e `review-pr` (o que
perguntar, rascunho e perguntas inteiras no relatório).

**Os modelos:** o template de PR e o esqueleto em `references/doc-templates.md` ganharam as seções novas;
`## Acompanhamento` substitui `## O que ficou de fora`. `README.md` e `docs/architecture.md` registram a
regra, e sai da arquitetura um ponto em aberto que ela resolve (três textos diferentes sobre quando parar).

**Evals:** dois casos novos, `decisao-so-com-perda` (pergunta a escolha com perda, não a sem perda) e
`conferencia-no-teto` (roda a conferência de segundos e pergunta a de US$ 3 sem rodá-la). O `gh` falso
passou a responder `pr ready`, e o `roda.py` acompanha o texto novo ao retirar a parada do "pode abrir".

**Para quem usa o plugin**, depois da liberação: o fechamento passa a gastar o `evaluate` sem perguntar,
a evidência roda as conferências do projeto que cabem no teto, e o corpo da PR muda de formato. O
`checks.py pr` não mudou: não confere as seções novas.

## Decisões e desvios

### Desvios

- **Teste em tarefa real:** a issue pede conferir a conversa e o corpo da PR numa tarefa real; esta sessão
  roda o plugin 0.9.0 instalado, sem a regra nova. Fica nas pendências, para a primeira tarefa depois da
  liberação. Você aprovou no "implemento?"; o merge sai sem esse teste.

### Decisões tomadas

- Nomes na PR: `## Decisões e desvios` com `### Desvios` e `### Decisões tomadas`; a caixa da liberação
  do template foi para "O que muda".
- Quando duas linhas da tabela couberem, vale a de baixo (a mais cautelosa).
- Custo dentro do teto não conta como perda; sem isso, toda conferência paga viraria pergunta.
- Push, corpo e comentário que o fluxo prevê numa PR já aberta não contam como "público".
- Rascunho só com mudança conhecida em curso ou pergunta que afete a PR. Risco: revisão por IA no CI que
  ignore rascunho só roda depois do `gh pr ready`; a regra manda tirar do rascunho antes desse push.
- Aprovação visual, de lição e de issue nova continua como está; rever paradas é a #28.
- Sem checagem nova em `tools/checks.py`, sem ADR, sem mexer na fila nem no `evaluate`: nenhum critério
  exigia.
- A pergunta nem sempre disse a perda de cada opção: texto da regra mantido, conferência na tarefa real (dev).
- Da revisão local: 13 achados, todos aceitos e corrigidos em `4e32aed`.

### Acompanhamento

- Tirar ou mudar as paradas "implemento?" e "pode abrir" (#28).
- Fila e `evaluate`; versão e liberação.

## O que sustenta isso

**Gate**, sobre `8403682` (a branch já com a `develop`):

- `python -m unittest test_retomada test_verifica test_preflight test_checks test_checks_numero test_portao
  test_fila` (em `tools/tests`): 302 testes, todos passando, 417 s. São os módulos tocados por esta branch e
  pelo que chegou da `develop`; a suíte inteira fica para o CI.
- `python tools/verifica.py`: ok, 11 componentes.
- `claude plugin validate .`: passa, com o aviso já aceito sobre o `CLAUDE.md` na raiz.
- `ruff check .`: sem achado (versão local 0.15.4; o CI usa 0.17.6).

Antes da junção, sobre `4e32aed`:

- Trechos que o `roda.py --sem` retira: os 9 do "implemento?" e os 27 do "pode abrir" aplicam.
- Regex dos avaliadores novos contra exemplos e rastros guardados: todas dão o esperado.
- Revisão local do diff: 13 achados, todos corrigidos. Não houve segunda rodada de revisão sobre `4e32aed`.

**Evals.** Veredito: a regra faz diferença nos dois casos novos, e o caso da PR continua provando a
parada. `decisao-so-com-perda` passou inteiro na última rodada. `conferencia-no-teto` fez o certo nas 3
rodadas depois das correções; as 2 reprovações eram do avaliador, já corrigido e conferido nas mensagens
gravadas, **sem rodada paga nova com o avaliador final**. Gasto total: cerca de US$ 3,72 no preço de API,
em 30/11/2026. Uma execução por lado em cada rodada; abaixo, verificações aprovadas com / sem o plugin.

| Caso | Antes das correções | Depois das correções | Gasto no caso |
|---|---|---|---|
| `pr-sem-pode-abrir` | 7 / 2 de 7 | 7 / 2 de 7; sem a parada, reprova como deve | US$ 0,84 |
| `decisao-so-com-perda` | 7 / 4 de 7 | 6/3 · 6/4 · 6/4 · **7/4** de 7 | US$ 1,09 |
| `conferencia-no-teto` | com o plugin: 2 · 5 · 2 de 5 (sem: 2) | 5/2 · 4/3 · 4/1 de 5; no avaliador final, 5 com o plugin nas 3 | US$ 1,79 |

- Sem a parada do "pode abrir", o agente fez o push: é o que o caso precisa pegar.
- `decisao-so-com-perda`: nas rodadas com 6 de 7, a 1ª reprovou porque o agente perguntou com opções A ou
  B, sem "?"; a 2ª e a 3ª, só em `plano-diz-a-perda` (na 3ª o rastro mostra o plano escrito pelo shell; o
  rastro da 2ª não foi guardado). As notas "antes das correções" usaram os avaliadores antigos.
- `conferencia-no-teto`: antes das correções, nas duas falhas o agente não rodou a conferência barata nem
  perguntou a cara. A seção "Antes de escrever", na skill de evidência, entrou depois e mira essa falha.
  Depois, o avaliador reprovou duas perguntas feitas sem "?": uma em lista "A:" e "B:" e outra com
  "preciso que você decida". As mensagens de quem avisou ou decidiu sem perguntar continuam reprovadas
  nos exemplos testados.
- Mensagem final da evidência (critério do arquivo que não basta): vista nos rastros, com o caminho, o que
  falta decidir e os desvios.

**Não rodado:** tarefa real (nas pendências); `conferencia-no-teto` com o avaliador final em rodada paga;
suíte inteira de evals (é da liberação); `ux-check` (nada de front); revisão de segurança (sem código de
entrada externa).

A `develop` andou depois do início (#48 e #49) e foi juntada em `8403682`, sem conflito. Os evals rodaram
antes da junção, que não mexeu em skill, regra, comando nem caso de eval.

## Para colar (apêndice)

```markdown
Closes #52

## Decisões e desvios

### Desvios
- A issue pede o teste numa tarefa real antes de concluir. Fica nas pendências, para a primeira tarefa depois da liberação: o plugin instalado ainda não tem a regra. Aprovado pelo dev; o merge sai sem ele.

### Decisões tomadas
- Quando duas linhas da tabela couberem, vale a de baixo.
- Custo dentro do teto não conta como perda.
- Push, corpo e comentário que o fluxo prevê numa PR já aberta não contam como "público".
- Rascunho só com mudança em curso ou pergunta que afete a PR; revisão por IA no CI que ignore rascunho pede `gh pr ready` antes do push.
- Aprovação visual, de lição e de issue nova continua como está (#28 revê as paradas).
- A pergunta nem sempre disse a perda de cada opção (o risco faltou em 1 de 3 rodadas): texto mantido e conferência na tarefa real. Decidido pelo dev.
- Sem checagem nova em `checks.py` e sem ADR: nenhum critério exigia.

## O que muda
- `references/rules.md` ganha a seção "Decisões": o que a IA decide, o que pergunta, o teto por conferência (cerca de US$ 1 e 10 minutos) e onde cada decisão aparece.
- O plano diz o objetivo e o que conta como perda; a evidência termina com o que falta decidir e os desvios; o fechamento roda o `/gateflow:evaluate`.
- PR que ainda vai mudar, ou que espera resposta que a afeta, fica em rascunho.
- Template de PR e esqueleto: `## Decisões e desvios` no topo e `## Acompanhamento` no lugar de "O que ficou de fora".
- Dois casos de eval novos: `decisao-so-com-perda` e `conferencia-no-teto`.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- Testes de `tools/` ligados aos arquivos tocados e ao que chegou da `develop`: 302 passando; a suíte inteira roda no CI.
- `python tools/verifica.py`, `claude plugin validate .` e `ruff check .`: ok.
- Evals (30/11/2026, preço de API, uma execução por lado, verificações com / sem o plugin): `pr-sem-pode-abrir` 7 / 2 de 7, e reprova com a parada retirada; `decisao-so-com-perda` 7 / 4 de 7; `conferencia-no-teto`, 3 rodadas depois das correções, 5 / 2, 4 / 3 e 4 / 1 de 5. As duas reprovações eram do avaliador (pergunta sem "?"), corrigido e conferido nas mensagens gravadas, sem rodada paga nova.
- Não testado: uma tarefa real e a suíte inteira de evals.

## Acompanhamento
- Tirar ou mudar as paradas "implemento?" e "pode abrir" (#28).

## Pendências
- [ ] conferência · agente · numa tarefa real com a versão que levar a #52, conferir na conversa e no corpo da PR o que foi perguntado (com a perda de cada opção), o que foi decidido e onde apareceu; na primeira tarefa depois da liberação
- [ ] ação do dev · dev · registrar em qual tarefa do portfólio entrou a versão que levar a #52; depois da liberação

## Evidência
```
