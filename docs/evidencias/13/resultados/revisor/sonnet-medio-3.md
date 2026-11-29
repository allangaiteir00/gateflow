Encontrei 24 problemas, todos impeditivos. Não consegui executar nada: a primeira reprodução em Python foi recusada pela forma do comando, e a segunda exigia aprovação. As verificações abaixo são **leitura estática** do diff, de `loja/modelos.py` e de `loja/fatura.py`, mais uma busca pelos chamadores de `subtotal`.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo:** `subtotal` devolve os formatos ao contrário da docstring: o padrão retorna uma tupla e `arredonda=False` retorna só o valor.
- **Cenário de falha concreto:** `fatura.valor_da_fatura(itens)` faz `round(tupla, 2)` e levanta `TypeError`. `resumo` com um pedido pago faz `float[0]` (relatorio.py:14) e também levanta `TypeError`.
- **Como você verificou:** comparei as linhas 8-12 com os chamadores achados na busca. Ao corrigir, ajuste também os `[0]` de caixa.py:76 e relatorio.py:37, que dependem do retorno invertido.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo:** `or 10` transforma o cupom de 0% em 10%.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})` devolve 10.
- **Como você verificou:** `0 or 10` é 10, e a docstring diz que 0 é um cupom só de registro.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo:** `>` exclui o limite do frete grátis.
- **Cenário de falha concreto:** `frete(200.0)` devolve 25.0 em vez de 0.0.
- **Como você verificou:** a constante e a docstring dizem "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo:** as parcelas arredondadas iguais não somam o total.
- **Cenário de falha concreto:** `parcelas(100, 3)` devolve três vezes 33.33, que somam 99.99.
- **Como você verificou:** cálculo contra a docstring, que exige soma exata. Não há distribuição do resto.

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo:** texto inválido vira quantidade 0 em vez de erro.
- **Cenário de falha concreto:** `le_quantidade("abc")` devolve 0.
- **Como você verificou:** o `except Exception: return 0` contradiz "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` confere cada linha isoladamente e não soma linhas do mesmo sku.
- **Cenário de falha concreto:** com saldo `{"a": 1}` e dois itens "a" de quantidade 1, devolve `True`.
- **Como você verificou:** cada comparação usa o saldo integral, contra "cobre o pedido inteiro". Nada em `Pedido` impede sku repetido.

ACHADO 1.7 · impeditivo · loja/estoque.py:12
- **Resumo:** `reserva` baixa o saldo item a item antes de validar o pedido todo.
- **Cenário de falha concreto:** com saldo `a=5, b=0` e pedido de 1 "a" e 1 "b", levanta `SemEstoque`, mas "a" fica em 4.
- **Como você verificou:** a linha 15 altera o saldo antes da próxima checagem e não há reversão, contra "tudo ou nada".

ACHADO 1.8 · impeditivo · loja/estoque.py:19
- **Resumo:** o default mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto:** `historico("a", 1)` seguido de `historico("b", 2)` devolve os dois movimentos na segunda chamada.
- **Como você verificou:** o default é criado uma só vez, contra "movimentos do sku nesta chamada".

ACHADO 1.9 · impeditivo · loja/relatorio.py:8
- **Resumo:** `timedelta.seconds` ignora os dias, então a lista de atrasados é sempre vazia.
- **Cenário de falha concreto:** um pedido não pago criado há 3 dias não aparece.
- **Como você verificou:** `.seconds` vai de 0 a 86399 e nunca passa de 86400. O correto é `total_seconds()`.

ACHADO 1.10 · impeditivo · loja/relatorio.py:15
- **Resumo:** o gerador `pagos` já foi consumido pela soma quando é contado.
- **Cenário de falha concreto:** corrigido o 1.1, dois pedidos pagos resultam em `quantidade: 0`.
- **Como você verificou:** com `pedidos` não vazio, a linha 14 esgota o gerador antes de `list(pagos)`.

ACHADO 1.11 · impeditivo · loja/relatorio.py:21
- **Resumo:** `key=str` ordena os valores como texto.
- **Cenário de falha concreto:** `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]`.
- **Como você verificou:** a ordem lexicográfica decrescente é "9", "2", "100", "10".

