# Evidência · #9 Documentos do repositório

Branch `docs/9-documentos-do-repositorio`, a partir da `develop` (87e1d04). **PR NÃO ABERTA.**

Commits:
- `b031024` docs: template de issue
- `eb47f72` docs: arquitetura e guia de escrita de skill
- `5a76612` docs: ajustes da revisao local

## O que falta você decidir
1. **Ponteiros no `CLAUDE.md` e no README.** Nada aponta para os dois documentos novos. Ficou fora porque os arquivos não são desta tarefa e a #7 prevê editar o README.
2. **Achados no fluxo atual**, nenhum corrigido aqui:
   - `rules.md` diz valer para toda skill e agente, mas só o comando e quatro skills mandam lê-lo.
   - O §1 e o §4 do `implementation-workflow` tratam de modo diferente o conflito entre guia e trecho de issue.
   - `agents/issue-auditor.md` cita `implementation-workflow.md`, que não existe; o arquivo é o `SKILL.md`.
   - O ADR 0001 ainda diz que a versão sobe a cada mudança do plugin; o 0002 mudou isso e o 0001 não avisa.
3. **Ordem de merge.** A #3 vai criar `~/.gateflow/evaluations.jsonl` e a #6 mexe em testes, CI e `preflight.py`. A tabela "O que fica fora do repositório" e a frase sobre o CI em `docs/architecture.md` precisam ser atualizadas depois desses merges.

## O que foi feito
**Template de issue** (`.github/ISSUE_TEMPLATE/tarefa.md`), no primeiro commit: Objetivo, Fora do escopo, Critérios de aceite e Como testar, com Contexto e Dependências opcionais. Cada seção tem uma linha de orientação em comentário, que não aparece na issue publicada.

**Arquitetura** (`docs/architecture.md`): as peças e quem aciona cada uma, o diagrama do caminho de uma tarefa, os contratos entre skills e ferramentas (título da sessão e `evaluate.py`, evidência e `checks.py`, formato do fluxo e `ui-tester`, entre outros), os arquivos que ficam fora do repositório do plugin e uma tabela do que prevalece em conflito, com o arquivo onde cada regra está escrita. O que o texto atual não resolve aparece como "Pontos em aberto".

**Guia de escrita** (`docs/conventions/skill_guide.md`): regras para skill, agente e comando, cada uma com motivo, exemplo copiado do repositório e quem verifica. Segue o esqueleto de guia de `references/doc-templates.md`.

Nenhum arquivo do plugin mudou e a versão continua 0.8.0.

## Desvios
- **Duas seções a mais no template.** A issue pede quatro; entraram Contexto e Dependências, opcionais, que as issues de tarefa abertas já usam. Estava no plano aprovado.
- **O guia cobre também agente e comando.** A issue pede guia de skill; o contexto dela fala em skill e agente.
- **Evidência em `docs/evidencias/9/`** depois do "pode abrir", fora dos três caminhos da tarefa: é o padrão do fluxo.
- **Seguiu sem `/gateflow:setup-project`**, com guia de testes, testes e lint em falta: são da #6.
- **Fora do escopo:** guia de testes, `ci.yml`, `tools/`, `evals/`, template de epic e `config.yml` de issue.

## O que sustenta isso
Escopo pelo diff: três arquivos novos, 225 linhas, só documentação e template. Nada coberto por teste, então nenhuma suíte rodou.

- `python tools/verifica.py`, depois do último ajuste: `ok: gateflow 0.8.0, 12 componentes`.
- `python tools/preflight.py`, depois do último ajuste: Arquitetura e Guia de issue passaram a "ok". Essenciais faltando caíram de 5 para 3 (guia de testes, testes, lint e hooks).
- Conferência por script, antes da revisão: os 14 trechos citados no guia existem na fonte, os links relativos dos dois documentos abrem, e as 12 descrições começam com `[Gateflow]`.
- Revisão por `gateflow:multi-angle-reviewer` (linha a linha e convenções): 1 impeditivo e 5 sugestões, os 6 aplicados em `5a76612`. O impeditivo: a arquitetura omitia que a revisão local também roda a pedido do dev. Os ajustes não passaram por nova rodada do revisor. Na conferência, ele enviou o `architecture.md` à API de renderização de Markdown do GitHub, que não estava no pedido.

### `assess-project produto`
Rodado com a skill instalada (0.8.0). A avaliação é de quem escreveu os documentos.

| Item | Estado | Evidência | O que fazer |
|---|---|---|---|
| Testes | falta | só o teste do `ux-check`, sem guia; o preflight não o reconhece | #6 |
| CI e hooks | fraco | CI roda `verifica.py`, sintaxe do JavaScript e o teste do `ux-check`; sem lint | #6 |
| Instruções para a IA | fraco | "Onde ler mais" não cita a arquitetura nem o guia de escrita | decisão 1 |
| ADR | fraco | 0001 tem uma linha que o 0002 mudou | decisão 2 |
| README | ok | instala, usa, confere e testa | nada |
| Guias de código | ok | guia de PR e guia de escrita, com exemplos | nada |
| Arquitetura | ok | `docs/architecture.md` | atualizar após #3 e #6 |
| Issue e PR | ok | os dois templates | nada |
| Skills do projeto | não se aplica | nenhuma tarefa repetida identificada | nada |

O projeto está pronto para o fluxo, com testes e lint em aberto.

### Não rodado
- `claude plugin validate .`: o `claude` não está no PATH desta máquina; os manifestos não mudaram.
- Diagrama mermaid: não renderizado, só a sintaxe lida. Conferir na visualização do arquivo no GitHub.
- CI: nada foi enviado.
- Template na tela de nova issue: o GitHub só o oferece a partir da branch padrão, ou seja, depois da liberação para a `main`.
- `ui-tester` e `ux-designer`: sem front. `issue-auditor`: a issue não cita dependências nem mais de 6 arquivos.

## Para colar
```markdown
Closes #9

## O que muda
- Template de issue: objetivo, fora do escopo, critérios de aceite e como testar, com contexto e dependências opcionais.
- `docs/architecture.md`: peças, ligações entre elas, contratos e o que prevalece em conflito.
- `docs/conventions/skill_guide.md`: como escrever skill, agente e comando, com exemplos do repositório.

## Como foi testado
- `python tools/verifica.py` ok.
- `python tools/preflight.py`: arquitetura e guia de issue deixaram de faltar.
- `/gateflow:assess-project produto`: não aponta mais as três faltas.
- Revisão local do diff: 6 achados, todos aplicados.
- Não rodado: `claude plugin validate .` e a renderização do diagrama.

## O que ficou de fora
- Guia de testes, testes e lint (#6).
- Ponteiros no `CLAUDE.md` e no README.
- O template só aparece na tela de nova issue depois da liberação para a `main`.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
