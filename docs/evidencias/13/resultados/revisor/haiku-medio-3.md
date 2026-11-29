Não consegui rodar experimento: o Bash passou a exigir aprovação e a chamada `python -I` foi negada. Por isso, cada achado abaixo foi verificado por leitura do diff e pela semântica documentada do Python, não por execução. Os números de linha são do arquivo novo (no `+` do diff).

ACHADO 1.1 · impeditivo · loja/caixa.py:14
- **Resumo:** `cotacao` guarda em cache só pelo `sku`; `base` e `tabela` são ignorados nas chamadas seguintes.
- **Cenário de falha:** `cotacao("A", 10, "varejo")` devolve 10.0; depois `cotacao("A", 10, "atacado")` devolve 10.0 em vez de 8.0.
- **Como verifiquei:** leitura do código. O `if sku not in _cotacoes` só calcula na primeira vez. Sem execução.

ACHADO 1.2 · impeditivo · loja/caixa.py:22
- **Resumo:** `limpa_zerados` apaga chaves de um dict enquanto itera sobre ele.
- **Cenário de falha:** `limpa_zerados({"a": 0, "c": 5})` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como verifiquei:** semântica do Python: alterar o tamanho de um dict durante a iteração sempre levanta esse erro. Sem execução.

ACHADO 1.3 · impeditivo · loja/caixa.py:35
- **Resumo:** `sem_cancelados` chama `pedidos.remove(p)` dentro do `for` sobre a mesma lista, o que pula o elemento seguinte.
- **Cenário de falha:** com `[cancelado, cancelado, ativo]`, o segundo cancelado é pulado e continua na lista; a função devolve pedido cancelado.
- **Como verifiquei:** semântica de `list.remove` durante iteração (deslocamento de índices). Sem execução.

ACHADO 1.4 · impeditivo · loja/caixa.py:28
- **Resumo:** `cep_valido` usa `re.match` sem âncora de fim (`$` ou `fullmatch`), então aceita texto extra depois do CEP.
- **Cenário de falha:** `cep_valido("12345-678abc")` devolve `True`, mas a docstring diz "formato 00000-000".
- **Como verifiquei:** o padrão `\d{5}-\d{3}` não tem âncora de fim; `match` só ancora no início. Sem execução.

ACHADO 1.5 · impeditivo · loja/caixa.py:39
- **Resumo:** `emitido=datetime.now()` como default é avaliado uma vez, na importação do módulo.
- **Cenário de falha:** todo recibo emitido no mesmo processo tem o horário do import, não o da emissão.
- **Como verifiquei:** regra do Python sobre valores default de parâmetro, avaliados na definição da função. Sem execução.

ACHADO 1.6 · impeditivo · loja/caixa.py:53 e :58
- **Resumo:** `Cliente` define `__eq__` sem `__hash__`, então a classe fica não-hasheável; `clientes_unicos` usa `set()` e quebra.
- **Cenário de falha:** `clientes_unicos([Cliente("1"), Cliente("1")])` levanta `TypeError: unhashable type: 'Cliente'`.
- **Como verifiquei:** regra do Python: definir `__eq__` sem `__hash__` seta `__hash__ = None`. Sem execução.

ACHADO 1.7 · impeditivo · loja/caixa.py:64
- **Resumo:** `com_acrescimo` faz cópia rasa (`dict(config)`); `nova["tabelas"]` é o mesmo dict da original, então a alteração vaza.
- **Cenário de falha:** depois de `com_acrescimo(cfg, "atacado", 0.5)`, `cfg["tabelas"]` ganha a chave `atacado`. A docstring diz "a original não muda".
- **Como verifiquei:** `dict()` é cópia rasa, e a alteração em `nova["tabelas"][tabela]` é feita no objeto compartilhado. Sem execução.

