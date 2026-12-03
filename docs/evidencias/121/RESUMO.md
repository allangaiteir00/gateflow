# Evidência da issue #121 · histórico de tamanho, tempo, custo e modelo por tarefa

- Issue: #121 (epic #124)
- Branch: `feat/121-historico-por-tarefa`, saída da `develop`
- Commits: `feat: histórico de tamanho, tempo, custo e modelo por tarefa (#121)` e `fix: achados da revisão local do histórico (#121)`
- Estado: PR aberta contra a `develop`

## O que falta você decidir

Nada a decidir. Lição para `docs/licoes.md`: nenhuma.

## O que foi feito

### O histórico
Existe agora o arquivo `~/.gateflow/historico.jsonl`, só na máquina, com uma linha por tarefa (projeto e branch). Cada linha traz: linhas adicionadas e removidas e arquivos, separados em código, teste e texto; quantos arquivos de evidência ficaram de fora; tempo ativo, espera do dev e tempo corrido; custo; modelos; versões do plugin; datas do primeiro e do último commit e do merge; números das PRs; e o epic (a issue pai no GitHub). A mesma tarefa substitui a própria linha.

O que não foi medido fica `null` e o grupo entra na lista `nao_medido` (`tamanho`, `consumo` ou `epic`); nunca vira zero. Se a tarefa já tinha um grupo medido e uma medida nova não o acha (transcrição apagada, branch já sem diff), o valor antigo continua.

### Quem grava
- `evaluate.py --salva` de uma branch, num projeto só e sem `--ate`, grava a linha da tarefa e imprime `Histórico da tarefa (...)`. Falha nessa gravação vira uma linha de aviso; a avaliação já salva não cai.
- `python tools/historico.py [--projeto PASTA] [--base REF]` (arquivo novo) preenche com as tarefas já entregues: cada `Merge pull request #N from dono/branch` na base. Aproveita a avaliação que já existe em `evaluations.jsonl` e só avalia a tarefa que não tem linha. Rodado de novo, pula o que já está gravado pelo merge; só repete a consulta do epic que falhou.

### Como o tamanho é medido
Pelo git, sem rede: o diff do merge contra o primeiro pai; sem merge, o da ponta da branch contra o ponto em que saiu da base. A classe vem do caminho: pasta `evidencia`, `evidencias` ou `evidencia-<n>` fica de fora; pasta `test`, `tests`, `__tests__` é teste; `.md`, `.mdx`, `.txt`, `.rst`, `.adoc` é texto; nome `test_*`, `teste-*`, `*.test.*`, `*.spec.*`, `*_test.*` é teste; o resto é código. Binário conta como arquivo, sem linhas.

