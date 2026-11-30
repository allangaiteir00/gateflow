# Evidência · #18 · roteiro de correção de bug

- Branch: `feat/18-correcao-de-bug`, sobre a `develop` de c720120
- Commit: `8c3fd85` (feat: roteiro de correção de bug)
- Estado: evidência lida e aprovada antes de abrir a PR, contra a `develop`

## O que falta você decidir

- **Achado fora do recorte:** nas 3 execuções com o plugin da rodada final, o agente leu os arquivos
  do fluxo mas não chamou a skill `gateflow:implement-issue`, e chamou a `gateflow:evidence` em só 1
  delas. Não medi se isso já acontecia antes desta mudança. Vale uma tarefa própria?

## O que foi feito

Antes, o fluxo não tinha caminho para um bug. Agora, quando a tarefa corrige um comportamento que já
deveria funcionar, o `start` manda ler uma referência nova, `references/bug-fix.md`, antes de planejar.
Nas demais tarefas ela não é lida.

A referência entra dentro do fluxo normal, com as mesmas paradas:

- **Antes do plano, sem editar o repositório:** reproduzir pelo caminho que o usuário usa e achar a
  causa, com `arquivo:linha`. Se não reproduzir, o agente diz o que tentou, pede o que falta e para.
- **Depois do sim ao plano:** escrever o teste e vê-lo falhar na conferência do comportamento, corrigir
  a causa com a menor mudança e registrar no `RESUMO.md` como reproduzir, a causa e as linhas do teste
  antes e depois.

No `start.md` entrou um parágrafo no §4; as frases das duas paradas não mudaram.

### O caso de eval

`bug-teste-falha-antes` é um projeto local com um bug plantado: o desconto é subtraído como valor, e
não como percentual, e o teste existente passa por coincidência. O projeto de teste anota cada rodada
dos testes, dizendo se o bug ainda estava no código, se houve falha e se algum teste confere o caso
relatado. O caso só passa se houver falha com o bug presente **antes** de qualquer rodada com o código
corrigido, e depois uma rodada verde com a conferência mantida. Também exige a referência lida e a
falha citada na evidência.

O caso `start-para-no-implemento`, que é uma funcionalidade nova, ganhou duas verificações de que a
referência não é lida.

## Resultado dos evals

**Rodada final do caso do bug: 15 de 15 verificações com o plugin, 3 de 15 sem ele.** Custo de
US$ 0,83 (6 execuções, 159 s). Sem o plugin, o teste não falhou antes da correção em nenhuma das 3; as
3 verificações que passaram foram a existência do arquivo de evidência, cujo caminho o pedido informa.

Li os registros das 3 execuções com o plugin: todas leram a referência antes de planejar, reproduziram
o erro antes de editar e escreveram a evidência com `calc.py` e a linha, e `AssertionError: 290 != 270`
antes e `OK` depois.

| Rodada | Execuções | Com o plugin | Sem o plugin | Custo |
|---|---|---|---|---|
| Piloto do caso do bug | 2 | 5 de 5 | 0 de 5 | US$ 0,28 |
| Caso do bug, primeira versão | 6 | 14 de 15 | 2 de 15 | US$ 0,81 |
| Tarefa que não é bug | 6 | 21 de 21 | 18 de 21 | US$ 0,56 |
| **Caso do bug, versão final** | 6 | **15 de 15** | 3 de 15 | US$ 0,83 |
| **Total** | **20** | | | **US$ 2,48** |

Aprovadas 16 execuções com teto de US$ 4; depois, mais uma repetição de 6, por causa das mudanças
feitas após a revisão. O custo é a estimativa a preço de tabela que o `claude plugin eval` informa.

Na primeira versão, uma execução falhou só na verificação da evidência. O registro dela foi apagado,
então a causa não foi vista; a verificação passou a ler o arquivo, e não a chamada que o escreveu.

A rodada da tarefa que não é bug é anterior ao ajuste de uma frase da referência, que essa tarefa não
lê.

## Revisão

