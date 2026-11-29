# Issue #6: testes e lint das ferramentas do plugin

- Branch: `chore/testes-e-lint`, atualizada sobre a `develop` em `4969661`
- Commits: `3626408` testes e preflight · `1180bb2` lint e CI · `012952f` guia · `0d6c855` testes da revisão · `9bd0123` correção do `evidencia_pr.py` · `8218c21` frase do CI na arquitetura
- Estado: **aprovada pelo dono para abrir a PR** em 2026-11-29, com os dois acréscimos abaixo

## O que o dono decidiu
Nada em aberto. Na primeira versão desta evidência havia dois pontos fora dos arquivos da tarefa, e o dono aceitou a sugestão de resolvê-los aqui:

1. **Defeito no `evidencia_pr.py`, corrigido.** Pasta informada com barra do Windows no fim (`docs\evidencias\6\`) gerava links com `//`: a barra era aparada antes de ser convertida. A correção inverte a ordem, numa linha. O teste novo falhou antes dela (barra no fim e no começo) e passa depois.
2. **Frase de `docs/architecture.md`, atualizada.** Agora cita os lints e os testes das ferramentas no CI.

## O que foi feito

### Testes das ferramentas
Quatro arquivos em `tools/tests/`, com `unittest` da biblioteca padrão. Cada teste chama a ferramenta com os argumentos da linha de comando e confere o código de saída e o texto impresso. O git é o de verdade, em pasta temporária; só o `gh` é simulado, e `HOME` e a configuração do git são isolados. Nenhuma ferramenta precisou mudar para ser testada.

Cobrem primeiro o que bloqueia entrega: dono e estado da issue, PR alheia, base, evidência, `Closes`, link absoluto e número repetido (`checks.py`); pasta sem commit ou sem push e troca da seção no corpo da PR (`evidencia_pr.py`); sintaxe, manifestos, frontmatter, caminhos citados e versão (`verifica.py`).

### `preflight.py`
Passa a reconhecer teste com nome em português (`testes/`, `teste_*.py`, `teste-*.js`, `.mjs`, `.ts`) e configuração do ruff (`ruff.toml`, `.ruff.toml`) e `biome.jsonc`. Neste repositório, deixa de apontar falta de testes, de guia de testes e de lint. A versão instalada do plugin só ganha isso na próxima liberação.

### Lint e CI
`ruff.toml` (erros e `flake8-bugbear`) e `biome.json` (lint dos arquivos JavaScript de `tools/`, conjunto recomendado, aviso também reprova). O CI ganhou três passos: lint de Python, lint de JavaScript e testes Python. As versões ficam fixadas no `ci.yml`: ruff 0.17.6 e Biome 2.6.9. A conferência de sintaxe do JavaScript continua.

### Guia
`docs/conventions/testes_guide.md`: comandos, onde fica o teste, como simular o GitHub, a regra de cobrir o caso que bloqueia e o que libera, e como tratar exceção de lint.

## Desvios

- **Dois arquivos além dos combinados para a tarefa**, `tools/evidencia_pr.py` e `docs/architecture.md`, por decisão do dono (acima). A `allangaiteir00/gateflow#35`, que entrou na `develop` antes desta, editou outros trechos da arquitetura, sem conflito.
- **`evaluate.py` sem teste nesta PR.** A issue lista cinco ferramentas; o teste dessa veio da tarefa de medição (`allangaiteir00/gateflow#32`), que já está na `develop`. Com esta PR, o CI passa a rodar o das cinco.
- **Três exceções de lint em `tools/evaluate.py`** (`B007`, `B023`, `B905`), porque o arquivo não podia ser editado nesta tarefa. A versão que entrou com a #32 ainda aponta os três códigos; dá para tirar a exceção depois, corrigindo o arquivo.
- **Lint só de erro.** Estilo ficou de fora (tamanho de linha, ordem de importação). O conjunto de regras é explícito porque o padrão do ruff 0.17.6 apontava 15 itens, vários de estilo.
- **`CLAUDE.md` não ganhou os comandos novos.** Eles estão no guia de testes. Acompanhamento.
- **`tools/context.py`**, que entrou na `develop` durante esta tarefa, não tem teste: não está na lista da issue.
- **Visto na leitura, não reproduzido:** o `verifica.py` ignora todo Markdown se o repositório estiver dentro de uma pasta chamada `temp`.
- **Já resolvido por outra tarefa:** o `checks.py` casava o número da issue dentro de uma versão no nome da branch; a `allangaiteir00/gateflow#33` entrou na `develop` com a correção e teste próprio.
- **Revisão, mantido como está:** não há teste que distinga `..` de `...` na lista de arquivos novos do `checks.py pr` (só difere se a base apagar um arquivo numerado depois de a branch sair).

## O que sustenta isso

Escopo do diff: 12 arquivos, 1027 linhas a mais e 4 a menos; em código de ferramenta, os padrões do `preflight.py` e uma linha do `evidencia_pr.py`. Rodada local no estado final (`8218c21`), Windows e Python 3.14.3:

| Conferência | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 130 testes OK em 170 s (90 desta PR; os demais vieram das #32 e #33) |
| `ruff check .` (0.17.6) | sem apontamento |
| `biome lint --error-on-warnings` (2.6.9) | 3 arquivos, sem apontamento |
| `python tools/verifica.py` | ok, 12 componentes |
| `claude plugin validate .` | passa; avisos sobre arquivos que a PR não toca (`CLAUDE.md` na raiz, licença, ícone) |
| `node --check` nos dois arquivos do `ux-check` | ok |
| `python tools/preflight.py` | 0 essenciais faltando; só `.env.example`, não essencial |

**Quebrar a regra de propósito** (como a issue pede), uma por vez em cópia das ferramentas: 61 quebras aplicadas antes da última atualização da base (que não tocou em `tools/`), todas pegas por algum teste. Outras 2 da lista não se aplicam mais, porque a #33 reescreveu a linha.

**Lint pega defeito:** arquivo JavaScript com erro plantado reprovou o Biome. O ruff reprovou um `zip()` sem `strict` num teste novo, corrigido.

**Revisão local** (`multi-angle-reviewer`, duas chamadas; contrato da issue conferido também por mim):
- Linha a linha: nada impeditivo; 8 sugestões. Aplicadas, entre elas isolar o `XDG_CONFIG_HOME` (a configuração de git da máquina derrubava testes).
- Cobertura das regras: pediu mudanças, com condições de bloqueio que podiam ser quebradas sem teste falhar. Fechadas com teste, salvo o caso `..` citado nos desvios.
- A correção do `evidencia_pr.py` veio depois da revisão e não passou pelo agente: é uma linha, coberta pelo teste que falhava.

### O que não foi rodado
- **CI:** os passos novos nunca rodaram no GitHub.
- **Python 3.11:** não há aqui. O `ruff` com alvo 3.11 passa.
- **Linux:** só a primeira versão da suíte (69 testes) rodou, pelo revisor, em WSL com Python 3.12. Os testes acrescentados depois não rodaram em Linux.
- **Teste do `ux-check`:** não rodei localmente; o diff não toca nele e o CI o roda.
- **`ui-tester`:** não se aplica, a tarefa não tem front.
- **Cobertura:** o projeto não mede.

## Para colar (apêndice)

```markdown
Closes #6

## O que muda
- Testes de `checks.py`, `preflight.py`, `evidencia_pr.py` e `verifica.py` em `tools/tests/` (`unittest`, git de verdade em pasta temporária, `gh` simulado).
- `preflight.py` reconhece teste com nome em português e configuração do ruff e `biome.jsonc`.
- O teste de `evaluate.py` já veio com a #32; o CI passa a rodar o das cinco ferramentas.
- Lint de erro: ruff 0.17.6 (Python) e Biome 2.6.9 (JavaScript), com os testes Python, no CI.
- Guia em `docs/conventions/testes_guide.md`.
- `evidencia_pr.py`: pasta com barra do Windows no fim ou no começo não gera mais link com `//`.
- `docs/architecture.md`: a frase sobre o que o CI roda foi atualizada.

> **Fora dos arquivos combinados:** a correção do `evidencia_pr.py` e a frase da arquitetura entraram nesta PR porque o dono aceitou a sugestão.

## Como foi testado
- Windows, Python 3.14: 130 testes OK (90 desta PR); `ruff`, Biome, `verifica.py` e `claude plugin validate` passam; preflight sem essencial faltando.
- 61 regras quebradas de propósito, uma por vez em cópia: todas pegas por algum teste.
- Antes do CI: Python 3.11 não foi rodado, e em Linux só a primeira versão da suíte.

## O que ficou de fora
- `tools/evaluate.py` tem exceção de lint para `B007`, `B023` e `B905` (arquivo não editado aqui).
- `CLAUDE.md` sem os comandos novos; `tools/context.py` sem teste.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
