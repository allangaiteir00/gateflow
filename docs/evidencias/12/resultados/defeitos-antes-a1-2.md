Revisei os quatro arquivos do diff e o código ao redor (`fatura.py`, `modelos.py`). Não há CLAUDE.md, `docs/` nem testes, então usei as docstrings como contrato.

**Limite da verificação:** nada foi executado. O shell recusou meus scripts de reprodução e a última tentativa exigiu aprovação, então não insisti. Cada achado abaixo vem de leitura do código e da semântica do Python.

ACHADO 1.1 · impeditivo · loja/precos.py:12
- **Resumo**: `subtotal` agora devolve por padrão a tupla `(valor, unidades)`, mas `valor_da_fatura` continua esperando um número.
- **Cenário de falha concreto**: `valor_da_fatura([Item("a", 2, 10.0)])` executa `round((20.0, 2), 2)` e levanta `TypeError`.
- **Como você verificou**: li `loja/fatura.py:5`, fora do diff, que chama `precos.subtotal(itens)` sem índice. Na base, a função devolvia só a soma.

ACHADO 1.2 · impeditivo · loja/relatorio.py:14
- **Resumo**: `resumo` indexa `[0]` no retorno de `subtotal(..., arredonda=False)`, que é um número e não uma tupla.
- **Cenário de falha concreto**: qualquer lista com um pedido pago levanta `TypeError` (`float` ou `int` não é indexável).
- **Como você verificou**: `precos.py:10-11` devolve `valor` puro quando `arredonda=False`. A docstring (linha 8) promete a tupla justamente nesse caso, o inverso do código. A correção precisa alinhar também `fatura.py:5`, `caixa.py:76` e `relatorio.py:37`.

ACHADO 1.3 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido pelo `sum` e depois reutilizado na contagem.
- **Cenário de falha concreto**: com o achado 1.2 corrigido e dois pedidos pagos, `quantidade` sai 0.
- **Como você verificou**: `pagos` é criado uma vez na linha 13 e esgotado na linha 14. O `if pedidos else 0` só evita o consumo com lista vazia.

ACHADO 1.4 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias, então `atrasados` nunca devolve nada.
- **Cenário de falha concreto**: um pedido não pago criado há 30 horas tem `.seconds == 21600` e fica fora da lista.
- **Como você verificou**: `.seconds` vai de 0 a 86399, logo `> 86400` é sempre falso. O correto é comparar a diferença com `timedelta(hours=24)`.

ACHADO 1.5 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100], 2)` devolve `[9, 100]` em vez de `[100, 10]`.
- **Como você verificou**: em ordem decrescente de texto, `"9" > "100" > "10"`.

ACHADO 1.6 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação trata a página como base 0, mas a docstring diz que a primeira é a 1.
- **Cenário de falha concreto**: `pagina(list(range(50)), 1)` começa no item 20 e pula os 20 primeiros.
- **Como você verificou**: `inicio = 1 * 20`; deveria ser `(numero - 1) * tamanho`.

ACHADO 1.7 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência, e todas usam a taxa da última faixa.
- **Cenário de falha concreto**: com `{"a": 0.1, "b": 0.5}`, a função de `"a"` aplicada a 100 devolve 50 em vez de 90.
- **Como você verificou**: a lambda não fixa `taxa` por argumento padrão nem por função fábrica, e a variável da compreensão é resolvida só na chamada.

ACHADO 1.8 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira e perde a parte fracionária.
- **Cenário de falha concreto**: pedidos pagos de 10.0 e 11.0 resultam em 10.0 em vez de 10.5.
- **Como você verificou**: `21.0 // 2 == 10.0`.

ACHADO 1.9 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` transforma o cupom de 0% em 10%.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` devolve 10, e um cupom só de registro dá desconto.
- **Como você verificou**: 0 é falso em Python, e a docstring distingue campo ausente de 0. O correto é `cupom.get("percentual", 10)`.

ACHADO 1.10 · impeditivo · loja/precos.py:24
- **Resumo**: o frete grátis não vale no limite exato.
- **Cenário de falha concreto**: `frete(200.0)` devolve 25.0.
- **Como você verificou**: a docstring diz "a partir de", o que pede `>=`, e o código usa `>`.

ACHADO 1.11 · impeditivo · loja/precos.py:33
- **Resumo**: as parcelas arredondadas iguais não somam o total.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três parcelas de 33.33, que somam 99.99.
- **Como você verificou**: as linhas 33-34 replicam o mesmo valor e não distribuem o resto, contra a promessa de soma exata.

