# Medições da issue #21

A decisão e a tabela com os números estão no [ADR 0007](../../../decisions/0007-revisor-e-seguranca.md).

| Programa | O que faz | Gasta uso |
|---|---|---|
| `comparacao.py` | roda o `multi-angle-reviewer` (ângulos 1, 2, 3 e 8) e o `/code-review medium`, com e sem o limite de achados, nos mesmos diffs | sim, teto de US$ 8 |
| `fixture_loja.py` | monta o diff com 15 defeitos; o de 25 é o [`fixture_revisor.py`](../../13/medicao/fixture_revisor.py) | não |
| `gatilho.py` | conta em quantas PRs mergeadas o `checks.py seguranca` pediria a revisão | não |
| `sonda_seguranca.py` | uma execução do `/security-review` restrito a um intervalo | sim, teto de US$ 0,80 |
| `sonda_fluxo.py` | o `/code-review` chamado pelo modelo, direto ou por subagente, no diff de 15; com `--prompt-do-fluxo`, usa o texto do fluxo e passa o `evaluate` na conversa | sim, teto de US$ 0,80 |
| `medicao_real.py` | segunda rodada: os dois revisores e o `/simplify` em duas mudanças reais deste repositório, e `/security-review` contra `/code-review` no diff de segurança | sim, teto de US$ 12 |
| `fixture_seguranca.py` | monta o diff com 9 falhas de segurança e 3 trechos seguros | não |

```
python docs/evidencias/21/medicao/comparacao.py --bracos nativo nativo-todos --execucoes 2 --brutos <pasta fora do repositório>
python docs/evidencias/21/medicao/gatilho.py
python docs/evidencias/21/medicao/sonda_seguranca.py
python docs/evidencias/21/medicao/sonda_fluxo.py --prompt-do-fluxo --brutos <pasta fora do repositório>
python docs/evidencias/21/medicao/medicao_real.py --ensaio
python docs/evidencias/21/medicao/medicao_real.py --etapas seguranca revisores simplify --brutos <pasta fora do repositório>
```

O braço `revisor` do `comparacao.py` usa `agents/multi-angle-reviewer.md`, que saiu do plugin nesta issue: para repeti-lo, use um commit anterior à troca (por exemplo `a7664d6`), com `--bracos revisor nativo`.

## Como a correção foi feita
À mão, relato por relato, contra o gabarito de cada diff (em [`execucoes.json`](../resultados/execucoes.json)). Um defeito conta quando o relato descreve a causa certa no arquivo certo. A nota de cada execução está em [`notas.json`](../resultados/notas.json):

- `na_lista`: defeitos entre os achados do relato.
- `alem_do_limite`: defeitos que o `/code-review` só citou numa nota, por passarem do limite de 10 achados do esforço médio.
- `nao_procedem`: achados falsos.
- `fora_do_gabarito`: achados verdadeiros que o gabarito não previa.

No revisor, uma execução é a união dos quatro ângulos; o mesmo defeito visto por dois ângulos conta uma vez.

## Resultados guardados
- `resultados/revisor/`, `resultados/nativo/` e `resultados/nativo-todos/`: o texto de cada chamada, com o caminho da máquina trocado por `<repo>`.
- `resultados/execucoes.json` e `gastos.jsonl`: tokens, US$ estimado, tempo, ferramentas e comandos negados.
- `resultados/gatilho.json`: o que o gatilho disse de cada PR, até o commit anotado no arquivo.
- `resultados/sondas.md`: `/code-review` dentro do fluxo, `/security-review` com intervalo e `/verify` chamado pelo modelo.
- `resultados/fluxo-loja.md`: o relato da sonda com o texto do fluxo.
- `resultados/real/`, `real.json` e `gastos-real.jsonl`: relatos, consumo e gasto da segunda rodada. Do `/simplify`, também o `.patch` do que ele mudou e o resultado dos testes depois; os arquivos `-bloqueado` são a primeira tentativa, em que a edição foi negada.
- `resultados/notas-real.json` e `gabarito-seguranca.json`: a correção à mão da segunda rodada e o gabarito do diff de segurança.
