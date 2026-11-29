Não consegui executar nada: os comandos para rodar o script de verificação ficaram presos em aprovação e não encontrei outro jeito de rodar código aqui. Por isso verifiquei cada candidato lendo o código, pela semântica do Python e pelo `grep` dos chamadores. Não verifiquei nenhum deles rodando código. O único arquivo que criei foi um script que não chegou a ser gravado. O repositório não foi alterado.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo:** `subtotal` devolve o contrário do que a docstring diz. Com `arredonda=True` (o padrão) ele devolve uma tupla `(valor, unidades)`, e com `arredonda=False` devolve um float puro.
- **Cenário de falha concreto:** `loja/fatura.py:5` faz `round(precos.subtotal(itens), 2)`, o que vira `round(tuple, 2)` e lança `TypeError`. Em `relatorio.py:14`, `subtotal(p.itens, arredonda=False)[0]` tenta indexar um float, também `TypeError`. Assim `resumo` quebra sempre que há algum pedido pago.
- **Como você verificou:** `grep` de `subtotal` mostra 4 chamadores. `fatura.py` (fora do diff) ainda espera um número, e a linha 11 devolve `valor` sem tupla. Não rodei.

ACHADO 1.2 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache de `cotacao` usa só o `sku` como chave e ignora `tabela` e `base`.
- **Cenário de falha concreto:** `cotacao("a", 100, "varejo")` dá 100.0. Depois disso, `cotacao("a", 100, "atacado")` também dá 100.0, quando deveria dar 80.0. Um preço novo de `base` também nunca é aplicado.
- **Como você verificou:** lendo o código: a condição é `if sku not in _cotacoes` e o valor guardado é devolvido sem olhar a tabela.

ACHADO 1.3 · impeditivo · loja/caixa.py:20
- **Resumo:** `limpa_zerados` apaga chaves do dict enquanto o percorre.
- **Cenário de falha concreto:** `limpa_zerados({"a": 0, "b": 1})` lança `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** é a semântica do CPython 3: `del` durante `for sku in saldo` invalida o iterador.

ACHADO 1.4 · impeditivo · loja/caixa.py:28
- **Resumo:** `CEP.match` só confere o começo do texto, então aceita sobras no fim.
- **Cenário de falha concreto:** `cep_valido("12345-6789")` e `cep_valido("12345-000abc")` dão `True`. Tinha que ser `fullmatch`.
- **Como você verificou:** `re.match` só ancora no início, e o padrão não tem `$`.

ACHADO 1.5 · impeditivo · loja/caixa.py:33
- **Resumo:** `sem_cancelados` faz `list.remove` durante a iteração e pula o elemento seguinte.
- **Cenário de falha concreto:** com dois cancelados seguidos `[c1, c2, ok]`, o resultado é `[c2, ok]`: `c2` continua na lista.
- **Como você verificou:** o índice do iterador avança enquanto a lista encolhe. É o comportamento padrão de `list`.

ACHADO 1.6 · impeditivo · loja/caixa.py:39
- **Resumo:** `emitido=datetime.now()` é calculado uma vez só, quando o módulo é importado.
- **Cenário de falha concreto:** todo recibo emitido sem passar `emitido` sai com o horário de início do processo, e não com o da emissão.
- **Como você verificou:** valores padrão de argumento são avaliados quando o `def` roda.

ACHADO 1.7 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara floats com `==`.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` dá `False`, porque `0.30000000000000004 != 0.3`. Um pedido pago integralmente aparece como não quitado.
- **Como você verificou:** é o comportamento do IEEE 754. Não há arredondamento nem tolerância.

ACHADO 1.8 · impeditivo · loja/caixa.py:53
- **Resumo:** `Cliente` define `__eq__` sem `__hash__`, então suas instâncias não podem ser usadas como chave de hash. Por isso `clientes_unicos` (linha 58) sempre quebra.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` lança `TypeError: unhashable type: 'Cliente'`.
- **Como você verificou:** quando uma classe define `__eq__`, o Python 3 põe `__hash__ = None` automaticamente.

ACHADO 1.9 · impeditivo · loja/caixa.py:64
- **Resumo:** `dict(config)` faz uma cópia rasa, então `nova["tabelas"]` é o mesmo objeto do original. Isso contradiz a docstring, que diz que a original não muda.
- **Cenário de falha concreto:** `com_acrescimo(cfg, "varejo", 1.2)` muda `cfg["tabelas"]["varejo"]` para 1.2.
- **Como você verificou:** `dict()` só copia o primeiro nível; os valores aninhados continuam compartilhados.

ACHADO 1.10 · impeditivo · loja/caixa.py:70
- **Resumo:** `zip` corta na sequência mais curta, então entregas faltando passam sem ser notadas.
- **Cenário de falha concreto:** para 2 itens pedidos e `entregues=[1]` (com o 1º item batendo), o resultado é `True`, mas o 2º item nem foi entregue.
- **Como você verificou:** `zip` sem `strict=True` para no menor iterável, e não há checagem de tamanho.

ACHADO 1.11 · impeditivo · loja/caixa.py:75
- **Resumo:** o arquivo é aberto com `"w"` em vez de `"a"`, então cada venda apaga o livro do dia.
- **Cenário de falha concreto:** depois de duas chamadas a `registra_venda`, o arquivo tem só a última venda, quando a docstring promete acrescentar.
- **Como você verificou:** o modo `"w"` trunca o arquivo ao abrir.

ACHADO 1.12 · impeditivo · loja/estoque.py:12
- **Resumo:** `reserva` desconta item a item e só lança a exceção ao chegar no que falta. Com isso não é "tudo ou nada" como diz a docstring.
- **Cenário de falha concreto:** com `saldo={"a": 5, "b": 0}` e itens `[a×2, b×1]`, sai `SemEstoque("b")`, mas `saldo["a"]` já caiu para 3.
- **Como você verificou:** lendo o laço, o desconto da linha 15 acontece antes de os itens seguintes serem checados.

ACHADO 1.13 · impeditivo · loja/estoque.py:19
- **Resumo:** o padrão mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto:** `historico("a", 1)` e depois `historico("b", 2)` faz a segunda devolver `[("a", 1), ("b", 2)]`, mas a docstring diz que só deveria ter os movimentos desta chamada.
- **Como você verificou:** o padrão é avaliado uma vez, quando o `def` roda.

ACHADO 1.14 · impeditivo · loja/precos.py:19
- **Resumo:** `or 10` trata o percentual 0 como ausente.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})` dá 10, mas a docstring diz que 0 é um cupom só de registro. Isso vira um desconto indevido de 10%.
- **Como você verificou:** `0` é falsy, então `0 or 10` dá 10.