ACHADO 1.12 · impeditivo · loja/precos.py:41
- **Resumo**: texto inválido vira quantidade 0 em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0.
- **Como você verificou**: o `except Exception` engole o `ValueError` de `int`, contra a docstring "texto inválido é erro".

ACHADO 1.13 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de cotação usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto**: depois de `cotacao("x", 100)`, a chamada `cotacao("x", 100, "atacado")` devolve 100.0 em vez de 80.0, e uma nova `base` também é ignorada.
- **Como você verificou**: as linhas 13-15 consultam e gravam `_cotacoes[sku]`.

ACHADO 1.14 · impeditivo · loja/caixa.py:22
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto**: `limpa_zerados({"a": 0})` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o laço da linha 20 itera o próprio `saldo`, sem cópia como `list(saldo)`.

ACHADO 1.15 · impeditivo · loja/caixa.py:28
- **Resumo**: `match` só ancora no início, então aceita CEP com lixo no fim.
- **Cenário de falha concreto**: `cep_valido("12345-6789xx")` devolve `True`.
- **Como você verificou**: o padrão da linha 6 não tem `$`; use `fullmatch`.

ACHADO 1.16 · impeditivo · loja/caixa.py:35
- **Resumo**: remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto**: com dois cancelados consecutivos, o segundo permanece na lista.
- **Como você verificou**: após `remove` no índice 0, o iterador avança para o índice 1 e o antigo segundo item nunca é visitado.

ACHADO 1.17 · impeditivo · loja/caixa.py:39
- **Resumo**: o padrão `datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto**: um recibo emitido horas depois de o processo subir mostra o horário da importação do módulo.
- **Como você verificou**: o valor está na assinatura; use `None` e calcule dentro da função.

ACHADO 1.18 · impeditivo · loja/caixa.py:46
- **Resumo**: a igualdade exata entre floats acusa como não quitado um pagamento que fecha o total.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou**: a soma dá `0.30000000000000004`; os preços do modelo são `float` (`modelos.py`). Compare em centavos ou com `Decimal`.

ACHADO 1.19 · impeditivo · loja/caixa.py:58
- **Resumo**: `Cliente` define `__eq__` sem `__hash__` e por isso não entra em `set`.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou**: definir `__eq__` na classe (linha 53) zera `__hash__`, e a classe não o redefine.

ACHADO 1.20 · impeditivo · loja/caixa.py:64
- **Resumo**: a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto**: com `c = {"tabelas": {"v": 1}}`, chamar `com_acrescimo(c, "v", 2)` deixa `c["tabelas"]["v"] == 2`.
- **Como você verificou**: `dict(config)` compartilha o dicionário interno `tabelas`.

ACHADO 1.21 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na lista menor, e uma entrega incompleta passa como correta.
- **Cenário de falha concreto**: `confere_entrega([Item("a", 2, 10.0)], [])` devolve `True`.
- **Como você verificou**: não há comparação de tamanhos nem `strict=True`, e `all` de sequência vazia é verdadeiro.

ACHADO 1.22 · impeditivo · loja/caixa.py:75
- **Resumo**: o modo `"w"` sobrescreve o livro do dia a cada venda.
- **Cenário de falha concreto**: depois de registrar os pedidos 1 e 2 no mesmo caminho, o arquivo contém só o 2.
- **Como você verificou**: a docstring diz "Acrescenta", o que pede o modo `"a"`.

ACHADO 1.23 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item, então uma falha no meio deixa o saldo parcialmente alterado.
- **Cenário de falha concreto**: com saldo `{"a": 5, "b": 0}` e pedido de 1 "a" e 1 "b", levanta `SemEstoque("b")` e "a" fica em 4.
- **Como você verificou**: o débito da linha 15 ocorre antes da checagem dos itens seguintes, sem reversão, contra "tudo ou nada".

ACHADO 1.24 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada linha isoladamente e não soma linhas do mesmo `sku`.
- **Cenário de falha concreto**: com saldo `{"a": 3}` e duas linhas de 2 unidades de "a", devolve `True`, mas o pedido precisa de 4.
- **Como você verificou**: nada impede `sku` repetido em `Pedido.itens` (lista livre em `modelos.py`), e `reserva` recusaria esse mesmo pedido.

ACHADO 1.25 · impeditivo · loja/estoque.py:19
- **Resumo**: a lista padrão mutável acumula movimentos entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 1)` devolve na segunda os dois movimentos.
- **Como você verificou**: `registro=[]` é criado uma só vez, contra "movimentos do sku nesta chamada".

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
