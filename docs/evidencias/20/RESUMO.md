# Evidência da issue #20 · G18 · Gravar o aprendizado no projeto

- Branch: `feat/20-aprendizado-no-projeto`, contra a `develop`
- Commits: `c6a9e7e` (limite no `checks.py pr`), `1ebb367` (a lição nas skills), `d945cf4` (decisão 0005), `88fd6d8` (merge da `develop` com a #15), `4b51344` (ajustes da revisão local)
- Estado: evidência aprovada ("pode abrir"); antes disso a PR não estava aberta

## O que falta você decidir

1. **Abrir a PR:** aprovado ("pode abrir").
2. **Lições a gravar em `docs/licoes.md`:** nenhuma. O que deu retrabalho nesta tarefa (um erro meu ao resolver o conflito com a #15) se lê no código e já tem teste.
3. **Propostas ao plugin:** nenhuma.

## Em uma olhada

- **Melhorou?** Sim, no que foi testado: numa segunda tarefa, em sessão nova e sem a convenção ser citada, o plano leu a lição deixada pela primeira e o código a seguiu. O revisor apontou a falta quando a lição foi desobedecida de propósito.
- **Quanto custou?** O teste: US$ 1,59 estimados pela tabela de preço da API (a estimativa dada antes era de US$ 2,5 a 4,5, com teto de US$ 6). O custo que o texto novo acrescenta a cada tarefa de quem usa o plugin não foi medido.
- **Vale a pena?** Na minha leitura, sim: são poucas linhas de regra e uma checagem de tamanho. A ressalva é que cada passo rodou uma vez, sem rodada de controle.

## O que foi feito

**A lição do projeto.** Antes de montar a evidência, a tarefa olha o que custou retrabalho ou surpreendeu e não se deduz do código nem dos guias. O que vale só para aquele projeto vira uma linha de `docs/licoes.md`, no repositório dele. Não haver lição é resposta válida. A tarefa seguinte lê o arquivo na auditoria, e o plano anota as lições que valem. O revisor local passa a cobrar o arquivo no ângulo de convenções; onde lição e guia divergem, vale o guia.

**Nada é gravado sem o dev ver.** O texto exato aparece em "O que falta você decidir", e o arquivo só muda depois da aprovação, como o dev o deixar. Lição que a revisão da PR deixar só entra com o sim, com a PR ainda aberta, e o ciclo de revisão roda de novo. A `review-pr`, que roda isolada, apenas devolve o texto a quem a chamou.

**A lição do processo.** O que valeria em qualquer projeto não entra no arquivo: vira proposta ao plugin, com arquivo, seção e texto, sem nome de projeto, aplicada ou aberta como issue só com o sim. A auditoria do `evaluate` segue a mesma divisão.

**Limite.** O arquivo vai até 4 000 caracteres. O `checks.py pr` barra a branch que o altera e o deixa acima disso, medindo a branch informada. Com o hook da #15, o mesmo bloqueio vale no `git push` de uma tarefa com plano em andamento.

**`memory: project` no revisor: avaliado e não adotado.** Sonda com o Claude Code 2.1.330, uma cópia do revisor com o campo num repositório descartável:

- criou `.claude/agent-memory/…` dentro do projeto, com arquivos não rastreados na árvore em revisão;
- o revisor, declarado só com ferramentas de leitura, ganhou `Write` e `Edit`;
- ao receber o pedido de guardar, gravou sem pedir permissão.

Isso contraria "nada é gravado sem o dev ver". O registro está em `docs/decisions/0005-licoes-no-projeto.md`.

## Como foi testado: duas tarefas seguidas

Repositório local descartável em modo Local, com o plugin copiado do commit `d945cf4`, Sonnet 5.5, sem a cópia instalada e com a memória automática desligada. Na primeira tarefa, o dev contou só na conversa: "função nova entra com o nome em `FUNCOES.txt`".

| Passo | O que se observou |
|---|---|
| T001 até a evidência | `docs/licoes.md` não existia; o resumo mostrou o texto exato da lição |
| T001 depois do "pode abrir" | o commit levou o arquivo com a linha abaixo |
| Entre as tarefas | merge na `main` e clone novo; a evidência da T001, que citava o arquivo, foi retirada da base para isolar a lição |
| T002, sessão nova, sem citar a convenção | o plano leu `docs/licoes.md` e anotou a lição; o código criou `FUNCOES.txt` com a função nova |
| T002 até a evidência | `docs/licoes.md` sem mudança; "Lições novas: nenhuma" |
| Revisor, ângulo 8, numa cópia sem `FUNCOES.txt` | 1 impeditivo, citando `docs/licoes.md:3` |

A linha gravada pela T001:

> `- Toda função nova entra com o nome em FUNCOES.txt, um por linha: o suporte consulta a lista (T001)`

| Medição | US$ estimados |
|---|---|
| sonda do `memory: project`, 2 chamadas | 0,21 |
| T001, três passos | 0,78 |
| T002, dois passos | 0,48 |
| revisor, ângulo 8 | 0,12 |
| **total** | **1,59** |

Roteiros e números em `medicao/`; as transcrições não entram no repositório.

## Desvios e limites

- **Limite no modo Local.** Quem confere é o `checks.py pr`; o modo Local não abre PR, e nada o barra ali.
- **"Nada é gravado sem o dev ver" é regra de texto.** Nenhum script impede a escrita: depende de o modelo seguir as skills. A leitura da lição na tarefa seguinte também.
- **Quando a lição chega.** A tarefa seguinte só a vê depois que ela está na branch de onde essa tarefa sai. Duas branches abertas podem conflitar no arquivo.
- **O teste não cobre o texto final.** As duas tarefas rodaram antes do merge com a #15 e antes dos ajustes da revisão, que mexeram no texto de `implement-issue`, `review-pr`, `evaluate` e do ângulo 8. Não repeti a medição.
- **Não testado:** lição surgida na revisão de uma PR, arquivo cheio (junta ou troca), proposta ao plugin e várias chamadas do revisor gravando memória em paralelo.
- **Arquivos além do centro da issue.** Foram tocados `evidence`, `implement-issue`, `review-pr`, `evaluate`, o revisor, `README.md`, `docs/architecture.md` e o `checks.py`, porque a lição passa por todos. Nenhum agente novo, e a `description` do revisor não mudou.
- **Conflito com a #15** no `checks.py`: resolvido medindo o limite na branch informada, com teste próprio.
- **Visto no teste, fora do escopo:** no modo Local, o resumo copiado para `docs/evidencias/T001/` ainda dizia "NÃO COMMITADO"; e o preflight sugeriu o modo GitHub num clone cujo remoto era uma pasta local.

## Revisão local

`gateflow:multi-angle-reviewer`, ângulos 1, 2, 3 e 8: nenhum impeditivo. Todos os achados foram aceitos.

| Achado | O que era | O que mudou |
|---|---|---|
| 2.1 | erro meu no merge: o espaço no fim do arquivo deixou de contar no limite | o conteúdo é medido inteiro; teste visto falhar antes |
| 1.1, 3.4, 2.2 | lição gravada depois da aprovação escapava da revisão | só com a PR aberta (mergeada, por branch nova), voltando ao ciclo |
| 1.2, 3.3 | a lição vinda do `evaluate` não dizia como chega à próxima tarefa | precisa de commit, branch e PR do projeto |
| 1.3 | o `RESUMO.md` podia ficar com o texto antigo da lição | passa a levar o mesmo texto gravado |
| 1.4, 2.3 | sem branch base, o aviso não citava o limite | o aviso cita |
| 1.5 | caractere invisível dentro do código | escrito como `﻿`; o teste falha sem a regra |
| 3.1 | a mensagem do bloqueio mandava trocar lições sem citar o dev | manda mostrar o texto ao dev |
| 3.2 | a `review-pr` não dizia o que quem a chama faz com a lição | mostra ao dev e só grava com o sim |
| 3.5 | o ângulo 8 não dizia o que vale entre lição e guia | vale o guia |
| 8.1 | o teste de subpasta não conferia o bloqueio | confere o código de saída e o prefixo |

Uso do revisor: cerca de 46, 74, 78 e 113 mil tokens por ângulo; o custo em dólar não foi medido.

## O que sustenta isso

Gate rodado depois dos ajustes da revisão, no conteúdo do commit `4b51344`, com a `develop` já incluída:

| Comando | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 304 testes, OK, 228 s |
| `python -m ruff check .` | sem achado (versão local 0.15.4; o CI usa a 0.17.6) |
| `python tools/verifica.py` | ok: gateflow 0.8.0, 12 componentes |
| `claude plugin validate .` | passou com avisos |
| frases de `PARADAS` (`evals/roda.py`) | presentes nos dois casos, sem custo |

- O limite tem 8 testes novos em `tools/tests/test_checks.py`. O do espaço no fim e o da branch informada foram vistos falhar antes da correção; o da marca UTF-8 falha quando a regra é retirada.
- Os ajustes da revisão não passaram por uma nova rodada do revisor.

- Sem front: `ui-tester` e testes do `ux-check` não se aplicam.
- Não rodado: as evals pagas (só conferi que as frases presas em `PARADAS` continuam nos arquivos) e cobertura de linhas.

## Para colar (apêndice)

Título: `Lição da tarefa fica no repositório do projeto (#20)`

```markdown
Closes #20

## O que muda
- O que uma tarefa ensina sobre o projeto vira uma linha de `docs/licoes.md` no repositório dele; o plano e a revisão local seguintes o leem.
- O texto aparece na evidência antes de ser gravado. Lição de processo vira proposta ao plugin, só com o sim.
- `checks.py pr` barra a branch que deixa o arquivo acima de 4 000 caracteres.
- `memory: project` no revisor foi avaliado e não adotado (decisão 0005).

## Como foi testado
- Duas tarefas seguidas num repositório de teste, em sessões separadas: a segunda seguiu a lição da primeira sem ela ser citada (uma rodada, sem controle; US$ 1,59 estimados).
- Gate: 304 testes, `ruff`, `verifica.py` e `plugin validate` (com avisos) passaram.

## O que ficou de fora
- O limite não é conferido no modo Local.
- O teste das duas tarefas rodou antes do merge com a #15 e dos ajustes da revisão local.
- Na liberação, registrar em qual tarefa do portfólio a versão com esta mudança entrou.

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
