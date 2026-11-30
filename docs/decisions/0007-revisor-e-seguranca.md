# 0007. Revisor local passa a ser o `/code-review`, e segurança com gatilho por caminho e texto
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

### Como o fluxo chama a revisão
Um subagente `general-purpose` em Sonnet chama a skill `code-review` com `medium --max-findings all <base>...HEAD` e devolve os achados no formato que o `evaluate` lê ([`implementation-workflow`](../../skills/implementation-workflow/SKILL.md) §6). A skill roda no modelo de quem a chama: o subagente existe para a revisão não rodar no modelo da conversa principal. O nível vai escrito porque, sem ele, a skill repete o último que o dev digitou.

Uma execução de cada forma no diff de 15, com a conversa principal em Opus 5.5 ([sondas](../evidencias/21/resultados/sondas.md)). Tokens e US$ somam a conversa principal da sonda.

| Quem chamou a skill | Resultado | Tokens | US$ | Tempo |
|---|---|---|---|---|
| a conversa principal (Opus) | 15 achados, não conferidos contra o gabarito | 156 mil | 0,33 | 47 s |
| subagente em Sonnet | 13 achados, os 15 defeitos | 179 mil | 0,28 | 47 s |
| subagente em Sonnet, com o texto que está no fluxo | 12 achados, os 15 defeitos; formato obedecido e contado pelo `evaluate` | 154 mil | 0,32 (0,15 nos subagentes) | 58 s |

Na última, os achados de quebra fora do diff descrevem a mudança de contrato no arquivo certo, mas não citam o arquivo que quebra; os relatos da comparação citavam.

### `/security-review` quando o `checks.py seguranca` pedir
Antes da evidência, o comando lê o diff desde a base e pede a revisão quando mudar um arquivo sensível pelo caminho (automação, hooks, permissões do Claude Code, ambiente, dependências, nome ligado a acesso ou segredo) ou quando uma linha adicionada ou removida casar com execução de comando, consulta ao banco, HTML ou desserialização sem proteção, segredo ou TLS. Texto e `docs/` ficam de fora. Arquivo de teste só conta pelas regras de automação, permissões e ambiente. As listas estão em [`tools/checks.py`](../../tools/checks.py). Vale com ou sem revisão no CI, salvo CI que já faça a revisão de segurança.

Quando pede, o comando imprime o intervalo a revisar. Sem `origin/HEAD` o `/security-review` falha antes de começar, e o comando avisa como criar a referência (ou que, sem o remoto `origin`, a revisão não roda). Rodado na própria branch base, ele bloqueia em vez de liberar.

- Nas 32 PRs já mergeadas deste repositório, 13 pediriam a revisão: automação ou hook em 8, execução de comando em 7, segredo ou TLS em 2, permissões do Claude Code em 1 ([contagem](../evidencias/21/resultados/gatilho.json)).
- Num repositório de teste, `/security-review origin/develop...HEAD` relatou só a falha do commit da tarefa e deixou de fora a que já estava na base: US$ 0,12 e 38 s, 1 execução ([sonda](../evidencias/21/resultados/sondas.md)).
- No diff desta própria tarefa, antes e depois das correções da revisão local (36 e 38 arquivos): nenhum achado alto ou médio nas 2 execuções, US$ 0,30 cada, 41 e 50 s, cerca de 325 mil e 309 mil tokens. O gatilho pediu por causa das próprias expressões escritas em `tools/checks.py`, um pedido sem necessidade.
- Sem `origin/HEAD`: falha com `ambiguous argument 'origin/HEAD...'`, sem gastar uso ([sondas](../evidencias/21/resultados/sondas.md)).

### `/verify` fica fora do fluxo
O modelo não consegue chamá-lo: a ferramenta recusa por `disable-model-invocation` e manda pedir ao usuário ([sonda](../evidencias/21/resultados/sondas.md)). Um passo que depende de o dev digitar um comando seria uma parada nova. A prova de que a mudança funciona continua sendo o gate do projeto e, em front, o `ui-tester`.

## Alternativas descartadas
- Manter o `multi-angle-reviewer`: mesmos defeitos achados por cerca de quatro vezes o preço.
- O `/code-review` no limite padrão: perdeu 12 de 25 defeitos numa execução.
- Combinar os dois: custo a mais sem defeito a mais.
- Chamar a skill pela conversa principal: a revisão rodaria no modelo dela.
- Pedir o `/security-review` em todo diff: 19 das 32 PRs não tocaram área sensível pelo critério acima.
- Julgamento do modelo como gatilho: não dá para conferir depois por que não rodou.

## Consequências
- O que o nosso revisor olhava e o `/code-review` no esforço médio não olha: reuso, simplificação, eficiência, altitude, contrato da issue e as convenções fora do `CLAUDE.md` (guias e `docs/licoes.md`). Convenções dos guias e contrato da issue passam a ser conferidos pela conversa principal. Reuso, simplificação, eficiência e altitude ficam sem passo no fluxo: o `/simplify` cobre isso, mas aplica as correções e não foi medido.
- A instrução da skill fala em até 6 candidatos por ângulo. Nos testes os relatos passaram disso (25 achados em três ângulos), mas nada garante que um diff grande não seja cortado.
- A skill não verifica o que acha: quem verifica cada achado é a conversa principal.
- O comportamento é do Claude Code e muda com ele, sem aviso do plugin. Foi medido na versão 2.1.330; skill indisponível ou relato fora do formato conta como etapa que não rodou.
- Skill ou comando do projeto com o nome `code-review` toma o lugar ([sonda](../evidencias/21/resultados/sondas.md)). O preflight avisa, e o fluxo trata como etapa que não rodou, salvo o dev ter escolhido o local.
- A descrição da skill diz que a escolha do limite fica até `--max-findings default`. Pelo que se lê no programa da CLI 2.1.330, ela só é gravada quando o argumento é digitado pelo usuário; nas sondas, a chamada pelo modelo não gravou chave `codeReview*` na configuração global.
- A [comparação](../evidencias/21/medicao/comparacao.py) do braço "nosso" só roda a partir de um commit que ainda tenha o agente.
- O gatilho de segurança é por texto. Pede revisão sem necessidade (uma linha que só cita `secret`, um `re.exec(texto)`, um arquivo `design-tokens.css` ou `AUTHORS`) e deixa passar o que não tem essas marcas, como um caminho de arquivo montado com o que o usuário digitou.
- O `/security-review` não olha negação de serviço, limite de requisições nem segredo gravado em disco, e só relata o que julga ter mais de 80% de certeza.
- Ele traz a lista de arquivos contra a branch padrão mesmo com o intervalo restrito. Nas 3 execuções com intervalo o relato ficou nele; quanto isso pesa no custo não foi medido.
- **Não medido:** o `/code-review` em esforço acima do médio ou em outro modelo; menos ângulos no nosso revisor; se o `/security-review` acha algo que a revisão perde (no diff de 15, os três braços acharam os 3 defeitos de segurança); projetos grandes.
- 2 execuções por diff, em projetos pequenos montados para o teste, mostram a direção, não provam.
