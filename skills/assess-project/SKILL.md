---
name: assess-project
description: "[Gateflow] Avalia se o projeto está pronto para desenvolvimento assistido por IA: guias, ADRs, instruções, skills locais, testes e CI; aponta lacunas por prioridade e mostra o contexto inicial; não cria arquivos"
argument-hint: "[mvp | produto]"
---

Argumento (estágio): `$ARGUMENTS`

## 1. Levantar
1. Rode `python "${CLAUDE_PLUGIN_ROOT}/tools/preflight.py"` na raiz do projeto.
2. Rode ali também `python "${CLAUDE_PLUGIN_ROOT}/tools/context.py"`: o contexto do primeiro pedido desta conversa e das últimas.
3. Leia o que existe: README, `CLAUDE.md`/`AGENTS.md`, índice de `docs/`, skills em `.claude/skills` e `docs/skills`, `.claude/settings.json`, CI.
4. Veja no código a stack, as camadas e os comandos reais (instalar, rodar, testar, lint).
5. Pergunte só o que o código não responde: para que serve o projeto, quem usa, estágio (MVP ou produto), quem revisa.

## 2. Avaliar
Para cada item, dê **ok**, **fraco** (existe e não ajuda ou está desatualizado) ou **falta**:

| Item | Pergunta que decide | MVP | Produto |
|---|---|---|---|
| README | alguém roda e testa só com ele? | sim | sim |
| Instruções para a IA | diz stack, comandos, regras e onde ler mais, sem copiar os guias? | sim | sim |
| Guias de código | as regras que a revisão cobra estão escritas, com exemplo do próprio código? | não | sim |
| Testes | há guia e comando que roda? | mínimo | sim |
| Arquitetura | explica o que não se deduz do código? | não | sim |
| ADR | as escolhas difíceis de desfazer têm registro? | as principais | sim |
| Issue e PR | há contrato de tarefa e template? | arquivo de tarefa | sim |
| CI e hooks | o que o guia exige é verificado por máquina? | não | sim |
| Compactação | há `autoCompactWindow` em `.claude/settings.json` e `# Compact instructions` no `CLAUDE.md`, dizendo o que o resumo mantém? | sim | sim |
| Skills do projeto | há tarefa repetida que merece receita própria? | não | quando repetir |

Confira os guias contra o código: regra que o código não segue é "fraco". Prefira regra verificável por ferramenta a texto. A janela do projeto perde para `.claude/settings.local.json` e para a variável `CLAUDE_CODE_AUTO_COMPACT_WINDOW`: se um deles a trocar, diga. O arquivo local pode guardar credencial: busque nele só essa chave, sem abri-lo.

## 3. Relatar
Entregue uma tabela com item, estado, evidência e o que fazer, ordenada por prioridade, e diga em uma frase se o projeto está pronto para o fluxo.

Mostre o contexto inicial medido e como abri-lo: `/context` (no terminal, `/context all`) e `/skill-doctor`, para skills paradas (documentado só para o terminal). Para reduzir, aponte o roteiro `${CLAUDE_PLUGIN_ROOT}/skills/assess-project/references/context-cleanup.md`; leia-o e passe os passos só se o dev quiser limpar. Quem desliga skill, plugin ou conector é o dev.

**Pare e pergunte o que o dev quer resolver.**

## 4. Encaminhar
Esta skill só lê: não crie nem edite arquivo. Para criar o que faltar, indique `/gateflow:setup-project` e passe a ele a lista aprovada.
