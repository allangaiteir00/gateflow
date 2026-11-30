I ran the four review angles over `main...feat/12-pedidos` without a separate verification pass, as requested. The findings come from reading the code; I didn't run any of it. I found no CLAUDE.md files in the repository, so there are no conventions findings.

25 findings (25 🔴 Important):

1. 🔴 Important `loja/fatura.py:5`: Calculating any invoice now crashes. `subtotal` in `loja/precos.py` (line 12) returns a `(value, units)` tuple by default, but the unchanged `valor_da_fatura` still passes the result to `round`. Fix: restore the scalar return for existing callers, or update this caller and keep every `subtotal` caller consistent.

   Failure scenario: valor_da_fatura([Item('a', 1, 10.0)]) -> round((10.0, 1), 2) -> TypeError.

2. 🔴 Important `loja/precos.py:11`: The order summary crashes when there is a paid order. `subtotal(arredonda=False)` returns a bare number, although its docstring promises `(value, units)`, and `resumo` (`loja/relatorio.py` line 14) indexes it with `[0]`. The return shapes of the two branches appear swapped. Fix: make the return shape match the docstring and update all callers to it.

   Failure scenario: resumo([Pedido(1, now, pago=True, itens=[Item('a', 1, 10.0)])]) -> 10.0[0] -> TypeError: 'float' object is not subscriptable.

3. 🔴 Important `loja/estoque.py:15`: A failed reservation still removes stock, despite the all-or-nothing promise. `reserva` subtracts each item as it checks it, so a later shortage raises after earlier items were already deducted. Fix: check all quantities, summed per sku, before changing `saldo`.

   Failure scenario: saldo={'a':5,'b':0}, items a x2 and b x1 -> SemEstoque('b'), but saldo['a'] is left at 3.

4. 🔴 Important `loja/caixa.py:76`: The daily sales book keeps only the last sale. `registra_venda` opens the file with mode `"w"`, which truncates it on every call. Fix: open it with mode `"a"`.

   Failure scenario: Registering order 1 and then order 2 in the same file leaves only the line for order 2.

5. 🔴 Important `loja/precos.py:19`: A record-only coupon with 0% gives a 10% discount. In `percentual_do_cupom`, `cupom.get("percentual") or 10` treats 0 as missing. Fix: use `cupom.get("percentual", 10)`, and handle an explicit None separately if it can occur.

   Failure scenario: percentual_do_cupom({'percentual': 0}) returns 10 instead of 0.

6. 🔴 Important `loja/precos.py:33`: Installments often don't add up to the total. `parcelas` repeats one rounded value `n` times, losing or adding cents. Fix: split in integer cents or Decimal and distribute the remainder across the installments.

   Failure scenario: parcelas(100, 3) -> [33.33, 33.33, 33.33], which sums to 99.99.

7. 🔴 Important `loja/precos.py:24`: An order of exactly 200.00 is charged shipping. `frete` uses `>` although free shipping applies from `FRETE_GRATIS_A_PARTIR` onward. Fix: use `>=`.

   Failure scenario: frete(200.0) returns 25.0 instead of 0.0.

8. 🔴 Important `loja/precos.py:42`: Invalid quantity text is silently accepted as zero. `le_quantidade` catches every exception and returns 0, although its docstring says invalid text is an error. Fix: remove the try/except, or re-raise as ValueError.

   Failure scenario: le_quantidade('abc') or le_quantidade('2.5') returns 0 instead of raising.

9. 🔴 Important `loja/relatorio.py:8`: The overdue report is always empty. `atrasados` compares `timedelta.seconds`, which excludes days and never exceeds 86399, with 86400. Fix: compare `agora - p.criado > timedelta(hours=24)`.

   Failure scenario: An unpaid order created 3 days ago has .seconds below 86400 and is not listed.

10. 🔴 Important `loja/relatorio.py:15`: The summary reports zero paid orders even when some exist. In `resumo`, the `pagos` generator is consumed by the total before it is counted. This shows once the `[0]` crash on line 14 is fixed. Fix: build `pagos` as a list.

    Failure scenario: With two paid orders, sum() exhausts the generator and len(list(pagos)) is 0.

11. 🔴 Important `loja/relatorio.py:21`: The "largest values" list is wrong for numbers of different magnitudes. `maiores` sorts with `key=str`, so the order is lexicographic. Fix: remove `key=str`.

    Failure scenario: maiores([9, 100, 25], 2) returns [9, 25] instead of [100, 25].

