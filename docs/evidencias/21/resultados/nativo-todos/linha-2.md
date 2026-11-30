25 findings (25 🔴 Important):

1. 🔴 Important `loja/fatura.py:5`: Every invoice calculation now crashes. `subtotal` returns a `(value, units)` tuple by default, and this unchanged caller passes it to `round`. Fix: use `precos.subtotal(itens)[0]`, or restore the numeric return and expose the unit count separately.

   Failure scenario: valor_da_fatura([Item('a',1,10.0)]) -> round((10.0, 1), 2) raises TypeError.

2. 🔴 Important `loja/relatorio.py:14`: The sales summary crashes when any order is paid. `resumo` indexes `[0]` on `subtotal(..., arredonda=False)`, which returns a bare number, although the docstring at precos.py:8 says this mode returns the tuple. Fix: make `subtotal`'s return shape, docstring and callers agree.

   Failure scenario: resumo([paid order]) -> TypeError: 'float' object is not subscriptable.

3. 🔴 Important `loja/relatorio.py:15`: The summary always reports zero paid orders. The `pagos` generator is already consumed by the total on line 14. Fix: build `pagos` as a list.

   Failure scenario: Two paid orders, with line 14 fixed: quantidade == 0 instead of 2.

4. 🔴 Important `loja/estoque.py:15`: A failed reservation still removes stock, despite the all-or-nothing contract. `reserva` subtracts each item before checking the later ones. Fix: validate all quantities, summed per SKU, before changing `saldo`.

   Failure scenario: saldo {a:5,b:0}, items a=2 and b=1: raises SemEstoque('b') but a is left at 3.

5. 🔴 Important `loja/estoque.py:7`: Stock is reported as sufficient when it is not, if an order repeats a SKU. `disponivel` checks each line on its own. Fix: sum quantities per SKU before comparing.

   Failure scenario: saldo {a:3}, two lines of a with quantity 2: returns True, then reserva fails partway.

6. 🔴 Important `loja/estoque.py:19`: Movement history leaks between calls and SKUs. `historico` uses a mutable default list. Fix: default to None and create a new list inside.

   Failure scenario: historico('a',1) then historico('b',2) returns [('a',1),('b',2)].

7. 🔴 Important `loja/caixa.py:13`: Quotes come back with the wrong price after the first call for a SKU. The `cotacao` cache is keyed only by `sku`, ignoring `base` and `tabela`. Fix: key on (sku, base, tabela) or drop the cache.

   Failure scenario: cotacao('a',100) then cotacao('a',100,'atacado') returns 100.0 instead of 80.0; a changed base price is also ignored.

8. 🔴 Important `loja/caixa.py:20`: Removing out-of-stock SKUs crashes. `limpa_zerados` deletes from the dict while iterating over it. Fix: iterate over `list(saldo)`.

   Failure scenario: limpa_zerados({'a':0,'b':1}) raises RuntimeError: dictionary changed size during iteration.

9. 🔴 Important `loja/caixa.py:33`: Some cancelled orders survive the cleanup. `sem_cancelados` removes from the list it is iterating, so the next element is skipped. Fix: assign `pedidos[:]` to a filtered list.

   Failure scenario: Two consecutive cancelled orders: the second remains.

10. 🔴 Important `loja/caixa.py:39`: Receipts show the wrong issue time. The `datetime.now()` default in `recibo` is evaluated once, at import. Fix: default to None and call `now()` inside.

    Failure scenario: Receipts issued hours apart carry the same module-load timestamp.

11. 🔴 Important `loja/caixa.py:46`: Fully paid orders can be reported as unpaid. `quitado` compares float sums with `==`. Fix: compare in integer cents or with Decimal.

    Failure scenario: quitado([0.1,0.2],0.3) returns False.

12. 🔴 Important `loja/caixa.py:53`: Listing unique customers always crashes for a non-empty list. `Cliente` defines `__eq__` without `__hash__`, so `set()` at line 58 cannot hash it. Fix: add `__hash__` based on `documento`.

    Failure scenario: clientes_unicos([Cliente('1')]) raises TypeError: unhashable type.

