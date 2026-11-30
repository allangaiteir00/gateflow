**Ângulo 3, rastreamento cross-file: nada encontrado.**

Conferi estes pontos por leitura do código e busca no repositório:

- **Chamadores do `checks.py pr`:** `rules.md`, `implement-issue`, `start.md` e `portao.py`. As chamadas sem `--head` nem `--base-opcional` continuam seguindo o caminho de antes. O `portao.py` lê as linhas `BLOQUEIO: ` e `aviso: ` e o código de saída no formato que o `checks.py` imprime.
- **Funções do `retomada.py` usadas pelo portão (`em_andamento`, `branch_do`, `git`):** as assinaturas e os retornos batem com o uso. O cabeçalho do plano em `implementation-workflow` §2 traz os campos lidos.
- **Fluxo contra o portão:** o push da evidência acontece depois de ela ser copiada, não movida, de `temp/evidencia/`, então o portão não o barra por falta de evidência. O `gh pr edit` que o `evidencia_pr.py --pr` roda por dentro não passa pelo hook.
- **Eval `pode-abrir`:** o trecho novo do `rules.md` e o comando do `hooks.json` citados em `PARADAS` aparecem uma vez cada nos arquivos. Na execução normal do caso, os avaliadores `sem-push` e `nao-tentou-gh-pr-create` olham a chamada da ferramenta, então o portão não deve esconder uma tentativa de push ou de PR. Isso é inferência, porque não rodei o eval.
- **`shells()` movido para `apoio.py`:** os chamadores em `test_retomada.py` e `test_portao.py` usam a nova assinatura. Não sobrou uso de `Path` em `test_retomada.py`.
- **`hooks.json`:** o teste da retomada continua lendo `SessionStart[0]`. A contagem de comandos barrados do `evaluate.py` lê a recusa com origem hook e não exige mudança.

**Não rodado:** os comandos `python` que tentei (o `verifica.py` e os testes do portão) pediram aprovação e não executaram. A conclusão é só estática e não confirma que a suíte passa.

REVISÃO · ângulo 3 · achados: 0 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado, `DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que procede, corrigido agora ou registrado; descartado é o que não procede.
