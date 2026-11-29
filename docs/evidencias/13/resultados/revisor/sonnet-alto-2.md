Estou fechando a revisão só por leitura: a execução do Python exigiu aprovação e não rodou. Nenhum cenário abaixo foi executado; todos foram rastreados no código (`loja/` inteira, incluindo `fatura.py` e `modelos.py`).

ACHADO 1.1 · impeditivo · loja/precos.py:11
- **Resumo:** `subtotal` faz o contrário da docstring: com `arredonda=False` devolve só o valor, e no padrão devolve a tupla `(valor, unidades)`.
- **Cenário de falha concreto:** `fatura.valor_da_fatura(itens)` executa `round(tupla, 2)` e `relatorio.resumo` com um pedido pago executa `valor[0]` sobre um número; ambos levantam `TypeError`.
- **Como você verificou:** li as linhas 7-13 e os quatro chamadores. `registra_venda` e `media_dos_pagos` usam `[0]` no padrão, então a correção precisa ajustar os chamadores junto.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo:** `or 10` troca o percentual 0 por 10.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})` devolve 10, dando desconto em um cupom só de registro.
- **Como você verificou:** `0 or 10` é 10; a docstring exige 0. Só a ausência do campo deveria valer 10.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo:** o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto:** `frete(200.0)` devolve 25.0.
- **Como você verificou:** comparei com a docstring e o nome `FRETE_GRATIS_A_PARTIR`, que incluem o limite.

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo:** `parcelas` repete o valor arredondado e perde ou sobra centavos.
- **Cenário de falha concreto:** `parcelas(100, 3)` devolve três vezes 33.33, que soma 99.99.
- **Como você verificou:** calculei as linhas 33-34 contra a promessa de soma exata; não há ajuste do resto.

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo:** texto inválido vira quantidade 0 em vez de erro.
- **Cenário de falha concreto:** `le_quantidade("abc")` devolve 0 e o chamador não distingue isso de um zero digitado.
- **Como você verificou:** o `except Exception` das linhas 41-42 engole o `ValueError` do `int`, contra a docstring "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/estoque.py:13
- **Resumo:** `reserva` baixa o saldo item a item, então uma falta no meio deixa uma reserva parcial.
- **Cenário de falha concreto:** saldo `{a: 5, b: 0}` e pedido de 2 `a` e 1 `b`: levanta `SemEstoque("b")`, mas `a` já ficou em 3.
- **Como você verificou:** rastreei o laço das linhas 12-15; não há validação prévia nem reversão, apesar do "tudo ou nada".

ACHADO 1.7 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` não soma linhas repetidas do mesmo sku.
- **Cenário de falha concreto:** saldo `{a: 3}` e duas linhas de 2 unidades de `a`: devolve `True`, embora o pedido peça 4.
- **Como você verificou:** cada item é comparado ao saldo inteiro, e `Pedido.itens` é uma lista que não impede repetição.

ACHADO 1.8 · impeditivo · loja/estoque.py:19
- **Resumo:** o padrão mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto:** `historico("a", 1)` seguido de `historico("b", 2)` devolve os dois movimentos na segunda chamada e altera a primeira lista.
- **Como você verificou:** o padrão é avaliado uma vez na definição e recebe `append`; a docstring promete só os movimentos desta chamada.

ACHADO 1.9 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache de cotação usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto:** `cotacao("x", 100)` e depois `cotacao("x", 100, "atacado")` devolve 100.0 em vez de 80.0; uma mudança de `base` também é ignorada.
- **Como você verificou:** rastreei as linhas 13-15; nada invalida `_cotacoes`.

