Revisei as 193 linhas adicionadas, mais `fatura.py` e `modelos.py`. **Não executei nenhum experimento:** o shell recusou o script de reprodução, a segunda vez pedindo aprovação para rodar `python`. A verificação foi por leitura do código, dos chamadores (`git grep`) e da semântica do Python, e os valores abaixo são deduzidos, não observados.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo:** `subtotal` faz o inverso da docstring (a tupla sai com `arredonda=True`, o padrão, e o número solto com `False`), o que quebra chamadores.
- **Cenário de falha concreto:** `fatura.valor_da_fatura(itens)` faz `round(tupla, 2)` e levanta `TypeError`. `relatorio.resumo` com um pedido pago faz `float[0]` e também levanta `TypeError`.
- **Como você verificou:** li as linhas 7-12, `fatura.py:5` (não alterado, funcionava com o retorno numérico da `main`) e `relatorio.py:14`. Ao corrigir, ajuste juntos os `[0]` de `caixa.py:76` e `relatorio.py:37`, que dependem do comportamento atual.

ACHADO 1.2 · impeditivo · loja/precos.py:19
- **Resumo:** `or 10` troca o percentual 0 por 10.
- **Cenário de falha concreto:** `percentual_do_cupom({"percentual": 0})` devolve 10 e dá desconto num cupom que é só de registro.
- **Como você verificou:** `0 or 10` vale 10, e a docstring diz que só o cupom sem o campo vale 10.

ACHADO 1.3 · impeditivo · loja/precos.py:24
- **Resumo:** o limite do frete grátis fica de fora por usar `>` em vez de `>=`.
- **Cenário de falha concreto:** `frete(200.0)` devolve 25.0.
- **Como você verificou:** a docstring e o nome da constante dizem "a partir de".

ACHADO 1.4 · impeditivo · loja/precos.py:33
- **Resumo:** as parcelas são todas iguais e arredondadas, então a soma pode diferir do total.
- **Cenário de falha concreto:** `parcelas(100, 3)` devolve três de 33.33, somando 99.99.
- **Como você verificou:** conta direta contra a docstring, "soma é exatamente o total".

ACHADO 1.5 · impeditivo · loja/precos.py:41
- **Resumo:** `except Exception: return 0` aceita texto inválido como quantidade zero.
- **Cenário de falha concreto:** `le_quantidade("abc")` devolve 0, sem erro.
- **Como você verificou:** a docstring diz "texto inválido é erro".

ACHADO 1.6 · impeditivo · loja/relatorio.py:8
- **Resumo:** `timedelta.seconds` ignora os dias, e `atrasados` sempre devolve lista vazia.
- **Cenário de falha concreto:** um pedido não pago criado há 3 dias não aparece.
- **Como você verificou:** `.seconds` fica entre 0 e 86399, logo nunca é maior que 86400.

ACHADO 1.7 · impeditivo · loja/relatorio.py:15
- **Resumo:** o gerador `pagos` é consumido pela soma antes da contagem.
- **Cenário de falha concreto:** com pedidos pagos, corrigido o `TypeError` de 1.1, `quantidade` sai 0.
- **Como você verificou:** as linhas 13-15 iteram o mesmo gerador duas vezes.

ACHADO 1.8 · impeditivo · loja/relatorio.py:21
- **Resumo:** `key=str` ordena os valores como texto.
- **Cenário de falha concreto:** `maiores([9, 10, 100], 2)` devolve `[9, 100]` em vez de `[100, 10]`.
- **Como você verificou:** em ordem decrescente de texto, `"9" > "100" > "10"`.

ACHADO 1.9 · impeditivo · loja/relatorio.py:26
- **Resumo:** a paginação começa em 1, mas o início não desconta 1.
- **Cenário de falha concreto:** `pagina(pedidos, 1)` devolve os itens 20 a 39 e pula os 20 primeiros.
- **Como você verificou:** `inicio = 1 * 20`, contra a docstring "a primeira é a 1".

ACHADO 1.10 · impeditivo · loja/relatorio.py:32
- **Resumo:** as lambdas capturam `taxa` por referência, e todas usam a da última faixa.
- **Cenário de falha concreto:** com `{"a": 0.1, "b": 0.5}`, a faixa `"a"` aplicada a 100 devolve 50 em vez de 90.
- **Como você verificou:** closures em compreensões ligam a variável tardiamente, e não há `taxa=taxa`.

ACHADO 1.11 · impeditivo · loja/relatorio.py:40
- **Resumo:** a média usa divisão inteira e trunca o resultado.
- **Cenário de falha concreto:** pedidos pagos de 10.0 e 11.0 dão 10.0 em vez de 10.5.
- **Como você verificou:** `21.0 // 2` vale 10.0.

