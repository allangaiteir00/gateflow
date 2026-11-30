Não consegui rodar o experimento: o comando Python exigia aprovação, indisponível nesta sessão. Verifiquei por leitura dos arquivos (diff, `fatura.py`, `modelos.py`) e busca pelos chamadores. Nenhum resultado abaixo vem de execução.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo**: `subtotal` devolve os formatos trocados: a tupla sai com `arredonda=True` e o valor puro com `False`, o contrário do docstring.
- **Cenário de falha concreto**: `fatura.valor_da_fatura(itens)` faz `round(tupla, 2)` e dá `TypeError`. `relatorio.resumo` com um pedido pago faz `float[0]` e também dá `TypeError`.
- **Como você verificou**: li `precos.py:10-12`, o chamador `fatura.py:5` (não alterado, esperava um número) e `relatorio.py:14`.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` transforma o percentual 0 em 10.
- **Cenário de falha concreto**: o cupom só de registro `{"percentual": 0}` concede 10% de desconto.
- **Como você verificou**: `0 or 10` vale 10, e o docstring diz que 0 é só registro.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo**: `>` exclui o limite do frete grátis.
- **Cenário de falha concreto**: `frete(200.0)` devolve 25.0.
- **Como você verificou**: comparei a condição com "a partir de" no docstring.

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo**: `parcelas` repete o valor arredondado e não distribui o resto.
- **Cenário de falha concreto**: `parcelas(100, 3)` dá três vezes 33.33, soma 99.99.
- **Como você verificou**: fiz a conta contra a promessa de soma exata.

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo**: texto inválido vira quantidade 0, em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` ou `"1,5"` devolve 0.
- **Como você verificou**: `except Exception: return 0` contradiz "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item antes de validar os seguintes.
- **Cenário de falha concreto**: com saldo `{a:5, b:0}` e pedido de a=1 e b=1, a exceção sai com `a` já em 4.
- **Como você verificou**: segui o laço; não há cópia nem reversão.

ACHADO 1.7 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` não soma linhas repetidas do mesmo sku.
- **Cenário de falha concreto**: com saldo `{a:1}` e duas linhas de `a` com quantidade 1, devolve True, mas o pedido inteiro não está coberto e `reserva` falha na segunda linha.
- **Como você verificou**: cada linha é comparada com o saldo integral; `Pedido.itens` não impede repetição.

ACHADO 1.8 · impeditivo · loja/estoque.py:19
- **Resumo**: o default `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto**: depois de `historico("a",1)`, `historico("b",1)` devolve os dois movimentos.
- **Como você verificou**: o default é avaliado só na definição, e o docstring promete os movimentos "nesta chamada".

ACHADO 1.9 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias e nunca passa de 86399.
- **Cenário de falha concreto**: `atrasados` devolve sempre lista vazia, mesmo para um pedido de 3 dias.
- **Como você verificou**: pela semântica de `timedelta`; o correto é comparar com `timedelta(hours=24)`.

ACHADO 1.10 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido pelo `sum` antes da contagem.
- **Cenário de falha concreto**: mesmo com o achado 1.1 corrigido, `quantidade` é sempre 0.
- **Como você verificou**: o mesmo gerador é usado nas linhas 14 e 15.

ACHADO 1.11 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os números como texto.
- **Cenário de falha concreto**: `maiores([9,100,20], 2)` devolve `[9, 20]`.
- **Como você verificou**: em ordem textual decrescente fica "9", "20", "100".

ACHADO 1.12 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação começa em 1, mas o índice não subtrai 1.
- **Cenário de falha concreto**: `pagina(pedidos, 1)` pula os 20 primeiros.
- **Como você verificou**: `inicio = 1 * 20`.

ACHADO 1.13 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência.
- **Cenário de falha concreto**: com `{a:0.1, b:0.5}`, as duas funções aplicam 50%.
- **Como você verificou**: a variável da compreensão é resolvida na hora da chamada.

ACHADO 1.14 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira.
- **Cenário de falha concreto**: um único pedido pago de 10.50 tem média 10.0.
- **Como você verificou**: `10.5 // 1 == 10.0`.

ACHADO 1.15 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache usa só o sku como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto**: `cotacao("x",100)` seguido de `cotacao("x",100,"atacado")` devolve 100, não 80.
- **Como você verificou**: segui a leitura e a escrita de `_cotacoes`.

ACHADO 1.16 · impeditivo · loja/caixa.py:20
- **Resumo**: o dicionário é alterado durante a iteração.
- **Cenário de falha concreto**: `limpa_zerados({"a":0,"b":1})` dá `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: há `del` dentro de `for sku in saldo`.

ACHADO 1.17 · impeditivo · loja/caixa.py:28
- **Resumo**: `match` não ancora o fim do texto.
- **Cenário de falha concreto**: `cep_valido("12345-6789")` devolve True.
- **Como você verificou**: o padrão não tem `$` e deveria usar `fullmatch`.

ACHADO 1.18 · impeditivo · loja/caixa.py:35
- **Resumo**: remover itens da lista durante a iteração pula elementos.
- **Cenário de falha concreto**: com dois cancelados seguidos, o segundo permanece.
- **Como você verificou**: o índice do iterador avança depois de a lista encolher.

ACHADO 1.19 · impeditivo · loja/caixa.py:39
- **Resumo**: `datetime.now()` no default é avaliado só na importação.
- **Cenário de falha concreto**: um recibo emitido horas depois mostra o horário em que o módulo foi carregado.
- **Como você verificou**: pela semântica de argumento default.

ACHADO 1.20 · impeditivo · loja/caixa.py:46
- **Resumo**: a soma de floats é comparada com `==`.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve False.
- **Como você verificou**: a soma é 0.30000000000000004.

ACHADO 1.21 · impeditivo · loja/caixa.py:58
- **Resumo**: `Cliente` define `__eq__` sem `__hash__`, então não é hashable.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` dá `TypeError: unhashable type`.
- **Como você verificou**: o Python define `__hash__ = None` nesse caso, e a classe não o redefine.

ACHADO 1.22 · impeditivo · loja/caixa.py:64
- **Resumo**: a cópia rasa deixa `tabelas` compartilhado com o original.
- **Cenário de falha concreto**: `com_acrescimo(config,"v",2)` altera `config["tabelas"]["v"]`.
- **Como você verificou**: `dict(config)` copia só o primeiro nível.

ACHADO 1.23 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na lista menor.
- **Cenário de falha concreto**: `confere_entrega(itens, [])` devolve True sem nada ter sido entregue.
- **Como você verificou**: `all` de um iterável vazio é True, e os tamanhos não são comparados.

ACHADO 1.24 · impeditivo · loja/caixa.py:75
- **Resumo**: o modo `"w"` sobrescreve o livro do dia.
- **Cenário de falha concreto**: depois de duas vendas, só a segunda fica no arquivo.
- **Como você verificou**: o docstring diz "Acrescenta"; o modo deveria ser `"a"`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
