> `<RAIZ>` = pasta do plugin gateflow, informada na skill que mandou ler este arquivo.

# Referência: issue que toca front (UX, QA, iteração visual, prints)

Carregue este arquivo **só quando a issue tocar front**. Issue só de backend não precisa de nada
daqui. O fluxograma dos dois agentes está em `../ux-qa-flow.md`.

## Antes de codar o front

**Tela/componente novo de usuário → rode o agente `ux-designer` antes do primeiro código de
front.** Ele audita o desenho (estados, exceções, reversibilidade, vocabulário, reuso do design
system, escalonamento) comparando com telas comparáveis do repo (ou, sem comparável local, com
produtos de mercado). Vale inclusive para tela de parâmetro com botão salvar; não vale para ajuste
cosmético isolado (cor/espaçamento/copy). Ordem padrão: backend implementado → `ux-designer` → front
(o desenho quase sempre depende do contrato do backend).

**Objeto de domínio que já aparece em OUTRA tela: audite a tabela existente antes de desenhar
coluna, rótulo e ordem — é auditoria, não inspiração.** Procure pelo nome do objeto e por um campo
característico no código de front, e leia o cabeçalho e as funções de célula de cada resultado.

## A ferramenta fixa — nunca improvise Playwright

**Nunca escreva automação de navegador por conta própria**: nada de banco descartável, seed fake,
instalar Playwright no projeto ou script de debug na hora. `<RAIZ>/tools/ux-check/` é um projeto Node
do plugin, fora do repositório testado, com Playwright + `@axe-core/playwright` e um usuário de teste
fixo, credenciais em `.claude/settings.local.json` → `env`.

Sinal de que o gate mecânico do front terminou: aplicação no ar pelos comandos do projeto (migrações
aplicadas, assets gerados) contra o **banco de dev real** (nunca um descartável). Depois:

```
node <RAIZ>/tools/ux-check/check.js /rota-1/ /rota-2/    # sem interação
node <RAIZ>/tools/ux-check/check.js --flow fluxo.json    # com ação de usuário
```

Ele loga com o usuário fixo, navega, tira screenshot (`<RAIZ>/tools/ux-check/screenshots/<projeto>/`)
e roda `axe-core` (WCAG 2A/2AA + best-practices), imprimindo violações por impacto com seletor exato;
sai não-zero com `critical`/`serious` ou erro de página. Trate como sinal de revisão: confirme cada
achado antes de corrigir. URL, tela de login e site sem login se configuram por variável, listada no
cabeçalho do `check.js`, junto do formato do JSON e das `action` — releia antes de montar o primeiro
fluxo; `action` inventada não existe. **Clique no `<label>`, não no `<input>`**, quando o checkbox ou
rádio for estilizado: o input fica invisível e o clique é recusado.

O navegador roda **sem janela** por padrão, para não ocupar a tela do dev, e os prints saem igual.
Só com o pedido do dev abra a janela (`GATEFLOW_UX_CHECK_HEADLESS=false`, com pausa de
`GATEFLOW_UX_CHECK_SLOWMO=250` entre as ações).

**Continua proibido:** instalar outro Playwright, banco descartável, script ad hoc, qualquer usuário
além do fixo. Se a tela exigir permissão que o usuário fixo não tem, **pare e pergunte**.

O relatório avisa, em `transbordo:`, o texto que sai da caixa ou é cortado: é pista a conferir e não
muda o resultado.

**Quem olha print é o `ui-tester`, na conferência visual** (abaixo). Fora dela, não abra screenshot
com `Read` — nem o gerado por você, nem o do agente: o achado vem do passo do fluxo, do axe-core ou
do código, e o PNG custa por rodada. Exceção: dúvida genuinamente visual que nenhuma asserção
responde — aí abra **um** print, o do estado em questão.

## O agente `ui-tester` — o gate do front

- **Front tocado → o agente `ui-tester` roda sempre, ANTES do primeiro push** — nunca depois da PR
  aberta. Agente ausente da lista de agentes da sessão não dispensa o gate: pare e pergunte ao dev
  (seção 1 do core, "Etapa do processo que não pode rodar"). Roda tenha a issue passado pelo
  `ux-designer` ou não: um audita o desenho antes de codar, o outro testa o resultado depois. Ele
  monta o fluxo em JSON a partir dos critérios de aceite, procura em `docs/decisions/` um ADR do
  domínio da tela e testa o que o ADR decidiu, não só o que a issue pede.
- **Fluxo sem falha → conferência visual** (regra 6 do agente): prints da tela alterada em 1280x720
  e 375x812, no máximo 2 telas e 6 prints por rodada. Achado e pergunta ao dev vão
  para a evidência em "O que falta você decidir", e o não exercitado em "O que não foi conferido",
  antes do "pode abrir"; correção visual, com o sim do dev.
