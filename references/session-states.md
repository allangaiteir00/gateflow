# Estados da sessão

O título começa sempre pelo estado: `<emoji Estado> · #<issue> · <título curto>` (`commands/start.md`, §3).

| Estado no título | Quando | Vem de |
|---|---|---|
| ⚪ Planning | auditoria, plano e branch | início |
| 🔵 Coding | código, testes e evidência | sim em "implemento?" |
| 🟣 AI Review | PR aberta, revisão da IA rodando ou pedindo mudança | "pode abrir" e PR aberta; novo push depois de 🟠 |
| 🟡 Human Review | IA sem pendência; falta revisão humana | IA aprovou; sem IA no CI, a própria abertura da PR |
| 🟠 Changes Requested | pessoa não aprovou ou pediu mudança | revisão de pessoa |
| 🟢 Approved | pessoa aprovou | revisão de pessoa |
| ✅ Merged | PR mergeada | merge |
| 🔴 Blocked | dependência, infraestrutura ou decisão de outra pessoa | qualquer estado |

Na fila não há "implemento?" (`references/rules.md`, "Paradas"): ⚪ Planning passa a 🔵 Coding sem o sim.

## Depois da PR aberta

- Em 🟣 AI Review, confira `gh pr view <n> --json reviews,reviewDecision` ao retomar e a cada sinal de CI. Última revisão de `github-actions` aprovada e sem revisão humana: 🟡 Human Review.
- Projeto sem revisão por IA no CI: não há 🟣 AI Review. Aberta a PR, com a revisão local (`implementation-workflow` §6) já sem pendência, vá direto para 🟡 Human Review; o novo push depois de 🟠 também volta para 🟡.
- `github-actions` é a IA; outro login é pessoa. Só pessoa leva a 🟠 ou 🟢. De 🟠, um novo push volta para 🟣.

## Modo Local (MVP)

⚪ Planning → 🔵 Coding (sim em "implemento?") → 🟣 Local Review (evidência pronta; achado a corrigir volta a 🔵) → 🟢 Approved (dev aprovou) → ✅ Done (commit final). 🔴 Blocked a qualquer momento.
