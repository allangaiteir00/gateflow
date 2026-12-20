# Mudanças

Uma seção `## X.Y.Z · AAAA-MM-DD` por versão liberada, a mais nova em cima. Ela é escrita na branch da versão ([guia de PR](docs/conventions/pr_guide.md)) e vira a nota do release. As versões até a 0.8.0 não têm tag.

## 0.18.1 · 2026-12-20

O repositório agora é `allangaiteir00/yuni-plugin`, e o README aponta para ele. Quem já instalou não precisa fazer nada: o endereço antigo redireciona.

## 0.18.0 · 2026-12-20

O plugin passa a se chamar Yuni, com comandos e opções em inglês. Quem usa o gateflow precisa trocar o plugin: o passo a passo e a tabela de nomes antigos e novos estão em [README › Vindo do gateflow](README.md#vindo-do-gateflow). Histórico, registro e filas são mantidos.

## 0.17.0 · 2026-12-19

Gateflow enxuto: menos rito na tarefa pequena e conversa mais curta

Conversa e paradas
- Antes do plano vem um resumo em linguagem simples, e as mensagens de "implemento?" e "pode abrir" ficaram mais curtas. O relatório da fila segue o mesmo modelo.
- Tarefa de até 40 linhas e sem risco ganha um plano curto no chat, sem auditoria e sem o resumo, e uma evidência curta. As paradas, os testes e a revisão continuam.

Antes de codar e antes da PR
- A IA procura os guias do repositório e as skills guardadas antes de fazer; depois de um trabalho repetido, propõe guardar como skill, só com o seu sim.
- As conferências do pré-push rodam antes da evidência. O que envia ou publica não roda.
- Uma predefinição escrita no `~/.claude/CLAUDE.md` é cumprida na etapa que ela nomeia.

Evidência
- Diz quem usa, o que faz e o que vê. O teste de tela confere API e tela juntas, pergunta o que falta e, em caminho repetido, propõe um mais curto quando o ganho dá para contar.

Retomada
- `/gateflow:start <n>` sem o plano na máquina reconstrói a tarefa, diz o que falta e pergunta antes de retomar.
- As ferramentas da máquina ficam anotadas em `~/.gateflow/ferramentas.md`.

Por dentro
- O texto das skills, referências, comandos e agentes ficou menor que na 0.16.0.

## 0.16.0 · 2026-12-19

Evidência para ler de relance, com página visual

Evidência
- O `RESUMO.md` abre com a conclusão no título, tem até 300 palavras antes do apêndice (sem contar o que falta você decidir) e separa o problema, o que foi feito, o que foi conferido, o que não foi e o risco.
- `python tools/evidencia_html.py <pasta da evidência>` gera uma página HTML local com os prints dentro e o passo a passo, sem o modelo escrever HTML. `--semana` junta as entregas da semana e `--copiar-modelo` deixa você mudar o visual na sua máquina.

Correções
- Os hooks tentam `python`, `python3` e `py -3`. Antes, com o `python` do Windows apontando para a Microsoft Store, eles não rodavam e não avisavam. Sem nenhum dos três, o início da sessão avisa e o push passa sem conferência.

## 0.15.0 · 2026-12-05

Conversar com a tarefa e liberar pelo painel

Painel
- `python tools/gerente.py mensagem <n> -` manda o seu texto à tarefa da fila: parada, ela retoma; rodando, a mensagem espera o fim do turno; assumida por você, só é entregue com a sessão fechada. Uma mensagem por turno, na ordem. Ainda não há como cancelar uma que está em espera.
- `python tools/gerente.py conversa <n> --json` entrega o que foi enviado, o que a tarefa respondeu e o que espera entrega, só do que está em disco. O formato está em `docs/conversa.md`.
- "pode abrir" mandado por `mensagem` não libera push nem PR.
- `python tools/gerente.py abrir-hello <n>` dá o "pode abrir" sem chat: um programa o chama e nada é liberado sem você confirmar na janela do Windows Hello, que diz a tarefa, a branch e a base. Só no Windows, com o Hello configurado; dentro de uma sessão do Claude Code o comando é barrado. O que essa proteção não cobre está na decisão 0013. Cancelar na janela real ainda não foi testado à mão.

Correções
- A fila acha o `claude` em `~/.local/bin` quando ele não está no PATH.

## 0.14.0 · 2026-12-03

A fila pronta para um painel

Fila
- A tarefa da fila grava a etapa em que está, de uma lista fixa (Plano, Código, Testes, Verificação, Revisão, Evidência e Liberação), pelo `tools/etapa.py`, e a etapa que ficou para trás sai como pulada. O quadro mostra a etapa; plano antigo, sem ela, continua sendo lido.
- A tarefa também grava os passos de cada etapa (feito, fazendo e falta) e um relato da parada em palavras simples (o que fez, o que testou, o que não testou e onde está a prova), guardados no `gerente.json` da fila. Custo estimado: US$ 0,03 a 0,04 por tarefa.
- `python tools/gerente.py situacao --json` entrega a situação de todas as filas do projeto (estado, etapa, gasto, tempo, motivo da parada e PR de cada tarefa), só do que está gravado em disco: sem GitHub e sem modelo. O formato está em `docs/situacao.md`. Os passos e o relato de cada tarefa saem junto.

## 0.13.0 · 2026-12-03

Estimar antes de começar e várias filas

Estimativa
- `/gateflow:evaluate --estimar <epic ou descrição>` dá, antes de começar, custo (US$, por preço de API) e tempo da IA em faixas, por tarefa e total, com quantas tarefas serviram de base e os avisos. Sem histórico, sai "não estimado". A estimativa ainda erra bastante e não serve para orçar.
- `/gateflow:evaluate --comparar <epic ou nome>` mostra o previsto contra o realizado quando o epic termina, e as estimativas seguintes dizem quanto as anteriores erraram.
- O `evaluate --salva` de branch guarda o histórico da tarefa (tamanho, tempo, custo, modelo) em `~/.gateflow/historico.jsonl`; `python tools/historico.py` preenche o das tarefas já entregues.

Fila
- Várias filas ao mesmo tempo no mesmo projeto, cada uma com estado, acompanhamento e título próprios; `--fila <nome>` escolhe. A fila que já existia vira a `1`, a saída ganha a linha `fila: <nome>` e o `encerra` apaga a pasta da fila encerrada. O limite de sessões é de cada fila, não do projeto.
- Onde o app tem lista de tarefas, o chat da fila mostra uma linha por tarefa, com a etapa e o que está parado esperando o dev. Para isso o chat acorda também na troca de etapa, no máximo a cada 2 minutos (cerca de US$ 0,03 por vez no ensaio).
- A parada em "pode abrir" traz o resultado de testes, verificação, revisão local e evidência; etapa sem resultado aparece como "pulada".

Correções
- O `evaluate` conta a decisão da revisão gravada junto de outro comando ou pelo PowerShell.
- O passo que abre a PR diz onde o corpo fica e manda o caminho por extenso, que o portão aceita.

## 0.12.0 · 2026-12-02

A fila mostra o que está fazendo
- Cada tarefa que roda aparece no quadro da fila com o estado, a etapa e há quanto tempo, lidos do plano, sem ler conversa e sem modelo. `sessao <n> --para` interrompe o turno e deixa a tarefa com o dev.
- A saída do `gerente.py` termina com um resumo fixo (`resumo:`, `rodando:`, `com você:`, `esperando:`) e o título da sessão da fila leva o mesmo resumo, com a etapa de cada tarefa. Fila terminada avisa `Fila concluída` com o que foi entregue e o chat para de acompanhar.
- A parada da fila chega em quatro blocos curtos (Pediu, Entregou, Evidência, Você decide); consumo e detalhes ficam no arquivo da parada (`references/parada-da-fila.md`).
- O sinal `titulo-sem-estado` deixa de medir a conversa que só rodou em `claude -p`, onde a ferramenta de título não existe.

## 0.11.0 · 2026-12-02

O gateflow aprende com as próprias tarefas
- `evaluate` aponta por script, sem gastar modelo, cinco sinais de que algo no fluxo deu errado: decisão da revisão sem registro, comando barrado, título sem estado, erro repetido e compactações demais. Dado ausente sai "não medido". O `--salva` grava os sinais, e o `formato` do registro vai de 2 para 3.
- O sinal vira issue do plugin, `confirmado` ou `a validar`, sem pergunta e sem dado do projeto avaliado. Só age onde há `~/.gateflow/registro.json`, o que vale para quem mantém o plugin; quem instala não abre issue.
- No início da sessão, a tarefa terminada sem avaliação é avaliada em segundo plano, sem modelo.
- `tools/registro.py --situacao` mostra o sinal antes e depois da correção, e o fluxo passa a cobrar a prova de que a correção fez o sinal parar.

## 0.10.0 · 2026-12-01

Fila de tarefas
- `/gateflow:fila` abre cada tarefa de um escopo (epics, tarefas soltas ou os dois) em sessão própria quando ela libera, com limite de sessões, teto de custo por tarefa e limpeza dos worktrees. `tools/fila.py` diz o que pode começar sem gastar o modelo.
- A dependente começa quando a anterior já tem PR aberta: a branch parte de `origin/<base>` depois do `git fetch` e recebe por merge a da anterior (sem rebase); a PR diz de quais tarefas depende e o merge vai na ordem.
- Na fila não há "implemento?": a tarefa só para quando há o que escolher ou desvio, com relatório curto. A parada na abertura da PR continua, e o portão deixa de repetir a pergunta no push e na PR da tarefa liberada. Fora da fila, nada muda.

Decisões e pendências
- A PR ganha a seção `## Pendências`, com uma caixa por item que sobra depois do merge; `checks.py pr` bloqueia corpo sem ela.
- Regra de quando a IA decide e de como a decisão aparece na conversa e na PR (`references/rules.md`).
- As decisões da revisão local ficam gravadas na saída de ferramenta e aparecem com resumo; o `evaluate` as conta.

Custo
- `evaluate --onda` separa o custo do chat gerenciador do custo das tarefas.

## 0.9.0 · 2026-11-30

Tarefa e plano
- `/gateflow:start` aceita um pedido em texto: se for vago, faz até três perguntas; rascunha a tarefa e só a cria com o sim. Sai uma falha que podia interromper o fluxo ao carregar o roteiro.
- Correção de bug ganha roteiro: reproduzir e achar a causa antes do plano; depois do sim, teste que falha, correção e evidência.
- O plano fica em `temp/plano-<issue>.md` e um hook de início de sessão aponta a tarefa em andamento, também depois de um resumo ou do `/clear`.
- O `preflight` avisa de arquivos sem commit e de outra sessão aberta na pasta, e reconhece teste com nome em português, a configuração do ruff e o `biome.jsonc`.

Portões e revisão
- `git push` e `gh pr create` passam por um hook: com tarefa em andamento na branch, ele barra dizendo o motivo ou pede confirmação. Para abrir PR, o corpo vai em `--body-file`. `GATEFLOW_PORTOES=0` desliga.
- Sem revisão por IA no CI, a revisão local passa a ser o `/code-review` do Claude Code, no Sonnet; o agente `multi-angle-reviewer` sai. Reuso, simplificação, eficiência e altitude ficam sem passo no fluxo.
- O `/security-review` entra quando a mudança tem contato externo e a revisão do CI não olha segurança; a dispensa fica explicada na evidência.
- A `review-pr` roda isolada e devolve as perguntas a quem a chamou.
- Lição da tarefa fica em `docs/licoes.md` do projeto, lida no plano e na revisão seguintes.

Custo e contexto
- O fluxo lê por trecho, usa o modo curto dos comandos e guarda saída longa em arquivo.
- `setup-project` propõe a janela de compactação (`autoCompactWindow`) e o que o resumo deve manter; `assess-project` confere os dois.
- `assess-project` mostra o contexto inicial das conversas e um roteiro de limpeza.
- `evaluate`: registro comparável entre versões em `~/.gateflow/evaluations.jsonl`, origem do gasto e do tempo, rendimento da revisão e contagem certa dos comandos barrados por hook.

Front
- `ux-check`: as asserções esperam o estado mudar, o navegador roda sem janela por padrão e há aviso de texto que transborda.
- O `ui-tester` confere a tela alterada em prints de computador e celular.

Repositório do plugin
- README com requisitos, instalação e primeira tarefa; ícone do plugin.
- Testes, lint, evals, arquitetura, guia de skill, template de issue, validação do manifesto no CI e tag com nota na liberação.

## 0.8.0 · 2026-11-29
- O fluxo passa a valer para qualquer projeto: os comandos de teste, lint, build, migração e servidor vêm do projeto em uso.
- O que é só de Django vai para uma referência carregada quando há `manage.py`; saem o conteúdo do projeto de origem e o `tools/test-scope.sh`.
- Push e PR só depois do "pode abrir", base do projeto no lugar de `develop` fixa e, sem revisão por IA no CI, revisão pelo `multi-angle-reviewer`.
- `ux-check`: seletores de login genéricos, e login recusado fora de `/login` deixa de sair como OK.

## 0.7.0 · 2026-11-29
- O repositório passa a ser o marketplace que distribui o plugin.
- `tools/verifica.py` confere o plugin no CI.
- Guia de PR, decisão sobre a distribuição, README e instruções para a IA.

## 0.6.3 · 2026-11-29
- A evidência aparece no corpo da PR, com link absoluto e prints embutidos (`tools/evidencia_pr.py`); `checks.py pr` bloqueia o corpo sem o link.

## 0.6.2 · 2026-11-29
- `evaluate` mede por branch e pelo horário de cada estado, sem contar conversa em dobro e com exclusões.

## 0.6.1 · 2026-11-29
- `implement-issue` mantém o estado no título da sessão.

## 0.6.0 · 2026-11-29
- Primeira versão neste repositório, com as variáveis `GATEFLOW_*` e a pasta `~/.gateflow`.
