# Evidência da issue #4: de onde vêm o gasto e o tempo

- **Branch:** `feat/4-origem-do-gasto`, base `develop` (com a #6 e a #19)
- **Commits:** `5278aec` (entrega), `4dcb074` (traz a `develop`, sem conflito), `c315a4c` (testes que faltavam) e `a34bd82` (ajustes da revisão local)
- **Arquivos:** `tools/evaluate.py`, `tools/context.py`, `tools/tests/test_evaluate.py`, `tools/tests/test_context.py`, `skills/evaluate/SKILL.md`, `docs/architecture.md`
- **Estado:** PR liberada pelo dev em 29/11/2026.

## Como a PR foi aberta

O dev liberou a PR sem pedir mudança. Ficam assim:

1. **Entrega feita na própria branch do worktree passa a somar também em outra tarefa.** Agora `claude/<pasta>` conta como a base, para o planejamento entrar na tarefa. Se numa mesma conversa você entregar a tarefa A direto nessa branch e depois trabalhar em `feat/b`, o gasto de A aparece nas duas avaliações. Mantive, porque é consequência da regra e distinguir os dois casos pediria consultar o remoto.
2. **Um número não bate com a medição manual:** `Bash` e `Read` somam 85% da saída de ferramentas no projeto inteiro (70% só na conversa principal), contra 80%. Somando conversa por conversa, o que repete o histórico da bifurcação, dá 80% a 81%. Pode ser essa a diferença, mas não sei como a medição manual contou.
3. **Exclusões em `~/.gateflow/exclusoes.json`:** o histórico copiado conta uma vez só, então, excluída apenas a conversa original, a bifurcação passa a levá-lo. Quem quer tirar aquele trabalho exclui as duas; quem excluía só para evitar a soma em dobro não precisa mais.

## O que foi feito

### O que o relatório mostra agora
As três tabelas de antes continuam iguais, para comparar com relatórios antigos. Depois delas entraram:

| Seção | Conteúdo |
|---|---|
| Custo por agente | conversa principal e cada tipo de subagente: execuções, tokens, US$ e % |
| Custo por tipo de token | entrada, saída, cache escrito e cache lido, em US$ e % |
| Contexto | por conversa: inicial, máximo e compactações (antes e depois, automática ou manual) |
| Maiores saídas de ferramenta | as cinco ferramentas que mais devolveram texto, mais a soma das demais |
| Tempo | por conversa: corrido, ativo e esperando o dev; e ativo e espera por estado do título |

Trecho da saída do script sobre a transcrição de exemplo dos testes (dados inventados):

```text
### Custo por agente
| agente | execuções | entrada | saída | cache escrito | cache lido | US$ | % do US$ |
| principal | 1 | 1k | 4k | 110k | 281k | 0.68 | 87% |
| gateflow:multi-angle-reviewer | 1 | 10k | 3k | 0 | 0 | 0.10 | 13% |

### Contexto (conversa principal)
| conversa | inicial | máximo | compactações |
| aaaa1111 | 71k | 200k | 1: 190k → 30k (auto) |

### Tempo (min)
| conversa | corrido | ativo | esperando o dev |
| **Total** | 27 | 10 | 17 |
```

O registro em `~/.gateflow/evaluations.jsonl` ganhou os mesmos dados: `corrido_min`, `por_agente`, `usd_por_tipo`, `por_conversa`, `saida_ferramentas` e `espera_dev_min` no total e por estado. Passou a `formato: 2`, e a skill `evaluate` manda reavaliar antes de comparar com linha de outro formato.

### Como cada medida é contada
- **Espera pelo dev:** da última atividade do agente (também de subagente) até a mensagem digitada pelo dev, mais o tempo com pergunta ou plano aberto na tela. Aviso automático, recado de outra sessão e resumo de compactação não contam.
- **Tempo ativo:** sem mudança (intervalos de menos de 5 min da conversa principal).
- **Contexto inicial:** o primeiro pedido da conversa, mesmo fora do recorte, pela mesma função do `context.py`, que ganhou um `if __name__ == "__main__":` para poder ser importado.
- **Saída de ferramenta:** caracteres de texto por nome de ferramenta, cada resultado uma vez; imagens contadas à parte.

### Pendências resolvidas junto, a pedido do dev
- **Planejamento na branch do worktree** (`claude/<pasta>` ou `worktree-<pasta>`) agora conta na tarefa, a não ser que a conversa tenha passado por outra branch de entrega.
- **Somar projetos:** `--projeto` repetido soma as pastas, inclusive uma já removida.
- **Preço por modelo:** Opus, Sonnet e Fable antigos saíam pelo preço do atual. Valores conferidos na [tabela oficial](https://platform.claude.com/docs/en/about-claude/pricing) em 29/11/2026. Versão que não está na tabela aparece como "sem preço".
- **Conversa bifurcada:** o histórico copiado contava duas vezes. No projeto de referência, sem exclusões, os dois dias somavam US$ 173,03; contando uma vez são US$ 136,09, o mesmo valor de uma soma feita à parte.
- **Arquitetura:** o `evaluations.jsonl` entrou na lista do que fica fora do repositório.

## Conferência dos números

**1. Medição escrita à parte**, sem usar código do `evaluate.py`, sobre 16 conversas do projeto de referência, uma a uma: **nenhuma diferença** em tokens por tipo, custo por agente e por tipo, contexto inicial e máximo, compactações, saída por ferramenta e tempo corrido, ativo e de espera. Foi escrita pelo mesmo autor e usa as mesmas definições: confirma o cálculo, não a escolha da definição.

**2. Contadores do próprio Claude Code**, nas 8 conversas em que eles estão completos. A transcrição fica assim em relação a eles:

| Saída | Cache escrito | Cache lido | US$ |
|---|---|---|---|
| 98,0% | 101,3% | 91,4% | 95,9% |

O relatório subestima o custo em cerca de 4%: há requisições que a transcrição não grava. O relatório diz isso.

**3. Medição manual anterior.**

| Medida | Manual | Script |
|---|---|---|
| Contexto inicial | 73k a 77k | 72,5k a 77,7k |
| Principal no custo | 79% | 76,5% a 78,0% nas 7 ou 8 primeiras tarefas; 86% no projeto inteiro |
| Cache lido / escrito / saída | 40 / 31 / 29 | 39 / 31 / 30 a 41 / 30 / 29 nas 7 ou 8 primeiras tarefas; 48 / 30 / 22 no projeto inteiro |
| `Bash` e `Read` | 80% | 85% no projeto inteiro; 80% a 81% somando conversa por conversa, com a bifurcação repetida |

O recorte das primeiras tarefas, sem a conversa longa, é uma reconstrução: procurei o que reproduz a medição, e não sei quais conversas ela usou.

**4. Contra o script anterior** (como a issue pede em "Como testar"): em 42 branches reais, as tabelas antigas saem idênticas em 35. Com a regra da branch do worktree desligada, saem idênticas em 41, e na outra só muda a ordem de uma linha zerada: as diferenças de total vêm todas dessa regra.

## Desvios

**Em relação à issue**
- Entraram as pendências acima, o `formato: 2` e o teste do `context.py`.
- "Fontes de saída" são nomes de ferramenta, em caracteres, não em tokens.
- Espera de menos de 5 min entra no ativo e na espera. No total, ativo e espera somam as conversas e podem passar do corrido.
- Pedido de permissão não é gravado na transcrição e não conta como espera. Se o agente encerra o turno esperando um processo em segundo plano e você escreve nesse meio tempo, o intervalo conta como espera por você.

**Em relação ao plano aprovado:** o plano deixava as pendências de fora; o dev mandou incluir. A bifurcação em dobro apareceu na conferência dos números.

**Achados da revisão mantidos**
- O item 1 de "Como a PR foi aberta".
- Bifurcação de bifurcação: o total está certo, mas a divisão entre elas segue quem parou antes; se a do meio continuou depois de criada a seguinte, as duas podem trocar o trecho.

**Fora do escopo**
- O modo rápido e o multiplicador por região têm preço próprio na tabela oficial e não são aplicados.
- Não há avaliação de um projeto inteiro: o recorte continua sendo branch, dia ou conversa.
- O README ainda cita só o `evaluations.md`.
- Versão do plugin em instalação sem número no caminho (pendência da #3, mexe em `start.md` ou no `preflight.py`).

## O que sustenta isso

**Gate.** Escopo tirado do diff: dois scripts, os testes deles, um texto de skill e uma linha de documento.

| Verificação | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 168 testes, 168 passaram, 88 s (Python 3.14, Windows) |
| `ruff check .` | sem apontamentos (ruff 0.15.4; o CI fixa a 0.17.6) |
| `python tools/verifica.py` | ok, 0.8.0, 12 componentes |
| Regra quebrada de propósito | 15 regras novas quebradas uma por vez; um teste falhou em todas. Três delas só passaram a ser pegas depois de testes reforçados |

**Revisão local.** `gateflow:issue-auditor` antes do plano e `gateflow:multi-angle-reviewer` em três ângulos (linha a linha, comportamento alterado, simplificação) sobre `c315a4c`.
- Dois erros impeditivos, corrigidos com teste: compactação de subagente entrava na da conversa; exclusões sobrepostas eram descontadas duas vezes.
- Corrigidos também, com teste: versão não listada herdando preço de outra; resposta sem identificador sumindo entre conversas; bifurcação de bifurcação; horário que não é texto derrubando a avaliação; mensagem só com imagem; `--projeto` repetido com `--dia` criando outro registro.
- Aplicadas as simplificações.
- Dois revisores tiveram comando barrado pelo classificador de permissão do app. Um tentou rodar com `--salva` e refez sem a opção. O outro não rodou a comparação do script antigo com o novo sobre transcrições inventadas: os achados dele, menos o de preço, saíram de leitura do código.

**O que não rodou**
- **Segunda revisão sobre `a34bd82`:** os ajustes passaram pelos testes, pela quebra proposital e pelas conferências em conversas reais.
- **`claude plugin validate .`:** o comando não está no PATH desta máquina.
- **Biome e `ux-check`:** nenhum JavaScript mudou.
- **Python 3.11 e Linux:** só no CI da PR.
- **`ui-tester` e `ux-designer`:** não há front.
- **Skill `evaluate` com o texto novo:** não foi executada pelo plugin instalado, que só muda na liberação.

**Guias:** o de testes, que faltava no plano, entrou com a #6 e foi seguido.

## Para colar (apêndice)

```markdown
Closes #4

## O que muda
- A avaliação mostra custo por agente e por tipo de token, contexto inicial, máximo e compactações, as cinco maiores saídas de ferramenta e tempo corrido, ativo e esperando o dev (também por estado do título). As tabelas de antes não mudam.
- O registro JSON ganha esses dados e passa a `formato: 2`.
- O planejamento feito na branch do worktree conta na tarefa.
- `--projeto` repetido soma projetos.
- O histórico copiado por uma bifurcação conta uma vez.
- Cada modelo paga o próprio preço; versão fora da tabela fica sem preço.
- `context.py` pode ser importado sem executar; a arquitetura cita o `evaluations.jsonl`.

## Como foi testado
- `python -m unittest discover -s tools/tests`: 168 testes (Python 3.14, Windows); `ruff check .` e `python tools/verifica.py`.
- Medição escrita à parte sobre 16 conversas reais: nenhuma diferença.
- Contadores do Claude Code em 8 conversas: o relatório fica em 95,9% do custo deles.
- Script anterior em 42 branches: tabelas antigas idênticas em 35; as diferenças de total vêm da regra da branch do worktree.
- Revisão local em três ângulos; os ajustes dela não passaram por segunda revisão.

## O que ficou de fora
- Entrega feita na própria branch do worktree também soma em outra tarefa da mesma conversa.
- `Bash` e `Read` medem 85% da saída de ferramentas, contra 80% na medição manual.
- Preço de modo rápido e por região.
- Avaliação de um projeto inteiro.
- README cita só o `evaluations.md`.
- Versão do plugin em instalação sem número no caminho.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência
```
