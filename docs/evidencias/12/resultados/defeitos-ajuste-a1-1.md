Nenhum experimento rodou: o primeiro script foi recusado pelo verificador do shell e o segundo exigia aprovação para executar Python. A verificação abaixo é estática, por leitura do diff, de `fatura.py`, de `modelos.py`, da versão base de `precos.py` e da busca por chamadores. Os resultados citados são deduzidos do código, não observados. Não encontrei `CLAUDE.md` nem `docs/`.

ACHADO 1.1 · impeditivo · loja/caixa.py:19
- **Resumo**: o cache de `cotacao` usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto**: `cotacao("a", 100)` e depois `cotacao("a", 100, "atacado")` devolve 100 em vez de 80. Uma mudança de `base` também é ignorada.
- **Como você verificou**: leitura das linhas 19-21; nada invalida `_cotacoes`.

ACHADO 1.2 · impeditivo · loja/caixa.py:28
- **Resumo**: `limpa_zerados` apaga chaves do dict enquanto itera sobre ele.
- **Cenário de falha concreto**: `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o laço `for sku in saldo` não itera sobre uma cópia.

ACHADO 1.3 · impeditivo · loja/caixa.py:34
- **Resumo**: `CEP.match` ancora só o início do texto.
- **Cenário de falha concreto**: `"12345-6789x"` é aceito como CEP válido.
- **Como você verificou**: o padrão da linha 12 não tem `$`; o correto é `fullmatch`.

ACHADO 1.4 · impeditivo · loja/caixa.py:41
- **Resumo**: `sem_cancelados` remove da lista que está percorrendo.
- **Cenário de falha concreto**: com dois cancelados seguidos, o segundo é pulado e permanece na lista.
- **Como você verificou**: o iterador avança o índice depois que `remove` desloca os elementos.

ACHADO 1.5 · impeditivo · loja/caixa.py:45
- **Resumo**: o default `datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto**: um recibo emitido horas depois da importação mostra o horário da importação.
- **Como você verificou**: assinatura da função, contra a docstring "horário da emissão".

ACHADO 1.6 · impeditivo · loja/caixa.py:52
- **Resumo**: `quitado` compara somas de `float` com igualdade exata.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` dá `False`, pois a soma é `0.30000000000000004`.
- **Como você verificou**: aritmética IEEE 754, sem arredondamento nem tolerância na linha.

ACHADO 1.7 · impeditivo · loja/caixa.py:59
- **Resumo**: `Cliente` define `__eq__` sem `__hash__` e por isso não é hashável.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type` em `set`.
- **Como você verificou**: a classe (linhas 55-60) não define `__hash__`, e o Python então o torna `None`.

ACHADO 1.8 · impeditivo · loja/caixa.py:70
- **Resumo**: `com_acrescimo` faz cópia rasa e altera o dict `tabelas` da configuração original.
- **Cenário de falha concreto**: `com_acrescimo({"tabelas": {"v": 1}}, "v", 2)` muda o original para 2.
- **Como você verificou**: `dict(config)` compartilha os dicts internos; a docstring diz que a original não muda.

ACHADO 1.9 · impeditivo · loja/caixa.py:76
- **Resumo**: `zip` em `confere_entrega` ignora o que sobra na lista maior.
- **Cenário de falha concreto**: com itens pedidos e `entregues=[]`, o resultado é `True`.
- **Como você verificou**: não há comparação de tamanhos nem `strict=True`.

ACHADO 1.10 · impeditivo · loja/caixa.py:81
- **Resumo**: `registra_venda` abre o livro com `"w"` e apaga as vendas anteriores.
- **Cenário de falha concreto**: depois de duas vendas, o arquivo contém só a segunda.
- **Como você verificou**: modo de abertura, contra a docstring "Acrescenta".

ACHADO 1.11 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada linha isoladamente, sem somar linhas do mesmo sku.
- **Cenário de falha concreto**: saldo 5 e duas linhas de 3 do sku "a" dão `True`, embora o pedido exija 6.
- **Como você verificou**: o `all` compara cada `i.quantidade` com o saldo integral.

ACHADO 1.12 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item e não é "tudo ou nada".
- **Cenário de falha concreto**: saldo `a=5, b=0` e pedido de a e b levanta `SemEstoque("b")` com `a` já reduzido para 4.
- **Como você verificou**: a subtração ocorre no mesmo laço da checagem, sem reversão.