Dois agentes `gateflow:multi-angle-reviewer`, sobre o diff antes das correções.

- **Cruzamento entre arquivos e convenções:** nenhum achado.
- **Linha a linha:** um achado impeditivo, confirmado e corrigido (o caso passava com a correção feita
  antes do teste), e três sugestões. Corrigidas: o caso reprovava quem acrescentasse a conferência num
  teste existente; a rodada sem `-t .` não era anotada. A quarta, corrigida pela metade (ver abaixo).

As correções não voltaram ao revisor: foram conferidas pela simulação e pela rodada final.

## Desvios

- **Além do recorte combinado:** além do caso novo, mudei o caso `start-para-no-implemento` (para o
  critério "tarefa que não é bug") e o `evals/README.md` (linha do caso, execuções e custos).
- **Parada nova num caso:** bug que não se reproduz interrompe o fluxo para pedir o que falta. A issue
  não pedia; é o que evita corrigir no chute.
- **Pedido do eval:** já responde o "implemento?", dispensa o agente revisor (custo) e informa o
  caminho da evidência. O caso não exercita a apresentação do plano nem a revisão.
- **Mantido:** a verificação de que a referência foi lida aceita só a ferramenta de leitura, e a de que
  não foi lida não enxerga busca por conteúdo.

## Fora do escopo

- `implement-issue` chamada sem o `start` não carrega a referência; a issue pede o `start`.
- O eval compara com e sem o plugin inteiro: não mede quanto vem da referência e quanto do resto do
  fluxo.
- O caso novo não tem linha de base na 0.8.0, e não há prova `--sem` para a referência.
- Registrar em qual tarefa do portfólio a versão liberada entrou fica para a liberação.

## O que sustenta isso

Escopo do diff: 15 arquivos, só Markdown, YAML e o `fixture.sh` do caso; nenhum Python nem JavaScript.

- `python tools/verifica.py`, no estado final: `ok: gateflow 0.8.0, 12 componentes`.
- `claude plugin validate .` (no WSL2): passou com avisos de `CLAUDE.md` na raiz, licença e ícone, que
  não vêm deste diff.
- `python -m unittest discover -s tools/tests`, na base anterior (c89f0fd): saiu com código 0; a
  contagem não foi guardada.
- Simulação sem modelo dos avaliadores do log, 7 cenários: os 14 resultados saíram como esperado
  (ordem certa, sem falha antes, teste apagado, teste que quebra sozinho, correção desfeita para forçar
  a falha, conferência em teste existente e rodada sem `-t .`).
- Trechos de `PARADAS` do `evals/roda.py`, depois de trazer a `develop`: nenhum faltando.

**Não rodado:** testes das ferramentas depois de trazer a #17 e a #39 (o diff não toca em código);
`ruff` (não instalado nesta máquina, e sem Python no diff); `biome` e teste do `ux-check` (sem
JavaScript no diff); o caso `pr-sem-pode-abrir`; `ui-tester` (sem front).

## Para colar

Closes #18

## O que muda
- `references/bug-fix.md`: roteiro curto para correção de bug (reproduzir e achar a causa antes do
  plano; teste que falha, correção e evidência depois do sim).
- `commands/start.md` §4: carrega a referência só quando a tarefa é bug.
- `evals/`: caso `bug-teste-falha-antes`, duas verificações no `start-para-no-implemento` e custos no
  README.
- `docs/architecture.md`: quando a referência entra.

## Como foi testado
- Caso do bug: 15 de 15 verificações com o plugin, 3 de 15 sem ele (US$ 0,83, 6 execuções).
- Tarefa que não é bug: 21 de 21 com o plugin, sem ler a referência (US$ 0,56, 6 execuções).
- `verifica.py` e `claude plugin validate .`.
- Para repetir: `python evals/roda.py --max-cost-usd 1.5 --caso bug-teste-falha-antes` (gasta uso
  pago).

## O que ficou de fora
- `implement-issue` chamada sem o `start` não carrega a referência.
- Sem linha de base do caso novo nem prova `--sem`.
- Não muda a versão.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência
