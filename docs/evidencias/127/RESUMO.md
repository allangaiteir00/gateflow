# Evidência da issue #127 · fila: andamento como lista de tarefas do app

- Issue: #127, "Fila: andamento como lista de etapas do app, igual ao start"
- Branch: `feat/127-lista-do-app-na-fila`, saída da `develop`
- Commits: `3930520` (bloco `lista:` e volta por etapa), `3edb9bd` (documentação e gasto medido), `6ec19ad` (teste do relatório da parada), `2ae308d` (achados da revisão local)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

1. **Abrir a PR ou pedir mudança.** O ponto a pesar é o custo: para a lista avançar sozinha, o chat da fila passa a acordar também quando só a etapa de uma tarefa muda (antes, só quando o estado mudava). No ensaio, a conversa da fila foi de US$ 0,18 para US$ 0,38 com três trocas de etapa por tarefa, cerca de US$ 0,03 por volta. Recomendo abrir: o gasto é pequeno perto do de uma tarefa (dólares) e tem limite (uma volta a cada 2 minutos, no máximo). Se preferir não pagar por isso, a alternativa é a lista só avançar na troca de estado, que não custa nada a mais e deixa a etapa atrasada.

Sem lição proposta nesta tarefa.

## O que foi feito

### A saída do programa da fila ganhou o bloco `lista:`

Toda saída do `tools/gerente.py` traz agora, logo antes do resumo, um bloco com uma linha por tarefa da fila, já no formato que a lista de tarefas do app aceita (exemplo):

```
lista:
  [x] #2 exportar pedidos em planilha
  [~] #3 filtro por período na lista · 🔵 Coding · rodar os testes
  [!] ⏸ #4 relatório mensal · com você: qual formato?
  [ ] #5 tela de configuração · esperando: depende da #4
resumo: faltam 3 de 4 · 1 concluída(s)
```

`[x]` é a entregue; `[~]` é a que roda, com o estado e a etapa que ela gravou no plano; `[!]` é a que espera o dev, sempre com `⏸` e "com você:" seguido do motivo (a parada, a tarefa fechada sem entrega, a que não abriu); `[ ]` é a que ainda espera outra. Conferências rodando e pendências abertas saem em uma linha cada. Quem monta a lista é o programa, sem modelo: o chat só copia.

### O chat da fila copia o bloco para a lista do app

O comando da fila (`commands/fila.md`) ganhou um item: havendo ferramenta de lista de tarefas, a cada saída o chat deixa a lista igual ao bloco, com `[x]` como concluído, `[~]` como em andamento e `[!]` e `[ ]` como pendentes. Com a lista em dia, o resumo em texto deixa de ser repetido, salvo o dev perguntar como está. Sem a ferramenta (o terminal sem conversa interativa), nada muda: o resumo em texto continua.

A ferramenta do app só tem três situações (pendente, em andamento, concluída). Por isso a parada que espera o dev aparece como pendente com `⏸` e o motivo no texto, e a que roda é a única que gira.

### A lista avança sozinha

Antes, o acompanhamento só acordava o chat quando o estado de uma tarefa mudava. Agora acorda também quando só a etapa muda, desde que o acompanhamento já tenha 2 minutos: no máximo uma volta dessas a cada 2 minutos. A saída traz a linha `#n · etapa: <texto>`. A primeira etapa que aparece, e a que sai do vazio, não contam como troca.

### Documentação

O `README.md` descreve a lista, o limite de 2 minutos e o gasto medido. O `docs/architecture.md` traz o contrato novo da saída do programa.

## Decisões e desvios

### Desvios

- **Custo de coordenação.** A issue pede que a lista avance sozinha e que o gasto seja medido. Para avançar sozinha, a troca só de etapa passa a acordar o chat, o que não acontecia: é gasto novo, medido abaixo e limitado a uma volta a cada 2 minutos.
- **A lista do app real não foi vista.** O `claude -p`, que é como o ensaio roda, não tem a ferramenta de lista. O ensaio usou uma ferramenta de mesmo nome e formato, de ensaio, e conferiu o que o chat gravou nela. Ver a lista no app fica como pendência do dev.

### Decisões tomadas

- **Uma linha por tarefa, com a etapa no texto**, e não uma linha por etapa de cada tarefa: a issue pede "as tarefas e a etapa de cada uma que está rodando", e a lista por etapa multiplicaria itens e voltas do chat.
- **O programa monta a lista e o chat só copia**: o que a máquina pode conferir fica no programa, com teste.
- **Parada = pendente com `⏸` e "com você:"**, porque a ferramenta não tem uma quarta situação.

Revisão local (`code-review` em subagente, veredito sem bloqueio, cinco sugestões):

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | Etapa vazia que depois ganha texto contava como troca e acordava o chat | aceito | condição corrigida e teste novo |
| 1.2 | O prazo de 120 s conta do início do acompanhamento, não da última volta | descartado | cada volta por etapa já fica 120 s ou mais depois da anterior; o limite informado vale |
| 1.3 | O item novo do comando contradizia o item do resumo | aceito | os dois foram fundidos: sem a lista do app, o resumo; com ela, não |
| 1.4 | Tarefa pronta que falhou ao abrir sumia da lista | aceito | linha de pendente com `⏸` e o motivo, com teste |
| 1.5 | Plano com etapa e sem estado não acorda o chat | descartado | o cabeçalho do plano sempre traz o estado e o comportamento já era esse; só o rótulo passou a "sem estado", como no quadro |

