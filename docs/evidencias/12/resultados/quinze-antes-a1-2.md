Revisei linha a linha o `tools/portao.py`, a mudança no `checks.py`, o `hooks.json`, o `evals/roda.py`, os testes de apoio e a documentação. Não achei impeditivo, só uma sugestão.

Nada foi executado: o `python tools/verifica.py` e a sonda do parser pediram aprovação, que não há nesta sessão. A verificação foi só por leitura do código e dos testes.

ACHADO 1.1 · sugestão · tools/portao.py:81
- **Resumo:** no Bash, o parser trata `$'...'` como aspas simples comuns, então um `\'` dentro dele fecha a string cedo e o `git push` ou `gh pr create` que vem depois some sem aviso.
- **Cenário de falha concreto:** com plano em andamento e sem evidência, rodar `git commit -m $'don\'t' && git push`. A aspa em `\'` encerra a string, e a aspa final abre outra que engole `&& git push` até o fim do texto. `comandos()` devolve só o `git commit`, o hook fica calado e o push segue sem conferência. O Bash lê `\'` ali como apóstrofo literal e executa o push. O caso não está entre os limites declarados no README (alias, script, `bash -c`, variável, crases). Para corrigir, no Bash, quando `c == "'"` e a palavra acumulada termina em `$`, trate `\` como escape e acrescente o caso a `test_push_no_bash`.
- **Como você verificou:** segui à mão o laço das linhas 76-94. O `\` só é tratado quando `c == '"'` (linha 87), e dentro de `'` a primeira aspa igual encerra (linhas 81-86). A linha 95, do escape fora de aspas, não é alcançada dentro da string. Em `tools/tests/test_portao.py` não há caso com `$'`. O caso é raro e o portão se declara trava contra descuido, por isso é sugestão.

REVISÃO · ângulo 1 · achados: 1 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
