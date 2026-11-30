Revisei o ângulo 3 e achei duas quebras na mudança de `precos.subtotal`. O comando para reproduzi-las exigia aprovação e não rodou, então a verificação foi só por leitura do código. Não alterei nenhum arquivo.

ACHADO 3.1 · impeditivo · loja/fatura.py:5
- **Resumo**: `subtotal` agora devolve por padrão a tupla `(valor, quantidade)`, mas `valor_da_fatura`, que ficou fora do diff, ainda a trata como número.
- **Cenário de falha concreto**: `valor_da_fatura([Item("a", 2, 10.0)])` executa `round((20.0, 2), 2)` e levanta `TypeError`. A falha ocorre com qualquer entrada, inclusive lista vazia, que gera `(0.0, 0)`.
- **Como você verificou**: em `main`, `subtotal(itens)` devolvia só a soma. Na branch, `arredonda=True` é o padrão e cai no `return` da linha 140 do diff (`loja/precos.py`), que devolve a tupla. O `git grep` mostra que `fatura.py` chama `subtotal(itens)` sem argumento extra e sem indexar o resultado.

ACHADO 3.2 · impeditivo · loja/relatorio.py:14
- **Resumo**: `resumo` chama `subtotal(..., arredonda=False)[0]`, mas com `arredonda=False` o retorno é um número simples, que não aceita índice.
- **Cenário de falha concreto**: `resumo([Pedido(1, agora, True, [Item("a", 2, 10.0)])])` obtém `20.0` e tenta `20.0[0]`, o que levanta `TypeError`. Qualquer lista com ao menos um pedido pago falha.
- **Como você verificou**: em `loja/precos.py`, `if not arredonda: return valor` devolve só a soma, e a tupla sai apenas no caminho com arredondamento. A docstring de `subtotal` diz o contrário ("Sem arredondar, devolve (valor, quantidade de unidades)"), então a correção precisa alinhar contrato, docstring e chamadores. Os outros dois chamadores, `caixa.py` (`registra_venda`) e `media_dos_pagos`, usam o padrão com `[0]` e são compatíveis com o código atual. Se o contrato for invertido para seguir a docstring, eles precisam mudar junto.

REVISÃO · ângulo 3 · achados: 2 · REQUER MUDANÇAS
