Li o diff inteiro, `checks.py` e `retomada.py`. Os dois experimentos com `python` ficaram bloqueados por pedido de aprovação, então os achados abaixo foram verificados seguindo o código à mão, sem execução. Não alterei nenhum arquivo.

ACHADO 1.1 · impeditivo · tools/portao.py:255
- **Resumo:** `gh pr create --head` com variável ou `$(...)` faz o portão se calar, porque o valor literal é tratado como nome de branch (o `le_push`, na linha 209, converte `$...` para a branch atual).
- **Cenário de falha concreto:** na branch da tarefa e sem evidência, `gh pr create --head "$(git branch --show-current)" --fill` ou `--head "$BRANCH"` (Bash), ou `--head $branch` (PowerShell), não é negado nem pede confirmação, e a PR abre sem conferência. Sem aspas, `--head $(git branch --show-current)` também passa, com o valor reduzido a `$`.
- **Como você verificou:** `cabeca` recebe o texto literal, então `ramos = ["$BRANCH"]`. Em `decide` (linha 319), `r or atual` mantém esse texto, nenhum plano casa, há `continue` e a resposta é `None`. O limite do README ("comando montado em variável") não descreve um argumento em variável: `git push origin $ramo` é negado e tem teste, e `--body-file "$corpo"` também é negado.

ACHADO 1.2 · sugestão · tools/portao.py:77
- **Resumo:** um envio dentro de `$(...)` entre aspas duplas não é lido, e esse caso não aparece nos limites documentados.
- **Cenário de falha concreto:** `saida="$(git push 2>&1)"; echo "$saida"` passa sem conferência na branch da tarefa, enquanto `saida=$(git push)` é lido.
- **Como você verificou:** o laço de aspas junta todo o conteúdo em uma só palavra `saida=$(git push 2>&1)`, que `programa` descarta como atribuição. O README cita só crases, variável, alias, script e `bash -c`. Basta ler a substituição ou acrescentá-la aos limites.

ACHADO 1.3 · sugestão · tools/portao.py:183
- **Resumo:** em opções curtas agrupadas que terminam numa opção com valor (`-fo x`, `-dF arq`, `-dH branch`), o valor vira argumento solto.
- **Cenário de falha concreto:** em `git push -fo ci.skip origin`, `ci.skip` é lido como remoto e `origin` como branch, e o portão se cala. `gh pr create -dF corpo.md` é negado pedindo `--body-file`, embora o arquivo tenha sido passado.
- **Como você verificou:** em `opcoes`, só `a[:2]` é comparado com `com_valor`. Com `-f` ou `-d` na frente, todas as letras viram marcas vazias e o próximo argumento não é consumido.

ACHADO 1.4 · sugestão · tools/portao.py:206
- **Resumo:** o refspec `:` (ou `+:`), que envia as branches correspondentes, é tratado como exclusão de branch remota.
- **Cenário de falha concreto:** `git push origin :` na branch da tarefa, sem evidência, envia os commits sem conferência.
- **Como você verificou:** `":".partition(":")` dá origem vazia com dois-pontos, o que leva a `continue`. `ramos` fica vazio e `le_push` devolve `None`. A condição precisaria exigir também um destino não vazio, e tratar `:` como a branch atual ou todas.

REVISÃO · ângulo 1 · achados: 4 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
