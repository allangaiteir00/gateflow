10 findings (10 🔴 Important):

1. 🔴 Important `loja/fatura.py:5`: Every invoice calculation now crashes. `subtotal` returns a `(value, units)` tuple by default (loja/precos.py:12), but `valor_da_fatura` still passes the result to `round()`. Fix: make the default call return a number again, or take `[0]` here and keep all callers consistent.

   Failure scenario: valor_da_fatura([Item('a', 1, 10.0)]) raises TypeError because a tuple cannot be rounded. This also happens with an empty item list.

2. 🔴 Important `loja/relatorio.py:14`: The paid-orders summary crashes whenever there is a paid order. `resumo` indexes `[0]` on `subtotal(..., arredonda=False)`, which returns a plain number; the `subtotal` docstring says the opposite of the code (loja/precos.py:10-12). A second bug on lines 13-15 makes `quantidade` always 0 because `sum` consumes the `pagos` generator. Fix: settle the `subtotal` return contract, and make `pagos` a list.

   Failure scenario: resumo([paid order with one item]) raises TypeError: 'float' object is not subscriptable. After fixing only that, it still returns quantidade 0.

3. 🔴 Important `loja/caixa.py:75`: The day's sales ledger keeps only the last sale. `registra_venda` opens the file with mode "w", which truncates it on every call, although it should append. Fix: open with mode "a".

   Failure scenario: Register order 1 and then order 2 in the same file: only order 2's line remains, so order 1's record is lost.

4. 🔴 Important `loja/estoque.py:15`: A failed reservation still removes stock, despite the all-or-nothing promise. `reserva` subtracts each item while checking, so a later shortage leaves earlier items deducted. `disponivel` (line 7) has a related but separate flaw: it checks repeated SKU lines one at a time. Fix: total the quantities per SKU and validate all of them before subtracting any; use the same totals in `disponivel`.

   Failure scenario: saldo {'a': 5, 'b': 0} with items a x2 and b x1 raises SemEstoque('b') but leaves a at 3. With {'a': 5} and two lines of a x3, disponivel returns True and reserva then fails.

5. 🔴 Important `loja/relatorio.py:8`: The overdue report is always empty. `atrasados` compares `timedelta.seconds`, which excludes whole days and never exceeds 86399, with 86400. Fix: compare `agora - p.criado > timedelta(hours=24)`.

   Failure scenario: An unpaid order created 3 days ago has .seconds below 86400, so it is not listed.

6. 🔴 Important `loja/caixa.py:20`: Removing zero-stock SKUs crashes because `limpa_zerados` deletes from the dict while iterating over it. The same mistake in `sem_cancelados` (lines 33-35) silently skips orders when removing from the list. Fix: iterate over a copy (`list(saldo)`, `pedidos[:]`) or rebuild the collection in place.

   Failure scenario: limpa_zerados({'a': 0, 'b': 1}) raises RuntimeError: dictionary changed size during iteration. sem_cancelados with two consecutive cancelled orders leaves the second in the list.

7. 🔴 Important `loja/caixa.py:58`: Deduplicating customers always crashes for a non-empty list. `Cliente` defines `__eq__` without `__hash__`, so its instances cannot go into the `set` used by `clientes_unicos`. Fix: add `__hash__` based on `documento`.

   Failure scenario: clientes_unicos([Cliente('1')]) raises TypeError: unhashable type: 'Cliente'.

8. 🔴 Important `loja/caixa.py:64`: Creating an adjusted configuration also changes the original. `com_acrescimo` makes only a shallow copy with `dict(config)`, so the nested `tabelas` dict is shared. Fix: copy `tabelas` too, or use `copy.deepcopy`.

   Failure scenario: config = {'tabelas': {'varejo': 1.0}}; after com_acrescimo(config, 'varejo', 1.2), config['tabelas']['varejo'] is also 1.2.

9. 🔴 Important `loja/caixa.py:13`: Price quotes can come back with the wrong value. `cotacao` caches only by `sku`, so later calls with a different `base` or `tabela` get the first result. Fix: key the cache by `(sku, base, tabela)`, or drop the cache.

   Failure scenario: cotacao('a', 100) returns 100.0, then cotacao('a', 100, 'atacado') returns 100.0 instead of 80.0. A changed base price is also ignored.

10. 🔴 Important `loja/precos.py:33`: Installments can add up to more or less than the order total. `parcelas` repeats the same rounded value `n` times and never distributes the remainder. Fix: split in integer cents (or `Decimal`) and spread the leftover cents across the installments.

    Failure scenario: parcelas(100, 3) returns [33.33, 33.33, 33.33], which sums to 99.99. parcelas(200, 3) sums to 200.01.
