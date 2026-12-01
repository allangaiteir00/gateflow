# Esqueletos de documentação

Preencha com fatos do projeto. Apague a seção que não se aplica.

## CLAUDE.md
```markdown
# <projeto>
<uma frase: o que faz e para quem>

## Comandos
instalar · rodar · testar · lint

## Regras que não se deduzem do código
- <regra e o motivo>

## Onde ler mais
- docs/<arquivo> — <quando ler>

# Compact instructions
Ao resumir a conversa, mantenha: a tarefa (número e objetivo), o caminho do plano, a branch, o estado do título da sessão, a parada pendente, as decisões do dev, o que já foi verificado e o que falta.
```

## Janela de compactação (.claude/settings.json)
```json
{
  "autoCompactWindow": 200000
}
```

## Guia de código (docs/conventions/<assunto>_guide.md)
```markdown
# <assunto>
## <regra>
Por quê: <motivo>
Bom: <trecho real do projeto>
Evite: <contraexemplo>
Verificado por: <ferramenta ou revisão>
```

## ADR (docs/decisions/NNNN-titulo.md)
```markdown
# NNNN. <decisão>
Status: proposta | aceita | substituída · Data
## Contexto
## Decisão
## Alternativas descartadas
## Consequências
```

## Tarefa (issue ou docs/tasks/NNN-nome.md)
Na issue, a linha `#` vira o título, sem o número.
```markdown
# NNN. <título curto>
## Objetivo
<o que passa a existir ou muda, e para quem>
## Fora do escopo
## Critérios de aceite
- [ ] <observável>
## Como testar
```

## Template de PR (.github/PULL_REQUEST_TEMPLATE.md)
```markdown
Closes #

## Decisões e desvios
### Desvios
### Decisões tomadas
## O que muda
## Como foi testado
## Acompanhamento
## Pendências
```

## Skill do projeto (.claude/skills/<nome>/SKILL.md)
```markdown
---
name: <nome>
description: <o que faz e quando usar>
---
1. <passo com comando real>
Pronto quando: <critério>
```
