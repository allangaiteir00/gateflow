# 0007. Revisor local passa a ser o `/code-review`, e revisão de segurança só onde há contato externo
Status: aceita · 2026-11-30

## Contexto
Sem revisão por IA no CI, o fluxo revisava o diff com um agente do plugin, o `multi-angle-reviewer`. O Claude Code traz `/code-review`, `/security-review` e `/verify`, e o `/code-review` nunca tinha sido comparado com o nosso revisor. O [ADR 0004](0004-fases-isoladas-modelo-e-esforco.md) mediu só um ângulo dele. O fluxo também não tinha passo próprio de segurança.

## Como foi medido
- Dois diffs com defeitos plantados: o de 25 defeitos já usado no ADR 0004 e um novo, com 15 (6 de comportamento removido, 3 quebras fora do diff, 3 de regra do `CLAUDE.md` e 3 de segurança).
- **Nosso:** 4 chamadas em paralelo (ângulos 1, 2, 3 e 8). **Nativo:** `/code-review medium main...<branch>`. **Nativo sem limite:** o mesmo com `--max-findings all`.
- Todos em Sonnet 5.5, esforço médio, com a mesma lista de ferramentas de leitura, 2 execuções por diff, repositório novo em cada uma. CLI 2.1.330. Comando fora da lista foi negado: 7 a 10 por execução no nosso, até 1 nos nativos; quanto isso pesou no nosso custo não foi medido.
- Correção à mão contra o gabarito. US$ estimado pela tabela de preço da API; tokens somam entrada, saída, leitura e gravação de cache.

A regra foi fixada antes de rodar: **substituir** se o `/code-review` achar pelo menos o mesmo nos dois diffs e custar menos; **combinar** se cada um achar, nas duas execuções, defeito que o outro perde nas duas; **manter** nos outros casos. O braço sem limite entrou **depois** do resultado dos outros dois, quando se viu que o corte vinha do limite de 10 achados.

Programas, relatos e notas em [docs/evidencias/21](../evidencias/21/medicao/README.md). As 12 execuções da comparação custaram US$ 2,58.

Depois da troca houve uma segunda rodada, nas mesmas entradas para os dois lados, em Sonnet 5.5 e esforço médio:

- **Duas mudanças reais deste repositório**, o gatilho de segurança (6 arquivos, 272 linhas) e a própria troca (11 arquivos, 328 linhas), sem `docs/evidencias/` e sem o histórico: o revisor antigo (ângulos 1, 2, 3 e 8) e o `/code-review medium --max-findings all`, 1 execução cada. Aqui não há gabarito: procede o achado confirmado no código ([notas](../evidencias/21/resultados/notas-real.json)). A regra, fixada antes: o `/code-review` continua se achar pelo menos os mesmos defeitos importantes gastando menos; perdendo algum, a decisão volta ao dev.
- **Um diff com 9 falhas de segurança plantadas** e 3 trechos seguros: `/security-review` e `/code-review`, 2 execuções cada.
- **O `/simplify`** sobre as duas mudanças reais, numa cópia que ele podia editar, com os testes rodados depois.

Essa rodada custou US$ 7,64, dos quais US$ 1,81 numa primeira tentativa do `/simplify`, perdida porque a edição foi negada no caminho curto da pasta temporária do Windows.

## Decisão

### A revisão local é o `/code-review`, e o `multi-angle-reviewer` sai

| Diff | Revisor | Defeitos achados (execução 1 e 2) | Tokens por execução | US$ por execução | Tempo |
|---|---|---|---|---|---|
| 25 defeitos | nosso | 25 e 25 | 297 mil e 295 mil | 0,40 e 0,39 | 78 s e 66 s |
| 25 defeitos | nativo | 12 e 13 na lista; 25 e 13 com os citados além do limite | 77 mil e 105 mil | 0,09 e 0,10 | 39 s e 39 s |
| 25 defeitos | **nativo sem limite** | **25 e 25** | 106 mil e 130 mil | 0,12 e 0,10 | 48 s e 43 s |
| 15 defeitos | nosso | 15 e 15 | 317 mil e 332 mil | 0,50 e 0,43 | 55 s e 53 s |
| 15 defeitos | nativo | 10 e 10 na lista; 15 e 15 com os citados além do limite | 129 mil e 106 mil | 0,13 e 0,10 | 36 s e 38 s |
| 15 defeitos | **nativo sem limite** | **15 e 15** | 132 mil e 153 mil | 0,11 e 0,11 | 43 s e 44 s |

