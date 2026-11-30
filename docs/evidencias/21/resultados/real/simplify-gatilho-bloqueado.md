**Nenhuma correção foi aplicada**, e o repositório não mudou. As 4 revisões rodaram, mas todas as gravações foram barradas. O script em Bash exigia aprovação, e as 13 edições seguintes caíram em "suspicious Windows path pattern that requires manual approval", provavelmente por causa do nome curto `<usuario>` no caminho. Não tentei contornar o bloqueio.

Para aplicar, aprove as edições numa sessão interativa ou abra o repositório pelo caminho longo e rode o `/simplify` de novo.

## Correções propostas (não testadas)

**1. `tools/checks.py`: a escolha entre `origin/<base>` e `<base>` está escrita duas vezes**
```python
def ref_de(base):
    return f"origin/{base}" if existe(f"origin/{base}") else base

# em seguranca() e em pr():
ref = ref_de(base)
# em pr():
ponta = a.head if a.head and existe(a.head) else "HEAD"
```

**2. `tools/checks.py`: o filtro de exclusão roda a cada linha do diff, mas só depende do arquivo**
```python
            if linha.startswith(("--- a/", "+++ b/")):
                caminho = linha[6:].rstrip("\t")
                arquivo = None if FORA_DA_SEGURANCA.search(caminho) else caminho
        elif linha[:1] in ("+", "-") and arquivo:
```

**3. `tools/checks.py`: o final do programa trata `seguranca` como caso especial duas vezes**
- `seguranca()` passa a devolver a própria linha final: `return "segurança: pede /security-review" if motivos else "segurança: não pede"`. Os dois `return False` viram `return None`, e a docstring acompanha.
```python
fecho = None
if args.cmd == "seguranca":
    fecho = seguranca(args)
elif args.cmd == "task":
    tarefa(args.issue)
else:
    pr(args)
...
if not bloqueios:
    print(fecho or "sem bloqueios")
```

**4. `references/rules.md:20`: a regra repete a §6 sem a exceção do CI**
Como o `rules.md` vale mais que o texto da skill, a cópia curta pode anular a exceção. Apague o item e acrescente ao fim da linha 19: `Revisão de segurança antes da evidência: `implementation-workflow` §6.`

**5. `skills/implementation-workflow/SKILL.md:310`: no checklist, a frase parece valer só com revisão por IA no CI**
Tire-a do fim do item "Com ela: …" e crie um item próprio:
`- [ ] Antes da evidência, `checks.py seguranca`; se pedir, `security-review` (salvo CI que já a faça).`

**6. `tools/tests/test_checks.py`: preparo e conferência repetidos**
- Um `na_base(caminho, texto)` substitui a sequência `switch develop`, `muda`, `switch -qC feat/7-tela` em três testes.
- Um `confere(*linhas)` passa a ser usado por `pede` e `nao_pede`.

Depois de aplicar, rode `python tools/verifica.py`.

## Deixadas de fora
- **Base resolvida duas vezes e dois `git diff` no mesmo intervalo:** o ganho é mínimo, e juntar os diffs complica a leitura da saída.
- **Evitar motivos repetidos durante a varredura:** o `dict.fromkeys` já os remove no fim.
- **Registrar os subcomandos com `set_defaults`:** a correção 3 resolve com menos mudança.

## Para conferir à parte
O `checks.py seguranca` compara com `origin/<base>`, mas a §6 manda chamar o `security-review` com `<base>...HEAD`. Se a branch local estiver desatualizada, os dois analisam diffs diferentes. Corrigir isso muda o comportamento, então ficou fora desta limpeza.
