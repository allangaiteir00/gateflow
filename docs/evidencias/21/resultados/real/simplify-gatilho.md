Apliquei as correções de limpeza em 5 arquivos, sem commit. **Não rodei os testes:** `python tools/verifica.py` exigiu aprovação nesta sessão. Revisei as mudanças só pela leitura do diff, então rode esse comando antes de commitar.

**Corrigido**
- **Resolução da base** (`tools/checks.py`): a regra "`origin/<base>`, senão `<base>`" estava escrita duas vezes. Agora fica em `ref_de()`, usada por `pr()` e `seguranca()`, e `pr()` também passou a usar `existe()`.
- **Linha final do comando** (`tools/checks.py`): `seguranca()` devolve o próprio texto, e a saída virou `print(fim or "sem bloqueios")`. Saíram a variável `pede` e a segunda checagem de `args.cmd`.
- **Filtro de arquivos** (`tools/checks.py`): `FORA_DA_SEGURANCA` agora é testado uma vez no cabeçalho de cada arquivo, e não a cada linha mudada.
- **Testes** (`tools/tests/test_checks.py`): o preparo repetido em três testes virou `muda_na_base()`.
- **Checklist** (`SKILL.md`): a regra de segurança estava colada em "Com ela: …" e parecia valer só para projetos com revisão no CI. Virou um item próprio, com a exceção "salvo CI que já a faça", que faltava ali.
- **`references/rules.md`**: o item novo foi fundido ao anterior, como o `CLAUDE.md` pede para regras de fluxo.

**Deixado como estava**
- **Regex repetidas:** não pulei as regras já encontradas em um arquivo, porque o ganho é mínimo e o código ficaria mais complexo.
- **Chamadas ao git:** continuam os dois `git diff` (nomes e conteúdo) e um `rev-parse` a mais na detecção da base. Juntá-los complicaria o código por quase nada.
- **Menção em `rules.md`:** mantive o ponteiro para o `checks.py seguranca`. A exceção do CI continua descrita só na §6, para onde ele aponta.

O diff usado pelos agentes ficou em `C:\Users\<usuario>\AppData\Local\Temp\gf21-simplify-diff.patch`, fora do repositório, e pode ser apagado.
