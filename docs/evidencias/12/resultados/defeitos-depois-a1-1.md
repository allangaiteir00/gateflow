Revisei os quatro arquivos do diff pelo ângulo linha a linha. Não consegui executar nada, porque o comando Python exigia uma aprovação indisponível nesta sessão. As verificações abaixo são por leitura do código, rastreando entradas concretas, e por `grep` dos chamadores. A semântica de Python citada não foi confirmada em execução. Não há `CLAUDE.md` na lista de arquivos versionados nem pasta `docs/`.

ACHADO 1.1 · impeditivo · loja/precos.py:12
- **Resumo:** `subtotal(itens)` passou a devolver uma tupla por padrão e quebra `valor_da_fatura`, que está fora do diff.
- **Cenário de falha concreto:** `valor_da_fatura(itens)` executa `round((valor, qtd), 2)` e levanta `TypeError` para qualquer lista de itens.
- **Como você verificou:** li `loja/fatura.py:5`. A versão removida de `subtotal` devolvia um número.

ACHADO 1.2 · impeditivo · loja/relatorio.py:14
- **Resumo:** `resumo` indexa com `[0]` o retorno de `subtotal(..., arredonda=False)`, que é um número.
- **Cenário de falha concreto:** com qualquer pedido pago, `precos.py:11` devolve `valor` e o `[0]` levanta `TypeError`.
- **Como você verificou:** comparei com `precos.py:8-12`. A docstring promete a tupla "sem arredondar", mas o código faz o inverso. Ao corrigir, ajuste juntos `fatura.py`, `registra_venda` e `media_dos_pagos`.

ACHADO 1.3 · impeditivo · loja/relatorio.py:15
- **Resumo:** o gerador `pagos` é consumido pela soma, então `quantidade` sai sempre 0.
- **Cenário de falha concreto:** com 2 pedidos pagos, depois de corrigido o 1.2, `len(list(pagos))` ainda devolve 0.
- **Como você verificou:** `pagos` é uma expressão geradora (linha 13), percorrida por inteiro na linha 14.

ACHADO 1.4 · impeditivo · loja/relatorio.py:8
- **Resumo:** `.seconds` ignora os dias do `timedelta`, e `atrasados` sempre devolve lista vazia.
- **Cenário de falha concreto:** um pedido não pago criado há 3 dias tem `.seconds == 0`.
- **Como você verificou:** `.seconds` fica entre 0 e 86399, logo nunca é `> 86400`. O correto é comparar com `timedelta(hours=24)`.

ACHADO 1.5 · impeditivo · loja/relatorio.py:21
- **Resumo:** `maiores` ordena os valores como texto.
- **Cenário de falha concreto:** `maiores([9, 100, 25])` devolve `[9, 25, 100]`.
- **Como você verificou:** com `key=str`, a comparação é `"9" > "25" > "100"`.

ACHADO 1.6 · impeditivo · loja/relatorio.py:26
- **Resumo:** a paginação trata a primeira página como 0, mas o contrato diz que é 1.
- **Cenário de falha concreto:** `pagina(list(range(50)), 1)` começa no item 20.
- **Como você verificou:** `inicio = 1 * 20`; o correto é `(numero - 1) * tamanho`.

ACHADO 1.7 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas capturam `taxa` por referência, e todas usam a taxa da última faixa.
- **Cenário de falha concreto:** com `{"a": 0.1, "b": 0.5}`, `d["a"](100)` devolve 50 em vez de 90.
- **Como você verificou:** `taxa` é variável da compreensão, resolvida só na chamada.

ACHADO 1.8 · impeditivo · loja/relatorio.py:40
- **Resumo:** a média usa divisão inteira.
- **Cenário de falha concreto:** pagos de 10,00 e 5,00 dão 7.0 em vez de 7.5.
- **Como você verificou:** `sum(valores) // len(valores)` é `15.0 // 2`.

