# Evidência da issue #113 · sinal de comando barrado: validado, causa tirada do roteiro

- Issue: #113, `[sinal] comando-barrado` (um comando foi recusado por hook), etiqueta `a validar`
- Branch: `fix/113-corpo-da-pr-caminho-literal`, a partir da `origin/develop`
- Commits: `baee71d` (fix: corpo da PR em caminho por extenso no passo que abre a PR) e `4bbfed8` (fix: achados da revisão local)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

1. **Pode abrir a PR?** Não há achado em aberto.

Lição proposta: nenhuma. O que se aprendeu virou a própria correção.

## O que foi feito

### A validação que a issue pedia

A ocorrência `86811697519a` (plugin 0.11.0, 1 comando barrado em 1 conversa) é da tarefa do quadro da fila
(#107). O comando recusado foi a abertura da PR daquela tarefa: uma linha só que regravava o corpo da PR num
arquivo da pasta temporária do sistema, escrito com variável (`--body-file "$TEMP/…/corpo.md"`), rodava o
`checks.py pr` e chamava o `gh pr create`.

Quem recusou foi o portão do plugin (`tools/portao.py`), com a mensagem "use --body-file com o caminho literal
de um arquivo já escrito (num comando anterior); sem ele não dá para conferir o corpo da PR". É o portão
funcionando como foi escrito e como `tools/tests/test_portao.py` cobra: ele roda antes da linha, então não vê
arquivo criado nela, e não lê variável. O agente refez em dois comandos, com `temp/corpo-pr-107.md`, e a PR
abriu 12 segundos depois. Custo medido na transcrição: cerca de US$ 0,07.

Conclusão: **não há defeito no portão**. Havia uma causa no roteiro.

### A causa, e o que mudou

A regra "escreva o corpo num comando anterior e passe o caminho literal" só existia em `references/rules.md`,
que o agente lê no começo da tarefa. O passo que de fato manda abrir a PR
(`skills/implement-issue/SKILL.md`, "Depois do pode abrir") dizia só `--body-file <arquivo do corpo>`, sem
dizer onde o arquivo fica nem que o `gh pr create` vai em comando separado.

Agora esse passo diz: o corpo vai em `temp/corpo-pr-<issue>.md` (ao lado do plano), o `checks.py pr` confere
esse arquivo, e o `gh pr create` vai em outro comando, com o caminho por extenso, porque o portão confere antes
de a linha rodar e não lê variável. A regra não é nova: foi levada para onde é usada.

### O texto "como validar" do sinal

O catálogo (`tools/sinais.py`) dizia que "bloqueio do `checks.py pr`" é o portão funcionando. O bloqueio desta
ocorrência não veio do `checks.py pr`, e sim do próprio portão. O texto agora diz como reconhecer a recusa do
portão (começa por `gateflow:` e lista bloqueios) e manda ver se foi o roteiro que levou ao comando barrado.
Esse texto vai no corpo das próximas issues de sinal; o que o sinal conta não mudou, então o `formato` do
registro fica como está.

## Decisões e desvios

### Desvios
- A issue aponta `tools/portao.py` como o arquivo envolvido. A validação mostrou que ele está certo; a mudança
  foi no roteiro (`skills/implement-issue/SKILL.md`) e no texto do catálogo (`tools/sinais.py`).

### Decisões tomadas
- Não segui o roteiro de correção de bug: a etiqueta é `a validar` e não há defeito de script.
- A correção é texto de roteiro, que muda comportamento do modelo. Não criei caso de eval para ela: a decisão
  0011 (prova de que o sinal parou) cobra isso da issue `confirmado`, e esta não é.

Revisão local (`code-review`, nível `medium`, em subagente Sonnet): 2 sugestões, veredito OK.

| Nº | O que foi achado | Decisão | O que foi feito |
|---|---|---|---|
| 1.1 | o caminho relativo do corpo depende da pasta de onde o comando roda | aceito | o passo diz que o arquivo fica ao lado do plano, na raiz do repositório |
| 1.2 | a recusa do portão pode vir de instrução do roteiro, como nesta ocorrência, e o texto mandava tratá-la como normal | aceito | o "como validar" manda ver se o roteiro levou ao comando barrado |

### Acompanhamento
- O sinal `comando-barrado` segue disparando quando o portão barra de propósito, como você decidiu na tarefa
  dos sinais de problema no `evaluate` (#85). Não mexi: cada bloqueio assim vira um comentário na issue do
  sinal, e em troca aparece o caso em que o roteiro leva o agente ao bloqueio, que foi o desta ocorrência.

## O que sustenta isso

Escopo tirado do diff: 2 arquivos, 7 linhas a mais e 4 a menos (`skills/implement-issue/SKILL.md` e
`tools/sinais.py`). O `sinais.py` é lido pelo `evaluate.py` e pelo `registro.py`; rodei os testes dos dois.

- `python tools/verifica.py`: `ok: gateflow 0.12.0, 12 componentes`.
- `python -m ruff check .`: `All checks passed!`.
- `python -m unittest discover -s tools/tests -p "test_evaluate.py"`: 157 testes, OK, 78 s (no commit final).
- `python -m unittest discover -s tools/tests -p "test_registro.py"`: 50 testes, OK, 3 s (no commit final).
- `checks.py seguranca --base origin/develop`: "não pede".
- Transcrição da tarefa #107 lida por script: 1 resultado com recusa de hook, o descrito acima.

**O que não rodou:**
- A suíte inteira (`python -m unittest discover -s tools/tests`): passa de 40 minutos nesta máquina; fica para
  o CI da PR.
- `claude plugin validate .`: o CI roda; o texto mudado não toca o manifesto.
- Nenhum eval: não há prova de que o agente passa a seguir o passo novo. O que mostra isso é o sinal não
  voltar pela mesma causa nas próximas avaliações.
- `tools/tests/test_portao.py`: o portão não mudou.

## Para colar (apêndice)

```markdown
Closes #113

## Decisões e desvios

### Desvios
- A issue aponta `tools/portao.py`. A validação mostrou que o portão funcionou como escrito: recusou um `gh pr create` com o corpo em caminho com variável, regravado na mesma linha. A mudança foi no roteiro e no texto do catálogo de sinais.

### Decisões tomadas
- Sem roteiro de bug e sem caso de eval: a issue é `a validar` e não há defeito de script (a decisão 0011 cobra a prova da issue `confirmado`).
- Revisão local, 2 sugestões aceitas: o passo diz que o corpo fica ao lado do plano (caminho relativo depende da pasta); o "como validar" manda ver se foi o roteiro que levou ao comando barrado.

## O que muda
- `skills/implement-issue/SKILL.md`: o passo que abre a PR diz onde o corpo fica (`temp/corpo-pr-<issue>.md`) e que o `gh pr create` vai em comando separado, com o caminho por extenso. A regra já existia em `references/rules.md`; foi levada para onde é usada.
- `tools/sinais.py`: o "como validar" do sinal `comando-barrado` diz como reconhecer a recusa do portão e manda olhar o roteiro. O que o sinal conta não mudou.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- `python tools/verifica.py`: ok. `python -m ruff check .`: sem achado.
- `test_evaluate.py`: 157 testes OK. `test_registro.py`: 50 testes OK.
- Não rodou: a suíte inteira (fica para o CI) e eval do passo novo (não há prova de que o agente o segue).

## Acompanhamento
- O sinal `comando-barrado` segue disparando quando o portão barra de propósito, como decidido na tarefa dos sinais de problema no `evaluate` (#85).

## Pendências
- [ ] ação do dev · dev · na liberação que levar esta correção, rodar `python tools/registro.py --correcao comando-barrado=X.Y.Z`, que comenta a versão na issue do sinal
- [ ] conferência · agente · com 3 avaliações depois da correção, rodar `python tools/registro.py --situacao` e ver se o sinal voltou pela mesma causa (corpo da PR em variável)

## Evidência
```
