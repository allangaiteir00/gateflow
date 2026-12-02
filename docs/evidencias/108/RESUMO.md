# Evidência da issue #108 · fila: relatório de parada em formato fixo

- Issue: #108, "Fila: relatório de parada em formato fixo (pediu, entregou, evidência, decisão)"
- Branch: `feat/108-relatorio-de-parada`, saída da `origin/develop`
- Commits: `c7ecffd` (implementação), `279956a` (correções da revisão local) os merges da `develop` com o quadro da fila (#107) e com o resumo fixo da fila (#112, `2c411e1`) e `ee27d3d` (constante do recorte renomeada para `TITULO_DE_BLOCO` depois do segundo merge)
- Estado: PR aberta depois do "pode abrir"

## O que falta você decidir

Nada a decidir. Não há lição proposta.

## O que foi feito

### O modelo do relatório
Existe agora `references/parada-da-fila.md`: o texto final do turno de uma tarefa da fila que para começa por quatro blocos, cada um com o seu título, nesta ordem: **Pediu**, **Entregou**, **Evidência** e **Você decide**. Tudo o mais (PR, conflito, revisão, pendências, consumo) vai depois, em **Detalhes**. O arquivo diz o que cabe em cada bloco, o tamanho (300 caracteres; 600 em "Você decide", porque a pergunta tem de chegar inteira) e traz um exemplo.

A regra "Paradas" de `references/rules.md` passou a mandar a tarefa da fila terminar nesse modelo, na mesma frase que antes pedia "um relatório de até 1.500 caracteres". Não há regra nova, só a troca.

### O que o programa da fila repassa
Antes, o `gerente.py` mostrava no chat da fila o começo do texto final da tarefa, até 1.500 caracteres, fosse o que fosse. Agora ele procura os quatro títulos e mostra só esses blocos, assim:

```
#2 parou em "pode abrir" · <arquivo da parada> · evidência <RESUMO.md> · gasto US$ 0,25 de US$ 15,00 · abrir a PR: `abrir 2` · …
  > Pediu: Botão de exportar na lista.
  > Entregou: - o botão
  > - o teste dele
  > Evidência: 12 testes passaram.
  > Você decide: Abrir a PR ou pedir mudança.
```

- O texto inteiro continua gravado em `temp/fila/<n>/parada-<turno>.md`, que a linha aponta. Esse arquivo ganhou a linha do gasto.
- Bloco acima do tamanho é cortado com `…`.
- Faltando bloco, a saída diz quais: `(o relatório veio sem: Entregou, Evidência; o texto inteiro está no arquivo da parada)`.
- Título quase igual vale (`## Evidencia.`, `## **Você decide?**`, outro nível de `#`). Subtítulo dentro do bloco (`### Opção A`) e linha com `#` dentro de cerca de código ficam no bloco.
- Texto sem nenhum dos quatro títulos (turno que terminou em erro, sessão que não seguiu o modelo) sai como antes: o começo, cortado em 1.500 caracteres.
- A repetição do relatório ao retomar a fila numa parada em "pode abrir" usa o mesmo recorte.

### Os textos que dependem disso
`commands/fila.md` diz ao chat da fila que as linhas com `>` são esses blocos e que nada mais do arquivo da parada é repassado. O README (seção da fila) descreve os quatro blocos em uma frase. `docs/architecture.md` ganhou a linha de contrato: quem escreve os títulos, quem depende deles.

## Decisões e desvios

### Desvios
- **Quem grava o arquivo da parada.** A issue diz "a tarefa grava `parada-N.md`". Quem grava continua sendo o programa: a tarefa não sabe o número do turno e não escreve na pasta principal do projeto. A tarefa escreve o texto final no modelo; o programa guarda inteiro e repassa os blocos. O efeito pedido é o mesmo.

### Decisões tomadas
- **O gasto contra o teto continua na linha da parada.** A issue diz "consumo e detalhes saem do repasse". Saiu o consumo que a tarefa escrevia (tabelas, medições). A frase "gasto US$ X de US$ Y" é do programa e é o que você usa para decidir subir o teto; ela ficou, e foi também para o arquivo.
- **Títulos em constante no `gerente.py`**, com teste que lê o modelo de `references/` e confere que são os mesmos e que `rules.md` e `fila.md` citam o arquivo. É como o cabeçalho do plano já é amarrado.
- **Sem os títulos, vale o corte antigo**, para o texto de um turno com erro não sumir do chat.

Revisão local (`/code-review medium`, em subagente Sonnet), 5 achados:

| Nº | O que foi achado | Decisão | O que foi feito ou o motivo |
|---|---|---|---|
| 1.1 | o corte de 300 caracteres podia levar o caminho da evidência escrito no bloco | aceito | o modelo deixou de pedir o caminho, que a linha do programa já mostra |
| 1.2 | título com ponto, interrogação ou sem acento não era reconhecido | aceito | o recorte ignora acento e pontuação final, com teste |
| 1.3 | subtítulo ou linha com `#` em cerca de código fechava o bloco | aceito | só título do mesmo nível ou de outro bloco fecha, e cerca é conteúdo, com teste |
| 1.4 | texto fora dos quatro blocos não aparece no chat | descartado | é o objetivo da tarefa; a linha da parada sempre traz o caminho do arquivo com o texto inteiro |
| 1.5 | o modelo estaria repetido em quatro textos | descartado | a issue pede o modelo em `references/`; `rules.md`, `fila.md` e README só apontam para ele em uma frase, e o teste confere os títulos |

### Acompanhamento
- Nada ficou fora. O quadro da fila (issue #107) entrou na `develop` antes desta PR abrir: ela veio por merge, com três conflitos de texto resolvidos (`README.md`, `commands/fila.md` e as constantes do `gerente.py`), mantendo os dois lados. Depois de a PR abrir, a `develop` avançou de novo com o resumo fixo da fila (#112): veio por merge (`2c411e1`), com conflitos em `README.md` e `commands/fila.md` resolvidos mantendo os dois lados. O merge fundiu sem conflito duas constantes `TITULO` no `gerente.py` e quebrou 65 testes: a do recorte dos blocos passou a se chamar `TITULO_DE_BLOCO`, e o teste do subtítulo passou a esperar o `resumo:` que agora fecha a saída (`ee27d3d`).

## O que sustenta isso

- **Escopo, tirado do diff:** `tools/gerente.py` e `tools/tests/test_gerente.py`; o resto é texto.
- **Testes:** `python -m unittest discover -s tools/tests -p test_gerente.py`: 83 testes, 263,0 s, OK (1 pulado, que já era pulado), depois dos dois merges da `develop`; antes deles, 74 testes. Quatro são novos e rodam o programa pela linha de comando, com um `claude` falso: só os quatro blocos chegam e o resto fica no arquivo; bloco longo cortado e bloco faltando avisado; título quase igual e subtítulo; o modelo de `references/` com os títulos da constante. Os três primeiros escritos foram vistos falhar antes do código.
- **Lint:** `python -m ruff check .`: sem erro. A versão local é a 0.15.4; o CI usa a 0.17.6.
- **Conferência do plugin:** `python tools/verifica.py`: `ok: gateflow 0.11.0, 12 componentes`.
- **Revisão local:** rodou, tabela acima.

**O que não foi rodado e por quê**
- A suíte inteira: passa de 40 minutos nesta máquina e o CI a roda; aqui rodou o arquivo da ferramenta tocada.
- Uma fila de verdade, com sessão real escrevendo o relatório: a fila usa o plugin instalado, que só recebe isto na próxima versão. Não foi medido se as sessões seguem o modelo à risca; o recorte tolera variação de título e avisa o que faltar.
- Os evals pagos: são da liberação (`pr_guide.md`).
- `claude plugin validate`, biome e o passo de segurança: o CI valida o manifesto; não há JavaScript no diff; o passo de segurança só vale em projeto com revisão por IA no CI.
- O título da sessão não foi trocado: a ferramenta `set_session_title` não existe nesta sessão sem tela.

## Para colar (apêndice)

```markdown
Closes #108

## Decisões e desvios

### Desvios
- A issue diz "a tarefa grava `parada-N.md`". Quem grava continua sendo o programa da fila: a tarefa não sabe o número do turno nem escreve na pasta principal. Ela escreve o texto final no modelo; o programa guarda inteiro e repassa só os quatro blocos.

### Decisões tomadas
- O gasto contra o teto ("gasto US$ X de US$ Y") continua na linha da parada, porque é o que o dev usa para subir o teto, e passou a ir também no arquivo. O que saiu do repasse é o consumo escrito pela tarefa.
- Os títulos do modelo ficam em constante no `gerente.py`; um teste lê `references/parada-da-fila.md` e confere que são os mesmos.
- Texto sem nenhum dos quatro títulos (turno com erro, sessão que não seguiu o modelo) sai como antes: o começo, cortado em 1.500 caracteres.
- Revisão local, 5 achados: 3 aceitos e corrigidos (o corte podia levar o caminho da evidência; título com pontuação ou sem acento não valia; subtítulo fechava o bloco) e 2 descartados (texto fora dos blocos não aparece no chat: é o objetivo, e a linha aponta o arquivo; o modelo repetido em quatro textos: os outros só apontam para ele).

## O que muda

- `references/parada-da-fila.md` (novo): modelo do relatório de parada da fila, com quatro blocos (Pediu, Entregou, Evidência, Você decide) e Detalhes depois.
- `references/rules.md` ("Paradas"): a tarefa da fila termina o turno nesse modelo.
- `tools/gerente.py`: repassa ao chat da fila só os quatro blocos, cortados (300 caracteres; 600 na decisão), diz qual faltou e guarda o texto inteiro, com o gasto, no arquivo da parada.
- `commands/fila.md`, `README.md` e `docs/architecture.md`: descrevem os blocos e o contrato.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `python -m unittest discover -s tools/tests -p test_gerente.py`: 83 testes, OK (1 pulado), depois dos merges da `develop`. Quatro novos, pela linha de comando do programa.
- `python -m ruff check .` e `python tools/verifica.py`: sem erro.
- Não rodou: a suíte inteira (fica com o CI), uma fila de verdade com sessão real escrevendo o relatório e os evals pagos.

## Acompanhamento

Nada ficou fora. O quadro da fila (#107) entrou na `develop` antes e veio por merge, com três conflitos de texto resolvidos mantendo os dois lados. Depois de a PR abrir, a `develop` avançou de novo com o resumo fixo da fila (#112): veio por merge (`2c411e1`), com conflitos em `README.md` e `commands/fila.md` resolvidos mantendo os dois lados. O merge fundiu sem conflito duas constantes `TITULO` no `gerente.py` e quebrou 65 testes: a do recorte dos blocos passou a se chamar `TITULO_DE_BLOCO`, e o teste do subtítulo passou a esperar o `resumo:` que agora fecha a saída (`ee27d3d`).

## Pendências

- [ ] conferência · dev · na primeira fila depois da versão que levar esta mudança, ver se a parada chega nos quatro blocos e se algum veio cortado ou faltando

## Evidência
```
