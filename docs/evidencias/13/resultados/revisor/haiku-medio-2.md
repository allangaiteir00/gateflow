Não consegui executar os experimentos: o comando Python foi bloqueado por exigir aprovação nesta sessão. Os cenários abaixo foram checados pela semântica do Python e pelo código. O `git grep` confirmou um chamador real (`loja/fatura.py:5`).

ACHADO 1.1 · impeditivo · loja/caixa.py:13
- `cotacao` guarda o cache só por `sku`, ignorando `base` e `tabela`.
- Cenário: `cotacao("A", 10, "varejo")` devolve 10.0; depois `cotacao("A", 10, "atacado")` devolve 10.0 em vez de 8.0.
- Verificação: leitura do código; a chave do dict é só `sku`.

ACHADO 1.2 · impeditivo · loja/caixa.py:20
- `limpa_zerados` apaga chaves do dict enquanto itera sobre ele.
- Cenário: `limpa_zerados({"a": 0, "b": 1})` levanta `RuntimeError: dictionary changed size during iteration`.
- Verificação: comportamento padrão do dict em Python ao mudar de tamanho durante a iteração.

ACHADO 1.3 · impeditivo · loja/caixa.py:28
- `cep_valido` usa `CEP.match` sem âncora final, então aceita texto extra depois do CEP.
- Cenário: `cep_valido("12345-678999")` devolve `True`, embora o docstring diga "formato 00000-000".
- Verificação: `re.match` só ancora no início; a regex não tem `$` nem `fullmatch`.

ACHADO 1.4 · impeditivo · loja/caixa.py:33
- `sem_cancelados` remove da lista enquanto itera sobre ela, e isso pula o elemento seguinte.
- Cenário: com `[c1(cancelado), c2(cancelado)]`, após remover c1 o índice avança e c2 fica na lista.
- Verificação: iteração com remoção em list pula elementos; o docstring diz que os cancelados são removidos.

ACHADO 1.5 · impeditivo · loja/caixa.py:39
- `emitido=datetime.now()` é avaliado uma vez, na importação do módulo.
- Cenário: todo recibo gerado depois de um dia do processo sai com a data de quando o módulo foi importado.
- Verificação: o default de parâmetro é avaliado na definição da função.

ACHADO 1.6 · sugestão · loja/caixa.py:46
- `quitado` compara a soma de floats com `==`.
- Cenário: `quitado([0.1, 0.2], 0.3)` devolve `False`. A soma de floats não é exata.
- Verificação: `0.1 + 0.2 != 0.3` em ponto flutuante. Como `subtotal` arredonda a centavos, a comparação só falha quando os pagamentos vêm de valores não arredondados.

ACHADO 1.7 · impeditivo · loja/caixa.py:58
- `Cliente` define `__eq__` sem `__hash__`, então fica não-hasheável, e `clientes_unicos` chama `set(clientes)`.
- Cenário: `clientes_unicos([Cliente(1), Cliente(1)])` levanta `TypeError: unhashable type: 'Cliente'`.
- Verificação: em Python 3, definir `__eq__` sem `__hash__` define `__hash__ = None`.

ACHADO 1.8 · impeditivo · loja/caixa.py:64
- `com_acrescimo` faz `dict(config)`, uma cópia rasa, e depois muda `nova["tabelas"]`, que é o mesmo objeto da original.
- Cenário: após `com_acrescimo(cfg, "varejo", 2.0)`, `cfg["tabelas"]["varejo"]` vira 2.0.
- Verificação: `dict()` copia só o nível de fora. O docstring diz "a original não muda", e isso é falso.

ACHADO 1.9 · impeditivo · loja/caixa.py:70
- `confere_entrega` usa `zip`, que trunca pelo menor tamanho, e `all([])` é `True`.
- Cenário: com itens `[1, 2]` e entregues `[1]`, o resultado é `True` mesmo com um item faltando. Com listas vazias também dá `True`.
- Verificação: `zip` para no menor iterável; `all` de vazio é `True`.

ACHADO 1.10 · impeditivo · loja/caixa.py:75
- `registra_venda` abre o livro com modo `"w"`, que apaga o conteúdo, mas o docstring diz "Acrescenta a venda ao livro do dia".
- Cenário: cada venda nova apaga as anteriores do arquivo.
- Verificação: `open(..., "w")` trunca o arquivo; o modo para acrescentar é `"a"`.

ACHADO 1.11 · impeditivo · loja/estoque.py:15
- `reserva` diminui o saldo item a item e só levanta `SemEstoque` depois de já ter alterado alguns itens. O docstring promete "tudo ou nada".
- Cenário: saldo `{"a": 5, "b": 0}` com itens `[("a", 2), ("b", 1)]`. A chamada levanta `SemEstoque("b")`, mas o saldo de "a" já virou 3.
- Verificação: a ordem das operações no código, checando antes de subtrair cada item.

