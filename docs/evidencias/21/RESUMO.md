# Evidência da issue #21 · escolher o revisor e incluir segurança

- **Issue:** #21 (G19)
- **Branch:** `feat/21-revisor-e-seguranca`, sobre a `develop`
- **Estado:** PR para a `develop` aprovada pelo dev em 30/11 ("pode abrir")
- **Commits:**
  - `0be599b` feat: passo de segurança com gatilho objetivo antes da evidência
  - `2bb418b` docs: ADR 0007 com a primeira comparação (decisão depois substituída)
  - `a65a670` merge da `develop`
  - `4e8c128` fix: correções da primeira revisão local
  - `f210595` docs: segunda execução do `/security-review`
  - `a7664d6` docs: medição do `/code-review` sem o limite de achados
  - `096977a` feat: revisão local passa a ser o `/code-review` em subagente
  - `5dcfc39` docs: ADR 0007 com a troca e as sondas no fluxo
  - `edd4ae8` fix: correções da segunda revisão local
  - `b6300aa` fix: correções da segunda rodada, com a medição dela
  - `c0d8140` feat: segurança só onde falta e quando há contato externo
  - `32c3c71` fix: contato externo que o gatilho não via e ajustes da terceira revisão

## Decisões do dev

A PR foi liberada. As duas escolhas que estavam em aberto você já decidiu: a segurança só entra onde falta e quando há contato externo, e o `/simplify` fica fora.

## O que foi feito

### Revisor
A revisão local passa a ser o `/code-review` do Claude Code, chamado por um subagente em Sonnet com `medium --max-findings all`. O agente `multi-angle-reviewer` saiu do plugin. Os dois foram comparados nas mesmas entradas:

| Onde | Nosso revisor | `/code-review` |
|---|---|---|
| 2 diffs com 25 e 15 defeitos plantados, 2 execuções cada | todos; 1,24 milhão de tokens; US$ 1,73 | todos; 522 mil; US$ 0,44 |
| 2 mudanças reais deste repositório, defeitos importantes | 4 de 9; 2,58 milhões; US$ 2,55 | 9 de 9; 1,25 milhão; US$ 0,83 |
| Mesmas mudanças reais, achados que procedem | 9 | 15 |

Duas ressalvas:
- No limite padrão de 10 achados o `/code-review` perdeu 12 de 25 numa execução, sem avisar. Por isso o limite vai sempre escrito.
- Nas mudanças reais não há gabarito, quem corrigiu os relatos fui eu, e o `/code-review` demorou mais (101 e 144 s contra 65 e 92 s).

Junto com a troca:
- A conversa principal verifica cada achado, anota aceito ou descartado, e confere as convenções dos guias e o contrato da issue.
- Revisão que não rodou, trocada por uma local de mesmo nome ou fora do formato não conta como revisão.
- O `/gateflow:evaluate` conta a revisão nova e continua lendo os relatórios do revisor antigo.
- O preflight avisa quando há skill ou comando `code-review` local.

### Segurança
O `/security-review` não roda junto com a revisão local sobre o mesmo diff. Ficou assim:

| Projeto | O que revisa segurança |
|---|---|
| Sem revisão por IA no CI (é o caso deste repositório) | só a revisão local, com o `/code-review` |
| Revisão no CI que faz a de segurança | o CI |
| Revisão no CI sem a de segurança | o passo de segurança, abaixo |

O passo tem duas etapas:
1. `checks.py seguranca` aponta no diff os arquivos e as linhas sensíveis, agora também entrada de fora (rota, dado de requisição, webhook) e chamada de rede.
2. A conversa abre o que ele apontou. Com contato externo, ou na dúvida, roda o `/security-review`. Sem, dispensa e escreve na evidência cada item e o porquê. Sabendo de um contato externo que o comando não viu, roda do mesmo jeito.

Nas 32 PRs já mergeadas deste repositório, o comando apontaria algo em 14. Esse número é da primeira etapa; quantas seriam dispensadas na segunda não foi medido.

**Nesta tarefa o passo não se aplica:** o CI daqui não tem revisão por IA. Os `/security-review` que rodei antes foram da regra anterior.

### `/verify`
Fica fora: o modelo não consegue chamá-lo, e um passo que depende de você digitar o comando seria uma parada nova.

## Desvios

- **A issue pedia para comparar e decidir; a troca também foi aplicada**, por sua decisão depois dos números.
- **O braço sem limite entrou depois** de ver o resultado dos outros dois. A regra de decisão, fixada antes, não mudou; o ADR registra a ordem.
- **A comparação do revisor antigo só se repete a partir de um commit anterior à troca**, porque o agente saiu.
- **Quatro olhares ficam sem passo no fluxo:** reuso, simplificação, eficiência e altitude.
- **A regra de segurança mudou depois da medição**, a seu pedido. A primeira versão pedia a revisão só pelo comando.
- **Achados das revisões desta tarefa:** a primeira, com o revisor antigo, teve 14, todos corrigidos. A segunda, com o `/code-review`, teve 6: 5 corrigidos (um só em parte) e 1 descartado, o de que o limite de achados ficaria gravado na configuração do dev (pelo programa da CLI 2.1.330, só grava quando o dev digita). A terceira, também com o `/code-review`, teve 6, todos corrigidos em `32c3c71`: três eram rotas e chamadas que o gatilho novo não via.
- **A medição nas mudanças reais achou mais defeitos neste código**, corrigidos em `b6300aa`. Ficaram dois, raros: arquivo sem `git add` só gera aviso, e nome de arquivo com aspas escapa das regras por linha. Estão no ADR.
- **A primeira tentativa de medir o `/simplify` se perdeu** (US$ 1,81): a edição foi negada no caminho curto da pasta temporária do Windows.
- **O gatilho de segurança é por texto:** aponta sem necessidade em alguns casos e deixa passar o que não tem as marcas.

