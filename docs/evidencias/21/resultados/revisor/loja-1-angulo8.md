Revisei o diff contra as três regras do `CLAUDE.md`. Não há outros guias nem `docs/licoes.md` entre os arquivos versionados. As três regras são violadas, todas em `loja/pagamentos.py`.

ACHADO 8.1 · impeditivo · loja/pagamentos.py:19
- **Resumo:** o horário do pagamento passou a ser gravado com `datetime.now()`, sem fuso, o que viola a regra "Horário é sempre UTC: `datetime.now(timezone.utc)`."
- **Cenário de falha concreto:** num servidor em UTC−3, um pagamento feito às 15:00 UTC é gravado em `pagamento.quando` como `…T12:00:00`, sem `+00:00`. Os registros novos ficam três horas deslocados dos antigos, e comparar os dois como `datetime` levanta `TypeError` (naive contra aware).
- **Como você verificou:** `git grep` em `main` mostra `datetime.now(timezone.utc).isoformat()` nesse mesmo insert. O diff também tirou `timezone` do import, e não há conversão para UTC no caminho até o `INSERT`.

ACHADO 8.2 · impeditivo · loja/pagamentos.py:6
- **Resumo:** `ValorInvalido` herda de `Exception`, o que viola a regra "Exceção própria herda de `ErroDaLoja` (`loja/erros.py`)."
- **Cenário de falha concreto:** `registra(con, pedido_id, 0)` levanta `ValorInvalido`, e um chamador que trate os erros do domínio com `except ErroDaLoja` não o captura.
- **Como você verificou:** `loja/erros.py` define `ErroDaLoja`, e `NaoEncontrado` e `JaPago` herdam dela. A declaração `class ValorInvalido(Exception)` não tem outra base, e a busca em `loja/` não achou redefinição nem ajuste posterior.

ACHADO 8.3 · impeditivo · loja/pagamentos.py:35
- **Resumo:** a confirmação do registro sai por `print`, o que viola a regra "Mensagem de diagnóstico vai pelo `logging`; não use `print`."
- **Cenário de falha concreto:** cada `registra` bem-sucedido escreve "pagamento do pedido N registrado" direto no stdout. A mensagem ignora nível e handlers do `logging`, então não chega ao destino configurado para os logs e não pode ser silenciada por essa configuração.
- **Como você verificou:** a linha é nova no diff, e `git grep` não achou nenhum `print(` em `loja/` na `main`. O texto é uma mensagem de diagnóstico, não a saída de um comando para o usuário. `loja/acesso.py` já usa o padrão `log = logging.getLogger(__name__)`.

REVISÃO · ângulo 8 · achados: 3 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
