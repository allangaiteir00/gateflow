# Evidência da issue #10: janela de compactação do projeto

- **Branch:** `feat/10-janela-de-compactacao`
- **Commits:** `0630d1d` (mudança), `c4e7ffb` (ajustes da revisão) e as junções com a `develop`
- **Data:** 29/11/2026

**Em uma frase:** a janela **vale** (no app desktop e no terminal) e o agente **manteve tarefa, plano e estado** depois do resumo; a **economia ainda é só simulada** (cerca de 18% nas cinco últimas tarefas do portfólio).

## O que ficou pendente

1. **Custo depois, medido: não feito.** Não havia tarefa aberta no portfólio além do épico. A próxima tarefa de lá é a primeira com a janela. Sem ganho, a mudança é revertida. Até lá a issue não está cumprida por inteiro.
2. **Turno já em andamento:** duas sessões do portfólio fizeram pedidos com 220 a 255 mil nos primeiros 35 segundos depois da mudança, sem compactar. Não se sabe se compactam no turno seguinte ou só ao serem reabertas.

## A janela valendo no app desktop

A conversa de coordenação do portfólio vinha com cerca de 685 mil sem compactar. No primeiro pedido depois de a janela ser aplicada, o app compactou sozinho:

| | |
|---|---|
| Quando | 29/11/2026, 18:45:38 (horário universal), cerca de 2 minutos depois de aplicar |
| Disparo | automático, sem comando digitado; 24 minutos de pausa (a compactação de conversa parada exige mais de 1 hora) |
| Contexto antes → resumo | 687.845 → 21.471 |
| Pedidos seguintes | 89 a 96 mil |
| Espera | 69 segundos |
| Onde | app desktop, Claude Code 2.1.330 |

Não mede o ponto do disparo, porque a conversa já estava muito acima dele.

## Retomada depois do resumo

Uma rodada pelo terminal (`claude -p`, mesmo Claude Code 2.1.330, Sonnet 5.5), numa pasta descartável com os dois modelos novos de `references/doc-templates.md`. O pedido ditava a tarefa, a branch, o estado, a parada pendente e uma decisão, mandava ler um plano e 14 arquivos de dados e, no fim, repetir tudo **sem abrir arquivo de novo**.

| | |
|---|---|
| Disparo | automático, em 165.917 (previsto: perto de 167 mil) |
| Contexto antes → resumo | 165.917 → 17.605; o pedido seguinte, 49 mil |
| Espera | 15 segundos |
| Depois do resumo | leu os 5 arquivos que faltavam |
| Respostas certas | **6 de 6**: tarefa e objetivo, plano, branch, estado, parada pendente e decisão |
| Instruções do `CLAUDE.md` | o resumo as citou e separou os itens que elas pedem |
| Custo | US$ 1,20 |

É uma amostra só, com pedido montado para o teste, e não uma tarefa real do fluxo: a instrução nova de reler o plano depois do resumo não foi exercitada.

## O que foi feito

**Projeto novo ou existente (`setup-project`).** Passa a propor `.claude/settings.json` com `autoCompactWindow` (ponto de partida 200000) e a seção `# Compact instructions` no `CLAUDE.md`, em MVP e em produto. Os dois modelos entraram em `references/doc-templates.md`. A seção pede que o resumo mantenha tarefa, caminho do plano, branch, estado do título, parada pendente, decisões, o que foi verificado e o que falta.

**Avaliação do projeto (`assess-project`).** Ganhou a linha "Compactação" e avisa quando o arquivo local ou a variável `CLAUDE_CODE_AUTO_COMPACT_WINDOW` troca a janela do projeto. No arquivo local, busca só essa chave, porque ele pode guardar credencial.

**Fluxo (`implementation-workflow` e `implement-issue`).** Saiu a ordem de o agente compactar em três momentos. Entrou: quem compacta é o Claude Code, pela janela, ou o dev, com `/compact`; o agente registra issue, branch, estado, parada pendente e decisões no plano ao fechar cada fase e a cada parada respondida; depois de um resumo, relê o plano e as partes do fluxo da fase.

**Portfólio.** Com o sim do dev, foi criado `.claude/settings.json` com a janela de 200000, em 29/11/2026 às 18:43 (horário universal), logo depois do merge da tarefa 25 do portfólio (PR 32 de lá). O arquivo não foi commitado. Para desfazer, basta apagá-lo.

## O que foi conferido sobre a configuração