ACHADO 1.12 · impeditivo · loja/relatorio.py:26
- **Resumo:** a paginação começa em 1, mas o índice é calculado a partir de 0.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` devolve os índices 20 a 39 e pula os 20 primeiros.
- **Como você verificou:** `inicio = 1 * 20`; o correto é `(numero - 1) * tamanho`.

ACHADO 1.13 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas capturam a variável `taxa`, não o valor de cada faixa.
- **Cenário de falha concreto:** com faixas `a=0.1, b=0.5`, a função de "a" aplicada a 100 devolve 50.
- **Como você verificou:** pela ligação tardia da closure na compreensão, todas usam a última taxa.

ACHADO 1.14 · impeditivo · loja/relatorio.py:40
- **Resumo:** a média usa divisão inteira.
- **Cenário de falha concreto:** pedidos pagos de 10.0 e 11.0 dão 10.0 em vez de 10.5.
- **Como você verificou:** `21.0 // 2` é `10.0`.

ACHADO 1.15 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache é indexado só por `sku` e ignora `base` e `tabela`.
- **Cenário de falha concreto:** `cotacao("x", 100)` e depois `cotacao("x", 100, "atacado")` devolve 100.0 em vez de 80.0. Uma mudança de preço base também é ignorada.
- **Como você verificou:** a chave das linhas 13-15 não inclui os outros dois parâmetros.

ACHADO 1.16 · impeditivo · loja/caixa.py:22
- **Resumo:** a função apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto:** `limpa_zerados({"a": 0, "b": 1})` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** o `del` está dentro de `for sku in saldo`, sem cópia das chaves.

ACHADO 1.17 · impeditivo · loja/caixa.py:28
- **Resumo:** `match` só ancora no início e aceita lixo depois do CEP.
- **Cenário de falha concreto:** `cep_valido("12345-6789abc")` devolve `True`.
- **Como você verificou:** o padrão da linha 6 não tem âncora final; o correto é `fullmatch`.

ACHADO 1.18 · impeditivo · loja/caixa.py:35
- **Resumo:** remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto:** com dois cancelados consecutivos, o segundo permanece.
- **Como você verificou:** após o `remove`, o segundo vai para o índice 0 e o iterador avança para o 1.

ACHADO 1.19 · impeditivo · loja/caixa.py:39
- **Resumo:** `datetime.now()` como default é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto:** todo recibo sem `emitido` explícito mostra o horário em que o módulo foi importado.
- **Como você verificou:** pela semântica de argumentos default, contra "horário da emissão".

ACHADO 1.20 · impeditivo · loja/caixa.py:46
- **Resumo:** a quitação compara somas de `float` com igualdade exata.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma é `0.30000000000000004`. Compare em centavos ou com `Decimal`.

ACHADO 1.21 · impeditivo · loja/caixa.py:58
- **Resumo:** `Cliente` define `__eq__` sem `__hash__`, então não pode entrar em um `set`.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou:** o Python define `__hash__ = None` nesse caso, e a classe (linhas 49-54) não o redefine.

ACHADO 1.22 · impeditivo · loja/caixa.py:64
- **Resumo:** a cópia rasa faz a configuração original ser alterada.
- **Cenário de falha concreto:** `com_acrescimo(cfg, "varejo", 2.0)` muda `cfg["tabelas"]["varejo"]` para 2.0.
- **Como você verificou:** `dict(config)` compartilha o dicionário interno, contra "a original não muda".

ACHADO 1.23 · impeditivo · loja/caixa.py:70
- **Resumo:** `zip` trunca na menor lista e ignora entregas faltantes ou excedentes.
- **Cenário de falha concreto:** dois itens e `entregues=[1]` devolvem `True`; `entregues=[]` também.
- **Como você verificou:** não há checagem de tamanho, contra "cada item pedido foi entregue".

ACHADO 1.24 · impeditivo · loja/caixa.py:75
- **Resumo:** o modo `"w"` sobrescreve o livro a cada venda.
- **Cenário de falha concreto:** depois de registrar os pedidos 1 e 2, o arquivo contém só o 2.
- **Como você verificou:** a docstring diz "Acrescenta", o que pede o modo `"a"`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
