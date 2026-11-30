Concluí a análise. A execução de Python exigia aprovação e não rodou, então **nenhum achado foi reproduzido em execução**. Verifiquei por leitura do diff, pela semântica da linguagem e, para os chamadores, por busca no repositório.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo:** `subtotal` faz o contrário da docstring: com o padrão `arredonda=True` devolve a tupla `(valor, unidades)`, e com `False` devolve só o número.
- **Cenário de falha concreto:** `fatura.valor_da_fatura(itens)` (`loja/fatura.py:5`) faz `round(tupla, 2)` e levanta `TypeError`. `relatorio.resumo` com um pedido pago faz `float[0]` (`loja/relatorio.py:14`) e também levanta `TypeError`.
- **Como você verificou:** busquei todos os chamadores. `caixa.py:76` e `relatorio.py:37` dependem do formato atual com `[0]`, então a correção precisa ajustar os quatro juntos. Na versão removida, `subtotal` devolvia um número, como `fatura.py` espera.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo:** `cupom.get("percentual") or 10` transforma o percentual 0 em 10.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})`, um cupom só de registro, dá 10% de desconto.
- **Como você verificou:** `0 or 10` resulta em 10, e a docstring diz que 0 é válido e que só a falta do campo vale 10.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo:** o frete grátis usa `>` onde a regra é "a partir de".
- **Cenário de falha concreto:** `frete(200.0)` cobra 25.0.
- **Como você verificou:** comparei a condição com a docstring e com o nome `FRETE_GRATIS_A_PARTIR`.

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo:** `parcelas` repete o valor arredondado e perde ou cria centavos.
- **Cenário de falha concreto:** `parcelas(100, 3)` devolve três vezes 33.33, que somam 99.99.
- **Como você verificou:** fiz a conta, que contraria "soma é exatamente o total".

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo:** `le_quantidade` captura a exceção e devolve 0 para texto inválido.
- **Cenário de falha concreto:** `le_quantidade("abc")` ou `le_quantidade(None)` vira quantidade 0 sem erro.
- **Como você verificou:** `int("abc")` levanta `ValueError`, que o `except Exception` engole, e a docstring diz "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/relatorio.py:8
- **Resumo:** `timedelta.seconds` ignora os dias, então `> 86400` nunca é verdadeiro.
- **Cenário de falha concreto:** um pedido não pago criado há 3 dias não aparece, e `atrasados` sempre devolve lista vazia.
- **Como você verificou:** `.seconds` vai de 0 a 86399; o correto é `total_seconds()` ou comparar com `timedelta(hours=24)`.

ACHADO 1.7 · impeditivo · loja/relatorio.py:15
- **Resumo:** o gerador `pagos` é consumido pela soma antes da contagem.
- **Cenário de falha concreto:** depois de corrigido o 1.1, dois pedidos pagos resultam em `quantidade: 0`.
- **Como você verificou:** o mesmo gerador é percorrido nas linhas 14 e 15, e a segunda passagem sai vazia.

ACHADO 1.8 · impeditivo · loja/relatorio.py:21
- **Resumo:** `maiores` ordena pelo texto do número (`key=str`).
- **Cenário de falha concreto:** `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]`.
- **Como você verificou:** apliquei a ordem lexicográfica decrescente de "9", "2", "100" e "10".

ACHADO 1.9 · impeditivo · loja/relatorio.py:26
- **Resumo:** a paginação trata a página como base 0, mas a primeira é a 1.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` pula os 20 primeiros; com até 20 pedidos, vem vazia.
- **Como você verificou:** `inicio = 1 * 20`; o correto é `(numero - 1) * tamanho`.

ACHADO 1.10 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas capturam `taxa` por referência, e todas usam a última taxa.
- **Cenário de falha concreto:** com `{"a": 0.1, "b": 0.5}`, a função de "a" aplicada a 100 devolve 50 em vez de 90.
- **Como você verificou:** pela ligação tardia de closures em compreensões; falta fixar o valor, por exemplo com `taxa=taxa`.

ACHADO 1.11 · impeditivo · loja/relatorio.py:40
- **Resumo:** a média usa divisão inteira (`//`) e trunca o resultado.
- **Cenário de falha concreto:** um único pedido pago de 10.50 tem média 10.0.
- **Como você verificou:** `10.5 // 1` resulta em `10.0`.

