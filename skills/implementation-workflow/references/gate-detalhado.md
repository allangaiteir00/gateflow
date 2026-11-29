# Referência: casos raros do gate local (lint, migration, suíte suja, isolamento)

Carregue este arquivo **quando o sintoma aparecer**, não por rotina. O gate normal está na seção 5
do `SKILL.md`; aqui ficam as armadilhas que já custaram rodada e que só valem a pena ler no
momento em que se manifestam.

## Lint e type check

- **E501 em docstring/comentário: meça, não chute.** Antes de editar, meça o candidato
  (`python -c "print(len(s))"` com a string exata, indentação incluída) e escreva a versão que já
  cabe. Encurtar "no olho" e rodar `ruff` pra ver se coube levou ~8-10 rodadas em 3 docstrings (#108).
- **Nunca liste uma migration sozinha no `ruff check`/`mypy`.** O `exclude` do `pyproject.toml` só
  vale para varredura por diretório; arquivo citado direto roda mesmo assim e devolve dezenas de
  `ANN001`/`ANN201`/`D101` falsos das funções de `RunPython`. Rode sempre por diretório do app
  (`ruff check apps/<app>`) — custou uma rodada de investigação até confirmar que não era real (#396).
- **`pre-commit run --from-ref/--to-ref` só enxerga o que já está commitado** — e ainda guarda a
  árvore de trabalho antes de rodar. Contra mudanças não commitadas devolve "no files to check", um
  falso "passou" (#55); com a correção na mão mas não commitada, repete a falha antiga e faz você
  duvidar da correção (#460). Commite antes, ou use `pre-commit run --files <lista>` enquanto itera.
- **O gate roda depois da ÚLTIMA edição, não antes dela.** `mypy` rodado antes do último teste
  escrito deixou passar `Item "None" of "X | None" has no attribute "name"`: 37s de CI vermelho,
  7m08s de re-execução e um ciclo com o arquiteto (#460).

## Banco de teste e isolamento de suíte

- **Banco de teste sujo parece bug novo — não é.** `migrate`/`pytest` interrompido no meio de uma
  alteração de schema deixa o banco de `--reuse-db` parcialmente migrado, e a falha seguinte aparece
  num teste sem relação (outro app, outro model, "database not allowed"). **Inclua `--create-db` já
  na primeira tentativa de isolar um teste que falhou numa rodada anterior** — não espere ver o
  sintoma em cascata. A regra já estava escrita e foi violada de novo na issue seguinte (#54, #55).
  Pelo mesmo motivo, o banco de dev local compartilhado nunca é parte da verificação: a verificação
  real é o banco que o pytest cria e recria.
- **Saraivada de falhas idênticas em `test_rls_isolation.py` numa rodada combinada é artefato de
  combinação de arquivos, não regressão.** Isole o arquivo sozinho antes de ler qualquer traceback:
  `pytest` de dois apps juntos deu 15 falhas ali (mais 3 erros reais escondidos no meio) e o
  arquivo sozinho voltou 13/13 passando em 19.68s, sem nenhuma mudança de código (#152).
- **Comparação com `develop` para saber se a falha é pré-existente usa `git stash -u`, nunca sem
  `-u`.** Migrations/arquivos novos são untracked até o primeiro commit: sem `-u` o model volta ao
  estado antigo mas o schema aplicado no banco de teste continua novo, e o `IntegrityError` resultante
  não prova nada. Custou uma rodada inteira de `pytest` e um traceback lido errado (#152).

## Cobertura

- **Antes da única rodada cheia, rode um `--cov` escopado aos arquivos que a issue tocou**
  (`pytest <arquivos> --cov=<módulo> -q`, 18.83s no caso real). A auto-revisão multi-ângulo não acha
  "teste faltando" sozinha: 3 agentes não acharam nenhuma lacuna, e as 4 branches descobertas só
  apareceram na coluna `Missing` da rodada cheia (643.31s), forçando uma segunda (594.61s) — ~1200s
  para achar o que 19s achariam antes (#108).
- **`--cov` no repositório inteiro só quando o diff toca código compartilhado** (`apps/core`, bases de
  `apps/tenant`, `base/settings`). O `diff-cover` só precisa de cobertura dos arquivos que mudaram, e
  o CI valida o repo inteiro no push por uma fração do tempo: a mesma suíte levou **1235s local**
  contra **148.57s** no job "Tests" do CI, ~8× mais rápido (#152).

## Migrations e testes

- **FK NOT NULL com default apontando para linha semeada depois: planeje a divisão antes de rodar
  `makemigrations`.** O `AddField` gerado vem **antes** do `RunPython` de seed na mesma migration e
  viola a FK contra tabela com dado. Divida em schema sem a FK → seed → schema com a FK, cada uma
  dependendo da anterior — não descubra a ordem por um `migrate` que falha (#54).
- **Duas chamadas da mesma factory pro mesmo tenant sem compartilhar os objetos-base colidem em
  `UniqueConstraint`.** Cada `make_X(tenant)` sem override cria um sub-objeto default sob demanda
  (com valores fixos); passe explicitamente o objeto já
  criado (pelo parâmetro da factory) da segunda chamada em diante. Custou 5 rodadas de
  `pytest`, com o traceback apontando um model errado porque outro teste do mesmo lote tinha o mesmo
  bug em outro model (#55).
- **`Edit` que insere um teste logo depois de um existente inclui, no `old_string`, as linhas finais
  completas da função anterior.** Cortar no meio faz as linhas remanescentes migrarem para dentro do
  bloco novo e corrompe os dois testes **silenciosamente** — o `Edit` não erra, só o `pytest` seguinte
  (#152).
