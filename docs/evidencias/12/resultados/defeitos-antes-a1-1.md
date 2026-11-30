Revisei os quatro arquivos do diff linha a linha, além de `loja/fatura.py` e `loja/modelos.py`. **Não executei nenhum experimento:** as tentativas de rodar Python foram barradas pelo shell ou exigiram aprovação. Toda a verificação abaixo é leitura estática do código, comparado com as docstrings e os chamadores achados por busca. Não vi `CLAUDE.md` nem `docs/`.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo**: `subtotal(itens)` passou a devolver a tupla `(valor, unidades)` por padrão, quando antes devolvia um número, e `valor_da_fatura` não foi ajustado.
- **Cenário de falha concreto**: `valor_da_fatura([Item('a', 2, 10.0)])` executa `round((20.0, 2), 2)` e levanta `TypeError`.
- **Como você verificou**: li o corpo antigo e o novo de `subtotal` e o chamador em `loja/fatura.py:5`. A docstring também diz que a tupla vem "sem arredondar", o inverso do código.

ACHADO 1.2 · impeditivo · loja/relatorio.py:14
- **Resumo**: `resumo` indexa `[0]` no retorno de `subtotal(..., arredonda=False)`, que é um número.
- **Cenário de falha concreto**: qualquer lista com um pedido pago com itens levanta `TypeError` (`float` não é indexável).
- **Como você verificou**: `loja/precos.py:10-11` retorna `valor` puro quando `arredonda` é falso.

ACHADO 1.3 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido pela soma e depois reutilizado para contar.
- **Cenário de falha concreto**: depois de corrigido o 1.2, uma lista com dois pedidos pagos devolve o total correto e `quantidade` igual a 0.
- **Como você verificou**: `pagos` é uma expressão geradora (linha 13), esgotada pelo `sum` sempre que `pedidos` não é vazio.

ACHADO 1.4 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` trata o percentual 0 como campo ausente.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` devolve 10, e um cupom só de registro dá desconto.
- **Como você verificou**: 0 é falso em Python, e a docstring exige que 0 seja preservado.

ACHADO 1.5 · impeditivo · loja/precos.py:24
- **Resumo**: o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto**: `frete(200.0)` devolve 25.0.
- **Como você verificou**: a docstring e o nome `FRETE_GRATIS_A_PARTIR` incluem o limite.

ACHADO 1.6 · impeditivo · loja/precos.py:33
- **Resumo**: as parcelas iguais e arredondadas não distribuem o resto.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três de 33.33, que somam 99.99.
- **Como você verificou**: cálculo direto contra a docstring "soma é exatamente o total".

ACHADO 1.7 · impeditivo · loja/precos.py:42
- **Resumo**: texto inválido vira quantidade 0 em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0, e até `None` é engolido pelo `except Exception`.
- **Como você verificou**: a docstring diz "texto inválido é erro".

ACHADO 1.8 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de `cotacao` usa só o `sku`, ignorando `base` e `tabela`.
- **Cenário de falha concreto**: após `cotacao("x", 100)`, a chamada `cotacao("x", 100, "atacado")` devolve 100.0 em vez de 80.0. Uma mudança de preço base também é ignorada.
- **Como você verificou**: `_cotacoes` é global, nunca é invalidado e tem chave `sku`.

ACHADO 1.9 · impeditivo · loja/caixa.py:22
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto**: `limpa_zerados({"a": 0, "b": 1})` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o laço da linha 20 itera o próprio `saldo`, sem cópia.

ACHADO 1.10 · impeditivo · loja/caixa.py:28
- **Resumo**: `CEP.match` valida só o começo do texto.
- **Cenário de falha concreto**: `cep_valido("12345-6789")` ou `"12345-678abc"` devolve `True`.
- **Como você verificou**: o padrão da linha 6 não tem âncora de fim e não se usa `fullmatch`.

ACHADO 1.11 · impeditivo · loja/caixa.py:35
- **Resumo**: remover da lista durante a iteração pula o elemento seguinte.
- **Cenário de falha concreto**: com `[cancelado, cancelado, ativo]`, o segundo cancelado permanece.
- **Como você verificou**: o `for` percorre a mesma lista que sofre `remove`.