ACHADO 1.8 · impeditivo · loja/caixa.py:70
- **Resumo:** `confere_entrega` usa `zip`, que trunca na lista mais curta.
- **Cenário de falha:** `confere_entrega([itemA(qtd 1), itemB(qtd 2)], [1])` devolve `True`, embora o item B não tenha sido entregue.
- **Como verifiquei:** semântica de `zip`, que para no menor iterável, somado ao `all` sobre os pares. Sem execução.

ACHADO 1.9 · impeditivo · loja/caixa.py:75
- **Resumo:** `registra_venda` abre o livro com modo `"w"`, que apaga o conteúdo, mas a docstring diz "Acrescenta a venda ao livro do dia".
- **Cenário de falha:** duas vendas no mesmo dia; a segunda apaga a primeira do livro.
- **Como verifiquei:** modo `"w"` do `open` trunca o arquivo; a docstring e o modo `"a"` são o contrato esperado. Sem execução.

ACHADO 1.10 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara soma de floats com `==`, sujeito a erro de ponto flutuante em valores monetários.
- **Cenário de falha:** `quitado([0.1, 0.2], 0.3)` devolve `False`, porque `0.1 + 0.2 != 0.3` em float.
- **Como verifiquei:** aritmética de ponto flutuante do IEEE 754. O `precos.py` do próprio diff já usa `Decimal` para arredondar, então a inconsistência é real. Sem execução.

ACHADO 1.11 · impeditivo · loja/estoque.py:15
- **Resumo:** `reserva` promete "tudo ou nada", mas debita item a item; se um item falhar depois, os anteriores já foram debitados.
- **Cenário de falha:** saldo `{"a": 5, "b": 0}` e pedido `[a×2, b×1]`: `a` cai para 3, depois `b` levanta `SemEstoque`, e o saldo fica alterado.
- **Como verifiquei:** leitura do loop: `saldo[i.sku] -= ...` roda antes da checagem do próximo item, e não há rollback. Sem execução.

ACHADO 1.12 · impeditivo · loja/estoque.py:19
- **Resumo:** `historico` usa lista mutável como default (`registro=[]`), que é compartilhada entre chamadas.
- **Cenário de falha:** `historico("a", 1)` seguido de `historico("b", 2)` devolve `[("a", 1), ("b", 2)]`; o estado vaza entre chamadas independentes.
- **Como verifiquei:** regra clássica do Python sobre default mutável. Sem execução.

ACHADO 1.13 · impeditivo · loja/precos.py:7 (retorno em :11 e :12)
- **Resumo:** `subtotal` mudou o tipo de retorno: com `arredonda=True` devolve tupla `(valor, qtd)`, com `arredonda=False` devolve escalar. O tipo muda conforme o flag.
- **Cenário de falha:** `relatorio.resumo` faz `subtotal(..., arredonda=False)[0]` sobre um float, o que levanta `TypeError: 'float' object is not subscriptable`. Fora do diff, `loja/fatura.py:5` faz `round(precos.subtotal(itens), 2)`, e `round` de tupla levanta `TypeError`. Esse segundo ponto é cross-file; registro aqui porque vem da mudança do mesmo hunk.
- **Como verifiquei:** leitura dos dois retornos e do uso em `relatorio.py:14` e `fatura.py:5` (a busca confirmou esses usos). Sem execução.

ACHADO 1.14 · impeditivo · loja/precos.py:19
- **Resumo:** `cupom.get("percentual") or 10` trata `0` como ausente, então o cupom com 0% vira 10%, contrariando a docstring ("0 é um cupom só de registro").
- **Cenário de falha:** `percentual_do_cupom({"percentual": 0})` devolve `10`.
- **Como verifiquei:** `0 or 10` é `10` em Python. Sem execução.

ACHADO 1.15 · impeditivo · loja/precos.py:24
- **Resumo:** `frete` usa `valor > FRETE_GRATIS_A_PARTIR`, mas a docstring diz "a partir de", que é `>=`.
- **Cenário de falha:** pedido de exatamente 200.0 paga frete de 25.0.
- **Como verifiquei:** comparação lida direto no código contra a docstring. Sem execução.

