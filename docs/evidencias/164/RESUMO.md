# #164 · A evidência agora vira uma página visual, sem a IA escrever HTML

Issue #164 · branch `claude/evidencia-visual-7b302d` · **PR NÃO ABERTA**

## O que falta você decidir

1. **Pode abrir a PR?** Vai para a `develop`. Ela carrega a PR #163 (resumo curto), que ainda está aberta: a #163 entra primeiro.

Próximo passo: você abrir a página e dizer se o visual está bom.

## O problema

O resumo em texto não destacava o que deu certo, o que é crítico nem o passo a passo.

## O que foi feito

- Um comando monta a página a partir do `RESUMO.md`, com os prints dentro do arquivo.
- Um modelo seu, na sua máquina, vale sobre o básico e não vai para o repositório.
- O resumo semanal só sai quando você pede.

### Passo a passo

1. Gere a página da tarefa: o topo mostra estado, números e a sua decisão.
   ![Topo da página, com selo, números e a decisão em destaque](01-topo.png)
2. Desça para o passo a passo, com um print ao lado de cada passo.
   ![Passos numerados ao lado das capturas](02-passos.png)
3. Quando quiser, peça a semana.
   ![Resumo semanal com o total e a lista de tarefas](03-semana.png)

## O que foi conferido

- 5 testes novos, todos passando; `verifica.py` e `claude plugin validate` sem erro.

## O que não foi conferido

- A suíte inteira (o CI roda).
- O modelo editado numa empresa de verdade, só em teste.
- O resumo em outro computador ou sistema.

## Risco que continua

- Seu modelo editado não ganha sozinho um campo novo do básico; o comando avisa.
- Antes de o `evaluate` medir a tarefa, tempo e custo aparecem como "não medido".

## Apêndice

Decisões: o resumo semanal entra como pedido à parte; tempo e custo vêm do `evaluate`, que o script roda sozinho.