### Acompanhamento

- A PR #125 (resultado de cada etapa na parada da fila, issue #109) está aberta e mexe nos mesmos arquivos. Não é dependência; a que entrar depois pode ter conflito a resolver.

## O que sustenta isso

- **Testes do programa da fila** (`tools/tests/test_gerente.py`, o arquivo que o diff toca): 86 testes, 85 passaram e 1 foi pulado, em 322 s, com `python -m unittest test_gerente`, já com as correções da revisão.
- **Testes novos**: troca só de etapa acorda depois de 120 s e a lista traz a etapa nova; primeira etapa não acorda; etapa que sai do vazio não acorda; bloco `lista:` em quatro situações (rodando, com o dev, fila concluída, tarefa que não abriu). Os dois testes de etapa foram conferidos por mutação: com o prazo zerado, com a troca desligada ou com a condição antiga, falham.
- **Lint**: `python -m ruff check .` sem achado. **`python tools/verifica.py`**: ok. **`claude plugin validate .`**: passou, com avisos que já existiam.
- **Ensaio de custo** (arquivos em `ensaio/`): conversa da fila em `claude -p`, Sonnet com esforço baixo, preço de API, uma rodada, duas tarefas, com um programa de ensaio que devolve saídas prontas.

| | Voltas do acompanhamento | Pedidos ao modelo | Custo da conversa |
|---|---|---|---|
| Antes (comando da `develop`, sem volta por etapa) | 4 | 13 | US$ 0,181 |
| Depois (comando novo, três trocas de etapa por tarefa) | 10 | 32 | US$ 0,375 |

  Seis voltas a mais custaram US$ 0,19: cerca de US$ 0,03 por volta. A chamada da lista em si responde por cerca de US$ 0,003 de cada volta; o resto é o chat acordar e reler a conversa. Nas 10 voltas o chat gravou a lista 11 vezes, sempre igual ao bloco, e a última ficou com as duas paradas como pendentes com `⏸`.

- **O que não foi rodado**: a suíte inteira (passa de 40 minutos; fica para o CI); a lista no app real; mais de uma rodada do ensaio (o custo é de uma amostra, serve de ordem de grandeza); fila longa, em que cada volta custa mais porque a conversa é maior.

## Para colar (apêndice)

```markdown
Closes #127

## Decisões e desvios

### Desvios

- **Custo de coordenação.** Para a lista avançar sozinha, o chat da fila passa a acordar também quando só a etapa de uma tarefa muda, no máximo uma vez a cada 2 minutos. No ensaio, cada volta custou cerca de US$ 0,03 e a conversa foi de US$ 0,18 para US$ 0,38 (Sonnet com esforço baixo, uma rodada, duas tarefas, três trocas de etapa cada).
- **A lista do app real não foi vista.** O `claude -p` do ensaio não tem a ferramenta; usou-se uma de ensaio, com o mesmo nome e formato.

### Decisões tomadas

- Uma linha por tarefa, com a etapa no texto, e não uma linha por etapa: é o que a issue pede e evita multiplicar itens e voltas.
- O programa monta a lista (bloco `lista:`) e o chat só copia.
- A parada sai como pendente, com `⏸` e "com você: <motivo>": a ferramenta só tem pendente, em andamento e concluída.
- Revisão local: três achados corrigidos (etapa que sai do vazio acordava o chat; o item novo do comando contradizia o do resumo; tarefa que não abriu sumia da lista) e dois mantidos (o prazo de 2 minutos conta do início do acompanhamento, e o limite continua valendo; plano com etapa e sem estado não acorda, como já era).

## O que muda

- `tools/gerente.py`: toda saída traz o bloco `lista:`, uma linha por tarefa (`[x]` entregue, `[~]` rodando com estado e etapa, `[!] ⏸` com o dev, `[ ]` esperando); o acompanhamento volta na troca só de etapa depois de 2 minutos, com a linha `#n · etapa:`.
- `commands/fila.md`: com ferramenta de lista de tarefas, o chat deixa a lista igual ao bloco a cada saída e não repete o resumo; sem ela, como antes.
- `README.md` e `docs/architecture.md`: a lista, o limite e o gasto medido.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `tools/tests/test_gerente.py`: 86 testes, 85 passaram e 1 foi pulado, em 322 s.
- Testes novos da volta por etapa e do bloco `lista:`, com os de etapa conferidos por mutação.
- `ruff`, `tools/verifica.py` e `claude plugin validate .` sem erro.
- Ensaio de custo: 4 voltas e US$ 0,181 antes; 10 voltas, 11 listas gravadas e US$ 0,375 depois.
- Não rodado: a suíte inteira (fica para o CI), a lista no app real e mais de uma rodada do ensaio.

## Acompanhamento

- A PR #125 (resultado de cada etapa na parada da fila) mexe nos mesmos arquivos: a que entrar depois pode ter conflito.

## Pendências

- [ ] conferência · dev · ver a lista de tarefas no app numa fila real: itens, a que gira e a parada com `⏸`

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
