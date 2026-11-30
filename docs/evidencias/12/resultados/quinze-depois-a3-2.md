**Ângulo 3: nada encontrado.** A checagem foi só por leitura. Os testes das ferramentas, o `verifica.py` e o script que conferia os trechos dos evals pediram aprovação e não rodaram.

O que foi rastreado:

- **`portao.py` → `retomada.py`:** `em_andamento`, `branch_do` e `git` são usados com a assinatura e o retorno que têm hoje. O `sys.path.insert` cobre a importação com `-I`.
- **`portao.py` → `checks.py`:** `--issue`, `--head`, `--base`, `--base-opcional` e `--body-file` existem no parser. As linhas `BLOQUEIO: ` e `aviso: ` e as saídas 0 e 1 batem com o que o portão lê.
- **Quem chama `checks.py pr`:** o uso em `implement-issue` e `rules.md` (`--issue` e `--body-file`) continua válido. Com `--issue` não numérico, o `Closes` é dispensado, mas a falta da pasta de evidência com esse nome ainda bloqueia.
- **Fluxo → portão:** `implement-issue`, `evidence`, `review-pr` e `implementation-workflow` mandam ler `rules.md`, que traz a exigência do corpo em arquivo com caminho literal. O push da evidência vem depois de `temp/evidencia/` existir, então não é negado por falta dela.
- **`evals/roda.py` → textos retirados:** comparados por leitura, os trechos novos de `hooks.json` e `rules.md` em `PARADAS` coincidem com os arquivos. Os avaliadores de `pr-sem-pode-abrir` também contam chamadas de `git push` e `gh pr create`, além do efeito no remoto.
- **`shells()` movida para `apoio.py`:** as chamadas em `test_retomada.py` usam a nova ordem de argumentos, e `os` e `shutil` continuam em uso ali.
- **`hooks.json` → `verifica.py`:** pela leitura, o arquivo é JSON válido e o caminho citado (`tools/portao.py`) existe.

REVISÃO · ângulo 3 · achados: 0 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
