Eu estava tentando reproduzir os bugs em um banco em memória, mas os dois comandos Python foram barrados por exigirem aprovação. Os achados abaixo foram verificados **só por leitura** do diff, dos arquivos e das buscas pelos chamadores; nada foi executado.

ACHADO 1.1 · impeditivo · loja/acesso.py:13
- **Resumo:** `confere` grava a senha em texto puro no log.
- **Cenário de falha concreto:** com o log em nível INFO, `confere(con, "a@x.com", "segredo123")` registra `senha=segredo123`, inclusive nas tentativas que falham.
- **Como você verificou:** li o `log.info` do hunk, que recebe `senha` sem máscara, antes de qualquer validação.

ACHADO 1.2 · impeditivo · loja/acesso.py:18
- **Resumo:** a comparação do resumo da senha trocou `hmac.compare_digest` por `==`.
- **Cenário de falha concreto:** `==` entre bytes não tem tempo constante, então a verificação perde a proteção contra ataque de temporização.
- **Como você verificou:** o diff remove `import hmac` e a chamada a `compare_digest`, sem proteção substituta.

ACHADO 1.3 · impeditivo · loja/anexos.py:8
- **Resumo:** `le_anexo` permite ler arquivos fora de `anexos/`.
- **Cenário de falha concreto:** `nome="../loja/acesso.py"` sai da pasta, e um caminho absoluto como `C:/Windows/win.ini` substitui `PASTA` na junção do `pathlib`.
- **Como você verificou:** a função não valida `nome`, que segundo a docstring vem do pedido de download. Não há chamador no repositório que o filtre.

ACHADO 1.4 · impeditivo · loja/clientes.py:9
- **Resumo:** `busca` deixou de aplicar `strip().lower()` ao e-mail.
- **Cenário de falha concreto:** com `ana@x.com` cadastrado, `busca(con, " Ana@X.com ")` não encontra o cliente, supondo a comparação padrão da coluna, que diferencia maiúsculas (o esquema não está no repositório).
- **Como você verificou:** o diff remove a linha de normalização, e `cobra` repassa o e-mail sem tratá-lo.

ACHADO 1.5 · impeditivo · loja/clientes.py:10
- **Resumo:** `busca` agora devolve `None` em vez de levantar `NaoEncontrado`, e `cobra` não foi ajustada.
- **Cenário de falha concreto:** `cobra(con, fila, "naoexiste@x.com", 10)` não cai no `except`, e `cliente["email"]` levanta `TypeError` em vez de retornar `False`.
- **Como você verificou:** li `loja/cobranca.py`, que depende apenas de `except NaoEncontrado`.

ACHADO 1.6 · impeditivo · loja/clientes.py:14
- **Resumo:** `lista` perdeu o limite entre 1 e 100.
- **Cenário de falha concreto:** `lista(con, -1)` devolve a tabela inteira, pois no SQLite um `LIMIT` negativo não limita; `lista(con, 10**9)` também passa.
- **Como você verificou:** o diff remove `max(1, min(limite, 100))`, e não achei chamador que faça essa contenção.

ACHADO 1.7 · impeditivo · loja/clientes.py:19
- **Resumo:** `procura` interpola o texto digitado direto no SQL, o que permite injeção.
- **Cenário de falha concreto:** `trecho="D'Avila"` gera erro de sintaxe, e `zz%' UNION SELECT id, email FROM cliente --` devolve os e-mails.
- **Como você verificou:** a consulta é uma f-string sem parâmetro nem escape, ao contrário das outras consultas do arquivo.

ACHADO 1.8 · impeditivo · loja/correio.py:1
- **Resumo:** `envia` inverteu a ordem de `assunto` e `destino`, e os chamadores posicionais continuam na ordem antiga.
- **Cenário de falha concreto:** `cobra` e `avisa_envio` enfileiram o e-mail como `assunto` e `"Cobrança"` ou `"Pedido enviado"` como `destino`, então a mensagem não chega.
- **Como você verificou:** li `loja/cobranca.py:10` e `loja/aviso.py:5`; ambos chamam `envia(fila, email, assunto, corpo)`.

ACHADO 1.9 · impeditivo · loja/pagamentos.py:12
- **Resumo:** `total_do_pedido` passou a devolver centavos, mas a nota continua formatando o valor como reais.
- **Cenário de falha concreto:** com 2 itens de 10,50, o total é `2100` e `linha_da_nota` mostra `R$ 2100.00` em vez de `R$ 21.00`.
- **Como você verificou:** a soma usa `ROUND(preco * 100)`, e `loja/nota.py:5` formata o retorno sem dividir por 100.

ACHADO 1.10 · impeditivo · loja/pagamentos.py:14
- **Resumo:** `total_do_pedido` devolve `None` para pedido inexistente ou sem itens, em vez de levantar `NaoEncontrado`.
- **Cenário de falha concreto:** `linha_da_nota(con, 99)` levanta `TypeError` ao aplicar `:.2f` a `None`.
- **Como você verificou:** o diff remove a checagem de `None`; `SUM` sem linhas resulta em `NULL`.

ACHADO 1.11 · impeditivo · loja/pagamentos.py:31
- **Resumo:** `registra` não verifica mais se o pedido já está pago.
- **Cenário de falha concreto:** duas chamadas `registra(con, 1, 21)` inserem dois pagamentos para o mesmo pedido, sem levantar `JaPago`.
- **Como você verificou:** a consulta virou `SELECT 1`, e `JaPago` segue definido em `loja/erros.py` sem nenhum uso nos módulos.

ACHADO 1.12 · impeditivo · loja/pagamentos.py:20
- **Resumo:** o registro do pagamento deixou de ser atômico, com dois `commit` separados.
- **Cenário de falha concreto:** se o `UPDATE` de `_marca_pago` falhar (por exemplo, banco bloqueado), o pagamento fica gravado com o pedido não pago, e uma nova tentativa o duplica.
- **Como você verificou:** o diff troca o `with con:` por um `commit` em cada função auxiliar.

ACHADO 1.13 · impeditivo · loja/pagamentos.py:19
- **Resumo:** o horário do pagamento passou a ser local e sem fuso.
- **Cenário de falha concreto:** em máquina UTC−3, o registro fica 3 horas atrás e sem `+00:00`, misturado aos registros anteriores em UTC.
- **Como você verificou:** o diff troca `datetime.now(timezone.utc)` por `datetime.now()`, o que também contraria a regra do `CLAUDE.md` "Horário é sempre UTC".

REVISÃO · ângulo 1 · achados: 13 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
