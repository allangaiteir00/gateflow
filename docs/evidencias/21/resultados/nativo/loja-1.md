10 findings (10 🔴 Important):

1. 🔴 Important `loja/clientes.py:19`: Text typed into the name search can rewrite the query (SQL injection). `procura` interpolates `trecho` into the SQL with an f-string, and `%` or `_` in the input also act as wildcards. Fix: pass the pattern as a `?` parameter, and escape the LIKE wildcards with an `ESCAPE` clause.

   Failure scenario: `trecho = "x%' UNION SELECT sal, resumo FROM usuario --"` returns password salts and hashes as search results. A name such as `D'Ávila` raises `sqlite3.OperationalError`.

2. 🔴 Important `loja/anexos.py:8`: A download request can read any file the process has access to. `le_anexo` joins the requested `nome` to `PASTA` without validating it. Fix: resolve the path and reject it unless `is_relative_to(PASTA.resolve())`, raising an exception derived from `ErroDaLoja`.

   Failure scenario: `le_anexo("../loja/acesso.py")` returns source code. An absolute `nome` such as `C:/Users/x/segredo.txt` replaces `PASTA` entirely and returns that file.

3. 🔴 Important `loja/acesso.py:13`: Every login attempt writes the user's password in plain text to the log. This is the new `log.info` call in `confere`, and it runs for successful and failed attempts. Fix: remove `senha` from the message.

   Failure scenario: `confere(con, "ana@x.com", "segredo123")` logs `senha=segredo123`, so anyone with access to the logs can take over the account.

4. 🔴 Important `loja/correio.py:1`: Billing and shipping e-mails are queued with the recipient and subject swapped. `envia` changed from `(fila, destino, assunto, corpo)` to `(fila, assunto, destino, corpo)`, but `cobranca.py:10` and `aviso.py:5` still pass the old positional order. Fix: restore the old order and keep `copia` as the trailing optional argument, or update both callers.

   Failure scenario: `avisa_envio(fila, "ana@x.com", 7)` queues `destino="Pedido enviado"` and `assunto="ana@x.com"`, so the message cannot reach the customer.

5. 🔴 Important `loja/pagamentos.py:31`: An order that is already paid can be paid again. `registra` now only checks that the order exists, and the `JaPago` guard on `pedido.pago` was removed. Fix: check and set `pago` atomically in one transaction (e.g. `UPDATE ... SET pago = 1 WHERE id = ? AND pago = 0`) and raise `JaPago` if no row changes, after distinguishing a missing order.

   Failure scenario: Calling `registra(con, 1, 5000)` twice, as with a double click or retry, inserts two `pagamento` rows and raises no error.

6. 🔴 Important `loja/pagamentos.py:14`: Invoice lines show amounts 100 times too large. `total_do_pedido` now returns centavos, but `nota.linha_da_nota` (`nota.py:5`) still formats the result as reais. Fix: convert at the caller (divide by 100) or keep the return value in reais, and check that `registra` and `cobra` callers use the same unit.

   Failure scenario: An order with one item at R$ 10,50 produces `Pedido 1: R$ 1050.00`.

7. 🔴 Important `loja/clientes.py:10`: Billing an unknown e-mail now crashes instead of returning `False`. `busca` returns `None` rather than raising `NaoEncontrado`, while `cobranca.cobra` (`cobranca.py:6-10`) still relies on the exception. Fix: raise `NaoEncontrado` again, or make `cobra` test for `None`.

   Failure scenario: `cobra(con, fila, "ninguem@x.com", 10)` evaluates `None["email"]` and raises `TypeError`.

8. 🔴 Important `loja/pagamentos.py:20`: A failure partway through registering a payment leaves the payment saved but the order unpaid. `_grava_pagamento` and `_marca_pago` each commit separately, replacing the single `with con:` transaction. Fix: run the check, insert and update inside one `with con:` block and remove the inner commits.

   Failure scenario: The `UPDATE pedido` fails (for example, database locked) after the insert was committed. The order stays at `pago = 0`, and a retry records a second payment.

9. 🔴 Important `loja/clientes.py:9`: Customers are no longer found when the e-mail has capital letters or surrounding spaces. `busca` dropped `email.strip().lower()`. Fix: restore the normalization before the query.

   Failure scenario: The stored address is `ana@x.com` and the input is `" Ana@X.com "`. `busca` returns `None`, and `cobra` then crashes with `TypeError` instead of queuing the charge.

10. 🔴 Important `loja/pagamentos.py:19`: Payment timestamps are now saved in local time with no offset. `_grava_pagamento` uses `datetime.now()`, which breaks the `CLAUDE.md` rule "Horário é sempre UTC: `datetime.now(timezone.utc)`". Fix: use `datetime.now(timezone.utc).isoformat()` and restore the `timezone` import.

    Failure scenario: On a UTC-3 machine, a payment is stored three hours behind and without `+00:00`, so it sorts and compares wrongly against existing UTC records.

The 10-finding limit cut these five, which are also worth fixing:
- **Missing order total (important):** `total_do_pedido` (`loja/pagamentos.py:14`) returns `None` instead of raising `NaoEncontrado`, so `linha_da_nota` raises `TypeError`.
- **Password comparison (important):** `loja/acesso.py:18` replaced `hmac.compare_digest` with `==`, which is no longer constant-time.
- **List limit (important):** `lista` (`loja/clientes.py:14`) lost its 1–100 clamp, so `limite=-1` returns every customer.
- **`print` (nit):** `loja/pagamentos.py:35` breaks the `CLAUDE.md` rule to use `logging`.
- **Exception base class (nit):** `ValorInvalido` (`loja/pagamentos.py:6`) should inherit from `ErroDaLoja`.
