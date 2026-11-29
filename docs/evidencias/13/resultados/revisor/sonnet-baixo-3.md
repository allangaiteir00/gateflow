Revisei o diff linha a linha. A execução do script Python de teste foi barrada por falta de aprovação, então não rodei nada. As verificações abaixo vêm da leitura do código, de `fatura.py` e `modelos.py`, de uma busca por chamadores e da semântica da linguagem.

ACHADO 1.1 · impeditivo · loja/precos.py:11
- **Resumo**: `subtotal` agora devolve a tupla `(valor, unidades)` por padrão, e antes devolvia um número, o que quebra o chamador existente.
- **Cenário de falha concreto**: `fatura.valor_da_fatura(itens)` executa `round(tupla, 2)` e levanta `TypeError`.
- **Como você verificou**: comparei com a versão de `main` mostrada no diff e li `loja/fatura.py:5`, que não foi atualizado.

ACHADO 1.2 · impeditivo · loja/relatorio.py:14
- **Resumo**: `resumo` indexa com `[0]` o retorno de `subtotal(..., arredonda=False)`, que é um número, ao contrário do que diz a docstring de `subtotal` (`precos.py:10-11`).
- **Cenário de falha concreto**: qualquer pedido pago com itens levanta `TypeError: 'float' object is not subscriptable`.
- **Como você verificou**: o ramo `if not arredonda: return valor` devolve um escalar.

ACHADO 1.3 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` é consumido na soma, e a contagem sobre ele fica sempre zero.
- **Cenário de falha concreto**: com dois pedidos pagos, mesmo depois de corrigir o 1.2, o resultado traz `quantidade: 0`.
- **Como você verificou**: `pagos` é uma expressão geradora, percorrida por `sum` antes de `list(pagos)`.

ACHADO 1.4 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` transforma o percentual 0 em 10.
- **Cenário de falha concreto**: `percentual_do_cupom({"percentual": 0})` devolve 10, e um cupom só de registro dá desconto.
- **Como você verificou**: 0 é falso em Python, e a docstring exige que 0 seja preservado.

ACHADO 1.5 · impeditivo · loja/precos.py:24
- **Resumo**: a comparação usa `>`, mas o frete é grátis "a partir de" 200.
- **Cenário de falha concreto**: `frete(200.0)` devolve 25.0.
- **Como você verificou**: comparei a condição com a docstring e o nome da constante.

ACHADO 1.6 · impeditivo · loja/precos.py:33
- **Resumo**: parcelas iguais e arredondadas não somam o total.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três vezes 33.33, soma 99.99.
- **Como você verificou**: fiz a conta contra a garantia da docstring.

ACHADO 1.7 · impeditivo · loja/precos.py:41
- **Resumo**: texto inválido devolve 0 em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0, e a entrada errada passa como quantidade zero.
- **Como você verificou**: o `except Exception` retorna 0, contra "texto inválido é erro".

ACHADO 1.8 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache de cotação usa só o `sku` como chave e ignora `base` e `tabela`.
- **Cenário de falha concreto**: depois de `cotacao("a", 10)`, a chamada `cotacao("a", 10, "atacado")` devolve 10.0 em vez de 8.0.
- **Como você verificou**: li a chave de leitura e escrita de `_cotacoes`.

ACHADO 1.9 · impeditivo · loja/caixa.py:20
- **Resumo**: `limpa_zerados` apaga chaves do dicionário enquanto o percorre.
- **Cenário de falha concreto**: `limpa_zerados({"a": 0})` levanta `RuntimeError: dictionary changed size during iteration`.
- **Como você verificou**: o `del` ocorre dentro do `for sku in saldo`, sem cópia das chaves.

ACHADO 1.10 · impeditivo · loja/caixa.py:28
- **Resumo**: `CEP.match` não exige o fim da string.
- **Cenário de falha concreto**: `cep_valido("12345-6789")` ou `"12345-678abc"` devolve `True`.
- **Como você verificou**: o padrão não tem âncora e não é usado `fullmatch`.

ACHADO 1.11 · impeditivo · loja/caixa.py:33
- **Resumo**: remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto**: com dois cancelados consecutivos, o segundo permanece na lista.
- **Como você verificou**: o iterador avança o índice depois que `remove` desloca os itens.

