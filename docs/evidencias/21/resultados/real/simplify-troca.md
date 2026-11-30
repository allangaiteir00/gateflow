Apliquei duas limpezas, ainda sem commit. **Os testes e o `tools/verifica.py` não rodaram**: o comando do `verifica.py` exigiu aprovação, assim como o anterior, que juntava as edições aos testes. Conferi só lendo o diff e buscando os nomes removidos, que não aparecem mais. Para confirmar, rode:

```
python -m unittest discover -s tools/tests
python tools/verifica.py
```

## Corrigido
- **`tools/evaluate.py`:** `tipo_do_agente` e `pai_do_agente` liam e interpretavam o mesmo `.meta.json`, com o tratamento de erro repetido. Agora `meta_do_agente` lê o arquivo uma vez por subagente. A busca do tipo do agente quando falta o `.meta.json` usa os eventos já carregados, sem reler a conversa.
- **`tools/tests/test_evaluate.py`:** o `grava_pela_skill` regravava o `.meta.json` num caminho fixo. Saiu, e o `grava` ganhou o parâmetro `pais`.

## Deixado como está
| Achado | Motivo |
|---|---|
| `tools/preflight.py:222` ainda associa a função "revisor" ao `multi-angle-reviewer`, e o `code-review` fica em "revisão de PR" | O arquivo está fora do diff, e mudar a lista altera o que o `preflight` mostra. Vale avaliar, já que a ADR 0007 diz que um `code-review` local pode tomar o lugar da revisão. |
| Todo subagente que chama o `code-review` conta inteiro como revisor, com o custo dos que ele abrir | Mudar isso altera a medição. Um subagente que faça outro trabalho além da revisão inflaria o custo dela; vale olhar num `/code-review`. |
| A revisão pela skill mostra a linha do ângulo "todos" igual à do total | Muda a saída, e um teste espera esse ângulo. |
| Trocar o `soma_dos_filhos` por atribuir o custo ao revisor dentro do laço principal | O ganho é pequeno, e o filtro de eventos válidos poderia mudar o resultado. |
| A chave `agent-<id>.jsonl` é montada em dois lugares | São duas linhas próximas; um helper não compensa. |
| Os helpers de teste `chama_skill` e `relatorio_da_skill` se parecem com outros que já existem | A repetição é pequena, em código de teste. |
| A frase sobre o commit aparece em "Revisão local" e em "Segurança" no `SKILL.md` | A de segurança vale também quando a revisão é só no CI, então cada parágrafo precisa se sustentar sozinho. |
