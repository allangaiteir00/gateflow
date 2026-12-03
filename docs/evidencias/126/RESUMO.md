# Evidência da issue #126 · várias filas ao mesmo tempo no mesmo projeto

- Issue: #126, "Fila: várias filas ao mesmo tempo no mesmo projeto, sem uma influenciar a outra"
- Branch: `feat/126-varias-filas`, saída da `develop`
- Commits: `998fbb0` (a entrega) e `79804c6` (correções da revisão local)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

Nada a decidir além de abrir a PR ou pedir mudança. Nenhuma lição nova para `docs/licoes.md`.

Vale ler antes de responder as duas definições que a issue pedia (seção "Decisões tomadas"): quem abre a tarefa pedida em duas filas e como vale o limite entre filas.

## O que foi feito

### Uma pasta por fila

Antes havia um registro só por projeto (`gateflow/fila.json` e `gateflow/gerente.json` na pasta comum do git). Agora cada fila tem a própria pasta, `gateflow/filas/<nome>/`, com o registro (escopo, limite, base, sessões abertas), o estado do programa (turnos, gasto, avisos já mostrados, acompanhamento) e as próprias travas. O que é por tarefa continua por tarefa: o worktree `fila-<n>`, a pasta `temp/fila/<n>/`, os turnos e a marca do "pode abrir".

### Como o dev usa

- `inicia <escopo>` com um escopo que nenhuma fila tem **cria uma fila nova**, com o menor número livre (`1`, `2`, ...) ou com o nome dado em `--fila <nome>`. As filas que já existem não são lidas para escrita nem alteradas.
- `inicia` com exatamente o escopo de uma fila existente regrava essa fila, como antes: é assim que se trocam teto, modelo e limite, e repetir o comando não cria uma fila a mais.
- Toda saída traz a linha nova `fila: <nome>` antes do resumo, e o título passa a ser `<emoji> · fila <nome> · ...`.
- Com uma fila só, nada muda no uso: os comandos sem `--fila` vão para ela. Com mais de uma, o programa sem subcomando lista as filas (nome, escopo e se o acompanhamento roda), sem ler o GitHub, e os comandos sem número de tarefa pedem `--fila`.
- Comando com número de tarefa (`responde`, `abrir`, `sessao`, `limpa`, `libera`) acha sozinho a fila que abriu a tarefa. Por isso o `abrir <n>` não ganhou opção nova e o portão segue lendo a mesma linha.
- `encerra` apaga a pasta da fila encerrada, e o número volta a ficar livre. Fica guardada, sem escopo, só a fila que ainda tem worktree mantido, até o `limpa <n>`.
- O texto do comando `/gateflow:fila` agora diz que cada chat cuida de uma fila e leva `--fila <nome>` em todo subcomando depois do `inicia`.

### Isolamento

O acompanhamento é por fila: o de uma não recusa o da outra. Parada, falha ao abrir, resposta e encerramento gravam só na pasta da própria fila. Um registro corrompido numa fila dá erro só para quem a escolher; as outras seguem funcionando.

### A fila da versão anterior

No primeiro comando depois de atualizar, o registro antigo é movido para `filas/1/` e a fila continua de onde estava. Se um acompanhamento da versão anterior ainda estiver vivo, o programa recusa e pede para esperá-lo sair, porque ele regravaria os arquivos antigos. O portão ainda lê o registro antigo enquanto não houver nenhuma fila no formato novo.

## Decisões e desvios

### Desvios

Nenhum desvio do que a issue pedia.

### Decisões tomadas

