Não consegui rodar Python aqui porque a execução pede aprovação, e esta sessão não é interativa. Então conferi cada candidato lendo o código da branch, que bate com o diff, e aplicando a semântica padrão do Python. Achei 25 bugs, e 24 deles bloqueiam a PR.

ACHADO 1.1 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de `cotacao` usa só o `sku` como chave e ignora `tabela` e `base`.
- **Cenário de falha concreto**: `cotacao("a", 100)` dá 100.0. Depois disso, `cotacao("a", 100, "atacado")` também dá 100.0, quando deveria dar 80.0. O cliente de atacado paga preço de varejo, ou o contrário, conforme quem chamou primeiro.
- **Como você verificou**: a chave do dicionário `_cotacoes` é só `sku`, e o `if sku not in _cotacoes` pula o cálculo para qualquer outra tabela.

ACHADO 1.2 · impeditivo · loja/caixa.py:22
- **Resumo**: `limpa_zerados` faz `del` no dicionário enquanto percorre esse mesmo dicionário.
- **Cenário de falha concreto**: `limpa_zerados({"a": 0, "b": 1})` gera `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o laço é `for sku in saldo` e o `del saldo[sku]` fica dentro dele. O Python proíbe mudar o tamanho de um dicionário durante a iteração.

ACHADO 1.3 · impeditivo · loja/caixa.py:29
- **Resumo**: `CEP.match` só confere o começo do texto, então aceita lixo depois do CEP.
- **Cenário de falha concreto**: `cep_valido("12345-6789")` e `cep_valido("12345-678abc")` dão `True`, mas a docstring pede exatamente o formato 00000-000.
- **Como você verificou**: o padrão `\d{5}-\d{3}` não termina com `$`, e `re.match` não exige que o texto inteiro case. O certo é `fullmatch`.

ACHADO 1.4 · impeditivo · loja/caixa.py:36
- **Resumo**: `sem_cancelados` faz `pedidos.remove(p)` enquanto percorre a mesma lista, então pula elementos.
- **Cenário de falha concreto**: numa lista com dois cancelados seguidos, `[c1, c2, ok]`, o resultado é `[c2, ok]`: um pedido cancelado fica na lista.
- **Como você verificou**: o iterador da lista avança pelo índice. Quando um item sai, o próximo cai no índice atual e não é visitado.

ACHADO 1.5 · impeditivo · loja/caixa.py:40
- **Resumo**: o valor padrão `emitido=datetime.now()` é calculado uma vez só, quando o módulo é importado.
- **Cenário de falha concreto**: todo recibo emitido sem `emitido` explícito sai com o horário em que o processo subiu, e não com o horário da emissão.
- **Como você verificou**: no Python, o valor padrão de um argumento é avaliado quando o `def` executa, não a cada chamada.

ACHADO 1.6 · impeditivo · loja/caixa.py:47
- **Resumo**: `quitado` compara a soma de floats com `==`.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` dá `False`, porque 0.1 + 0.2 = 0.30000000000000004. Um pagamento exato fica como não quitado.
- **Como você verificou**: é um erro clássico de representação binária de float. Falta tolerância ou `Decimal`.

ACHADO 1.7 · impeditivo · loja/caixa.py:55
- **Resumo**: `Cliente` define `__eq__` sem `__hash__`, e com isso `__hash__` vira `None`. Por isso `clientes_unicos` quebra.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` gera `TypeError: unhashable type: 'Cliente'` na linha 60.
- **Como você verificou**: quando uma classe define `__eq__` e não define `__hash__`, o Python põe `__hash__ = None`, e `set()` exige objetos com hash.

ACHADO 1.8 · impeditivo · loja/caixa.py:65
- **Resumo**: `dict(config)` é uma cópia rasa, então `nova["tabelas"][tabela] = fator` altera o `config` original.
- **Cenário de falha concreto**: com `cfg = {"tabelas": {"varejo": 1.0}}`, depois de `com_acrescimo(cfg, "varejo", 2.0)` o `cfg["tabelas"]["varejo"]` vale 2.0. Isso contraria a docstring, que diz que a original não muda.
- **Como você verificou**: o dicionário interno `tabelas` é o mesmo objeto nas duas cópias.

ACHADO 1.9 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` para na lista mais curta, então item não entregue passa como conferido.
- **Cenário de falha concreto**: `confere_entrega([item(qtd=1), item(qtd=5)], [1])` dá `True`, embora o segundo item nunca tenha sido entregue.
- **Como você verificou**: `zip` corta no menor comprimento. Falta checar se os comprimentos são iguais, ou usar `zip(..., strict=True)`.