ACHADO 1.16 · impeditivo · loja/precos.py:33
- **Resumo:** `parcelas` arredonda cada parcela e repete; a soma não fecha o total, embora a docstring diga "soma é exatamente o total".
- **Cenário de falha:** `parcelas(100, 3)` devolve `[33.33, 33.33, 33.33]`, com soma 99.99.
- **Como verifiquei:** conta: `round(100/3, 2) = 33.33`, e 33.33 × 3 = 99.99. Sem execução.

ACHADO 1.17 · impeditivo · loja/precos.py:42
- **Resumo:** `le_quantidade` engole qualquer erro de conversão e devolve `0`, mas a docstring diz "texto inválido é erro".
- **Cenário de falha:** `le_quantidade("abc")` devolve `0`, e o chamador não distingue entrada inválida de quantidade zero.
- **Como verifiquei:** leitura do `except Exception: return 0` contra a docstring. Sem execução.

ACHADO 1.18 · impeditivo · loja/relatorio.py:14-15
- **Resumo:** em `resumo`, `pagos` é um gerador consumido pelo `sum(...)`; o `len(list(pagos))` depois sempre dá 0.
- **Cenário de falha:** com um pedido pago, `quantidade` sai `0`, não `1`. Além disso, o `[0]` sobre o escalar do `arredonda=False` quebra (ver 1.13).
- **Como verifiquei:** geradores só podem ser iterados uma vez. Sem execução.

ACHADO 1.19 · impeditivo · loja/relatorio.py:8
- **Resumo:** `(agora - p.criado).seconds` ignora os dias do `timedelta`; só serve o componente de segundos (0 a 86399).
- **Cenário de falha:** pedido criado há 2 dias e 1 hora tem `.seconds == 3600`, não passa no `> 86400` e não aparece em `atrasados`.
- **Como verifiquei:** documentação do `timedelta`: `.seconds` não inclui os dias; `.total_seconds()` inclui. Sem execução.

ACHADO 1.20 · impeditivo · loja/relatorio.py:21
- **Resumo:** `maiores` ordena com `key=str`, então a comparação é lexicográfica, não numérica.
- **Cenário de falha:** `maiores([10, 9, 100, 2])` devolve `[9, 2, 100]`; o correto seria `[100, 10, 9]`.
- **Como verifiquei:** ordenação de strings: `"9" > "2" > "100" > "10"`. Sem execução.

ACHADO 1.21 · impeditivo · loja/relatorio.py:26
- **Resumo:** `pagina` calcula `numero * tamanho`, o que torna a numeração 0-based; a docstring diz "a primeira é a 1".
- **Cenário de falha:** `pagina(lista, 1)` começa no item 20, então a página 1 pula os 20 primeiros itens.
- **Como verifiquei:** aritmética de `inicio = numero * tamanho` com `numero = 1` e `tamanho = 20`. Sem execução.

ACHADO 1.22 · impeditivo · loja/relatorio.py:32
- **Resumo:** `descontos_por_faixa` cria lambdas num dict comprehension que capturam `taxa` por referência; todas usam o último valor do loop.
- **Cenário de falha:** com faixas `a=0.1` e `b=0.5`, `f_a(100)` e `f_b(100)` ambas devolvem 50.0.
- **Como verifiquei:** closure tardia em Python: a variável `taxa` é lida na chamada, quando já tem o último valor. Sem execução.

ACHADO 1.23 · impeditivo · loja/relatorio.py:40
- **Resumo:** `media_dos_pagos` usa `//` (divisão inteira), então a média é truncada, não real.
- **Cenário de falha:** pagos de 1.0 e 2.0 dão média `1.0`, não `1.5`.
- **Como verifiquei:** semântica do `//` em Python sobre floats. Sem execução.

REVISÃO · ângulo 1 · achados: 23 · REQUER MUDANÇAS