ACHADO 1.13 · impeditivo · loja/estoque.py:19
- **Resumo**: o default mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou**: assinatura, contra a docstring "movimentos do sku nesta chamada".

ACHADO 1.14 · impeditivo · loja/precos.py:10
- **Resumo**: com `arredonda=False`, `subtotal` devolve um número, mas a docstring promete uma tupla e `resumo` a indexa.
- **Cenário de falha concreto**: `resumo` com um pedido pago executa `valor[0]` e levanta `TypeError`.
- **Como você verificou**: linhas 10-12 comparadas com `relatorio.py:14`. Ao corrigir, defina um único formato de retorno e alinhe os chamadores.

ACHADO 1.15 · impeditivo · loja/fatura.py:5
- **Resumo**: `subtotal` passou a devolver tupla por padrão e `valor_da_fatura` não foi atualizado.
- **Cenário de falha concreto**: qualquer chamada executa `round(tupla, 2)` e levanta `TypeError`.
- **Como você verificou**: a versão em `main` devolvia um número; `fatura.py` não está no diff.

ACHADO 1.16 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` transforma percentual 0 em 10.
- **Cenário de falha concreto**: o cupom só de registro `{"percentual": 0}` dá 10% de desconto.
- **Como você verificou**: `0 or 10` vale 10; o correto é `.get("percentual", 10)`.

ACHADO 1.17 · impeditivo · loja/precos.py:24
- **Resumo**: `frete` usa `>` onde a regra é "a partir de".
- **Cenário de falha concreto**: `frete(200.0)` cobra 25.0.
- **Como você verificou**: comparação com a docstring e com o nome `FRETE_GRATIS_A_PARTIR`.

ACHADO 1.18 · impeditivo · loja/precos.py:33
- **Resumo**: `parcelas` repete o valor arredondado e não distribui o resto.
- **Cenário de falha concreto**: `parcelas(100, 3)` soma 99.99.
- **Como você verificou**: 3 × 33.33, contra a docstring "soma é exatamente o total".

ACHADO 1.19 · impeditivo · loja/precos.py:42
- **Resumo**: `le_quantidade` engole o erro e devolve 0.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0 como se fosse uma quantidade válida.
- **Como você verificou**: `except Exception: return 0`, contra a docstring "texto inválido é erro".

ACHADO 1.20 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias, então a condição `> 86400` nunca é verdadeira.
- **Cenário de falha concreto**: um pedido não pago há 3 dias não aparece; a lista é sempre vazia.
- **Como você verificou**: `.seconds` vai de 0 a 86399; o correto é comparar com `timedelta(hours=24)`.

ACHADO 1.21 · impeditivo · loja/relatorio.py:15
- **Resumo**: `resumo` reutiliza o gerador `pagos`, já consumido pela soma.
- **Cenário de falha concreto**: depois de corrigido o 1.14, a quantidade sai 0 mesmo havendo pedidos pagos.
- **Como você verificou**: `pagos` é uma expressão geradora (linha 13), percorrida nas linhas 14 e 15.

ACHADO 1.22 · impeditivo · loja/relatorio.py:21
- **Resumo**: `maiores` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100])` devolve `[9, 100, 10]`.
- **Como você verificou**: `key=str` implica ordem lexicográfica.

ACHADO 1.23 · impeditivo · loja/relatorio.py:26
- **Resumo**: `pagina` trata a numeração como se começasse em 0.
- **Cenário de falha concreto**: a página 1 começa no índice 20 e os primeiros 20 pedidos ficam fora.
- **Como você verificou**: o início deveria ser `(numero - 1) * tamanho`, pela docstring.

ACHADO 1.24 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência.
- **Cenário de falha concreto**: com faixas `a=0.1, b=0.5`, a função de `a` aplicada a 100 devolve 50.
- **Como você verificou**: a variável da compreensão só é lida na chamada e então vale a última taxa.

ACHADO 1.25 · impeditivo · loja/relatorio.py:40
- **Resumo**: `media_dos_pagos` usa divisão inteira.
- **Cenário de falha concreto**: valores 1.0 e 2.0 dão média 1.0 em vez de 1.5.
- **Como você verificou**: o operador `//` trunca para baixo mesmo com `float`.

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
