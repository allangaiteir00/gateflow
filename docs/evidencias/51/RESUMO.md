# Issue #51 · Custo da coordenação no evaluate

- Branch: `feat/51-custo-coordenacao` (de `origin/develop` em `182e47a`, sem commit novo na base no último fetch)
- Commits: `60a7a3e` (a entrega), `c6a52c8` (achados da revisão local)
- PR autorizada pelo dev em 30/11/2026, contra a `develop`

## Para você saber

1. **A contagem de despertares mudou depois do plano aprovado.** Duas correções:
   - o número citado na aprovação do plano estava errado ("21 sem abrir tarefa, US$ 4,25"). Pela regra
     daquele momento, eram 22 despertares automáticos (US$ 4,24), 21 sem abrir tarefa (US$ 3,85);
   - a revisão local mostrou que a mensagem que entra pela fila chega no meio de um turno e não acorda
     ninguém (283 de 283 nas transcrições locais). Sem contá-la como turno, são **21 automáticos
     (US$ 4,09), 20 sem abrir tarefa (US$ 3,70)**. Mantido assim na PR.
2. **O critério de conferir com a medição manual:** custo, fatia, pedidos, contexto médio e regravações
   conferem. A contagem de despertares não (21 contra 30), porque a regra manual classifica o turno pelo
   começo do texto e conta a fila.
3. **Não há ganho de custo nesta entrega:** mudar o comportamento da fila está fora do escopo da issue.

Lição para `docs/licoes.md`: nenhuma. O que surpreendeu ficou na descrição do próprio `evaluate.py`.

## Veredito da medição

Na onda do gateflow de 29/11/2026, até 16:05, o chat gerenciador custou **US$ 12,95 de US$ 82,10, ou 16%**.
A meta do epic #54 é até 5%: está cerca de três vezes acima. Sem o corte, 13% (US$ 24,46 de US$ 189,59).
Esta entrega mede o custo, não o reduz. Os valores são o custo estimado pelo `evaluate`, não cobrança.

## O que foi feito

**Recorte por onda.** `evaluate.py --onda <começo do id do gerenciador>` junta o gerenciador, as sessões
que ele abriu e as que elas abriram. A ligação vem do aviso do app, lido na transcrição inteira, e, sem o
aviso, da única conversa iniciada pelo app depois do pedido que o traz na primeira mensagem. Sessão aberta
que não se acha fica fora da conta, e o relatório diz quantas faltam. `--ate AAAA-MM-DDTHH:MM` corta
qualquer recorte num instante.

**Seção "Coordenação da onda"** no relatório:

- gerenciador, tarefas e onda: conversas, pedidos, contexto médio por pedido, custo e fatia. O gerenciador
  conta a partir do turno da primeira sessão que abre; o que veio antes aparece à parte;
- turnos do gerenciador por origem (dev, recado de sessão, aviso do app, evento de CI, tarefa em segundo
  plano, outro), com pedidos, custo e quantos abriram ou não abriram tarefa;
- despertares automáticos (turno sem mensagem do dev), quantos não abriram tarefa e o custo;
- regravações de cache (pedido do gerenciador com mais de 100k escritos) e o custo.

Com `--salva`, o registro é do tipo `onda`, com o campo `coordenacao`. Os registros antigos não mudam. A
skill `evaluate` passou a aceitar os dois argumentos, e `docs/architecture.md` registra o que o script lê
das transcrições.

## Conferência com a medição manual

Onda do gateflow, corte em 29/11/2026 16:05 (hora local), sem `--salva`, com o código de `c6a52c8`.

| medida | `evaluate` | manual |
|---|---|---|
| custo do gerenciador | US$ 12,95 | US$ 12,95 |
| custo das 14 tarefas | US$ 69,15 | US$ 69,15 |
| fatia do gerenciador | 16% | 16% |
| pedidos do gerenciador | 152 | 152 |
| contexto médio do gerenciador | 526k | 526k |
| regravações de cache | 1 (US$ 2,37) | 1 (US$ 2,37) |
| antes da primeira abertura | US$ 3,32 | US$ 3,32 |
| despertares automáticos | 21 (US$ 4,09) | 30 (US$ 9,83) |
| sem abrir tarefa | 20 (US$ 3,70) | 25 (US$ 4,86) |

Turnos por origem no mesmo corte:

| origem | turnos | pedidos | US$ | abriram tarefa | não abriram |
|---|---|---|---|---|---|
| mensagem do dev | 16 | 91 | 8,86 | 6 | 10 |
| recado de sessão | 16 | 53 | 3,53 | 1 | 15 |
| aviso do app | 5 | 8 | 0,57 | 0 | 5 |

Sem o corte (30/11; as transcrições ainda podem crescer): gerenciador 428 pedidos, 290k, US$ 24,46; 22
tarefas, US$ 165,13; 52 despertares automáticos (US$ 7,40), 48 sem abrir tarefa (US$ 6,06); 3 regravações
(US$ 3,28).

## Desvios

- **Origem do turno pelo campo do app**, e não pelo começo do texto como na medição manual: quando o dev
  responde, o app gruda um aviso antes da fala, e 8 falas viravam "aviso do app". Escolha sua no plano.
