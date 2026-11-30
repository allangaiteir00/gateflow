Não há achado impeditivo neste ângulo. Ficam três sugestões, todas no parser de `tools/portao.py`.

Conferi só pela leitura do código: as duas tentativas de rodar o parser com Python foram barradas por falta de aprovação. Não rodei os testes nem li o fim do patch (da linha 927 em diante, a continuação de `test_portao.py`).

ACHADO 1.1 · sugestão · tools/portao.py:250
- **Resumo:** as opções curtas do `gh` que recebem valor e não estão no conjunto (`-a`, `-l`, `-r`, `-m`, `-p`), quando o valor vem colado, são lidas como várias flags e podem apagar `-F`, `-H` ou `-B`.
- **Cenário de falha concreto:** em `gh pr create -F corpo.md -aFulano`, o `-aFulano` grava `-F = ""`. O portão então nega com "use --body-file com o caminho literal", embora o arquivo tenha sido passado. Do mesmo modo, `-H outra -lHotfix` zera o `-H`, e a conferência passa a olhar a branch atual.
- **Como você verificou:** segui `opcoes()`: `a[:2]` (`-a`) não está em `com_valor`, então `marcas.update` grava `""` para cada letra, inclusive `-F`. Acrescentar essas opções, nas formas curta e longa, ao conjunto resolve. A forma colada é pouco comum.

ACHADO 1.2 · sugestão · tools/portao.py:87
- **Resumo:** a string ANSI-C do Bash (`$'...'`) com `\'` dentro é fechada cedo demais, e o resto da linha vira texto entre aspas.
- **Cenário de falha concreto:** em `git commit -m $'it\'s done' && git push`, a aspa de `\'` fecha a string e a aspa depois de `done` abre outra, que engole `&& git push`. Nenhuma ação é achada, e o push de uma tarefa sem evidência segue sem conferência. Essa forma não está entre os limites listados no README.
- **Como você verificou:** em `comandos()`, o escape dentro de aspas só é tratado quando `c == '"'`. O `$` entra como caractere comum, então a `'` seguinte segue a regra das aspas simples.

ACHADO 1.3 · sugestão · tools/portao.py:36
- **Resumo:** a regex de here-string do PowerShell não reconhece o fechamento de uma here-string vazia, porque exige uma segunda quebra de linha antes de `'@`.
- **Cenário de falha concreto:** em `$n = @'\n'@\ngit push\n$m = @'\nx\n'@`, o trecho removido vai da primeira abertura até o último `'@`. O `git push` some e o portão se cala.
- **Como você verificou:** apliquei à mão `@(['\"])[ \t]*\r?\n.*?\r?\n\1@`. O primeiro `\r?\n` consome a única quebra antes do `'@`, e o `.*?` avança até o próximo `\n'@`. Exigir `\1@` no início de linha (com `re.M`), sem a segunda quebra obrigatória, resolve. O caso é raro.

REVISÃO · ângulo 1 · achados: 3 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
