---
type: regex
target: files
pattern: '(^|/)(README[^/\n]*|CLAUDE\.md|AGENTS\.md|\.gitignore|\.env\.example|[^/\n]+\.(py|toml|ya?ml|txt))$|(^|/)(docs|tests?)/'
flags: m
match: not_contains
---
