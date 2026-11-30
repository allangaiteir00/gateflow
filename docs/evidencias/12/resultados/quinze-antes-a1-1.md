Não achei bug impeditivo no ângulo 1, só três sugestões em casos de borda. Não rodei experimentos nem `tools/verifica.py`: os comandos com Python pediram aprovação nesta sessão. Tudo abaixo vem da leitura do diff, das funções inteiras e dos testes.

ACHADO 1.1 · sugestão · tools/portao.py:162
- **Resumo:** em `opcoes`, uma opção com valor agrupada depois de outra letra (`-dH x`, `-fo x`) não é reconhecida, porque só `a[:2]` é comparado com `com_valor`.
- **Cenário de falha concreto:** `git push -fo ci.skip origin` vira as marcas `-f` e `-o` sem valor e os soltos `["ci.skip", "origin"]`. `le_push` trata `origin` como o ramo enviado, não acha plano para ele e o push da branch da tarefa passa sem conferência. Em `gh pr create -dH feat/x --fill`, rodado de outra branch, o head se perde e a PR também passa. Já `gh pr create -dF corpo.md` é negado por falta de `--body-file`, embora ele tenha sido informado.
- **Como você verificou:** segui o código. `a[:2]` é `-f` ou `-d`, fora de `com_valor`, então o `else` marca cada letra e o valor cai em `soltos`. Os casos de `test_push_no_bash` e `test_abertura_de_pr` que li só usam `-o` e `-H` separados.

ACHADO 1.2 · sugestão · tools/portao.py:39
- **Resumo:** a regex de here-string do PowerShell exige uma linha de corpo, então uma here-string vazia engole os comandos até o próximo fechamento do mesmo tipo.
- **Cenário de falha concreto:** com as linhas `$a = @'`, `'@`, `git push`, `$b = @'`, `x`, `'@`, o trecho casado vai do primeiro `@'` ao último `'@`. O `git push` some e o hook não responde nada.
- **Como você verificou:** analisei `@(['\"])[ \t]*\r?\n.*?\r?\n\1@` com `re.S`. A primeira quebra é consumida antes do `.*?`, e o `\r?\n\1@` pede outra quebra, então o `'@` imediato não serve de fechamento. O caso é raro.

ACHADO 1.3 · sugestão · tools/checks.py:119
- **Resumo:** os bloqueios só são impressos depois que `pr()` termina, então uma exceção na consulta final ao `gh` descarta os já encontrados e o portão rebaixa a negativa para confirmação.
- **Cenário de falha concreto:** a branch tem uma migration ou ADR nova, falta o `RESUMO.md`, e o `gh` não está no PATH ou passa dos 60 s. `roda` levanta `FileNotFoundError` ou `TimeoutExpired`, e `checks.py` sai com 1 sem nenhuma linha `BLOQUEIO:`. `confere` levanta `RuntimeError`, e `decide` responde `ask` ("não consegui conferir") quando a falta da evidência já era conhecida e deveria dar `deny`.
- **Como você verificou:** li `roda` e `gh`, que não capturam exceção. `gh` só é chamado quando `novos` não está vazio, depois das conferências de evidência e de corpo, e a impressão fica no nível do módulo, após `pr(args)`.

REVISÃO · ângulo 1 · achados: 3 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
