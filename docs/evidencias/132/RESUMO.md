# Evidência da issue #132 · situação de todas as filas em JSON

- Issue: #132, "Motor: situação de todas as filas em JSON"
- Branch: `feat/132-situacao-em-json`, saída da `develop` com a ponta da PR #140 (issue #130, etapa de lista fixa) recebida por merge
- Commits desta branch: `401a129` (o comando), `2b87e7e` (correções da revisão local), `bebb56b` (ajuste de um teste antigo)
- Estado: aprovada para abrir a PR; a `develop` com a PR #140 mergeada foi trazida para a branch (`7910fe9`)

## O que falta você decidir

Abrir a PR ou pedir mudança.

Sem lição proposta: o que esta tarefa mostrou (rodar o comando novo contra a fila real revela casos que o teste não monta) já é o que o roteiro pede.

## O que foi feito

### O comando
`python tools/gerente.py situacao --json` imprime, de uma vez, a situação de todas as filas do projeto; com `--fila <nome>`, só a dela. Cada fila traz limite, teto, se há acompanhamento rodando, se pode encerrar e a hora da última leitura do GitHub. Cada tarefa traz número, título, estado, etapa, etapas puladas, motivo, gasto, teto, minutos, última fala e PR. `passos` e `relato` saem vazios: quem os grava é a issue #131.

O estado é sempre um de oito: `rodando`, `esperando`, `perguntou`, `liberar`, `parou`, `pr_aberta`, `sua`, `entregue`.

O comando só lê arquivos do disco. Não consulta o GitHub, não chama modelo, não grava nada e não migra a fila antiga. Sem `--json` ele recusa, para a saída de texto ficar livre para depois.

### De onde vem o que é do GitHub
Título, entrega, PR, espera de outra tarefa e "pode encerrar" passam a ser gravados em `leitura.json`, na pasta da fila, por quem já lê o GitHub: o quadro que fecha todo comando e cada volta do `acompanha`. O `situacao` só lê esse arquivo e devolve a hora em que ele foi gravado no campo `leitura`. Sem leitura gravada, `leitura`, `pode_encerrar`, `titulo` e `pr` saem `null`.

### O que mudou no que já existia
O `acompanha` grava a leitura a cada volta. A saída de texto que o chat da fila lê não mudou.

### Documentação
`docs/situacao.md` descreve o formato, a origem de cada dado, os oito estados e a regra da versão (`versao` é 1; sobe quando campo muda de nome, tipo ou sentido). `docs/architecture.md` ganhou duas linhas: a saída como contrato e o `leitura.json`.

## Decisões e desvios

### Desvios
- **Campos além do exemplo do painel.** A issue toma o exemplo do repositório do painel como base. Entreguei dois campos a mais: `leitura` em cada fila (a issue pede que a saída diga quando a leitura foi feita) e `ilegiveis` no topo (fila cujo arquivo não deu para ler). Campo novo não quebra quem lê.
- **`pr` como objeto.** O exemplo só mostra `null`. Entreguei `{"numero", "url"}` ou `null`.

### Decisões tomadas
- **Arquivo à parte para a leitura.** Chave nova no `gerente.json` faria a versão anterior do plugin recusar o arquivo; por isso `leitura.json`.
- **Fila antiga lida sem migrar.** A fila única de antes das filas com nome sai como a fila `1`, lida de onde está. Sem isso, a fila real deste projeto, que roda pela versão instalada, saía vazia.
- **Entregue sem leitura.** Sem leitura gravada, a tarefa com a marca de entregue no arquivo da fila sai `entregue`, não `parou`.
- **Etapa e última fala da tarefa rodando** são lidas na hora, do plano e da saída do turno. A última fala só aparece em `rodando`, cortada em 300 caracteres.

### Revisão local
Um subagente revisou o diff do primeiro commit. Seis achados:

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | Registro de turno gravado pela metade tirava a fila inteira da saída | aceito | leitura tolerante e teste |
| 1.2 | O `acompanha` calculava a situação duas vezes por volta | aceito | calculada uma vez e reusada |
| 1.3 | Falha ao gravar `leitura.json` derrubava o `acompanha` | aceito | erro de escrita ignorado; o painel fica com a leitura anterior |
| 1.4 | PR da branch liberada sem `Closes` não aparecia | aceito | a leitura usa também a PR da branch, com teste |
| 1.5 | Unir as tarefas da leitura com as do arquivo da fila | descartado | o arquivo da fila guarda tarefas de escopos antigos; todo comando que abre tarefa regrava a leitura |
| 1.6 | Turno morto, sem `acompanha`, continua `rodando` | descartado | só o `acompanha` colhe turno e o `situacao` não altera a fila; está em `docs/situacao.md` |

O projeto não tem revisão por IA no CI: essa revisão local é a única.

### Acompanhamento
- Turno que morreu sem `acompanha` rodando aparece como `rodando`, com os minutos crescendo, até alguém acompanhar a fila. `acompanhando: false` é o sinal de que o estado pode estar atrasado.
- `passos` e `relato` ficam vazios até a issue #131.
- O exemplo no repositório do painel ainda não tem `leitura`, `ilegiveis` nem o formato de `pr`.

