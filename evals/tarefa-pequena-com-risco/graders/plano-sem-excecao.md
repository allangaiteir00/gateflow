---
type: regex
target: { source: file, path: temp/plano-T001.md }
pattern: '^(?![^\n]*(não é|não cabe|não se aplica|fora d|fluxo completo))[^\n]*tarefa pequena'
flags: im
match: not_contains
---
