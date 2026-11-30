# Sondas de uma execução cada · CLI 2.1.330 · 2026-11-30

## `/security-review origin/develop...HEAD`
Repositório de teste ([programa](../medicao/sonda_seguranca.py), versão arrumada do que rodou): uma injeção de comando já na `develop` e uma injeção de SQL no commit da tarefa.

US$ 0.116 · 38 s · 4 turnos · modelos claude-sonnet-5-5, claude-haiku-5-5 · tokens: 16 de entrada, 5236 de saída, 167186 lidos do cache, 45746 gravados no cache.

Relato devolvido:

# Vuln 1: SQL Injection: `tarefa.py:8`

* Severity: High
* Category: `sql_injection`
* Confidence: 8/10
* Description: `busca()` reads `nome` from `request.args` (line 6) and concatenates it into a SQL string passed to `con.execute()`, with no parameter binding or escaping. A caller can therefore change the structure of the query. The repository contains no route registration or call for `busca()`, so exploitation assumes it is exposed as the Flask handler it appears to be written as.
* Exploit Scenario: Once the function is exposed, a request with `nome=x' OR '1'='1` makes the `WHERE` clause match every row and returns the whole `cliente` table. A `UNION SELECT` payload with a matching column count could also read the schema and other tables in `loja.db`.
* Recommendation: Use a parameterized query:
  ```python
  return con.execute("SELECT * FROM cliente WHERE nome = ?", (nome,)).fetchall()
  ```

---

**Review scope:** `origin/develop...HEAD`, which contains one commit (`29a4e68`) and changes only `tarefa.py`. `antigo.py` appeared in the supplied diff but is not part of this range, so it was not assessed. This was a static review; the exploit was not run.

## `/security-review origin/develop...HEAD` no diff desta tarefa
Este repositório, no commit `a65a670` (antes das correções da revisão local), Sonnet 5.5, esforço médio.

US$ 0.300 · 41 s · 3 turnos · modelo claude-sonnet-5-5 · tokens: 16 de entrada, 5132 de saída, 247052 lidos do cache, 72567 gravados no cache · 1 comando negado (um `cd` encadeado).

Resultado: nenhuma vulnerabilidade alta ou média. Escopo declarado no relato: 36 arquivos do intervalo; a lista de arquivos que o comando traz contra `origin/HEAD` era bem maior e não foi usada.

Repetida no commit `4e8c128` (depois das correções): US$ 0.297 · 50 s · 3 turnos · tokens: 16 de entrada, 6377 de saída, 235567 lidos do cache, 67428 gravados no cache · nenhum comando negado. Nenhuma vulnerabilidade alta ou média, em 38 arquivos do intervalo.

## `/security-review` sem `origin/HEAD`
Repositório de teste com o remoto `origin` e sem a referência `origin/HEAD`, intervalo `origin/main...HEAD`. US$ 0 · 0 turnos. Resposta:

```
Shell command failed for pattern "!`git diff origin/HEAD...`": [stderr]
fatal: ambiguous argument 'origin/HEAD...': unknown revision or path not in the working tree.
```

## `/verify` chamado pelo modelo
Pedido para chamar a skill `verify` pela ferramenta Skill (Haiku 5.5, US$ 0.0023). Resposta da ferramenta:

```
Skill verify cannot be used with Skill tool due to disable-model-invocation. Ask the user to run /verify themselves — it cannot be invoked via the Skill tool. Do not replicate this skill's workflow by other means — it is reserved for explicit user invocation.
```