- **A PR não abre no fim do gate mecânico — abre com o aval visual explícito do dev.** Gate verde e
  `ui-tester` limpo provam que a tela funciona, não que é a tela que o time quer. Entregue a evidência
  com os prints, diga o que falta decidir e **pare** até o "pode abrir". Issue sem front não tem esse
  portão visual.

## O que o fluxo do `ui-tester` tem que cobrir — piso mínimo de tela com tabela

Carregar a página e ver a tabela **não** é teste de tabela. Pense no cliente: ele consulta, filtra,
ordena, pagina e muda de ideia. O fluxo (`--flow`) exercita o que a tela tiver, com verificação de
resultado (nunca só `expectVisible` do container):

1. **Busca livre**: termo com resultado (contador muda, linhas casam) e termo sem resultado (estado vazio).
2. **Cada filtro, um por um**: opção real, e **toda** linha visível respeita o recorte; mais uma combinação de 2-3 filtros com os indicadores ativos.
3. **Limpar filtros**: indicadores somem, campos voltam ao inicial.
4. **Paginação de verdade**: página 2 com a **primeira linha mudando** (o controle existir não prova nada).
5. **Tamanho de página**: troque e confira a quantidade de linhas.
6. **Toda coluna ordenável** no ciclo completo, conferindo que a ordem muda; a não-ordenável não virou botão.
7. **Estado guardado**: filtro pela URL consultando sozinho, e a recarga restaurando só o que a tela promete.
8. **Dado ausente em cada coluna**: ordene pela coluna que expõe o vazio e olhe a linha real.

O item 8 não é opcional: valor sentinela (`0`, texto vazio) exibido como dado válido só aparece com
dado real, nunca em teste com fábrica.

## Iteração visual — as rodadas de ajuste depois do `ui-tester`

- **Suba o servidor uma vez só e mantenha vivo entre as rodadas**, mas **confirme que ele entrega a
  versão nova**: build de assets, manifesto de estáticos ou cache de template podem servir a cópia
  antiga e fazer parecer que a mudança "não pegou".
- **Um arquivo de fluxo por estado da tela, nomeado pelo estado e reexecutado a cada rodada**
  (`fluxo-sem-imagem.json`, não `flow-final-b.json`).
- **Fluxo que grava (salvar, publicar, atribuir) suja o estado do próximo.** Rode-o por último, ou
  restaure o registro antes da rodada seguinte.
- **Com login, os fluxos do mesmo arquivo compartilham o armazenamento do navegador** — o filtro de um
  vaza pro próximo e o print sai vazio. Um fluxo por invocação do `check.js`, ou passe **todos** os
  filtros na URL do fluxo seguinte, inclusive os que você quer vazios.
- **CSS compartilhado do design system: anote a geometria atual antes de editar e valide nos dois
  extremos depois** (estado vazio e menor viewport, não só o caso feliz).

## Prints da evidência

Quem monta o material é a skill `/evidence` — os prints saem dos fluxos que o `ui-tester` já rodou e
vão para `temp/evidencia/evidencia-<issue>/`, junto do `RESUMO.md`, com prefixo numérico na ordem do
texto. Entram só os que ajudam a entender a entrega, como imagem markdown junto da frase que ilustram:

```
temp/evidencia/evidencia-<issue>/RESUMO.md
temp/evidencia/evidencia-<issue>/01-listagem-filtro-ativo.png
temp/evidencia/evidencia-<issue>/02-listagem-vazia.png
```

Não gere print novo para um estado que o `ui-tester` já produziu — copie do diretório de screenshots do
`ux-check`.

**Capture a evidência depois que a iteração visual fechar, não durante** — print tirado no meio das
rodadas envelhece na rodada seguinte.

**Não anexe imagem à mão:** depois do "pode abrir", a pasta é versionada e
`<RAIZ>/tools/evidencia_pr.py` embute os prints no corpo da PR (`rules.md`, "Fechamento").

## Checklist de front

- [ ] Tela/componente novo passou pelo `ux-designer` antes do primeiro código de front.
- [ ] Tabela de objeto que já aparece em outra tela: a existente auditada antes de definir coluna, rótulo e ordem.
- [ ] Aplicação no ar contra o banco de dev real, entregando a versão nova a cada rodada.
- [ ] Agente `ui-tester` rodou **antes do primeiro push**, via `check.js --flow`, sem Playwright novo, banco descartável ou usuário além do fixo.
- [ ] Fluxo de tabela cobriu o piso mínimo, incluindo o dado ausente por coluna.
- [ ] Um arquivo de fluxo por estado; um fluxo por invocação (ou todos os filtros na URL); o que grava, por último.
- [ ] CSS compartilhado: geometria anotada antes, validada depois no estado vazio e no menor viewport.
- [ ] Conferência visual das telas alteradas feita, ou dito por que não, com cada achado como pendência na evidência.
- [ ] Fora dela, nenhum screenshot aberto com `Read` sem dúvida visual que só o print resolve.
- [ ] `/evidence` rodada depois de fechar a iteração visual, só com os prints que explicam a entrega.
- [ ] PR aberta só depois do "pode abrir" do dev.
