A verificação foi estática: a execução de Python exigiu aprovação nesta sessão, então nenhum experimento rodou. Conferi cada achado lendo a função inteira e, para `subtotal`, buscando os chamadores. Não alterei arquivos.

ACHADO 1.1 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de `cotacao` usa só `sku` como chave e ignora `tabela` e `base`.
- **Cenário de falha concreto**: `cotacao("a", 10, "varejo")` dá 10.0, e depois `cotacao("a", 10, "atacado")` devolve 10.0 em vez de 8.0. Uma mudança de `base` também é ignorada.
- **Como você verificou**: leitura das linhas 13-15. `base` e `tabela` só são usados quando o `sku` ainda não está no cache.

ACHADO 1.2 · impeditivo · loja/caixa.py:22
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto**: `limpa_zerados({"a": 0, "b": 1})` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o laço da linha 20 itera `saldo` diretamente, sem cópia como `list(saldo)`.

ACHADO 1.3 · impeditivo · loja/caixa.py:28
- **Resumo**: `cep_valido` usa `match`, que não ancora o fim do texto.
- **Cenário de falha concreto**: `cep_valido("12345-6789999")` ou `"12345-678abc"` retorna `True`.
- **Como você verificou**: o padrão da linha 6 não tem `$`, e a chamada não é `fullmatch`.

ACHADO 1.4 · impeditivo · loja/caixa.py:35
- **Resumo**: `sem_cancelados` remove elementos da lista que está percorrendo e pula o seguinte.
- **Cenário de falha concreto**: com dois pedidos cancelados consecutivos, o segundo permanece na lista.
- **Como você verificou**: leitura das linhas 33-35. Após o `remove`, o índice do iterador avança sobre a lista já deslocada.

ACHADO 1.5 · impeditivo · loja/caixa.py:39
- **Resumo**: o default `datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto**: um recibo emitido horas depois de o processo subir, sem `emitido`, sai com o horário da importação do módulo.
- **Como você verificou**: semântica de argumento default do Python. A docstring promete o horário da emissão.

ACHADO 1.6 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas em `float` com igualdade exata.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` retorna `False`, porque a soma é 0.30000000000000004.
- **Como você verificou**: leitura da linha 46, sem arredondamento nem tolerância. `Item.preco` é `float`.

ACHADO 1.7 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__`, o que torna as instâncias não hasheáveis.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type: 'Cliente'`.
- **Como você verificou**: o Python define `__hash__ = None` nesse caso, e a linha 58 usa `set(clientes)`.

ACHADO 1.8 · impeditivo · loja/caixa.py:63
- **Resumo**: `com_acrescimo` faz cópia rasa e altera o dicionário `tabelas` da configuração original.
- **Cenário de falha concreto**: com `c = {"tabelas": {"v": 1}}`, `com_acrescimo(c, "v", 2)` deixa `c["tabelas"]["v"] == 2`.
- **Como você verificou**: `dict(config)` compartilha os objetos aninhados. A docstring diz que a original não muda.

ACHADO 1.9 · impeditivo · loja/caixa.py:70
- **Resumo**: `confere_entrega` usa `zip`, que ignora o excedente de qualquer um dos lados.
- **Cenário de falha concreto**: `confere_entrega([item], [])` retorna `True` sem nada ter sido entregue.
- **Como você verificou**: não há comparação de tamanhos nem `strict=True` na linha 70.

ACHADO 1.10 · impeditivo · loja/caixa.py:75
- **Resumo**: `registra_venda` abre o livro com `"w"` e sobrescreve as vendas anteriores.
- **Cenário de falha concreto**: depois de registrar os pedidos 1 e 2 no mesmo caminho, o arquivo contém só o 2.
- **Como você verificou**: a docstring diz "Acrescenta", o que exige o modo `"a"`.

ACHADO 1.11 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada linha isoladamente e não soma as linhas do mesmo `sku`.
- **Cenário de falha concreto**: com saldo `{"a": 1}` e dois itens `a` de quantidade 1, retorna `True`, mas o saldo não cobre o pedido.
- **Como você verificou**: leitura da linha 7. `Pedido.itens` é uma lista sem restrição de `sku` único.

ACHADO 1.12 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item antes de validar os demais e quebra o "tudo ou nada".
- **Cenário de falha concreto**: com saldo `{"a": 5, "b": 0}` e pedido de 1 `a` e 1 `b`, levanta `SemEstoque("b")` com `a` já reduzido para 4.
- **Como você verificou**: leitura das linhas 12-15, sem validação prévia nem reversão.

