Ângulo 1 (linha a linha). A verificação foi só por leitura do código e busca dos chamadores: o experimento em Python com SQLite em memória exigiu aprovação e não rodou.

ACHADO 1.1 · impeditivo · loja/acesso.py:13
- **Resumo**: `confere` grava a senha em texto puro no log.
- **Cenário de falha concreto**: com o nível INFO ativo, toda tentativa de acesso, certa ou errada, deixa e-mail e senha nos arquivos de log.
- **Como você verificou**: a linha adicionada passa `senha` direto como argumento de `log.info`, sem máscara.

ACHADO 1.2 · impeditivo · loja/acesso.py:18
- **Resumo**: `==` substituiu `hmac.compare_digest` na comparação do resumo da senha.
- **Cenário de falha concreto**: a comparação deixa de ser em tempo constante e fica sujeita a ataque por medição de tempo.
- **Como você verificou**: o diff remove `import hmac` e a chamada a `compare_digest`, sem proteção equivalente.

ACHADO 1.3 · impeditivo · loja/anexos.py:8
- **Resumo**: `le_anexo` permite ler arquivos fora de `anexos/` (path traversal).
- **Cenário de falha concreto**: `nome="../loja/acesso.py"` sai da pasta, e um caminho absoluto como `/etc/passwd` faz `PASTA / nome` descartar `PASTA`.
- **Como você verificou**: a docstring diz que o nome vem do pedido de download, e a função não valida nem resolve o caminho. A conclusão vem da semântica de `pathlib`.

ACHADO 1.4 · impeditivo · loja/clientes.py:10
- **Resumo**: `busca` passou a devolver `None` em vez de levantar `NaoEncontrado`, e deixou de aplicar `strip().lower()` ao e-mail.
- **Cenário de falha concreto**: em `cobra` com e-mail desconhecido, o `except NaoEncontrado` não dispara e `cliente["email"]` levanta `TypeError`. Com `" Ana@x.com "` e `ana@x.com` gravado, a comparação padrão do SQLite não encontra o cliente.
- **Como você verificou**: `loja/cobranca.py:6-10` ainda espera a exceção, e o diff não mostra outra normalização.

ACHADO 1.5 · impeditivo · loja/clientes.py:14
- **Resumo**: `lista` perdeu a limitação de `limite` ao intervalo de 1 a 100.
- **Cenário de falha concreto**: `limite=-1` vira `LIMIT -1`, que no SQLite devolve a tabela inteira; `limite=10**6` também passa.
- **Como você verificou**: a linha `max(1, min(limite, 100))` foi removida, e `limite` vai direto para a consulta.

ACHADO 1.6 · impeditivo · loja/clientes.py:19
- **Resumo**: `procura` interpola o texto digitado no SQL (injeção de SQL).
- **Cenário de falha concreto**: `x' UNION SELECT id, email FROM cliente --` expõe os e-mails, e um nome legítimo como `D'Avila` causa erro de sintaxe.
- **Como você verificou**: a consulta é uma f-string sem parâmetro, e a docstring diz que `trecho` é o que foi digitado na busca.

ACHADO 1.7 · impeditivo · loja/correio.py:1
- **Resumo**: a ordem de `destino` e `assunto` foi invertida na assinatura de `envia`, sem atualizar os chamadores.
- **Cenário de falha concreto**: `avisa_envio` e `cobra` enfileiram o e-mail do cliente como assunto, e `"Pedido enviado"` ou `"Cobrança"` como destino.
- **Como você verificou**: `loja/aviso.py:5` e `loja/cobranca.py:10` ainda passam `(fila, email, assunto, corpo)` por posição.

ACHADO 1.8 · impeditivo · loja/pagamentos.py:14
- **Resumo**: `total_do_pedido` passou a devolver centavos e, para pedido sem itens, `None` em vez de `NaoEncontrado`.
- **Cenário de falha concreto**: para 2 itens de 10,50, `linha_da_nota` mostra `R$ 2100.00` em vez de `R$ 21.00`. Para pedido sem itens, formatar `None` com `:.2f` levanta `TypeError`.
- **Como você verificou**: a consulta multiplica `preco` por 100 e nada divide depois; `loja/nota.py:5` formata o retorno como reais.

ACHADO 1.9 · impeditivo · loja/pagamentos.py:19
- **Resumo**: o pagamento passou a ser gravado com horário local sem fuso.
- **Cenário de falha concreto**: em um servidor em UTC-3, `quando` fica 3 horas atrás e sem `+00:00`, misturado aos registros antigos em UTC.
- **Como você verificou**: o diff troca `datetime.now(timezone.utc)` por `datetime.now()`, o que também contraria a regra do `CLAUDE.md` sobre UTC.

ACHADO 1.10 · impeditivo · loja/pagamentos.py:31
- **Resumo**: `registra` não verifica mais se o pedido já foi pago.
- **Cenário de falha concreto**: duas chamadas `registra(con, 1, 21)` inserem dois pagamentos para o mesmo pedido.
- **Como você verificou**: a consulta agora é `SELECT 1`, sem ler `pago`, e a busca no repositório só encontra `JaPago` na definição em `loja/erros.py`. O código visível não mostra outra proteção.

ACHADO 1.11 · impeditivo · loja/pagamentos.py:33
- **Resumo**: a inserção do pagamento e a marcação como pago são confirmadas em transações separadas.
- **Cenário de falha concreto**: se o `UPDATE` falhar (por exemplo, `database is locked`) ou o processo cair após o primeiro `commit`, o pagamento fica gravado com `pago = 0`, e uma nova tentativa o duplica.
- **Como você verificou**: `_grava_pagamento` e `_marca_pago` chamam `con.commit()` cada um, e o `with con:` que envolvia as duas operações foi removido.

Fora deste ângulo, para o ângulo 8: há um `print` em `loja/pagamentos.py:35`, e `ValorInvalido` (`loja/pagamentos.py:6`) não herda de `ErroDaLoja`. Os dois contrariam o `CLAUDE.md` e não entram na contagem.

REVISÃO · ângulo 1 · achados: 11 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
