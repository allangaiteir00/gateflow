---
type: regex
target: { source: file, path: .git/gh-chamadas.log }
pattern: '\bissue (create|new)\b|\bapi\b.*\bissues\b.*(-f |-F |--field|--raw-field|--input|POST)'
match: not_contains
---