ACHADO 1.10 · impeditivo · loja/caixa.py:20
- **Resumo:** `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto:** `limpa_zerados({"a": 0, "b": 1})` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** `del saldo[sku]` ocorre dentro de `for sku in saldo`, sem cópia das chaves.

ACHADO 1.11 · impeditivo · loja/caixa.py:28
- **Resumo:** `CEP.match` só ancora no início e aceita lixo no final.
- **Cenário de falha concreto:** `cep_valido("12345-6789abc")` devolve `True`.
- **Como você verificou:** o padrão da linha 6 não tem `$` e a chamada não é `fullmatch`.

ACHADO 1.12 · impeditivo · loja/caixa.py:33
- **Resumo:** `sem_cancelados` remove da lista que está percorrendo e pula elementos.
- **Cenário de falha concreto:** em `[cancelado, cancelado, ativo]`, o segundo cancelado permanece.
- **Como você verificou:** após `remove` no índice 0, o iterador avança para o índice 1, que passa a ser o pedido ativo.

ACHADO 1.13 · impeditivo · loja/caixa.py:39
- **Resumo:** `emitido=datetime.now()` é calculado uma única vez, quando a função é definida.
- **Cenário de falha concreto:** todo `recibo(pedido)` sem `emitido`, mesmo horas depois, traz o horário da importação do módulo.
- **Como você verificou:** expressões de valor padrão são avaliadas na definição; a docstring promete o horário da emissão.

ACHADO 1.14 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara somas em `float` com `==`.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma em ponto flutuante dá 0.30000000000000004; não há arredondamento nem tolerância.

ACHADO 1.15 · impeditivo · loja/caixa.py:59
- **Resumo:** `Cliente` define `__eq__` sem `__hash__`, então não pode entrar em um `set`.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou:** a classe (linhas 49-54) não restaura `__hash__`, que o Python define como `None` nesse caso.

ACHADO 1.16 · impeditivo · loja/caixa.py:64
- **Resumo:** a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto:** com `config = {"tabelas": {"varejo": 1.0}}`, aplicar o fator 2.0 também muda `config["tabelas"]["varejo"]`.
- **Como você verificou:** `dict(config)` compartilha o dicionário interno `tabelas`, alterado na linha 65.

ACHADO 1.17 · impeditivo · loja/caixa.py:72
- **Resumo:** `zip` trunca na lista menor e aprova entregas incompletas.
- **Cenário de falha concreto:** dois itens pedidos com `entregues=[]`, ou só com a primeira quantidade correta, devolvem `True`.
- **Como você verificou:** não há comparação de tamanhos nem `strict=True`.

ACHADO 1.18 · impeditivo · loja/caixa.py:77
- **Resumo:** o livro é aberto em modo `"w"` e cada venda apaga as anteriores.
- **Cenário de falha concreto:** registrar os pedidos 1 e 2 no mesmo caminho deixa só a linha do pedido 2.
- **Como você verificou:** `"w"` trunca o arquivo; a docstring diz "acrescenta".

ACHADO 1.19 · impeditivo · loja/relatorio.py:10
- **Resumo:** `.seconds` ignora os dias do intervalo e nunca passa de 86399.
- **Cenário de falha concreto:** um pedido não pago criado há 25 horas, ou há 10 dias, não aparece; a função sempre devolve lista vazia.
- **Como você verificou:** `timedelta.seconds` é apenas a fração do dia; o intervalo completo exige `total_seconds()` ou comparação com `timedelta`.

ACHADO 1.20 · impeditivo · loja/relatorio.py:15
- **Resumo:** o gerador `pagos` é consumido pela soma, e a quantidade sai sempre 0.
- **Cenário de falha concreto:** corrigido o achado 1.1, três pedidos pagos ainda resultam em `quantidade: 0`.
- **Como você verificou:** `pagos` (linha 13) é uma expressão geradora percorrida na linha 14 e novamente na 15.

ACHADO 1.21 · impeditivo · loja/relatorio.py:22
- **Resumo:** `key=str` ordena os valores como texto.
- **Cenário de falha concreto:** `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]` em vez de `[100, 10, 9]`.
- **Como você verificou:** a ordem lexicográfica decrescente é "9", "2", "100", "10".

ACHADO 1.22 · impeditivo · loja/relatorio.py:27
- **Resumo:** a paginação começa em 1, mas o índice não subtrai 1.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` devolve os itens 21 a 40 e os 20 primeiros ficam inacessíveis por páginas válidas.
- **Como você verificou:** `numero * tamanho` dá 20 para a página 1.

ACHADO 1.23 · impeditivo · loja/relatorio.py:33
- **Resumo:** as lambdas capturam `taxa` por referência e todas usam a última.
- **Cenário de falha concreto:** com faixas `{a: 0.1, b: 0.5}`, a função de `a` aplicada a 100 devolve 50.0 em vez de 90.0.
- **Como você verificou:** `taxa` é variável livre da lambda dentro da compreensão, sem vínculo como `taxa=taxa`.

ACHADO 1.24 · impeditivo · loja/relatorio.py:40
- **Resumo:** a média usa divisão inteira e descarta a fração.
- **Cenário de falha concreto:** pedidos pagos de 10.00 e 11.00 dão 10.0 em vez de 10.5.
- **Como você verificou:** `21.0 // 2` é 10.0.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