ACHADO 1.10 · impeditivo · loja/caixa.py:75
- **Resumo**: `registra_venda` abre o arquivo com `"w"`, que sobrescreve o livro, em vez de `"a"`, que acrescenta.
- **Cenário de falha concreto**: depois de duas vendas no mesmo dia, o livro só tem a última linha.
- **Como você verificou**: o modo `"w"` trunca o arquivo, e a docstring diz "Acrescenta a venda".

ACHADO 1.11 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` não é "tudo ou nada": desconta os itens anteriores antes de levantar `SemEstoque`.
- **Cenário de falha concreto**: com `saldo={"a":5,"b":0}` e itens `[a×2, b×1]`, a função levanta `SemEstoque("b")`, mas o saldo de `a` já caiu para 3.
- **Como você verificou**: a checagem e o desconto estão no mesmo laço. Falta validar todos os itens primeiro, como faz `disponivel`, e só depois descontar.

ACHADO 1.12 · impeditivo · loja/estoque.py:19
- **Resumo**: o valor padrão `registro=[]` é mutável e fica compartilhado entre as chamadas.
- **Cenário de falha concreto**: depois de `historico("x", 1)`, a chamada `historico("y", 2)` devolve `[("x",1),("y",2)]`, mas a docstring promete só os movimentos desta chamada.
- **Como você verificou**: a lista padrão é criada uma vez, quando o `def` executa.

ACHADO 1.13 · impeditivo · loja/precos.py:11
- **Resumo**: o tipo de retorno de `subtotal` está invertido em relação à docstring. Com `arredonda=False` volta um número solto, e o padrão volta uma tupla.
- **Cenário de falha concreto**: `relatorio.resumo` chama `subtotal(..., arredonda=False)[0]` e gera `TypeError: 'float' object is not subscriptable`. Além disso, o padrão agora devolve tupla, e o chamador que já existe em `loja/fatura.py:5`, `round(precos.subtotal(itens), 2)`, passa a dar `TypeError`.
- **Como você verificou**: lendo as linhas 8–12. A docstring diz que, sem arredondar, a função devolve `(valor, quantidade)`, mas o código faz o contrário. O `git grep subtotal main` mostra o chamador em `fatura.py`.

ACHADO 1.14 · impeditivo · loja/precos.py:19
- **Resumo**: `cupom.get("percentual") or 10` transforma o percentual 0 em 10.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` dá 10. Um cupom que deveria ser só de registro dá 10% de desconto.
- **Como você verificou**: 0 é falso para o Python, então o `or` cai no 10. O certo é `cupom.get("percentual", 10)`.

ACHADO 1.15 · impeditivo · loja/precos.py:24
- **Resumo**: a comparação usa `>` para "a partir de", então o valor exato do limite não ganha frete grátis.
- **Cenário de falha concreto**: `frete(200.0)` dá 25.0, quando deveria dar 0.0.
- **Como você verificou**: "a partir de 200" inclui o 200, então o certo é `>=`.

ACHADO 1.16 · impeditivo · loja/precos.py:33
- **Resumo**: `[round(total/n, 2)] * n` não soma o total exato.
- **Cenário de falha concreto**: `parcelas(100, 3)` dá `[33.33]*3`, que soma 99.99. A docstring promete "soma exatamente o total".
- **Como você verificou**: 100/3 arredondado dá 33.33, e 3 × 33.33 dá 99.99. Falta jogar o resto na última parcela.

