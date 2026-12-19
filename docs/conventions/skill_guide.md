# Escrever skill, agente e comando

Antes de criar uma peça, veja como elas se ligam em [arquitetura](../architecture.md). Comando vai em `commands/<nome>.md`, skill em `skills/<nome>/SKILL.md`, agente em `agents/<nome>.md`.

## Regra nova entra curta, num lugar que já existe
Por quê: o texto do fluxo é carregado durante a tarefa e custa contexto.
Bom: o pedido que a skill `evaluate` faz a quem corrige o processo:
> Regra nova entra curta, de preferência fundida a uma que já exista, geral (sem número de issue, medição ou nome de projeto) e sem agente novo.

Evite: seção nova que narra o caso que motivou a regra; segredo, dado pessoal ou nome de empresa ou cliente.
Verificado por: revisão.

## Skill isolada diz o que devolve a quem chamou
Por quê: com `context: fork` ela não vê o histórico nem pergunta ao dev; o que não vier no relatório se perde.
Bom (`skills/review-pr/SKILL.md`): `background: false` no frontmatter e o bloco final **Para quem chamou**.
Verificado por: revisão.

## O que a máquina pode conferir vai para `tools/`
Por quê: instrução pode ser esquecida; script dá o mesmo resultado toda vez.
Bom: `tools/checks.py` bloqueia a PR sem evidência, e a skill só manda rodar.
```python
bloqueios.append(f"falta a evidência: {resumo.relative_to(raiz).as_posix()}")
```
Verificado por: revisão.

## A `description` diz o que faz e quando usar
Por quê: é por ela que o modelo escolhe a peça. Começa com `[Gateflow]`.
Bom (`agents/ux-designer.md`, trecho):
> Use depois do backend da issue e antes do primeiro código de front; não para endpoint/model puro nem ajuste cosmético.

Verificado por: `tools/verifica.py` cobra `description` em todas e `name` em skill e agente; o resto, revisão.

## Em agente, `description` até 550 caracteres
Por quê: muito longa, o Claude Code descarta o agente sem aviso.
Bom: `agents/ui-tester.md` resume no frontmatter e detalha o procedimento no corpo, a partir de `## Papel`.
Evite: levar o passo a passo para a `description`.
Verificado por: `tools/verifica.py`.

## Diga quem aciona
Por quê: o dev só usa o comando e as skills dele; o resto o fluxo chama.
Bom: skill interna (`skills/evidence/SKILL.md`):
```yaml
user-invocable: false
```
Bom: skill que só serve de leitura (`skills/implementation-workflow/SKILL.md`):
```yaml
disable-model-invocation: true
user-invocable: false
```
Skill do dev nova entra também na tabela de comandos do `README.md`.
Verificado por: revisão.

## Skill interna e agente abrem com o contexto do plugin
Por quê: quem carrega a peça precisa saber as regras comuns e de onde vêm os caminhos.
Bom (as skills internas):
```markdown
> **Antes de começar** leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md`; onde divergir deste texto, valem as regras.
```
Skills internas e agentes trazem ainda o bloco `> **Plugin gateflow.**`: copie de uma peça vizinha.
Verificado por: revisão.

## Caminho do plugin leva o prefixo
Por quê: a sessão roda no repositório de quem usa, não na pasta do plugin.
Bom, em comando, skill e agente:
```
python "${CLAUDE_PLUGIN_ROOT}/tools/preflight.py"
```
Bom, em arquivo de apoio: usar `<RAIZ>` e declarar na primeira linha, como `references/front.md` da skill `implementation-workflow`:
> `<RAIZ>` = pasta do plugin gateflow, informada na skill que mandou ler este arquivo.

Evite: `python tools/preflight.py` numa skill, que procura a ferramenta no repositório de quem usa.
Verificado por: `tools/verifica.py` falha se o arquivo citado com prefixo não existir; sem prefixo, nada é conferido.

## Corpo curto, referência sob demanda
Por quê: o que não se aplica à tarefa não precisa ser lido.
Bom (`skills/implementation-workflow/SKILL.md`): uma tabela diz quando abrir cada arquivo.
```markdown
| `references/front.md` | a issue toca front (UX, agente `ui-tester`, iteração visual, prints na PR) |
```

Evite: mandar ler todas as referências no começo.
Verificado por: revisão.

## Corpo de comando e skill com menos de 500 linhas
Por quê: é o limite que a Anthropic recomenda para o `SKILL.md` ([boas práticas](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)); o texto carregado fica no contexto.
Bom (`commands/start.md`): o que só vale num caso vai para um arquivo de apoio, lido quando o caso acontece:
> leia `${CLAUDE_PLUGIN_ROOT}/references/retomada-sem-plano.md` e siga-o antes de planejar.

Evite: juntar linhas para caber.
Verificado por: `tools/verifica.py`.

## Passo com comando real, parada e limite
Por quê: sem parada escrita o fluxo segue; sem limite a peça faz o que não é dela.
Bom:
> Arquivo que já existe: proponha o acréscimo; não sobrescreva. **Pare e pergunte o que criar.** (`setup-project`)

> Esta skill só lê: não crie nem edite arquivo. (`assess-project`)

Evite: "ajuste o que for preciso", sem dizer o quê nem quando parar.
Verificado por: revisão.

## Agente declara ferramentas e formato da resposta; modelo, só no mecânico ou com medição
Por quê: cada chamada começa do zero e a resposta é tudo o que volta.
Bom (`agents/issue-auditor.md`), com `## Formato da resposta` no fim:
```yaml
tools: Read, Grep, Glob, Bash
model: sonnet
```
Use `model: sonnet` em trabalho mecânico (ler e citar, rodar ferramenta). Julgamento sobre código fica sem `model`, no modelo da sessão, salvo medição de custo e resultado que justifique fixá-lo ([decisão 0004](../decisions/0004-fases-isoladas-modelo-e-esforco.md)). O `effort` segue a mesma regra.
Verificado por: revisão.

## Antes da PR
```
python tools/verifica.py
claude plugin validate .
```
Tarefa não sobe a versão ([guia de PR](pr_guide.md)).