12. 🔴 Important `loja/relatorio.py:26`: Page 1 skips the first page of orders. `pagina` computes `numero * tamanho` although pages start at 1. Fix: use `(numero - 1) * tamanho` and reject `numero < 1`.

    Failure scenario: With 30 orders, pagina(pedidos, 1) returns orders 21-30, and orders 1-20 are not returned for page 1.

13. 🔴 Important `loja/relatorio.py:32`: Every discount band applies the last band's rate. The lambdas in `descontos_por_faixa` capture `taxa` late. Fix: bind it per function with `lambda valor, taxa=taxa: ...` or use a factory function.

    Failure scenario: descontos_por_faixa({'a':0.1,'b':0.5})['a'](100) returns 50 instead of 90.

14. 🔴 Important `loja/relatorio.py:40`: The average of paid orders loses its fractional part. `media_dos_pagos` uses floor division `//`. Fix: use `/` and round to cents if needed.

    Failure scenario: Paid orders of 10.00 and 11.00 give 10.0 instead of 10.5.

15. 🔴 Important `loja/caixa.py:13`: Quotes can return the wrong price. `cotacao` caches by `sku` only, ignoring `tabela` and `base`, so the first result is reused after either changes. Fix: key the cache by `(sku, base, tabela)` or drop the cache.

    Failure scenario: cotacao('a', 100, 'varejo') then cotacao('a', 100, 'atacado') returns 100.0 instead of 80.0.

16. 🔴 Important `loja/caixa.py:20`: Removing out-of-stock skus crashes. `limpa_zerados` deletes keys while iterating over the same dict. Fix: iterate over `list(saldo)`.

    Failure scenario: limpa_zerados({'a':0,'b':1}) -> RuntimeError: dictionary changed size during iteration.

17. 🔴 Important `loja/caixa.py:35`: Some cancelled orders survive the cleanup. `sem_cancelados` removes items from the list it is iterating, which skips the next element. Fix: use `pedidos[:] = [p for p in pedidos if not getattr(p, 'cancelado', False)]`.

    Failure scenario: With two consecutive cancelled orders, the second remains in the list.

18. 🔴 Important `loja/caixa.py:39`: Receipts show the wrong issue time. The default `emitido=datetime.now()` in `recibo` is evaluated once, when the module is imported. Fix: default to None and call `datetime.now()` inside the function.

    Failure scenario: A receipt issued hours after process start carries the import timestamp.

19. 🔴 Important `loja/caixa.py:46`: Fully paid orders can show as unpaid. `quitado` compares a sum of floats to the total with `==`. Fix: compare in integer cents or Decimal.

    Failure scenario: quitado([0.1, 0.2], 0.3) returns False.

20. 🔴 Important `loja/caixa.py:58`: Listing unique customers always crashes for a non-empty list. `Cliente` defines `__eq__` without `__hash__`, so its instances are unhashable and `set(clientes)` fails. Fix: add `__hash__` based on `documento`.

    Failure scenario: clientes_unicos([Cliente('1')]) -> TypeError: unhashable type: 'Cliente'.

21. 🔴 Important `loja/caixa.py:64`: Applying a surcharge changes the original configuration. `com_acrescimo` makes only a shallow copy, so the nested `tabelas` dict is shared. Fix: also copy `nova['tabelas']`, or use `copy.deepcopy`.

    Failure scenario: com_acrescimo(cfg, 'varejo', 1.2) also sets cfg['tabelas']['varejo'] to 1.2.

22. 🔴 Important `loja/caixa.py:70`: A delivery with missing entries is confirmed as complete. `confere_entrega` uses `zip`, which stops at the shorter list. Fix: check that the lengths match, or use `zip(..., strict=True)` and handle its ValueError.

    Failure scenario: Two items ordered and entregues=[first quantity], or [], returns True.

23. 🔴 Important `loja/estoque.py:7`: Availability is overstated when a sku appears on more than one line. `disponivel` checks each line against the full balance instead of the combined quantity. Fix: sum quantities per sku before comparing.

    Failure scenario: saldo={'a':3} with two lines of a x2 returns True, but 4 units are needed.

24. 🔴 Important `loja/estoque.py:19`: Movement history leaks between calls and skus. `historico` uses a mutable default list for `registro`. Fix: default to None and create a new list inside the function.

    Failure scenario: historico('a', 1) then historico('b', 2) returns both movements instead of only b's.

25. 🔴 Important `loja/caixa.py:28`: Postal codes with trailing characters are accepted. `cep_valido` uses `CEP.match`, which anchors only at the start. Fix: use `CEP.fullmatch`.

    Failure scenario: cep_valido('12345-6789') or cep_valido('12345-678abc') returns True.
