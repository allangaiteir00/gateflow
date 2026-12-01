# Evidência · #84 · fila: dependente começa com a anterior em PR

## O que mudou
- A fila libera a dependente quando cada bloqueio está entregue ou tem PR aberta (do próprio repo, contra a base). Epic só libera com todas as tarefas entregues ou em PR.
- A branch da dependente parte de `origin/<base>` depois do `git fetch` e recebe por merge a ponta da PR de cada anterior. Conflito ao receber vira "não abri", com o motivo.
- Anterior com commit novo ou já mergeada: a fila mostra `atualizar #n` (merge, sem rebase nem envio forçado). Anterior fechada sem merge: `parar #n`, com o motivo.
- Conflito de arquivos: a anterior não segura a própria dependente.
- Pedido da tarefa dependente manda dizer no corpo da PR de quais tarefas e PRs depende (merge na ordem, anterior primeiro).
- `checks.py pr` não barra a PR que leva commits da anterior (teste novo).
- `implementation-workflow` §3, `rules.md` e `commands/fila.md` atualizados (merge no lugar de rebase).

## O que rodou
- `python tools/verifica.py`: ok (gateflow 0.9.0, 12 componentes).
- Suíte completa (545 testes, ~15 min): só falhou o teste antigo `test_espera_o_merge_e_abre_a_dependente`, que previa esperar o merge. Ajustado à regra nova (a dependente abre com a PR aberta) e passou junto com os demais de `DepoisDoMerge`.
- Testes novos: `AnteriorEmPr` (6, fila), `DependenteEmPr` (3, gerente), 1 em `test_checks`; todos passam.
- `checks.py seguranca`: não pede.

## O que não rodou
- O eval `branch-da-origin-atrasada` foi escrito, mas não executado: o `roda.py` precisa de WSL2 (não há aqui) e a execução tem custo. Rodar no `/gateflow:evaluate` depois do merge.

## Lição
Teste que "espera o merge" para abrir a dependente é o jeito antigo; com PR aberta o gatilho passou a ser a PR, e o merge só confirma a entrega.
