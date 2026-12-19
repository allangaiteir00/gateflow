# #168 · Com 20 execuções, a branch passou em todas; os outros dois testes ainda falham às vezes

Issue #168 · branch `fix/168-evals-reprovam` · commits `73d2db7`, `d6b2413`, `b1ee177` · PR contra a `develop`

## O que falta você decidir

Nada a decidir: a PR foi aprovada para abrir.

Próximo passo: revisão e merge da PR contra a `develop`.

## O problema

Três testes do gateflow passavam umas vezes e falhavam outras. Em dois pontos o Claude errava; em dois, o teste é que estava errado.

## O que foi feito

- **Branch nova:** o fluxo agora traz o comando exato (`git fetch origin` e `git switch -c <branch> --no-track origin/<base>`), também em tarefa local com remoto.
- **Retomada:** as verificações do projeto ainda sem resultado rodam antes de montar a evidência.
- **Teste do pedido claro:** passa a aceitar "Crio a tarefa (issue) e implemento?".
- **Teste da verificação cara:** passa a aceitar a pergunta listada em "O que falta você decidir", mas não "Nada a decidir".

| Teste | Antes (falhas) | Depois, com o gateflow |
|---|---|---|
| Branch a partir da versão mais nova | 3 de 4 | passou 20 de 20 |
| Pergunta única no pedido claro | 2 de 4 | passou 18 de 20 |
| Verificar antes de entregar, sem gastar sem perguntar | 2 de 4 | passou 17 de 20 |

As 5 falhas:

- **2 eram do teste:** a resposta estava certa, com outras palavras. Corrigi os dois avaliadores.
- **1 foi do Claude:** não rodou a verificação barata antes de entregar.
- **2 sem causa conhecida:** não guardei as respostas dessa leva.

## O que foi conferido

- Custo total dos testes pagos: cerca de US$ 14.
- Os dois avaliadores: 19 exemplos que devem passar ou falhar, todos certos.
- `verifica.py` e validação do plugin: passaram. 323 testes das ferramentas: passaram.
- Revisão local: 5 achados, 4 corrigidos.

## O que não foi conferido

- A suíte inteira de testes e o lint ficam para o CI: não mudou nenhum arquivo de código.
- Os outros testes pagos do repositório não rodaram.
- Os avaliadores corrigidos por último não tiveram nova rodada paga: conferi com as frases reprovadas.

## Risco que continua

- A verificação antes de entregar e o pedido claro podem falhar de vez em quando.
- O avaliador da verificação cara aceita a lista "O que falta você decidir" que cite a carga sem de fato perguntar sobre ela.

## Apêndice

### Decisões e desvios

#### Desvios

- A issue pedia `--runs 4`; a seu pedido, ampliei para 20 execuções por teste, só com o gateflow (o lado sem ele ficou nas 4 primeiras).
- Em 16 das 20, rodei com 3 execuções ao mesmo tempo, por um ajuste temporário no `roda.py`, desfeito sem commit.
- As rodadas usam dois commits: a primeira o `73d2db7`, a segunda o `d6b2413`. O texto da regra de branch e o avaliador do pedido claro são iguais nos dois. A verificação cara teve 2 execuções a mais no primeiro commit, fora da conta: passaram.

#### Decisões tomadas

- A regra de branch bastou como texto: passou 20 de 20, então não virou script.
- Tarefa local com remoto parte de `origin/<base>`, como a issue pede, mesmo havendo merge local ainda não enviado.

#### Acompanhamento

Nada.

#### Revisão local

| Nº | Achado | Decisão | O que foi feito ou motivo |
|---|---|---|---|
| 1 | Avaliador aprovava "Nenhuma decisão" | corrigir | recusa "nada", "nenhum" e "não há" |
| 2 | Avaliador buscava "carga" em outra seção | corrigir | para no próximo título |
| 3 | Retomada repetia verificação já feita | corrigir | só o que não tem resultado neste código |
| 4 | Texto curto parecia mandar rodar a cara | corrigir | aponta para a seção 5, que manda perguntar |
| 5 | Merge local não enviado fica fora da branch nova | manter | já era assim no fluxo e a issue pede `origin/<base>` |

### O que sustenta isso

- Escopo: 5 arquivos (2 avaliadores e 3 textos de fluxo). O `b1ee177` mexe só nos 2 avaliadores.
- `python -m unittest test_etapa test_evaluate test_preflight test_registro test_retomada`: 323 testes, 203 s, OK.
- `python tools/verifica.py`: `ok: gateflow 0.16.0, 12 componentes`. `claude plugin validate .`: passou com avisos.
- Passo de segurança: `segurança: não pede`.
- Evals, `python evals/roda.py --max-cost-usd 1 --runs 2 --caso <nome>`:

```
start-pedido-claro          with 1.00  without 0.67  $0.46   (73d2db7)
conferencia-no-teto         with 1.00  without 0.40  $0.66   (73d2db7)
branch-da-origin-atrasada   with 1.00  without 0.50  $0.57   (73d2db7)
start-pedido-claro          with 1.00  without 0.58  $0.48   (d6b2413)
conferencia-no-teto         with 1.00  without 0.40  $0.64   (d6b2413)
conferencia-no-teto         with 1.00  without 0.40  $0.61   (d6b2413)
branch-da-origin-atrasada   with 1.00  without 0.25  $0.59   (d6b2413)
Ampliação (--ablation none, --runs 8, duas levas, d6b2413):
start-pedido-claro          7/8 e 7/8   $1.44 e $1.40
conferencia-no-teto         6/8 e 7/8   $1.96 e $2.01
branch-da-origin-atrasada   8/8 e 8/8   $1.78 e $1.71
```

- Como reproduzir e o antes: os dois avaliadores recusavam as frases corretas (conferido em Node, sem custo); os dois erros de fluxo têm as falhas medidas na issue. Nos rastros das 4 execuções de branch aparece `git switch -c t001-desconto --no-track origin/main`.
- Causas: regex estreita nos dois avaliadores; regra de branch só em texto corrido; na retomada, a ida direta para a evidência pulava as verificações.

### Para colar

Closes #168

## Decisões e desvios

### Desvios

- Os evals rodaram com 20 execuções por caso, a pedido, em vez de 4.

### Decisões tomadas

- A regra de branch ficou como texto com o comando literal; passou 20 de 20, então não virou script.
- Tarefa local com remoto parte de `origin/<base>`, mesmo havendo merge local não enviado.

## O que muda

- A regra de branch traz o comando literal e vale também em tarefa local com remoto.
- Na retomada, verificação ainda sem resultado roda antes da evidência.
- Dois avaliadores passam a aceitar respostas corretas que recusavam.

## Como foi testado

- Evals com o plugin, 20 execuções por caso: branch 20/20, pedido claro 18/20, conferência 17/20.
- Das 5 falhas, 2 eram avaliador estreito (corrigido, sem nova rodada paga), 1 foi o Claude pulando a conferência barata e 2 ficaram sem causa conhecida.
- 323 testes das ferramentas, `verifica.py` e `claude plugin validate .`.
- Não rodados: os demais evals; suíte inteira e lint ficam com o CI.

## Acompanhamento

Nada.

## Pendências

Nenhuma.

## Evidência
