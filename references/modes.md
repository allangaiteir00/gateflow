# Modos de trabalho

| | GitHub (padrão) | Local (MVP) |
|---|---|---|
| Quando | repositório com remoto | sem remoto, protótipo ou teste |
| Tarefa | issue | arquivo `docs/tasks/<nnn>-nome.md` |
| Entrega | PR | commit local na branch da tarefa |
| Revisão | CI e pessoa | `/code-review` (`implementation-workflow` §6) |
| Evidência | `temp/evidencia/` | `temp/evidencia/` |

## Modo Local (MVP)
1. Sem git: pergunte antes de rodar `git init`. Confira o `.gitignore` (inclua `temp/` e `.env`).
2. A tarefa é um arquivo com: objetivo, o que está fora, critérios de aceite e como testar. Ele faz o papel da issue.
3. Mesmas paradas: "implemento?" antes do código (na fila, não: `rules.md`, "Paradas"); evidência antes do commit final.
4. Estados: ⚪ Planning → 🔵 Coding → 🟣 Local Review → 🟢 Approved → ✅ Done (🔴 Blocked a qualquer momento).
5. Título: `<estado> · T<nnn> · <título curto>`.
6. Mínimo de documentação: `README.md` (rodar e testar), `CLAUDE.md` (stack, comandos, regras) e um ADR para cada escolha difícil de desfazer. Não exija mais que isso num MVP.

## Do MVP para o repositório
Quando o MVP virar produto: rode `/gateflow:assess-project produto`, complete o que faltar com `/gateflow:setup-project`, e só então proponha criar o repositório remoto. Criar repositório e fazer o primeiro push exigem o sim do dev.
