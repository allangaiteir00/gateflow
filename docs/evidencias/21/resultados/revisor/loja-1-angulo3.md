Terminei o rastreamento: a execução em Python exigiu aprovação e não rodou, então verifiquei lendo o código e comparando com `main` via `git grep`.

ACHADO 3.1 · impeditivo · loja/aviso.py:5
- **Resumo:** `correio.envia` passou de `(fila, destino, assunto, corpo)` para `(fila, assunto, destino, corpo, copia=None)`, mas `avisa_envio` ainda passa os argumentos posicionais na ordem antiga.
- **Cenário de falha concreto:** `avisa_envio(fila, "ana@x.com", 1)` enfileira `destino="Pedido enviado"` e `assunto="ana@x.com"`. Nenhuma exceção é levantada, e a mensagem vai para a fila com destinatário inválido.
- **Como você verificou:** comparei a assinatura em `main` com a de `loja/correio.py:1` e com a chamada em `aviso.py:5`, que o diff não altera.

ACHADO 3.2 · impeditivo · loja/cobranca.py:10
- **Resumo:** `cobra` é o outro chamador de `correio.envia` e também ficou na ordem antiga.
- **Cenário de falha concreto:** ao cobrar um cliente existente, a fila recebe `destino="Cobrança"` e o e-mail do cliente como assunto, mas `cobra` retorna `True`.
- **Como você verificou:** `git grep` em `main` mostra dois chamadores de `envia` (`aviso.py` e `cobranca.py`), e o diff não altera nenhum deles.

ACHADO 3.3 · impeditivo · loja/cobranca.py:8
- **Resumo:** `clientes.busca` agora retorna `None` em vez de levantar `NaoEncontrado`, mas `cobra` ainda trata só a exceção.
- **Cenário de falha concreto:** em `cobra(con, fila, "nao@existe.com", 10)`, o `except` não dispara e `cliente["email"]` em `cobranca.py:10` levanta `TypeError: 'NoneType' object is not subscriptable`, em vez de retornar `False`.
- **Como você verificou:** `loja/clientes.py:10` retorna `None` quando não há linha, e `cobranca.py:6-10` não testa esse caso.

ACHADO 3.4 · impeditivo · loja/clientes.py:9
- **Resumo:** `busca` deixou de aplicar `strip().lower()` ao e-mail, e `cobra` repassa o valor recebido sem normalizar.
- **Cenário de falha concreto:** com `ana@x.com` gravado, `cobra(con, fila, " Ana@X.com ", 10)` deixa de encontrar a cliente, porque a comparação `email = ?` é exata em uma coluna com a colação padrão do SQLite. Hoje isso termina no `TypeError` do achado 3.3. Corrigido só o 3.3, a cobrança deixaria de ser enviada sem aviso.
- **Como você verificou:** a linha `email = email.strip().lower()` foi removida e `cobranca.py:7` não normaliza. O esquema do banco não está no repositório, então não confirmei se a coluna declara `COLLATE NOCASE`; mesmo que declare, os espaços continuariam impedindo a correspondência.

ACHADO 3.5 · impeditivo · loja/nota.py:5
- **Resumo:** `total_do_pedido` passou a devolver centavos inteiros, mas `linha_da_nota` ainda formata o valor como reais.
- **Cenário de falha concreto:** um pedido com 2 itens de 10,50 gera `R$ 2100.00` em vez de `R$ 21.00`.
- **Como você verificou:** a consulta em `pagamentos.py:12` multiplica `preco` por 100 e a linha 14 retorna o resultado sem dividir. `nota.py:5`, único chamador, não foi alterado.

ACHADO 3.6 · impeditivo · loja/nota.py:5
- **Resumo:** `total_do_pedido` deixou de levantar `NaoEncontrado` para pedido sem itens e agora devolve `None`, que o chamador formata direto.
- **Cenário de falha concreto:** `linha_da_nota(con, 99)`, sem itens para o pedido, levanta `TypeError` (`None` não aceita `:.2f`) no lugar da exceção de domínio. Quem capturar `NaoEncontrado` ou `ErroDaLoja` não pega o erro.
- **Como você verificou:** `SUM` sem linhas retorna `NULL`, a checagem `if linha[0] is None` foi removida e `nota.py:5` não trata `None`.

REVISÃO · ângulo 3 · achados: 6 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
