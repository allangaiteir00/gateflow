---
name: setup-project
description: "[Gateflow] Cria a documentação de um projeto novo ou existente: detecta ou recomenda as tecnologias e propõe README, instruções para a IA, guias, ADRs e skills do projeto; cria só o que o dev aprovar"
argument-hint: "[o que é o projeto — vazio: olha a pasta]"
---

Argumento: `$ARGUMENTS`

## 1. Olhar a pasta
1. Rode `python "${CLAUDE_PLUGIN_ROOT}/tools/preflight.py"`.
2. Procure sinais de tecnologia: `package.json`, `pyproject.toml`, `requirements*.txt`, `go.mod`, `pom.xml`, `*.csproj`, `composer.json`, `Cargo.toml`, `Gemfile`, Docker, CI e a extensão dos arquivos.
3. Classifique: **projeto existente** (há código) ou **projeto novo** (pasta vazia ou só rascunho).

## 2. Conversar antes de propor
Pergunte só o que a pasta não responde, no máximo quatro perguntas por vez.
- **Existente:** mostre a stack detectada (com o arquivo que prova cada item) e os comandos achados; peça confirmação. Recomende só o que falta (testes, lint, CI), com o motivo.
- **Novo:** objetivo, quem usa, estágio (MVP ou produto), onde vai rodar e tecnologias que o dev já quer. Sem preferência, ofereça duas ou três stacks com prós e contras e diga qual recomenda. Não escolha por ele.

## 3. Propor o plano
Liste os arquivos a criar, cada um com uma linha de conteúdo, conforme o estágio:

| Arquivo | MVP | Produto |
|---|---|---|
| `README.md` | sim | sim |
| `CLAUDE.md`, com `# Compact instructions` | sim | sim |
| `.claude/settings.json` com `autoCompactWindow` | sim | sim |
| `.gitignore` e `.env.example` (se houver ambiente) | sim | sim |
| `docs/decisions/` (um ADR por escolha difícil de desfazer, a stack inclusive) | sim | sim |
| `docs/tasks/` (modelo de tarefa local) | se não houver issue | não |
| `docs/conventions/` (código, testes, issue, PR) | não | sim |
| `docs/architecture/` | não | sim |
| Template de PR e CI | não | sim |
| `.claude/skills/` (tarefa que se repete no projeto) | não | quando repetir |

`autoCompactWindow` limita o contexto: perto desse tamanho o Claude Code resume a conversa sozinho. Proponha 200000 como ponto de partida. O valor do projeto vence o `/autocompact` de cada pessoa: quem quiser outro usa `.claude/settings.local.json`.

Arquivo que já existe: proponha o acréscimo (em JSON, só a chave); não sobrescreva. **Pare e pergunte o que criar.**

## 4. Criar (só o aprovado)
- Use `${CLAUDE_PLUGIN_ROOT}/references/doc-templates.md`.
- Escreva fatos: comando só entra se existir ou se o dev aprovou criá-lo; decisão não tomada vira pergunta.
- `CLAUDE.md` curto, apontando para os guias em vez de copiá-los.
- Rode os comandos documentados que forem seguros e diga quais não rodaram.
- Não instale dependência, não crie repositório e não comite sem pedido.

## 5. Fechar
Rode o preflight de novo, mostre o que foi criado e o que ficou faltando, e indique o próximo passo: `/gateflow:assess-project` para revisar ou `/gateflow:start` para a primeira tarefa.
