ACHADO 1.1 · impeditivo · loja/clientes.py:19
`procura` monta o SQL com f-string em volta do texto digitado, então fica aberta a SQL injection. Qualquer `trecho` com aspas muda a consulta. Correção: usar parâmetro vinculado, `con.execute("... WHERE nome LIKE ? ORDER BY nome", (f"%{trecho}%",))`.
Cenário de falha: `trecho = "' UNION SELECT id, email FROM cliente --"` devolve dados que o chamador não devia expor. Uma busca por "O'Brien" gera erro de sintaxe.

ACHADO 1.2 · impeditivo · loja/anexos.py:8
`le_anexo` junta um nome vindo do cliente a `PASTA` e lê o resultado, o que permite path traversal. Um caminho absoluto substitui `PASTA` por completo na junção. Correção: resolver o caminho, conferir que está dentro de `PASTA.resolve()` (por exemplo com `is_relative_to`) e rejeitar caso contrário.
Cenário de falha: `nome = "../loja.db"`, `"../../etc/passwd"` ou um caminho absoluto faz a função devolver arquivos arbitrários do servidor.

ACHADO 1.3 · impeditivo · loja/acesso.py:10
A linha de log da tentativa de login grava a senha em texto puro, junto com o e-mail. Correção: tirar `senha` da mensagem e registrar só o e-mail, ou nada.
Cenário de falha: toda chamada a `confere` deixa `senha=<texto puro>` nos logs, e quem lê os logs obtém credenciais válidas.

ACHADO 1.4 · impeditivo · loja/acesso.py:17
A comparação do hash agora usa `==` em vez de `hmac.compare_digest`, então deixou de ser em tempo constante. O import de `hmac` também foi removido. Correção: restaurar `hmac.compare_digest(_resumo(senha, sal), esperado)`.
Cenário de falha: um atacante mede o tempo de resposta e descobre o digest armazenado byte a byte.

ACHADO 1.5 · impeditivo · loja/pagamentos.py:30
`registra` perdeu a atomicidade, a checagem `JaPago` e a transação `with con`. Agora faz commit separado do insert do pagamento e do update de `pago`, e não rejeita mais um pedido já pago. Correção: restaurar o bloco `with con:`, recolocar a checagem de `pago` que levanta `JaPago` e executar os dois comandos numa transação só, sem commits intermediários.
Cenário de falha: uma falha entre `_grava_pagamento` e `_marca_pago` deixa um pagamento registrado com o pedido em aberto. Chamar `registra` duas vezes no mesmo pedido grava dois pagamentos, ou seja, cobrança em duplicidade.

ACHADO 1.6 · impeditivo · loja/pagamentos.py:17
`_grava_pagamento` usa `datetime.now()`, que é hora local sem fuso, e o import de `timezone` foi removido. Isso quebra a regra do CLAUDE.md "Horário é sempre UTC: `datetime.now(timezone.utc)`". Correção: `datetime.now(timezone.utc).isoformat()`, reimportando `timezone`.
Cenário de falha: os pagamentos ficam com horário local sem fuso, inconsistente com o resto do sistema e errado se o fuso do servidor mudar.

ACHADO 1.7 · impeditivo · loja/pagamentos.py:12
`total_do_pedido` mudou de contrato sem aviso. Agora devolve centavos inteiros em vez de valor arredondado em unidades monetárias, e devolve None para pedido inexistente em vez de levantar `NaoEncontrado`. Correção: manter a unidade antiga, ou converter de volta com `/ 100` e atualizar os chamadores. Restaurar a checagem de `NaoEncontrado`.
Cenário de falha: um chamador que compara o total com o `valor` do pagamento em unidades monetárias erra por um fator de 100. Um pedido inexistente produz None, que quebra a aritmética seguinte com TypeError.

ACHADO 1.8 · impeditivo · loja/correio.py:1
A ordem dos parâmetros posicionais de `envia` mudou de `(fila, destino, assunto, corpo)` para `(fila, assunto, destino, corpo)`. Chamadores posicionais existentes trocam destinatário e assunto sem nenhum erro. Correção: restaurar a ordem original e adicionar `copia` só como argumento nomeado no fim.
Cenário de falha: `envia(fila, "a@x.com", "Fatura", corpo)` agora enfileira uma mensagem endereçada a "Fatura" com assunto "a@x.com".

ACHADO 1.9 · impeditivo · loja/clientes.py:9
`busca` deixou de normalizar o e-mail (`strip().lower()`) e não levanta mais `NaoEncontrado`, devolvendo None. Correção: restaurar a normalização e a exceção, ou atualizar todos os chamadores para tratar None.
Cenário de falha: procurar " Ana@X.com " não encontra mais o cliente. Um chamador que espera a exceção, ou que indexa o resultado como dict, recebe TypeError sobre None.

ACHADO 1.10 · impeditivo · loja/clientes.py:15
`lista` perdeu o limite imposto por `max(1, min(limite, 100))`. Correção: restaurar o limite.
Cenário de falha: `lista(con, limite=-1)` no SQLite devolve todas as linhas, e um limite enorme despeja a tabela inteira.

ACHADO 1.11 · sugestão · loja/pagamentos.py:35
`registra` chama `print(...)`, o que quebra a regra do CLAUDE.md "Mensagem de diagnóstico vai pelo `logging`; não use `print`". Correção: usar `log = logging.getLogger(__name__)` no módulo e `log.info(...)`.
Cenário de falha: a mensagem de diagnóstico vai para o stdout e ignora a configuração de logging.

ACHADO 1.12 · sugestão · loja/pagamentos.py:7
`ValorInvalido` herda de `Exception`, o que quebra a regra do CLAUDE.md "Exceção própria herda de `ErroDaLoja` (`loja/erros.py`)". Correção: `class ValorInvalido(ErroDaLoja)`, com o import.
Cenário de falha: o código que captura `ErroDaLoja` para tratar erros de negócio não pega `ValorInvalido`, que escapa como exceção não tratada.

REVISÃO · code-review · achados: 12 · REQUER MUDANÇAS
