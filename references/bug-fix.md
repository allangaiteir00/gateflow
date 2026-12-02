# Correção de bug

Vale para tarefa que corrige comportamento que já deveria funcionar. É o mesmo fluxo, com as mesmas paradas; muda o que o plano e a evidência trazem.

## Antes do plano, sem editar o repositório
1. **Reproduzir.** Rode o caso relatado pelo caminho que o usuário usa, com um comando ou um script fora do repositório, e guarde a saída. Não reproduziu: diga o que tentou, peça o que falta (dado, passo, ambiente) e **pare**; não corrija no chute.
2. **Achar a causa.** Vá do sintoma até a linha onde o resultado deixa de ser o esperado e confirme com um experimento. Procure o mesmo erro onde o código faz a mesma coisa.

O plano leva a reprodução, a causa (`arquivo:linha`), o teste e a correção.

## Depois do sim ao plano
3. **Teste que falha.** Escreva o teste do caso relatado e rode **antes de mexer no código**: ele precisa falhar na conferência do comportamento, não por erro do próprio teste. Passou: ele não pega o bug, reescreva. Guarde a saída. Projeto sem teste automatizado: use o comando da reprodução e diga isso. O que é comportamento do modelo (texto de skill ou de regra) e teste comum não cobre prova-se com caso de eval, onde o projeto tiver: falha sem a correção e passa com ela; confira antes o ambiente e o custo, e sem eles diga na evidência que a prova não rodou.
4. **Corrigir** a causa, não o sintoma, com a menor mudança. O mesmo teste passa, sem ser afrouxado; depois, o gate.
5. **Evidenciar.** O `RESUMO.md` traz como reproduzir, a causa e, copiadas do terminal, as linhas do teste antes (a que mostra a falha) e depois (passando).
