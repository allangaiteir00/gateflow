# Mudanças

Uma seção `## X.Y.Z · AAAA-MM-DD` por versão liberada, a mais nova em cima. Ela é escrita na branch da versão ([guia de PR](docs/conventions/pr_guide.md)) e vira a nota do release. As versões até a 0.8.0 não têm tag.

## 0.8.0 · 2026-11-29
- O fluxo passa a valer para qualquer projeto: os comandos de teste, lint, build, migração e servidor vêm do projeto em uso.
- O que é só de Django vai para uma referência carregada quando há `manage.py`; saem o conteúdo do projeto de origem e o `tools/test-scope.sh`.
- Push e PR só depois do "pode abrir", base do projeto no lugar de `develop` fixa e, sem revisão por IA no CI, revisão pelo `multi-angle-reviewer`.
- `ux-check`: seletores de login genéricos, e login recusado fora de `/login` deixa de sair como OK.

## 0.7.0 · 2026-11-29
- O repositório passa a ser o marketplace que distribui o plugin.
- `tools/verifica.py` confere o plugin no CI.
- Guia de PR, decisão sobre a distribuição, README e instruções para a IA.

## 0.6.3 · 2026-11-29
- A evidência aparece no corpo da PR, com link absoluto e prints embutidos (`tools/evidencia_pr.py`); `checks.py pr` bloqueia o corpo sem o link.

## 0.6.2 · 2026-11-29
- `evaluate` mede por branch e pelo horário de cada estado, sem contar conversa em dobro e com exclusões.

## 0.6.1 · 2026-11-29
- `implement-issue` mantém o estado no título da sessão.

## 0.6.0 · 2026-11-29
- Primeira versão neste repositório, com as variáveis `GATEFLOW_*` e a pasta `~/.gateflow`.
