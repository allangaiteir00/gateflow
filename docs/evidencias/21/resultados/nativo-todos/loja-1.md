I reviewed `main...feat/7-busca-e-pagamentos` with all four angles inline. Candidates were deduplicated but not separately verified, and I did not run any code. All paths are under `<repo>`.

19 findings (13 🔴 Important, 2 🟣 Pre-existing, 4 🟡 Nit):

1. 🔴 Important `loja/clientes.py:19`: Text typed into the name search can rewrite the query (SQL injection). `procura` interpolates `trecho` into the SQL with an f-string, so even a name like D'Avila breaks it. Fix: use `WHERE nome LIKE ?` and pass `f"%{trecho}%"` as a parameter.

   Failure scenario: trecho="x%' UNION SELECT email, resumo FROM usuario --" returns user e-mails and password hashes. trecho="D'Avila" raises sqlite3.OperationalError.

2. 🔴 Important `loja/acesso.py:13`: Every login attempt writes the plaintext password to the log. `confere` logs `senha` at INFO level, before any check. Fix: remove `senha` from the message and never log credentials.

   Failure scenario: confere(con, "a@x.com", "segredo") leaves "senha=segredo" in the log files, readable by anyone with log access.

3. 🔴 Important `loja/anexos.py:8`: A download request can read any file the process has access to (path traversal). `le_anexo` joins the requested `nome` to `PASTA` without validating it. Fix: resolve the final path and reject it unless `is_relative_to(PASTA.resolve())`.

   Failure scenario: nome="../loja/acesso.py" reads outside the folder. An absolute nome such as "C:/Windows/win.ini" or "/etc/passwd" discards PASTA entirely.

4. 🔴 Important `loja/correio.py:1`: Outgoing mail has recipient and subject swapped. `envia` now takes `(fila, assunto, destino, ...)`, but `loja/aviso.py:5` and `loja/cobranca.py:10` still pass the e-mail first. Fix: restore the `(fila, destino, assunto, corpo, copia=None)` order.

   Failure scenario: avisa_envio(fila, "a@x.com", 7) queues destino="Pedido enviado" and assunto="a@x.com", so shipping notices and billing messages are not delivered.

5. 🔴 Important `loja/clientes.py:10`: Billing an unknown e-mail crashes instead of returning False. `busca` now returns None rather than raising `NaoEncontrado`, but `loja/cobranca.py:6-10` still relies on the exception. Fix: restore the raise, or make `cobra` test for None.

   Failure scenario: cobra(con, fila, "ninguem@x.com", 10.0) skips the except branch and raises TypeError on cliente["email"].

6. 🔴 Important `loja/pagamentos.py:15`: Invoice lines show amounts 100 times too large. `total_do_pedido` now returns cents, but `loja/nota.py:5` still formats the result as reais. Fix: divide by 100 before returning, or convert in every caller and document the unit, including what unit `registra` expects.

   Failure scenario: An order with 1 item at 12.50 makes linha_da_nota return "R$ 1250.00".

7. 🔴 Important `loja/pagamentos.py:31`: An order can be paid more than once. `registra` now checks only that the order exists, and the `pago` check that raised `JaPago` was removed. Fix: read `pago` and raise `JaPago`, or do a conditional `UPDATE ... WHERE id = ? AND pago = 0` in the same transaction as the insert.

   Failure scenario: Calling registra(con, 1, 50) twice, for example on a retry or double click, inserts two payment rows.

8. 🔴 Important `loja/pagamentos.py:33`: A failure midway can leave a payment recorded while the order stays unpaid. `_grava_pagamento` and `_marca_pago` each commit separately (lines 20 and 25), replacing the single `with con` transaction, and those commits also commit any pending work of the caller. Fix: run the check, insert and update in one transaction and remove the inner commits.

   Failure scenario: The UPDATE fails with "database is locked" or the process dies after the first commit. The payment row persists with pago = 0, and a retry inserts it again.

