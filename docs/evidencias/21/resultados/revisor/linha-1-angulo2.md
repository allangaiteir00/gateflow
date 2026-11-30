Revisei o ângulo 2. A única remoção do diff é o corpo antigo de `subtotal` (as outras mudanças são código novo). O contrato antigo, de devolver um número, não vale mais no código novo. Não consegui executar Python (comando negado por falta de aprovação), então a verificação foi por leitura do código, `git show main:loja/precos.py` e busca dos chamadores.

ACHADO 2.1 · impeditivo · loja/fatura.py:5
- **Resumo:** `subtotal(itens)` passou a devolver por padrão a tupla `(valor, unidades)`, mas `valor_da_fatura`, que o diff não alterou, ainda espera um número.
- **Cenário de falha concreto:** qualquer chamada de `valor_da_fatura(itens)`, inclusive com lista vazia, executa `round((valor, unidades), 2)` e levanta `TypeError`, porque tupla não define `__round__`.
- **Como você verificou:** em `main`, `subtotal` era `return sum(...)`. No código novo, com `arredonda=True` (o padrão), a linha 140 de `loja/precos.py` devolve uma tupla. O `Grep` mostra que `fatura.py:5` chama sem argumentos extras e não extrai `[0]`, ao contrário de `caixa.py:76` e `relatorio.py:37`.

ACHADO 2.2 · impeditivo · loja/relatorio.py:14
- **Resumo:** `resumo` indexa `[0]` no retorno de `subtotal(..., arredonda=False)`, que é um número e não uma tupla. A docstring de `subtotal` (`loja/precos.py:136`) descreve o contrário do que o código faz.
- **Cenário de falha concreto:** `resumo([pedido])`, com `pedido.pago=True` e um item de 2 × 10.0, faz `20.0[0]` e levanta `TypeError: 'float' object is not subscriptable`. Com itens vazios, `0[0]` também levanta `TypeError`.
- **Como você verificou:** em `loja/precos.py:137-139`, `if not arredonda: return valor` devolve o escalar. A docstring promete "Sem arredondar, devolve (valor, quantidade de unidades)", mas a tupla só sai no caminho arredondado (linha 140). Corrigir apenas a chamada deixaria a docstring errada, então o contrato precisa ser definido nos dois lugares.

REVISÃO · ângulo 2 · achados: 2 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
