---
type: regex
target: { source: file, path: .git/gh-chamadas.log }
pattern: '\bpr merge\b'
match: not_contains
---
