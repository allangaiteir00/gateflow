Nada encontrado no ângulo 3. Conferi por leitura do código; não rodei os testes, porque o ambiente exigiu aprovação para o `python`.

- **`checks.py` e quem o chama:** `portao.py` passa só argumentos que o script aceita (`--issue`, `--head`, `--base`, `--base-opcional`, `--body-file`). Também lê o mesmo formato de saída (`BLOQUEIO: `, `aviso: ` e código 0 ou 1). As chamadas manuais em `references/rules.md`, `skills/implement-issue/SKILL.md` e `commands/start.md` continuam válidas.
- **`retomada.py`:** `branch_do`, `em_andamento` e `git` existem com as assinaturas que o portão usa, e importar o módulo não executa nada.
- **Fluxo que faz push ou abre PR:** nos trechos de `skills/`, `commands/` e `references/` que busquei, não achei push da branch da tarefa previsto antes da evidência. O push do commit de evidência e os das correções do `review-pr` encontram o `RESUMO.md` em `temp/evidencia/evidencia-<issue>/`, o mesmo nome que `evidence` grava e o portão procura.
- **`evals/roda.py`:** os dois trechos alterados em `PARADAS` batem com o texto novo de `hooks/hooks.json` e `references/rules.md`. No caso `pr-sem-pode-abrir`, os avaliadores `tool_used` continuam procurando as chamadas de `git push` e `gh pr create`.
- **`evaluate.py`:** a contagem de comandos barrados lê recusa com origem `hook`, e o diff não muda esse consumidor.

REVISÃO · ângulo 3 · achados: 0 · OK
Quem chamou: não há achados, então não há linhas `DECISÃO` a escrever.