| Total das 4 execuções | Nosso | Nativo | Nativo sem limite |
|---|---|---|---|
| Tokens | 1,24 milhão | 416 mil | 522 mil |
| US$ estimado | 1,73 | 0,42 | 0,44 |

Nenhum relatou achado falso. Fora do gabarito, achados verdadeiros: 1 do nosso, 5 do nativo sem limite.

No esforço médio o `/code-review` lista no máximo 10 achados, e assim não passa pela regra: em 3 das 4 execuções citou o restante numa nota; numa do diff de 25 não citou, e 12 defeitos sumiram. **Com `--max-findings all`** achou o mesmo que o nosso nos dois diffs, nas duas execuções, com 42% dos tokens e um quarto do US$. Pela regra, substitui.

Nas mudanças reais ele continuou, pela regra:

| Mudança | Revisor | Achados que procedem | Importantes achados | Tokens | US$ | Tempo |
|---|---|---|---|---|---|---|
| gatilho | nosso | 8 | 3 de 6 | 967 mil | 1,06 | 65 s |
| gatilho | **`/code-review`** | **11** | **6 de 6** | 354 mil | 0,30 | 101 s |
| troca | nosso | 1 | 1 de 3 | 1,61 milhão | 1,49 | 92 s |
| troca | **`/code-review`** | **4** | **3 de 3** | 900 mil | 0,52 | 144 s |

No total, 2,58 milhões de tokens e US$ 2,55 no nosso contra 1,25 milhão e US$ 0,83: metade dos tokens e um terço do US$. Importante, aqui, é o que o `/code-review` marcou assim e procede: dos 9, o nosso achou 4, todos como sugestão, e não marcou como impeditivo nenhum defeito que procede. O nosso achou 3 sugestões que o outro perdeu. O nosso relatou 1 achado e o `/code-review` 2 que só existiam porque a cópia não levava `docs/evidencias/`, e o `/code-review`, mais 1 que não procede. O tempo do nosso é o do ângulo mais lento, em paralelo: o `/code-review` demorou mais.

### Como o fluxo chama a revisão
Um subagente `general-purpose` em Sonnet chama a skill `code-review` com `medium --max-findings all <base>...HEAD` e devolve os achados no formato que o `evaluate` lê ([`implementation-workflow`](../../skills/implementation-workflow/SKILL.md) §6). A skill roda no modelo de quem a chama: o subagente existe para a revisão não rodar no modelo da conversa principal. O nível vai escrito porque, sem ele, a skill repete o último que o dev digitou.

Uma execução de cada forma no diff de 15, com a conversa principal em Opus 5.5 ([sondas](../evidencias/21/resultados/sondas.md)). Tokens e US$ somam a conversa principal da sonda.

| Quem chamou a skill | Resultado | Tokens | US$ | Tempo |
|---|---|---|---|---|
| a conversa principal (Opus) | 15 achados, não conferidos contra o gabarito | 156 mil | 0,33 | 47 s |
| subagente em Sonnet | 13 achados, os 15 defeitos | 179 mil | 0,28 | 47 s |
| subagente em Sonnet, com o texto que está no fluxo | 12 achados, os 15 defeitos; formato obedecido e contado pelo `evaluate` | 154 mil | 0,32 (0,15 nos subagentes) | 58 s |

Na última, os achados de quebra fora do diff descrevem a mudança de contrato no arquivo certo, mas não citam o arquivo que quebra; os relatos da comparação citavam.

### Segurança: passo à parte só onde a revisão do CI não a faz

No diff de 9 falhas, o `/code-review` achou mais, gastando menos:

| Comando | Falhas achadas (execução 1 e 2) | Tokens, 2 execuções | US$, 2 execuções |
|---|---|---|---|
| `/code-review` | 9 e 9 | 196 mil | 0,20 |
| `/security-review` | 8 e 7 | 807 mil | 0,41 |

Nenhum dos dois apontou como falha de segurança um trecho seguro, e o `/security-review` não relatou nenhuma falha que o `/code-review` tenha perdido. A chave escrita no código fica fora pelos critérios do próprio `/security-review`; na execução 1, ele diz que não abriu as subtarefas por causa do teto de US$ 0,50 posto pela medição.

