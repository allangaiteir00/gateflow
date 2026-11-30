The 10-finding limit cut more real defects than it kept room for. All the ones listed are `important`. No CLAUDE.md applies, and nothing was run or verified, as the review recipe specifies.

10 findings (10 🔴 Important):

1. 🔴 Important `loja/fatura.py:5`: Calculating an invoice now always crashes. `subtotal` returns a `(value, units)` tuple by default, but the unchanged `valor_da_fatura` still passes the result to `round()`. Fix: keep `subtotal` returning a number, or update this caller to use `[0]`.

   Failure scenario: valor_da_fatura([Item('a', 1, 10.0)]) calls round((10.0, 1), 2) and raises TypeError.

2. 🔴 Important `loja/relatorio.py:14`: The paid-orders summary crashes when there is a paid order. `resumo` indexes `[0]` on `subtotal(..., arredonda=False)`, which returns a bare number (precos.py:10-12), although the docstring says the unrounded form returns the tuple. Fix: make the return shapes match the intended contract and align this caller, `fatura.py`, `registra_venda` and `media_dos_pagos`.

   Failure scenario: resumo([paid order with one item]) evaluates 10.0[0] and raises TypeError: 'float' object is not subscriptable.

3. 🔴 Important `loja/caixa.py:76`: The daily sales book keeps only the last sale. `registra_venda` opens the file with mode "w", which truncates it on every call. Fix: open it with mode "a".

   Failure scenario: Register order 1 and then order 2 to the same path: the file contains only order 2's line, so order 1 is lost.

4. 🔴 Important `loja/estoque.py:15`: A failed reservation still removes stock, despite the all-or-nothing promise. `reserva` decrements each item while checking, so a later shortage leaves earlier decrements in place. `disponivel` (line 7) also checks repeated SKU lines separately and can approve an order that cannot be filled. Fix: sum quantities per SKU, validate all of them, then decrement.

   Failure scenario: saldo={'a':5,'b':0} with items a x2 and b x1 raises SemEstoque('b') but leaves a=3. With saldo={'a':5} and two lines of a x3, disponivel returns True and reserva fails after taking 3.

5. 🔴 Important `loja/relatorio.py:8`: No order is ever reported as overdue. `atrasados` compares `timedelta.seconds`, which is always below 86400 because whole days are held separately. Fix: compare `agora - p.criado > timedelta(hours=24)`.

   Failure scenario: An unpaid order created 3 days ago has .seconds between 0 and 86399, so atrasados returns [].

6. 🔴 Important `loja/relatorio.py:15`: The summary always counts zero paid orders. `pagos` is a generator that `sum` on line 14 has already consumed when `len(list(pagos))` runs. Fix: build `pagos` as a list.

   Failure scenario: Once the line 14 crash is fixed, two paid orders give the correct total but quantidade == 0.

7. 🔴 Important `loja/relatorio.py:26`: Page 1 skips the first page of orders. `pagina` documents 1-based numbering but computes `inicio = numero * tamanho`. Fix: use `(numero - 1) * tamanho` and reject `numero < 1`.

   Failure scenario: With 25 orders, pagina(pedidos, 1) returns orders 21-25, and orders 1-20 are not returned for any valid page number.

8. 🔴 Important `loja/caixa.py:20`: Cleaning up zero stock crashes, and removing cancelled orders leaves some behind. Both `limpa_zerados` and `sem_cancelados` (line 33) modify the collection they are iterating. Fix: iterate over a copy such as `list(saldo)`, or use `pedidos[:] = [...]` to filter in place.

   Failure scenario: limpa_zerados({'a':0,'b':1}) raises RuntimeError: dictionary changed size during iteration. sem_cancelados([cancelled1, cancelled2]) returns [cancelled2].

9. 🔴 Important `loja/precos.py:35`: Installments often do not add up to the total, so the customer is under- or overcharged by cents. `parcelas` repeats one rounded value `n` times. Fix: split in integer cents or Decimal and distribute the remainder across the installments.

   Failure scenario: parcelas(100, 3) returns [33.33, 33.33, 33.33], which sums to 99.99.

10. 🔴 Important `loja/precos.py:19`: A record-only coupon with 0 percent gives a 10% discount. `percentual_do_cupom` uses `cupom.get("percentual") or 10`, which treats 0 as missing. Fix: use `cupom.get("percentual", 10)`, and decide separately how an explicit None should be handled.

    Failure scenario: percentual_do_cupom({'percentual': 0}) returns 10 instead of 0.

Cut by the limit, also worth fixing before merge:
- **`loja/caixa.py`:**
  - `cotacao` caches by SKU only, ignoring the price table and base price.
  - `clientes_unicos` raises `TypeError` because `Cliente` defines `__eq__` without `__hash__`.
  - `com_acrescimo` changes the original configuration through a shallow copy.
  - `confere_entrega` accepts missing items because `zip` truncates.
  - `quitado` compares floats for exact equality.
  - `cep_valido` accepts trailing characters.
  - `recibo` freezes the issue time at import.
- **`loja/estoque.py`:** `historico` shares its default list between calls.
- **`loja/precos.py`:**
  - `frete` charges shipping at exactly 200.
  - `le_quantidade` returns 0 for invalid text.
- **`loja/relatorio.py`:**
  - `maiores` sorts values as strings.
  - `descontos_por_faixa` applies the last rate to every band.
  - `media_dos_pagos` uses floor division.
