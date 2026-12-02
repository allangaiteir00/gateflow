# Evidência da issue #88 · provar que a correção fez o sinal parar

- Issue: #88 (G36)
- Branch: `feat/88-prova-da-correcao`, a partir da `origin/develop` com a #86 (registro dos sinais em issues, PR #101) já mergeada
- Commits desta branch: `bdd250a` (registro), `a2477d0` (textos e decisão 0011), `1970a6a` (merge da `develop`), `e97887d` e `0a6b147` (correções da revisão local)
- Estado: PR aberta contra a `develop`

## O que falta você decidir

Nada a decidir.

Lição gravada em `docs/licoes.md`, como proposta:

> - Suíte inteira (`python -m unittest discover -s tools/tests`) passa de 40 minutos nesta máquina: rode em segundo plano com `-v` e a saída em arquivo; com `| tail` ela estoura o limite sem mostrar nada (#88)

## O que foi feito

### A correção de um sinal leva a prova

A issue de sinal aberta como `confirmado` passa a dizer, no próprio corpo, que a correção leva teste ou caso de eval
que falha sem ela. A issue `a validar` não ganha a frase. No fluxo, a issue `[sinal]` com a etiqueta `confirmado`
passa a seguir o roteiro de bug (`commands/start.md`), e o roteiro (`references/bug-fix.md`) diz que comportamento do
modelo, que teste comum não cobre, se prova com caso de eval onde o projeto tiver. O `evals/README.md` mostra como:
o caso passa na árvore com a correção e falha na base sem ela (`--ref`).

### A versão da correção fica na issue

`python tools/registro.py --correcao <sinal>=X.Y.Z` comenta `Correção na versão X.Y.Z` na issue do sinal. É rodado na
liberação (passo novo no `docs/conventions/pr_guide.md`), porque a tarefa que corrige não sobe a versão. Repetido com
a mesma versão, não escreve de novo; com outra, a última vale e a saída diz no lugar de qual entrou. Sem issue, sem
GitHub, com versão mal escrita ou duas versões para o mesmo sinal, sai com erro sem escrever nada.

### Reincidência registrada na issue

Quando o registro leva uma ocorrência nova a uma issue que já tem correção, compara as versões do plugin da
ocorrência com a da correção. Todas na versão da correção ou depois: o comentário ganha a marca `reincidência` e a
saída do registro destaca `REINCIDÊNCIA`. Ocorrência de versão anterior, sem versão ou com versões dos dois lados
não é marcada. O texto continua montado só pelo script, sem dado do projeto avaliado, e a issue fechada não é
reaberta.

### Antes e depois, por comando

`python tools/registro.py --situacao` só lê. Para cada issue de sinal mostra a etiqueta, se está aberta, a versão da
correção, as ocorrências de antes e de depois com as versões, as de versão desconhecida e quantas tarefas avaliadas
nesta máquina mediram o sinal depois da correção. A situação sai como "voltou depois da correção", "sem dados
suficientes (n de 3 avaliações…)" ou "não voltou em n avaliações"; nunca "resolvido". No fim, a contagem das issues
`confirmado`: quantas procederam (têm correção registrada), quantas não (fechadas sem correção) e quantas estão sem
desfecho.

Saída real, contra as issues de sinal que o repositório tem hoje (nenhuma com correção ainda):

```
decisao-sem-registro · issue #99 (a validar, aberta) · sem correção registrada
  ocorrências: 1 (0.10.0)
titulo-sem-estado · issue #100 (confirmado, aberta) · sem correção registrada
  ocorrências: 2 (0.10.0)
Issues `confirmado`: 1 · procederam (correção registrada): 0 · não procederam (fechadas sem correção): 0 · sem desfecho (abertas sem correção): 1
```

Só comentário de quem mantém o repositório (dono, membro ou colaborador) vale como correção ou ocorrência nessa
leitura, porque o repositório é público.

### Documentação

Decisão `docs/decisions/0011-prova-de-que-o-sinal-parou.md`, contrato novo em `docs/architecture.md` (o texto do
comentário de correção e o trecho das versões na linha da ocorrência), uma frase no `README.md` e o pedido "a
correção fez o sinal parar?" na skill `evaluate`.

## Decisões e desvios

### Desvios

- **Título da sessão não foi trocado.** O fluxo pede o estado no título a cada fase; a ferramenta `set_session_title`
  não existe nesta sessão. O estado ficou só no cabeçalho do plano.
- **Primeira rodada da revisão local saiu com prompt diferente do roteiro** (sem a linha `REVISÃO`). Rodei a segunda
  com o prompt do roteiro, já sobre as correções. As duas estão na tabela abaixo.
- **"O fluxo da tarefa cobra" é por texto, não por portão.** A issue pedia que o fluxo cobrasse a prova; entreguei a
  cobrança no roteiro (`start.md` e `bug-fix.md`) e na issue. O `checks.py pr` não lê a issue e está sendo mexido por
  outra tarefa (#84).

### Decisões tomadas

- A versão da correção fica na issue, em comentário do script, e não em arquivo local: vale entre máquinas.
- Lado da ocorrência pela versão do plugin, não pela data: quem não atualizou continua gerando ocorrência antiga.
- "Sem dados suficientes" é menos de 3 tarefas avaliadas depois da correção. O 3 é escolha, não medida.
- "Procedeu" é a `confirmado` com correção registrada. Mede se houve correção, não se o sinal estava certo.
- Sem caso de eval novo: esta tarefa não corrige sinal nenhum, e os evals pedem WSL2 e custo.
- `evaluate.py` não mudou: a situação sai pelo `registro.py`.

Revisão local (`/code-review medium`, subagente no Sonnet, duas rodadas):

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | Corpo de issue de sinal aberta por terceiro entra na contagem da situação | aceito | Registrado em Acompanhamento e na decisão 0011: o `gh` não informa o vínculo do autor da issue |
| 1.2 | Marcas de ocorrência vêm também de comentário de terceiro | descartado | A marca é um hash com sal local, terceiro não a adivinha; filtrar arriscaria comentário repetido em público |
| 1.3 | Avaliação repetida da mesma tarefa somava para o mínimo de 3 | aceito | Conta uma vez por tarefa, a mais recente, com teste |
| 1.4 | `--correcao` e `--situacao` ignoravam `--recorte` e `--etiqueta` em silêncio | aceito | A combinação agora é erro, com teste |
| 1.5 | Número de issue fora do formato quebrava a ordenação | aceito | Filtrado antes de ordenar, com teste |
| 1.6 | Versão de correção menor substitui a maior sem aviso | aceito | Vale a última (permite corrigir engano); a saída diz no lugar de qual entrou, com teste |
| 2.1 | O mesmo do 1.1 | aceito | Conferido que `gh issue view` e `list` não têm o campo; fica em Acompanhamento |
| 2.2 | O mesmo do 1.2 | descartado | Mesmo motivo |
| 2.3 | A marca de reincidência repetia a palavra `plugin`, que a situação usa para achar as versões | aceito | Marca reescrita sem ela; teste trava um único `plugin` na linha |
| 2.4 | O mesmo sinal duas vezes em `--correcao` ficava com a última versão em silêncio | aceito | Versões diferentes para o mesmo sinal agora são erro, com teste |
| 2.5 | Falha do `gh` no meio da situação aborta sem o resumo; a lista corta em 200 | descartado | Sair com erro é melhor que contagem parcial; o catálogo tem 5 sinais, uma issue por sinal |

### Acompanhamento

- Portão no `checks.py pr` para PR de issue `[sinal]` sem teste: fora, porque ele não lê a issue hoje.
- Issue aberta por terceiro com título `[sinal] <id> · …` seria tratada como a do sinal (vem da #86): o corpo dela
  contaria na situação e o `--correcao` poderia comentar nela. Corrigir pede a API crua do GitHub para saber o
  vínculo do autor.
- As avaliações sem o sinal só existem na máquina: em outra, a situação sai "sem dados suficientes".

## O que sustenta isso

- **Escopo do diff:** `tools/registro.py`, `tools/tests/test_registro.py` e textos (`.md`). 10 arquivos, contra a
  `origin/develop`.
- **Testes do registro:** `python -m unittest discover -s tools/tests -p "test_registro.py"`: 50 testes, OK, 2,4 s.
  Eram 27 antes; os 23 novos cobrem correção, reincidência, situação ("sem dados suficientes", versão desconhecida,
  versão anterior, mista, comentário de fora, contagem das `confirmado`) e os textos do fluxo. Os da primeira leva
  falharam antes do código (25 falhas em 47) e passaram depois.
- **Suíte inteira:** 629 testes em 12 arquivos, todos OK (1 pulado, no `test_gerente`), mas **rodada por partes**: a
  rodada única estourou o limite de tempo duas vezes. Checks 82, checks_numero 4, context 2, evaluate 156,
  evidencia_pr 15 e fila 85 saíram da rodada em segundo plano; portão 65 (231 s), preflight 45 (38 s), verifica 28
  (10 s), gerente 70 (302 s) e retomada 27 (19 s), à parte. Os seis primeiros rodaram antes das correções da revisão,
  que só tocaram o `registro.py` e o teste dele. A rodada única em segundo plano terminou depois: `Ran 626 tests in
  1058.127s`, OK, 1 pulado (626 porque começou antes dos 3 testes que a revisão acrescentou ao registro).
- **Lint:** `python -m ruff check .`: sem achados (ruff 0.15.4 local; o CI usa 0.17.6).
- **`python tools/verifica.py`:** ok, gateflow 0.10.0, 12 componentes.
- **Ensaio real, só de leitura:** `--situacao` contra as issues #99 e #100, com a saída acima.
- **Convenções e critérios:** relidos o `pr_guide.md`, o `testes_guide.md`, o `CLAUDE.md` e os cinco critérios da
  issue; cada um tem teste ou texto correspondente.

Não foi rodado:
- `claude plugin validate --strict`: fica para o CI.
- `--correcao` de verdade e uma reincidência de verdade: nenhum sinal foi corrigido e liberado ainda. Só nos testes,
  com `gh` simulado.
- Evals: nenhum caso mudou; pedem WSL2 e custo.
- Revisão de segurança à parte: o CI não tem revisão por IA; valeu a revisão local.

## Para colar (apêndice)

```markdown
Closes #88

Depende da #86 (registro dos sinais em issues, PR #101), já mergeada na `develop`. O merge vai na ordem, anterior primeiro; esta branch já traz a `develop` com ela.

## Decisões e desvios

### Desvios
- A cobrança da prova no fluxo é por texto (`commands/start.md`, `references/bug-fix.md` e o corpo da issue `confirmado`), não por portão: o `checks.py pr` não lê a issue.
- O título da sessão não foi trocado: a ferramenta não existia na sessão. O estado ficou no plano.
- A primeira rodada da revisão local saiu com prompt diferente do roteiro; a segunda seguiu o roteiro.

### Decisões tomadas
- A versão da correção fica na issue do sinal, em comentário do script (`registro.py --correcao`), rodado na liberação.
- A ocorrência é comparada pela versão do plugin: todas antes da correção, antes; todas nela ou depois, depois; sem versão ou mista, desconhecida.
- "Sem dados suficientes" é menos de 3 tarefas avaliadas depois da correção (o 3 é escolha); a tarefa reavaliada conta uma vez.
- "Procedeu" é a issue `confirmado` com correção registrada; fechada sem correção não procedeu; aberta sem correção está sem desfecho.
- Só comentário de dono, membro ou colaborador vale como correção ou ocorrência na situação.
- Sem caso de eval novo: nenhum sinal é corrigido aqui. O `evals/README.md` diz como provar com `--ref`.
- Revisão local, 11 achados em duas rodadas: 8 aceitos (6 corrigidos com teste, 2 registrados em Acompanhamento) e 3 descartados (marca de ocorrência em comentário de terceiro não é adivinhável; falha do `gh` no meio da situação sai com erro, sem contagem parcial).

## O que muda
- A issue de sinal `confirmado` diz que a correção leva teste ou caso de eval que falha sem ela, e a tarefa que a corrige segue o roteiro de bug.
- `python tools/registro.py --correcao <sinal>=X.Y.Z` comenta na issue a versão que levou a correção (passo novo da liberação).
- Ocorrência nova de versão igual ou posterior à da correção entra na issue marcada como reincidência, e a saída do registro destaca.
- `python tools/registro.py --situacao` mostra, por sinal, as ocorrências de antes e de depois com as versões, a situação ("voltou", "sem dados suficientes" ou "não voltou em N avaliações") e quantas issues `confirmado` procederam.
- Decisão 0011, contrato em `docs/architecture.md`, `README.md` e a skill `evaluate`.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- `test_registro.py`: 50 testes (23 novos), OK. Cobrem "sem dados suficientes", versão desconhecida, anterior e mista, comentário de quem não mantém e a contagem.
- Suíte inteira: 629 testes, OK, rodada por partes (a rodada única passa de 40 minutos na máquina).
- `ruff check .` e `python tools/verifica.py`: sem achados.
- `--situacao` rodado de verdade, só leitura, contra as issues #99 e #100.
- Não rodou: `claude plugin validate --strict` (CI), evals (nenhum caso mudou) e `--correcao` de verdade (nenhum sinal corrigido ainda).

## Acompanhamento
- Portão no `checks.py pr` para PR de issue `[sinal]` sem teste.
- Issue aberta por terceiro com o título de um sinal seria tratada como a do sinal (vem da #86): saber o vínculo do autor pede a API crua do GitHub.
- As avaliações sem o sinal só existem na máquina: em outra, a situação sai "sem dados suficientes".

## Pendências
- [ ] ação do dev · dev · acrescentar à issue #100 (titulo-sem-estado, `confirmado`, aberta antes desta mudança) a frase de que a correção leva teste ou caso de eval que falha sem ela
- [ ] ação do dev · dev · na liberação que levar a primeira correção de sinal, rodar `python tools/registro.py --correcao <sinal>=X.Y.Z`
- [ ] conferência · agente · rodar `python tools/registro.py --situacao` depois de 3 tarefas avaliadas na versão com a primeira correção de sinal e conferir o antes e o depois de ponta a ponta

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
