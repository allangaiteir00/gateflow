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

**🔴 Blocked** vale a partir de qualquer estado: dependência, falta de infraestrutura ou decisão de outra pessoa. As regras completas estão em `commands/start.md`.

Na fila não há "implemento?" (`references/rules.md`, "Paradas"): ⚪ Planning passa a 🔵 Coding sem o sim.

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
