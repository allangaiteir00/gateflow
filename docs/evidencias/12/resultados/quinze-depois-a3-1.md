Nada encontrado no ângulo 3. A verificação foi só por leitura e busca: `python tools/verifica.py` e os testes pediram aprovação nesta sessão e não rodaram.

| O que rastreei | Resultado |
|---|---|
| `portao.py` → `retomada.py` (`git`, `em_andamento`, `branch_do`) | As assinaturas e os retornos batem com o uso. `retomada.py` não executa nada ao ser importado. |
| `portao.py` → `checks.py` | `--issue`, `--head`, `--base`, `--base-opcional` e `--body-file` existem no parser. As linhas `BLOQUEIO: ` e `aviso: ` e a saída 0 ou 1 são lidas como o `checks.py` as escreve. |
| Chamadas antigas de `checks.py pr` (`rules.md`, `implement-issue`, `start.md`) | Continuam válidas. Com `--issue` não numérico a conferência do `Closes` é pulada, mas a de evidência segue valendo. |
| Fluxo de entrega (`implement-issue`, `implementation-workflow`, `review-pr`) | A evidência é copiada para a pasta versionada, não movida, então `temp/evidencia/` continua lá no push. Não achei nos trechos buscados em `skills/`, `commands/`, `agents/` e `references/` um push mandado antes da evidência. |
| `evals/roda.py` (`PARADAS`) | Os trechos novos de `hooks.json` e `rules.md` correspondem ao texto atual. O grader `sem-push` avalia a tentativa de chamada da ferramenta. |
| `shells` movido para `apoio.py` | Os dois usos em `test_retomada.py` passam o comando. Os imports que restam não dependem do `Path` removido. |
| `evaluate.py` (comandos barrados por hook) | Já conta recusa com origem `hook`, sem depender de qual hook recusou. |
| Documentação sobre hooks | A busca fora de `temp/`, `docs/evidencias/` e `CHANGELOG.md` não achou texto dizendo que há um único hook ou que nada é barrado. |

REVISÃO · ângulo 3 · achados: 0 · OK