ACHADO 1.12 · impeditivo · loja/caixa.py:39
- **Resumo**: o padrão `datetime.now()` é avaliado uma única vez, na definição da função.
- **Cenário de falha concreto**: todos os recibos emitidos sem argumento saem com o horário da importação do módulo.
- **Como você verificou**: o valor padrão está na assinatura.

ACHADO 1.13 · impeditivo · loja/caixa.py:46
- **Resumo**: `quitado` compara somas de `float` com igualdade exata.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou**: a soma é 0.30000000000000004, e `Item.preco` é `float` em `modelos.py`.

ACHADO 1.14 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__`, então não é hashável.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` levanta `TypeError: unhashable type`.
- **Como você verificou**: Python define `__hash__ = None` nesse caso, e a linha 58 usa `set`.

ACHADO 1.15 · impeditivo · loja/caixa.py:64
- **Resumo**: a cópia rasa faz `com_acrescimo` alterar a configuração original.
- **Cenário de falha concreto**: depois da chamada, `config["tabelas"][tabela]` também tem o novo fator.
- **Como você verificou**: `dict(config)` compartilha o dicionário aninhado `tabelas`.

ACHADO 1.16 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` trunca na lista menor e aprova uma entrega incompleta.
- **Cenário de falha concreto**: `confere_entrega([item], [])` devolve `True`.
- **Como você verificou**: `all` sobre um iterável vazio é `True`, e não há comparação de tamanhos.

ACHADO 1.17 · impeditivo · loja/caixa.py:75
- **Resumo**: o modo `"w"` sobrescreve o livro em vez de acrescentar.
- **Cenário de falha concreto**: após duas vendas no mesmo arquivo, só a segunda fica registrada.
- **Como você verificou**: comparei o modo de abertura com "Acrescenta a venda".

ACHADO 1.18 · impeditivo · loja/estoque.py:13
- **Resumo**: `reserva` debita item a item e não desfaz quando um item posterior falta.
- **Cenário de falha concreto**: com saldo `a=5, b=0` e pedido de a e b, é levantado `SemEstoque`, mas `a` já foi debitado.
- **Como você verificou**: a validação e a mutação estão no mesmo laço, contra "tudo ou nada".

ACHADO 1.19 · impeditivo · loja/estoque.py:7
- **Resumo**: `disponivel` confere cada linha isoladamente e não soma linhas repetidas do mesmo sku.
- **Cenário de falha concreto**: com saldo `a=1` e duas linhas de `a` com quantidade 1, devolve `True`, mas `reserva` falha na segunda.
- **Como você verificou**: não há agregação por sku, e nada em `modelos.py` impede linhas repetidas.

ACHADO 1.20 · impeditivo · loja/estoque.py:19
- **Resumo**: a lista padrão mutável acumula movimentos entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou**: `registro=[]` é compartilhado, contra "movimentos do sku nesta chamada".

ACHADO 1.21 · impeditivo · loja/relatorio.py:8
- **Resumo**: `timedelta.seconds` ignora os dias e nunca passa de 86399.
- **Cenário de falha concreto**: `atrasados` devolve sempre uma lista vazia, mesmo para um pedido de três dias atrás.
- **Como você verificou**: pela definição de `timedelta`, o intervalo completo vem de `total_seconds()`.

ACHADO 1.22 · impeditivo · loja/relatorio.py:22
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100])` devolve `[9, 100, 10]`.
- **Como você verificou**: apliquei a ordem lexicográfica decrescente ao exemplo.

ACHADO 1.23 · impeditivo · loja/relatorio.py:27
- **Resumo**: a paginação começa em 1, mas o início não subtrai 1.
- **Cenário de falha concreto**: com 40 pedidos, a página 1 devolve os de índice 20 a 39 e os 20 primeiros ficam inacessíveis pela numeração válida.
- **Como você verificou**: calculei `inicio = 1 * 20`.

ACHADO 1.24 · impeditivo · loja/relatorio.py:33
- **Resumo**: as lambdas capturam `taxa` por referência tardia.
- **Cenário de falha concreto**: com faixas `a=0.1` e `b=0.5`, a função de `a` aplicada a 100 devolve 50 em vez de 90.
- **Como você verificou**: todas as lambdas leem a mesma variável da compreensão, que termina no último valor.

ACHADO 1.25 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira e descarta a fração.
- **Cenário de falha concreto**: valores 3.0 e 4.0 dão 3.0 em vez de 3.5.
- **Como você verificou**: `//` arredonda para baixo mesmo com `float`.

REVISÃO · ângulo 1 · achados: 25 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
