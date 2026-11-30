Rastreei os chamadores das funções alteradas e encontrei 5 quebras em arquivos que o diff não toca. Verifiquei tudo por leitura do código e busca em `loja/*.py`; nada foi executado, porque os comandos Python exigiam aprovação.

ACHADO 3.1 · impeditivo · loja/correio.py:1
- **Resumo**: `envia` passou de `(fila, destino, assunto, corpo)` para `(fila, assunto, destino, corpo, copia=None)`, mas os dois chamadores continuam passando os argumentos na ordem antiga.
- **Cenário de falha concreto**: `aviso.avisa_envio(fila, "ana@x.com", 1)` enfileira `destino="Pedido enviado"` e `assunto="ana@x.com"`. Em `cobranca.cobra`, o destino vira `"Cobrança"`. Não há exceção, e a mensagem sai para um destinatário inválido.
- **Como você verificou**: li `loja/aviso.py:5` e `loja/cobranca.py:10`, ambos posicionais e na ordem `(fila, email, assunto, corpo)`. O Grep por `correio.` só mostra esses dois chamadores, e nenhum foi alterado no diff.

ACHADO 3.2 · impeditivo · loja/clientes.py:10
- **Resumo**: `busca` agora devolve `None` em vez de levantar `NaoEncontrado`, e `cobra` ainda depende da exceção.
- **Cenário de falha concreto**: em `cobranca.cobra(con, fila, "naoexiste@x.com", 5)`, o `except NaoEncontrado` não dispara e `cliente["email"]` levanta `TypeError: 'NoneType' object is not subscriptable`. Antes, a função devolvia `False`.
- **Como você verificou**: `loja/cobranca.py:6-10` não testa `None` antes de indexar. É o único chamador de `clientes.busca` encontrado pelo Grep.

ACHADO 3.3 · impeditivo · loja/clientes.py:9
- **Resumo**: `busca` deixou de aplicar `strip().lower()` ao e-mail, e o chamador não normaliza por conta própria.
- **Cenário de falha concreto**: com `ana@x.com` cadastrado, `cobra(con, fila, " Ana@X.com ", 5)` não encontra o cliente, pois a comparação `email = ?` do SQLite diferencia maiúsculas por padrão e não remove espaços. A cobrança não é enviada e, no estado atual, ainda estoura o `TypeError` do 3.2. Corrigir só o 3.2 transformaria isso em um `False` silencioso.
- **Como você verificou**: `loja/cobranca.py:5-7` repassa `email` sem tratamento. O diff remove a única normalização do caminho. O esquema do banco não está no repositório, então uma coluna com `COLLATE NOCASE` não pôde ser descartada, mas ela também não trataria os espaços.

ACHADO 3.4 · impeditivo · loja/pagamentos.py:14
- **Resumo**: `total_do_pedido` passou a devolver centavos inteiros, e `linha_da_nota` ainda formata o valor como reais.
- **Cenário de falha concreto**: um pedido com 2 itens de 10,50 gera `"Pedido 1: R$ 2100.00"` em vez de `"R$ 21.00"`, ou seja, 100 vezes o valor.
- **Como você verificou**: a nova consulta soma `quantidade * CAST(ROUND(preco * 100) AS INTEGER)` sem dividir por 100. `loja/nota.py:5` aplica `:.2f` direto no retorno e não foi alterado. A docstring continua dizendo apenas "Valor do pedido".

ACHADO 3.5 · impeditivo · loja/pagamentos.py:14
- **Resumo**: `total_do_pedido` deixou de levantar `NaoEncontrado` para pedido sem itens e agora devolve `None` ao chamador.
- **Cenário de falha concreto**: `nota.linha_da_nota(con, 99)`, com pedido inexistente ou sem itens, levanta `TypeError: unsupported format string passed to NoneType.__format__` em vez do erro de domínio `NaoEncontrado`. Quem tratava `NaoEncontrado` ou `ErroDaLoja` deixa de capturar o caso.
- **Como você verificou**: `SUM` sem linhas devolve `NULL`, a verificação `if linha[0] is None` foi removida e `loja/nota.py:5` formata o retorno sem testá-lo.

REVISÃO · ângulo 3 · achados: 5 · REQUER MUDANÇAS
