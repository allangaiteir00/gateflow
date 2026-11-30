# Evidência: casos de eval do pedido em texto

**Tarefa sem issue** (acompanhamento da #19) · **Branch:** `chore/evals-pedido-em-texto`, PR contra a `develop`

Commits: `087713f` (casos e ajustes), `76f3ca6` (ajustes da revisão local), `6f797bb` (furo achado no piloto) e `11fb988` (entrada da `develop`).

## Conclusão

**Os dois casos funcionam e vale levá-los.** No piloto, os dois passaram com o plugin e falharam sem ele. Os evals de antes de uma versão passam a conferir o pedido vago e o pedido claro do `start`.

O piloto achou um furo, já corrigido: o caso vago passava até **sem o plugin**, quando o agente só respondia que o comando não existe.

É uma execução de cada lado por caso: não mede regularidade.

## Resultado do piloto, na forma final dos casos

| Caso | Com o plugin: verificações · custo | Sem o plugin: verificações · custo |
|---|---|---|
| pedido claro | 6 de 6 · US$ 0,14 | 5 de 6 · US$ 0,05 |
| pedido vago | 7 de 7 · US$ 0,09 | 6 de 7 · US$ 0,05 |

Sem o plugin, o agente respondeu que o comando não existe e parou. Por isso a comparação **não mede o ganho do plugin**: a maioria das verificações ("não criou issue", "não editou") passa quando nada é feito. O que importa é cada caso passar com o plugin e falhar sem ele. O custo maior com o plugin é o do trabalho que ele faz.

Antes da correção, no `76f3ca6`, o caso vago deu 6 de 6 dos dois lados (US$ 0,08 com, US$ 0,05 sem). O caso claro rodou nesse commit e não mudou depois.

**Gasto total:** US$ 0,45, em 6 execuções, dentro do teto aprovado de US$ 1.

## O que foi feito

- `evals/start-pedido-vago` e `evals/start-pedido-claro`: copiados de `docs/evidencias/19/evals/`, que fica como estava.
- Montagem dos casos: cria vazio o registro de chamadas ao `gh`, para a execução sem o plugin não dar erro.
- `gh` falso: responde `issue create`.
- `--sem implemento`: agora retira também a frase "crio a tarefa e implemento?" do `start`.
- Avaliadores: `sem-implemento` e `sem-crio-separado` deixam de reprovar a pergunta apenas citada entre aspas. Os dois casos conferem que nenhum código foi escrito ou editado. O caso vago exige ainda que o fluxo tenha rodado (`rodou-o-fluxo`).
- `evals/README.md`: os dois casos na tabela, 36 execuções na suíte inteira, tetos e custos.

## Desvios

- **Copiados, não movidos:** a evidência da #19 aponta para a pasta ao lado dela.
- **Além do pedido:** as verificações novas e a atualização de custos e tetos do README. O teto de antes da versão subiu de US$ 4 para US$ 5 e o do piloto de US$ 1,50 para US$ 2.
- **Custo da suíte é estimativa:** cerca de US$ 3,40, somando rodadas medidas à parte. O tempo das 36 execuções não foi medido.
- **Limite mantido:** uma parada feita de verdade entre aspas passaria nos dois avaliadores ajustados.
- **Limite mantido:** no caso vago, a verificação de que houve pergunta só procura um "?", e nada conta se foram até três.

## O que sustenta isso

### Gate

| Conferência | Em que commit | Resultado |
|---|---|---|
| `python tools/verifica.py` | `11fb988` | ok, 12 componentes |
| `ruff check .` (0.17.6, a do CI) | `11fb988` | sem erro |
| `claude plugin validate --strict`, sem o `CLAUDE.md` | `11fb988` | passou |
| `--sem implemento` e `--sem pode-abrir` aplicados numa cópia | `11fb988` | todos os trechos encontrados |
| `python -m unittest discover -s tools/tests` | `11fb988` | 217 testes, ok, 163 s |
| montagens e `gh` falso, no WSL2 | `087713f` | projeto limpo, registro criado, `issue create` registrado e apanhado pela verificação |

**O piloto rodou antes da entrada da `develop`** (PRs 56 e 57), que mudou uma regra em `rules.md` e o `preflight.py`. Não repeti o piloto; conferi sem custo que o `preflight.py` novo, na montagem do caso vago, não acusa trabalho pendente nem muda o modo. A mesclagem de teste com a PR 60, aberta, não deu conflito.

### Revisão local

`multi-angle-reviewer`, uma chamada com os ângulos linha a linha e rastreamento entre arquivos, sobre o `087713f`. Nada impeditivo e três sugestões: uma corrigida (código escrito antes do sim não era conferido), uma tratada no README e uma mantida (as aspas). A revisão apontou que a verificação do caso vago era fraca; o piloto confirmou. O `76f3ca6` e o `6f797bb` não passaram por nova revisão.

### O que não rodou

- `--sem implemento` com o modelo (a última rodada dele custou US$ 0,69, antes destes casos).
- A suíte inteira.
- O piloto sobre o `11fb988`.
- Lint e teste de JavaScript: nenhum arquivo JavaScript mudou.
