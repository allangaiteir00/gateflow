Não consegui rodar o experimento: o ambiente recusou o comando (o último exigia aprovação) e não tentei contornar. Os achados abaixo vêm de seguir o código linha a linha.

ACHADO 1.1 · impeditivo · tools/portao.py:255
- **Resumo**: no `gh pr create`, um `--head` escrito com variável ou `$(...)` é tratado como nome literal de branch, nenhum plano casa e o portão se cala. O `le_push` (linha 209) trata o mesmo `$` como a branch atual.
- **Cenário de falha concreto**: na branch `feat/15-x`, sem evidência, `gh pr create --head "$(git branch --show-current)" --body-file corpo.md` ou `--head "$ramo"` (também no PowerShell, `--head $ramo`) passa sem negar nem pedir confirmação. Sem aspas, `--head $(...)` dá no mesmo: o `(` corta o comando e sobra `--head $`.
- **Como você verificou**: segui o fluxo. `cabeca` fica `"$ramo"`, `ramos` fica `["$ramo"]`, o `r or atual` de `decide` mantém o texto, `plano` é `None`, há `continue` e `decide` devolve `None`. O teste `git push origin $ramo` espera negação, e não há equivalente para `--head`. A ressalva do README sobre "comando montado em variável" não descreve este caso, em que o comando é literal e só o valor é variável. Correção provável: `--head` que comece com `$` vira `None`, com um teste.

ACHADO 1.2 · sugestão · tools/portao.py:180
- **Resumo**: em opções curtas agrupadas, `opcoes` só reconhece a que recebe valor quando ela é a primeira letra, então o valor vira argumento solto.
- **Cenário de falha concreto**:
  - `gh pr create -dF corpo.md`: `-F` fica vazio e o comando válido é negado com "use --body-file".
  - `gh pr create -dH feat/15-x ...`, rodado de outra branch: o head é ignorado, a branch atual é conferida e o portão se cala.
  - `git push -uo ci.skip origin feat/15-x`: `ci.skip` vira o remoto, `origin` e a branch viram refs. Aqui a branch ainda é conferida, mas a leitura dos argumentos fica deslocada.
- **Como você verificou**: li o código. `a[:2]` é `-d` ou `-u`, fora de `com_valor`, e o `else` grava cada letra com `""` sem consumir o argumento seguinte.

ACHADO 1.3 · sugestão · tools/portao.py:283
- **Resumo**: um `--base` com variável é repassado literalmente ao `checks.py`, que pula em silêncio as conferências de atraso e de número repetido.
- **Cenário de falha concreto**: com evidência e corpo certos, `gh pr create --base "$base" -F corpo.md` com número de ADR ou migration repetido em outra PR recebe "sem bloqueios" sem nenhum aviso, quando deveria ser negado.
- **Como você verificou**: segui `tools/checks.py` nas linhas 92-97. `ref` vira `"$base"`, `rev-list` e `diff` falham, `roda` devolve `None`, o resultado vira `0` e lista vazia. O `checks.py` já aceitava base inexistente antes; o novo é o portão repassar texto não expandido. Omitir a base nesse caso, ou avisar quando a referência não existe, resolve.

REVISÃO · ângulo 1 · achados: 3 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