13. 🔴 Important `loja/caixa.py:63`: `com_acrescimo` changes the original configuration, contrary to its docstring. `dict(config)` is shallow, so `tabelas` is shared. Fix: copy the nested dict too, or use `deepcopy`.

    Failure scenario: com_acrescimo(cfg,'varejo',1.5) also sets cfg['tabelas']['varejo'] to 1.5.

14. 🔴 Important `loja/caixa.py:70`: Incomplete deliveries are accepted. `confere_entrega` uses `zip`, which silently drops unmatched entries. Fix: require equal lengths first.

    Failure scenario: Two items and delivered [q1] only, or [], returns True.

15. 🔴 Important `loja/caixa.py:75`: The daily sales book keeps only the last sale. `registra_venda` opens the file in "w" mode, which truncates it. Fix: open with "a".

    Failure scenario: Registering orders 1 and 2 leaves only the line for order 2.

16. 🔴 Important `loja/caixa.py:28`: Postal codes with trailing garbage are accepted. `cep_valido` uses `match`, which anchors only the start. Fix: use `fullmatch`.

    Failure scenario: cep_valido('12345-6789abc') returns True.

17. 🔴 Important `loja/precos.py:19`: A record-only 0% coupon gives a 10% discount. `or 10` treats 0 as missing. Fix: use `cupom.get("percentual", 10)`, handling an explicit None if needed.

    Failure scenario: percentual_do_cupom({'percentual':0}) returns 10.

18. 🔴 Important `loja/precos.py:24`: Orders exactly at the free-shipping threshold are charged shipping. `frete` uses `>` although the contract says "a partir de". Fix: use `>=`.

    Failure scenario: frete(200.0) returns 25.0 instead of 0.0.

19. 🔴 Important `loja/precos.py:33`: Installments do not add up to the total. `parcelas` repeats one rounded value `n` times. Fix: split in integer cents and distribute the remainder.

    Failure scenario: parcelas(100,3) returns [33.33]*3, which sums to 99.99.

20. 🔴 Important `loja/precos.py:41`: Invalid quantity text is silently read as zero, although it should be an error. `le_quantidade` catches every exception and returns 0. Fix: remove the try/except or re-raise a ValueError.

    Failure scenario: le_quantidade('abc') returns 0.

21. 🔴 Important `loja/relatorio.py:8`: Overdue orders are never detected correctly. `timedelta.seconds` excludes days and is always below 86400. Fix: compare `agora - p.criado > timedelta(hours=24)`.

    Failure scenario: An unpaid order created 3 days ago is not returned; the result is always empty.

22. 🔴 Important `loja/relatorio.py:21`: The largest values are ranked wrongly because `maiores` sorts them as strings. Fix: remove `key=str`.

    Failure scenario: maiores([9,10,100],2) returns [9,100] instead of [100,10].

23. 🔴 Important `loja/relatorio.py:26`: Page 1 skips the first page of results. `pagina` is documented as 1-based but computes a 0-based offset. Fix: use `(numero - 1) * tamanho` and reject `numero < 1`.

    Failure scenario: 25 orders, pagina(p,1) returns items 21-25 instead of 1-20.

24. 🔴 Important `loja/relatorio.py:32`: Every discount band applies the last band's rate. The lambdas in `descontos_por_faixa` bind `taxa` late. Fix: use `lambda valor, taxa=taxa: ...`.

    Failure scenario: {'a':0.1,'b':0.5}: result['a'](100) returns 50 instead of 90.

25. 🔴 Important `loja/relatorio.py:40`: The average paid order value loses its fractional part. `media_dos_pagos` uses floor division. Fix: use `/`, then round to cents if needed.

    Failure scenario: Paid orders of 10.0 and 11.0 give 10.0 instead of 10.5.
