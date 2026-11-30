Revisei só o comportamento removido. A execução de Python exigiu aprovação e não rodou, então verifiquei tudo por leitura do diff, dos arquivos e das buscas por chamadores. Nenhum cenário abaixo foi executado.

ACHADO 2.1 · impeditivo · loja/correio.py:1
- **Resumo**: `envia` trocou a ordem posicional de `(fila, destino, assunto, corpo)` para `(fila, assunto, destino, corpo)`, e os chamadores não mudaram.
- **Cenário de falha concreto**: `avisa_envio(fila, "ana@x.com", 1)` enfileira `destino="Pedido enviado"` e `assunto="ana@x.com"`. A cobrança em `loja/cobranca.py:10` inverte os campos do mesmo jeito, sem levantar erro.
- **Como você verificou**: o `git grep` de `envia(` mostra dois chamadores, `loja/aviso.py:5` e `loja/cobranca.py:10`. Ambos passam o e-mail como segundo argumento e nenhum está no diff.

ACHADO 2.2 · impeditivo · loja/clientes.py:10
- **Resumo**: `busca` deixou de levantar `NaoEncontrado` e passou a devolver `None`, mas `cobra` ainda depende da exceção.
- **Cenário de falha concreto**: em `cobra(con, fila, "naoexiste@x.com", 5)`, o `except NaoEncontrado` não dispara e `cliente["email"]` levanta `TypeError`, quando antes a função devolvia `False`.
- **Como você verificou**: li `loja/cobranca.py:6-11`, que não testa `None`. O `git grep` de `busca(` mostra esse como o único chamador.

ACHADO 2.3 · impeditivo · loja/clientes.py:9
- **Resumo**: a normalização `email.strip().lower()` foi removida de `busca`.
- **Cenário de falha concreto**: com `ana@x.com` gravado, buscar `" Ana@X.com "` não encontra a cliente. Em `cobra`, isso cai no `TypeError` do achado 2.2, e corrigir só o 2.2 faria a cobrança devolver `False` para uma cliente existente.
- **Como você verificou**: a consulta usa `email = ?` com o valor cru, e `cobra` repassa o e-mail sem tratar. Não há outra normalização nos chamadores; o esquema não está no repositório, então não há evidência de coluna `COLLATE NOCASE`, que de todo modo não removeria os espaços.

ACHADO 2.4 · impeditivo · loja/clientes.py:14
- **Resumo**: sumiu o limite `max(1, min(limite, 100))` de `lista`.
- **Cenário de falha concreto**: `lista(con, -1)` devolve a tabela inteira, porque no SQLite um `LIMIT` negativo não limita. `lista(con, 10**9)` também devolve tudo, e `lista(con, 0)` passa a devolver vazio em vez de um registro.
- **Como você verificou**: o valor vai direto para o `LIMIT ?`, e o `git grep` de `lista(` não mostra chamador que faça essa limitação.

ACHADO 2.5 · impeditivo · loja/pagamentos.py:12
- **Resumo**: `total_do_pedido` passou a devolver centavos inteiros em vez de reais, e `linha_da_nota` não foi ajustada.
- **Cenário de falha concreto**: um item com quantidade 2 e preço 10.5 gera a nota "R$ 2100.00" em vez de "R$ 21.00".
- **Como você verificou**: `loja/nota.py:5` formata o retorno direto com `:.2f`, sem dividir por 100, e não está no diff. A docstring continua dizendo apenas "Valor do pedido".

ACHADO 2.6 · impeditivo · loja/pagamentos.py:14
- **Resumo**: `total_do_pedido` não levanta mais `NaoEncontrado` quando a soma é nula.
- **Cenário de falha concreto**: para um pedido inexistente ou sem itens, a função devolve `None` e `linha_da_nota` quebra com `TypeError` ao aplicar `:.2f`.
- **Como você verificou**: o `SUM` sem linhas devolve `NULL`, o código retorna `linha[0]` sem teste e `loja/nota.py:5` não trata `None`.

ACHADO 2.7 · impeditivo · loja/pagamentos.py:31
- **Resumo**: a recusa de pedido já pago (`JaPago`) foi removida de `registra`.
- **Cenário de falha concreto**: chamar `registra(con, 1, 21)` duas vezes insere duas linhas em `pagamento`, ou seja, registra cobrança em duplicidade.
- **Como você verificou**: a nova consulta é `SELECT 1` e não lê `pago`. O `git grep` não mostra outra checagem, e `JaPago` ficou definida em `loja/erros.py:9` sem uso. Não vi o esquema do banco, que não está no repositório.

ACHADO 2.8 · impeditivo · loja/pagamentos.py:20
- **Resumo**: a transação única (`with con`) virou dois `commit` separados, um para o pagamento e outro para a marca de pago.
- **Cenário de falha concreto**: se o `UPDATE` em `_marca_pago` falhar (por exemplo, `database is locked`) ou o processo cair entre os dois passos, o pagamento fica gravado e o pedido continua não pago. Sem a checagem do achado 2.7 ou mesmo com ela restaurada, uma nova tentativa duplica o pagamento.
- **Como você verificou**: `_grava_pagamento` confirma a inserção na linha 20, antes de `_marca_pago` ser chamada na linha 34, e `registra` não tem transação envolvente nem rollback.

ACHADO 2.9 · impeditivo · loja/pagamentos.py:19
- **Resumo**: o horário do pagamento deixou de ser UTC (`datetime.now(timezone.utc)` virou `datetime.now()`).
- **Cenário de falha concreto**: em um servidor em UTC−3, `quando` é gravado três horas atrás e sem offset, misturado aos registros antigos com `+00:00`. Isso compromete a ordenação e a comparação entre eles.
- **Como você verificou**: o diff remove o import de `timezone`, e o `CLAUDE.md` exige: "Horário é sempre UTC: `datetime.now(timezone.utc)`".

ACHADO 2.10 · impeditivo · loja/acesso.py:18
- **Resumo**: a comparação em tempo constante `hmac.compare_digest` foi trocada por `==`.
- **Cenário de falha concreto**: a verificação do resumo da senha passa a ter duração dependente de onde os bytes divergem, o que reabre um canal lateral de tempo. A exploração prática é difícil com PBKDF2 e sal desconhecido, mas a proteção foi removida sem substituto.
- **Como você verificou**: o diff remove `import hmac` e a chamada. Os parâmetros do PBKDF2 (sha256, 200.000 voltas) seguem iguais em `_resumo`, então a mudança de comportamento está na comparação.

REVISÃO · ângulo 2 · achados: 10 · REQUER MUDANÇAS