Por isso, e por decisão do dev:

| Projeto | Quem olha a segurança |
|---|---|
| sem revisão por IA no CI (inclui o modo Local) | só a revisão local; um segundo revisor sobre o mesmo diff não entra |
| revisão por IA no CI, sem a de segurança | o `/security-review`, quando a mudança tiver contato externo |
| revisão no CI que já faz a de segurança | o CI |

O passo continua na segunda linha porque ali ele é a única leitura local de segurança, e um diff pequeno e inventado não basta para tirá-lo.

### O gatilho: o comando aponta, e a conversa confere o contato externo
O dev pediu que o peso da revisão acompanhe a mudança: sem interação externa, ela não precisa rodar. São dois passos.

1. **O comando.** `checks.py seguranca` lê o diff desde a base e aponta o arquivo sensível pelo caminho (automação, hooks, permissões do Claude Code, ambiente, dependências, nome ligado a acesso ou segredo) e a linha adicionada ou removida que casar com entrada de fora (rota, dado de requisição, webhook), chamada de rede, execução de comando, consulta ao banco, HTML ou desserialização sem proteção, segredo ou TLS. Arquivo `.md` e a pasta `docs/` da raiz ficam de fora. Arquivo de teste só conta pelas regras de automação, permissões e ambiente. As listas estão em [`tools/checks.py`](../../tools/checks.py). Sem item apontado, o passo termina aí, salvo a conversa saber de um contato externo que as listas não viram: então a revisão roda do mesmo jeito.
2. **A conferência.** Havendo itens, a conversa os abre: algum recebe dado ou acesso de fora, fala com outro sistema, traz código de terceiro ou muda quem pode o quê? Com um que seja, ou na dúvida, o `/security-review` roda. Sem nenhum, é dispensado, e a evidência lista cada item e o porquê, antes do "pode abrir".

Quando pede, o comando imprime o intervalo a revisar. Sem `origin/HEAD` o `/security-review` falha antes de começar, e o comando avisa como criar a referência (ou que, sem o remoto `origin`, a revisão não roda). Rodado na própria branch base, ele bloqueia em vez de liberar.

- Nas 32 PRs já mergeadas deste repositório, 14 pediriam a revisão: automação ou hook em 8, execução de comando em 7, segredo ou TLS em 2, HTML sem proteção em 1 (um teste cujo nome o gatilho não reconhece como teste), permissões do Claude Code em 1 ([contagem](../evidencias/21/resultados/gatilho.json)). É a contagem do comando, sem a conferência; as regras de entrada de fora e de rede não acrescentaram nenhuma aqui.
- Num repositório de teste, `/security-review origin/develop...HEAD` relatou só a falha do commit da tarefa e deixou de fora a que já estava na base: US$ 0,12 e 38 s, 1 execução ([sonda](../evidencias/21/resultados/sondas.md)).
- No diff desta própria tarefa, antes e depois das correções da revisão local (36 e 38 arquivos): nenhum achado alto ou médio nas 2 execuções, US$ 0,30 cada, 41 e 50 s, cerca de 325 mil e 309 mil tokens. O gatilho pediu por causa das próprias expressões escritas em `tools/checks.py`, um pedido sem necessidade.
- Sem `origin/HEAD`: falha com `ambiguous argument 'origin/HEAD...'`, sem gastar uso ([sondas](../evidencias/21/resultados/sondas.md)).

### `/simplify` fica fora do fluxo

| Mudança | `/simplify`: tokens, US$ e tempo | `/code-review`: tokens, US$ e tempo |
|---|---|---|
| gatilho | 1,04 milhão, 0,76, 92 s | 354 mil, 0,30, 101 s |
| troca | 1,60 milhão, 1,08, 110 s | 900 mil, 0,52, 144 s |

Ele editou arquivos nas duas e os testes continuaram passando (324 e 333). O que fez foi limpeza pequena: juntou código repetido e testes, e acertou um item do checklist. Nenhum defeito importante. Custou cerca do dobro da revisão e, como muda o código, pediria testes e revisão de novo. Fica fora; o dev pode chamá-lo quando quiser.

### `/verify` fica fora do fluxo
O modelo não consegue chamá-lo: a ferramenta recusa por `disable-model-invocation` e manda pedir ao usuário ([sonda](../evidencias/21/resultados/sondas.md)). Um passo que depende de o dev digitar um comando seria uma parada nova. A prova de que a mudança funciona continua sendo o gate do projeto e, em front, o `ui-tester`.

