Revisei o diff linha a linha, só no ângulo 1. Não executei nada, porque o Python exige aprovação nesta sessão. Cada achado foi verificado pela leitura do código, das docstrings, de `modelos.py` e das chamadas encontradas com `Grep`.

ACHADO 1.1 · impeditivo · loja/precos.py:12
- **Resumo:** `subtotal` devolve a tupla quando arredonda e só o valor quando `arredonda=False`, o contrário do que diz a docstring ("Sem arredondar, devolve (valor, quantidade)").
- **Cenário de falha concreto:** `fatura.valor_da_fatura(itens)` (`loja/fatura.py:5`) faz `round(tupla, 2)` e levanta `TypeError`. `relatorio.resumo` com um pedido pago (`loja/relatorio.py:14`) faz `float[0]` e também levanta `TypeError`.
- **Como você verificou:** li os quatro chamadores. `caixa.py:76` e `relatorio.py:37` esperam a tupla no modo padrão, então o contrato precisa ser corrigido junto com todos eles. O `subtotal` anterior devolvia um número, que é o que `fatura.py` espera.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo:** `cupom.get("percentual") or 10` troca o percentual 0 por 10.
- **Cenário de falha concreto:** `{"percentual": 0}`, um cupom só de registro, dá 10% de desconto.
- **Como você verificou:** `0 or 10` resulta em 10, e a docstring exige que 0 seja preservado. O padrão deve valer só para campo ausente.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo:** o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto:** `frete(200.0)` devolve 25.0.
- **Como você verificou:** o nome da constante e a docstring dizem "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo:** `parcelas` repete o valor arredondado, e a soma pode não fechar o total.
- **Cenário de falha concreto:** `parcelas(100, 3)` dá `[33.33]*3`, que soma 99.99.
- **Como você verificou:** fiz a conta contra a docstring ("soma é exatamente o total").

ACHADO 1.5 · impeditivo · loja/precos.py:42
- **Resumo:** `le_quantidade` transforma texto inválido em 0.
- **Cenário de falha concreto:** `le_quantidade("abc")` devolve 0 sem erro.
- **Como você verificou:** o `except Exception: return 0` contradiz a docstring "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache de `cotacao` usa só o `sku` como chave e ignora `tabela` e `base`.
- **Cenário de falha concreto:** `cotacao("x", 100, "varejo")` seguido de `cotacao("x", 100, "atacado")` devolve 100 em vez de 80.
- **Como você verificou:** `_cotacoes` só é lido e escrito por `sku`, sem invalidação.

ACHADO 1.7 · impeditivo · loja/caixa.py:22
- **Resumo:** `limpa_zerados` apaga chaves do dicionário enquanto itera sobre ele.
- **Cenário de falha concreto:** `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** o `for sku in saldo` não itera sobre uma cópia.

ACHADO 1.8 · impeditivo · loja/caixa.py:28
- **Resumo:** `cep_valido` usa `match`, que aceita texto sobrando no fim.
- **Cenário de falha concreto:** `"12345-6789"` ou `"12345-678abc"` é considerado válido.
- **Como você verificou:** o padrão não tem `$` e deveria usar `fullmatch`.

ACHADO 1.9 · impeditivo · loja/caixa.py:35
- **Resumo:** `sem_cancelados` remove itens da lista que está percorrendo.
- **Cenário de falha concreto:** com dois cancelados seguidos, o segundo é pulado e permanece na lista.
- **Como você verificou:** acompanhei o índice do iterador, que avança depois de a lista encolher.

ACHADO 1.10 · impeditivo · loja/caixa.py:39
- **Resumo:** o padrão `emitido=datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto:** todo recibo sem `emitido` mostra o horário de carga do módulo, não o da emissão.
- **Como você verificou:** é a semântica dos argumentos padrão em Python, contra a docstring.

ACHADO 1.11 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara somas de `float` com `==`.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma dá 0.30000000000000004, e `Item.preco` é `float` em `modelos.py`.

ACHADO 1.12 · impeditivo · loja/caixa.py:58
- **Resumo:** `Cliente` define `__eq__` sem `__hash__`, então não pode entrar em um `set`.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou:** definir `__eq__` na classe deixa `__hash__` como `None`, e a classe não o redefine.