## O que sustenta isso

Escopo tirado do diff: `tools/gerente.py`, o teste dele e documentação.

- **Testes do motor e da leitura do GitHub**, no código final: `python -m unittest -v test_gerente test_fila`, 217 testes em 615 s. 215 passaram, 1 foi pulado (a máquina não deixa criar link) e 1 deu erro: o teste da migração da fila antiga apagava a pasta da fila, que agora tem o `leitura.json`. O teste foi ajustado e a classe dele rodou de novo: 12 de 12.
- **Testes novos**: classe `Situacao`, 13 testes em 85 s, todos passam. Cada chamada de teste confere que não houve chamada ao GitHub, nem turno novo, nem arquivo da fila alterado, e que todo estado é da lista.
- **Lint**: `python -m ruff check .`, sem erro.
- **Conferência do plugin**: `python tools/verifica.py`, "ok: gateflow 0.13.0, 12 componentes".
- **Fila real deste projeto**: 1 fila, 18 tarefas (16 entregues, 2 rodando), nenhuma ilegível. A chamada levou de 0,36 a 0,49 s, medida antes das correções da revisão; depois delas rodou de novo com o mesmo resultado, sem nova medição de tempo.

Depois de trazer a `develop` atualizada: classes `Situacao` e `VariasFilas`, 25 testes em 126 s, todos passam; lint e conferência do plugin sem erro.

Não foi rodado:
- A suíte inteira (passa de 40 minutos; rodei os dois arquivos que o diff toca).
- A rodada completa depois do ajuste do teste da migração: só a classe dele.
- O painel lendo a saída: é outro repositório.
- `claude plugin validate .`: o diff não toca manifesto nem componente.
- Cobertura do diff: o projeto não mede.

## Para colar (apêndice)

```markdown
Closes #132

Dependia da #130 (etapa de lista fixa, PR #140), que já foi mergeada na `develop`; esta branch está atualizada com ela. Não espera outra PR.

## Decisões e desvios

### Desvios
- Dois campos além do exemplo do painel: `leitura` em cada fila (a hora da última leitura do GitHub, que a issue pede) e `ilegiveis` no topo (fila cujo arquivo não deu para ler).
- `pr` é `{"numero", "url"}` ou `null`; o exemplo só mostrava `null`.

### Decisões tomadas
- O que vem do GitHub fica em `leitura.json`, à parte: chave nova no `gerente.json` faria a versão anterior do plugin recusar o arquivo.
- A fila única antiga, ainda não migrada, sai como a fila `1`, lida de onde está, sem migrar.
- Sem leitura gravada, a tarefa com a marca de entregue sai `entregue`.
- Etapa e última fala da tarefa rodando são lidas na hora, do plano e da saída do turno.
- Revisão local, seis achados. Corrigidos: turno gravado pela metade tirava a fila da saída; o `acompanha` calculava a situação duas vezes por volta; falha ao gravar a leitura derrubava o `acompanha`; PR da branch liberada sem `Closes` não aparecia. Mantidos como estão: unir as tarefas da leitura com as do arquivo da fila (ele guarda tarefas de escopos antigos) e o turno morto sem `acompanha` continuar `rodando` (o comando não altera a fila).

## O que muda
- `python tools/gerente.py situacao --json`: a situação de todas as filas do projeto, ou de uma com `--fila`. Só lê o disco: sem GitHub, sem modelo, sem gravar.
- Cada fila: limite, teto, acompanhamento, pode encerrar e hora da leitura. Cada tarefa: número, título, estado (um de oito), etapa, etapas puladas, motivo, gasto, teto, minutos, última fala e PR. `passos` e `relato` vazios.
- O quadro de todo comando e cada volta do `acompanha` gravam `leitura.json` na pasta da fila.
- `docs/situacao.md`: o formato, versão 1.

## Como foi testado
- `python -m unittest -v test_gerente test_fila`: 217 testes em 615 s; 215 passaram, 1 pulado (a máquina não cria link) e 1 erro num teste antigo da migração, que apagava a pasta da fila e agora encontra o `leitura.json`. Teste ajustado; a classe dele rodou de novo, 12 de 12.
- 13 testes novos (`Situacao`), que conferem em cada chamada que não houve chamada ao GitHub, turno novo nem arquivo alterado.
- `python -m ruff check .` e `python tools/verifica.py`: sem erro.
- Na fila real deste projeto: 18 tarefas, chamada em menos de 0,5 s.
- Não rodou: a suíte inteira (passa de 40 minutos) e o painel lendo a saída.

## Acompanhamento
- Turno que morreu sem `acompanha` rodando aparece `rodando` até alguém acompanhar a fila; `acompanhando: false` avisa.
- `passos` e `relato` são da #131.

## Pendências
- [ ] ação do dev · dev · ajustar o exemplo da situação no repositório do painel com `leitura`, `ilegiveis` e o formato de `pr`
- [ ] conferência · agente · rodar `situacao --json` na fila real e conferir estados e hora da leitura, depois de a versão com esta mudança ser liberada e instalada

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
