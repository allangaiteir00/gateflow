# Evidência da issue #85 · sinais de problema no evaluate

- Issue: #85 (G33 · Sinais de problema no evaluate)
- Branch: `feat/85-sinais-no-evaluate`, saída da `origin/develop`
- Commits: `c3ae2c9` (feat: sinais de problema no evaluate) e `fdca38f` (fix: achados da revisão local)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

1. **Pode abrir a PR?** Não há achado em aberto.
2. **O sinal "comando barrado" fica como está?** A revisão local apontou que ele dispara toda vez que o
   portão barra um push ou PR de propósito, o que é o portão funcionando. Mantive porque a issue pede esse
   sinal e o script não lê o motivo da recusa; o texto "como validar" manda separar o bloqueio esperado do
   `checks.py pr` da recusa a investigar. Na tarefa do dependente com PR (#84) ele disparou assim, com
   1 barrado. Se preferir tirar do catálogo ou deixar só como número, é uma linha.
3. **Lição proposta** (não gravada), linha exata para `docs/licoes.md`:
   `- O checks.py decisao roda sozinho no comando: junto de outro (commit, log), a saída mistura e o evaluate não conta a decisão (#85)`
   O arquivo tem 2 linhas; nenhuma sairia. Aconteceu nesta tarefa: gravei as decisões no mesmo comando do
   commit, o sinal novo continuou disparado e só parou quando regravei sozinhas.
4. **Proposta ao plugin** (não aplicada, fora desta issue): o §6 do `implementation-workflow` poderia dizer
   "sozinho no comando" junto de onde manda gravar com `checks.py decisao`.

## O que foi feito

### Catálogo e medição (`tools/sinais.py`, novo)

O `evaluate` passa a apontar, só por contagem e sem modelo, cinco sinais de que algo no fluxo deu errado.
Cada um tem identificador estável, tipo, condição, o arquivo do plugin envolvido, a regra contrariada
(quando há) e o passo para validar:

| sinal | tipo | dispara quando | não medido quando |
|---|---|---|---|
| `decisao-sem-registro` | regra descumprida | a revisão local tem achado sem linha `DECISÃO` | o relatório não tem o fecho contável |
| `comando-barrado` | comando barrado | um resultado de ferramenta foi recusado por hook | nenhum resultado traz o campo `permissionDecision` |
| `titulo-sem-estado` | etapa pulada | a conversa carregou o `start` ou o `implement-issue` e não chamou `set_session_title` nenhuma vez | a conversa não tem o texto que o plugin carrega |
| `erro-repetido` | erro repetido | a mesma chamada (ferramenta e entrada) voltou com erro 3 vezes seguidas, sem acerto dela no meio | há chamadas e nenhum resultado gravado |
| `compactacoes-demais` | compactações demais | 8 ou mais compactações numa conversa | marca de compactação e resumo não batem |

Sem dado não é zero: o sinal sai `nao_medido`, com o motivo. O que não se aplica à conversa (sem revisão,
sem ferramenta) não entra na conta dela.

### Relatório e registro (`tools/evaluate.py`)

Com sinal disparado, o relatório ganha a tabela "Sinais de problema" (sinal, tipo, números, versão do
plugin, arquivo, regra, como validar) e a frase "Sinal é indício para olhar, não prova de erro". Sem
nenhum, sai só a linha `Sinais de problema: nenhum.`. Havendo sinal sem medida, uma linha os lista com o
motivo. O `--salva` grava em `evaluations.jsonl` o campo `sinais`, com um item por sinal do catálogo
(`id`, `estado`, `numeros`, `versoes_plugin` e, no não medido, `motivo`), e o `formato` vai de 2 para 3.
A versão do plugin de cada sinal é a das conversas em que ele disparou.

### Skill e arquitetura

`skills/evaluate/SKILL.md`: com `Sinais de problema: nenhum`, o modelo não diz nem analisa nada sobre
sinais; havendo, repassa como o script deu, sem classificar, propor correção nem abrir issue. A linha
salva de `formato` 2 só não tem `sinais`: o consumo dela continua comparável com a 3 e os sinais dela são
não medidos. `docs/architecture.md` ganhou o contrato dos campos da transcrição que os sinais leem e o
`sinais` no registro.

## Desvios

- **Sinais escolhidos.** A issue lista os tipos e deixa o plano dizer quais dá para medir. Entrou um por
  tipo. Ficaram de fora, com motivo: "revisão pulada" e "evidência pulada" (o script não sabe se o projeto
  tem revisão por IA no CI, e o portão já barra PR sem evidência) e erro repetido por texto de erro
  parecido (exigiria interpretar a saída).
- **Limites.** 3 erros seguidos e 8 compactações. O de compactações saiu de medição em 01/12/2026 nas 91
  conversas do gateflow desta máquina: 32 com alguma, 9 com 8 ou mais. O de erros não foi medido em dados
  reais.
- **Módulo novo.** O catálogo foi para `tools/sinais.py` em vez de entrar no `evaluate.py`, que já passa de
  mil linhas; a issue citava só o `evaluate.py`.
- **Revisão local, mantido como está:** "comando barrado" (item 2 acima) e os dois números de compactação
  (`compactacoes`, a soma do recorte, e `maior_numa_conversa`), que a revisão achou redundantes e diferem
  com mais de uma conversa.
- **Limitação conhecida:** ciclo de testar e corrigir sem nenhum acerto no meio (o mesmo comando falhando
  3 vezes seguidas) ainda dispara `erro-repetido`; o "como validar" diz isso.
- **Título da sessão não foi trocado nesta tarefa:** a ferramenta `set_session_title` não existe nesta
  sessão (o ToolSearch não achou). O próprio sinal `titulo-sem-estado` aponta isso no `evaluate` desta
  branch.
- **Plugin instalado 0.9.0, repositório 0.10.0:** o fluxo seguido foi o instalado; onde divergia, valeu o
  `references/rules.md` do repositório.
- **Fora de escopo, como na issue:** classificar e abrir issue, avaliar tarefa sem avaliação, modelo para
  detectar. Versão e CHANGELOG ficam para a liberação.

## O que sustenta isso

- Escopo do diff: `tools/evaluate.py`, `tools/sinais.py`, `tools/tests/test_evaluate.py`,
  `skills/evaluate/SKILL.md`, `docs/architecture.md` (395 linhas a mais, 8 a menos).
- Testes dos sinais: 26 na classe `Sinais`, com o caso que dispara, o que não dispara e o dado ausente de
  cada sinal, mais relatório, registro, linha antiga de `formato` 2 substituída, arquivos do catálogo que
  existem e a frase da skill. Vistos falhar antes do código (22 erros e 3 falhas em 23) e, nas correções
  da revisão, 3 falhas em 26.
- `python -m unittest discover -s tools/tests`: 575 testes, 1 pulado, OK, em 1.122 s, antes das correções
  da revisão. Depois delas rodei só `tools.tests.test_evaluate`: 155 testes, OK, em 102 s. **A suíte
  inteira não foi rodada de novo** depois do segundo commit, que só mexe no `evaluate.py`, no `sinais.py`
  e no teste deles.
- `ruff check .` (pelo `python -m ruff`): passa. `python tools/verifica.py`: ok, 12 componentes.
  `claude plugin validate .`: passa, com o aviso já aceito do `CLAUDE.md` na raiz.
- "Como testar" da issue, no `evaluate` real desta branch (sem `--salva`): depois da revisão local e antes
  das decisões, `decisao-sem-registro` com `achados 5, sem_decisao 5`; com as decisões gravadas, não
  dispara. Em duas tarefas já entregues: a do registro das decisões (#92) deu `Sinais de problema:
  nenhum.`; a do dependente com PR (#84) deu `comando-barrado` com 1.
- Revisão local: `code-review` pelo Sonnet, 5 achados (1 impeditivo), 3 aceitos e corrigidos com teste, 2
  descartados com motivo. O CI não tem revisão por IA, então não há passo de segurança à parte.
- Não rodado: o `--salva` real (para não gravar no histórico do dev antes da PR), o `ui-tester` (sem
  front) e a medição do limite de 3 erros em conversas reais.

## Para colar (apêndice)

```markdown
Closes #85

## Decisões e desvios

### Desvios
- O catálogo ficou em `tools/sinais.py`, módulo novo importado pelo `evaluate.py`, que já passa de mil linhas.
- Fora do catálogo, com motivo: "revisão pulada" e "evidência pulada" (o script não sabe se o projeto tem revisão por IA no CI, e o portão já barra PR sem evidência) e erro repetido por texto parecido (exigiria interpretar a saída).
- O título da sessão não foi trocado nesta tarefa: a ferramenta `set_session_title` não existia na sessão.

### Decisões tomadas
- Um sinal por tipo pedido: `decisao-sem-registro`, `comando-barrado`, `titulo-sem-estado`, `erro-repetido`, `compactacoes-demais`.
- Limites: 3 erros seguidos da mesma chamada e 8 compactações numa conversa (9 de 91 conversas medidas em 01/12/2026 tinham 8 ou mais).
- `formato` do registro vai de 2 para 3; a linha 2 só não tem `sinais`, e o consumo dela segue comparável.
- Cada sinal salvo traz `id`, `estado` (disparado, nao_disparado, nao_medido), `numeros` e `versoes_plugin`.
- Revisão local: aceitos e corrigidos com teste o erro sem chamada gravada que somava como repetição, o título fora do formato que contava como etapa pulada e o acerto no meio que não zerava a sequência de erros. Descartados: tirar o sinal de comando barrado porque o portão barra de propósito (a issue pede o sinal e o "como validar" separa os casos) e a redundância entre `compactacoes` e `maior_numa_conversa` (diferem com mais de uma conversa).

## O que muda
- O `evaluate` lista os sinais de problema disparados, com identificador, números, versão do plugin, arquivo, regra e passo para validar; sem nenhum, imprime `Sinais de problema: nenhum.`.
- Dado ausente ou formato desconhecido sai como "não medido", com o motivo, nunca zero.
- O `--salva` grava `sinais` no `evaluations.jsonl`.
- A skill `evaluate` não analisa nada quando não há sinal e repassa os que houver sem classificar.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
- `python -m unittest discover -s tools/tests`: 575 testes, 1 pulado, OK; depois das correções da revisão, os 155 de `test_evaluate.py`, OK.
- `ruff check .`, `python tools/verifica.py` e `claude plugin validate .` passam.
- `evaluate` real desta branch: com a revisão local sem decisões, `decisao-sem-registro` disparou com 5 achados sem decisão; com elas gravadas, não dispara.

## Acompanhamento
- O ciclo de testar e corrigir sem acerto no meio ainda dispara `erro-repetido`; o limite de 3 não foi medido em conversas reais.
- `comando-barrado` dispara também quando o portão barra de propósito.

## Pendências
- [ ] conferência · agente · rodar o `evaluate` com `--salva` numa tarefa feita com a versão liberada e ver os sinais no `evaluations.jsonl` · depois de #85

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
