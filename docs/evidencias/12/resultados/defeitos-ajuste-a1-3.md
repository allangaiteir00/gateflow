Não executei nenhum experimento: o ambiente barrou os três comandos Python que tentei. Todos os achados abaixo vêm da leitura do diff, dos chamadores (via `grep`), de `loja/fatura.py` e de `loja/modelos.py`.

ACHADO 1.1 · impeditivo · loja/precos.py:10
- **Resumo**: os retornos de `subtotal` estão invertidos em relação à docstring: `arredonda=False` devolve escalar, e o padrão devolve tupla.
- **Cenário de falha concreto**: `resumo` com um pedido pago chama `subtotal(..., arredonda=False)[0]` e gera `TypeError` ao indexar um número. Ao corrigir, revisar os `[0]` em `caixa.py:76` e `relatorio.py:37`.
- **Como você verificou**: leitura das linhas 7–12 e dos chamadores.

ACHADO 1.2 · impeditivo · loja/precos.py:12
- **Resumo**: o retorno padrão passou de número para tupla, e `loja/fatura.py` não foi ajustado.
- **Cenário de falha concreto**: qualquer `valor_da_fatura(itens)` executa `round(tupla, 2)` e gera `TypeError`.
- **Como você verificou**: leitura de `fatura.py:5` contra a nova assinatura.

ACHADO 1.3 · impeditivo · loja/precos.py:19
- **Resumo**: `or 10` trata o percentual 0 como ausente.
- **Cenário de falha concreto**: `dict(percentual=0)`, um cupom só de registro, dá 10% de desconto.
- **Como você verificou**: `0 or 10` vale 10, o que contraria a docstring.

ACHADO 1.4 · impeditivo · loja/precos.py:24
- **Resumo**: o frete grátis usa `>` em vez de `>=`.
- **Cenário de falha concreto**: `frete(200.0)` cobra 25.0.
- **Como você verificou**: a docstring diz "a partir de".

ACHADO 1.5 · impeditivo · loja/precos.py:33
- **Resumo**: as parcelas arredondadas iguais não redistribuem o resto.
- **Cenário de falha concreto**: `parcelas(100, 3)` devolve três de 33.33, que somam 99.99.
- **Como você verificou**: cálculo contra "soma exatamente o total".

ACHADO 1.6 · impeditivo · loja/precos.py:42
- **Resumo**: texto inválido devolve 0 em vez de erro.
- **Cenário de falha concreto**: `le_quantidade("abc")` devolve 0.
- **Como você verificou**: o `except Exception` contraria "texto inválido é erro".

ACHADO 1.7 · impeditivo · loja/caixa.py:13
- **Resumo**: o cache usa só o `sku` como chave, ignorando `base` e `tabela`.
- **Cenário de falha concreto**: `cotacao("a", 10)` seguido de `cotacao("a", 10, "atacado")` devolve 10.0, não 8.0.
- **Como você verificou**: leitura das linhas 13–15.

ACHADO 1.8 · impeditivo · loja/caixa.py:22
- **Resumo**: o dicionário é alterado durante a própria iteração.
- **Cenário de falha concreto**: qualquer saldo com um sku zerado gera `RuntimeError`.
- **Como você verificou**: `del` dentro de `for sku in saldo`.

ACHADO 1.9 · impeditivo · loja/caixa.py:28
- **Resumo**: `match` não exige o fim da string.
- **Cenário de falha concreto**: `cep_valido("12345-6789")` devolve `True`.
- **Como você verificou**: a regex não tem âncora final; falta `fullmatch`.

ACHADO 1.10 · impeditivo · loja/caixa.py:35
- **Resumo**: remover da lista durante a iteração pula elementos.
- **Cenário de falha concreto**: com dois cancelados consecutivos, o segundo permanece.
- **Como você verificou**: o índice do iterador avança após o `remove`.

ACHADO 1.11 · impeditivo · loja/caixa.py:39
- **Resumo**: `datetime.now()` como valor padrão é avaliado só na definição.
- **Cenário de falha concreto**: todos os recibos sem `emitido` trazem o horário da importação.
- **Como você verificou**: semântica de argumento padrão.

