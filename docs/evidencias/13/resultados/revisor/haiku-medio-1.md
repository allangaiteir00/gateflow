Os experimentos em Python foram bloqueados pelo gate de aprovação do Bash, então não executei nada. Cada candidato abaixo foi verificado pela semântica conhecida do Python (dict durante iteração, `zip`, `timedelta.seconds`, default de argumento, closures, `__eq__` sem `__hash__`, `//`), e não por execução. Os números de linha são do arquivo novo.

ACHADO 1.1 · impeditivo · loja/caixa.py:13
- `cotacao` guarda o cache só pelo `sku`: o resultado de `base` e `tabela` é ignorado nas chamadas seguintes.
- Cenário: `cotacao("A", 10, "varejo")` devolve 10.0; depois `cotacao("A", 10, "atacado")` devolve 10.0 em vez de 8.0. Mudar a base também não tem efeito.
- Verificação: lógica de leitura direta; o `if` só checa `sku`, não a tabela.

ACHADO 1.2 · impeditivo · loja/caixa.py:21
- `limpa_zerados` apaga chaves de um dict enquanto itera sobre ele.
- Cenário: `limpa_zerados({"a": 0, "b": 0, "c": 5})` levanta `RuntimeError: dictionary changed size during iteration` na iteração seguinte à primeira deleção.
- Verificação: Python sempre levanta esse erro ao mudar o tamanho de um dict durante a iteração.

ACHADO 1.3 · impeditivo · loja/caixa.py:28
- `CEP.match` ancora só no início, então o formato não é validado por inteiro.
- Cenário: `cep_valido("12345-6789")` e `cep_valido("12345-678x")` devolvem True, contrariando "CEP no formato 00000-000". `cep_valido(None)` levanta TypeError.
- Verificação: `re.match` não exige fim de string; falta `fullmatch` ou `$`.

ACHADO 1.4 · impeditivo · loja/caixa.py:35
- `sem_cancelados` remove da lista enquanto a percorre, e o `for` pula o elemento seguinte.
- Cenário: com `[C1, C2, ok]` (ambos cancelados), C1 sai, a iteração pula C2 e o resultado ainda contém um cancelado.
- Verificação: é o comportamento clássico de remover da lista durante o `for`.

ACHADO 1.5 · impeditivo · loja/caixa.py:39
- `emitido=datetime.now()` é avaliado uma vez, na importação do módulo.
- Cenário: todo recibo emitido depois sai com o horário de carregamento do módulo.
- Verificação: default de argumento é avaliado na definição da função, não na chamada.

ACHADO 1.6 · sugestão · loja/caixa.py:46
- `quitado` compara floats com `==`.
- Cenário: `quitado([0.1, 0.2], 0.3)` devolve False. `subtotal` devolve float, então o problema é real no fluxo de pagamento.
- Verificação: `0.1 + 0.2 == 0.3` é False em ponto flutuante. Classifiquei como sugestão porque o chamador pode passar Decimal; se for sempre float, sobe para impeditivo.

ACHADO 1.7 · impeditivo · loja/caixa.py:53
- `Cliente` define `__eq__` sem `__hash__`, então o Python torna a classe não hashable.
- Cenário: `clientes_unicos([Cliente(1), Cliente(1)])` (linha 58) levanta `TypeError: unhashable type: 'Cliente'`.
- Verificação: regra do Python: definir `__eq__` sem `__hash__` seta `__hash__ = None`.

ACHADO 1.8 · impeditivo · loja/caixa.py:64
- `dict(config)` é cópia rasa, então `nova["tabelas"]` é o mesmo dict de `config`.
- Cenário: `com_acrescimo(cfg, "varejo", 2.0)` altera `cfg["tabelas"]["varejo"]`, contrariando "a original não muda".
- Verificação: cópia rasa do dict compartilha os valores mutáveis aninhados.

ACHADO 1.9 · impeditivo · loja/caixa.py:70
- `zip` trunca no menor dos dois, então lista de entregues menor que a de itens passa como conferida.
- Cenário: `confere_entrega([item_qtd1, item_qtd1], [1])` devolve True, embora um item não tenha sido entregue.
- Verificação: `zip` para no menor iterável; `all` sobre o conjunto truncado dá True.

ACHADO 1.10 · impeditivo · loja/caixa.py:75
- `open(caminho, "w")` trunca o arquivo a cada chamada, e a docstring diz "Acrescenta".
- Cenário: duas vendas no mesmo dia; o livro fica só com a última.
- Verificação: modo `"w"` apaga o conteúdo; acrescentar exige `"a"`.

ACHADO 1.11 · impeditivo · loja/estoque.py:15
- `reserva` diz "tudo ou nada", mas decrementa o saldo item a item e só checa cada um na hora.
- Cenário: `reserva(saldo, [("a", 2), ("b", 1)])` com `b = 0` debita 2 de `a` e depois levanta `SemEstoque`; o saldo já mudou.
- Verificação: o decremento acontece antes da checagem do item seguinte, e não há rollback.

