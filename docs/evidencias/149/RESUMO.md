# Evidência da issue #149 · liberar pelo painel com Windows Hello

- Issue: #149 (Motor: liberar pelo painel com Windows Hello)
- Branch: `feat/149-liberar-com-windows-hello`
- Commits: `3fc6fc3` (a entrega) e `4da46cf` (o que a revisão local achou)
- Estado: liberada pelo dev em 04/12/2026; PR aberta contra a `develop`

## O que falta você decidir

1. **Pode abrir a PR?** Ela vai contra a `develop`. A PR #152 (#148), de que esta dependia, já está na `develop`.
2. **Teste com você, que só você pode fazer** (fica nas Pendências da PR): numa tarefa de ensaio parada em "pode
   abrir", rodar `gerente.py abrir-hello <n>` fora do Claude, **cancelar** a janela numa e **confirmar** em outra. Só a
   confirmada pode abrir PR. O cancelamento na janela de verdade não foi provado: fechar a janela por programa não
   funcionou, e nos ensaios você pôs o PIN em todas.
3. **Lição para `docs/licoes.md`** (gravada como foi mostrada):
   `- Janela do Windows Hello não fecha por programa: o caminho "cancelado" só se prova com o dev na frente; nos testes, troque a resposta dentro do teste (#149)`

## O que foi feito

### O comando que o painel chama
Existe agora `python tools/gerente.py abrir-hello <n>`. Ele faz o que o `abrir` do chat faz, mas a confirmação não é a
caixa do app: é a janela "Segurança do Windows" (PIN, digital ou rosto). A ordem é esta:

1. confere se a tarefa está parada exatamente em "pode abrir" e lê a branch no plano;
2. roda a mesma conferência de bloqueios que o portão roda antes do `abrir` (evidência, checagens da PR);
3. abre a janela, com o texto: `gateflow: liberar a tarefa #<n>. A sessão dela envia a branch <branch> e abre a PR
   contra <base>. Confirme só se foi você que pediu.`;
4. só com a resposta "verificado" segue. Então lê de novo o GitHub, os bloqueios e a parada. Se a sessão, o turno ou a
   branch mudaram enquanto a janela estava aberta, recusa;
5. libera como o `abrir`: mesmo pedido à sessão da tarefa, mesma liberação de push e PR, `gh pr merge` proibido.

Cancelado, sem Windows Hello configurado, sem resposta em 120 segundos, resposta fora do formato ou falha do
processo: nada é liberado, e a saída diz qual foi o caso. Fora do Windows o comando recusa e aponta o `abrir` do chat.

### O que impede a tarefa ou a IA de se liberar
- O comando não tem opção que pule a janela, e não lê variável nem arquivo de confirmação. A marca que o `abrir` do
  chat usa não vale aqui.
- A janela é pedida ao PowerShell da pasta do sistema, achada pelo próprio Windows, não ao que estiver no `PATH`.
- Dentro de uma sessão do Claude Code o portão **nega** o `abrir-hello`, em qualquer posição entre os argumentos: ali
  quem abriria a janela seria a IA.
- A branch vem do plano, que a tarefa escreve. Na janela só entra nome de branch (até 120 caracteres), e texto que
  não cabe em 400 caracteres é recusado em vez de cortado.

### O módulo novo
`tools/hello.py` tem uma função, `confirma(mensagem, prazo)`, que devolve `confirmado`, `cancelado`, `indisponível`,
`sem resposta` ou `erro`. Usa só o que vem com o Windows e com o Python.

### O que mudou no que já existia
- `gerente.py`: o `abrir` foi dividido em duas funções, usadas pelos dois caminhos. O comportamento dele é o mesmo, e
  os testes antigos dele passam sem alteração.
- `portao.py`: passou a reconhecer o `abrir-hello` para negar. A leitura do `abrir` não mudou.
- Documentação: decisão nova `docs/decisions/0013`, que substitui em parte a 0009 e lista o que a proteção não
  cobre; README, `docs/architecture.md`, `docs/conversa.md` e `docs/situacao.md` citam o comando.

### A prova do primeiro passo (pedida pela issue antes de codar)
Rodada em 03/12/2026, Windows 11 Pro, com um processo sem terminal (`pythonw`, sem console):
- antes de você criar o PIN: a resposta foi "sem Windows Hello", sem janela. Parei e avisei;
- com o PIN: a janela abriu visível e na frente em cerca de 0,6 s e devolveu "verificado", três vezes;
- sem toque, com prazo de 8 s: a janela fechou sozinha e a resposta foi "sem resposta", em cerca de 13 s, também pelo
  `tools/hello.py` final.

## Decisões e desvios

### Desvios
- **O caminho "cancelado" não foi visto na janela real.** A issue pede cancelado sem liberação; isso está nos testes,
  com a resposta do Windows trocada dentro do teste. Na janela de verdade falta você cancelar uma (item 2 acima).
- **O texto da janela não foi lido por máquina.** O teste confere a mensagem enviada ao Windows (tarefa, branch e
  base), não a tela.

### Decisões tomadas
- Nome do comando: `abrir-hello`, ao lado do `abrir`.
- O portão nega o `abrir-hello` dentro do Claude Code. A issue não pedia; sem isso a IA do chat poderia abrir a janela
  na sua frente.
- A "confirmação de ensaio" dos testes é a troca da função dentro do teste. O programa não ganhou opção, variável nem
  arquivo para ensaio, porque o critério 4 da issue proíbe.
- Issue fechada com a tarefa parada não segura a liberação: é o que o `abrir` já faz. Está na decisão 0013.