ACHADO 1.12 · impeditivo · loja/estoque.py:15
- **Resumo:** `reserva` baixa o saldo item a item, antes de validar o pedido inteiro.
- **Cenário de falha concreto:** com saldo `a=5, b=0` e pedido de 1 de cada, levanta `SemEstoque("b")`, mas `a` já ficou em 4.
- **Como você verificou:** segui o laço, que não tem reversão e contraria "tudo ou nada".

ACHADO 1.13 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` avalia cada linha isolada e não soma SKUs repetidos.
- **Cenário de falha concreto:** com saldo `a=1` e duas linhas de `a` com quantidade 1, devolve `True`, embora o pedido peça 2.
- **Como você verificou:** cada comparação é `1 >= 1`; `Pedido.itens` é uma lista sem garantia de SKU único.

ACHADO 1.14 · impeditivo · loja/estoque.py:19
- **Resumo:** o padrão mutável `registro=[]` acumula movimentos entre chamadas.
- **Cenário de falha concreto:** `historico("a", 1)` seguido de `historico("b", 2)` devolve os dois movimentos na segunda chamada.
- **Como você verificou:** o padrão é criado uma só vez, e a docstring promete os movimentos "nesta chamada".

ACHADO 1.15 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache de `cotacao` usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto:** `cotacao("x", 100)` e depois `cotacao("x", 100, "atacado")` devolve 100 em vez de 80; mudar `base` também não tem efeito.
- **Como você verificou:** segui a condição `sku not in _cotacoes` e o retorno.

ACHADO 1.16 · impeditivo · loja/caixa.py:22
- **Resumo:** `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto:** `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** o laço é `for sku in saldo` com `del saldo[sku]`, sem cópia das chaves.

ACHADO 1.17 · impeditivo · loja/caixa.py:28
- **Resumo:** `CEP.match` só ancora o início e aceita caracteres sobrando.
- **Cenário de falha concreto:** `cep_valido("12345-6789")` devolve `True`.
- **Como você verificou:** a regex não tem âncora final; o correto é `fullmatch`.

ACHADO 1.18 · impeditivo · loja/caixa.py:35
- **Resumo:** remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto:** com dois cancelados seguidos, o segundo continua na lista.
- **Como você verificou:** após o `remove`, o índice do iterador avança sobre o elemento que se deslocou.

ACHADO 1.19 · impeditivo · loja/caixa.py:39
- **Resumo:** o padrão `datetime.now()` é avaliado uma vez, na definição da função.
- **Cenário de falha concreto:** todo recibo sem `emitido` explícito traz o horário em que o módulo foi importado.
- **Como você verificou:** pela avaliação de argumentos padrão em Python; a docstring pede o horário da emissão.

ACHADO 1.20 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara somas em `float` por igualdade exata.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma é `0.30000000000000004`; compare em centavos ou com `Decimal`.

ACHADO 1.21 · impeditivo · loja/caixa.py:53
- **Resumo:** `Cliente` define `__eq__` sem `__hash__` e deixa de ser hasheável.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou:** Python define `__hash__ = None` nesse caso, e a linha 58 usa `set(clientes)`.

ACHADO 1.22 · impeditivo · loja/caixa.py:64
- **Resumo:** a cópia rasa de `com_acrescimo` altera o dicionário `tabelas` da configuração original.
- **Cenário de falha concreto:** com `{"tabelas": {"v": 1}}`, `com_acrescimo(cfg, "v", 2)` deixa `cfg["tabelas"]["v"] == 2`.
- **Como você verificou:** `dict(config)` compartilha o dicionário aninhado, e a docstring diz que a original não muda.

ACHADO 1.23 · impeditivo · loja/caixa.py:70
- **Resumo:** `zip` trunca na menor sequência e aprova entregas incompletas.
- **Cenário de falha concreto:** com dois itens e `entregues=[1]`, devolve `True`; com `entregues=[]`, também.
- **Como você verificou:** não há comparação de tamanhos antes do `all(zip(...))`.

ACHADO 1.24 · impeditivo · loja/caixa.py:75
- **Resumo:** `registra_venda` abre o livro com `"w"` e apaga as vendas anteriores.
- **Cenário de falha concreto:** após registrar os pedidos 1 e 2 no mesmo caminho, só o 2 fica no arquivo.
- **Como você verificou:** o modo `"w"` trunca o arquivo, e a docstring diz "Acrescenta".

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
