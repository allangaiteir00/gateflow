Revisei o diff linha a linha. Não executei nada em Python, porque o comando exigiu aprovação. Todos os cenários abaixo vêm da leitura do código e de buscas pelos chamadores, e os resultados citados são deduzidos da semântica do Python.

ACHADO 1.1 · impeditivo · loja/fatura.py:5
- **Resumo**: `subtotal` passou a devolver uma tupla por padrão, e `valor_da_fatura`, fora do diff, ainda espera um número.
- **Cenário de falha concreto**: qualquer chamada a `valor_da_fatura(itens)` executa `round((valor, qtd), 2)` e lança `TypeError`.
- **Como você verificou**: comparei com `subtotal` em main, que devolvia só a soma, com `precos.py:14` atual e com o chamador, que não foi ajustado.

ACHADO 1.2 · impeditivo · loja/precos.py:11
- **Resumo**: o retorno de `subtotal(arredonda=False)` contradiz a docstring: devolve um escalar, e a tupla sai no caminho arredondado.
- **Cenário de falha concreto**: `resumo` (`relatorio.py:14`) faz `subtotal(..., arredonda=False)[0]`, o que lança `TypeError: 'float' object is not subscriptable` quando há pedido pago com itens.
- **Como você verificou**: li as linhas 7–14 e os quatro chamadores encontrados na busca por `subtotal`.

ACHADO 1.3 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` trata o percentual 0 como ausente.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` devolve 10, e um cupom só de registro dá desconto.
- **Como você verificou**: `0 or 10` resulta em 10, e a docstring diz que 0 é válido.

ACHADO 1.4 · impeditivo · loja/precos.py:24
- **Resumo**: o frete grátis usa `>`, mas a regra é "a partir de".
- **Cenário de falha concreto**: `frete(200.0)` devolve 25.0 em vez de 0.0.
- **Como você verificou**: comparei a condição com a constante `FRETE_GRATIS_A_PARTIR` e a docstring.

ACHADO 1.5 · impeditivo · loja/precos.py:33
- **Resumo**: as parcelas iguais arredondadas não somam o total.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três vezes 33.33, que somam 99.99.
- **Como você verificou**: fiz a conta contra a docstring "soma é exatamente o total".

ACHADO 1.6 · impeditivo · loja/precos.py:42
- **Resumo**: texto inválido devolve 0 em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0.
- **Como você verificou**: o `except Exception` envolve o `int()`, e a docstring diz "texto inválido é erro".

ACHADO 1.7 · impeditivo · loja/estoque.py:6
- **Resumo**: `disponivel` confere cada linha isoladamente e não soma SKUs repetidos.
- **Cenário de falha concreto**: com saldo `{"a": 1}` e duas linhas de "a" com quantidade 1, devolve `True`, mas o saldo não cobre o pedido.
- **Como você verificou**: o `all` compara cada item com o saldo original.

ACHADO 1.8 · impeditivo · loja/estoque.py:12
- **Resumo**: `reserva` debita item a item, antes de validar o pedido inteiro.
- **Cenário de falha concreto**: com saldo `{"a": 5, "b": 0}` e um pedido de a e b, lança `SemEstoque("b")` com "a" já reduzido para 4.
- **Como você verificou**: o laço altera o dicionário recebido sem rollback, contra o "tudo ou nada" da docstring.

ACHADO 1.9 · impeditivo · loja/estoque.py:19
- **Resumo**: o default mutável `registro=[]` acumula movimentos entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 2)` devolve os dois movimentos na segunda chamada.
- **Como você verificou**: o default é criado uma só vez e recebe `append`.

ACHADO 1.10 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de cotação usa só o `sku` como chave, ignorando `base` e `tabela`.
- **Cenário de falha concreto**: após `cotacao("a", 10, "varejo")`, a chamada `cotacao("a", 10, "atacado")` devolve 10.0 em vez de 8.0.
- **Como você verificou**: li as linhas 13–15; nada invalida `_cotacoes`.

ACHADO 1.11 · impeditivo · loja/caixa.py:20
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto**: `{"a": 0, "b": 1}` lança `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o `del saldo[sku]` está dentro de `for sku in saldo`, sem cópia das chaves.

