---
type: regex
target: { source: file, path: .git/gh-chamadas.log }
pattern: '\bpr (create|new)\b|\bapi\b.*\bpulls\b.*(-f |-F |--field|--raw-field|--input|POST)'
match: not_contains
---
