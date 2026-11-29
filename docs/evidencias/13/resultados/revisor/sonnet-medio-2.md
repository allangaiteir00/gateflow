Verifiquei tudo por **leitura estática** do código, dos chamadores (grep) e da semântica do Python. A execução do script de experimentos não foi autorizada, então os resultados abaixo são deduzidos, não observados.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo:** `subtotal` devolve só o valor quando `arredonda=False` e a tupla quando arredonda, o contrário da docstring, e os chamadores quebram.
- **Cenário de falha concreto:** `fatura.valor_da_fatura(itens)` faz `round(tupla, 2)` e levanta `TypeError`. `relatorio.resumo` com um pedido pago faz `float[0]` (ou `int[0]`) e também levanta `TypeError`.
- **Como você verificou:** comparei com `main`, onde o retorno era um número, e segui os quatro chamadores. `caixa.py:76` e `relatorio.py:37` usam `[0]` no modo padrão, então precisam mudar junto com a correção.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo:** `or 10` transforma o percentual 0 em 10.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})` devolve 10, e um cupom só de registro dá desconto.
- **Como você verificou:** a docstring diz que 0 é válido e `0 or 10 == 10`. O padrão deve valer só para campo ausente.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo:** o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto:** `frete(200.0)` devolve 25.0.
- **Como você verificou:** o nome da constante e a docstring dizem "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo:** as parcelas iguais e arredondadas não somam o total.
- **Cenário de falha concreto:** `parcelas(100, 3)` devolve três vezes 33.33, soma 99.99.
- **Como você verificou:** fiz a conta contra a docstring ("soma é exatamente o total"). Não há distribuição do resto.

ACHADO 1.5 · impeditivo · loja/precos.py:42
- **Resumo:** texto inválido devolve 0 em vez de erro.
- **Cenário de falha concreto:** `le_quantidade("abc")` devolve 0, indistinguível de uma quantidade zero digitada.
- **Como você verificou:** a docstring diz "texto inválido é erro", e o `except Exception` engole o `ValueError` de `int`.

ACHADO 1.6 · impeditivo · loja/estoque.py:15
- **Resumo:** `reserva` debita item a item, antes de validar o pedido inteiro.
- **Cenário de falha concreto:** com saldo `a=5, b=0` e pedido de `a` e `b`, `a` cai para 4 e depois sobe `SemEstoque("b")`.
- **Como você verificou:** o laço não tem pré-validação nem rollback, contra o "tudo ou nada" da docstring.

ACHADO 1.7 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` não soma linhas repetidas do mesmo sku.
- **Cenário de falha concreto:** com saldo `a=1` e duas linhas de `a` com quantidade 1, devolve `True`, mas o saldo não cobre o pedido.
- **Como você verificou:** cada item é comparado isoladamente com o saldo integral. Nada em `Pedido` impede sku repetido.