ACHADO 1.13 · impeditivo · loja/estoque.py:19
- **Resumo**: a lista default mutável de `historico` é compartilhada entre chamadas.
- **Cenário de falha concreto**: após `historico("a", 1)`, a chamada `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou**: semântica de default do Python. A docstring promete só os movimentos desta chamada.

ACHADO 1.14 · impeditivo · loja/precos.py:11
- **Resumo**: os retornos de `subtotal` estão trocados em relação à docstring: a tupla sai no caminho padrão (arredondado), o que quebra o chamador existente.
- **Cenário de falha concreto**: `fatura.valor_da_fatura(itens)` faz `round(tupla, 2)` e levanta `TypeError` para qualquer entrada.
- **Como você verificou**: o grep mostra a chamada em `loja/fatura.py:5`. A versão removida no diff devolvia um número, e a linha 8 diz que a tupla é do modo sem arredondar. Os chamadores que usam `[0]` precisam ser ajustados junto.

ACHADO 1.15 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` trata o percentual 0 como campo ausente.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` retorna 10 e dá desconto a um cupom só de registro.
- **Como você verificou**: a docstring distingue os dois casos, então o correto é `cupom.get("percentual", 10)`.

ACHADO 1.16 · impeditivo · loja/precos.py:24
- **Resumo**: `frete` usa `>` onde a regra é "a partir de".
- **Cenário de falha concreto**: `frete(200.0)` retorna 25.0 em vez de 0.0.
- **Como você verificou**: comparação com a docstring e o nome `FRETE_GRATIS_A_PARTIR`.

ACHADO 1.17 · impeditivo · loja/precos.py:33
- **Resumo**: `parcelas` repete o valor arredondado e não distribui o resto.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três vezes 33.33, que somam 99.99.
- **Como você verificou**: cálculo direto das linhas 33-34, contra a promessa de soma exata.

ACHADO 1.18 · impeditivo · loja/precos.py:42
- **Resumo**: `le_quantidade` transforma texto inválido em 0.
- **Cenário de falha concreto**: `le_quantidade("abc")` retorna 0 em vez de erro. O `except Exception` também engole o `AttributeError` de `None`.
- **Como você verificou**: a docstring diz "texto inválido é erro".

ACHADO 1.19 · impeditivo · loja/relatorio.py:8
- **Resumo**: `atrasados` usa `timedelta.seconds`, que exclui os dias e nunca passa de 86399.
- **Cenário de falha concreto**: um pedido não pago criado há 2 dias não aparece, e a função sempre retorna lista vazia.
- **Como você verificou**: o intervalo de `.seconds` torna `> 86400` impossível. O correto é `total_seconds()` ou comparar com `timedelta(hours=24)`.

ACHADO 1.20 · impeditivo · loja/relatorio.py:14
- **Resumo**: `resumo` indexa com `[0]` o retorno de `subtotal(..., arredonda=False)`, que é um `float`.
- **Cenário de falha concreto**: qualquer lista com um pedido pago levanta `TypeError: 'float' object is not subscriptable`.
- **Como você verificou**: `loja/precos.py:10-11` retorna `valor` puro. A correção precisa ser coordenada com a do achado 1.14.

ACHADO 1.21 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido na soma e depois contado já esgotado.
- **Cenário de falha concreto**: mesmo corrigido o `[0]`, uma lista com pedidos pagos devolve `quantidade: 0`.
- **Como você verificou**: `pagos` é uma expressão geradora (linha 13), iterada nas linhas 14 e 15.

ACHADO 1.22 · impeditivo · loja/relatorio.py:21
- **Resumo**: `maiores` ordena pela representação em texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]`.
- **Como você verificou**: a ordem lexicográfica decrescente de "9", "2", "100", "10" contraria a docstring.

ACHADO 1.23 · impeditivo · loja/relatorio.py:26
- **Resumo**: `pagina` calcula o início como se a primeira página fosse a 0.
- **Cenário de falha concreto**: `pagina(list(range(50)), 1)` começa no item 20 e pula os 20 primeiros.
- **Como você verificou**: a docstring diz que a primeira é a 1, então o início é `(numero - 1) * tamanho`.

ACHADO 1.24 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência, e todas usam a última taxa.
- **Cenário de falha concreto**: com `{"a": 0.1, "b": 0.5}`, `d["a"](100)` retorna 50 em vez de 90.
- **Como você verificou**: closure de ligação tardia na compreensão, sem `taxa=taxa`.

ACHADO 1.25 · impeditivo · loja/relatorio.py:40
- **Resumo**: `media_dos_pagos` usa divisão inteira e trunca a média.
- **Cenário de falha concreto**: pedidos pagos de 1.0 e 2.0 resultam em 1.0 em vez de 1.5.
- **Como você verificou**: o operador da linha 40 é `//`, e a docstring pede a média.

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
