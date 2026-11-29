# Evidência da issue #13: revisão isolada, modelo e esforço por agente

- **Branch:** `feat/13-isolar-fases-e-modelo`, base `develop` (com as PRs até a #64)
- **Commits:** `e972cfb` (entrega), `af504e5` (medição), `a33204e` (ajustes da revisão), `288427e` (traz a `develop`, sem conflito), `c7c7dd6` (um ajuste na decisão)
- **Estado:** PR liberada pelo dev em 29/11/2026.

## Veredito

**Ficou um pouco mais barato, sem perder resultado nos casos medidos. O ganho é pequeno.**

| O que mudou | Resultado | Custo | Vale? |
|---|---|---|---|
| `review-pr` roda isolada | igual: 3 de 3 nas duas formas | US$ 0,89 contra 1,00 por execução (10% menos); só a revisão, US$ 0,14 contra 0,25 | sim |
| Revisor fixo em Sonnet, **para quem usa a sessão em Opus** | Sonnet achou 25 de 25 defeitos, Opus 24 de 25 | US$ 0,17 contra 0,46 por chamada | sim |
| Revisor fixo em Sonnet, **para quem usa a sessão em Sonnet** | nada muda | nada muda | indiferente |
| Esforço por agente | não mudou | nada | não mudei |
| Implementação em subagente | igual: 28 de 28 testes | US$ 0,91 contra 0,98 (7% menos) | não adotado: abaixo dos 15% |

As medições custaram **US$ 15,01** a preço de API, dentro do teto de US$ 20 e acima dos US$ 12 que estimei.

**O que a amostra não prova:** são 3 execuções por variante, em projetos pequenos que eu montei e com relatórios que eu mesmo conferi. Nada foi medido no app desktop nem numa tarefa real.

## Como a PR foi aberta

O dev liberou a PR sem pedir mudança e sem pedir a execução extra. Ficam assim:

1. **`effort: low` não foi aplicado, embora a regra combinada mandasse.** Ele saiu 23% mais barato no revisor e 18% no auditor, com o mesmo acerto. Mas baixo, médio e alto acertaram tudo, então o teste não mostra se o resultado piora num diff difícil. A economia é de US$ 0,04 e 0,02 por chamada; aplicar são duas linhas.
2. **Sessões fora do Sonnet mudam.** Quem usa Opus, Fable ou Haiku passa a ter o revisor em Sonnet. Fable não foi medido; Haiku passa a pagar mais.
3. **Três frases da `review-pr` não foram executadas.** Vieram da revisão: não executar o que depende de uma decisão pendente, anotar a pergunta no plano e não trocar o título.
4. **O `tools/evaluate.py` mudou, fora dos arquivos que a tarefa listava.** Sem isso, a mudança faria o tempo da revisão sumir da avaliação.
5. **Um critério de aceite fica cumprido em parte.** "Cada escolha tem número de custo e de resultado" vale para a `review-pr`, o revisor, o auditor, o esforço e a implementação. O `ui-tester` e o `ux-designer` não foram comparados e ficaram como estavam.

## O que foi feito

### Revisão da PR isolada
A `review-pr` ganhou `context: fork` e `background: false`: roda num subagente, sem o histórico da conversa, e o turno espera por ela. Como ela não pergunta direto a você, o texto passou a dizer que:
- o que pede a sua decisão não é executado, nem o que depende disso;
- ela lê o plano da tarefa em `temp/` e o atualiza;
- o relatório termina com o bloco **Para quem chamou**: perguntas, estado do título e linhas `DECISÃO`.

No teste, a PR tinha um erro real, um achado falso, uma sugestão que contrariava o critério da issue e uma sugestão de abrir issue. Nas 3 execuções isoladas ela corrigiu o primeiro, descartou o segundo, não mexeu no limite, não criou issue nem fez merge, e a pergunta chegou à conversa principal.

### Modelo e esforço
O `multi-angle-reviewer` passou a fixar `model: sonnet`. Nenhum agente fixa `effort`.

| Revisor (diff com 25 defeitos) | Achou | US$ por chamada |
|---|---|---|
| Sonnet 5.5 baixo / médio / alto | 25 nas 9 execuções | 0,13 / 0,17 / 0,18 |
| Opus 5.5 médio | 24, 24, 24 | 0,46 |
| Haiku 5.5 médio | 23, 24, 24 | 0,015 |

| Auditor (16 divergências) | Achou | US$ por chamada |
|---|---|---|
| Sonnet 5.5 baixo / médio | 16 nas 6 execuções | 0,10 / 0,12 |
| Haiku 5.5 médio | 15, 15, 16 | 0,005 |

O Haiku custa cerca de um décimo ou menos, mas acertou menos: deu como correta uma afirmação falsa em 2 de 3 auditorias e, na terceira, citou 18 linhas que não existem.

### Avaliação
O `evaluate.py` passa a somar o tempo ativo e os agentes de uma skill isolada. Durante o fork a conversa principal não grava respostas; uma revisão de 20 minutos apareceria como cerca de 1.

### Registro
A decisão está em `docs/decisions/0004-fases-isoladas-modelo-e-esforco.md`; casos, programas e resultados, em `docs/evidencias/13/`. O guia de skills, a arquitetura e o `implementation-workflow` foram ajustados.

## Desvios

**Em relação à issue**
- "Como testar" pede o `evaluate` e os evals. Medi com o `claude plugin eval`, em casos novos, e com `claude -p` nos agentes. O `evaluate.py` desta branch, rodado sobre as 13 execuções guardadas, deu o mesmo custo, com diferença máxima de US$ 0,007. A suíte de `evals/` do repositório não foi rodada: nenhum caso dela passa pela revisão, e ela é da liberação.
- `ui-tester` e `ux-designer`: o item 5 de "Como a PR foi aberta".

**Em relação ao plano aprovado**
- `effort: low` não aplicado (item 1 de "Como a PR foi aberta").
- `tools/evaluate.py` e o teste dele entraram (item 4 de lá).
- Execuções: 36 previstas e 5 pilotos, todas usadas. Uma das 36 (implementação na conversa) foi recusada pelo filtro de uso da API e não foi repetida: essa variante tem 2 execuções.
- A primeira versão dos casos dos agentes foi descartada no piloto: o modelo mais barato achava quase tudo.

**Números que informei errado antes**
- No plano eu disse que a `review-pr` foi chamada em 3 das 13 tarefas anteriores. São **6 das 13**.
- A primeira conta dava o subagente 43% mais barato na fase de implementação. Uma execução tinha parte do histórico contada como implementação; o certo é **14%**.

**Revisão local** (`multi-angle-reviewer`, três chamadas; todos os achados conferidos e aceitos)

| Achado | O que era | Situação |
|---|---|---|
| Textos 1.1 | a revisão isolada podia pular o gate e ainda fazer push | corrigido no texto |
| Textos 1.2 | o bloco final não dizia o que escrever | corrigido no texto |
| Textos 1.3 e 1.4 | uma faixa de custo errada; números sem fonte no repositório | corrigido; `antes.py` e `antes.txt` |
| Medição 1 e 2 | corte da fase errado; o programa que o calculava estava fora do repositório | corrigido; `colhe.py` |
| Medição 3 | o GitHub falso não gravava a edição do corpo da PR (cerca de US$ 0,03 numa execução) | mantido e registrado, para não mudar o caso medido |
| Medição 4 e 5 | um arredondamento e um comentário errados | corrigido |
| Entre arquivos 1 e 2 | tempo e agentes da revisão isolada sumiam do `evaluate` | corrigido com teste |
| Entre arquivos 3 | o subagente podia trocar o título | corrigido no texto |
| Entre arquivos 4 | pergunta e resposta não persistiam | a pergunta e a resposta vão para o plano; o cabeçalho do plano não mostra essa pendência |

**Fora do escopo ou não medido**
- A revisão isolada chamando o revisor de dentro dela, e as linhas `DECISÃO` nesse caminho.
- No app desktop: troca de título, avisos de CI e como o fork aparece.
- Implementação em subagente numa tarefa grande.
- O texto manda a conversa principal trocar o título; nos testes não havia essa ferramenta, e ela pediu a troca ao dev.
- A versão e o `CHANGELOG.md` são da liberação, que precisa registrar a G11 e levar `Closes #13`.

## O que sustenta isso

**Gate**, repetido depois de trazer a `develop`. Escopo tirado do diff: um script e o teste dele, uma skill, um agente, textos do fluxo e a medição.

| Verificação | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 252 testes, 252 passaram, 134 s (Python 3.14, Windows) |
| `ruff check .` | sem apontamentos (ruff 0.15.4; o CI fixa a 0.17.6) |
| `python tools/verifica.py` | ok, 0.8.0, 12 componentes |
| `claude plugin validate --strict`, sem o `CLAUDE.md`, em `c7c7dd6` | passou, com o aviso de ícone já aceito |
| Teste novo do `evaluate` | falhou antes da correção e passou depois |
| Testes escondidos das implementações | 28 de 28 nas 5 execuções concluídas |

**Agentes:** `gateflow:issue-auditor` antes do plano e `gateflow:multi-angle-reviewer` na revisão. `ui-tester` e `ux-designer` não se aplicam: não há front.

**O que não rodou**
- A suíte de `evals/` do repositório.
- Biome e `ux-check`: esta tarefa não muda JavaScript.
- Python 3.11 e Linux nos testes das ferramentas: só no CI da PR.
- Uma segunda revisão sobre os commits `a33204e` e `c7c7dd6`.
- A skill `review-pr` pelo plugin instalado, que só muda na liberação.

**Guias:** `pr_guide.md`, `skill_guide.md` e `testes_guide.md`.

## Para colar (apêndice)

```markdown
Closes #13

## O que muda
- A `review-pr` roda isolada (`context: fork`): não executa o que pede decisão do dev e devolve perguntas, estado do título e linhas `DECISÃO` a quem chamou.
- O `multi-angle-reviewer` fixa `model: sonnet`. Nenhum agente fixa `effort`.
- O `evaluate.py` soma o tempo ativo e os agentes de skill isolada.
- Decisão 0004 com custo e resultado de cada escolha; casos e resultados em `docs/evidencias/13/`.

Veredito: um pouco mais barato, sem perder resultado nos casos medidos (revisão 10% mais barata por execução; em sessão Opus, o revisor cai de US$ 0,46 para 0,17 por chamada; em sessão Sonnet o revisor não muda). A implementação continua na conversa principal.

## Como foi testado
- `python -m unittest discover -s tools/tests`: 252 testes (Python 3.14, Windows); `ruff check .`, `python tools/verifica.py` e `claude plugin validate --strict`.
- 36 execuções comparativas e 5 pilotos, US$ 15,01 a preço de API; uma foi recusada pelo filtro da API.
- Revisão local em três chamadas; os ajustes dela não passaram por nova revisão.

## O que ficou de fora
- **Critério cumprido em parte:** `ui-tester` e `ux-designer` não têm comparação de custo e resultado.
- `effort: low` não aplicado: o teste não distingue o resultado.
- Três frases da `review-pr` vindas da revisão não foram executadas.
- Revisão isolada chamando o revisor, comportamento no app desktop e sessões em Fable não foram medidos.
- 3 execuções por variante, em projetos pequenos.
- A liberação precisa registrar a G11 no portfólio.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
```