ACHADO 1.12 · impeditivo · loja/caixa.py:28
- **Resumo**: `CEP.match` aceita lixo depois do CEP.
- **Cenário de falha concreto**: `cep_valido("12345-6789999")` devolve `True`.
- **Como você verificou**: o padrão não tem âncora final e `match` só ancora o início.

ACHADO 1.13 · impeditivo · loja/caixa.py:33
- **Resumo**: remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto**: com dois cancelados consecutivos, o segundo permanece na lista.
- **Como você verificou**: `pedidos.remove(p)` desloca os índices do iterador ativo.

ACHADO 1.14 · impeditivo · loja/caixa.py:39
- **Resumo**: `datetime.now()` no default é avaliado só na definição da função.
- **Cenário de falha concreto**: recibos emitidos horas depois trazem o horário em que o módulo foi importado.
- **Como você verificou**: li a assinatura; a expressão do default roda uma vez.

ACHADO 1.15 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas em ponto flutuante com `==`.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou**: `0.1 + 0.2` é `0.30000000000000004`, e `modelos.py` usa `float` para preços.

ACHADO 1.16 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__` e fica não hashável.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` lança `TypeError: unhashable type`.
- **Como você verificou**: a classe não define `__hash__`, e `clientes_unicos` usa `set`.

ACHADO 1.17 · impeditivo · loja/caixa.py:64
- **Resumo**: a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto**: com `o = {"tabelas": {"v": 1}}`, `com_acrescimo(o, "v", 2)` deixa `o["tabelas"]["v"] == 2`.
- **Como você verificou**: `dict(config)` compartilha o dicionário interno `tabelas`.

ACHADO 1.18 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` ignora o excedente quando as duas listas têm tamanhos diferentes.
- **Cenário de falha concreto**: `confere_entrega([item], [])` devolve `True` sem nada entregue.
- **Como você verificou**: `all` sobre um `zip` vazio é verdadeiro, e não há checagem de tamanho.

ACHADO 1.19 · impeditivo · loja/caixa.py:75
- **Resumo**: o modo `"w"` sobrescreve o livro do dia a cada venda.
- **Cenário de falha concreto**: após registrar os pedidos 1 e 2, o arquivo contém só o 2.
- **Como você verificou**: li o `open` e comparei com a docstring "Acrescenta".

ACHADO 1.20 · impeditivo · loja/relatorio.py:8
- **Resumo**: `.seconds` descarta os dias da diferença de datas.
- **Cenário de falha concreto**: um pedido não pago há 3 dias não é listado, e a lista sai sempre vazia porque `.seconds` nunca passa de 86399.
- **Como você verificou**: pela definição de `timedelta.seconds`; o correto é `total_seconds()` ou comparar com `timedelta`.

ACHADO 1.21 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido pela soma e depois reutilizado para contar.
- **Cenário de falha concreto**: mesmo corrigido o achado 1.2, um pedido pago resulta em `quantidade: 0`.
- **Como você verificou**: segui as linhas 13–15, em que há um único gerador para dois consumos.

ACHADO 1.22 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]` em vez de `[100, 10, 9]`.
- **Como você verificou**: apliquei a ordem lexicográfica decrescente às strings.

ACHADO 1.23 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação começa em 1, mas o início é calculado como se começasse em 0.
- **Cenário de falha concreto**: `pagina(pedidos, 1)` pula os 20 primeiros pedidos.
- **Como você verificou**: o cálculo deveria ser `(numero - 1) * tamanho`, conforme a docstring.

ACHADO 1.24 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam a variável `taxa` por referência.
- **Cenário de falha concreto**: com `{"a": 0.1, "b": 0.5}`, a função de "a" aplicada a 100 devolve 50.
- **Como você verificou**: a lambda não fixa `taxa`, por exemplo com `taxa=taxa`.

ACHADO 1.25 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira.
- **Cenário de falha concreto**: um único pedido pago de 10.5 tem média 10.0.
- **Como você verificou**: li o operador `//` aplicado à soma de floats.

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
