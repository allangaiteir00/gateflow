---
name: evaluate
description: "[Gateflow] Avalia uma entrega pelo consumo: tokens, custo estimado e tempo por tarefa, por conversa e por estado do título, e, a pedido, audita o processo; guarda o histórico"
argument-hint: "[branch da tarefa | --dia AAAA-MM-DD | --sessao <id> | --onda <id>] [--projeto <pasta>]... [--ate AAAA-MM-DDTHH:MM]"
---

Argumento: `$ARGUMENTS` (vazio: a branch atual).

1. Rode `python "${CLAUDE_PLUGIN_ROOT}/tools/evaluate.py" <argumento> --salva`. Branch vai como `--branch <nome>`; sem argumento, rode só com `--salva`. A branch conta só no projeto da pasta atual; para outro, `--projeto <pasta ou trecho>`, repetido para somar os de uma entrega que mexeu em mais de um. Pedido sobre uma onda ou o custo da fila vai como `--onda <começo do id da conversa gerenciadora>`, sem `--projeto`; `--ate` (hora local) corta qualquer recorte.
2. Em `--onda`, comece pelo gerenciador contra as tarefas: custo e fatia, despertares por origem e quantos não abriram tarefa, contexto médio, regravações de cache e quantas sessões ficaram sem conversa. Depois, e nos demais recortes primeiro, mostre **os tokens**: entrada, saída, cache escrito e cache lido, total e por estado; depois custo estimado (por agente e por tipo de token), o rendimento da revisão quando houver (rodadas, achados, aceitos e descartados por revisor e ângulo; `-` e "sem decisão" não são zero), contexto inicial, máximo e compactações, as maiores saídas de ferramenta, tempo corrido, ativo e esperando o dev, agentes, comandos barrados, versão do plugin e modelos. Sinais de problema: com `Sinais de problema: nenhum`, não diga nem analise nada sobre eles; havendo, repasse cada um como o script deu (identificador, números, arquivo, regra e como validar), sem classificar, propor correção nem abrir issue. "Não medido" não é zero.
3. Compare com avaliações anteriores em `~/.gateflow/evaluations.jsonl` (uma linha por recorte, com versão do plugin, modelos, projeto e branch); as antigas estão só em `evaluations.md`. Versão "desconhecida" não serve de antes e depois; linha de `formato` diferente foi medida com outra regra de preço e contagem: reavalie o recorte antes de comparar. Exceção: a de `formato` 2 só não tem `sinais`; o consumo dela compara com a 3 e os sinais dela são não medidos.
4. Aponte até três causas de gasto com evidência e uma mudança para cada. Não altere o fluxo sem pedido. Não proponha trocar ou abrir sessão (o dev não quer esse alerta) e não cite comando que não seja do gateflow.

## Auditar o processo (só se o dev pedir)
1. Monte a linha do tempo com horários reais (`git reflog --date=iso-strict`, `git log`, `gh pr view --json createdAt,mergedAt,statusCheckRollup`, `gh run view`). Sem âncora, diga que é lacuna; não estime como se fosse medida.
2. Procure repetição: mesma verificação rodada sem mudança no código, arquivo relido por vários agentes, agente sem propósito, referência carregada e não usada.
3. Classifique os gargalos por tempo real e depois por token.
4. Proponha a correção como texto, dizendo o arquivo e a seção, e **pare**. Aplique só com o sim: o que só vale no projeto avaliado, como lição dele (`docs/licoes.md`, seção 8 do `implementation-workflow`), que só chega à tarefa seguinte depois de commitada e levada à base por branch e PR do projeto; o resto, na pasta fonte do plugin, nunca na cópia instalada. Regra nova do plugin entra curta, de preferência fundida a uma que já exista, geral (sem número de issue, medição ou nome de projeto) e sem agente novo.

Diga sempre: o custo é estimativa por tabela de preço de API; a revisão do CI, sessões na nuvem e pedidos que a transcrição não grava ficam de fora; o número não mede a qualidade do código.
