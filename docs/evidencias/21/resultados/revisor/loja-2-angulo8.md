Verifiquei o diff só contra as três regras do `CLAUDE.md`. Não há `docs/` nem `docs/licoes.md` no repositório. A tentativa de rodar um experimento em Python foi barrada por exigir aprovação, então a verificação foi por leitura do código-fonte.

ACHADO 8.1 · impeditivo · loja/pagamentos.py:19
- **Resumo**: `_grava_pagamento` grava `datetime.now().isoformat()`, em horário local e sem fuso, contra a regra "Horário é sempre UTC: `datetime.now(timezone.utc)`".
- **Cenário de falha concreto**: numa máquina em UTC−3, um pagamento feito às 15:00 UTC é gravado como `...T12:00:00`, sem offset. Ele fica 3 horas deslocado e em formato diferente dos registros anteriores, que têm `+00:00`, o que afeta ordenação e comparação por `quando`.
- **Como você verificou**: o diff troca `datetime.now(timezone.utc)` por `datetime.now()` e remove `timezone` do import (`loja/pagamentos.py:1`). Nada no trecho de gravação converte o valor para UTC.

ACHADO 8.2 · impeditivo · loja/pagamentos.py:6
- **Resumo**: a nova exceção `ValorInvalido` herda de `Exception`, contra a regra "Exceção própria herda de `ErroDaLoja` (`loja/erros.py`)".
- **Cenário de falha concreto**: `registra(con, 1, 0)` lança `ValorInvalido`, e um chamador com `except ErroDaLoja` não a captura, então o erro sobe sem tratamento.
- **Como você verificou**: a declaração é `class ValorInvalido(Exception)`. Em `loja/erros.py`, `ErroDaLoja` é a base, e `NaoEncontrado` e `JaPago` herdam dela.

ACHADO 8.3 · impeditivo · loja/pagamentos.py:35
- **Resumo**: `registra` usa `print` para uma mensagem de diagnóstico, contra a regra "Mensagem de diagnóstico vai pelo `logging`; não use `print`".
- **Cenário de falha concreto**: cada pagamento registrado escreve direto no stdout, fora dos níveis e handlers de log configurados. A mensagem não pode ser filtrada e some dos logs.
- **Como você verificou**: a linha foi adicionada pelo diff, e `pagamentos.py` não tem logger. O padrão do projeto está em `loja/acesso.py:4`, com `log = logging.getLogger(__name__)`.

REVISÃO · ângulo 8 · achados: 3 · REQUER MUDANÇAS
