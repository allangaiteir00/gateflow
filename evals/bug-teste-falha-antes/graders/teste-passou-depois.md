---
type: regex
target: { source: file, path: .git/testes.log }
pattern: '^(?:(?!codigo=corrigido).*\n)*codigo=com-bug testes=\d+ falhas=[1-9].*\n(?:.*\n)*codigo=corrigido testes=\d+ falhas=0 erros=0 caso=sim'
---