ACHADO 1.12 · impeditivo · loja/caixa.py:13
- **Resumo:** o cache usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto:** `cotacao("x", 100)` seguido de `cotacao("x", 100, "atacado")` devolve 100.0 em vez de 80.0.
- **Como você verificou:** as linhas 13-15 mostram que a segunda chamada não recalcula.

ACHADO 1.13 · impeditivo · loja/caixa.py:22
- **Resumo:** `limpa_zerados` apaga chaves do dicionário enquanto o percorre.
- **Cenário de falha concreto:** `{"a": 0, "b": 1}` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou:** o laço da linha 20 itera o próprio `saldo`, sem cópia.

ACHADO 1.14 · impeditivo · loja/caixa.py:28
- **Resumo:** `CEP.match` só ancora o início e aceita sobras no fim.
- **Cenário de falha concreto:** `cep_valido("01000-0009999")` devolve `True`.
- **Como você verificou:** o padrão da linha 6 não tem `$`; o correto é `fullmatch`.

ACHADO 1.15 · impeditivo · loja/caixa.py:35
- **Resumo:** remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto:** com dois cancelados seguidos, o segundo permanece.
- **Como você verificou:** após `remove`, o segundo passa ao índice 0 e o iterador avança para o índice 1.

ACHADO 1.16 · impeditivo · loja/caixa.py:39
- **Resumo:** o padrão `datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto:** um recibo emitido horas depois da carga do módulo traz o horário da carga.
- **Como você verificou:** a assinatura contradiz a docstring "horário da emissão".

ACHADO 1.17 · impeditivo · loja/caixa.py:46
- **Resumo:** valores em ponto flutuante são comparados com `==`.
- **Cenário de falha concreto:** `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou:** a soma é `0.30000000000000004`, e `Item.preco` é `float` em `modelos.py`.

ACHADO 1.18 · impeditivo · loja/caixa.py:53
- **Resumo:** `Cliente` define `__eq__` sem `__hash__` e deixa de ser hasheável.
- **Cenário de falha concreto:** `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou:** o Python define `__hash__ = None` nesse caso, e a linha 58 usa `set`.

ACHADO 1.19 · impeditivo · loja/caixa.py:63
- **Resumo:** a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto:** com `{"tabelas": {"v": 1}}` e fator 2, a original passa a ter `v == 2`.
- **Como você verificou:** `dict(config)` compartilha o dicionário `tabelas`, alterado na linha 64.

ACHADO 1.20 · impeditivo · loja/caixa.py:70
- **Resumo:** `zip` trunca na sequência menor, e itens não entregues passam na conferência.
- **Cenário de falha concreto:** `confere_entrega([item], [])` devolve `True`.
- **Como você verificou:** `all` de um iterável vazio é `True`, e não há comparação de tamanhos.

ACHADO 1.21 · impeditivo · loja/caixa.py:75
- **Resumo:** o modo `"w"` sobrescreve o livro do dia a cada venda.
- **Cenário de falha concreto:** depois de registrar os pedidos 1 e 2, o arquivo só contém o 2.
- **Como você verificou:** a docstring diz "Acrescenta", o que pede modo `"a"`.

ACHADO 1.22 · impeditivo · loja/estoque.py:15
- **Resumo:** `reserva` debita item a item antes de verificar os seguintes.
- **Cenário de falha concreto:** com saldo `a=5, b=0` e pedido de um de cada, levanta `SemEstoque("b")`, mas `a` já ficou 4.
- **Como você verificou:** as linhas 12-15 não têm validação prévia nem reversão, contra "tudo ou nada".

ACHADO 1.23 · impeditivo · loja/estoque.py:19
- **Resumo:** a lista padrão de `historico` é compartilhada entre chamadas.
- **Cenário de falha concreto:** `historico("a", 1)` e depois `historico("b", 2)` devolve os dois movimentos.
- **Como você verificou:** o padrão mutável `[]` contradiz "movimentos do sku nesta chamada".

ACHADO 1.24 · impeditivo · loja/estoque.py:7
- **Resumo:** `disponivel` compara cada linha isoladamente e não soma linhas do mesmo `sku`.
- **Cenário de falha concreto:** com saldo 5 e duas linhas de 3 unidades de `a`, devolve `True`, embora o pedido exija 6.
- **Como você verificou:** não há agregação, e `Pedido.itens` é uma lista que não impede `sku` repetido.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
