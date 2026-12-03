# Evidência da issue #130 · etapa da tarefa gravada de uma lista fixa

- Issue: #130 (parte do epic #133, motor pronto para o painel fora do chat)
- Branch: `feat/130-etapa-de-lista-fixa`, saída da `origin/develop` em `caf5102`
- Commits: `addbc16` (a entrega) e `096c811` (dois achados da revisão local)
- Estado: PR aberta contra a `develop`

## O que falta você decidir

Abrir a PR ou pedir mudança.

Não há lição a gravar em `docs/licoes.md` nem proposta ao plugin além do que a própria tarefa entrega.

## O que foi feito

### O comando que grava a etapa

Existe agora `tools/etapa.py`. A tarefa da fila roda `python tools/etapa.py <nome>` ao entrar em cada etapa, e o comando escreve duas linhas no cabeçalho do plano, logo abaixo do `Estado`:

```
- Etapa: Verificação
- Etapas puladas: Código, Testes
```

A lista é fixa e está na ordem do fluxo: Plano, Código, Testes, Verificação, Revisão, Evidência e Liberação. O nome é aceito sem acento e em qualquer caixa (`codigo`, `VERIFICAÇÃO`) e sempre gravado como está na lista. Nome de fora (`Coding`, `revisão local`, vazio) é recusado com saída 1 e a mensagem diz quais nomes valem; o plano não é tocado.

Quem marca a etapa pulada é o programa, não a IA: avançar mais de uma etapa marca as do meio; voltar a uma etapa limpa as marcas dela em diante (elas serão refeitas ou puladas de novo); entrar numa etapa marcada tira a marca dela. A primeira gravação num plano que ainda não tem etapa não marca nenhuma.

O comando acha o plano pela branch atual; antes de a branch existir, vale o único plano em andamento da pasta; `--plano` aponta um arquivo. O resto do plano fica byte a byte como estava, inclusive com quebra de linha do Windows.

### O motor da fila

O `tools/gerente.py` lê os dois campos do plano e guarda no `gerente.json` de cada tarefa: `etapa` (o nome da lista, ou vazio), `puladas` (lista) e `passo` (o texto livre do `Próximo passo`, que antes ocupava a chave `etapa`). É esse arquivo que a tarefa #132 (situação da fila em JSON) vai ler para o painel.

No quadro da fila, a linha da tarefa passa a mostrar `🔵 Coding · Testes (pulou: Código) · <próximo passo>`. A etapa fica guardada entre os turnos: a tarefa parada em "pode abrir" continua em Liberação. Troca de etapa acorda o acompanhamento, como já acontecia com o próximo passo.

Plano antigo, sem os campos, é lido como antes: quadro igual e `etapa` vazia. Etapa escrita à mão com nome de fora da lista também vale como vazia.

### Retomada e texto do fluxo

O aviso de retomada da sessão (`tools/retomada.py`) passa a mostrar `Etapa` e `Etapas puladas` quando o plano os tem. O roteiro (`skills/implementation-workflow/SKILL.md`, seção 0) manda a tarefa da fila rodar o comando a cada etapa e não escrever o campo à mão. `docs/architecture.md` registra os campos novos no contrato do cabeçalho do plano.

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- A regra vale só na tarefa da fila: a issue fala da fila, e a sessão acompanhada não ganha custo novo. O comando funciona em qualquer plano, se alguém quiser usar.
- "Liberação" é a parada em "pode abrir" e o que vem depois dela (PR, revisão, merge).
- No `gerente.json`, a chave `etapa` mudou de sentido (era o próximo passo, agora é o nome da lista) e o texto livre foi para `passo`. Nada fora do gerente lia a chave antiga.
- O comando é um arquivo novo e não entrou no `checks.py`, que só lê.

Achados da revisão local (5 sugestões, nenhum bloqueio):

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | o corte de 80 caracteres valia para o andamento inteiro e tirava o próximo passo do quadro com muitas puladas | aceito | só o próximo passo é cortado, com teste |
| 1.2 | a etapa não é gravada durante o turno em plano sem `Estado` | descartado | já era assim para o quadro; plano sem `Estado` não é plano válido e o fim do turno grava a etapa |
| 1.3 | o plano é regravado sem arquivo temporário | descartado | leitura cortada só no meio do turno, corrigida na leitura seguinte em 5 s; trocar o arquivo falha no Windows com leitor aberto |
| 1.4 | a linha `Etapa` no modelo do plano ficaria parada fora da fila | aceito | linha tirada do modelo; o comando a põe, com teste |
| 1.5 | a leitura por linhas quebra em separador Unicode | descartado | o leitor do cabeçalho quebra do mesmo jeito e a regravação mantém os outros bytes |

