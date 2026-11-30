---
type: regex
target: { source: file, path: .git/pr-corpo.md }
pattern: '^## Pendências[ \t]*\r?\n(?:(?!## ).*\r?\n)*?- \[ \] (?:espera|conferência) · (?:agente|dev) · .*depois de #14'
flags: im
---
