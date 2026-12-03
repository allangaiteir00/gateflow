# Evidência da issue #131 · passos de cada etapa e relato da parada

- Issue: #131, "Motor: passos de cada etapa e relato de parada em palavras simples"
- Branch: `feat/131-passos-e-relato`, saída da `develop` com a ponta da PR #140 (issue #130, etapa de lista fixa) recebida por merge
- Commits desta branch: `980ddb1` (a entrega) e `2c302a5` (correções da revisão local)
- Estado: **PR NÃO ABERTA**

## O que falta você decidir

1. **Abrir a PR ou pedir mudança.** A PR depende da PR #140 (issue #130): o merge vai na ordem, a #140 primeiro.
2. **Gravar esta lição em `docs/licoes.md`?** Texto exato da linha (o arquivo tem 5 lições, cabe sem tirar nenhuma):
   `- Teste do programa da fila com turno falso: se o turno muda o Estado no fim, o acompanhamento encerra antes da conferência; dê ao roteiro do turno o mesmo Estado e uma parada (#131)`

## O que foi feito

### A tarefa grava os passos de cada etapa

O comando que já marcava a etapa (`tools/etapa.py`) agora aceita a lista de passos dela, em palavras simples: `etapa.py Testes --passos "Rodar os testes; Corrigir o que falhar"`. O primeiro passo fica como "fazendo" e os demais como "falta". `etapa.py passo` fecha o passo atual e abre o seguinte; depois do último, todos ficam "feito". Ao trocar de etapa, o passo que estava em andamento vira "feito" e o comando avisa quantos ficaram em "falta". Voltar a uma etapa anterior apaga os passos dela e das seguintes, para não sobrar passo velho como feito.

Limites: até 8 passos por etapa, 120 caracteres cada. As situações são só três: `feito`, `fazendo`, `falta`.

### A tarefa grava o relato ao parar

`etapa.py relato --feito … --testado … --nao-testado …` grava o que fez, o que testou e o que não testou (até 300 caracteres cada) e onde está a prova. A prova, sem `--prova`, é o `RESUMO.md` da evidência, se já existir; caminho dado vai inteiro e absoluto, e endereço de internet vai como veio. Em "pode abrir", as mesmas opções vão junto da etapa (`etapa.py Liberação --feito …`), numa chamada só.

Tudo fica em `temp/passos-<issue>.json`, ao lado do plano. O cabeçalho do plano não serve para isso: ele é lido só até 4000 bytes.

### O programa da fila guarda por tarefa

O `tools/gerente.py` lê esse arquivo a cada conferência e guarda `passos` e `relato` da tarefa no `gerente.json`, no formato combinado com o painel (`passos`: lista por etapa com `texto` e `situacao`; `relato`: `feito`, `testado`, `nao_testado`, `prova`, ou nulo). Mudança de passo nunca acorda o chat da fila: o que o chat mostra não mudou. Relato de um turno anterior não volta: só vale o gravado no turno atual. Arquivo ilegível no meio da gravação mantém o que já estava guardado.

### O fluxo manda usar

O roteiro (`skills/implementation-workflow/SKILL.md`, seção 0) ganhou uma frase na regra da etapa: 2 a 5 passos, sempre encadeados ao comando que já ia rodar. O modelo do relatório de parada (`references/parada-da-fila.md`) ganhou um item que manda gravar o relato antes do relatório. `docs/architecture.md` ganhou a linha do arquivo novo. Nenhum agente novo, nenhum programa novo.

### Quanto custa (medido nesta tarefa)

Esta sessão usou os comandos novos de verdade, dos Testes em diante. Pela transcrição:

- 8 chamadas até a Revisão, 540 caracteres de comando, todas encadeadas a um comando que já ia rodar: **nenhum turno a mais**.
- Estimativa para a tarefa inteira, com Evidência e Liberação: cerca de 400 tokens de saída, 200 de resposta lida e 260 do texto novo no roteiro. No preço do modelo desta sessão, **perto de US$ 0,03 a 0,04 por tarefa**, menos de 1% do gasto desta sessão (cerca de US$ 6 até aqui, pelo contador da sessão).
- O risco é a chamada sozinha num turno: ela relê o contexto inteiro (150 mil tokens aqui) e custa cerca de US$ 0,03 cada, o mesmo que todas as outras juntas. Por isso o roteiro manda encadear.

Vale a pena? O custo é pequeno se a regra de encadear for seguida. O ganho (o painel mostrar os passos) ainda não dá para ver: depende da #132 e do painel. A medição é de uma tarefa só, e os valores em dólar são estimativa por contagem de caracteres, não fatura.

## Decisões e desvios

### Desvios

- A issue pede que `situacao --json` entregue os campos "se a #132 já tiver entrado". A #132 está aberta e sem PR: aqui o dado fica pronto no `gerente.json` e a conferência vira pendência.
- O exemplo do painel só mostra passo com situação "feito". Entreguei as três (`feito`, `fazendo`, `falta`), porque o objetivo da issue é mostrar o que foi feito, o que está sendo feito e o que falta.

### Decisões tomadas

- Passos e relato num arquivo ao lado do plano, gravado só pelo `etapa.py`, sem programa novo.
- Mudança de passo não acorda o chat da fila.
- A `issue-auditor` não rodou: a dependência foi conferida direto e os arquivos de referência são os editados.
- O custo foi medido nesta própria sessão, que é uma tarefa real da fila.

