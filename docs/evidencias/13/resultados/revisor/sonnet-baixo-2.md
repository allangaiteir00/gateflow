Não consegui rodar os experimentos: o ambiente recusou a execução de Python. Verifiquei tudo lendo o código dos módulos e as buscas por chamadores, então os cenários abaixo foram deduzidos, não executados.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo**: `subtotal` está com o retorno invertido: `arredonda=False` devolve só o valor, e o padrão devolve a tupla `(valor arredondado, unidades)`. A docstring diz que a tupla é do caso sem arredondar.
- **Cenário de falha concreto**: `relatorio.resumo` faz `subtotal(..., arredonda=False)[0]` sobre um float e dá `TypeError` com qualquer pedido pago. `fatura.valor_da_fatura` faz `round()` sobre a tupla e também dá `TypeError`.
- **Como você verificou**: li `precos.py:7-12` e os chamadores em `fatura.py:5`, `relatorio.py:14`, `relatorio.py:37` e `caixa.py:76`. A correção precisa ajustar os chamadores junto, porque dois deles dependem da tupla no padrão.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo**: `cupom.get("percentual") or 10` trata 0 como campo ausente.
- **Cenário de falha concreto**: `{"percentual": 0}`, o cupom só de registro, dá 10% de desconto.
- **Como você verificou**: a docstring exige 0 para esse caso, e `0 or 10` resulta em 10. O correto é `get("percentual", 10)`.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo**: o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto**: `frete(200.0)` cobra 25.0.
- **Como você verificou**: a docstring e o nome da constante dizem "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo**: as parcelas iguais e arredondadas não somam o total.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três vezes 33.33, que somam 99.99.
- **Como você verificou**: a docstring exige soma exata, e o código não distribui o resto.

ACHADO 1.5 · impeditivo · loja/precos.py:42
- **Resumo**: texto inválido devolve 0 em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` retorna 0, e o chamador não distingue isso de um zero digitado.
- **Como você verificou**: a docstring diz "texto inválido é erro", e o `except Exception` engole o `ValueError`.

ACHADO 1.6 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada item isoladamente e não soma skus repetidos.
- **Cenário de falha concreto**: com saldo `a=3` e dois itens `a` de quantidade 2, retorna `True`, mas o pedido pede 4.
- **Como você verificou**: o `all` compara cada item com o saldo inteiro, contra "cobre o pedido inteiro".

ACHADO 1.7 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item antes de validar os seguintes.
- **Cenário de falha concreto**: com `a=5, b=0` e pedido de `a`×2 e `b`×1, levanta `SemEstoque("b")` com `a` já reduzido para 3.
- **Como você verificou**: o loop das linhas 12-15 não tem validação prévia nem reversão, contra "tudo ou nada".

ACHADO 1.8 · impeditivo · loja/estoque.py:19
- **Resumo**: o default mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 1)` devolve os dois movimentos na segunda chamada.
- **Como você verificou**: a docstring promete só os movimentos desta chamada, e o default é criado uma única vez.

ACHADO 1.9 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias e nunca passa de 86399.
- **Cenário de falha concreto**: `atrasados` sempre devolve lista vazia, mesmo para um pedido de uma semana atrás.
- **Como você verificou**: pela semântica de `timedelta`, a condição `.seconds > 86400` é impossível. Use `total_seconds()`.

ACHADO 1.10 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido na soma e depois contado de novo.
- **Cenário de falha concreto**: com pedidos pagos, `quantidade` sai 0, mesmo depois de corrigido o `TypeError` do 1.1.
- **Como você verificou**: `pagos` é uma expressão geradora (linha 13), esgotada pelo `sum` da linha 14.

ACHADO 1.11 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]`.
- **Como você verificou**: ordenação lexicográfica decrescente das strings, contra "do maior para o menor".

ACHADO 1.12 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação trata a página 1 como índice 1.
- **Cenário de falha concreto**: `pagina(pedidos, 1)` devolve os itens 20 a 39 e pula os 20 primeiros.
- **Como você verificou**: a docstring diz que a primeira é a 1, então o início é `(numero - 1) * tamanho`.

ACHADO 1.13 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência.
- **Cenário de falha concreto**: com `{"a": 0.1, "b": 0.5}`, a função de `"a"` aplicada a 100 devolve 50.
- **Como você verificou**: o closure da comprehension resolve `taxa` na hora da chamada, já com o último valor.

ACHADO 1.14 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira.
- **Cenário de falha concreto**: valores 10.0 e 11.0 dão 10.0 em vez de 10.5.
- **Como você verificou**: `//` trunca o resultado também com floats.

ACHADO 1.15 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de `cotacao` usa só o sku e ignora `tabela` e `base`.
- **Cenário de falha concreto**: depois de `cotacao("x", 100)`, a chamada `cotacao("x", 100, "atacado")` devolve 100 em vez de 80. Um preço base novo também é ignorado.
- **Como você verificou**: a chave das linhas 13-15 é apenas `sku`.

ACHADO 1.16 · impeditivo · loja/caixa.py:22
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto**: `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o `for sku in saldo` itera o próprio dicionário. Itere sobre `list(saldo)`.

ACHADO 1.17 · impeditivo · loja/caixa.py:28
- **Resumo**: `CEP.match` não ancora o fim do texto.
- **Cenário de falha concreto**: `cep_valido("12345-6789")` ou `"12345-678abc"` retorna `True`.
- **Como você verificou**: o padrão da linha 6 não tem `$`. Use `fullmatch`.

ACHADO 1.18 · impeditivo · loja/caixa.py:35
- **Resumo**: a função remove itens da lista que está percorrendo.
- **Cenário de falha concreto**: com dois cancelados seguidos, o segundo permanece na lista.
- **Como você verificou**: o `remove` desloca os índices e o iterador pula o elemento seguinte.

ACHADO 1.19 · impeditivo · loja/caixa.py:39
- **Resumo**: `datetime.now()` no default é avaliado uma única vez, na importação.
- **Cenário de falha concreto**: um recibo emitido horas depois traz o horário em que o módulo foi carregado.
- **Como você verificou**: o default é fixado na definição, contra "horário da emissão".

ACHADO 1.20 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas de float com igualdade exata.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` retorna `False`.
- **Como você verificou**: a soma é 0.30000000000000004. Compare em centavos ou com `Decimal`.

ACHADO 1.21 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__` e fica não hasheável.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou**: definir `__eq__` zera `__hash__`, e a linha 58 usa `set`.

ACHADO 1.22 · impeditivo · loja/caixa.py:64
- **Resumo**: a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto**: depois de `com_acrescimo(c, "v", 2)`, `c["tabelas"]["v"]` também vale 2.
- **Como você verificou**: `dict(config)` compartilha o dicionário interno `tabelas`, contra "a original não muda".

ACHADO 1.23 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na menor lista e esconde entregas faltantes.
- **Cenário de falha concreto**: dois itens pedidos com `entregues=[1]`, o primeiro com quantidade 1, retornam `True`. Com `entregues=[]` o resultado também é `True`.
- **Como você verificou**: não há comparação de tamanhos, contra "cada item pedido foi entregue".

ACHADO 1.24 · impeditivo · loja/caixa.py:75
- **Resumo**: o livro do dia é aberto com `"w"` e sobrescrito a cada venda.
- **Cenário de falha concreto**: depois de duas vendas no mesmo caminho, só a segunda fica no arquivo.
- **Como você verificou**: a docstring diz "acrescenta", o que exige o modo `"a"`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