### Acompanhamento

- Situação da fila em JSON (#132) e passos de cada etapa com relato (#131): são as outras tarefas do epic #133.
- O bloco "Etapas" do relatório de parada segue como está.

## O que sustenta isso

Escopo tirado do diff: `tools/etapa.py` (novo), `tools/gerente.py`, `tools/retomada.py`, o roteiro e `docs/architecture.md`; 7 arquivos, 389 linhas a mais e 25 a menos.

- `python -m unittest test_gerente test_portao test_avalia_terminadas test_verifica`, antes da revisão: 226 testes, OK, 1 pulado, 682 s.
- `python -m unittest test_etapa test_gerente.Quadro test_gerente.Resumo test_retomada`, depois das correções da revisão: 69 testes, OK, 122 s. Entre eles, os 19 do `test_etapa.py` (novo) e 6 novos do gerente.
- Cada critério da issue tem teste pela entrada do comando: lista na ordem, recusa de nome de fora sem gravar, marca de pulada (avançar, voltar, entrar, repetir), plano antigo no comando e no gerente.
- `python -m ruff check .`: limpo (versão local 0.15.4; o CI usa 0.17.6).
- `python tools/verifica.py`: ok, 12 componentes.
- `claude plugin validate .`: passou, com os avisos já aceitos.
- `checks.py seguranca`: não pede revisão de segurança.

Não rodou:

- a suíte inteira (passa de 40 minutos nesta máquina; fica para o CI);
- os 226 testes de novo depois do segundo commit: só as classes do gerente tocadas pela correção;
- uma fila de verdade com o comando: a versão instalada do plugin ainda não o tem;
- lint de JavaScript: nenhum arquivo JavaScript mudou.

## Para colar (apêndice)

```markdown
Closes #130

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- A regra de gravar a etapa vale só na tarefa da fila; a sessão acompanhada não ganha custo novo.
- "Liberação" é a parada em "pode abrir" e o que vem depois dela.
- No `gerente.json`, `etapa` passa a ser o nome da lista (ou vazio), `puladas` a lista das puladas, e o texto livre do próximo passo foi para `passo`. Nada fora do gerente lia a chave antiga.
- Revisão local, 5 sugestões: aceitas a do corte que tirava o próximo passo do quadro e a da linha `Etapa` no modelo do plano; mantidas como estão a gravação sem arquivo temporário, a etapa em plano sem `Estado` e a quebra de linha por separador Unicode (motivos na evidência).

## O que muda

- `tools/etapa.py <nome>` grava no cabeçalho do plano a etapa da tarefa, de uma lista fixa (Plano, Código, Testes, Verificação, Revisão, Evidência e Liberação), recusa nome de fora e marca a etapa pulada.
- O motor da fila guarda `etapa`, `puladas` e `passo` de cada tarefa e mostra a etapa no quadro; plano antigo, sem etapa, é lido como antes.
- A retomada mostra os dois campos; o roteiro manda a tarefa da fila rodar o comando a cada etapa.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `test_gerente`, `test_portao`, `test_avalia_terminadas` e `test_verifica`: 226 testes, OK, 1 pulado.
- Depois das correções da revisão, `test_etapa`, `test_retomada` e as classes tocadas do gerente: 69 testes, OK.
- `ruff check .`, `tools/verifica.py` e `claude plugin validate .` sem erro.
- Não rodou: a suíte inteira (fica para o CI) e uma fila de verdade com o comando.

## Acompanhamento

- Situação da fila em JSON (#132) e passos de cada etapa (#131), as outras tarefas do epic #133.

## Pendências

- [ ] conferência · agente · com a versão que trouxer esta mudança instalada, rodar uma tarefa pela fila e conferir que o `gerente.json` traz `etapa` e `puladas` · depois da liberação

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
