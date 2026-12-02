# 0010. Sinal do `evaluate` vira issue do plugin sem pergunta

Status: aceita · 2026-12-01

Abre uma exceção à [0005](0005-licoes-no-projeto.md) ("aberta como issue só com o sim") e à regra "público pergunta
sempre" de `references/rules.md`. Vale só para o registro descrito aqui.

## Contexto
O `evaluate` aponta sinais de problema por contagem (`tools/sinais.py`), mas o que ele apontava ficava na conversa: o
plugin não aprendia sozinho. Abrir issue é ato público e pedia o sim a cada vez. Em 30/11/2026 o dev decidiu que a
issue automática de sinal pode ser aberta sem perguntar, desde que fique claro se o problema está confirmado ou se
falta validar.

## Decisão
- `tools/registro.py` leva cada sinal disparado de um recorte salvo a uma issue do repositório do plugin, sem
  pergunta.
- **Só para quem mantém.** Age apenas com `~/.gateflow/registro.json` (`{"repositorio": "<dono>/<nome>"}`) na
  máquina. Sem o arquivo, que é o padrão de quem instala, não chama o `gh` nem para ler, e o `evaluate` não imprime
  nada a mais. O repositório fica na configuração porque nome não entra no repositório do plugin.
- **Sem texto livre.** Título, corpo e comentário são montados pelo script: identificador do sinal, textos do
  catálogo, números inteiros cujo nome está no catálogo, versões do plugin no formato `X.Y.Z` e a marca da
  ocorrência. A marca é um resumo, com um sal que só existe na máquina, da chave do recorte e do sinal. A análise do
  modelo fica na conversa.
- **Etiquetas.** `confirmado`: evidência verificável e regra escrita ou teste que diz que não deveria acontecer; pode
  virar tarefa de correção. `a validar`: suspeita, causa desconhecida ou ideia de melhoria. Sinal sem regra no
  catálogo sai `a validar` pelo script, que recusa `confirmado` para ele. Com regra, o modelo confere a evidência e
  escolhe; na dúvida, `a validar`. Repetição não confirma.
- **Sem duplicar.** Sinal que já tem issue (título `[sinal] <id> · …`, aberta ou fechada) recebe a ocorrência nova
  como comentário, sem reabrir e sem classificar de novo; ocorrência que já está lá não repete nada.
- **Limite.** No máximo 2 issues novas por recorte avaliado; o excedente só aparece na saída. O catálogo tem 5
  sinais: com 2, uma tarefa ruim não enche o repositório, e o que sobra volta a aparecer na avaliação seguinte.
- **Falha não barra.** Sem rede, sem permissão ou sem o `gh`, a ocorrência fica pendente em
  `~/.gateflow/registro-estado.json` e entra na rodada seguinte; a saída do programa continua 0.
- Corrigir, abrir PR e issue com texto livre continuam pedindo o sim.

## Como foi medido
Ensaio real em 01/12/2026, com a configuração ligada e o plugin 0.10.0, sobre a conversa da própria tarefa cortada
antes de as decisões da revisão serem gravadas:
- dois sinais novos com regra viraram duas issues, uma `a validar` e uma `confirmado`; as duas etiquetas foram criadas
  pelo script;
- o mesmo recorte de novo: nenhuma escrita;
- outro recorte com um dos sinais, com a issue dele fechada: um comentário, sem reabrir;
- sem a configuração: nenhuma chamada ao `gh`.

A classificação custou um pedido a mais ao modelo para os dois sinais: 729 tokens de saída, 684 de cache escrito e
88 mil de cache lido, cerca de US$ 0,06 pela tabela de API (US$ 0,03 por sinal). O cache lido cresce com o tamanho da
conversa; sinal conhecido ou sem regra não gasta modelo.

## Alternativas descartadas
- **Perguntar a cada sinal:** é o que havia; o sinal morria na conversa.
- **O modelo escrever a issue:** texto livre pode levar nome de projeto, branch ou trecho de conversa a um
  repositório público.
- **Ligado por padrão, ou por variável no projeto:** quem instala o plugin enviaria dados sem saber.
- **Só um arquivo local dizendo quais sinais já têm issue:** não vale entre máquinas e se perde; a busca no GitHub é
  a fonte, e o arquivo de estado só cobre o atraso dela para a issue recém-criada.
- **Reabrir a issue fechada:** fechar é decisão de quem mantém; o comentário já avisa.

## O que não cobre
- A classificação é julgamento do modelo: pode sair `confirmado` sem ser. O script só garante que há regra escrita.
- Duas máquinas, ou duas sessões ao mesmo tempo, podem abrir duas issues do mesmo sinal: a busca e a criação não são
  uma operação só.
- Issue renomeada deixa de ser achada, e o sinal abre outra. Perdido o arquivo de estado, o sal muda e uma
  ocorrência antiga pode entrar de novo como comentário.
- Sinal novo com regra que o modelo não classificar fica pendente e volta a pedir classificação a cada rodada.
- Mais de 200 issues com "sinal" no título não foram previstas.

## Consequências
- Quem mantém recebe as issues sem pedir; escolher o que entra na fila continua com ele.
- O repositório ganha as etiquetas `confirmado` e `a validar`, criadas pelo script quando faltam.
- Sinal novo no catálogo precisa do campo `numeros`, ou os números dele não saem da máquina.
