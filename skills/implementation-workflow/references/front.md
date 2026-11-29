> `<RAIZ>` = pasta do plugin gateflow, informada na skill que mandou ler este arquivo.

# Referência: issue que toca front (UX, QA, iteração visual, prints)

Carregue este arquivo **só quando a issue tocar front**. Issue de endpoint/model/migration/comando
não precisa de nada daqui. O fluxograma dos dois agentes está em `../ux-qa-flow.md`.

## Antes de codar o front

**Tela/componente novo de usuário → rode o agente `ux-designer` antes do primeiro código de
front.** Ele audita estados do componente, exceção, facilidade de uso, navegação feliz,
reversibilidade, confirmação em ação de alto volume, um lugar só pra decidir, vocabulário
consistente, reuso do design system e escalonamento, comparando com telas comparáveis do repo (ou,
sem comparável local, com produtos de mercado). Vale inclusive para tela de parâmetro/configuração
com botão salvar; não vale para ajuste cosmético isolado (cor/espaçamento/copy). Ordem padrão:
backend implementado → `ux-designer` → front (o desenho quase sempre depende do contrato do
backend). Pular esse passo numa tela que era exatamente o caso de uso custou 5 rodadas de feedback
manual do arquiteto depois da PR aberta (#397).

**Objeto de domínio que já aparece em OUTRA tela: audite a tabela existente antes de desenhar
coluna, rótulo e ordem — é auditoria, não inspiração.**
`grep -rn "<model_snake>\|<campo característico>" --include=*.html --include=*.js apps/`, e leia o
`table_head` + as funções de célula de cada resultado. Desenhar sem ler a tabela de referência que
já existia custou 65m10s em 4 versões de tabela (#434).

## A ferramenta fixa — nunca improvise Playwright

**Nunca escreva automação de navegador por conta própria**: nada de banco descartável, seed fake,
`npm install playwright` no projeto ou script de debug na hora. Isso custou ~2h30 e foi refeito do
zero (#283). `<RAIZ>/tools/ux-check/` é um projeto Node global, fora de qualquer repositório,
com Playwright + `@axe-core/playwright` instalados e um usuário de teste
fixo, credenciais em `.claude/settings.local.json` → `env`.

Sinal de que o gate mecânico do front terminou: `migrate` (aditivo) + `collectstatic --noinput` +
`runserver` contra o **banco de dev real** (nunca um descartável). Depois:

```
node <RAIZ>/tools/ux-check/check.js /painel/rota-1/ /painel/rota-2/   # sem interação
node <RAIZ>/tools/ux-check/check.js --flow fluxo.json               # com ação de usuário
```

Ele loga com o usuário fixo, navega, tira screenshot (`<RAIZ>/tools/ux-check/screenshots/<projeto>/`) e roda
`axe-core` (WCAG 2A/2AA + best-practices), imprimindo violações por impacto com seletor exato;
sai não-zero com `critical`/`serious` ou erro de página. Trate como sinal de revisão: confirme cada
achado antes de corrigir. O formato do JSON e a lista de `action` estão no cabeçalho do
`check.js` — releia antes de montar o primeiro fluxo, a lista cresce: `screenshot` e `expectSelector`
não existem, e inventá-los custou 12 execuções falhas numa issue (#460). **Clique no `<label>`, não
no `<input>`**: checkbox e rádio do DS têm o input invisível e o Playwright recusa o clique (#460).

O navegador abre **visível** por padrão (`GATEFLOW_UX_CHECK_HEADLESS=false`, `GATEFLOW_UX_CHECK_SLOWMO=250`)
porque o arquiteto acompanha ao vivo; só caia pra headless numa máquina sem display.

**Continua proibido:** instalar Playwright de novo, banco descartável, script ad hoc, qualquer
usuário além do fixo. Se a tela exigir permissão que o usuário fixo não tem, **pare e pergunte**.

**Não abra screenshot com `Read`** — nem o gerado por você, nem o do agente `ui-tester`. O achado vem do
passo do fluxo, do axe-core ou do template; o PNG custa por rodada e raramente decide algo. Exceção:
dúvida genuinamente visual (alinhamento, sobreposição, geometria) que nenhuma asserção responde —
aí abra **um** print, o do estado em questão.

## O agente `ui-tester` — o gate do front

- **Front tocado → o agente `ui-tester` roda sempre, ANTES do primeiro push** — nunca depois da PR aberta.
  Agente `ui-tester` ausente da lista de agentes da sessão não dispensa o gate: pare e pergunte ao
  arquiteto (seção 1 do core, "Etapa do processo que não pode rodar").
  Roda tenha a issue passado pelo `ux-designer` ou não: um audita o desenho antes de codar, o outro
  testa o resultado depois. Ele monta o fluxo em JSON a partir dos critérios de aceite, procura em
  `docs/decisions/` um ADR do domínio da tela e testa o que o ADR decidiu, não só o que a issue pede.
- **A PR não abre no fim do gate mecânico — abre com o aval visual explícito do arquiteto.** Gate
  verde e `ui-tester` limpo provam que a tela funciona, não que é a tela que o time quer. Entregue os prints
  dos estados, diga o que falta decidir e **pare** até um "aprovado, pode abrir PR". Abrir antes
  custou 7h19min de implementação depois da PR aberta, 6 rodadas de CI e 3 `CHANGES_REQUESTED` — uma
  delas só para dizer que o corpo da PR já não descrevia o diff (#434). Issue sem front não tem esse
  portão: o gate mecânico é o único juiz.

## O que o fluxo do `ui-tester` tem que cobrir — piso mínimo de tela com tabela

Carregar a página e ver a tabela **não** é teste de tabela. Pense no cliente: ele consulta, filtra,
ordena, pagina e muda de ideia. O fluxo (`--flow`) exercita, com verificação de resultado (nunca só
`expectVisible` do container):

1. **Busca livre**: termo com resultado (contador muda, linhas casam) e termo sem resultado (estado vazio).
2. **Cada filtro, um por um**: opção real, e **toda** linha visível respeita o recorte; mais uma combinação de 2-3 filtros com os badges ativos.
3. **"Limpar tudo"**: badges somem, campos voltam ao inicial.
4. **Paginação de verdade**: página 2 com a **primeira linha mudando** (o controle existir não prova nada).
5. **Tamanho de página**: 12 → 24, conferindo a quantidade de linhas.
6. **Toda coluna ordenável** no ciclo asc → desc → padrão, conferindo que a ordem muda; e que a coluna não-ordenável não virou botão.
7. **Filtro pela URL** (`?filtro=valor`) consultando sozinho, e **recarga** restaurando do `localStorage` sem consultar.
8. **Placeholder de dado ausente em cada coluna**: ordene pela coluna que expõe o vazio e olhe a linha real.

O item 8 não é opcional: a validação do caminho feliz passou, e o `ui-tester` rodando os oito achou `0`
exibido como EAN válido em 1.832 de 29.474 linhas (`row.ean || '—'` não pega `'0'`) — dado real,
invisível em teste com fábrica, encontrado depois da PR **já aprovada** (#434).

## Iteração visual — as rodadas de ajuste depois do `ui-tester`

- **Suba o `runserver` uma vez só e mantenha vivo entre as rodadas** — uma sequência de ~7 ajustes
  subiu e matou o servidor 8 vezes à toa (#397). Mas **rode `collectstatic` depois de cada edição de
  JS/CSS**: este projeto usa `ManifestStaticFilesStorage`, então o `{% static %}` resolve pelo
  manifesto pós-processado e o navegador recebe a cópia coletada, não o arquivo do disco. A #438
  perdeu uma rodada de conferência visual concluindo que a mudança "não pegou" porque esta nota
  dizia o contrário.
- **Suba o `runserver` sem `--noreload` quando for iterar em template.** Com ele, o loader cacheado
  serve o template compilado antigo: 2 rodadas do `ui-tester` reportando a versão anterior, com o arquivo em
  disco correto (#438).
- **Um arquivo de fluxo por estado da tela, nomeado pelo estado e reexecutado a cada rodada.**
  `fluxo-vinculo-sugerido.json`, `fluxo-sem-imagem.json` — não `flow-final-b.json`. Uma issue deixou
  **52** `flow-*.json` no scratchpad porque cada conferência escreveu um fluxo novo (#434).
- **Fluxo que grava (salvar, publicar, atribuir) suja o estado do próximo.** Rode-o por último, ou
  restaure o registro antes da rodada seguinte — dois fluxos quebraram por rascunho deixado pelo
  anterior e foram diagnosticados como regressão antes de ser só ordem de execução (#460).
- **Dois fluxos no mesmo arquivo compartilham `localStorage`** — o filtro de um vaza pro próximo
  (`filter-storage.js`) e o print sai vazio. Um fluxo por invocação do `check.js`, ou passe **todos**
  os filtros na URL do fluxo seguinte, inclusive os que você quer vazios (#434).
- **CSS compartilhado do design system: anote a geometria atual antes de editar e valide nos dois
  extremos depois** (estado vazio e menor viewport, não só o caso feliz). Um ajuste de moldura levou
  6 rodadas em 23 minutos, 3 delas regressão própria — todas visíveis exatamente nesses extremos
  (#434).

## Prints no comentário da PR

Quem monta o material é a skill `/evidence` — os prints saem dos fluxos que o `ui-tester` já rodou (um
fluxo por estado, um print por seção) e vão para `temp/evidencia/evidencia-<issue>/`, junto do `RESUMO.md`,
com prefixo numérico na ordem do texto:

```
temp/evidencia/evidencia-434/RESUMO.md
temp/evidencia/evidencia-434/01-consulta-filtro-status-atual.png
temp/evidencia/evidencia-434/02-consulta-vinculo-sugerido.png
```

Não gere print novo para um estado que o `ui-tester` já produziu — copie do diretório de screenshots do
`ux-check`.

**Capture a evidência depois que a iteração visual fechar, não durante.** Print tirado no meio das
rodadas de ajuste envelhece na rodada seguinte: 16 capturas, 8 refeitas porque o rodapé e o card
mudaram depois (#460).

**Anexar a imagem é manual** — o upload de anexo é endpoint interno do editor web do GitHub, o `gh`
não expõe, e commitar PNG na branch foi recusado pelo arquiteto (#434). Deixe em cada seção um
marcador em itálico com o nome exato do arquivo, poste o comentário
e entregue a pasta + a ordem ao arquiteto — postar é decisão e ação dele.

## Checklist de front

- [ ] Tela/componente novo passou pelo `ux-designer` antes do primeiro código de front.
- [ ] Tabela de objeto que já aparece em outra tela: `table_head` + células da existente auditados antes de definir coluna, rótulo e ordem.
- [ ] `migrate` + `collectstatic` + `runserver` contra o banco de dev real; `runserver` único, vivo entre as rodadas de ajuste.
- [ ] `collectstatic` rodado depois de **cada** edição de JS/CSS (manifesto pós-processado), e o `runserver` reiniciado depois de editar template com `--noreload`.
- [ ] Arquivo de `designsystem/**` escrito por script conferido em LF — o `.gitattributes` força `eol=lf` e o `biome ci` reprova CRLF.
- [ ] Agente `ui-tester` rodou **antes do primeiro push**, via `check.js --flow`, sem Playwright novo, banco descartável ou usuário além do fixo.
- [ ] Fluxo de tabela cobriu os 8 itens do piso mínimo, incluindo o placeholder de dado ausente por coluna.
- [ ] Um arquivo de fluxo por estado, reexecutado entre rodadas; um fluxo por invocação (ou todos os filtros na URL).
- [ ] Fluxo que grava rodado por último, ou o registro restaurado antes da rodada seguinte.
- [ ] Evidência capturada só depois de a iteração visual fechar.
- [ ] CSS compartilhado: geometria anotada antes, validada depois no estado vazio e no menor viewport.
- [ ] Nenhum screenshot aberto com `Read` sem dúvida visual que só o print resolve.
- [ ] PR aberta só depois do "aprovado, pode abrir PR" do arquiteto.
- [ ] `/evidence` rodada: `temp/evidencia/evidencia-<issue>/` com o RESUMO.md e um print por estado, marcador em itálico, pasta e ordem entregues ao arquiteto.
