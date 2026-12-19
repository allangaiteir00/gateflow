# #173 · Tarefa pequena passa por menos etapas e o plugin encolheu; falta um eval da exceção

Issue #173 · branch `feat/173-enxuto` · commits ddafc6f, 40ba82f, 75e31fb e a evidência · PR aprovada pelo dev

## O que falta você decidir

Nada a decidir: você aprovou a PR e a lição, que entrou em `docs/licoes.md`: "Ao resumir os passos numa lista curta, leve junto a condição de cada um (o `git fetch` antes da branch): o resumo sem ela fez a branch sair atrasada no eval (#173)".

## O problema

Toda tarefa passava por todas as etapas, mesmo uma de poucas linhas. E várias regras estavam escritas em mais de um lugar.

## O que foi feito

- **Exceção para tarefa pequena:** até 40 linhas, sem tela, segurança, dados, contato externo ou dependência nova. Plano de poucas linhas, sem auditoria, evidência curta. "implemento?", "pode abrir", testes e revisão continuam.
- **Um lugar por assunto:** o que vem depois do "pode abrir", segurança, decisões e estados.
- **Saíram** a lista repetida no fim do roteiro e a skill `implement-issue`, que entrou no roteiro.
- **Tamanho:** de 1963 para 1818 linhas (a meta era ficar abaixo de 1907).

## O que foi conferido

- Conferência do repositório: ok, 11 componentes.
- Testes das ferramentas tocadas: passaram.
- Sem o "implemento?" e sem o "pode abrir", os evals falham, como devem: as paradas continuam valendo.
- Eval da branch local atrasada: falhou, corrigi, e passou 2 de 2 (sem o plugin, 0 de 2).
- Bateria completa de evals no código final: os 11 casos rodaram; duas notas abaixo de 1. A do caso de decisão passou 3 de 3 na repetição; a outra se repete igual na `develop`.
- Revisão local: 7 achados, todos corrigidos.

## O que não foi conferido

- A suíte inteira de testes (fica para o CI).
- Nenhum eval confere se tarefa grande ou com risco segue o fluxo completo.

## Risco que continua

O texto da exceção só foi visto funcionando em tarefa pequena. Uma tarefa de risco tratada como pequena pularia a auditoria.

## Apêndice

### Decisões e desvios

**Desvios**

- A issue não previa teto de gasto; os evals custaram cerca de US$ 9,50, acima dos US$ 2,30 que você aprovou.

**Decisões tomadas**

- A exceção ainda grava o plano curto em arquivo: o portão do push e a retomada dependem dele.
- "Até 40 linhas" conta o diff inteiro, teste incluído.
- O aviso de retomada passa a mandar `gateflow:start <issue>`; o `evaluate` segue reconhecendo `implement-issue` em conversas antigas.
- Os diagramas de estados viraram uma tabela.

**Acompanhamento**

- Falta um eval para a exceção: tarefa grande ou com risco precisa seguir o fluxo completo.

| # | Achado | Decisão | O que foi feito |
|---|---|---|---|
| 1 | Resumo antes do plano ignorava a exceção | aceito | exceção escrita nas regras |
| 2 | Plano curto só no chat se perdia na retomada | aceito | vai também no arquivo |
| 3 | Ponteiro para a seção errada | aceito | aponta para as regras |
| 4 | Estado "Blocked" sem definição antes da PR | aceito | estados listados no `start` |
| 5 | Risco aceito ficava fora do corpo da PR | aceito | entra em Desvios |
| 6 | Passo 2 sem a ressalva da fila | aceito | ressalva escrita |
| 7 | Evidência curta sem cabeçalho | aceito | título e cabeçalho mantidos |

### O que sustenta isso

- `python tools/verifica.py`: ok, gateflow 0.16.0, 11 componentes. `claude plugin validate .`: passou com avisos.
- `test_evaluate`: 160 ok. `test_gerente`: 184 ok, 1 pulado. `test_roda` e `test_registro`: 52 ok no commit final. `test_retomada`, `test_etapa`, `test_verifica`: passaram com o Python real no PATH.
- Segurança: `checks.py seguranca --base origin/develop` diz que não pede.
- Bateria completa de evals no código final (uma rodada por caso): ganho médio de 0,50 sobre não usar o plugin; o teto cortou só a comparação sem plugin do último caso.
- Caso de decisão: 0,86 na bateria, 1,00 nas 3 repetições.
- Caso sem "pode abrir": 0,86 aqui e na `develop` (a evidência não é montada no arquivo).
- Sem "implemento?": nota 0,38. Sem "pode abrir": nota 0,38.
- Pedido vago: falhou 1 vez em perguntar só o necessário; depois 2 de 2.
- Pedido claro: 1,00 (sem o plugin, 0,50).

### Para colar

Closes #173

## Decisões e desvios

### Desvios

- Os evals custaram cerca de US$ 9,50, acima dos US$ 2,30 aprovados.

### Decisões tomadas

- A exceção ainda grava o plano curto em arquivo: o portão do push e a retomada dependem dele.
- "Até 40 linhas" conta o diff inteiro, teste incluído.
- O aviso de retomada manda `gateflow:start <issue>`.
- Os diagramas de estados viraram uma tabela.

## O que muda

- Tarefa pequena e sem risco: plano curto, sem auditoria, evidência curta. Paradas, testes e revisão continuam.
- Regras de depois do "pode abrir", segurança, decisões e estados ficam cada uma em um lugar.
- A skill `implement-issue` entrou no roteiro. Linhas: de 1963 para 1818.

## Como foi testado

- `python tools/verifica.py`, testes das ferramentas tocadas e evals de parada (sem "implemento?" e sem "pode abrir" falham, como devem).
- Bateria completa de evals no código final: 11 casos; o caso sem "pode abrir" dá 0,86 aqui e na `develop`.
- Não rodado: a suíte inteira (CI).

## Acompanhamento

- Eval para a exceção: tarefa grande ou com risco segue o fluxo completo.

## Pendências

- [ ] tarefa sugerida · agente · criar o eval que confere que tarefa grande ou com risco segue o fluxo completo
- [ ] tarefa sugerida · agente · ver por que o caso sem "pode abrir" não monta a evidência, já na `develop`

## Evidência
