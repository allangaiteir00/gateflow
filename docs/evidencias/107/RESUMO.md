# Evidência da issue #107 · fila: estado e etapa de cada tarefa visíveis durante o turno

- Issue: #107, que também corrige a causa do sinal da #100 (`titulo-sem-estado`, etiqueta `confirmado`)
- Branch: `feat/107-quadro-da-fila`, a partir da `origin/develop`
- Commits desta branch: `8bff69f` (quadro e parada do turno), `2860da6` (sinal e textos), `54a18c8` (correções da revisão local), `69eb16d` (teste do catálogo)
- Estado: PR aberta contra a `develop`

## O que falta você decidir

Nada a decidir.

Lição gravada em `docs/licoes.md`:

- Chave nova na conversa que o `evaluate` entrega ao `sinais.py`: o `test_registro.py` monta essa conversa à mão e quebra com `KeyError`; rode-o junto com o `test_evaluate.py` (#107)

## O que foi feito

### O quadro: uma linha por tarefa rodando

Antes, com tarefas no meio do turno, a fila só dizia `rodando: #2, #3`. Agora, abaixo dessa linha, sai uma linha por tarefa com o estado e a etapa que a própria tarefa gravou no cabeçalho do plano (`Estado` e `Próximo passo`), há quanto tempo o turno roda e o atalho para parar:

```
fila gravada: #1 · acompanhamento parado
rodando: #2
  #2 · 🔵 Coding · rodar os testes · há 0 min · parar e abrir a sessão: `sessao 2 --para`
continuar: rode `acompanha`
título: 🔵 · fila · 1 rodando, 0 com você
```

O programa lê só o arquivo do plano: não lê conversa e não chama modelo. Tarefa que ainda não gravou o plano sai como `sem plano ainda`; plano sem `Próximo passo` sai só com o estado. O texto do plano é dado da sessão da tarefa: sai com até 80 caracteres por campo e sem caractere de controle.

O quadro sai em toda saída do programa que já mostrava o `rodando:`. Para ver a qualquer momento, basta o programa sem subcomando (no chat da fila, perguntar como está).

### O acompanhamento volta quando o estado muda

O `acompanha` passa a olhar o plano de cada tarefa rodando a cada 5 segundos. Quando o `Estado` muda no meio do turno (por exemplo de ⚪ Planning para 🔵 Coding), ele imprime `#2 passou a 🔵 Coding`, mostra o quadro e termina, o que acorda o chat da fila. O primeiro estado visto em cada turno e a troca só de etapa não acordam: cada volta custa um turno do chat.

### Parar a tarefa que está rodando

`sessao <n>` continua recusando com turno rodando, e a recusa agora aponta a saída: `sessao <n> --para` interrompe o turno, fecha-o e deixa a tarefa com você, com os comandos de abrir a sessão. A saída avisa que o gasto do turno interrompido não entra na conta da tarefa (o Claude Code só informa o custo no evento final do turno, que o turno interrompido não emite).

### O sinal `titulo-sem-estado` deixa de acusar a tarefa da fila

A sessão `claude -p`, que é toda tarefa da fila, não tem a ferramenta de título. O sinal disparava nelas sempre, cobrando uma chamada impossível. Agora a conversa em que todo evento veio do `claude -p` não é medida por esse sinal; se a mesma conversa for retomada no app, volta a ser medida.

### Textos

- `commands/fila.md`: o chat repassa o quadro como veio; "como está?" roda o programa sem subcomando; parar é `sessao <n> --para`.
- `skills/implementation-workflow/SKILL.md` (seção 0) e `commands/start.md` (§3): sem a ferramenta de título, o estado vai só no plano, e na fila o `Próximo passo` muda a cada etapa.
- `README.md`, `docs/architecture.md` (contratos da saída do gerente e do cabeçalho do plano) e nota na decisão 0008.

### Bug: reprodução, causa e prova

Reprodução, antes de editar:

1. Tarefa com turno rodando e plano em `🔵 Coding`: a saída do `gerente.py` trazia só `rodando: #2`.
2. `python tools/evaluate.py --sessao <sessão desta tarefa, rodada pela fila>`: `titulo-sem-estado` disparado (`conversas_de_tarefa 1, sem_titulo 1`).

Causa: `tools/gerente.py` só lia o plano em `colhe_tarefa`, no fim do turno, e `mostra` imprimia só os números de quem rodava; `tools/sinais.py` (`_titulo`) disparava com zero troca de título sem saber se a conversa tinha a ferramenta, porque `tools/evaluate.py` não levava essa informação.

Testes antes da correção (`python -m unittest`, 7 testes):

```
FAIL: test_acompanhamento_volta_quando_o_estado_muda_no_meio_do_turno (test_gerente.Quadro...)
AssertionError: 3600 not less than 3600 : o acompanhamento não voltou
FAIL: test_cada_tarefa_rodando_sai_com_o_estado_e_a_etapa_do_plano (test_gerente.Quadro...)
AssertionError: Regex didn't match: '(?m)^  #2 · 🔵 Coding · rodar os testes · há \\d+ min · ...' not found in 'fila gravada: #1 · acompanhamento parado\nrodando: #2, #3\ncontinuar: rode `acompanha`...
FAIL: test_plano_sem_etapa_ou_com_texto_de_controle_nao_quebra_a_linha (test_gerente.Quadro...)
FAIL: test_sessao_para_o_turno_que_roda_e_entrega_a_tarefa_ao_dev (test_gerente.Quadro...)
AssertionError: 1 != 0 : #2 está com um turno rodando; espere a próxima parada para abrir a sessão
FAIL: test_conversa_sem_a_ferramenta_de_titulo_nao_dispara (test_evaluate.Sinais...)
AssertionError: 'disparado' != 'nao_disparado'
Ran 7 tests in 30.381s
FAILED (failures=5)
```

Depois da correção (`python -m unittest test_gerente.Quadro test_evaluate.Sinais`):

```
Ran 32 tests in 24.155s

OK
```

Depois da revisão local, a linha esperada do quadro e o teste da parada passaram a usar `sessao <n> --para`; nenhuma conferência foi afrouxada. As duas reproduções, refeitas: o quadro sai como no exemplo acima, e o `evaluate` da mesma sessão responde `Sinais de problema: nenhum.`

## Decisões e desvios

### Desvios

- **Atalho do quadro.** A issue pedia o atalho `sessao <n>`. Entregue: `sessao <n> --para`. Motivo: o `sessao <n>` puro é o que o chat roda quando você só quer abrir a sessão; se ele também interrompesse, um pedido desses derrubaria o trabalho em andamento (achado 1.2 da revisão local).
- **Caso de eval do texto de regra.** A issue aceitava teste ou caso de eval. O texto novo (gravar a etapa no plano) é comportamento do modelo e não foi provado por eval: exige WSL2 e passa do teto de US$ 1 por conferência. A prova entregue é de script, por teste.

### Decisões tomadas

- A etapa é o `Próximo passo` do plano: o campo já existe e já é lido; campo novo mudaria o contrato do plano.
- O acompanhamento só acorda o chat quando o `Estado` muda, não a cada etapa.
- O estado guardado é zerado a cada turno, para o que o turno anterior deixou não contar como mudança.
- Conversa só de `claude -p` não é medida pelo `titulo-sem-estado`, em vez de mudar a regra do título.

Revisão local (`code-review medium`, subagente Sonnet), 5 achados:

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | o gasto do turno parado pelo `sessao` some da conta da tarefa | aceito | o custo só vem no evento final, que o turno parado não emite; a saída do `sessao --para` diz que o gasto dele não entra na conta |
| 1.2 | `sessao` interrompia o turno rodando sem confirmação | aceito | sem `--para` o `sessao` volta a recusar; o quadro e o `fila.md` mostram `sessao <n> --para` |
| 1.3 | o estado guardado sobrevivia entre turnos e o primeiro do turno seguinte saía como mudança | aceito | o início de cada turno zera o estado guardado |
| 1.4 | `do_plano` só trata `OSError`; outra exceção derrubaria o `acompanha` | descartado | a leitura do plano decodifica com substituição e não converte valores: só o acesso ao arquivo falha |
| 1.5 | a regra do estado no plano repetida em `start.md` e no workflow | aceito | `start.md` ficou só com a remissão à seção 0 do workflow |

### Acompanhamento

- O `evaluate` continua mostrando "sem estado" no tempo por estado das conversas `claude -p`; ler o estado do plano na transcrição fica fora desta tarefa.
- O gasto do turno interrompido por `sessao <n> --para` não é contado; a saída avisa.
- Versão e CHANGELOG ficam para a liberação.

## O que sustenta isso

- Escopo do diff: `tools/gerente.py`, `tools/evaluate.py`, `tools/sinais.py`, os testes deles e textos. Rodada: `python -m unittest test_gerente test_evaluate test_registro test_avalia_terminadas test_retomada`, 335 testes em 432 s, com 1 erro (`test_registro`, que monta a conversa à mão e não tinha a chave nova). Corrigido o teste, `python -m unittest test_registro test_avalia_terminadas`: 72 testes em 38,5 s, OK; `test_gerente.Quadro test_evaluate.Sinais`: 32 testes em 24,2 s, OK.
- `ruff check .`: sem achados.
- `python tools/verifica.py`: `ok: gateflow 0.11.0, 12 componentes`.
- `claude plugin validate .`: passou, com o aviso que já existia (o `CLAUDE.md` na raiz não é carregado como contexto do plugin).
- `checks.py seguranca --base origin/develop`: "não pede".
- **Não rodou:** a suíte inteira (passa de 40 minutos nesta máquina; fica para o CI); caso de eval do texto de regra (ver Desvios); a rodada completa de `test_gerente` e `test_evaluate` não foi repetida depois do último commit, que só mexeu em `test_registro.py`.

## Para colar (apêndice)

```markdown
Closes #107

## Decisões e desvios

### Desvios

- O atalho do quadro é `sessao <n> --para`, não o `sessao <n>` que a issue cita: o `sessao <n>` puro é o pedido de abrir a sessão e continua recusando com turno rodando, para não derrubar trabalho por engano.
- O texto novo de regra (gravar a etapa no plano) não foi provado por caso de eval: exige WSL2 e passa do teto de US$ 1 por conferência. A prova é por teste de script, que falha sem a correção.

### Decisões tomadas

- A etapa do quadro é o `Próximo passo` do plano, sem campo novo no cabeçalho.
- O `acompanha` só acorda o chat quando o `Estado` de uma tarefa muda no meio do turno; a troca só de etapa aparece no quadro, sem acordar.
- Conversa só de `claude -p` não é medida pelo sinal `titulo-sem-estado`: a ferramenta de título não existe ali.
- Revisão local (`code-review medium`): 5 achados, 4 aceitos e corrigidos, 1 descartado (a leitura do plano não lança outra exceção além da de acesso ao arquivo).

## O que muda

- Fila: abaixo de `rodando:`, uma linha por tarefa com o estado e a etapa lidos do plano, o tempo do turno e o atalho `sessao <n> --para`. Sem ler conversa e sem modelo.
- `acompanha` volta ao chat quando o estado de uma tarefa muda no meio do turno (`#n passou a <estado>`).
- `sessao <n> --para` interrompe o turno que roda e deixa a tarefa com o dev; a saída avisa que o gasto desse turno não entra na conta.
- O sinal `titulo-sem-estado` (#100) não mede a conversa que só rodou em `claude -p`.
- Textos: `commands/fila.md`, `commands/start.md`, `implementation-workflow` (seção 0), `README.md`, `docs/architecture.md` e nota na decisão 0008.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- Testes novos em `tools/tests/test_gerente.py` (classe `Quadro`) e `tools/tests/test_evaluate.py`, que falhavam antes da correção (5 falhas em 7) e passam com ela.
- `python -m unittest test_gerente test_evaluate test_registro test_avalia_terminadas test_retomada`, `ruff check .`, `python tools/verifica.py` e `claude plugin validate .`.
- A suíte inteira fica para o CI.

## Acompanhamento

- Tempo por estado no `evaluate` para conversa `claude -p` (ler o estado do plano): fora desta tarefa.
- O gasto do turno interrompido por `sessao <n> --para` não é contado.

## Pendências

- [ ] conferência · agente · na primeira tarefa rodada pela fila com a versão que levar esta correção, rodar o `evaluate` e conferir que `titulo-sem-estado` não dispara; anotar o resultado na #100
- [ ] ação do dev · dev · na liberação que levar esta correção, rodar `python tools/registro.py --correcao titulo-sem-estado=X.Y.Z`

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
