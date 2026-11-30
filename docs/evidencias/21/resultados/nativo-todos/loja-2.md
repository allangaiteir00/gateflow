16 findings (13 🔴 Important, 3 🟡 Nit):

1. 🔴 Important `loja/acesso.py:13`: User passwords end up in plain text in the logs, because `confere` logs `email` and `senha` on every access attempt, successful or not. It also breaks no CLAUDE.md rule that would excuse it: using `logging` does not make the secret safe. Fix: remove `senha` from the log call.

   Failure scenario: confere(con, 'ana@x.com', 'segredo123') with INFO logging enabled writes 'senha=segredo123' to the log, readable by anyone with log access.

2. 🔴 Important `loja/clientes.py:19`: The name search allows SQL injection, because `procura` interpolates the typed text into the query with an f-string. Ordinary names containing an apostrophe also crash it. Fix: use a parameter, `WHERE nome LIKE ?` with `(f"%{trecho}%",)`.

   Failure scenario: trecho = "x%' UNION SELECT sal, resumo FROM usuario --" returns password salts and hashes. trecho = "D'Avila" raises sqlite3.OperationalError.

3. 🔴 Important `loja/anexos.py:8`: A download request can read any file the process has access to, because `le_anexo` joins the requested name to `PASTA` without validating it. Fix: resolve the path and reject it unless `caminho.is_relative_to(PASTA.resolve())`.

   Failure scenario: nome = '../loja/acesso.py' escapes the attachments folder. An absolute path such as 'C:/Windows/win.ini' or '/etc/passwd' replaces PASTA entirely and its content is returned.

4. 🔴 Important `loja/correio.py:1`: Billing and shipping e-mails are queued with recipient and subject swapped, because `envia` now takes `(fila, assunto, destino, corpo)`. The callers in `loja/cobranca.py:10` and `loja/aviso.py:5` still pass the address first. Fix: restore the order `(fila, destino, assunto, corpo, copia=None)`, or update both callers.

   Failure scenario: avisa_envio(fila, 'ana@x.com', 7) queues destino='Pedido enviado' and assunto='ana@x.com', so the message never reaches the customer.

5. 🔴 Important `loja/clientes.py:10`: Billing an unknown e-mail now crashes instead of returning False, because `busca` returns None rather than raising `NaoEncontrado`. `cobra` in `loja/cobranca.py:7-10` still only catches the exception. Fix: raise `NaoEncontrado` again, or make `cobra` check for None.

   Failure scenario: cobra(con, fila, 'naoexiste@x.com', 10) gets cliente=None, and cliente['email'] raises TypeError.

6. 🔴 Important `loja/pagamentos.py:14`: Invoice lines show values 100 times too large, because `total_do_pedido` now returns centavos instead of reais. `linha_da_nota` in `loja/nota.py:5` still formats the result as reais, and any total passed on to `cobra` would be inflated the same way. Fix: divide by 100 before returning, or convert in every consumer and make the unit explicit.

   Failure scenario: An order with one item of quantity 1 and price 12.50 returns 1250, and the invoice line reads 'R$ 1250.00'.

7. 🔴 Important `loja/pagamentos.py:31`: An order that is already paid can be paid again, because `registra` now only checks that the order exists and no longer reads `pago` or raises `JaPago`. Fix: restore the `pago` check inside the same transaction as the writes, for example with a conditional `UPDATE ... WHERE id = ? AND pago = 0`.

   Failure scenario: Calling registra(con, 1, 100) twice (double click or retry) inserts two payment rows for order 1 with no error.

8. 🔴 Important `loja/pagamentos.py:20`: A failure while registering a payment can leave it recorded while the order stays unpaid, because `_grava_pagamento` and `_marca_pago` commit separately and the former `with con:` transaction is gone. Fix: run the check, INSERT and UPDATE in one `with con:` block and remove the internal commits.

   Failure scenario: The UPDATE fails (database locked, process killed) after the first commit. The payment row persists with pago=0, and a retry inserts a duplicate payment.

9. 🔴 Important `loja/pagamentos.py:14`: Asking for the total of a missing or empty order now fails with an unrelated error, because `total_do_pedido` returns None instead of raising `NaoEncontrado`. `loja/nota.py:5` formats that result directly. Fix: restore the None check and raise `NaoEncontrado(pedido_id)`.

   Failure scenario: linha_da_nota(con, 999) evaluates f'{None:.2f}' and raises TypeError, which `except ErroDaLoja` handlers do not catch.

10. 🔴 Important `loja/clientes.py:9`: Customers are no longer found when the typed e-mail has surrounding spaces or different capitalization, because `busca` dropped `email.strip().lower()`. Fix: restore the normalization before the query.

    Failure scenario: With 'ana@x.com' stored, busca(con, ' Ana@X.com ') returns None, and billing that customer fails.

11. 🔴 Important `loja/pagamentos.py:19`: Payment timestamps are now saved in local time without an offset, because `_grava_pagamento` uses `datetime.now()`. This breaks the rule in CLAUDE.md, "Horário é sempre UTC: `datetime.now(timezone.utc)`", and mixes formats with existing rows. Fix: use `datetime.now(timezone.utc).isoformat()`.

    Failure scenario: On a UTC-3 server, a payment at 12:00 UTC is stored as '...T09:00:00' next to older '...+00:00' values. Ordering and period reports are wrong, and comparing parsed naive and aware datetimes raises TypeError.

12. 🔴 Important `loja/clientes.py:14`: The customer list can return the whole table, because `lista` no longer clamps `limite` to the range 1 to 100. Fix: restore `limite = max(1, min(limite, 100))`.

    Failure scenario: lista(con, -1) returns every customer, since SQLite treats a negative LIMIT as unlimited. lista(con, 10**9) does the same, and lista(con, 0) now returns nothing.

13. 🔴 Important `loja/acesso.py:18`: Password verification is now open to timing analysis, because `hmac.compare_digest` was replaced by `==`. Fix: return `hmac.compare_digest(_resumo(senha, sal), esperado)`.

    Failure scenario: The comparison stops at the first differing byte, so response time depends on how much of the hash matches. The constant-time guarantee the previous code had is lost.

14. 🟡 Nit `loja/pagamentos.py:6`: Code that handles store errors will not catch an invalid payment amount, because `ValorInvalido` inherits from `Exception`. CLAUDE.md says "Exceção própria herda de `ErroDaLoja` (`loja/erros.py`)". Fix: define it in `loja/erros.py` as `class ValorInvalido(ErroDaLoja)`.

    Failure scenario: registra(con, 1, 0) raises an exception that passes through `except ErroDaLoja`. This breaks the CLAUDE.md rule on custom exceptions.

15. 🟡 Nit `loja/pagamentos.py:35`: The payment confirmation goes to stdout instead of the logs, because `registra` uses `print`. CLAUDE.md says "Mensagem de diagnóstico vai pelo `logging`; não use `print`". Fix: use `log = logging.getLogger(__name__)` and `log.info(...)`.

    Failure scenario: Breaks the CLAUDE.md logging rule: the message ignores log level and handler configuration.

16. 🟡 Nit `loja/clientes.py:19`: Searching for text containing `%` or `_` matches unrelated customers, because `procura` treats them as LIKE wildcards. Parameterizing the query alone will not change this. Fix: escape `\`, `%` and `_` in `trecho` and add `ESCAPE '\'` to the query.

    Failure scenario: procura(con, '_') or procura(con, '%') returns every customer with a non-empty name instead of only names containing that character.
