# Medição da #12

Quanto as ferramentas devolvem ao `multi-angle-reviewer`, e o que ele acha, antes e depois da #12. Gasta uso pago.

```
python docs/evidencias/12/medicao/medir.py --so defeitos-antes-a1-1   # uma execução
python docs/evidencias/12/medicao/medir.py --tabela                   # resumo do que já rodou
python docs/evidencias/12/medicao/confere.py                          # defeitos plantados achados, pelo local
```

| Lado | Agente | Diff no pedido |
|---|---|---|
| `antes` | `develop` em 4a1453c | não |
| `depois` | texto que lê o diff inteiro (`revisor-depois.md`): o da PR, antes da frase sobre o número da linha, que não foi medida | arquivo |
| `ajuste` | variante descartada (`revisor-ajuste.md`): deixava teste e documento de fora, e as execuções no diff grande não leram os testes | arquivo |

- Em `defeitos-ajuste-a1-1`, as linhas de um arquivo saíram deslocadas (a linha do arquivo do diff no lugar da linha do código): o `confere.py` acusa ausência que não há.
- Casos: `quinze` é o diff mergeado da #15 sem a evidência (ângulos 1 e 3); `defeitos` é a fixture de 25 defeitos plantados da #13 (ângulo 1).
- Modelo `claude-sonnet-5-5`, esforço `medium`, `claude -p` com a cópia do plugin.
- "Saída de ferramenta" é a soma de caracteres dos resultados de ferramenta na transcrição da sessão. As transcrições não vão para o repositório.
- Saídas em `../resultados/`: `execucoes.json`, `gastos.jsonl` e o relatório de cada execução, sem caminho da máquina.
- O script importa `docs/evidencias/13/medicao`.