### Revisão local (5 achados, todos aceitos e corrigidos)
| Nº | O que foi achado | Decisão | O que foi feito |
|---|---|---|---|
| 1.1 | o portão só olhava os dois primeiros argumentos; `--fila a --fila b abrir-hello` passava | aceito | nega o `abrir-hello` em qualquer posição, com teste |
| 1.2 | bloqueios conferidos só antes da janela | aceito | confere de novo depois da resposta, com teste (evidência apagada com a janela aberta) |
| 1.3 | texto da janela cortado em 400 caracteres escondia a base e o aviso | aceito | texto maior é recusado; branch e base têm até 120 caracteres, com testes |
| 1.4 | GitHub lido só antes da janela | aceito | lê de novo depois da resposta; issue fechada não segura, como no `abrir` |
| 1.5 | a branch do plano entrava na janela sem limite | aceito | só nome de branch entra, com teste |

### Acompanhamento
- O botão na tela é do painel (outro repositório).
- macOS e Linux: o comando recusa; não há confirmação equivalente.
- O que a proteção não cobre está na decisão 0013: quem controla a máquina como você pode mudar o estado gravado ou o
  código; você confirmar por hábito; comando que o portão não lê (alias, script).

## O que sustenta isso

- Escopo tirado do diff: `tools/hello.py`, `tools/gerente.py`, `tools/portao.py` e os testes deles; 12 arquivos,
  592 linhas a mais e 33 a menos.
- Testes dos três módulos tocados (`python -m unittest test_hello test_gerente test_portao`, em `tools/tests`):
  259 testes, 1 pulado, nenhuma falha, em 762 s (12 min 42 s), depois das correções da revisão. Deles, 49 são do
  `hello.py` (7) e do `abrir-hello` no programa da fila, que repete ali os testes do `abrir`; 1 é do portão.
- Regra quebrada de propósito: com o programa aceitando qualquer resposta do Hello, o teste das recusas falhou
  (8 falhas); código restaurado.
- `python -m ruff check .`: sem achado (ruff 0.15.4 aqui; o CI usa 0.17.6).
- `python tools/verifica.py`: `ok: gateflow 0.14.0, 12 componentes`.
- Revisão local: `code-review` nível médio num subagente Sonnet, 5 achados, 1 impeditivo, todos corrigidos. O CI
  não tem revisão por IA, então não houve passo de segurança à parte.

**Não foi rodado:**
- a suíte inteira (passa de 40 minutos; o CI roda);
- `claude plugin validate .` (nenhum arquivo do manifesto mudou; o CI roda);
- o teste do `ux-check` (sem front);
- o comando `abrir-hello` de ponta a ponta numa fila de verdade, com a janela real: é o teste com você;
- o cancelamento na janela real e a leitura do texto na tela.

## Para colar (apêndice)

```markdown
Closes #149

Dependia de #148 (PR #152), que já está na `develop`. Nenhuma outra PR precisa entrar antes; se outra da fila tocar
`tools/gerente.py`, o merge vai na ordem, a anterior primeiro.

## Decisões e desvios

### Desvios
- O caminho "cancelado" foi conferido só nos testes. Na janela real, fechar por programa não funcionou; falta o dev
  cancelar uma à mão (Pendências).
- O texto que a janela mostra não foi lido por máquina: o teste confere a mensagem enviada ao Windows.

### Decisões tomadas
- O comando chama `abrir-hello <n>`.
- O portão nega o `abrir-hello` dentro do Claude Code, para a IA não abrir a janela.
- Nos testes, a resposta do Windows é trocada dentro do teste; o programa não tem opção, variável nem arquivo de ensaio.
- Issue fechada com a tarefa parada não segura a liberação, como no `abrir`.
- Revisão local: 5 achados, todos aceitos e corrigidos (portão em qualquer posição; bloqueios e GitHub lidos de novo
  depois da janela; texto que não cabe é recusado; só nome de branch entra na janela).

## O que muda

- `gerente.py abrir-hello <n>`: o "pode abrir" de um programa (o painel). Confere a parada e os bloqueios do `abrir`
  e só libera com a confirmação do dev na janela do Windows Hello, que diz a tarefa, a branch e a base.
- Cancelado, sem Hello, sem resposta em 120 s, erro ou fora do Windows: nada é liberado.
- A confirmação vale uma vez, para a parada e a branch mostradas; se a tarefa andou, é recusada.
- `tools/hello.py`: a chamada ao Windows Hello, só com o que vem no Windows e no Python.
- `portao.py` nega o `abrir-hello` numa sessão do Claude Code. O `abrir` do chat não mudou.
- Decisão 0013, que substitui em parte a 0009 e diz o que a proteção não cobre.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `python -m unittest test_hello test_gerente test_portao` (em `tools/tests`): 259 testes, 1 pulado, nenhuma falha, 762 s.
- Regra quebrada de propósito (aceitar qualquer resposta): o teste das recusas falhou; restaurado.
- `ruff check .` e `python tools/verifica.py`: sem achado.
- Prova em máquina (Windows 11, 03/12/2026): processo sem terminal abriu a janela na frente e recebeu "verificado"
  (3 vezes) e "sem resposta" (prazo vencido).
- Não rodado aqui: a suíte inteira e o `claude plugin validate` (o CI roda); o comando numa fila real com a janela.

## Acompanhamento

- O botão na tela é do painel.
- macOS e Linux: o comando recusa.

## Pendências

- [ ] teste · dev · numa tarefa de ensaio parada em "pode abrir", rodar `gerente.py abrir-hello <n>` fora do Claude: cancelar a janela numa, confirmar em outra; só a confirmada abre PR · depois de #149
- [ ] registro · agente · anotar o resultado desse teste na decisão 0013 ("Como foi medido") · depois do teste do dev

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