- **Mesma tarefa em duas filas:** é aceita nas duas, e só uma a abre: a que já tem sessão para ela ou, sem sessão, a fila criada primeiro. Na outra ela aparece como `esperando · na fila <nome>, que a abre`, depois como em andamento (`aberta pela fila <nome>`), e conta como entregue nas duas quando o merge entra. A reserva passa por uma trava comum às filas, para duas não abrirem a mesma tarefa no mesmo instante.
- **Limite entre filas:** o limite é de cada fila. Conta as tarefas do escopo dela que estão em andamento, abertas por quem for; tarefa que só está em outra fila não conta. Com duas filas de limite 5, podem rodar até 10 tarefas. A perda: não há um teto do projeto inteiro (ficou em Acompanhamento).
- **Conferência de pendência da mesma PR** roda uma vez só, pela fila que a reservou primeiro; a anotação fica em `filas/conferencias.json` e vale mesmo depois de a fila ser apagada.
- **Mudou para quem já usa:** a saída ganhou a linha `fila: <nome>` e o título ganhou o nome da fila; `encerra` passou a apagar a pasta da fila (antes ela ficava com escopo vazio); escopo novo não substitui mais a fila gravada.
- **Mudança sobre o plano:** o plano dizia recusar o `inicia` repetido com o mesmo escopo; ficou regravando a fila, porque é o uso de hoje para trocar opções.

Revisão local (`/code-review` no Sonnet, 5 sugestões, nenhum impeditivo):

| Achado | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | a fila que perde a disputa pela mesma tarefa registrava falha de abertura sem dizer a causa | aceito | a recusa por a tarefa ser de outra fila deixou de contar como falha |
| 1.2 | a conferência de pendência podia repetir depois que a fila que a enviou fosse apagada | aceito | a fila que envia fica anotada em `filas/conferencias.json`, com teste |
| 1.3 | dois `inicia` simultâneos com o mesmo escopo criam duas filas | descartado | a checagem dentro da trava não resolve, porque o escopo só é gravado depois da leitura do GitHub; a segunda fila só espera e conclui quando a primeira entrega |
| 1.4 | o portão considerava o `gerente.json` antigo mesmo com fila já migrada | aceito | o arquivo antigo só vale quando não há nenhuma fila no formato novo |
| 1.5 | parágrafo do README sobre várias filas longo e repetido | aceito | encurtado; o detalhe fica em `docs/architecture.md` |

### Acompanhamento

Fora de escopo, de propósito: limite somando todas as filas do projeto; mover tarefa de uma fila para outra; renomear fila; impedir que dois `inicia` simultâneos com o mesmo escopo criem duas filas (achado 1.3).

A PR #125 (relatório da parada com o resultado de cada etapa, issue #109) mexe nos mesmos arquivos (`tools/gerente.py`, `commands/fila.md`, `README.md`, `docs/architecture.md`): a que entrar depois precisa atualizar a branch.

## O que sustenta isso

Escopo tirado do diff: `tools/fila.py`, `tools/gerente.py`, `tools/portao.py` e os três arquivos de teste deles, mais três textos.

- `python -m unittest test_fila` (em `tools/tests`): 94 testes, OK, 174 s. Nove são novos (`VariasFilas`): fila nova não muda a existente, pedido sem nome com duas filas, mesma tarefa aberta pela mais antiga, quem já tem sessão fica com a tarefa, limite por fila, tarefa das duas contando nas duas, registro ilegível isolado, migração e migração segurada por acompanhamento antigo vivo.
- `python -m unittest test_gerente`: 95 testes (1 pulado), OK, 301 s, rodada depois das correções da revisão. Doze são novos (`VariasFilas`): fila nova não altera a existente, `inicia` repetido, resumo e título próprios e lista de filas, acompanhamento por fila, resposta que vai para a fila da tarefa, falha ao abrir isolada, encerramento que apaga só a própria fila, mesma tarefa aberta por uma só e entregue nas duas, tarefa esperando a fila mais antiga, limite por fila, conferência da mesma PR numa fila só e migração.
- `python -m unittest test_portao`: 67 testes, OK, 224 s, antes das correções da revisão; depois delas, a classe do `abrir` (que a correção tocou) rodou de novo e passou. Dois são novos: a tarefa achada na fila que a abriu, com a base dessa fila, e o registro da versão anterior.
- `ruff check .`: sem erros. `python tools/verifica.py`: ok. `claude plugin validate .`: passou (com os avisos que já existiam).