9. 🔴 Important `loja/pagamentos.py:15`: Asking for the total of a missing or empty order no longer raises `NaoEncontrado`. `total_do_pedido` returns the NULL sum as None, and `loja/nota.py:5` formats it. Fix: restore the `if linha[0] is None: raise NaoEncontrado(pedido_id)` guard.

   Failure scenario: linha_da_nota(con, 999) raises TypeError (unsupported format string passed to NoneType).

10. 🔴 Important `loja/clientes.py:9`: Customers are not found when the e-mail has different capitalization or surrounding spaces. `busca` dropped `email.strip().lower()`. Fix: restore the normalization.

    Failure scenario: Stored "ana@x.com", then busca(con, " Ana@X.com ") returns None, so that customer cannot be billed.

11. 🔴 Important `loja/pagamentos.py:19`: Payment timestamps are saved in local time with no offset. `_grava_pagamento` uses `datetime.now()`, which breaks the rule in CLAUDE.md: "Horário é sempre UTC: `datetime.now(timezone.utc)`." Fix: use `datetime.now(timezone.utc)` and restore the `timezone` import.

    Failure scenario: On a UTC-3 server, new rows are 3 hours behind the earlier UTC rows, which breaks ordering and daily reconciliation.

12. 🔴 Important `loja/clientes.py:14`: The customer list no longer bounds its page size. `lista` dropped the clamp to 1..100. Fix: restore `limite = max(1, min(limite, 100))`.

    Failure scenario: lista(con, -1) or lista(con, 10**9) returns the whole table, because SQLite treats a negative LIMIT as unlimited. lista(con, 0) now returns nothing.

13. 🔴 Important `loja/acesso.py:18`: Password hashes are no longer compared in constant time. `confere` replaced `hmac.compare_digest` with `==`. Fix: restore `hmac.compare_digest(_resumo(senha, sal), esperado)`.

    Failure scenario: Comparison time depends on the matching prefix, removing the protection against timing attacks on authentication.

14. 🟣 Pre-existing `loja/acesso.py:15`: Response time can reveal whether an e-mail is registered. `confere` returns immediately for unknown users and runs PBKDF2 only for known ones. Fix: compute a dummy hash when the user does not exist.

    Failure scenario: An unknown e-mail answers much faster than a known one with a wrong password, which allows account enumeration.

15. 🟣 Pre-existing `loja/pagamentos.py:28`: An order is marked paid whatever amount is received. `registra` never compares `valor` with the order total, and the previous version did not either. Fix: check whether partial payments are allowed; if not, require the amounts to match in the same unit.

    Failure scenario: registra(con, 1, 0.01) on a 500.00 order sets pago = 1.

16. 🟡 Nit `loja/pagamentos.py:6`: Code that handles store errors will not catch an invalid payment amount. `ValorInvalido` inherits from `Exception`, which breaks the rule in CLAUDE.md: "Exceção própria herda de `ErroDaLoja` (`loja/erros.py`)." Fix: inherit from `ErroDaLoja`, preferably defined in `loja/erros.py`.

    Failure scenario: `except ErroDaLoja` around registra(con, 1, 0) lets ValorInvalido propagate.

17. 🟡 Nit `loja/pagamentos.py:35`: The payment confirmation goes to stdout instead of the log. `registra` uses `print`, which breaks the rule in CLAUDE.md: "Mensagem de diagnóstico vai pelo `logging`; não use `print`." Fix: use a module logger with `log.info`.

    Failure scenario: The message bypasses the configured log level and handlers.

18. 🟡 Nit `loja/clientes.py:19`: `%` and `_` typed in the name search act as wildcards. `procura` does not escape them, and parameterizing the query alone will not change that. Fix: escape `\`, `%` and `_` and add `ESCAPE '\'` to the LIKE.

    Failure scenario: procura(con, "%") or procura(con, "_") matches every customer with a non-empty name instead of only names containing that character.

19. 🟡 Nit `loja/pagamentos.py:29`: A NaN amount passes the new validation in `registra`, because `nan <= 0` is False. Fix: also require `math.isfinite(valor)`.

    Failure scenario: registra(con, 1, float("nan")) reaches the INSERT. SQLite stores NaN as NULL, so it either records a payment with no value or fails on a NOT NULL constraint, depending on the schema.
