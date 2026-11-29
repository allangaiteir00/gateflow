Verifiquei por leitura do código, rastreando entradas concretas, e por busca dos chamadores. Não executei nada: o comando de Python pediu aprovação, indisponível nesta sessão, então os resultados abaixo são deduzidos da semântica da linguagem. `cobra_em_lotes` e `em_lotes` não geraram achado para tamanhos positivos.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo:** o retorno de `subtotal` está invertido em relação à docstring: `arredonda=False` devolve só o valor, e o padrão devolve a tupla `(valor, unidades)`.
- **Cenário de falha concreto:** `resumo` com um pedido pago faz `float[0]` e lança `TypeError`. `valor_da_fatura` (`loja/fatura.py:5`, fora do diff) faz `round(tupla, 2)` e também lança `TypeError`.
- **Como você verificou:** li o corpo e todos os chamadores. Em `main`, `subtotal` devolvia um número. Ao corrigir, ajuste juntos `caixa.py:76` e `relatorio.py:14,37`, que usam `[0]`, e mantenha numérico o retorno que `fatura.py` espera.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo:** `or 10` transforma o cupom de 0% em 10%.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})` devolve 10, e um cupom só de registro dá desconto.
- **Como você verificou:** `0 or 10` resulta em 10, contra a docstring "0 é um cupom só de registro".

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo:** o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto:** `frete(200.0)` devolve 25.0.
- **Como você verificou:** comparei com o nome `FRETE_GRATIS_A_PARTIR` e a docstring "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo:** as parcelas arredondadas iguais perdem ou sobram centavos.
- **Cenário de falha concreto:** `parcelas(100, 3)` devolve três vezes 33.33, que somam 99.99.
- **Como você verificou:** calculei o caso contra a docstring "soma é exatamente o total".

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo:** texto inválido vira quantidade 0 em vez de erro.
- **Cenário de falha concreto:** `le_quantidade("abc")` ou `le_quantidade("2,5")` devolve 0. O `except Exception` também engole o erro de receber `None`.
- **Como você verificou:** o `ValueError` de `int()` cai no `return 0`, contra "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` avalia cada item isoladamente e não soma SKUs repetidos.
- **Cenário de falha concreto:** com saldo `{"a": 1}` e dois itens `a` de quantidade 1, devolve `True`, e `reserva` lança `SemEstoque` em seguida.
- **Como você verificou:** cada iteração compara com o mesmo saldo, contra "cobre o pedido inteiro".

ACHADO 1.7 · impeditivo · loja/estoque.py:13
- **Resumo:** `reserva` desconta item a item antes de validar o pedido inteiro.
- **Cenário de falha concreto:** com saldo `{"a": 5, "b": 0}` e pedido de 2 `a` e 1 `b`, lança `SemEstoque("b")` com `a` já reduzido para 3.
- **Como você verificou:** segui o laço, que não tem reversão, contra "tudo ou nada".

ACHADO 1.8 · impeditivo · loja/estoque.py:19
- **Resumo:** o padrão mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto:** `historico("a", 1)` seguido de `historico("b", 2)` devolve os dois movimentos na segunda chamada.
- **Como você verificou:** o padrão é avaliado uma vez na definição, contra "movimentos do sku nesta chamada".

ACHADO 1.9 · impeditivo · loja/relatorio.py:8
- **Resumo:** `timedelta.seconds` ignora os dias, então `atrasados` sempre devolve lista vazia.
- **Cenário de falha concreto:** um pedido não pago criado há 3 dias e 5 horas tem `.seconds == 18000` e não é listado.
- **Como você verificou:** `.seconds` fica entre 0 e 86399 e nunca é maior que 86400. O correto é comparar o `timedelta` inteiro.

ACHADO 1.10 · impeditivo · loja/relatorio.py:13
- **Resumo:** o gerador `pagos` é consumido pela soma e depois reutilizado na contagem.
- **Cenário de falha concreto:** com pedidos pagos, `quantidade` sai 0 mesmo depois de corrigido o `TypeError` do achado 1.1.
- **Como você verificou:** `list(pagos)` na linha 15 recebe um gerador já esgotado pela linha 14.

ACHADO 1.11 · impeditivo · loja/relatorio.py:21
- **Resumo:** `key=str` ordena os valores como texto.
- **Cenário de falha concreto:** `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]` em vez de `[100, 10, 9]`.
- **Como você verificou:** apliquei a ordem lexicográfica decrescente: "9", "2", "100", "10".

