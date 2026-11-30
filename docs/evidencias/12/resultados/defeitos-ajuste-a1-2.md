Não consegui executar os experimentos: o shell recusou os comandos (o último por exigir aprovação). As verificações abaixo são estáticas: leitura do código, comparação com as docstrings e `grep` dos chamadores. Os resultados descritos são deduzidos, não observados.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo**: os retornos de `subtotal` estão invertidos: o padrão devolve tupla e `arredonda=False` devolve escalar, ao contrário da docstring.
- **Cenário de falha concreto**: `relatorio.resumo` com um pedido pago faz `[0]` sobre um número, e `fatura.valor_da_fatura` faz `round(tupla)`. Ambos dão `TypeError`.
- **Como você verificou**: li as linhas 7-12 e os chamadores achados por `grep`. Ao corrigir, ajustar também os `[0]` em `caixa.py:76` e `relatorio.py:37`.

ACHADO 1.2 · impeditivo · loja/relatorio.py:15
- **Resumo**: `resumo` reutiliza o gerador `pagos`, já consumido pelo `sum`.
- **Cenário de falha concreto**: depois de corrigido o 1.1, há pedidos pagos e `quantidade` continua 0.
- **Como você verificou**: a linha 13 cria um gerador, consumido na 14 e relido na 15.

ACHADO 1.3 · impeditivo · loja/relatorio.py:8
- **Resumo**: `atrasados` usa `.seconds`, que ignora os dias e nunca passa de 86399.
- **Cenário de falha concreto**: um pedido não pago há 3 dias não é listado; a função sempre devolve lista vazia.
- **Como você verificou**: pela semântica de `timedelta.seconds`; o correto é comparar com `timedelta(hours=24)`.

ACHADO 1.4 · impeditivo · loja/relatorio.py:21
- **Resumo**: `maiores` ordena por `str`.
- **Cenário de falha concreto**: `[9, 10, 100]` resulta em `[9, 100, 10]`.
- **Como você verificou**: ordem lexicográfica contra a docstring "do maior para o menor".

ACHADO 1.5 · impeditivo · loja/relatorio.py:26
- **Resumo**: `pagina` trata a numeração como iniciada em 0.
- **Cenário de falha concreto**: a página 1 começa no índice 20 e os 20 primeiros pedidos nunca aparecem nela.
- **Como você verificou**: `inicio = numero * tamanho` contra "a primeira é a 1".

ACHADO 1.6 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência (late binding).
- **Cenário de falha concreto**: com faixas `a=0.1` e `b=0.5`, as duas funções aplicam 50%.
- **Como você verificou**: a lambda não fixa `taxa` por argumento padrão nem por fábrica.

ACHADO 1.7 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira `//`.
- **Cenário de falha concreto**: um único pedido pago de 10.5 dá média 10.0.
- **Como você verificou**: semântica de `//` com float.

ACHADO 1.8 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` transforma percentual 0 em 10.
- **Cenário de falha concreto**: o cupom só de registro (`percentual` 0) dá 10% de desconto.
- **Como você verificou**: contradiz a docstring; o correto é `cupom.get("percentual", 10)`.

ACHADO 1.9 · impeditivo · loja/precos.py:24
- **Resumo**: `frete` usa `>` onde o limite é inclusivo.
- **Cenário de falha concreto**: um valor de exatamente 200.0 paga 25.0.
- **Como você verificou**: docstring "a partir de".

ACHADO 1.10 · impeditivo · loja/precos.py:33
- **Resumo**: `parcelas` repete o valor arredondado e perde ou cria centavos.
- **Cenário de falha concreto**: `parcelas(100, 3)` soma 99.99.
- **Como você verificou**: 33.33 × 3, contra "soma é exatamente o total".

ACHADO 1.11 · impeditivo · loja/precos.py:41
- **Resumo**: `le_quantidade` engole o erro e devolve 0.
- **Cenário de falha concreto**: `"abc"` vira quantidade 0.
- **Como você verificou**: contradiz "texto inválido é erro".

ACHADO 1.12 · impeditivo · loja/estoque.py:12
- **Resumo**: `reserva` debita item a item e não é tudo ou nada.
- **Cenário de falha concreto**: com A disponível e B em falta, A é debitado antes de `SemEstoque`.
- **Como você verificou**: a mutação na linha 15 ocorre dentro do laço de validação, sem reversão.

ACHADO 1.13 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` não soma itens repetidos do mesmo sku.
- **Cenário de falha concreto**: saldo 3 e dois itens de 2 unidades de A retornam `True`, mas o pedido exige 4.
- **Como você verificou**: cada item é comparado isoladamente com o saldo total.

ACHADO 1.14 · impeditivo · loja/estoque.py:19
- **Resumo**: `historico` tem lista mutável como padrão.
- **Cenário de falha concreto**: a segunda chamada sem `registro` traz também o movimento da primeira.
- **Como você verificou**: `registro=[]` contra "movimentos do sku nesta chamada".

ACHADO 1.15 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de `cotacao` usa só o sku como chave.
- **Cenário de falha concreto**: cotar no varejo e depois no atacado, ou com outra base, devolve o primeiro preço.
- **Como você verificou**: `base` e `tabela` não entram na chave.

ACHADO 1.16 · impeditivo · loja/caixa.py:20
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto**: qualquer sku zerado provoca `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: `del` dentro de `for sku in saldo`.

ACHADO 1.17 · impeditivo · loja/caixa.py:28
- **Resumo**: `cep_valido` usa `match`, que aceita texto sobrando no fim.
- **Cenário de falha concreto**: `"12345-6789"` é aceito.
- **Como você verificou**: a regex não tem âncora final; usar `fullmatch`.

ACHADO 1.18 · impeditivo · loja/caixa.py:33
- **Resumo**: `sem_cancelados` remove elementos da lista que está percorrendo.
- **Cenário de falha concreto**: de dois cancelados consecutivos, o segundo permanece.
- **Como você verificou**: a remoção desloca os índices do iterador.

ACHADO 1.19 · impeditivo · loja/caixa.py:39
- **Resumo**: o padrão `datetime.now()` de `recibo` é avaliado uma só vez, na definição.
- **Cenário de falha concreto**: todo recibo sem `emitido` leva o horário da importação do módulo.
- **Como você verificou**: semântica de argumento padrão em Python.

ACHADO 1.20 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara floats com `==`.
- **Cenário de falha concreto**: pagamentos `[0.1, 0.2]` para total 0.3 retornam `False`.
- **Como você verificou**: a soma em ponto flutuante é 0.30000000000000004.

ACHADO 1.21 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__`.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` dá `TypeError: unhashable type`.
- **Como você verificou**: a classe não define `__hash__` e a linha 58 usa `set`.

ACHADO 1.22 · impeditivo · loja/caixa.py:63
- **Resumo**: `com_acrescimo` faz cópia rasa e altera a configuração original.
- **Cenário de falha concreto**: após a chamada, `config["tabelas"][tabela]` passa a ter o novo fator.
- **Como você verificou**: `dict(config)` compartilha o dicionário aninhado.

ACHADO 1.23 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na lista mais curta em `confere_entrega`.
- **Cenário de falha concreto**: dois itens e uma única entrega correta retornam `True`.
- **Como você verificou**: não há checagem de tamanho nem `strict=True`.

ACHADO 1.24 · impeditivo · loja/caixa.py:75
- **Resumo**: `registra_venda` abre o livro com `"w"`.
- **Cenário de falha concreto**: a segunda venda apaga a primeira.
- **Como você verificou**: contradiz "Acrescenta"; o modo correto é `"a"`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