## Alternativas descartadas
- Manter o `multi-angle-reviewer`: mesmos defeitos achados por cerca de quatro vezes o preço.
- O `/code-review` no limite padrão: perdeu 12 de 25 defeitos numa execução.
- Combinar os dois: custo a mais sem defeito a mais.
- Chamar a skill pela conversa principal: a revisão rodaria no modelo dela.
- Pedir o `/security-review` em todo diff: 18 das 32 PRs não tiveram item apontado pelo comando.
- Rodar a revisão local e o `/security-review` sobre o mesmo diff: no teste, o segundo não achou nada a mais, com cerca de quatro vezes os tokens.
- Só o julgamento do modelo, sem o comando: não dá para saber depois o que ficou sem olhar. Só o comando: ele não sabe se o que apontou tem contato externo.

## Consequências
- O que o nosso revisor olhava e o `/code-review` no esforço médio não olha: reuso, simplificação, eficiência, altitude, contrato da issue e as convenções fora do `CLAUDE.md` (guias e `docs/licoes.md`). Convenções dos guias e contrato da issue passam a ser conferidos pela conversa principal. Reuso, simplificação, eficiência e altitude ficam sem passo no fluxo: o `/simplify` cobre isso e foi medido (acima).
- A instrução da skill fala em até 6 candidatos por ângulo. Nos testes os relatos passaram disso (25 achados em três ângulos), mas nada garante que um diff grande não seja cortado.
- A skill não verifica o que acha: quem verifica cada achado é a conversa principal.
- O comportamento é do Claude Code e muda com ele, sem aviso do plugin. Foi medido na versão 2.1.330; skill indisponível ou relato fora do formato conta como etapa que não rodou.
- Skill ou comando do projeto com o nome `code-review` toma o lugar ([sonda](../evidencias/21/resultados/sondas.md)). O preflight avisa, e o fluxo trata como etapa que não rodou, salvo o dev ter escolhido o local.
- A descrição da skill diz que a escolha do limite fica até `--max-findings default`. Pelo que se lê no programa da CLI 2.1.330, ela só é gravada quando o argumento é digitado pelo usuário; nas sondas, a chamada pelo modelo não gravou chave `codeReview*` na configuração global.
- A [comparação](../evidencias/21/medicao/comparacao.py) do braço "nosso" só roda a partir de um commit que ainda tenha o agente.
- Sem revisão por IA no CI, a segurança fica com o `/code-review`, que não é uma revisão de segurança: achou as 9 falhas de um diff pequeno; em diff grande não foi medido.
- A dispensa é julgamento do modelo e pode errar. Ela fica escrita na evidência, que o dev lê antes de a PR abrir.
- O comando do gatilho é por texto. Aponta sem necessidade (uma linha que só cita `secret`, um `re.exec(texto)`, um arquivo `design-tokens.css` ou `AUTHORS`) e deixa passar o que não tem essas marcas, como um caminho de arquivo montado com o que o usuário digitou, outra biblioteca de rede ou um consumidor de fila. Contra isso há só a conversa, que chama a revisão quando sabe de um contato externo não apontado, o que também é julgamento.
- Arquivo novo sem `git add` só gera aviso: o fluxo faz commit antes de rodar o comando.
- Arquivo cujo nome o git escreve entre aspas escapa das regras por linha (as por caminho valem). É raro, e o Windows nem aceita aspas no nome.
- O `/security-review` não olha negação de serviço, limite de requisições nem segredo gravado em disco, e só relata o que julga ter mais de 80% de certeza.
- Ele traz a lista de arquivos contra a branch padrão mesmo com o intervalo restrito. Nas 3 execuções com intervalo o relato ficou nele; quanto isso pesa no custo não foi medido.
- **Não medido:** o `/code-review` em esforço acima do médio ou em outro modelo; menos ângulos no nosso revisor; se o `/security-review` acha algo que a revisão perde em projeto real (nos testes não achou); se a conferência do contato externo acerta ao dispensar; projetos grandes.
- 1 ou 2 execuções por diff, em projetos pequenos, mostram a direção, não provam. Nas mudanças reais, quem corrigiu os relatos foi a conversa que implementou a tarefa.
