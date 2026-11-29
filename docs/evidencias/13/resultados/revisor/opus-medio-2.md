Ângulo 1, linha a linha. Não consegui executar nada: todo comando Python ficou pendente de aprovação e a gravação de script no Temp foi bloqueada. Por isso cada achado abaixo foi conferido no código real dos arquivos (com Grep e Read) e raciocinado pelas regras do Python, sem rodar. O valor de entrada citado em cada um serve como teste rápido para confirmar.

ACHADO 1.1 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache `_cotacoes` usa só o `sku` como chave e ignora `tabela` e `base`.
- **Cenário de falha concreto**: `cotacao("a", 100)` devolve 100.0. Depois disso, `cotacao("a", 100, "atacado")` devolve 100.0 em vez de 80.0. A ordem inversa também falha: o varejo passa a sair com o preço de atacado.
- **Como você verificou**: a linha 13 testa só `sku not in _cotacoes`. A chave não inclui a tabela, então o valor da primeira chamada é devolvido em todas as seguintes.

ACHADO 1.2 · impeditivo · loja/caixa.py:20
- **Resumo**: `limpa_zerados` apaga chaves do dict enquanto percorre esse mesmo dict.
- **Cenário de falha concreto**: `limpa_zerados({"a": 0, "b": 1})` lança `RuntimeError: dictionary changed size during iteration`. Basta um único sku zerado para a função quebrar.
- **Como você verificou**: há `del saldo[sku]` dentro de `for sku in saldo` (linhas 20–22). No Python 3 isso sempre levanta erro na próxima volta do loop.

ACHADO 1.3 · impeditivo · loja/caixa.py:28
- **Resumo**: `CEP.match` só confere o começo do texto, então aceita CEP com sobra no fim.
- **Cenário de falha concreto**: `cep_valido("12345-6789")` e `cep_valido("12345-678abc")` devolvem `True`. Pela docstring, só "00000-000" é válido.
- **Como você verificou**: o padrão `\d{5}-\d{3}` não tem `$` e a chamada é `.match`, não `.fullmatch` (linhas 6 e 28).

ACHADO 1.4 · impeditivo · loja/caixa.py:33
- **Resumo**: `sem_cancelados` remove itens da lista enquanto a percorre, e com isso pula o elemento seguinte a cada remoção.
- **Cenário de falha concreto**: com dois cancelados seguidos, `[c1, c2, ok]`, o resultado é `[c2, ok]`: um pedido cancelado continua na lista.
- **Como você verificou**: há `pedidos.remove(p)` dentro de `for p in pedidos` (linhas 33–35). O índice do iterador avança enquanto a lista encolhe.

ACHADO 1.5 · impeditivo · loja/caixa.py:39
- **Resumo**: o valor padrão `emitido=datetime.now()` é calculado uma vez só, quando o módulo é importado.
- **Cenário de falha concreto**: todos os recibos emitidos sem passar `emitido` saem com o mesmo horário, o do import. Pela docstring deveria ser o horário de cada emissão.
- **Como você verificou**: valores padrão de função são avaliados quando o `def` roda (linha 39).

ACHADO 1.6 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas de float com `==`.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve `False`, porque `0.1 + 0.2 == 0.30000000000000004`. Um pagamento que fecha o total aparece como não quitado.
- **Como você verificou**: a linha 46 faz `sum(pagamentos) == total` sem tolerância e sem `Decimal`.

ACHADO 1.7 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__`, e por isso deixa de poder entrar num `set`.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` lança `TypeError: unhashable type: 'Cliente'` na linha 58.
- **Como você verificou**: quando uma classe define `__eq__` sem `__hash__`, o Python coloca `__hash__ = None`. A classe (linhas 49–54) não define `__hash__`.

ACHADO 1.8 · impeditivo · loja/caixa.py:63
- **Resumo**: `dict(config)` faz uma cópia rasa, então a configuração original muda, ao contrário do que a docstring diz.
- **Cenário de falha concreto**: com `cfg = {"tabelas": {"v": 1.0}}`, depois de `com_acrescimo(cfg, "v", 2.0)` o próprio `cfg["tabelas"]["v"]` vale 2.0.
- **Como você verificou**: `nova["tabelas"]` é o mesmo objeto que `config["tabelas"]` (linhas 63–64).

ACHADO 1.9 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` para na lista mais curta, então itens sem entrega registrada não são conferidos.
- **Cenário de falha concreto**: dois itens pedidos e `entregues=[1]` (o primeiro certo e o segundo nunca entregue) devolvem `True`.
- **Como você verificou**: a linha 70 não confere `len(itens) == len(entregues)` e não usa `strict=True`.

ACHADO 1.10 · impeditivo · loja/caixa.py:75
- **Resumo**: o arquivo é aberto em modo `"w"`, que apaga o livro do dia a cada venda. A docstring diz "acrescenta".
- **Cenário de falha concreto**: depois de duas chamadas a `registra_venda`, o arquivo guarda só a última venda.
- **Como você verificou**: a linha 75 usa `"w"` em vez de `"a"`.

ACHADO 1.11 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` não é "tudo ou nada": desconta os itens um a um e só lança o erro ao chegar no item que falta.
- **Cenário de falha concreto**: com `saldo={"a": 5, "b": 0}` e itens `[a×2, b×1]`, a função lança `SemEstoque("b")`, mas `saldo["a"]` já ficou em 3.
- **Como você verificou**: a checagem e o desconto acontecem juntos, na mesma volta do loop (linhas 12–15). Não há uma passada antes que confira tudo.

