Revisei só o comportamento removido. A única mudança em código que já existia está em `loja/precos.py`: o `subtotal` antigo foi substituído. Os outros três arquivos são novos e não removem nada.

ACHADO 2.1 · impeditivo · loja/precos.py:140
- **Resumo**: `subtotal(itens)` devolvia um número e agora, por padrão, devolve a tupla `(valor, unidades)`, mas `loja/fatura.py:5`, que o diff não altera, ainda espera um número.
- **Cenário de falha concreto**: qualquer chamada a `valor_da_fatura(itens)`, mesmo com lista vazia, executa `round((valor, unidades), 2)` e levanta `TypeError`. O contrato novo também está invertido em relação à docstring (linha 136): ela promete a tupla "sem arredondar", mas `arredonda=False` devolve só o número (linhas 138-139) e o caminho padrão devolve a tupla. Por isso `loja/relatorio.py:14`, que faz `subtotal(..., arredonda=False)[0]`, indexa um número e também quebra quando há pedido pago. Uma correção possível é `subtotal` voltar a devolver sempre um número, com a quantidade de unidades em outra função, ajustando os `[0]` em `caixa.py:82` e `relatorio.py:14` e `:37`.
- **Como você verificou**: comparei com `git show main:loja/precos.py`, onde o retorno é apenas a soma. Procurei `subtotal|precos` no repositório e li `fatura.py`, que chama `subtotal(itens)` sem argumento extra e passa o resultado direto a `round`. A verificação foi só por leitura: o comando Python para reproduzir o erro exigia aprovação e não foi executado.

REVISÃO · ângulo 2 · achados: 1 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
