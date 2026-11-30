# 0005. A lição da tarefa fica no repositório do projeto
Status: aceita · 2026-11-29

## Contexto
O que uma tarefa ensinava só voltava como correção do texto do plugin. A tarefa seguinte, no mesmo projeto, começava sem saber o que a anterior aprendeu sobre ele. Os agentes do Claude Code aceitam `memory: project`, que guarda memória dentro do repositório, e era preciso decidir se o revisor a usaria.

## Decisão
- A lição do **projeto** é uma linha de `docs/licoes.md` do repositório dele, versionado. O plano e a revisão local da tarefa seguinte o leem.
- O arquivo vai até 4 000 caracteres. O `checks.py pr` barra a PR que o altera e o deixa acima disso.
- **Nada é gravado sem o dev ver o texto**: ele aparece na evidência e o arquivo só muda depois da aprovação. Lição que a revisão da PR deixar só entra com o sim.
- A lição de **processo** vira proposta ao plugin, sem nome de projeto, aplicada ou aberta como issue só com o sim.
- O `multi-angle-reviewer` **não** usa `memory: project`.

## `memory: project` no revisor
Sonda com o Claude Code 2.1.330: uma cópia do revisor com o campo, como agente de plugin, num repositório descartável de um arquivo com um defeito plantado, no modo de permissão padrão e sem liberar escrita. Duas chamadas, US$ 0,21 estimados pela tabela de preço da API.

| O que se observou | Chamada sem falar em memória | Chamada pedindo para guardar |
|---|---|---|
| pasta `.claude/agent-memory/<plugin>-multi-angle-reviewer/` no projeto | criada, vazia | com 2 arquivos |
| ferramentas do revisor, declarado com `Read, Grep, Glob, Bash` | ganhou `Write` e `Edit` | gravou com `Write` |
| permissão para gravar | nada foi gravado | não foi pedida, na mesma chamada em que um comando de shell foi recusado por falta dela |
| arquivos no git | nenhum | não rastreados, na árvore que estava em revisão |

O campo não entra porque a escrita acontece sem o dev ver, o revisor deixa de só ler, e arquivos aparecem na árvore no meio da revisão, onde um `git add -A` os levaria. Pela documentação, o começo do `MEMORY.md` entra no contexto de cada chamada, e o revisor medido na [decisão 0004](0004-fases-isoladas-modelo-e-esforco.md) não o tinha. Várias chamadas em paralelo gravando na mesma pasta não foram testadas.

## Alternativas descartadas
- `memory: project`: pelo que está acima.
- Lições no `CLAUDE.md`: ele carrega em toda sessão e mistura regra do projeto com anotação de tarefa.
- Arquivo na máquina (`~/.gateflow/`): não acompanha o repositório nem passa pela revisão da PR.
- Uma parada a mais para aprovar lições: o texto cabe na evidência, que já é uma parada.

## Consequências
- A tarefa seguinte só vê a lição quando ela chega à branch de onde essa tarefa sai.
- Ler e aplicar a lição depende de o modelo seguir o texto das skills: nada o obriga.
- O limite só é conferido pelo `checks.py pr`; no modo Local, que não abre PR, nada o barra.
- Duas branches abertas podem conflitar no arquivo na hora do merge.
