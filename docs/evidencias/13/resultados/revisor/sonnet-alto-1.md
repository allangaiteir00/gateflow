Revisei o diff linha a linha e encontrei 24 bugs. Não consegui executar nada, porque o `python` exigiu aprovação. A verificação foi só estática: leitura do código contra as docstrings e `git grep` dos chamadores. Os resultados citados abaixo são deduzidos da semântica do Python, não observados.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo**: o retorno de `subtotal` está invertido em relação à docstring: `arredonda=False` devolve um float, e o padrão devolve a tupla.
- **Cenário de falha concreto**: `fatura.valor_da_fatura(itens)` faz `round()` sobre uma tupla e levanta `TypeError`. `relatorio.resumo` com um pedido pago faz `float[0]` e também levanta `TypeError`.
- **Como você verificou**: li as linhas 7-12 e os chamadores (`fatura.py:5`, `relatorio.py:14`, `relatorio.py:37`, `caixa.py:76`). Ao corrigir, ajuste também os `[0]` das duas últimas chamadas, que usam o padrão.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` transforma o percentual 0 em 10.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` devolve 10 e dá desconto a um cupom só de registro.
- **Como você verificou**: a docstring distingue campo ausente de 0, e `0 or 10` resulta em 10.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo**: o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto**: `frete(200.0)` devolve 25.0.
- **Como você verificou**: comparei com a docstring e o nome da constante, "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo**: `parcelas` não distribui o resto do arredondamento.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três parcelas de 33.33, que somam 99.99.
- **Como você verificou**: fiz a conta contra a docstring, que exige soma exatamente igual ao total.

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo**: texto inválido vira quantidade 0 em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0, e `except Exception` também engole a passagem de `None`.
- **Como você verificou**: a docstring diz "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de `cotacao` usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto**: `cotacao("x", 10)` seguido de `cotacao("x", 10, "atacado")` devolve 10.0 em vez de 8.0.
- **Como você verificou**: li as linhas 13-15; não há invalidação do cache.

ACHADO 1.7 · impeditivo · loja/caixa.py:20
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto o percorre.
- **Cenário de falha concreto**: `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o `del saldo[sku]` está dentro de `for sku in saldo`, sem cópia das chaves.

ACHADO 1.8 · impeditivo · loja/caixa.py:28
- **Resumo**: `CEP.match` não ancora o fim do texto.
- **Cenário de falha concreto**: `cep_valido("12345-6789xx")` devolve True.
- **Como você verificou**: o padrão da linha 6 não tem `$`; o correto é usar `fullmatch`.

ACHADO 1.9 · impeditivo · loja/caixa.py:33
- **Resumo**: `sem_cancelados` remove itens da lista enquanto a percorre.
- **Cenário de falha concreto**: com `[cancelado, cancelado, ativo]`, o segundo cancelado é pulado e permanece.
- **Como você verificou**: segui o índice do iterador após o `remove`.

ACHADO 1.10 · impeditivo · loja/caixa.py:39
- **Resumo**: o padrão `datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto**: todos os recibos sem `emitido` saem com o horário da importação do módulo.
- **Como você verificou**: é a semântica de argumento padrão, contra a docstring "horário da emissão".

ACHADO 1.11 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas de float por igualdade exata.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve False.
- **Como você verificou**: a soma é 0.30000000000000004, e não há arredondamento nem `Decimal`.

ACHADO 1.12 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__` e fica não hashável.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou**: o Python zera `__hash__` nesse caso, e a linha 58 usa `set()`.

ACHADO 1.13 · impeditivo · loja/caixa.py:63
- **Resumo**: a cópia rasa em `com_acrescimo` altera a configuração original.
- **Cenário de falha concreto**: com `o = {"tabelas": {"v": 1}}`, `com_acrescimo(o, "v", 2)` deixa `o["tabelas"]["v"] == 2`.
- **Como você verificou**: `dict(config)` compartilha o dicionário interno, contra "a original não muda".

ACHADO 1.14 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na lista menor, e entregas faltantes passam.
- **Cenário de falha concreto**: dois itens com `entregues=[1]`, ou `entregues=[]`, devolvem True.
- **Como você verificou**: não há comparação de tamanhos nem `strict=True`.

ACHADO 1.15 · impeditivo · loja/caixa.py:75
- **Resumo**: o modo `"w"` sobrescreve o livro do dia a cada venda.
- **Cenário de falha concreto**: após registrar os pedidos 1 e 2, o arquivo contém só o 2.
- **Como você verificou**: a docstring diz "Acrescenta", o que pede o modo `"a"`.

ACHADO 1.16 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada linha isoladamente e não soma skus repetidos.
- **Cenário de falha concreto**: saldo `{"a": 1}` com duas linhas de 1 unidade de "a" devolve True.
- **Como você verificou**: não há agregação por sku, e `Pedido.itens` é uma lista que não impede repetição.

ACHADO 1.17 · impeditivo · loja/estoque.py:12
- **Resumo**: `reserva` baixa o saldo item a item antes de conferir os demais.
- **Cenário de falha concreto**: com saldo `{"a": 5, "b": 0}` e pedido de 1 "a" e 1 "b", levanta `SemEstoque`, mas "a" já ficou em 4.
- **Como você verificou**: li as linhas 12-15, sem rollback, contra "tudo ou nada".

ACHADO 1.18 · impeditivo · loja/estoque.py:19
- **Resumo**: a lista padrão mutável em `historico` é compartilhada entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 2)` devolve os dois movimentos.
- **Como você verificou**: é a semântica de argumento padrão, contra "movimentos do sku nesta chamada".

ACHADO 1.19 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias e nunca passa de 86399.
- **Cenário de falha concreto**: um pedido não pago de 5 dias não é listado, e `atrasados` sempre devolve `[]`.
- **Como você verificou**: pela definição de `.seconds`; o correto é `total_seconds()`.

ACHADO 1.20 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` já foi consumido pela soma quando é contado.
- **Cenário de falha concreto**: com pedidos pagos, `quantidade` sai 0, mesmo depois de corrigido o 1.1.
- **Como você verificou**: `pagos` é uma expressão geradora (linha 13) percorrida na linha 14.

ACHADO 1.21 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100], 2)` devolve `[9, 100]` em vez de `[100, 10]`.
- **Como você verificou**: a ordem lexicográfica decrescente é "9", "100", "10".

ACHADO 1.22 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação começa em 0, mas o contrato diz que a primeira página é a 1.
- **Cenário de falha concreto**: `pagina(pedidos, 1)` pula os 20 primeiros pedidos.
- **Como você verificou**: `inicio` deveria ser `(numero - 1) * tamanho`.

ACHADO 1.23 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência, e todas usam a última.
- **Cenário de falha concreto**: com faixas `a=0.1` e `b=0.5`, as duas funções devolvem 50 para o valor 100.
- **Como você verificou**: é o late binding de closure em compreensão.

ACHADO 1.24 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira `//`.
- **Cenário de falha concreto**: pedidos pagos de 10.0 e 15.0 dão média 12.0 em vez de 12.5.
- **Como você verificou**: `25.0 // 2` é 12.0, e a docstring pede a média.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
