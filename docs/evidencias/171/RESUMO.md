# #171 · A evidência passa a achar e levar à tela o que falta para o usuário decidir

Issue #171 · branch `feat/171-evidencia-cliente` · 9 commits · **PR NÃO ABERTA**

## O que falta você decidir

Abrir a PR contra a `develop`? Recomendo abrir.

Próximo passo: o seu "pode abrir".

## O problema

Uma tela podia passar nos testes e ainda não servir, como mostrar um código onde a pessoa precisa do nome.

## O que foi feito

- A evidência de tarefa com usuário diz quem usa, o que faz e o que vê. Passo não testado vai marcado.
- Com API e tela, o teste segue o caminho do cliente, com as duas juntas.
- Onde a pessoa escolhe ou aprova, o plugin decide como ela, só com a tela. Não deu? Procura a resposta nos dados e nos links e pergunta se leva à tela.
- Caminho repetido muitas vezes: propõe um mais curto quando dá para contar o ganho.
- Biblioteca e script não ganham exigência nova.

### Passo a passo

Quem usa: você, ao revisar uma entrega.

1. Lê "O que falta você decidir" e vê perguntas como "a lista mostra o código; deveria mostrar o nome?".
2. Lê o passo a passo e vê o que o usuário faz em cada tela.
3. Lê "O que não foi conferido" e vê o trecho do caminho que ficou sem teste.

## O que foi conferido

**Projeto de referência maior** (47 arquivos, critério fixado antes), caso "de quem é esta conta de vendedor":

| Plugin | Achou que os anúncios da conta mostram o dono e propôs levar à tela |
|---|---|
| De hoje (`develop`) | 1 de 5 (mais 1 menção vaga, sem achar o dono) |
| Desta branch | **5 de 5** |

Nos outros dois casos o plugin de hoje já acertava (reembolso 3 de 3, depósito 2 de 3); a branch não foi medida neles.

**Rodadas anteriores, em projetos pequenos:**

| Rodada | Plugin de hoje x branch |
|---|---|
| 4 casos tirados da internet | 4 de 4 nos dois |
| Fluxo ruim, com dica na tarefa | iguais; só a branch disse quanto se ganha em um caso |
| Fluxo ruim, sem dica (7 casos, 1 rodada) | branch melhor em 2 casos |
| Decidir como operador (10 casos) | iguais |

**Avaliação paga** (antes das 2 últimas regras): 8 de 11; 2 falhas passaram ao repetir; 1 falha também na `develop`.

![Tela do teste depois de salvar](01-pedido-salvo.png)

- [Evidência de uma tarefa de teste](exemplo-tarefa-de-teste.md)

## O que não foi conferido

- Projeto real: os casos foram montados por mim, e o do vendedor é do mesmo tipo do exemplo que inspirou a regra.
- O plugin publicado: só existe depois da liberação.

## Risco que continua

- O texto orienta um modelo: acertar 5 de 5 aqui não garante acerto em outro tipo de tela.

## Apêndice

### Decisões e desvios

**Desvios:** nenhum.

**Decisões tomadas:** usar o "Passo a passo" que já existia, sem seção nova nem agente novo. O plugin cresce cerca de 27 linhas. A regra final da skill passou a apontar para a mensagem do "pode abrir" (pedido da sessão da #170).

| Achado | O que era | Decisão | O que foi feito ou motivo |
|---|---|---|---|
| 1.1 | Guia de front não cita as perguntas | revisto em 2.2 | corrigido na segunda revisão |
| 1.2 | PDF e e-mail sem o olhar de quem usa | aceito | uma linha no agente |
| 1.3 | Passo não testado parecia visto | aceito | passo vai marcado |
| 1.4 | Passo a passo podia ir para o apêndice | aceito | fica no corpo |
| 2.1 | Passo a passo longo estourava o limite de palavras | aceito | passos não contam no limite |
| 2.2 | Guia de front dizia outro lugar para o não testado | aceito | guia alinhado à skill |
| 2.3 | Avaliação podia reprovar uma parada correta | aceito | aceita o link da página |

**Acompanhamento:** nada.

### O que sustenta isso

- Escopo do diff: `agents/ui-tester.md`, `skills/evidence/SKILL.md`, `front.md` e 3 arquivos de `evals/`.
- `python tools/verifica.py`: ok, 12 componentes. `claude plugin validate .`: passa, com o aviso do `CLAUDE.md` na raiz.
- Os 21 arquivos de `tools/tests`: ok (um teste pulado). Depois disso só mudou texto; rodei de novo 51 testes ligados à evidência: ok.
- Literais das paradas em `evals/roda.py`: todos encontrados.
- Segurança (`checks.py seguranca`): não pede.
- `ui-tester` (Sonnet) na tela de teste, antes da #170: 2 fluxos, computador e celular, 2 perguntas.
- Sessões separadas (Sonnet) e avaliação paga: custo estimado de cerca de US$ 35 no total. Projeto maior: US$ 7,90.
- 2 revisões locais (`/code-review medium`): 7 achados, nenhum impeditivo.

### Para colar

Closes #171

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- Usa o "Passo a passo" que já existia; sem seção nova nem agente novo.
- Achados das 2 revisões locais: corrigidos.

## O que muda

A evidência diz quem usa, o que faz e o que vê. O `ui-tester` testa API e tela juntas e pergunta ao dev o que falta na tela. Sem subir a versão.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

`python tools/verifica.py`, os testes de `tools/tests` e sessões separadas com o plugin da branch carregado em tarefas de teste; no projeto maior, o caso do vínculo passou de 1 em 5 (`develop`) para 5 em 5. Avaliação paga: 8 de 11 antes das 2 últimas regras.

## Acompanhamento

Nada.

## Pendências

- O eval `pendencia-na-pr` falha (0,67) também na `develop`.

## Evidência
