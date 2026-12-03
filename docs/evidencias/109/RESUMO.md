# Evidência da issue #109 · etapas antes do "pode abrir"

- Issue: #109, "Fila: testes, verificação, revisão e evidência como etapa visível antes do pode abrir"
- Branch: `feat/109-etapas-antes-do-pode-abrir`
- Commits: `bcbbf13` (a mudança), `20c430d` (correções da revisão)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

Só se a PR abre: responda "pode abrir" ou peça mudança.

## O que foi feito

Quando uma tarefa da fila para pedindo "pode abrir", o relatório que chega ao chat passa a trazer um bloco "Etapas", com uma linha para cada uma: testes, verificação, revisão local e evidência. A etapa sem resultado aparece como "pulada".

Saída real do programa para um relatório de exemplo em que a tarefa não informou a revisão:

```
> Pediu: Exportar a lista de pedidos em planilha.
> Entregou: Botão "Exportar" na lista.
> Etapas:
> - Testes: 14 novos passaram
> - Verificação: lint e build sem erro
> - Revisão local: pulada (sem resultado no relatório)
> - Evidência: montada, com a tela da lista
> Evidência: Os 3 filtros passaram. Celular não testado.
> Você decide: Abrir a PR ou pedir mudança.
```

- As quatro linhas saem sempre, mesmo que a tarefa não siga o modelo do relatório.
- A linha da evidência é conferida no arquivo: sem o `RESUMO.md` da tarefa, ela sai como pulada.
- Cada resultado tem até 100 caracteres, para o relatório não crescer demais.
- Nas outras paradas (uma pergunta no meio da tarefa) nada muda.
- Enquanto a tarefa roda, o quadro da fila já mostra a etapa atual; a "verificação" entrou na lista de etapas que a tarefa anuncia.
- O modelo do relatório, as regras, o README e a tabela de contratos em `docs/architecture.md` foram atualizados.

## Decisões e desvios

### Desvios

Nenhum em relação ao texto da issue.

### Decisões tomadas

- Os resultados de testes, verificação e revisão local são **os que a própria tarefa informa**. O programa só acusa a falta; ele não confere se os testes rodaram de fato, porque isso exigiria ler a conversa da tarefa, que a fila não faz. Só a evidência é conferida no arquivo.
- As etapas ficaram num bloco próprio, e não dentro do bloco "Evidência", que tem limite de 300 caracteres e cortaria o resultado.
- A etapa pulada com motivo escrito pela tarefa mantém o motivo.

### Revisão local

| # | Achado | Decisão | O que foi feito |
|---|---|---|---|
| 1.1 | Pergunta com só um título "Etapas" sumia do chat | aceito | Fora do "pode abrir", "Etapas" não é bloco; com teste |
| 1.2 | Subtítulo "Etapas" cortava a decisão do dev | aceito | "Etapas" não vale como subtítulo; com teste |
| 1.3 | Etapa escrita de outro jeito virava "pulada" | aceito | Aceita numeração, outros marcadores, parêntese e travessão; tabela continua fora do modelo |
| 1.4 | Resultado em duas linhas perdia o resto | aceito | A linha a mais fica com a etapa de cima, e o corte aparece |
| 1.5 | Motivo da evidência pulada sumia | aceito | O texto que começa com "pulada" é mantido |

### Acompanhamento

- A mudança só vale na fila instalada depois de uma versão nova do plugin.

## O que sustenta isso

- Testes: `python -m unittest test_gerente` (em `tools/tests`), 89 testes, todos ok, 1 pulado, 288 s. Os testes novos falharam antes do código.
- `ruff check .`: sem erro.
- `python tools/verifica.py`: ok, 12 componentes.
- `claude plugin validate .`: passou, com o aviso já conhecido sobre o `CLAUDE.md` na raiz.
- Revisão local (`code-review`, pedida em `medium`; a skill informou ter rodado em esforço alto): 5 achados, os 5 corrigidos. Não houve segunda rodada sobre as correções.
- Segurança: `checks.py seguranca --base origin/develop` respondeu "não pede".
- **Não rodado:** a suíte inteira (passa de 40 minutos aqui; fica para o CI); o Python 3.11 do CI (aqui rodou o 3.14); os evals (o guia pede só na liberação); uma fila de verdade com uma sessão do Claude escrevendo o bloco "Etapas" (os testes usam um Claude simulado).

## Para colar

Closes #109

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- Testes, verificação e revisão local aparecem como a tarefa informa; o programa não lê a conversa para conferir. Só a evidência é conferida no arquivo `RESUMO.md`.
- Bloco próprio "Etapas", fora do limite de 300 caracteres de "Evidência".
- Revisão local: 5 achados, os 5 corrigidos.

## O que muda

A parada em "pode abrir" da fila traz o resultado de testes, verificação, revisão local e evidência. Etapa sem resultado aparece como "pulada". As outras paradas não mudam.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

`test_gerente` (89 testes, 1 pulado), `ruff check .`, `python tools/verifica.py` e `claude plugin validate .`. Não testada uma fila real com sessão do Claude escrevendo o bloco.

## Acompanhamento

A mudança chega à fila instalada só com a próxima versão do plugin.

## Pendências

Nenhuma

## Evidência
