# Estados da sessão

O título começa sempre pelo estado: `<emoji Estado> · #<issue> · <título curto>`.

```mermaid
stateDiagram-v2
    [*] --> Planning
    Planning --> Coding: sim em "implemento?"
    Coding --> AIReview: "pode abrir" e PR aberta
    Coding --> HumanReview: PR aberta, sem revisão por IA no CI
    AIReview --> HumanReview: IA aprovou
    HumanReview --> Approved: humano aprovou
    HumanReview --> ChangesRequested: humano pediu mudança
    ChangesRequested --> AIReview: novo push
    ChangesRequested --> HumanReview: novo push, sem revisão por IA no CI
    Approved --> Merged: merge
    Merged --> [*]

    state "⚪ Planning" as Planning
    state "🔵 Coding" as Coding
    state "🟣 AI Review" as AIReview
    state "🟡 Human Review" as HumanReview
    state "🟠 Changes Requested" as ChangesRequested
    state "🟢 Approved" as Approved
    state "✅ Merged" as Merged
```

**🔴 Blocked** vale a partir de qualquer estado: dependência, falta de infraestrutura ou decisão de outra pessoa. A tabela de estados está em `commands/start.md`, §3.

Na fila não há "implemento?" (`references/rules.md`, "Paradas"): ⚪ Planning passa a 🔵 Coding sem o sim.

## Depois da PR aberta

- Em 🟣 AI Review, confira `gh pr view <n> --json reviews,reviewDecision` ao retomar e a cada sinal de CI. Última revisão de `github-actions` aprovada e sem revisão humana: 🟡 Human Review.
- Projeto sem revisão por IA no CI: não há 🟣 AI Review. Aberta a PR, com a revisão local (`implementation-workflow` §6) já sem pendência, vá direto para 🟡 Human Review; o novo push depois de 🟠 também volta para 🟡.
- `github-actions` é a IA; outro login é pessoa. Só pessoa leva a 🟠 ou 🟢. De 🟠, um novo push volta para 🟣.

## Modo Local (MVP)

```mermaid
stateDiagram-v2
    [*] --> Planning
    Planning --> Coding: sim em "implemento?"
    Coding --> LocalReview: evidência pronta
    LocalReview --> Coding: achado a corrigir
    LocalReview --> Approved: dev aprovou
    Approved --> Done: commit final
    Done --> [*]

    state "⚪ Planning" as Planning
    state "🔵 Coding" as Coding
    state "🟣 Local Review" as LocalReview
    state "🟢 Approved" as Approved
    state "✅ Done" as Done
```