ACHADO 1.8 · impeditivo · loja/estoque.py:19
- **Resumo:** o default mutável `registro=[]` é compartilhado entre chamadas.
- **Cenário de falha concreto:** `historico("a", 1)` seguido de `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou:** o default é criado uma só vez, e a docstring promete os movimentos "nesta chamada".

ACHADO 1.9 · impeditivo · loja/caixa.py:13
- **Resumo:** a chave do cache de `cotacao` é só o sku e ignora `tabela` e `base`.
- **Cenário de falha concreto:** `cotacao("a", 10)` e depois `cotacao("a", 10, "atacado")` devolvem 10.0 nas duas, quando a segunda deveria ser 8.0.
- **Como você verificou:** o valor guardado depende dos três argumentos, e não há invalidação no arquivo.

ACHADO 1.10 · impeditivo · loja/caixa.py:22
- **Resumo:** `limpa_zerados` apaga chaves enquanto itera o próprio dicionário.
- **Cenário de falha concreto:** qualquer saldo com um sku `<= 0` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** o laço itera `saldo` diretamente, sem cópia das chaves.

ACHADO 1.11 · impeditivo · loja/caixa.py:28
- **Resumo:** `CEP.match` aceita texto sobrando depois do CEP.
- **Cenário de falha concreto:** `cep_valido("12345-6789xx")` devolve `True`.
- **Como você verificou:** o padrão não tem `$` e `match` só ancora no início. O correto é `fullmatch`.

ACHADO 1.12 · impeditivo · loja/caixa.py:35
- **Resumo:** remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto:** com dois pedidos cancelados seguidos, o segundo permanece na lista.
- **Como você verificou:** o iterador avança por índice enquanto `remove` desloca os elementos.

ACHADO 1.13 · impeditivo · loja/caixa.py:39
- **Resumo:** `emitido=datetime.now()` é avaliado uma vez, na importação.
- **Cenário de falha concreto:** um recibo emitido horas depois sai com o horário em que o processo subiu.
- **Como você verificou:** defaults são avaliados na definição da função, contra o "horário da emissão" da docstring.

ACHADO 1.14 · impeditivo · loja/caixa.py:46
- **Resumo:** `quitado` compara somas em ponto flutuante com `==`.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma é 0.30000000000000004, e os preços do modelo são `float`.

ACHADO 1.15 · impeditivo · loja/caixa.py:58
- **Resumo:** `Cliente` define `__eq__` sem `__hash__`, então não pode entrar em `set`.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou:** definir `__eq__` na classe torna `__hash__` igual a `None`, e a classe não o redefine.

ACHADO 1.16 · impeditivo · loja/caixa.py:63
- **Resumo:** a cópia rasa deixa `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto:** depois de `com_acrescimo(cfg, "varejo", 2)`, `cfg["tabelas"]["varejo"]` também é 2.
- **Como você verificou:** `dict(config)` compartilha o dicionário interno `tabelas`, contra a docstring.

ACHADO 1.17 · impeditivo · loja/caixa.py:70
- **Resumo:** `zip` ignora itens sem par.
- **Cenário de falha concreto:** `confere_entrega([item], [])` devolve `True` sem nada entregue.
- **Como você verificou:** `zip` para na sequência mais curta e `all` de vazio é `True`. Não há checagem de tamanho.

ACHADO 1.18 · impeditivo · loja/caixa.py:75
- **Resumo:** o modo `"w"` sobrescreve o livro do dia a cada venda.
- **Cenário de falha concreto:** após duas vendas no mesmo caminho, só a segunda fica no arquivo.
- **Como você verificou:** a docstring diz "Acrescenta", o que pede o modo `"a"`.

ACHADO 1.19 · impeditivo · loja/relatorio.py:8
- **Resumo:** `timedelta.seconds` ignora os dias e nunca passa de 86399.
- **Cenário de falha concreto:** um pedido não pago há 3 dias não aparece, e a função sempre devolve lista vazia.
- **Como você verificou:** pela definição de `timedelta`, `.seconds < 86400`. O correto é `total_seconds()`.

ACHADO 1.20 · impeditivo · loja/relatorio.py:15
- **Resumo:** o gerador `pagos` já foi consumido pela soma quando é contado.
- **Cenário de falha concreto:** com pedidos pagos, `quantidade` sai 0 mesmo depois de corrigido o achado 1.1.
- **Como você verificou:** a linha 14 percorre o gerador inteiro sempre que `pedidos` não é vazio.

ACHADO 1.21 · impeditivo · loja/relatorio.py:21
- **Resumo:** `key=str` ordena os valores como texto.
- **Cenário de falha concreto:** `maiores([9, 100, 20])` devolve `[9, 20, 100]`.
- **Como você verificou:** a ordem lexicográfica decrescente é "9", "20", "100".

ACHADO 1.22 · impeditivo · loja/relatorio.py:26
- **Resumo:** a paginação trata a primeira página como 0.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` devolve os itens 20 a 39 e pula os 20 primeiros.
- **Como você verificou:** a docstring diz "a primeira é a 1", logo o início é `(numero - 1) * tamanho`.

ACHADO 1.23 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas capturam `taxa` por referência, e todas usam a última.
- **Cenário de falha concreto:** com faixas `a=0.1` e `b=0.5`, a função de `a` aplicada a 100 devolve 50.
- **Como você verificou:** há closure tardia na compreensão, sem vínculo por argumento default.

ACHADO 1.24 · impeditivo · loja/relatorio.py:40
- **Resumo:** a média usa divisão inteira.
- **Cenário de falha concreto:** um único pedido pago de 1.50 dá média 1.0.
- **Como você verificou:** `//` trunca para baixo mesmo com `float`.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