ACHADO 1.13 · impeditivo · loja/caixa.py:64
- **Resumo:** `com_acrescimo` faz cópia rasa e altera o dicionário `tabelas` da configuração original.
- **Cenário de falha concreto:** depois de `com_acrescimo(c, "v", 2)`, `c["tabelas"]["v"]` também vale 2.
- **Como você verificou:** `dict(config)` compartilha os dicionários internos, e a docstring diz que a original não muda.

ACHADO 1.14 · impeditivo · loja/caixa.py:70
- **Resumo:** `confere_entrega` usa `zip`, que ignora o excedente da sequência mais longa.
- **Cenário de falha concreto:** com dois itens e `entregues=[1]`, o primeiro de quantidade 1, o resultado é `True` mesmo faltando o segundo.
- **Como você verificou:** não há comparação de tamanhos nem `strict=True`.

ACHADO 1.15 · impeditivo · loja/caixa.py:75
- **Resumo:** `registra_venda` abre o livro com `"w"` e apaga as vendas anteriores.
- **Cenário de falha concreto:** após duas vendas no mesmo caminho, só a segunda fica no arquivo.
- **Como você verificou:** a docstring diz "Acrescenta", o que exige o modo `"a"`.

ACHADO 1.16 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` confere cada linha isoladamente e não soma linhas do mesmo `sku`.
- **Cenário de falha concreto:** com saldo `{"a": 1}` e duas linhas de 1 unidade de `"a"`, devolve `True`.
- **Como você verificou:** o `all` compara cada item com o saldo integral, contra "cobre o pedido inteiro".

ACHADO 1.17 · impeditivo · loja/estoque.py:14
- **Resumo:** `reserva` debita item a item antes de validar os seguintes, quebrando o "tudo ou nada".
- **Cenário de falha concreto:** com saldo `{"a": 5, "b": 0}` e pedido de `a` e `b`, levanta `SemEstoque`, mas `a` fica com 4.
- **Como você verificou:** o `raise` vem depois de débitos já feitos no mesmo dicionário, sem reversão.

ACHADO 1.18 · impeditivo · loja/estoque.py:19
- **Resumo:** `historico` usa uma lista mutável como argumento padrão.
- **Cenário de falha concreto:** `historico("a", 1)` seguido de `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou:** a lista padrão é compartilhada entre chamadas, contra "movimentos do sku nesta chamada".

ACHADO 1.19 · impeditivo · loja/relatorio.py:8
- **Resumo:** `atrasados` usa `timedelta.seconds`, que descarta os dias e nunca passa de 86399.
- **Cenário de falha concreto:** um pedido não pago criado há 3 dias não é listado, e a função sempre devolve lista vazia.
- **Como você verificou:** `.seconds > 86400` é impossível. O correto é comparar com `timedelta(hours=24)`.

ACHADO 1.20 · impeditivo · loja/relatorio.py:15
- **Resumo:** `resumo` reutiliza o gerador `pagos`, já consumido pela soma.
- **Cenário de falha concreto:** mesmo corrigido o achado 1.1, `quantidade` é sempre 0 quando `pedidos` não está vazio.
- **Como você verificou:** a linha 14 esgota o gerador antes do `len(list(pagos))`.

ACHADO 1.21 · impeditivo · loja/relatorio.py:21
- **Resumo:** `maiores` ordena pela representação em texto.
- **Cenário de falha concreto:** `maiores([9, 10, 100])` devolve `[9, 100, 10]`.
- **Como você verificou:** `key=str` produz ordem lexicográfica.

ACHADO 1.22 · impeditivo · loja/relatorio.py:26
- **Resumo:** `pagina` trata a numeração como começando em 0.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` pula os primeiros 20 pedidos.
- **Como você verificou:** a docstring diz que a primeira é a 1, então o início é `(numero - 1) * tamanho`.

ACHADO 1.23 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas capturam `taxa` por referência, e todas usam a última.
- **Cenário de falha concreto:** com `{"a": 0.1, "b": 0.5}`, a função de `a` aplica 50%.
- **Como você verificou:** é o escopo de closure em compreensões, e a `taxa` não é fixada como argumento padrão.

ACHADO 1.24 · impeditivo · loja/relatorio.py:40
- **Resumo:** `media_dos_pagos` usa divisão inteira.
- **Cenário de falha concreto:** pedidos pagos de 10.0 e 11.0 dão média 10.0 em vez de 10.5.
- **Como você verificou:** `//` trunca para baixo também com `float`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