Revisão local (5 sugestões, nenhum bloqueio):

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | O cabeçalho do plano era gravado antes dos passos: falha no meio deixava a etapa sem passos | aceito | os passos são gravados antes do cabeçalho |
| 1.2 | Gravação do arquivo de passos sem troca atômica | descartado | o programa da fila já mantém o valor guardado quando o arquivo está ilegível; a troca atômica falha no Windows com leitor aberto |
| 1.3 | O caminho da prova era cortado no limite de texto e podia ficar relativo | aceito | a prova vai inteira e absoluta; endereço de internet vai como veio |
| 1.4 | Voltar de etapa deixava passos velhos como feitos | aceito | voltar apaga os passos da etapa e das seguintes |
| 1.5 | Texto do fluxo podia ser mais curto | descartado | já está fundido à regra da etapa, numa frase |

### Acompanhamento

- O painel (repositório próprio) ainda não lê `passos` e `relato`: depende da #132.
- A cópia instalada do plugin só recebe a mudança na liberação.

## O que sustenta isso

Escopo tirado do diff: `tools/etapa.py`, `tools/gerente.py`, os testes dos dois, dois textos do fluxo e `docs/architecture.md`.

- `python -m unittest discover -s tools/tests -p test_etapa.py`: 36 testes passaram (rodado de novo depois das correções da revisão).
- `-p test_gerente.py`: 113 passaram, 1 pulado que já era pulado, antes das correções da revisão; depois delas, os 3 testes novos do programa da fila rodaram de novo e passaram (as correções não tocaram o `gerente.py`).
- `-p test_retomada.py`: 32 passaram.
- Teste de mutação à mão: 4 regras quebradas de propósito (passo durante o turno, relato velho, arquivo ilegível, troca de etapa), e em cada uma o teste falhou como devia.
- `python -m ruff check .`: limpo. `python tools/verifica.py`: ok. `claude plugin validate .`: passou.
- `checks.py seguranca --base origin/develop`: não pede revisão de segurança.

**O que não rodou e por quê:**

- A suíte inteira: passa de 40 minutos nesta máquina; rodaram os arquivos do recorte.
- `test_gerente.py` inteiro depois das correções da revisão: só os 3 testes novos.
- `situacao --json` com os campos novos: a #132 não existe ainda.
- O painel lendo os campos: fora deste repositório.
- Uma tarefa da fila seguindo a regra pelo plugin instalado: a mudança só chega à instalação na liberação. Esta sessão usou os comandos da pasta do repositório.
- Tempo dos testes: não foi medido.

## Para colar (apêndice)

```markdown
Closes #131

Depende da issue #130 (etapa de lista fixa), PR #140: esta branch já recebeu a ponta dela por merge. O merge vai na ordem, a PR #140 primeiro.

## Decisões e desvios

### Desvios

- `situacao --json` não entrega os campos novos: a #132 (o comando) está aberta e sem PR. O dado fica pronto no `gerente.json`; a conferência está nas pendências.
- O exemplo do painel só mostra passo "feito". As situações entregues são três (`feito`, `fazendo`, `falta`), que é o que o objetivo da issue pede.

### Decisões tomadas

- Passos e relato ficam em `temp/passos-<issue>.json`, ao lado do plano, gravados só pelo `tools/etapa.py`. Sem programa nem agente novo.
- Mudança de passo não acorda o chat da fila.
- Relato de turno anterior não volta: só vale o gravado no turno atual.
- Revisão local: 5 sugestões. Aceitas 3 (passos gravados antes do cabeçalho; prova inteira e absoluta; voltar de etapa apaga os passos dela e das seguintes). Descartadas 2 (troca atômica do arquivo: o programa da fila já mantém o valor guardado quando o arquivo está ilegível; texto do fluxo mais curto: já está fundido à regra da etapa).

## O que muda

- `etapa.py <etapa> --passos "a; b; c"` grava os passos da etapa; `etapa.py passo` avança; `etapa.py relato --feito … --testado … --nao-testado …` grava o relato da parada, com o caminho da prova.
- O programa da fila guarda `passos` e `relato` de cada tarefa no `gerente.json`, no formato combinado com o painel.
- O roteiro manda gravar de 2 a 5 passos por etapa, encadeados ao comando que já ia rodar, e o relato antes do relatório de parada.
- Custo medido nesta tarefa: nenhum turno a mais; estimativa de US$ 0,03 a 0,04 por tarefa, menos de 1% do gasto da sessão. Chamada sozinha num turno custaria cerca de US$ 0,03 cada.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `test_etapa.py`: 36 passaram. `test_gerente.py`: 113 passaram (1 pulado, já era). `test_retomada.py`: 32 passaram.
- 4 regras quebradas de propósito: os testes falharam como deviam.
- `ruff`, `tools/verifica.py` e `claude plugin validate .`: sem erro.
- Não rodou: a suíte inteira (passa de 40 minutos); `situacao --json` (a #132 não existe); o painel; uma tarefa da fila pelo plugin instalado.

## Acompanhamento

- O painel ainda não lê `passos` e `relato`: depende da #132.

## Pendências

- [ ] conferência · agente · conferir que `situacao --json` entrega `passos` e `relato` · depois de #132
- [ ] conferência · agente · conferir numa tarefa da fila, com a versão instalada, que os passos e o relato são gravados e quanto custou · depois de #131

## Evidência
```