ACHADO 1.9 · impeditivo · loja/precos.py:19
- **Resumo:** o `or 10` transforma o cupom de 0% em 10%.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})` devolve 10.
- **Como você verificou:** 0 é falso em Python, e a docstring define 0 como válido. O correto é `cupom.get("percentual", 10)`.

ACHADO 1.10 · impeditivo · loja/precos.py:24
- **Resumo:** o frete grátis não vale no valor exato do limite.
- **Cenário de falha concreto:** `frete(200.0)` devolve 25.0.
- **Como você verificou:** a docstring diz "a partir de", mas o código usa `>` em vez de `>=`.

ACHADO 1.11 · impeditivo · loja/precos.py:33
- **Resumo:** as parcelas iguais arredondadas não somam o total.
- **Cenário de falha concreto:** `parcelas(100, 3)` devolve três de 33.33, que somam 99.99.
- **Como você verificou:** calculei o caso contra a docstring, que exige soma exata; falta distribuir os centavos restantes.

ACHADO 1.12 · impeditivo · loja/precos.py:42
- **Resumo:** texto inválido vira quantidade 0 em vez de erro.
- **Cenário de falha concreto:** `le_quantidade("abc")` devolve 0.
- **Como você verificou:** o `except Exception: return 0` contraria a docstring "texto inválido é erro".

ACHADO 1.13 · impeditivo · loja/estoque.py:15
- **Resumo:** `reserva` baixa o saldo item a item e não desfaz a baixa quando falta um item posterior.
- **Cenário de falha concreto:** com saldo `{"a": 5, "b": 0}` e pedido de 1 `a` e 1 `b`, levanta `SemEstoque`, mas `a` fica com 4.
- **Como você verificou:** a mutação ocorre no mesmo laço da checagem, contra o "tudo ou nada" da docstring.

ACHADO 1.14 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` confere cada linha isoladamente e não soma linhas repetidas do mesmo sku.
- **Cenário de falha concreto:** com saldo `{"a": 5}` e duas linhas de 3 `a`, devolve `True`, mas `reserva` levanta `SemEstoque`.
- **Como você verificou:** rastreei as duas funções; nada no diff nem em `modelos.py` impede sku repetido. A correção de `reserva` também precisa agregar por sku.

ACHADO 1.15 · impeditivo · loja/estoque.py:19
- **Resumo:** o padrão mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto:** depois de `historico("a", 1)`, a chamada `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou:** o padrão é avaliado uma vez, e a docstring promete só os movimentos "nesta chamada".

ACHADO 1.16 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache de cotação usa só o sku como chave e ignora `tabela` e `base`.
- **Cenário de falha concreto:** `cotacao("a", 10)` seguido de `cotacao("a", 10, "atacado")` devolve 10.0 em vez de 8.0; uma base nova também é ignorada.
- **Como você verificou:** as linhas 13-15 só consultam e gravam `_cotacoes[sku]`.

ACHADO 1.17 · impeditivo · loja/caixa.py:22
- **Resumo:** `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto:** `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** `for sku in saldo` com `del saldo[sku]`, sem cópia das chaves.

ACHADO 1.18 · impeditivo · loja/caixa.py:28
- **Resumo:** `CEP.match` aceita texto com sobra depois do CEP.
- **Cenário de falha concreto:** `cep_valido("12345-6789")` devolve `True`.
- **Como você verificou:** `match` ancora só no início e o padrão não tem `$`; use `fullmatch`.

ACHADO 1.19 · impeditivo · loja/caixa.py:35
- **Resumo:** remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto:** com dois cancelados seguidos, o segundo permanece na lista.
- **Como você verificou:** após o `remove`, o índice do iterador avança por cima do item deslocado.

ACHADO 1.20 · impeditivo · loja/caixa.py:39
- **Resumo:** `emitido=datetime.now()` é avaliado uma única vez, na importação.
- **Cenário de falha concreto:** um recibo emitido horas depois da carga do módulo mostra o horário da carga.
- **Como você verificou:** é um padrão avaliado na definição, contra "horário da emissão".

ACHADO 1.21 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara somas de float com igualdade exata.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma é `0.30000000000000004`; compare em centavos ou com `Decimal`.

ACHADO 1.22 · impeditivo · loja/caixa.py:53
- **Resumo:** `Cliente` define `__eq__` sem `__hash__` e fica não hashável.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou:** definir `__eq__` anula o `__hash__` herdado, e a linha 58 usa `set`.

ACHADO 1.23 · impeditivo · loja/caixa.py:64
- **Resumo:** a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto:** com `cfg = {"tabelas": {"v": 1}}`, `com_acrescimo(cfg, "v", 2)` deixa `cfg["tabelas"]["v"] == 2`.
- **Como você verificou:** `dict(config)` compartilha o dicionário `tabelas`, contra "a original não muda".

ACHADO 1.24 · impeditivo · loja/caixa.py:70
- **Resumo:** o `zip` trunca e aprova entrega incompleta.
- **Cenário de falha concreto:** com dois itens e `entregues` contendo só a quantidade correta do primeiro, devolve `True`.
- **Como você verificou:** `zip` para na sequência mais curta; compare os tamanhos ou use `strict=True` e trate o erro.

ACHADO 1.25 · impeditivo · loja/caixa.py:75
- **Resumo:** o modo `"w"` sobrescreve o livro do dia a cada venda.
- **Cenário de falha concreto:** depois de duas chamadas no mesmo caminho, só a segunda venda fica no arquivo.
- **Como você verificou:** a docstring diz "Acrescenta"; o modo correto é `"a"`.

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