ACHADO 1.12 · impeditivo · loja/relatorio.py:26
- **Resumo:** a paginação trata a página como base 0, mas a primeira é a 1.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` começa no índice 20 e os 20 primeiros pedidos ficam fora da página 1.
- **Como você verificou:** `inicio = 1 * 20`; o correto é `(numero - 1) * tamanho`.

ACHADO 1.13 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas capturam `taxa` por referência, e todas aplicam a última taxa.
- **Cenário de falha concreto:** com `{"a": 0.1, "b": 0.5}`, a função `a` aplicada a 100 devolve 50 em vez de 90.
- **Como você verificou:** é a ligação tardia de closure em compreensão, sem `taxa=taxa`.

ACHADO 1.14 · impeditivo · loja/relatorio.py:40
- **Resumo:** a média usa divisão inteira.
- **Cenário de falha concreto:** pedidos pagos de 10.0 e 10.5 dão média 10.0 em vez de 10.25.
- **Como você verificou:** `20.5 // 2 == 10.0`.

ACHADO 1.15 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache de `cotacao` usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto:** `cotacao("x", 100)` e depois `cotacao("x", 100, "atacado")` devolve 100.0 em vez de 80.0. Uma mudança de `base` também é ignorada.
- **Como você verificou:** as linhas 13 a 15 não consideram os outros parâmetros na chave.

ACHADO 1.16 · impeditivo · loja/caixa.py:22
- **Resumo:** `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto:** `limpa_zerados({"a": 0, "b": 1})` lança `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** o laço percorre `saldo` diretamente, sem cópia das chaves.

ACHADO 1.17 · impeditivo · loja/caixa.py:28
- **Resumo:** `CEP.match` aceita qualquer sufixo depois de um CEP.
- **Cenário de falha concreto:** `cep_valido("12345-6789999")` devolve `True`.
- **Como você verificou:** o padrão não tem âncora final e `match` só ancora o início; falta `fullmatch`.

ACHADO 1.18 · impeditivo · loja/caixa.py:35
- **Resumo:** remover da lista durante a iteração pula o elemento seguinte.
- **Cenário de falha concreto:** em `[cancelado, cancelado, ativo]`, o segundo cancelado permanece na lista.
- **Como você verificou:** segui os índices: após remover o 0, o iterador vai ao 1, que já é o ativo. `pedidos[:] = [...]` preserva a mutação da própria lista.

ACHADO 1.19 · impeditivo · loja/caixa.py:39
- **Resumo:** `datetime.now()` como padrão é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto:** todo recibo emitido sem `emitido` leva o horário em que o módulo foi importado.
- **Como você verificou:** pela semântica de argumento padrão, contra "horário da emissão".

ACHADO 1.20 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara somas em `float` com igualdade exata.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma é `0.30000000000000004`; compare em centavos ou com `Decimal`.

ACHADO 1.21 · impeditivo · loja/caixa.py:53
- **Resumo:** `Cliente` define `__eq__` sem `__hash__` e fica não hasheável.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` lança `TypeError: unhashable type: 'Cliente'`.
- **Como você verificou:** o Python define `__hash__ = None` nesse caso, e a linha 58 usa `set`.

ACHADO 1.22 · impeditivo · loja/caixa.py:63
- **Resumo:** a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto:** com `c = {"tabelas": {"v": 1}}`, `com_acrescimo(c, "v", 2)` deixa `c["tabelas"]["v"] == 2`.
- **Como você verificou:** `dict(config)` compartilha o dicionário interno `tabelas`, contra "a original não muda".

ACHADO 1.23 · impeditivo · loja/caixa.py:70
- **Resumo:** `zip` trunca na lista menor, e entrega faltando passa como correta.
- **Cenário de falha concreto:** dois itens com `entregues=[1]`, ou um item com `entregues=[]`, devolvem `True` se os pares existentes conferirem.
- **Como você verificou:** `all` sobre o `zip` truncado não compara os comprimentos.

ACHADO 1.24 · impeditivo · loja/caixa.py:75
- **Resumo:** o modo `"w"` sobrescreve o livro a cada venda.
- **Cenário de falha concreto:** depois de registrar os pedidos 1 e 2, o arquivo contém só o pedido 2.
- **Como você verificou:** `"w"` trunca o arquivo, contra "Acrescenta a venda"; o correto é `"a"`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