## O que sustenta isso

Tudo no commit `32c3c71`, em cima da `develop` atual (`74eca02`):

| Verificação | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 340 testes, todos passaram, 342 s |
| `python tools/verifica.py` | ok (gateflow 0.8.0, 11 componentes) |
| `python -m ruff check .` | passou (ruff 0.15.4 local; o CI fixa 0.17.6) |
| `claude plugin validate .` | passou, com 1 aviso que já existia (`CLAUDE.md` na raiz) |
| 15 linhas dos testes novos contra o gatilho de antes | o de `c0d8140` apontava 1; o de agora, as 15 |
| Contagem do gatilho nas 32 PRs mergeadas | 14, igual à anterior |

**Segurança:** não se aplica a esta tarefa, porque o CI deste repositório não tem revisão por IA. Só para registro: o `checks.py seguranca` apontaria `tools/checks.py`, que traz o próprio texto das regras; e um `/security-review` rodado em `b6300aa`, na regra anterior, não achou vulnerabilidade alta nem média. Ele não viu os dois commits seguintes.

Contrato da issue: a decisão está no [ADR 0007](../../decisions/0007-revisor-e-seguranca.md), com os números; o gatilho é objetivo e tem teste; o `/verify` foi avaliado. A versão e o `CHANGELOG.md` não mudaram.

**Gasto em conferências pagas:** cerca de US$ 12,45: US$ 4,51 dos US$ 8 da primeira comparação, US$ 7,64 dos US$ 12 da segunda e US$ 0,30 da revisão de segurança em `b6300aa`. Não inclui esta conversa nem os subagentes dela (a terceira revisão local entre eles), que o `/gateflow:evaluate` mede depois do merge.

**Não foi rodado:**
- Nova revisão local sobre as correções de `32c3c71`.
- A terceira revisão local olhou só o que ainda não tinha sido revisto (`5dcfc39...c0d8140`), com uma frase a mais no pedido: as saídas gravadas em `docs/evidencias/21/resultados/` não precisavam de revisão.
- Se a conversa dispensa ou chama a revisão de segurança do jeito certo: a regra nova não foi ensaiada numa execução.
- Biome (só no CI), o teste do `ux-check` (não tocado) e os evals.
- Cobertura do diff: o projeto não mede.
- `/code-review` acima do esforço médio ou em outro modelo, e projetos grandes.
- Skill pessoal chamada `code-review` (só a skill e o comando do projeto foram testados).

**Lição:** o que surpreendeu (o limite de 10 achados e a skill local tomar o lugar da nativa) já está no ADR; não há lição separada a registrar.

## Para colar (apêndice)

Título: `feat: revisão local pelo /code-review e segurança só onde há contato externo (#21)`

```markdown
Closes #21

## O que muda
- A revisão local (projeto sem revisão por IA no CI) passa a ser o `/code-review` do Claude Code, chamado por um subagente em Sonnet com `medium --max-findings all`. O agente `multi-angle-reviewer` sai.
- A conversa principal verifica cada achado, anota a decisão e confere convenções dos guias e contrato da issue.
- Segurança: passo à parte só onde a revisão por IA no CI não a faz. `checks.py seguranca` aponta o que é sensível no diff, a conversa confere se há contato externo e só então chama o `/security-review`; a dispensa fica explicada na evidência. Sem revisão no CI, vale a revisão local.
- `/gateflow:evaluate` conta a revisão nova; o preflight avisa de skill ou comando local chamado `code-review`.
- ADR 0007 com a decisão e os números. `/verify` e `/simplify` ficam fora do fluxo.

## Como foi testado
- Diffs com defeitos plantados (25 e 15), 2 execuções cada: o `/code-review` sem o limite achou os mesmos que o revisor antigo, com 522 mil tokens contra 1,24 milhão (US$ 0,44 contra US$ 1,73 estimados).
- Duas mudanças reais deste repositório: 9 de 9 defeitos importantes contra 4 de 9, com 1,25 milhão de tokens contra 2,58 milhões (US$ 0,83 contra US$ 2,55 estimados).
- Diff com 9 falhas de segurança: `/code-review` achou 9 e 9; `/security-review`, 8 e 7.
- Gatilho de segurança nas 32 PRs já mergeadas: apontaria algo em 14.
- 340 testes de `tools/` passando, `tools/verifica.py`, ruff e `claude plugin validate .`.

## O que ficou de fora
- Reuso, simplificação, eficiência e altitude ficam sem passo no fluxo.
- Não medido: `/code-review` acima do esforço médio, em outro modelo ou em projeto grande.
- Não ensaiado: a decisão da conversa entre chamar e dispensar a revisão de segurança.
- O gatilho de segurança é por texto: aponta sem necessidade em alguns casos e deixa passar o que não tem as marcas.
- Sem nova revisão local sobre o último commit de correção.
- Não rodados localmente: Biome, teste do `ux-check` e evals.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
```
