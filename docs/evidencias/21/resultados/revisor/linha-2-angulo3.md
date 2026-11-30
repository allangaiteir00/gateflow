Revisei só o ângulo 3 (rastreamento cross-file): a mudança em `precos.subtotal` quebra dois dos quatro chamadores. A execução com `python` exigia aprovação e não rodou, então a verificação foi por leitura do código e busca com `Grep`. Os outros dois chamadores, `caixa.py:76` e `relatorio.py:37`, usam `[0]` sobre o retorno padrão (tupla) e são compatíveis.

ACHADO 3.1 · impeditivo · loja/fatura.py:5
- **Resumo** do problema em uma frase: `subtotal(itens)` passou a devolver por padrão a tupla `(valor, unidades)`, mas `valor_da_fatura`, que não está no diff, ainda a trata como número em `round(precos.subtotal(itens), 2)`.
- **Cenário de falha concreto**: qualquer chamada, como `valor_da_fatura([Item("a", 2, 10.0)])` ou mesmo com lista vazia, levanta `TypeError` porque `tuple` não implementa `__round__`.
- **Como você verificou**: em `main`, `subtotal` devolvia só a soma. No código novo, `precos.py:7` tem `arredonda=True` como padrão e o retorno desse caminho é uma tupla. `fatura.py:5` não passa o argumento nem indexa o resultado.

ACHADO 3.2 · impeditivo · loja/relatorio.py:14
- **Resumo** do problema em uma frase: `resumo` indexa com `[0]` o retorno de `subtotal(..., arredonda=False)`, que é um número, porque o código de `subtotal` faz o contrário da própria docstring (`precos.py:8`: "Sem arredondar, devolve (valor, quantidade de unidades)").
- **Cenário de falha concreto**: `resumo` com pelo menos um pedido pago levanta `TypeError` (`float`, ou `int` se não houver itens, não é indexável).
- **Como você verificou**: em `precos.py`, o ramo `if not arredonda: return valor` devolve o escalar, e a tupla só sai no caminho arredondado. `relatorio.py:14` é o único chamador com `arredonda=False`. A correção precisa alinhar a assinatura, a docstring e os quatro chamadores, incluindo o do achado 3.1.

ACHADO 3.3 · sugestão · loja/caixa.py:34
- **Resumo** do problema em uma frase: `sem_cancelados` depende de um atributo `cancelado` que `Pedido` (`loja/modelos.py`) não declara, e o `getattr(..., False)` esconde essa ausência.
- **Cenário de falha concreto**: para pedidos criados pelo construtor de `Pedido`, nada é removido, e não há como informar o cancelamento por ele (`Pedido(..., cancelado=True)` dá `TypeError`).
- **Como você verificou**: li o dataclass, que só tem `id`, `criado`, `pago` e `itens`. A busca por `cancelado` só encontra ocorrências em `caixa.py`. O atributo ainda poderia ser atribuído dinamicamente, mas nada no repositório faz isso, por isso é só sugestão.

REVISÃO · ângulo 3 · achados: 3 · REQUER MUDANÇAS
