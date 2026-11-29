# Referência: projeto Django

Carregue **só quando o projeto tiver `manage.py`**. Os comandos mostram o formato: o prefixo de
execução e as opções são os do projeto (seção 5 do `SKILL.md`).

## Banco de dev e migrações

- Antes de codar, `python manage.py showmigrations --plan` sem item `[ ]`. Rode
  `python manage.py migrate` depois de cada merge/rebase da base
  (`git diff --name-only <antes>..<depois> -- '*/migrations/*.py'` diz se precisa).
- Model ou migração no diff: `python manage.py makemigrations --check --dry-run` no gate.
- **FK obrigatória com default apontando para linha semeada depois:** o `AddField` gerado vem antes do
  `RunPython` e viola a FK em tabela com dado. Divida em schema sem a FK → seed → FK, cada migração
  dependendo da anterior.
- Lint e tipos por diretório do app: migração citada pelo nome fura o `exclude` e acusa as funções de
  `RunPython`.

## Testes

- Com `--reuse-db`, use `--create-db` já na primeira tentativa de isolar uma falha.
- Caminho do cliente: teste o endpoint com `Client()`, sem simular o serviço por baixo.
- N+1: conte as consultas com `CaptureQueriesContext`.
- Cobertura em Python 3.12+: `COVERAGE_CORE=sysmon` barateia a instrumentação.

## Front

- Com `ManifestStaticFilesStorage`, rode `collectstatic --noinput` depois de cada edição de JS/CSS: o
  navegador recebe a cópia coletada, não o arquivo do disco.
- `runserver --noreload` com loader em cache serve o template antigo: itere sem a opção, ou reinicie.