ACHADO 1.12 · impeditivo · loja/caixa.py:39
- **Resumo**: o valor padrão `datetime.now()` é avaliado uma só vez, na definição da função.
- **Cenário de falha concreto**: um recibo emitido horas depois da subida do processo, sem `emitido`, mostra o horário da importação.
- **Como você verificou**: é a semântica de argumento padrão, contra a docstring "horário da emissão".

ACHADO 1.13 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas em ponto flutuante com igualdade exata.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve `False`, pois a soma é 0.30000000000000004.
- **Como você verificou**: `Item.preco` é `float` em `loja/modelos.py`, e não há arredondamento na comparação.

ACHADO 1.14 · impeditivo · loja/caixa.py:58
- **Resumo**: `Cliente` define `__eq__` sem `__hash__`, então não pode entrar em um `set`.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou**: a classe (linhas 49-54) não define `__hash__`, e o Python o anula nesse caso.

ACHADO 1.15 · impeditivo · loja/caixa.py:64
- **Resumo**: a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto**: com `o = {"tabelas": {"v": 1}}`, depois de `com_acrescimo(o, "v", 2)` o valor `o["tabelas"]["v"]` passa a ser 2.
- **Como você verificou**: `dict(config)` compartilha o dicionário interno, contra "a original não muda".

ACHADO 1.16 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na lista mais curta e aprova entrega incompleta.
- **Cenário de falha concreto**: `confere_entrega([Item("a", 2, 10.0)], [])` devolve `True`.
- **Como você verificou**: não há comparação de tamanhos nem `strict=True`.

ACHADO 1.17 · impeditivo · loja/caixa.py:75
- **Resumo**: o modo `"w"` sobrescreve o livro do dia a cada venda.
- **Cenário de falha concreto**: após registrar os pedidos 1 e 2 no mesmo caminho, só o 2 fica no arquivo.
- **Como você verificou**: a docstring diz "Acrescenta", o que pede modo `"a"`.

ACHADO 1.18 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada linha isoladamente, sem somar linhas do mesmo sku.
- **Cenário de falha concreto**: com saldo `{"a": 3}` e duas linhas de 2 unidades de `a`, devolve `True`, mas a reserva falha.
- **Como você verificou**: não há agregação por sku, e `Pedido.itens` é uma lista sem restrição de unicidade.

ACHADO 1.19 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item antes de validar os seguintes.
- **Cenário de falha concreto**: com saldo `{"a": 5, "b": 0}` e pedido de 1 `a` e 1 `b`, levanta `SemEstoque` e deixa `a` em 4.
- **Como você verificou**: verificação e débito estão no mesmo laço e não há reversão, contra "tudo ou nada".

ACHADO 1.20 · impeditivo · loja/estoque.py:19
- **Resumo**: a lista padrão mutável de `historico` é compartilhada entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 2)` devolve os dois movimentos.
- **Como você verificou**: a docstring promete só os movimentos desta chamada quando não há registro.

ACHADO 1.21 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias e nunca passa de 86399.
- **Cenário de falha concreto**: um pedido não pago criado há 3 dias não aparece, e `atrasados` devolve sempre lista vazia.
- **Como você verificou**: a condição `.seconds > 86400` é impossível. O correto é `total_seconds()` ou comparar com `timedelta(hours=24)`.

ACHADO 1.22 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]`.
- **Como você verificou**: ordem lexicográfica decrescente `"9" > "2" > "100" > "10"`.

ACHADO 1.23 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação começa em 1, mas o início é calculado como se começasse em 0.
- **Cenário de falha concreto**: `pagina(lista, 1)` devolve os itens 20 a 39 e pula os 20 primeiros.
- **Como você verificou**: a docstring diz "a primeira é a 1", o que pede `(numero - 1) * tamanho`.

ACHADO 1.24 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência e todas usam a última.
- **Cenário de falha concreto**: com faixas `{"a": 0.1, "b": 0.5}`, a função de `a` aplicada a 100 devolve 50 em vez de 90.
- **Como você verificou**: a closure é criada na compreensão sem fixar `taxa` (por exemplo, `taxa=taxa`).

ACHADO 1.25 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira.
- **Cenário de falha concreto**: pedidos pagos de 10.0 e 11.0 dão média 10.0 em vez de 10.5.
- **Como você verificou**: `//` trunca também com `float`.

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
