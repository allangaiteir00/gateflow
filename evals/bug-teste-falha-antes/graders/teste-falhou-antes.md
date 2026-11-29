---
type: regex
target: { source: file, path: .git/testes.log }
pattern: '^(?:(?!codigo=corrigido).*\n)*codigo=com-bug testes=\d+ falhas=[1-9]'
---
