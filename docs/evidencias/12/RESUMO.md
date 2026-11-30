# Evidência da issue #12: diminuir a saída de ferramentas

- **Branch:** `feat/12-saida-de-ferramentas`, criada da `develop` em 4a1453c e atualizada até c11fc56 antes da PR, sem conflito
- **Commits:** `0923a18` (entrega), `4a65db6` (ajustes da revisão local), `103e2de` (merge da `develop`)
- **Estado:** PR para a `develop` aprovada pelo dev em 29/11

## O que o dev precisa saber

1. **Os dois critérios foram cumpridos só em parte.** O ganho apareceu no diff pequeno e não no grande; a economia por tarefa inteira só se mede depois da liberação. A PR abre assim: nos casos medidos não ficou mais caro e o revisor não perdeu defeito.
2. **Uma frase vai sem medição:** a que manda citar a linha do arquivo, e não a do diff lido.

## Veredito

**Melhorou em diff pequeno. Em diff grande ficou igual. A tarefa inteira ainda não está provada.**

Só o revisor foi medido, em casos controlados. "Saída" é o que as ferramentas devolveram a ele, em caracteres; os tokens incluem o cache.

| Caso | Saída de ferramenta | Tokens | Custo por chamada, a preço de API |
|---|---|---|---|
| Diff pequeno, 25 defeitos plantados (3 execuções por lado) | 13,1 mil → 9,5 mil (**−28%**) | 135 mil → 88 mil (**−35%**) | US$ 0,22 → 0,16 (**−25%**) |
| Diff grande, soma de dois ângulos (2 execuções por lado em cada) | 191 mil → 206 mil (**+8%**) | 888 mil → 835 mil (−6%) | US$ 0,87 → 0,87 (igual) |

A medição custou **US$ 5,76** a preço de API: acima dos US$ 4,5 estimados, porque houve uma rodada a mais, e dentro do teto de US$ 6.

**Vale a pena?** A mudança são poucas linhas de texto e não encareceu nada do que foi medido. O ganho confirmado é modesto e vale para diff pequeno. A amostra é pequena e não mede uma tarefa real.

## O que foi feito

### De onde vinha a saída
Nas transcrições locais (só números agregados), em caracteres:

| | repositório do gateflow | projeto de referência |
|---|---|---|
| Saída de ferramentas, conversa e subagentes | 10,3 milhões | 6,9 milhões |
| Parte que vem de `Bash` e `Read` | 78% | 85% |
| Parte do `multi-angle-reviewer` | 40% | 34% |

O maior gasto era o revisor. O fluxo mandava passar o diff no pedido, mas em nenhuma das 95 execuções isso aconteceu: cada revisor buscava o diff de novo, várias vezes, e lia arquivos inteiros.

### O que muda no fluxo
- **Revisão local:** quem chama grava o diff uma vez num arquivo (`temp/diff-<issue>.patch`) e passa o caminho a todos os revisores. Gravar em arquivo não devolve o diff para a conversa. Colar o diff no pedido custaria texto escrito uma vez por revisor.
- **Revisor:** lê esse arquivo uma vez, não refaz o diff, e no código ao redor procura o trecho antes de ler. A linha de cada achado é a do arquivo.
- **Regra geral de leitura:** arquivo grande se lê por trecho; do diff vem primeiro o resumo; comando que só confirma roda no modo curto; saída longa vai para arquivo.
- **Conferência volumosa** de que só a conclusão interessa pode ir para um subagente.
- **Auditor:** em arquivo grande, procura o trecho antes de ler.

Nenhum agente novo, nenhuma `description` alterada, nenhuma parada nem formato de saída mudou.

## Desvios

1. **Critério "os tokens de saída por tarefa caem": parcial.** A instalação segue na 0.8.0 até a liberação, então não há tarefa real feita com o texto novo. A conversa principal não foi medida. No revisor, a saída caiu no diff pequeno e subiu 8% no grande, com menos chamadas e os tokens um pouco abaixo.
2. **Critério "a qualidade não piora": parcial.** O que dá para dizer:
   - nos defeitos plantados, antes e depois descreveram os 25. Pelo local do achado são 24 ou 25 por execução; o que faltou em 5 execuções está descrito dentro de outro achado (conferido lendo os relatórios);
   - no diff grande, os achados foram conferidos e são reais: 4 diferentes antes e 5 depois, com 1 em comum. Isso é variação entre execuções, não prova de melhora;
   - rodadas de revisão e retrabalho só aparecem em tarefas reais.
