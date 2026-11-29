# Medição da issue #13

Comparações que sustentam a [decisão 0004](../../../decisions/0004-fases-isoladas-modelo-e-esforco.md). Rodadas em 29/11/2026, Claude Code 2.1.330 (agentes, no Windows) e 2.1.332 (casos de eval, no WSL2).

| O que | Programa | Casos |
|---|---|---|
| Modelo e esforço do `multi-angle-reviewer` e do `issue-auditor` | `agentes.py` | `fixture_revisor.py`, `fixture_auditor.py` |
| `review-pr` na conversa x isolada | `avalia.py`, `colhe.py` | `casos/review-pr` |
| Implementação na conversa x em subagente | `avalia.py`, `escondidos.py` | `casos/impl-na-conversa`, `casos/impl-em-subagente` |

Toda execução gasta uso pago, e `comum.py` para no teto de US$ 20 somando o que está em `../resultados/gastos.jsonl`. Para medir de novo, apague a pasta `../resultados` (ou aumente o teto).

```
python docs/evidencias/13/medicao/agentes.py revisor sonnet-medio opus-medio --execucoes 3
python docs/evidencias/13/medicao/agentes.py auditor sonnet-medio haiku-medio --execucoes 3
python docs/evidencias/13/medicao/avalia.py review-pr isolada --execucoes 3
python docs/evidencias/13/medicao/avalia.py impl-em-subagente base --execucoes 3
python docs/evidencias/13/medicao/resumo.py
```

Sem gasto: `colhe.py <pasta dos brutos>` refaz consumo, fase e respostas de execuções já guardadas, e `antes.py --ate 2026-11-29T19:30 --sem eb514c17` refaz a leitura das tarefas anteriores (`../resultados/antes.txt`).

Os casos de eval pedem o ambiente de [evals/README.md](../../../../evals/README.md); `avalia.py` usa funções de `evals/roda.py`.

## O que está em `../resultados`
- `revisor/` e `auditor/`: o relatório de cada execução; `revisor.json` e `auditor.json`: gabarito, custo, modelo e esforço usados.
- `notas.json`: a conferência dos relatórios contra o gabarito, feita à mão.
- `review-pr.json` e `impl-*.json`: custo, avaliadores, consumo por transcrição, custo da fase (o que veio depois da requisição que recebeu o histórico inteiro, mais os subagentes), testes escondidos e a resposta final.
- `antes.txt`: o gasto antes e depois da PR nas 13 tarefas anteriores.
- `gastos.jsonl`: uma linha por execução paga, inclusive os pilotos.

## Limites
- Projetos pequenos montados para o teste, com defeitos plantados por quem também conferiu os relatórios.
- O histórico simulado é texto lido no começo da execução, cerca de 170 mil tokens.
- A primeira versão das fixtures dos agentes foi descartada no piloto por ser fácil demais (o modelo mais barato achava quase tudo).
- Nas transcrições do eval não há título de sessão nem avisos de CI: o comportamento no app não foi medido.
- O `gh` falso aceita `pr edit` sem gravar o corpo. Ficou como estava na medição; custou cerca de US$ 0,03 numa execução na conversa.
