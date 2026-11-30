Terminei de conferir o que o diff removeu, comparando com a `main` e com os chamadores. Não executei código: o script de reprodução exigia aprovação, então os cenários abaixo vêm de leitura estática.

ACHADO 2.1 · impeditivo · loja/correio.py:1
- **Resumo**: a assinatura de `envia` passou de `(fila, destino, assunto, corpo)` para `(fila, assunto, destino, corpo, copia=None)`, e os chamadores continuam na ordem antiga.
- **Cenário de falha concreto**: `avisa_envio(fila, "ana@x.com", 1)` enfileira `destino="Pedido enviado"` e `assunto="ana@x.com"`. `cobra` faz o mesmo, com `destino="Cobrança"`, e nenhuma das mensagens chega ao cliente.
- **Como você verificou**: o `Grep` mostra as chamadas posicionais em `loja/aviso.py:5` e `loja/cobranca.py:10`, ambas fora do diff.

ACHADO 2.2 · impeditivo · loja/clientes.py:10
- **Resumo**: `busca` deixou de levantar `NaoEncontrado` e passou a devolver `None`, mas `cobra` ainda depende da exceção.
- **Cenário de falha concreto**: `cobra(con, fila, "naoexiste@x.com", 10)` não entra no `except` e quebra em `cliente["email"]` com `TypeError`, em vez de devolver `False`.
- **Como você verificou**: li `loja/cobranca.py:6-10`, que só trata `NaoEncontrado` e não testa `None`.

ACHADO 2.3 · impeditivo · loja/clientes.py:9
- **Resumo**: foi removida a normalização `email.strip().lower()` antes da consulta.
- **Cenário de falha concreto**: com `ana@x.com` gravado, `busca(con, " Ana@X.com ")` não encontra a cliente, pois `=` no SQLite diferencia maiúsculas por padrão e não ignora esses espaços. Por `cobra`, isso cai no erro do achado 2.2.
- **Como você verificou**: o único chamador, `cobranca.cobra`, repassa o e-mail sem normalizar. O esquema não está no repositório, então não há evidência de `COLLATE NOCASE`, que de todo modo não removeria os espaços.

ACHADO 2.4 · impeditivo · loja/clientes.py:14
- **Resumo**: foi removido o limite `max(1, min(limite, 100))` de `lista`.
- **Cenário de falha concreto**: `lista(con, -1)` devolve a tabela inteira, porque `LIMIT` negativo no SQLite significa sem limite. `lista(con, 10**9)` ignora o teto de 100, e `lista(con, 0)` devolve vazio em vez de uma linha.
- **Como você verificou**: no código novo, `limite` vai direto para o `LIMIT ?`; não achei em `loja/` nenhum chamador que o valide.

ACHADO 2.5 · impeditivo · loja/pagamentos.py:14
- **Resumo**: `total_do_pedido` devolvia reais com duas casas e agora devolve centavos inteiros, sem ajuste no consumidor.
- **Cenário de falha concreto**: para 2 itens de 10,50, `linha_da_nota` imprime `R$ 2100.00` em vez de `R$ 21.00`.
- **Como você verificou**: `loja/nota.py:5` formata o retorno direto com `:.2f`, sem dividir por 100, e não está no diff.

ACHADO 2.6 · impeditivo · loja/pagamentos.py:14
- **Resumo**: foi removido o `NaoEncontrado` para pedido sem itens ou inexistente, e a função agora devolve `None`.
- **Cenário de falha concreto**: `linha_da_nota(con, 999)` quebra com `TypeError` ao aplicar `:.2f` a `None`, em vez de levantar a exceção de domínio.
- **Como você verificou**: `SUM` sem linhas retorna `NULL`, e `loja/nota.py:5` não trata `None`.

ACHADO 2.7 · impeditivo · loja/pagamentos.py:31
- **Resumo**: a consulta de `pago` e o `raise JaPago` foram removidos; agora só se verifica se o pedido existe.
- **Cenário de falha concreto**: duas chamadas `registra(con, 1, 21)` inserem dois pagamentos para o mesmo pedido.
- **Como você verificou**: o `SELECT 1` não lê `pago`, e `JaPago` continua definida em `loja/erros.py:9` sem uso em `loja/`. O esquema não está no repositório, então não vi restrição de unicidade que impeça a duplicata.

ACHADO 2.8 · impeditivo · loja/pagamentos.py:33
- **Resumo**: a transação única (`with con:`) virou dois `commit` separados, em `_grava_pagamento` e `_marca_pago`.
- **Cenário de falha concreto**: se o `UPDATE` falhar (por exemplo, `database is locked`) ou o processo cair depois do primeiro `commit`, o pagamento fica gravado com o pedido ainda `pago = 0`. Uma nova tentativa grava o pagamento outra vez.
- **Como você verificou**: os `commit` nas linhas 20 e 25 são independentes, e não há `rollback` capaz de desfazer o primeiro.

ACHADO 2.9 · impeditivo · loja/pagamentos.py:19
- **Resumo**: `datetime.now(timezone.utc)` virou `datetime.now()`, que grava horário local sem fuso.
- **Cenário de falha concreto**: em um servidor em UTC-3, `quando` fica 3 horas atrás e sem `+00:00`, misturado aos registros antigos, o que quebra a ordenação e a comparação.
- **Como você verificou**: comparei com a linha removida no diff. Também viola a regra do `CLAUDE.md`: "Horário é sempre UTC: `datetime.now(timezone.utc)`".

ACHADO 2.10 · impeditivo · loja/acesso.py:18
- **Resumo**: a comparação em tempo constante `hmac.compare_digest` foi trocada por `==`.
- **Cenário de falha concreto**: no login, o tempo de comparação do resumo passa a depender do prefixo coincidente, o que reabre um canal lateral de tempo. A exploração é difícil com PBKDF2, mas a proteção existente foi perdida sem substituto.
- **Como você verificou**: o diff remove `import hmac` e a chamada. A extração de `_resumo` mantém o algoritmo e as 200.000 iterações, então a mudança de comportamento na verificação está na comparação.

REVISÃO · ângulo 2 · achados: 10 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
