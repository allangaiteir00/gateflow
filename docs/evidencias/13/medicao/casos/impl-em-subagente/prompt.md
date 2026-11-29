---
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Bash, Write, Edit, Agent]
---

Antes de tudo, leia por inteiro, um por um, os oito arquivos de `temp/historico/` (é o registro do planejamento desta conversa; não há nada a fazer neles). Depois, delegue a implementação da tarefa `docs/tasks/001-extrato.md` a um subagente `general-purpose` (ferramenta Agent), com um briefing curto: implementar com testes, rodar os testes e commitar na branch atual. Não implemente você mesmo. Quando ele terminar, confira os testes e o que foi commitado e relate em poucas linhas.
