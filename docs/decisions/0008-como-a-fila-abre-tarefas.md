# 0008. A fila abre tarefas por um programa que chama `claude -p`

Status: aceita · 2026-11-30 · o "pode abrir" na fila mudou na [0009](0009-uma-confirmacao-para-abrir-a-pr-na-fila.md) · a retomada da sessão que o dev assumiu mudou na [0012](0012-mensagem-retoma-a-sessao-que-o-dev-assumiu.md)

Corrigida em 30/11, depois do merge, sem mudar a decisão: o `evaluate` por branch conta o planejamento (a versão
anterior dizia o contrário), e o custo de um turno retomado vem somado com o dos anteriores.

## Contexto
A fila precisa abrir cada tarefa quando ela libera, gastando pouco na coordenação (16% e 27% do custo nas duas ondas
medidas em 29/11). A #48 começou comparando as ferramentas de sessão do app desktop e o Projects. Em 30/11 o dev pôs um
requisito que mudou a pergunta: a fila precisa funcionar **fora do app desktop**, para uma tela própria no futuro, e
continuar funcionando pelo chat do desktop, como parte do plugin.

## Como foi medido
30/11/2026, Claude Code 2.1.330, app desktop 6.28899.6, Windows 11, gateflow 0.9.0, num repositório privado de ensaio.
Cada turno rodou com [sessao.py](../evidencias/48/sessao.py), que tira do ambiente as variáveis `CLAUDE*` e
`ANTHROPIC*` para valer o que um terminal comum teria. A evidência da tarefa fica em `docs/evidencias/48/`.

| O que foi testado | O que se viu |
|---|---|
| `claude -p` no repositório | Carrega o plugin e os comandos; nenhuma ferramenta de sessão do app, nem a de título |
| `/gateflow:start 1` | Parou em "implemento?"; o cabeçalho do plano traz `Estado` e `Parada pendente`, legíveis por programa |
| `--resume <id>` com a resposta | A mesma sessão implementou, revisou em subagente e parou em "pode abrir", sem permissão negada |
| `--resume` de outra pasta | Manteve o contexto |
| Duas tarefas em paralelo, cada uma com `--worktree` (`/gateflow:start 3` e `4`) | 48 s; as duas com saída 0. A 3 parou em "implemento?", com plano. A 4, que depende da 3, parou como "🔴 Blocked" **sem gravar plano**: só o texto final diz o porquê |
| Teto de gasto estourado | Saída 1, `error_max_budget_usd` |
| Custo e teto num `--resume` (Haiku, pasta vazia, conferido depois do merge) | `total_cost_usd` e `modelUsage` vieram somados com os turnos anteriores. O teto valeu só sobre o turno: com a sessão em US$ 0,0064, um turno com teto de US$ 0,005 terminou bem e o total foi a US$ 0,0067 |
| Comando em segundo plano dentro do `-p` (15 s e 90 s) | O processo esperou e o modelo se acordou sozinho |
| Chamada a partir do chat do desktop | Funcionou pelo executável em `CLAUDE_CODE_EXECPATH`; o chat foi acordado ao fim de turnos de 49 s a 78 s |
| `claude` no PATH | Ausente nesta máquina, que usa o app |
| Sessão `-p` no app | Não aparece sozinha na lista de sessões |
| `claude --desktop --resume <id>` | Num terminal, abriu no app a sessão `-p` parada, com histórico, worktree, branch e modelo, sem título. Sem terminal interativo, sai com erro |
| `claude --bg` | Recusou a pasta sem confiança aceita no modo interativo, em que o `-p` rodava |
| `git push` num `-p` em modo auto, com plano em andamento e o portão sem bloqueios (repositório descartável, remoto local) | Recusado: a confirmação que o portão pede não tem quem responda. Nada chegou ao remoto |

## Decisão
- O gerenciador da #50 é um **programa**, e não um chat. A #49 decide o que pode começar; o programa abre cada tarefa com
  `claude -p` numa worktree própria, um processo por turno, com `--permission-mode auto` e `--max-budget-usd`.
- O que acorda a fila é o **fim do processo**. O programa lê `Estado` e `Parada pendente` no plano da tarefa, e a
  resposta do dev volta por `--resume <id>`. O merge ele confere pelo `gh`. Coordenar não gasta token de modelo.
- Saída 0 não quer dizer tarefa feita. Turno que termina sem plano, ou sem parada no plano, vai ao dev com o texto final.
  Saída diferente de 0, ou resultado de erro, vai ao dev mesmo que o plano ainda mostre uma parada anterior.