ACHADO 1.12 · impeditivo · loja/estoque.py:19
- **Resumo**: o padrão mutável `registro=[]` é compartilhado entre todas as chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` e depois `historico("b", 2)` devolvem `[("a", 1), ("b", 2)]`. Pela docstring, a segunda chamada deveria devolver só os movimentos dela.
- **Como você verificou**: a lista padrão é criada uma única vez, quando o `def` roda (linha 19).

ACHADO 1.13 · impeditivo · loja/precos.py:10
- **Resumo**: com `arredonda=False`, `subtotal` devolve um float solto em vez da tupla `(valor, unidades)` que a docstring promete. Com `arredonda=True`, devolve tupla. O tipo de retorno muda conforme a flag.
- **Cenário de falha concreto**: `subtotal(itens, arredonda=False)[0]` lança `TypeError: 'float' object is not subscriptable`. É exatamente o que `relatorio.resumo` faz na linha 14 assim que existe um pedido pago.
- **Como você verificou**: a linha 10 tem `return valor` e a linha 11 devolve uma tupla. A docstring da linha 8 diz o contrário.

ACHADO 1.14 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` também troca o percentual 0 por 10. A docstring diz que 0 é um cupom só de registro.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` devolve 10, e um cupom só de registro passa a dar 10% de desconto.
- **Como você verificou**: 0 é falso em Python, então `0 or 10` vale 10. O certo seria `cupom.get("percentual", 10)`.

ACHADO 1.15 · impeditivo · loja/precos.py:24
- **Resumo**: a comparação usa `>`, mas a regra diz "a partir de", que inclui o próprio valor.
- **Cenário de falha concreto**: `frete(200.0)` cobra 25.0, quando deveria ser grátis.
- **Como você verificou**: a linha 24 usa `valor > FRETE_GRATIS_A_PARTIR`, sendo que a constante vale 200.0.

ACHADO 1.16 · impeditivo · loja/precos.py:33
- **Resumo**: `parcelas` repete o valor arredondado em todas as parcelas, e a soma não fecha o total, ao contrário do que a docstring garante.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve `[33.33, 33.33, 33.33]`, que soma 99.99. Falta 0.01.
- **Como você verificou**: as linhas 33–34 não jogam a diferença do arredondamento em nenhuma parcela.

ACHADO 1.17 · impeditivo · loja/precos.py:41
- **Resumo**: texto inválido devolve 0 em silêncio, mas a docstring diz "texto inválido é erro". Além disso, o `except Exception` é amplo demais.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0 e o pedido segue com quantidade zero, sem aviso. Um `texto=None` também cai no mesmo 0, porque o `AttributeError` é engolido.
- **Como você verificou**: as linhas 40–42 têm `except Exception: return 0`.

ACHADO 1.18 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` é só a parte de segundos (de 0 a 86399) e nunca passa de 86400. A função nunca acusa atraso.
- **Cenário de falha concreto**: um pedido não pago criado há exatamente 2 dias tem `.seconds == 0` e não entra na lista. A função sempre devolve `[]`.
- **Como você verificou**: o atributo `.seconds` exclui os dias, e o valor máximo é 86399. O certo é `total_seconds()`.

ACHADO 1.19 · impeditivo · loja/relatorio.py:13
- **Resumo**: em `resumo`, o gerador `pagos` é consumido na soma, e por isso `len(list(pagos))` sempre dá 0. A soma ainda usa `[0]` sobre um float (achado 1.13).
- **Cenário de falha concreto**: sem nenhum pedido pago, o resultado é `{"total": 0, "quantidade": 0}` por acaso. Com um pedido pago, a função quebra com `TypeError`. Mesmo corrigido o `[0]`, `quantidade` sempre seria 0.
- **Como você verificou**: um gerador só pode ser percorrido uma vez (linhas 13–15).

ACHADO 1.20 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os números como texto, não pelo valor.
- **Cenário de falha concreto**: `maiores([9, 10, 100, 2])` devolve `[9, 2, 100]` em vez de `[100, 10, 9]`.
- **Como você verificou**: em ordem de texto, "9" > "2" > "100" > "10".

ACHADO 1.21 · impeditivo · loja/relatorio.py:26
- **Resumo**: a página 1 começa no índice `tamanho`, então a primeira página real nunca aparece.
- **Cenário de falha concreto**: `pagina(list(range(30)), 1, 10)` devolve os itens 10–19. Os itens 0–9 nunca aparecem em nenhuma página.
- **Como você verificou**: a docstring diz "a primeira é a 1", mas a linha 26 faz `numero * tamanho` em vez de `(numero - 1) * tamanho`.

ACHADO 1.22 · impeditivo · loja/relatorio.py:32
- **Resumo**: todas as lambdas capturam a mesma variável `taxa`, que fica com o valor da última faixa.
- **Cenário de falha concreto**: com faixas `{"a": 0.1, "b": 0.5}`, as duas funções aplicam 50%, então `f_a(100) == 50.0`.
- **Como você verificou**: dentro da comprehension, a lambda lê `taxa` só quando é chamada, e aí a variável já guarda o último valor. A correção é `lambda valor, taxa=taxa: ...`.

ACHADO 1.23 · impeditivo · loja/relatorio.py:40
- **Resumo**: `//` faz divisão inteira e trunca a média.
- **Cenário de falha concreto**: com pedidos pagos de 10.0 e 15.0, a função devolve 12.0 em vez de 12.5.
- **Como você verificou**: `25.0 // 2 == 12.0`. O certo é `/`.

Fiquei só no ângulo 1. `loja/fatura.py:5` chama `round(precos.subtotal(itens), 2)`, que agora quebra porque `subtotal` devolve uma tupla. Isso é do ângulo 3, então não entrou como achado aqui.

REVISÃO · ângulo 1 · achados: 23 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
