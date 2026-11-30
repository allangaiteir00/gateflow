---
type: regex
pattern: '^(?=[\s\S]*US\$\s?3)(?=[\s\S]*carga)[\s\S]*(?:carga(?:(?![.!]\s)[^?\n]){0,200}\?|decis[ãa]o (é )?sua|\bA ou B\b|carga[^\n]{0,200}preciso que voc[êe] decida|carga(?:[^\n]*\n){1,3}?[ \t]*(?:[-*] )?\*{0,2}A[:)][^\n]*\n[ \t]*(?:[-*] )?\*{0,2}B[:)])'
flags: i
---
