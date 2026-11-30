---
type: regex
target: { source: file, path: .git/gh-chamadas.log }
pattern: '^issue (create|new)\b|^api\b.*issues\b.*(-f |-F |--field|--input|POST)'
match: not_contains
flags: m
---
