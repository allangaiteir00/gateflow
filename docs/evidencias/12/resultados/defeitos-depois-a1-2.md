Li o diff e os chamadores. A execução dos testes em Python foi barrada por exigir aprovação, então verifiquei tudo por leitura e por busca (`grep`, `git show main:`). Nenhum cenário abaixo foi executado.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo**: os retornos de `subtotal` estão trocados em relação à docstring: o padrão devolve uma tupla e `arredonda=False` devolve um número.
- **Cenário de falha concreto**: `fatura.valor_da_fatura(itens)` faz `round()` sobre uma tupla, e `relatorio.resumo` com um pedido pago faz `float[0]`. Os dois levantam `TypeError`.
- **Como você verificou**: em `main` a função devolvia só o número, e o `grep` achou os quatro chamadores. `caixa.py:76` e `relatorio.py:37` usam `[0]` no retorno padrão, então precisam ser ajustados junto com a correção.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo**: `cupom.get("percentual") or 10` transforma 0 em 10.
- **Cenário de falha concreto**: `{"percentual": 0}`, um cupom só de registro, dá 10% de desconto.
- **Como você verificou**: `0 or 10` é `10`, contra a docstring "0 é um cupom só de registro".

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo**: o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto**: `frete(200.0)` devolve 25.0.
- **Como você verificou**: a docstring e o nome da constante dizem "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo**: `parcelas` repete o valor arredondado e perde ou cria centavos.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três parcelas de 33.33, que somam 99.99.
- **Como você verificou**: cálculo direto, contra "soma é exatamente o total".

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo**: `le_quantidade` engole o erro e devolve 0.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0 como se fosse uma quantidade válida.
- **Como você verificou**: o `except Exception` contradiz "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de cotação usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto**: `cotacao("x", 10)` seguido de `cotacao("x", 10, "atacado")` devolve 10.0 em vez de 8.0.
- **Como você verificou**: li a função: a segunda chamada não entra no `if`.

ACHADO 1.7 · impeditivo · loja/caixa.py:22
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto**: `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o `for sku in saldo` não itera sobre uma cópia.

ACHADO 1.8 · impeditivo · loja/caixa.py:28
- **Resumo**: `CEP.match` não exige o fim do texto.
- **Cenário de falha concreto**: `cep_valido("12345-678999")` devolve `True`.
- **Como você verificou**: o padrão não tem `$` e `match` só ancora no início; o correto é `fullmatch`.

ACHADO 1.9 · impeditivo · loja/caixa.py:35
- **Resumo**: remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto**: com dois cancelados seguidos, o segundo permanece na lista.
- **Como você verificou**: o índice do iterador avança depois que a lista encolhe.

ACHADO 1.10 · impeditivo · loja/caixa.py:39
- **Resumo**: o padrão `emitido=datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto**: todo recibo emitido sem argumento sai com o horário da importação do módulo.
- **Como você verificou**: é a semântica de argumentos padrão, contra "horário da emissão".

ACHADO 1.11 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas em ponto flutuante por igualdade exata.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou**: `0.1 + 0.2` resulta em `0.30000000000000004`.

ACHADO 1.12 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__` e fica não hasheável.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou**: o Python define `__hash__ = None` nesse caso, e a linha 58 usa `set`.

ACHADO 1.13 · impeditivo · loja/caixa.py:64
- **Resumo**: a cópia rasa em `com_acrescimo` altera a configuração original.
- **Cenário de falha concreto**: depois de `com_acrescimo(c, "v", 2)`, `c["tabelas"]["v"]` também vale 2.
- **Como você verificou**: `dict(config)` compartilha o dicionário `tabelas`, contra "a original não muda".

ACHADO 1.14 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na menor lista e aceita entrega incompleta.
- **Cenário de falha concreto**: com dois itens pedidos e `entregues=[]`, o resultado é `True`.
- **Como você verificou**: não há comparação de tamanhos, e `all` de uma sequência vazia é `True`.

ACHADO 1.15 · impeditivo · loja/caixa.py:75
- **Resumo**: `registra_venda` abre o livro com `"w"` e apaga as vendas anteriores.
- **Cenário de falha concreto**: depois de duas vendas no mesmo arquivo, só a segunda fica.
- **Como você verificou**: a docstring diz "Acrescenta", o que pede o modo `"a"`.

ACHADO 1.16 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item e não é "tudo ou nada".
- **Cenário de falha concreto**: com saldo `a=5, b=0` e um pedido de a=1 e b=1, a função levanta `SemEstoque("b")`, mas `a` já caiu para 4.
- **Como você verificou**: a validação e o débito estão no mesmo laço, sem reversão.

ACHADO 1.17 · impeditivo · loja/estoque.py:19
- **Resumo**: `registro=[]` é uma lista compartilhada entre as chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou**: é a semântica de padrão mutável, contra "movimentos do sku nesta chamada".

ACHADO 1.18 · sugestão · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada linha isoladamente e não soma skus repetidos.
- **Cenário de falha concreto**: com saldo `a=1` e duas linhas de `a` com quantidade 1, o resultado é `True`, mas o pedido inteiro não está coberto.
- **Como você verificou**: li a expressão; não há nada em `modelos.py` que impeça sku repetido.

ACHADO 1.19 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias, então a condição `> 86400` nunca é verdadeira.
- **Cenário de falha concreto**: um pedido não pago criado há 3 dias não aparece; a função sempre devolve `[]`.
- **Como você verificou**: `.seconds` vai de 0 a 86399; o correto é comparar com `timedelta(hours=24)`.

ACHADO 1.20 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido pela soma antes da contagem.
- **Cenário de falha concreto**: com pedidos pagos, `quantidade` sai 0, mesmo depois de corrigido o achado 1.1.
- **Como você verificou**: `pagos` é uma expressão geradora (linha 13), percorrida na linha 14 e de novo na 15.

ACHADO 1.21 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]`.
- **Como você verificou**: ordenei lexicograficamente à mão.

ACHADO 1.22 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação trata a página 1 como índice 1 e pula a primeira página.
- **Cenário de falha concreto**: `pagina(pedidos, 1)` devolve os itens de 20 a 39.
- **Como você verificou**: o início deveria ser `(numero - 1) * tamanho`, pois "a primeira é a 1".

ACHADO 1.23 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência, e todas usam a última.
- **Cenário de falha concreto**: com faixas `a=0.1` e `b=0.5`, a função de `a` aplicada a 100 devolve 50.
- **Como você verificou**: é o late binding de closures em comprehension.

ACHADO 1.24 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira `//` e trunca os centavos.
- **Cenário de falha concreto**: pedidos pagos de 10 e 11 dão média 10.0 em vez de 10.5.
- **Como você verificou**: `21.0 // 2` é `10.0`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