Depois do "pode abrir" (03/12), com a `develop` atual dentro da branch (merge `6286c6b`, dois conflitos de texto resolvidos ficando com as duas mudanças):

- A suíte inteira (`python -m unittest` em `tools/tests`): 738 testes, 1 pulado, OK, 1078 s. Dentro dela, `test_gerente` passou a 101 testes.
- Duas filas com sessões reais do Claude, com o sim do dev: num repositório descartável, com GitHub inventado, `inicia 1` e `inicia 10` abriram uma sessão real cada (`claude -p`, modelo Haiku, teto de US$ 0,20). Cada sessão parou por não achar a issue, e cada parada apareceu só na própria fila, com `fila: <nome>`, resumo e título próprios; ver a fila 1 não mudou o registro da fila 2; o programa sem subcomando listou as duas. Gasto: perto de US$ 0,02 por rodada, duas rodadas. O roteiro ficou em `temp/`, fora do repositório.

O que não foi rodado:

- Os testes rodaram em Python 3.14, o desta máquina (não há 3.11 instalado); o CI usa 3.11.
- O chat da fila no app, com o comando `/gateflow:fila` conduzindo duas filas: não foi exercitado.
- Cobertura do diff não foi medida.

## Para colar (apêndice)

```markdown
Closes #126

## Decisões e desvios

### Desvios

Nenhum.

### Decisões tomadas

- Mesma tarefa em duas filas: aceita nas duas, aberta só por uma (a que já tem sessão para ela ou, sem sessão, a fila criada primeiro). Na outra aparece esperando, depois em andamento, e conta como entregue nas duas.
- Limite entre filas: é de cada fila e conta as tarefas do escopo dela em andamento, abertas por quem for. Não há teto do projeto inteiro.
- Conferência de pendência da mesma PR roda uma vez só, pela fila que a reservou primeiro.
- `inicia` com exatamente o escopo de uma fila existente regrava essa fila (troca de opções); com escopo novo, cria outra.
- Muda para quem já usa: a saída ganhou a linha `fila: <nome>`, o título ganhou o nome da fila e o `encerra` apaga a pasta da fila encerrada.
- Revisão local (`/code-review`, 5 sugestões): quatro aceitas e corrigidas; descartada a de dois `inicia` simultâneos com o mesmo escopo criarem duas filas, porque a correção proposta não resolve e a segunda fila só espera a primeira.

## O que muda

- Cada fila tem a própria pasta em `<pasta comum do git>/gateflow/filas/<nome>/`, com registro, estado, acompanhamento, título e resumo próprios.
- `--fila <nome>` em `gerente.py` e `fila.py`; sem ele, vale a única fila com escopo, e o comando com número de tarefa acha a fila que a abriu. Com mais de uma fila, o programa sem subcomando as lista.
- A fila da versão anterior vira a fila `1` no primeiro comando.
- `portao.py` procura a tarefa do `abrir` na fila que a abriu.
- `commands/fila.md`, `README.md` e `docs/architecture.md` atualizados.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `test_fila`: 94 testes, OK (9 novos).
- `test_gerente`: 101 testes, 1 pulado, OK (12 novos).
- `test_portao`: 67 testes, OK (2 novos).
- `ruff check .`, `python tools/verifica.py` e `claude plugin validate .`: ok.
- Suíte inteira, já com a `develop` atual na branch: 738 testes, 1 pulado, OK.
- Duas filas com sessões reais do Claude, em repositório descartável: cada parada apareceu só na própria fila.
- Não rodado: Python 3.11 local (rodou em 3.14) e o chat da fila no app.

## Acompanhamento

- Limite somando todas as filas do projeto, mover tarefa entre filas e renomear fila ficaram fora.
- Dois `inicia` simultâneos com o mesmo escopo ainda criam duas filas.
- A PR #125 (relatório da parada com as etapas) entrou antes: a branch já tem a `develop` atual.

## Pendências

Nenhuma

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