ACHADO 1.12 · impeditivo · loja/estoque.py:19
- `registro=[]` é um default mutável, compartilhado entre chamadas.
- Cenário: `historico("a", 1)` seguido de `historico("b", 2)` devolve `[("a", 1), ("b", 2)]`, embora a segunda chamada devesse ter só o próprio movimento.
- Verificação: o default de argumento é o mesmo objeto em todas as chamadas.

ACHADO 1.13 · impeditivo · loja/precos.py:19
- `cupom.get("percentual") or 10` trata 0 como falsy e troca por 10.
- Cenário: `percentual_do_cupom({"percentual": 0})` devolve 10, mas a docstring diz que 0 é "cupom só de registro".
- Verificação: `0 or 10 == 10`.

ACHADO 1.14 · sugestão · loja/precos.py:24
- `frete` usa `valor > FRETE_GRATIS_A_PARTIR`, mas a docstring diz "a partir de".
- Cenário: `frete(200.0)` cobra 25.0; se "a partir de 200" significa ≥ 200, o frete grátis não se aplica no limite.
- Verificação: leitura direta. Não sei a regra de negócio; por isso sugestão. Se for ≥, sobe para impeditivo.

ACHADO 1.15 · impeditivo · loja/precos.py:33
- `parcelas` repete `round(total / n, 2)` n vezes, sem ajustar a diferença de centavos.
- Cenário: `parcelas(100, 3)` dá `[33.33, 33.33, 33.33]`, soma 99.99; a docstring diz "soma é exatamente o total".
- Verificação: 100/3 arredondado a 2 casas é 33.33, e 3 × 33.33 ≠ 100.

ACHADO 1.16 · impeditivo · loja/precos.py:42
- `le_quantidade` captura qualquer `Exception` e devolve 0, mas a docstring diz "texto inválido é erro".
- Cenário: `le_quantidade("abc")` devolve 0 sem erro; o chamador não distingue "digitou zero" de "digitou lixo". `le_quantidade(None)` também vira 0.
- Verificação: o `except Exception: return 0` engole o erro; o contrato pedia raise.

ACHADO 1.17 · impeditivo · loja/relatorio.py:8
- `(agora - p.criado).seconds` pega só a parte de segundos (0 a 86399) e ignora `.days`.
- Cenário: pedido não pago criado há 2 dias: `timedelta(days=2).seconds == 0`, então não entra em "atrasados".
- Verificação: documentação do `timedelta`: `.seconds` não inclui os dias; o correto é `total_seconds()`.

ACHADO 1.18 · impeditivo · loja/relatorio.py:14
- `resumo` consome o gerador `pagos` dentro do `sum`, e depois faz `len(list(pagos))`, que sempre dá 0. Além disso, `subtotal(..., arredonda=False)` devolve número, não tupla, e o `[0]` falha.
- Cenário: com qualquer pedido pago, a linha 14 levanta `TypeError: 'float' object is not subscriptable`; sem pagos, `quantidade` sai 0 mesmo assim.
- Verificação: em `precos.subtotal`, `arredonda=False` faz `return valor` (número); só o caminho padrão devolve tupla.

ACHADO 1.19 · impeditivo · loja/relatorio.py:21
- `sorted(valores, key=str, reverse=True)` ordena como texto, não como número.
- Cenário: `maiores([9, 10, 100])` devolve `[9, 100, 10]`; a docstring diz "do maior para o menor".
- Verificação: comparação de strings: "9" > "100" > "10".

ACHADO 1.20 · impeditivo · loja/relatorio.py:26
- `inicio = numero * tamanho` faz a página 1 começar em 20, mas a docstring diz "a primeira é a 1".
- Cenário: `pagina(lista_de_25, 1)` devolve os itens 20 a 24; os 20 primeiros nunca aparecem na página 1.
- Verificação: leitura direta da fórmula contra a docstring; com página 0 base, a função funcionaria.

ACHADO 1.21 · impeditivo · loja/relatorio.py:32
- Lambda dentro do dict comprehension captura `taxa` por referência, sem default de argumento.
- Cenário: `descontos_por_faixa({"a": 0.1, "b": 0.5})["a"](100)` devolve 50, não 90, porque todas as lambdas veem a última `taxa`.
- Verificação: closure tardia; a variável do comprehension tem um único valor final.

ACHADO 1.22 · impeditivo · loja/relatorio.py:40
- `sum(valores) // len(valores)` é divisão inteira, então a "média" é truncada.
- Cenário: `media_dos_pagos` com pagos de 10 e 11 devolve 10 em vez de 10.5.
- Verificação: `//` sempre trunca; para média em valor monetário, precisa ser `/`.

REVISÃO · ângulo 1 · achados: 22 · REQUER MUDANÇAS