ACHADO 1.12 · impeditivo · loja/estoque.py:19
- `historico` usa `registro=[]` como default mutável, que é compartilhado entre chamadas.
- Cenário: `historico("a", 1)` seguido de `historico("b", 2)` devolve `[("a", 1), ("b", 2)]`, mesmo sem o registro ser passado.
- Verificação: default de parâmetro mutável é criado uma vez, na definição da função.

ACHADO 1.13 · impeditivo · loja/precos.py:7
- O default de `subtotal` mudou para `arredonda=True`, e agora ele devolve uma tupla `(valor, quantidade)`. O chamador em `loja/fatura.py:5` faz `round(precos.subtotal(itens), 2)`, e `round` sobre tupla levanta `TypeError`.
- Cenário: qualquer chamada de `fatura` com itens quebra.
- Verificação: `git grep` mostrou o chamador; o tipo de retorno mudou no próprio hunk. Pode haver outros chamadores fora do que o grep pegou.

ACHADO 1.14 · impeditivo · loja/precos.py:19
- `percentual_do_cupom` usa `or 10`, então o valor 0 vira 10, embora o docstring diga que 0 é "cupom só de registro".
- Cenário: `percentual_do_cupom({"percentual": 0})` devolve 10 e aplica 10% de desconto.
- Verificação: `0 or 10` é `10` em Python; o docstring contradiz o código.

ACHADO 1.15 · sugestão · loja/precos.py:24
- `frete` usa `valor > FRETE_GRATIS_A_PARTIR`, e o docstring diz "a partir de", o que pediria `>=`.
- Cenário: com `valor == 200.0`, cobra 25 de frete.
- Verificação: comparação direta; a classificação depende da regra de negócio que a issue define, que não aparece no diff.

ACHADO 1.16 · impeditivo · loja/precos.py:34
- `parcelas` repete `round(total / n, 2)` n vezes, e a soma não bate com o total. O docstring diz "soma é exatamente o total".
- Cenário: `parcelas(100, 3)` devolve `[33.33, 33.33, 33.33]`, somando 99.99.
- Verificação: `round(100/3, 2) * 3 = 99.99`.

ACHADO 1.17 · impeditivo · loja/precos.py:42
- `le_quantidade` devolve 0 quando o texto é inválido. O docstring diz "texto inválido é erro".
- Cenário: `le_quantidade("abc")` devolve 0 sem erro, e o pedido passa com quantidade zero.
- Verificação: o `except Exception` retorna 0; só o caso negativo levanta erro.

ACHADO 1.18 · impeditivo · loja/relatorio.py:8
- `atrasados` usa `.seconds`, que ignora os dias do `timedelta`.
- Cenário: um pedido de 2 dias e 1 hora atrás tem `.seconds == 3600`, então não é considerado atrasado.
- Verificação: `timedelta.seconds` é só a parte de segundos, entre 0 e 86399.

ACHADO 1.19 · impeditivo · loja/relatorio.py:15
- `resumo` consome o gerador `pagos` ao calcular `total`, e depois `len(list(pagos))` dá 0.
- Cenário: com dois pedidos pagos, `quantidade` sai 0 e `total` sai certo.
- Verificação: gerador só pode ser consumido uma vez.

ACHADO 1.20 · impeditivo · loja/relatorio.py:21
- `maiores` ordena com `key=str`, o que ordena como texto.
- Cenário: `maiores([10, 9, 100])` devolve `[9, 100, 10]`, e não os maiores em ordem numérica.
- Verificação: `sorted(..., key=str, reverse=True)` compara "9" > "100" > "10".

ACHADO 1.21 · impeditivo · loja/relatorio.py:27
- `pagina` começa em 0, mas o docstring diz "a primeira é a 1".
- Cenário: `pagina(pedidos, 1)` devolve a segunda página, e `pagina(pedidos, 0)` devolve a primeira.
- Verificação: `inicio = numero * tamanho` sem subtrair 1.

ACHADO 1.22 · impeditivo · loja/relatorio.py:32
- `descontos_por_faixa` cria lambdas dentro de um dict comprehension, e todas capturam a variável `taxa` pelo nome, não pelo valor.
- Cenário: com `{"a": 0.1, "b": 0.5}`, `descontos["a"](100)` devolve 50 em vez de 90.
- Verificação: closure em Python captura a variável, e após o loop ela vale o último valor.

ACHADO 1.23 · impeditivo · loja/relatorio.py:40
- `media_dos_pagos` usa `//`, divisão inteira, e o resultado não é a média.
- Cenário: com valores `[10.5, 20.7]`, o retorno é 15.0 em vez de 15.6.
- Verificação: `//` trunca o quociente, e o docstring diz "média".

REVISÃO · ângulo 1 · achados: 23 · REQUER MUDANÇAS