| Item | Documentação oficial | No programa e na prática (Claude Code 2.1.330) |
|---|---|---|
| [`autoCompactWindow`](https://code.claude.com/docs/en/settings-reference) | vale em qualquer arquivo de configuração; mínimo 100000 | valeu no app e no terminal |
| Quem vence | no mesmo arquivo, o valor salvo por modelo | pela leitura do programa, o valor do projeto vence o `/autocompact` salvo no usuário |
| Ponto de disparo | descreve a janela como o ponto | cerca de 33 mil abaixo: 200 mil disparou em 166 mil |
| `/autocompact` | existe; a página do app desktop não o cita | existe no programa; não digitado no app |
| `# Compact instructions` | só a expressão "Compact Instructions"; título exato e uso na compactação automática não descritos | o resumo automático seguiu a seção (terminal) |
| Agente executar `/compact` | [não consegue](https://code.claude.com/docs/en/skills) | |
| Sessão em worktree no app | [lê a configuração da pasta principal](https://code.claude.com/docs/en/worktrees) | o app passa a pasta principal como raiz da configuração |

O app também compacta sozinho uma conversa acima de 200 mil parada há mais de uma hora; as duas compactações anteriores gravadas nesta máquina parecem ser desse tipo.

## Custo antes e ganho simulado

Custo antes medido com o `tools/evaluate.py` da `develop` (`--sessao`, sem gravar no histórico): a conversa inteira de cada tarefa, com os agentes. Medir pela branch deixa trechos de fora. Plugin 0.8.0, modelos Opus 5.5 e Sonnet 5.5. Valores a preço de API, estimados.

A coluna "com a janela" **não é medição**: refaz cada conversa principal pedido a pedido, compacta em 167 mil e desconta o custo de resumir e regravar o contexto. Os cenários variam o tamanho do resumo e quanto o agente precisa reler. O custo dos agentes fica igual.

| Tarefa do portfólio | Custo antes | Tempo ativo | Maior contexto | Com a janela, central | Faixa |
|---|---|---|---|---|---|
| 21, leitura da busca | US$ 15,80 | 68 min | 337 mil | US$ 12,36 (22% a menos) | de 4% a 25% a menos |
| 23, primeira tela | US$ 9,35 | 34 min | 274 mil | US$ 7,72 (17% a menos) | de 3% a mais a 24% a menos |
| 24, currículo em PDF | US$ 10,15 | 31 min | 287 mil | US$ 8,55 (16% a menos) | de 1% a mais a 22% a menos |
| 25, como trabalho | US$ 7,59 | 22 min | 251 mil | US$ 6,37 (16% a menos) | de 10% a mais a 23% a menos |
| 26, prévia do laboratório | US$ 7,03 | 20 min | 220 mil | US$ 5,86 (17% a menos) | de 1% a mais a 25% a menos |
| **As cinco** | **US$ 49,92** | | | **US$ 40,86 (18% a menos)** | **de 1% a mais a 24% a menos** |

Nas duas conversas longas de coordenação o ganho simulado é bem maior: 65% e 78% no central, de 54% a 84% na faixa.

A simulação supõe o mesmo trabalho depois do resumo e não mede qualidade nem tempo de espera. Ela não bate com o teto de 9% que originou a tarefa, e a origem da diferença não foi descoberta (somando só o que passou de 200 mil nas conversas da pasta principal, sem simular o resumo, dá 18% a 24%). O script ficou fora do repositório.

## Desvios

- **Teste com 200 mil, e não com janela baixa:** uma sessão no app começa com 74 a 78 mil, e 100 mil disparariam perto de 67 mil, abaixo disso.
- **Retomada testada no terminal,** com pedido montado, e não numa tarefa no app.
- **"Comparar a medição de duas tarefas":** trocado, por enquanto, pela simulação; tarefas diferentes variam mais que o efeito esperado numa tarefa comum.
- **Portfólio antes da liberação:** estava fora do escopo como decisão do dev, que decidiu aplicar. Entrou depois da tarefa 25.
- **"O valor do projeto vence o `/autocompact`"** (texto do `setup-project`): vem da leitura do programa; a documentação só descreve a ordem dentro do mesmo arquivo.
- **Mantido:** o mínimo de documentação do MVP em `references/modes.md` não cita a janela (é configuração, e o arquivo está fora desta tarefa).
- **Fora:** conferir a compactação por script no `tools/preflight.py`, adotar a janela neste repositório, README e arquitetura.

## O que sustenta isso

Escopo do diff: 5 arquivos Markdown, sem código.

- `python tools/verifica.py`: ok, 12 componentes, com a `develop` de `c720120`.
- `claude plugin validate .`: passou, com avisos que não vêm desta mudança (`CLAUDE.md` na raiz, falta de licença e de ícone).
- Trechos que os evals retiram do fluxo (`evals/roda.py`): presentes, 7 de 7 e 24 de 24.
- Busca por "compact" em comandos, referências, skills e agentes: nenhuma instrução manda o agente compactar.
- Revisão local (`multi-angle-reviewer`: comportamento removido com rastreamento entre arquivos, e convenções): nenhum achado impeditivo; 3 sugestões, 2 aplicadas.
- Compactação no app (observada) e retomada no terminal (6 de 6), acima.

**Não rodou:** testes e lint (nenhum código mudou; ficam no CI), evals (pagos, rodam na liberação), `ui-tester` e cobertura (não há front nem código), `/autocompact` digitado no app e custo depois medido.

## Para colar

Closes #10

## O que muda
- `setup-project` propõe `autoCompactWindow` (ponto de partida 200000) em `.claude/settings.json` e a seção `# Compact instructions` no `CLAUDE.md`; `assess-project` confere os dois.
- O fluxo deixa de mandar o agente compactar: ele mantém o plano em dia e o relê depois de um resumo.

## Como foi testado
- `tools/verifica.py`, `claude plugin validate .`, trechos de `evals/roda.py` e revisão local.
- App desktop: com a janela num projeto real, uma conversa de 688 mil compactou sozinha.
- Terminal: compactação automática em 166 mil, e tarefa, plano, branch, estado, parada e decisão mantidos (6 de 6, uma rodada).

## O que ficou de fora
- **Custo depois medido:** pendente; hoje há só a simulação (18% a menos nas cinco últimas tarefas do portfólio). Sem ganho, a mudança é revertida.
- Conferência por script no `preflight.py`.
- Na liberação, antes de levar o `Closes #10` para a `main`: ter o custo depois e registrar em qual tarefa do portfólio a versão entrou (a janela entrou lá depois da tarefa 25).

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência
