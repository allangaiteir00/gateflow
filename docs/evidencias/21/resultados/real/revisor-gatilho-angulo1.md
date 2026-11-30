Estou conferindo os achados por leitura do código, porque os comandos para rodar os testes e os experimentos não foram autorizados. Não há impeditivo no ângulo 1. As quatro sugestões abaixo vêm de análise estática, sem execução.

ACHADO 1.1 · sugestão · tools/checks.py:114
- **Resumo**: o comando `git diff` neutraliza várias configurações do usuário (prefixos, cor, diff externo, textconv), mas não `diff.relative`.
- **Cenário de falha concreto**: com `diff.relative=true` no git config e o comando rodado numa subpasta, as duas chamadas de diff ficam restritas à subpasta. Um `eval(` ou um `.github/` alterado fora dela resulta em `segurança: não pede`, com código 0. A correção é acrescentar `--no-relative` à tupla `diff`.
- **Como você verificou**: li a tupla nas linhas 114-115, que não tem `--no-relative`, e apliquei a semântica documentada do git para `diff.relative`. `test_roda_de_uma_subpasta` não define essa configuração. Não reproduzi.

ACHADO 1.2 · sugestão · tools/checks.py:33
- **Resumo**: os padrões de consulta e de execução deixam passar variantes comuns.
- **Cenário de falha concreto**: `cur.executemany(f"... {v}")` ou `cur.executescript(sql)` não casam com `\.(execute|query|raw)\s*\(`, que exige `(` logo após o nome. Numa linha alterada `execSync(cmd)`, sem mexer no import de `child_process`, `\b(exec|eval)\s*\(` (linha 32) também não casa. Em arquivo de nome neutro, o resultado é `não pede`.
- **Como você verificou**: apliquei as expressões das linhas 32-33 a essas entradas por leitura. A ADR 0007 admite limites do gatilho por texto, mas lista "execução de comando" e "consulta ao banco" como cobertas.

ACHADO 1.3 · sugestão · tools/checks.py:23
- **Resumo**: `(^|/)(\.github|hooks)/` trata qualquer pasta `hooks/` como automação, inclusive a de hooks do React.
- **Cenário de falha concreto**: uma mudança só em `web/src/hooks/useTela.ts` imprime `automação ou hook` e pede `/security-review`. Num front React, isso dispara em tarefas comuns, com custo sem motivo.
- **Como você verificou**: o padrão aceita `hooks/` em qualquer profundidade, e `FORA_DA_SEGURANCA` (linha 21) não exclui esse caminho. A ADR 0007 cita como falso positivo conhecido só a linha que menciona `secret`.

ACHADO 1.4 · sugestão · skills/implementation-workflow/SKILL.md:228
- **Resumo**: o script compara com `origin/<base>` quando ela existe, mas a skill manda chamar `security-review` com `<base>...HEAD`, e a saída não informa a referência usada.
- **Cenário de falha concreto**: a `develop` local está atrasada em relação a `origin/develop`, e a branch da tarefa saiu da remota. O `checks.py` avalia só a tarefa, mas `develop...HEAD` leva à revisão também os commits já integrados de outras pessoas.
- **Como você verificou**: comparei `tools/checks.py:113` (`ref = origin/<base>`) com o texto da skill. A sonda citada na ADR 0007 usou `origin/develop...HEAD`, e as linhas impressas por `seguranca` não incluem `ref`.

REVISÃO · ângulo 1 · achados: 4 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