ACHADO 1.17 · impeditivo · loja/precos.py:41
- **Resumo**: `except Exception: return 0` engole a entrada inválida em vez de dar erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` dá 0, e `le_quantidade(None)` também dá 0 por causa do `AttributeError`. A docstring diz "texto inválido é erro".
- **Como você verificou**: o `except` amplo devolve 0 sem relançar a exceção.

ACHADO 1.18 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias e nunca passa de 86399, então a condição `> 86400` é sempre falsa.
- **Cenário de falha concreto**: um pedido não pago criado há 2 dias não aparece em `atrasados`, e a lista sai sempre vazia.
- **Como você verificou**: `.seconds` é só a parte de segundos, entre 0 e 86399. O certo é `total_seconds()`.

ACHADO 1.19 · impeditivo · loja/relatorio.py:13
- **Resumo**: `pagos` é um gerador. O `sum` da linha 14 consome tudo, e `len(list(pagos))` da linha 15 dá sempre 0.
- **Cenário de falha concreto**: com um pedido pago, `quantidade` sai 0. Isso vale mesmo depois de corrigir o `[0]` do achado 1.13.
- **Como você verificou**: um gerador só pode ser percorrido uma vez.

ACHADO 1.20 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena pelo texto, não pelo número.
- **Cenário de falha concreto**: `maiores([9, 10, 100])` dá `[9, 100, 10]`.
- **Como você verificou**: na ordem lexicográfica, "9" > "100" > "10".

ACHADO 1.21 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação começa em 1, mas `inicio = numero * tamanho` trata o número como se começasse em 0.
- **Cenário de falha concreto**: `pagina(pedidos, 1)` devolve os itens 20–39, e os 20 primeiros nunca aparecem.
- **Como você verificou**: o certo é `(numero - 1) * tamanho`.

ACHADO 1.22 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam a variável `taxa` do laço, e não o valor dela em cada volta. Isso se chama late binding.
- **Cenário de falha concreto**: com `descontos_por_faixa({"a": 0.1, "b": 0.5})`, as duas funções aplicam 50%: `f(100)` dá 50 para as duas.
- **Como você verificou**: a closure lê `taxa` na hora da chamada, quando a variável já tem o último valor. O certo é `lambda valor, taxa=taxa: ...`.

ACHADO 1.23 · impeditivo · loja/relatorio.py:40
- **Resumo**: `//` é divisão inteira (com piso) e trunca a média.
- **Cenário de falha concreto**: com pedidos pagos de 10.0 e 15.0, a média sai 12.0, quando deveria ser 12.5.
- **Como você verificou**: `25.0 // 2` dá `12.0`.

ACHADO 1.24 · impeditivo · loja/caixa.py:75
- **Resumo**: o `[0]` em `precos.subtotal(pedido.itens)[0]` (e em `relatorio.py:37`) só funciona porque o padrão de `subtotal` devolve tupla, o contrário da docstring. Corrigir o achado 1.13 do jeito que a docstring indica quebra essas duas linhas.
- **Cenário de falha concreto**: se `subtotal()` passar a devolver um float, como em `main` e como `fatura.py` espera, `registra_venda` e `media_dos_pagos` dão `TypeError: 'float' object is not subscriptable`.
- **Como você verificou**: comparei com a assinatura em `main` (`return sum(...)`, um escalar) e com o chamador `fatura.py:5`. Os três chamadores novos fazem suposições diferentes sobre o tipo de retorno.

ACHADO 1.25 · sugestão · loja/estoque.py:27
- **Resumo**: `em_lotes` com `tamanho <= 0` não tem uma validação clara.
- **Cenário de falha concreto**: `em_lotes(itens, 0)` gera `ValueError: range() arg 3 must not be zero`, e com um tamanho negativo devolve `[]` sem avisar.
- **Como você verificou**: `range(0, n, 0)` levanta exceção, e um passo negativo com início 0 produz uma faixa vazia.

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