ACHADO 1.15 · impeditivo · loja/precos.py:24
- **Resumo:** a docstring diz "a partir de", mas a condição usa `>`.
- **Cenário de falha concreto:** `frete(200.0)` cobra 25.0 quando deveria ser grátis.
- **Como você verificou:** comparando a docstring com o operador: o certo seria `>=`.

ACHADO 1.16 · impeditivo · loja/precos.py:33
- **Resumo:** as parcelas são todas iguais e arredondadas, então a soma não fecha o total.
- **Cenário de falha concreto:** `parcelas(100, 3)` dá `[33.33] * 3`, que soma 99.99, quando a docstring promete a soma exata. Falta jogar o resíduo para uma das parcelas.
- **Como você verificou:** fazendo a conta: 100/3 arredondado para 2 casas dá 33.33, vezes 3 dá 99.99.

ACHADO 1.17 · impeditivo · loja/precos.py:41
- **Resumo:** um texto inválido devolve 0 em vez de levantar erro, ao contrário do que a docstring diz. Além disso, `except Exception` é amplo demais.
- **Cenário de falha concreto:** `le_quantidade("abc")` dá 0, um valor aceito em silêncio. `le_quantidade(None)` também dá 0, porque o `AttributeError` é engolido.
- **Como você verificou:** lendo o código, o ramo `except` faz `return 0`.

ACHADO 1.18 · impeditivo · loja/relatorio.py:8
- **Resumo:** `timedelta.seconds` vai só de 0 a 86399 e ignora os dias, então `> 86400` nunca é verdade.
- **Cenário de falha concreto:** um pedido não pago criado há 2 dias não aparece. `atrasados` sempre devolve `[]`. O certo é `total_seconds()`.
- **Como você verificou:** pela definição de `datetime.timedelta`: `.seconds` é só a parte de segundos, sem os dias.

ACHADO 1.19 · impeditivo · loja/relatorio.py:15
- **Resumo:** o gerador `pagos` é consumido pelo `sum` da linha 14, então `len(list(pagos))` dá sempre 0.
- **Cenário de falha concreto:** mesmo corrigindo o 1.1, `resumo([pedido_pago])` devolve `quantidade: 0`.
- **Como você verificou:** um gerador só pode ser percorrido uma vez, e ele é reaproveitado na linha 15.

ACHADO 1.20 · impeditivo · loja/relatorio.py:21
- **Resumo:** `key=str` ordena em ordem lexicográfica, não numérica.
- **Cenário de falha concreto:** `maiores([9, 10, 100])` dá `[9, 100, 10]`.
- **Como você verificou:** como texto, "9" > "100" > "10".

ACHADO 1.21 · impeditivo · loja/relatorio.py:26
- **Resumo:** a página começa em 1, mas a conta usa `numero * tamanho`, então fica deslocada uma página.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` devolve os itens 20–39, e a primeira página (0–19) nunca aparece.
- **Como você verificou:** a docstring diz que a primeira é a 1, então o certo é `(numero - 1) * tamanho`.

ACHADO 1.22 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas criadas no laço guardam a variável `taxa`, não o valor dela, e todas acabam usando a taxa da última faixa.
- **Cenário de falha concreto:** com `descontos_por_faixa({"a": 0.1, "b": 0.5})`, `["a"](100)` dá 50.0 em vez de 90.0.
- **Como você verificou:** as variáveis livres de uma closure são resolvidas na chamada, não na criação.

ACHADO 1.23 · impeditivo · loja/relatorio.py:40
- **Resumo:** `//` é divisão inteira (arredonda para baixo), então a média perde a parte fracionária.
- **Cenário de falha concreto:** com valores `[10.0, 15.0]`, a média sai 12.0 em vez de 12.5.
- **Como você verificou:** `//` aplica floor também em float.

REVISÃO · ângulo 1 · achados: 23 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