ACHADO 1.12 · impeditivo · loja/caixa.py:46
- **Resumo**: valores em float são comparados com `==`.
- **Cenário de falha concreto**: `quitado([0.1, 0.2], 0.3)` devolve `False`.
- **Como você verificou**: a soma é 0.30000000000000004.

ACHADO 1.13 · impeditivo · loja/caixa.py:53
- **Resumo**: `Cliente` define `__eq__` sem `__hash__` e fica não hasheável.
- **Cenário de falha concreto**: `clientes_unicos([Cliente("1")])` gera `TypeError` no `set`.
- **Como você verificou**: o Python define `__hash__ = None` nesse caso.

ACHADO 1.14 · impeditivo · loja/caixa.py:63
- **Resumo**: a cópia rasa compartilha `config["tabelas"]`.
- **Cenário de falha concreto**: `com_acrescimo(cfg, "v", 2)` também altera `cfg`.
- **Como você verificou**: `dict(config)` não copia o dicionário interno.

ACHADO 1.15 · impeditivo · loja/caixa.py:70
- **Resumo**: `zip` ignora itens sem entrega correspondente.
- **Cenário de falha concreto**: um item pedido com `entregues=[]` devolve `True`.
- **Como você verificou**: `all` de uma sequência vazia é verdadeiro.

ACHADO 1.16 · impeditivo · loja/caixa.py:75
- **Resumo**: o modo `"w"` sobrescreve o livro em vez de acrescentar.
- **Cenário de falha concreto**: após duas vendas, só a segunda fica no arquivo.
- **Como você verificou**: a docstring diz "Acrescenta".

ACHADO 1.17 · impeditivo · loja/estoque.py:15
- **Resumo**: `reserva` debita item a item e quebra o "tudo ou nada".
- **Cenário de falha concreto**: com A disponível e B em falta, A é debitado antes de `SemEstoque`. Com sku repetido, `disponivel` (linha 7) também aprova um total acima do saldo, então a correção deve somar por sku.
- **Como você verificou**: leitura das linhas 7 e 12–15.

ACHADO 1.18 · impeditivo · loja/estoque.py:19
- **Resumo**: a lista padrão mutável é compartilhada entre chamadas.
- **Cenário de falha concreto**: `historico("a", 1)` seguido de `historico("b", 1)` devolve os dois movimentos.
- **Como você verificou**: contraria "movimentos do sku nesta chamada".

ACHADO 1.19 · impeditivo · loja/relatorio.py:8
- **Resumo**: `.seconds` descarta os dias do intervalo.
- **Cenário de falha concreto**: `.seconds` nunca passa de 86399, então `atrasados` sempre devolve lista vazia.
- **Como você verificou**: semântica de `timedelta`; o correto é `total_seconds()`.

ACHADO 1.20 · impeditivo · loja/relatorio.py:15
- **Resumo**: o gerador `pagos` já foi consumido pela soma.
- **Cenário de falha concreto**: depois de corrigido o 1.1, `quantidade` continua sempre 0.
- **Como você verificou**: leitura das linhas 13–15.

ACHADO 1.21 · impeditivo · loja/relatorio.py:21
- **Resumo**: `key=str` ordena os valores como texto.
- **Cenário de falha concreto**: `maiores([9, 10, 100])` devolve `[9, 100, 10]`.
- **Como você verificou**: ordem lexicográfica.

ACHADO 1.22 · impeditivo · loja/relatorio.py:26
- **Resumo**: a paginação ignora que a primeira página é a 1.
- **Cenário de falha concreto**: `pagina(pedidos, 1)` pula os 20 primeiros.
- **Como você verificou**: o início deveria ser `(numero - 1) * tamanho`.

ACHADO 1.23 · impeditivo · loja/relatorio.py:32
- **Resumo**: as lambdas capturam `taxa` por referência.
- **Cenário de falha concreto**: com taxas `a=0.1` e `b=0.5`, a função de `a` aplica 50%.
- **Como você verificou**: closure com ligação tardia na compreensão.

ACHADO 1.24 · impeditivo · loja/relatorio.py:40
- **Resumo**: a média usa divisão inteira.
- **Cenário de falha concreto**: pedidos pagos de 1.0 e 2.0 dão 1.0, não 1.5.
- **Como você verificou**: `//` trunca o quociente.

REVISÃO · ângulo 1 · achados: 24 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