### O recorte por branch (conferido no plano)
Conferido numa tarefa da fila já entregue (a da issue #113, corpo da PR com caminho literal): a conversa tem eventos antes de a branch existir (o planejamento no worktree) e depois, e o `evaluate --branch` conta os dois. O planejamento **entra**. **Ficam de fora** a coordenação da fila (a conversa que abriu as tarefas; mede-se com `--onda`) e o planejamento feito em conversa que passou por outra branch de entrega. O comando diz isso no fim de cada rodada.

### Documentação
`skills/evaluate/SKILL.md` (uma frase no passo 3), `docs/architecture.md` (o arquivo local e o contrato do assunto do merge e da pasta de evidência) e `README.md` (limites).

## Decisões e desvios

### Desvios
- A issue pede "datas"; a linha traz as do git (primeiro e último commit, merge) e a hora da avaliação, não o início e o fim da conversa: o registro do `evaluate` não guarda essas duas.
- Merge por squash ou avanço direto não é reconhecido como entrega: o tamanho fica não medido (ou o da branch, se ela foi avaliada antes de entrar na base). Não há no git como ligar o squash à branch sem rede.

### Decisões tomadas
- Arquivo novo `tools/historico.py`: o `evaluate.py` roda inteiro ao ser importado, então a conta não pode morar nele. `grava_registro` e a normalização do projeto passaram a morar no arquivo novo, e `evaluate.py` e `avalia_terminadas.py` as importam.
- Merge de uma base na outra (a `main` de volta na `develop`) não é tarefa. Apareceu no preenchimento real.
- Dois merges da mesma branch somam na mesma linha.
- O epic é a única consulta à rede (`gh api graphql`), só com número de issue no nome da branch e remoto `origin`. O preenchimento não roda o `registro.py`.
- Histórico só para recorte de branch inteiro: `--ate`, `--dia`, `--sessao`, `--onda` e mais de um projeto não gravam.

### Revisão local (`code-review`, nível medium, em subagente Sonnet)
| Nº | Achado | Decisão | O que foi feito |
|---|---|---|---|
| 1.1 | nova rodada reavaliava a tarefa já gravada pelo merge quando só o epic faltava | aceito | com a linha do merge, só a consulta do epic se repete |
| 1.2 | reavaliar sem achar o diff, a transcrição ou o epic trocava por vazio o que a tarefa já tinha medido | aceito | o grupo já medido continua como estava, com teste |
| 1.3 | falha ao gravar o histórico derrubava o evaluate depois de a avaliação já estar salva | aceito | a falha vira uma linha de aviso |
| 1.4 | avaliação sem custo ficava com campos vazios sem entrar em não medido | aceito | consumo é não medido quando não há custo |
| 1.5 | cabeçalho do evaluate dizia que a saída não muda sem o registro | aceito | a frase diz que só a linha do registro não sai |
| 1.6 | texto com nome de teste (`docs/test-plano.md`) contava como teste | aceito | texto fora de pasta de teste é texto, com teste |

## Acompanhamento
- Fora do escopo, como a issue diz: calcular estimativa e comparar previsto com realizado.
- Versão do plugin: é da liberação. Até lá a cópia instalada não grava o histórico.

## O que sustenta isso

- Escopo do diff: `tools/historico.py` (novo), `tools/evaluate.py`, `tools/avalia_terminadas.py`, `tools/tests/test_historico.py` (novo, 20 testes), três documentos.
- `python -m unittest test_evaluate test_registro test_avalia_terminadas test_historico`, em `tools/tests`: 252 testes, 179 s, OK.
- `python -m ruff check .`: `All checks passed!`. `python tools/verifica.py`: `ok: gateflow 0.12.0, 12 componentes`.
- Preenchimento real neste repositório (`python tools/historico.py`): `Entregues na base: 59 | gravadas agora: 59 | já no histórico: 0 | sem consumo: 0 | sem tamanho: 0`; na segunda rodada, `gravadas agora: 0 | já no histórico: 59`, e o arquivo seguiu com 59 linhas. 37 tarefas com epic; 5 com zero arquivos, que são PRs só de evidência.
- Conferência contra o git, na tarefa da issue #113 (merge da PR #119): `git diff --numstat <merge>^1 <merge>` dá `126 0 docs/evidencias/113/RESUMO.md`, `4 2 skills/implement-issue/SKILL.md`, `3 2 tools/sinais.py`; a linha do histórico diz código +3 −2, texto +4 −2, teste 0, 2 arquivos, 1 de evidência fora. Bate.
- Critérios de aceite e os testes: `--salva` grava os campos (`NoSalva`); preenche sem duplicar (`test_rodar_de_novo_nao_duplica` e a rodada real); evidência não conta (`test_separa_codigo_teste_e_texto_e_deixa_a_evidencia_de_fora`); transcrição ou diff ausente fica não medido (`test_sem_transcricao_...`, `test_branch_ja_na_base_...`).
- **Não rodado:** a suíte inteira (passa de 40 minutos; rodaram os arquivos tocados e os que dependem do `evaluate`); `claude plugin validate .` (nenhum manifesto mudou); o preenchimento em repositório com squash (só em teste). Não há teste próprio para "só o epic se repete, sem reavaliar" (achado 1.1); o teste do epic tentado de novo segue passando. O preenchimento real gravou, na máquina, avaliações de tarefas que ainda não tinham linha em `evaluations.jsonl`, entre elas uma da branch `main` (antes de a regra das bases existir).

## Para colar (apêndice)

```markdown
Closes #121

## Decisões e desvios

### Desvios
- A issue pede "datas": a linha traz as do git (primeiro e último commit, merge) e a hora da avaliação, não o início e o fim da conversa, que o registro do `evaluate` não guarda.
- Merge por squash ou avanço direto não é reconhecido como entrega: o tamanho fica não medido.

### Decisões tomadas
- Arquivo novo `tools/historico.py`, porque o `evaluate.py` roda inteiro ao ser importado.
- Merge de uma base na outra (a `main` de volta na `develop`) não é tarefa.
- O epic é a única consulta à rede, só com número de issue na branch e remoto `origin`.
- Histórico só para recorte de branch inteiro, de um projeto e sem `--ate`.
- Revisão local: 6 achados, todos aceitos e corrigidos (tabela na evidência).

## O que muda
- `evaluate.py --salva` de branch grava a linha da tarefa em `~/.gateflow/historico.jsonl`: linhas de código, teste e texto (evidência fora), arquivos, tempo ativo, espera do dev, custo, modelos, versão do plugin, datas, PRs e epic.
- `python tools/historico.py` preenche com as tarefas já entregues, pelo merge da PR na base, sem duplicar ao rodar de novo.
- Dado ausente fica `null` e entra em `nao_medido`; nunca zero.
- O relatório diz o que fica fora do recorte por branch: a coordenação da fila e o planejamento feito em conversa de outra branch.

## Como foi testado
- `python -m unittest test_evaluate test_registro test_avalia_terminadas test_historico` em `tools/tests`: 252 testes, 179 s, OK.
- `ruff check .` e `python tools/verifica.py` sem erro.
- Preenchimento neste repositório: 59 tarefas gravadas, nenhuma sem tamanho ou consumo; segunda rodada gravou 0. A tarefa da issue #113 bate com `git diff --numstat` do merge.
- Não rodada a suíte inteira (mais de 40 minutos).

## Acompanhamento
- Calcular estimativa e comparar previsto com realizado: fora do escopo, pela issue.

## Pendências
- [ ] ação do dev · dev · rodar `python tools/historico.py` na pasta de cada outro projeto para preencher o histórico dele, enquanto há transcrições

## Evidência
```