- **Mensagem da fila não abre turno** (achado da revisão). No corte, sai um turno de evento de CI que
  chegou no meio de um turno do dev; os 3 pedidos dele passam para esse turno.
- **Ligação pela primeira mensagem**, fora do plano: sem o corte, uma sessão (US$ 4,00) tinha transcrição e
  nunca teve o aviso do app. Não muda a conferência no corte.
- **`--ate`** não está na issue; é o que permite conferir "no mesmo corte". Vale para qualquer recorte.
- **Regras de contagem:** o turno da primeira abertura conta inteiro; proposta de sessão conta como "abriu
  tarefa", como na manual; regravação só conta no gerenciador, depois da primeira abertura.
- **Limite conhecido:** não há nenhuma chamada de `hand_off_to_session` nas transcrições locais para saber
  o formato do resultado. Sem o aviso do app, uma sessão aberta assim fica sem ligação e, se o resultado
  não tiver o formato do `start_session`, nem entra na contagem das que faltam.
- **Mantido:** o título de uma conversa no relatório pode ser posterior ao `--ate`; é rótulo, não medida,
  e o `--dia` já se comporta assim.
- **Fora de escopo:** o comportamento da fila. Sessão na nuvem e proposta aceita sem aviso não se acham.
- **Não reconferido:** a outra onda da referência (27%), porque os gerenciadores dela estão nas exclusões
  do `evaluate`.

## O que sustenta isso

Escopo do diff contra a `develop`: `tools/evaluate.py`, `tools/tests/test_evaluate.py`,
`skills/evaluate/SKILL.md` e `docs/architecture.md` (527 linhas a mais, 16 a menos).

Gate sobre o conteúdo de `c6a52c8`:

- `python -m unittest discover -s tools/tests`: 368 testes, todos passando, 475 s;
- as 5 classes de teste da onda, à parte: 22 testes, 8,6 s, com transcrições inventadas;
- 19 regras quebradas uma de cada vez numa cópia de `tools/`: cada uma derrubou pelo menos um teste;
- `ruff check .` (0.15.4) e, nos dois arquivos Python alterados, com alvo `py311`: sem apontamento;
- `biome lint --error-on-warnings` (2.6.9): sem apontamento;
- `python tools/verifica.py`: ok, 11 componentes;
- `claude plugin validate` (2.1.330): passa no worktree com aviso; `--strict` sobre o repositório sem o
  `CLAUDE.md`, como no CI: passa;
- `node --check` dos dois arquivos do `ux-check`: ok;
- `checks.py seguranca --base origin/develop`: não pede; o passo de segurança foi dispensado.

**Revisão local** (um agente revisor, uma rodada): 8 achados. Corrigidos com teste: filha procurada a
partir do horário do pedido; mensagem da fila; gerenciador bifurcado perdendo o histórico para a filha;
recusa que chega depois do corte contando como abertura; `restart_session` contando como abertura.
Corrigida a mensagem de erro que não citava `--onda`. Um virou o limite do `hand_off_to_session` e um foi
descartado (o do título). Não houve segunda revisão.

**Não rodado:**

- ruff 0.17.6, a versão do CI: não está instalado aqui;
- Python 3.11, o do CI: a suíte rodou no 3.14.3;
- teste do `ux-check` com navegador e `ui-tester`: a mudança não tem front;
- evals: não foram rodados; no guia, eles entram na liberação;
- `--salva` nas transcrições reais (só nos testes) e a skill `evaluate` de ponta a ponta (o script foi
  chamado direto);
- cobertura do diff: não medida.

## Para colar (apêndice)

```markdown
Closes #51

## O que muda

O `evaluate` separa o custo do chat gerenciador do custo das tarefas:

- `--onda <começo do id do gerenciador>` junta o gerenciador e as sessões que ele abriu; `--ate` corta o
  recorte num instante;
- seção "Coordenação da onda": custo e fatia do gerenciador, contexto médio por pedido, turnos por origem,
  despertares automáticos, quantos não abriram tarefa e regravações de cache.

Na onda de 29/11/2026, até 16:05, o gerenciador custou US$ 12,95 de US$ 82,10 (16%; a meta do epic #54 é
5%).

## Como foi testado

- 368 testes das ferramentas, com os da onda em transcrições inventadas; 19 regras quebradas de propósito,
  todas pegas;
- conferido com a medição manual no mesmo corte: custo, fatia, pedidos, contexto médio e regravações
  iguais. Despertares: 21 automáticos contra 30 da manual, que classifica o turno pelo começo do texto e
  conta a mensagem da fila;
- ruff 0.15.4, biome, `verifica.py` e `plugin validate` (o ruff 0.17.6 e o Python 3.11 ficam para o CI).

## O que ficou de fora

- Mudar o comportamento da fila.
- Sessão na nuvem e proposta aceita sem aviso não se acham: o relatório diz quantas faltam.
- Sessão aberta por `hand_off_to_session` sem o aviso do app fica sem ligação (sem exemplo local para
  conferir o formato).

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Pendências

- [ ] conferência · agente · conferir a ligação de uma sessão aberta por `hand_off_to_session` quando houver uma nas transcrições · depois de #51

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
