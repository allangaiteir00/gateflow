**Nada encontrado** no ângulo 8: não há regra escrita no repositório que este diff possa violar.

- **Guias:** `git ls-files` lista só `README.md` e arquivos em `loja/`. A busca por `CLAUDE*.md`, `AGENTS*.md`, `CONTRIBUTING*.md` e `licoes*.md` não achou nenhum, e não vi pastas `docs/`, `.github/` ou `.claude/` na raiz.
- **README:** a única restrição que se pode citar é "Python, só biblioteca padrão" (`README.md:2`). Os imports que o diff adiciona são `re`, `datetime`, `decimal` e o próprio pacote `loja`, portanto ela é respeitada.
- **Alcance do OK:** vale só para convenções. Não avaliei correção, contrato da issue nem os demais ângulos.

REVISÃO · ângulo 8 · achados: 0 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