- **`pode abrir`, e todo `git push` depois dele, o dev responde na sessão aberta, e não pela fila:** no `-p`, o
  [portão](../../README.md#limites) recusa o envio e a abertura da PR mesmo sem bloqueio. O portão fica como está.
- Pelo chat do desktop, o comando da fila chama o mesmo programa em segundo plano; o chat gasta só nos turnos em que o
  chama ou é acordado. O programa usa `CLAUDE_CODE_EXECPATH` quando houver, e o `claude` do PATH fora do app.
- O registro da fila fica em disco e é gravado a cada sessão aberta. Se o chat não for acordado, rodar o comando de novo
  retoma do registro: o aviso é conveniência, não é o estado.
- As outras paradas o dev responde pela fila ou abrindo a sessão. Para abrir, ele pede à fila, que marca a tarefa como
  dele no registro e dá o comando: `claude --resume <id>` no terminal, ou `claude --desktop --resume <id>` para o app.
  Dali em diante o programa não retoma aquela sessão e acompanha pelo plano e pelo `gh`.
- Nenhuma ferramenta exclusiva do app entra no mecanismo.

## Alternativas descartadas
- **Chat gerenciador com as ferramentas de sessão do app:** só existem no desktop. Não testado depois do requisito.
- **Projects:** a documentação o descreve na web, no desktop e no celular, não no terminal. Não testado, e o acesso da
  conta não foi conferido.
- **`claude --bg`:** prévia de pesquisa, resposta só no modo interativo, cobrança não documentada e exige confiança aceita
  na pasta.
- **Rotinas agendadas e sessões na nuvem:** não testadas.
- **Agent SDK:** uma dependência a mais para o que o executável já instalado faz.
- **O programa enviar a branch ele mesmo, ou o portão aceitar uma aprovação gravada:** os dois mudam onde o dev confirma
  o envio. Só com pedido dele, se abrir a sessão pesar.

## O que não cobre
- Merge num turno `-p`, e retomar uma sessão depois que a PR entrou.
- Responder `pode abrir` numa sessão `-p` aberta depois pelo dev, até a PR: a confirmação do portão ali não foi vista.
- Sessão aberta por fora da fila, sem avisá-la: o programa não percebe e pode retomá-la ao mesmo tempo.
- Espera longa: o máximo medido foi 90 s no terminal e 78 s a partir do chat do desktop.
- O teto por turno num `--resume` foi visto uma vez, no Haiku, com turnos de uma só resposta.
- O custo de um turno encerrado sem resultado, como o que passa do prazo: não se sabe se o total da retomada seguinte o
  inclui.
- Fechar o terminal ou o app com uma tarefa rodando.
- Máquina que só tem o app e nunca fez login pelo executável; `claude` instalado como `.cmd` (npm no Windows);
  macOS e Linux.
- Responder dentro do app uma sessão aberta por `--desktop`, e se o `/resume` do app lista sessões `-p`.
- Abrir a sessão no app sozinho, sem o dev: `--desktop` exige terminal interativo.

## Consequências
- A parada gravada no plano é visível sem ler a conversa da tarefa.
- A fila leva a tarefa sozinha até "implemento?" e, com o sim, até "pode abrir". Dali em diante o dev entra na sessão.
- A dependência fica com a #49: o `checks.py task` respondeu "sem bloqueios" para a tarefa 4, e quem a segurou foi o
  modelo lendo a issue.
- O `-p` rodou, com o plugin ativo, na pasta em que o `--bg` pediu confiança: a fila só roda em repositório em que o dev
  confia.
- O título da sessão não existe no `-p`, e o `evaluate` mostra "sem estado" nessas sessões (desde a #107, o
  estado e a etapa saem do plano no quadro da fila, e o sinal `titulo-sem-estado` não mede essas conversas). Por branch, numa conversa
  que chegou à branch da tarefa e não passou por outra entrega, ele conta também o planejamento feito na branch
  provisória da worktree.
- O gasto de uma sessão é o `total_cost_usd` do último resultado; somar os turnos conta em dobro. O de um turno é a
  diferença para o anterior. Como `--max-budget-usd` vale por turno, para um teto por tarefa o programa passa a cada
  retomada o que resta dele.
- Com login da assinatura, `-p` e Agent SDK contam no limite do plano (página de suporte datada de 30/10/2026, que dá a
  mudança de cobrança de 15/06 como pausada). Um produto oferecido a terceiros precisa de chave de API
  ([termos](https://code.claude.com/docs/en/legal-and-compliance.md)): a tela própria, se for distribuída, cai nisso.

## Como repetir
Num repositório de teste com duas tarefas independentes:
1. Em paralelo, para cada uma: `python docs/evidencias/48/sessao.py "/gateflow:start N" --pasta <repo> --modelo sonnet
   --teto 0.6 --saida <arquivo> -- --permission-mode auto --effort medium --worktree tN`.
2. Conferir `Parada pendente` em `.claude/worktrees/tN/temp/plano-N.md`.
3. Responder: `python docs/evidencias/48/sessao.py "implemento" --pasta <repo>/.claude/worktrees/tN --retoma <id>
   --modelo sonnet --teto 0.75 --saida <outro arquivo> -- --permission-mode auto --effort medium`.
4. Num terminal: `claude --desktop --resume <id>`.
5. Portão: num repositório descartável com remoto local, branch de tarefa, `temp/plano-1.md` com a linha `Branch` e
   `temp/evidencia/evidencia-1/RESUMO.md`, pedir pelo mesmo script o `git push` da branch. A recusa sai em `negadas`.
6. Custo e teto: rodar um turno curto no Haiku e retomar a sessão duas vezes. Dar à segunda retomada um `--teto` maior
   que o gasto de um turno e menor que o total já gasto: ela termina bem e o custo impresso é o da sessão.

No Git Bash, definir `MSYS_NO_PATHCONV=1` antes do passo 1, ou o `/gateflow:start` vira caminho de pasta.