3. **Uma variante com queda maior foi descartada.** Para baixar a saída no diff grande, o revisor passou a ler o diff por arquivo, deixando teste e documento de fora. A saída caiu 24% e os tokens 40%, com 1 execução por ângulo. A revisão local mostrou que os testes deixaram de ser lidos: parte da economia era revisar menos. Voltou o texto que lê o diff inteiro. Os resultados dela estão guardados como `ajuste`.
4. **Nenhuma ferramenta do plugin mudou.** A saída delas já é curta: `checks.py` cerca de 150 caracteres, `preflight.py` de 1,2 a 2,6 mil, `check.js` cerca de 2,2 mil por chamada.
5. **Imagens abertas com `Read`:** nada novo. A regra que limita isso já está na `develop`, ainda não liberada.
6. **"Comando silencioso"** entrou como "modo curto do próprio programa". A proibição de cortar a saída dos testes (`tail`, `head`) continua, porque o corte esconde a lista de falhas.
7. **Fora do escopo desta entrega:** os revisores acharam, no portão de envio já mergeado (#15), comandos que passavam sem conferência ou eram lidos errado. Foi corrigido em tarefa separada (PR #70), já na `develop`.

## O que sustenta isso

**Revisão local** (`multi-angle-reviewer`):
- ângulo 8, convenções: nenhum achado;
- ângulo 1, linha a linha: 2 impeditivos, os dois aceitos e corrigidos em `4a65db6` (testes sem leitura na variante; linha do achado deslocada).

**Contrato da issue** (ângulo 9): não rodou em revisor. Foi conferido pela própria conversa que fez a entrega, sem revisão independente, e o resultado são os desvios 1 e 2.

**Gate:**
- depois do merge da `develop` (`103e2de`), antes da PR: suíte inteira, 310 testes ok em 264 s; `verifica.py` ok (0.8.0, 12 componentes); `ruff check .` (0.15.4) ok; `claude plugin validate .` passou com os avisos que já existiam;
- em `0923a18`: `python -m unittest discover -s tools/tests`, 304 testes ok, cerca de 285 s;
- depois da correção, que só toca o texto do revisor: `python tools/verifica.py` ok (0.8.0, 12 componentes); `claude plugin validate .` passou com os avisos que já existiam; `ruff check .` ok; `test_retomada.py`, 27 testes ok em 14 s; os 35 trechos de parada citados pelos evals continuam no texto.

**Não rodado:**
- nova revisão depois da correção: o texto voltou ao já medido, mais a frase sobre a linha;
- evals pagos (as paradas não mudaram), biome e `ux-check` (não há JavaScript novo);
- `ruff` na versão do CI (0.17.6); o local é 0.15.4.

**Medição** (programa e relatórios em [medicao](medicao/README.md) e `resultados/`): `claude-sonnet-5-5`, esforço médio, 19 execuções sem erro. "Antes" é o revisor da `develop` sem o diff no pedido; "depois" é o texto novo com o diff em arquivo, então o efeito é o das duas mudanças juntas. Nas execuções, o revisor só podia ler: parte das tentativas de rodar comando foi negada, nos dois lados.

## Para colar

Closes #12

## O que muda

- Revisão local: o diff é gravado uma vez em `temp/diff-<issue>.patch` e todos os revisores leem o arquivo.
- `multi-angle-reviewer`: lê o diff uma vez, procura o trecho antes de ler o código ao redor e cita a linha do arquivo.
- Fluxo e auditor: regra curta de leitura por trecho, modo curto dos comandos e saída longa em arquivo.

## Como foi testado

- Com a `develop` já na branch: 310 testes ok, `verifica.py`, `plugin validate` e `ruff` ok.
- Medição do revisor, antes e depois. Diff pequeno com 25 defeitos plantados: saída de ferramenta −28%, tokens −35%, custo −25%, os 25 descritos nos dois lados. Diff grande: saída +8%, tokens −6%, custo igual, achados reais nos dois lados.
- Revisão local: dois impeditivos, corrigidos.

## O que ficou de fora

- Os dois critérios ficam em parte: o efeito numa tarefa inteira (tokens, rodadas de revisão e retrabalho) só se mede depois da liberação. A conversa principal não foi medida.
- A frase sobre o número da linha não foi medida.
- Na liberação: registrar em qual tarefa do projeto de referência a versão entrou.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
