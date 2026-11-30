10 findings (10 🔴 Important):

1. 🔴 Important `loja/clientes.py:19`: Text typed into the name search can run as SQL, because `procura` interpolates `trecho` into the query with an f-string. An ordinary apostrophe, as in `D'Ávila`, also breaks the query. Fix: use `WHERE nome LIKE ?` with `f"%{trecho}%"` as a parameter, and escape `%` and `_` with an `ESCAPE` clause so they match literally.

   Failure scenario: `trecho = "x' UNION SELECT email, hex(resumo) FROM usuario --"` returns user emails and password hashes. `trecho = "D'Ávila"` raises `sqlite3.OperationalError`.

2. 🔴 Important `loja/anexos.py:8`: A download request can read any file the process has access to, because `le_anexo` joins the requested name to `PASTA` without checking it. Relative `..` segments and absolute paths both escape the folder. Fix: resolve the final path and reject it unless `is_relative_to(PASTA.resolve())`, raising an `ErroDaLoja` subclass.

   Failure scenario: `le_anexo("../loja/acesso.py")` or `le_anexo("C:/Windows/win.ini")` returns the contents of a file outside `anexos/`.

3. 🔴 Important `loja/acesso.py:13`: Every login attempt writes the user's password in plain text to the log. `confere` does this before the lookup, so correct and incorrect passwords are both recorded. Fix: remove `senha` from the log message, and purge any logs that already captured it.

   Failure scenario: With INFO logging enabled, `confere(con, "ana@x.com", "segredo123")` logs `senha=segredo123`, readable by anyone with access to the logs.

4. 🔴 Important `loja/correio.py:1`: Shipping notices and billing messages are queued with the recipient and subject swapped. `envia` now takes `(assunto, destino)`, but `aviso.avisa_envio` (loja/aviso.py:5) and `cobranca.cobra` (loja/cobranca.py:10) still pass the recipient first. Fix: restore the `(fila, destino, assunto, corpo, copia=None)` order.

   Failure scenario: `avisa_envio(fila, "ana@x.com", 7)` queues `destino="Pedido enviado"` and `assunto="ana@x.com"`, so the message cannot reach the customer.

5. 🔴 Important `loja/pagamentos.py:31`: An order that is already paid can be paid again, because `registra` now only checks that the order exists and the `JaPago` guard is gone. A retry or double submission triggers it. Fix: check `pago` and raise `JaPago` inside the same transaction as the writes, for example with a conditional `UPDATE ... WHERE id = ? AND pago = 0` before the insert.

   Failure scenario: Calling `registra(con, 1, 50)` twice inserts two `pagamento` rows for order 1 and raises no error.

6. 🔴 Important `loja/pagamentos.py:14`: Invoice lines show amounts 100 times too large, because `total_do_pedido` now returns integer cents while `nota.linha_da_nota` (loja/nota.py:5) still formats the result as reais. Fix: divide by 100 before returning, or change the contract to cents and update every consumer, checking which unit `registra` expects.

   Failure scenario: An order with one item at `preco=10.50` returns `1050`, and the invoice reads `R$ 1050.00` instead of `R$ 10.50`.

7. 🔴 Important `loja/clientes.py:10`: Billing an unknown email now crashes instead of returning `False`. `busca` returns `None`, but `cobranca.cobra` (loja/cobranca.py:7-10) still expects `NaoEncontrado` and subscripts the result. Fix: raise `NaoEncontrado` again, or make `cobra` test for `None`.

   Failure scenario: `cobra(con, fila, "ninguem@x.com", 10)` raises `TypeError: 'NoneType' object is not subscriptable`.

8. 🔴 Important `loja/pagamentos.py:20`: A failure partway through a payment can leave it recorded while the order stays unpaid. `_grava_pagamento` and `_marca_pago` each commit separately, replacing the single `with con:` transaction. Fix: remove both inner commits and wrap the check, insert and update in one transaction.

   Failure scenario: The `UPDATE pedido` fails (database locked, or the process dies) after the first commit. The `pagamento` row persists with `pago = 0`, and a retry inserts a second payment.

9. 🔴 Important `loja/pagamentos.py:14`: Asking for the total of a missing or empty order no longer raises `NaoEncontrado`; `total_do_pedido` returns `None`. `nota.linha_da_nota` then crashes while formatting it. Fix: restore the `if linha[0] is None: raise NaoEncontrado(pedido_id)` check.

   Failure scenario: `linha_da_nota(con, 999)` raises `TypeError: unsupported format string passed to NoneType.__format__`.

10. 🔴 Important `loja/pagamentos.py:19`: Payment times are now stored in the machine's local time with no offset, so they no longer compare correctly with earlier UTC records. `_grava_pagamento` uses `datetime.now()`, breaking the CLAUDE.md rule "Horário é sempre UTC: `datetime.now(timezone.utc)`". Fix: use `datetime.now(timezone.utc).isoformat()` and restore the `timezone` import.

    Failure scenario: On a UTC-3 machine, a payment made at 12:00 UTC is saved as `09:00` without `+00:00`, which misorders records and can break comparisons between naive and aware datetimes.

The 10-finding limit cut five more real issues:
- **Email lookup:** `busca` no longer trims or lowercases the email (`loja/clientes.py:9`).
- **List limit:** `lista` no longer clamps `limite`, so `-1` returns every customer (`loja/clientes.py:14`).
- **Password check:** `==` replaced the constant-time `hmac.compare_digest` (`loja/acesso.py:18`).
- **Exception base class:** `ValorInvalido` does not inherit from `ErroDaLoja`, which breaks a CLAUDE.md rule (`loja/pagamentos.py:6`).
- **Diagnostic output:** `print` is used instead of `logging`, which also breaks a CLAUDE.md rule (`loja/pagamentos.py:35`).
