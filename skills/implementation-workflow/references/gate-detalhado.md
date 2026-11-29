# Referência: casos raros do gate local (lint, suíte suja, isolamento, cobertura)

Carregue este arquivo **quando o sintoma aparecer**, não por rotina. O gate normal está na seção 5
do `SKILL.md`; aqui ficam as armadilhas que só valem a pena ler no momento em que se manifestam.

## Lint e type check

- **O gate roda depois da ÚLTIMA edição, não antes dela.** Lint ou tipos rodados antes do último
  teste escrito deixam o erro para o CI.
- **Hook que compara refs (ex.: `pre-commit run --from-ref/--to-ref`) só enxerga o commitado.** Sem
  commit, devolve "nada a checar" (falso "passou") ou repete a falha já corrigida. Commite antes, ou
  passe a lista de arquivos enquanto itera.
- **Arquivo que o lint exclui, citado pelo nome, pode ser analisado mesmo assim** (a exclusão só vale
  na varredura por diretório) e gerar erros falsos. Rode por diretório.
- **Erro de comprimento de linha: meça o texto novo antes de editar**, em vez de encurtar no olho e
  rodar de novo.
- **Arquivo escrito por script segue o fim de linha do `.gitattributes`**; CRLF onde se pede LF
  reprova no CI.

## Banco de teste e isolamento de suíte

- **Estado de teste sujo parece bug novo — não é.** Rodada ou migração interrompida deixa o banco (ou
  cache) de teste reaproveitado pela metade, e a falha seguinte aparece num teste sem relação.
  **Recrie-o já na primeira tentativa de isolar** uma falha. Pelo mesmo motivo, o banco de dev local
  nunca é parte da verificação.
- **Saraivada de falhas idênticas numa rodada combinada costuma ser artefato da combinação**, não
  regressão. Rode o arquivo sozinho antes de ler qualquer traceback.
- **Comparação com a base para saber se a falha é pré-existente usa `git stash -u`, nunca sem
  `-u`.** Sem ele, arquivos novos (ex.: migrações) ficam na árvore e o resultado não prova nada.

## Dados de teste

- **Duas chamadas da mesma fábrica de dados, cada uma criando o objeto-base padrão, colidem em
  restrição única.** Da segunda em diante, passe o objeto já criado.
- **`Edit` que insere um teste depois de outro inclui, no `old_string`, o fim completo da função
  anterior.** Cortar no meio empurra as linhas restantes para o bloco novo e corrompe os dois testes
  sem o `Edit` reclamar.

## Cobertura

- **Antes da única rodada cheia, meça a cobertura só dos arquivos que a issue tocou.** A revisão não
  acha "teste faltando" sozinha; a lista de linhas não cobertas acha, e em segundos.
- **Cobertura do repositório inteiro é do CI, não local**, mesmo quando o diff toca código
  compartilhado: a cobertura do diff só precisa dos arquivos que mudaram.
