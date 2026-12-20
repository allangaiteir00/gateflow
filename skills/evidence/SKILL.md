---
user-invocable: false
name: evidence
description: "[Gateflow] Monta a evidência de uma issue implementada — um RESUMO.md em temp/ que conta o que foi feito, mostra as telas que ajudam a entender e explica os desvios — para o dev ler e decidir se a PR abre. Não abre PR, não posta nada."
argument-hint: "[número da issue — vazio usa a issue da branch atual]"
---

> **Antes de começar** leia `${CLAUDE_PLUGIN_ROOT}/references/rules.md`; onde divergir deste texto, valem as regras.

> **Plugin gateflow.** Raiz do plugin (`<RAIZ>` nos arquivos de apoio): `${CLAUDE_PLUGIN_ROOT}`. Skills e agentes citados aqui são os do plugin: use o prefixo `gateflow:` (ex.: `/gateflow:evidence`, agente `gateflow:ui-tester`). `docs/`, `.github/` e `temp/` são do repositório em que você está. Correção de processo vai na pasta fonte do plugin, nunca na cópia instalada.


Monte a evidência do trabalho implementado nesta branch para a issue $ARGUMENTS (sem número:
descubra pelo nome da branch ou pelo `Closes #NNN` dos commits) e **pare**.

## O que é evidência (e o que não é)

Evidência é **um resumo do que foi feito**, para alguém que não acompanhou a implementação entender
a entrega lendo um documento só. São três coisas, nessa ordem de importância:

1. **o que foi feito** — em frases curtas, do ponto de vista de quem vai usar e de quem vai revisar;
2. **os desvios** — onde a entrega diverge do que a issue dizia, e por quê;
3. **as telas** — só as que fazem alguém entender algo que o texto não entrega sozinho.

**Evidência não é responder a issue.** Não transcreva as seções da issue, não faça tabela de
critério de aceite item a item, não repita o contrato de assinaturas. Quem lê já tem a issue; o que
falta a ele é saber o que existe agora no código e no que isso difere do que foi pedido.

O que você produz é **material para o dev decidir**, não uma entrega. Ele decide se a PR abre,
e o que do texto vai para a PR. Você **não abre PR, não roda `gh pr create`, não
posta comentário e não commita nada.**

## Saída

Uma pasta por issue, dentro de `temp/` (gitignorado). Ela só entra no histórico depois do "pode
abrir", copiada para a pasta versionada, para a PR poder mostrá-la (`rules.md`, "Fechamento"):

```
temp/evidencia/evidencia-<issue>/RESUMO.md
temp/evidencia/evidencia-<issue>/01-<estado-da-tela>.png
```

## Prints: linkados no texto, e só os que ajudam

**O print entra no `RESUMO.md` como imagem markdown, junto da frase ou item que ele ilustra:**

```markdown
![Listagem com o filtro de cadastro incompleto](01-listagem-filtro-incompleto.png)
```

O arquivo fica na mesma pasta, então o caminho é só o nome — assim a imagem **aparece** quando o
dev abre o `RESUMO.md` no editor. Marcador em itálico com o nome do arquivo (`*01-x.png*`) não
serve: não renderiza nada.

**Quantidade: o mínimo que explica a entrega.** Não é um print por estado da tela. Escolha as telas
em que **ver** decide algo que ler não decide — um componente novo, uma coluna que mudou a largura
útil, um estado vazio com mensagem nova. Estado que o texto descreve bem em uma frase não precisa de
print. Uma issue sem front não tem print nenhum.

Os prints saem dos fluxos que o agente `ui-tester` já rodou: copie do diretório de screenshots do
`ux-check`, com prefixo numérico na ordem em que aparecem no texto. Se faltar um estado que a
explicação precisa mostrar, rode o fluxo daquele estado — não improvise navegação nova.

## Antes de escrever

Antes de escrever o `RESUMO.md`, também na retomada e com o gate dito fechado, rode as conferências
que o `CLAUDE.md` ou um guia pede antes do merge, ainda sem resultado neste código, e que `rules.md`,
"Decisões", deixa rodar sem pergunta; o resultado vai em "O que foi conferido". A que a regra manda perguntar vai em "O que falta
você decidir".

## Estrutura do RESUMO.md

Tarefa pequena (`implementation-workflow`, "Tarefa pequena"): título e cabeçalho, o que falta decidir, o que foi
feito, o que foi conferido, o que não foi e, no apêndice, "Decisões e desvios" e "Para colar".

O dev lê de relance: a conclusão primeiro, frases curtas, sem sigla nem número solto. O **corpo** (o que
vem antes do `## Apêndice`, sem contar "O que falta você decidir" nem o passo a passo) tem até 300 palavras. Passou, desça
detalhe para o apêndice; decisão e achado em aberto nunca se cortam.

### Título e cabeçalho

O título é a conclusão: `# #<issue> · <o que passa a funcionar e o que falta>` (no modo Local, `T<nnn>` no lugar de `#<issue>`), como
`# #12 · A lista filtra cadastro incompleto; falta conferir no celular`. Abaixo, uma linha: issue,
branch, commits desta branch e o estado: **PR NÃO ABERTA**.

### O que falta você decidir

Lista curta, primeiro item do documento depois do cabeçalho: só o que `rules.md`, "Decisões", manda
perguntar e o que o fluxo pede que ele aprove (no visual, cada achado e a tela que não foi
conferida; o que quem usa precisa ver e a tela ou a saída do comando não mostra), cada item inteiro, como a pergunta vai na
conversa. **Achado em aberto aparece aqui**,
nunca escondido no meio do texto; sem nada, escreva `Nada a decidir`.

Havendo lição (seção 8 do `implementation-workflow`), mostre aqui o texto exato de cada linha que iria
para `docs/licoes.md`, com a que sairia se o arquivo estiver cheio, e cada proposta ao plugin: o dev
corta ou edita. Você só mostra; não grava.

### O problema

`## O problema`: uma ou duas frases sobre o que não funcionava ou faltava antes.

### O que foi feito

Uma frase ou um item por mudança: o que existe agora que não existia antes, e o que mudou de
comportamento no que já existia — inclusive fora do recorte da issue, quando a mudança obrigou.
Ajudando a entender, um exemplo concreto (o comando e a saída, ou o antes e o depois). É aqui que os
prints entram, junto da frase que eles ilustram.

Tarefa com usuário (tela, comando, e-mail) tem `### Passo a passo`: uma linha com quem usa e a lista
numerada, cada passo diz, na mesma linha, o que a pessoa faz e o que vê depois; o print do passo vai
na linha de baixo dele, recuado. Sem tela, os mesmos passos sem print viram um fluxo na página.
Em cada passo, confira se o que aparece basta para a pessoa fazer o
seguinte (quem vai ligar precisa do nome e do telefone, não de um código); faltando, é pergunta em
"O que falta você decidir". Onde a pessoa escolhe, vincula ou aprova, decida como ela, só com o que a tela mostra. Não deu para
saber qual é o certo? Procure o que resolve no banco, no código, nos dados ligados ao item e nos links
(a conta não diz de quem é, mas o produto dela abre a loja com o documento) e pergunte ao dev se leva
à tela, dizendo o que a pessoa verá ou abrirá e o que compara. Nada resolve: pergunte como ela decide.
O que só você viu por trás da tela não conta como visto por ela.
Ande também o caminho como quem o repete: digita o que o sistema já sabe ou decora código, faz um por um o que
cabe em lote, clica a mais por item, perde o preenchido no erro, troca de tela à toa? Com ganho que dê
para contar (de 80 cliques para 2), proponha ali o caminho mais curto e o que ele custa; em uso raro, em
passo que protege (apagar, transferir) ou sem ganho claro, não proponha. Biblioteca ou script sem usuário não precisa. Passo não exercitado continua na lista, marcado na própria linha; os
passos não descem para o apêndice.

### O que foi conferido

Poucas linhas: cada conferência com o número real e uma linha por desvio. No bug, a causa numa frase.

### O que não foi conferido e o risco

`## O que não foi conferido`: **o que não foi rodado e por quê**, inclusive o trecho do caminho de quem
usa que não deu para exercitar. `## Risco que continua`: o que ainda pode
dar errado; sem risco conhecido, omita a seção. Em "O que falta você decidir", feche com uma linha
`Próximo passo:`.

### Apêndice

`## Apêndice`, no fim do documento: o detalhe que regra, script ou PR exige, nesta ordem.

#### Decisões e desvios

As seções são as de `rules.md`, "Decisões". Cada desvio diz o que a issue pedia, o que foi entregue e o
motivo (regra do projeto, cite-a); em **Decisões tomadas** entra o achado da revisão mantido como está. Com revisão local, uma tabela com um achado por linha (número, o que foi
achado, decisão, o que foi feito ou o motivo), tirada das linhas `DECISÃO` do plano (as que o `checks.py decisao` imprimiu).

#### O que sustenta isso

O gate, com os números reais — nunca "os testes passaram":

- o escopo tirado do diff (seção 5 do mesmo roteiro) e a rodada que saiu dele, com o
  comando, a contagem de testes e o tempo;
- lint, tipos, checagem de migração e cobertura do diff (percentual), os que o projeto tiver;
- no bug, como reproduzir e, copiadas do terminal, as linhas do teste antes e depois;
- o agente `ui-tester`: fluxos rodados e achados, com o que foi verificado antes de classificar cada um;
- **o que não foi rodado e por quê**. Omitir isso é o que faz um gate parcial parecer completo.

#### Para colar

Por último, e só isso: o corpo da PR no formato do `.github/PULL_REQUEST_TEMPLATE.md` (com `Closes
#NNN`, o que a PR faz e como testar), com `## Decisões e desvios` logo abaixo do `Closes`,
`## Acompanhamento` (`rules.md`, "Decisões") e `## Pendências` preenchidas (`rules.md`, "Fechamento"),
mesmo que o template não as tenha, e no fim a seção `## Evidência` vazia: ela é gerada
depois do "pode abrir", com a evidência já versionada, por `tools/evidencia_pr.py`
(`rules.md`, "Fechamento"). Não cite caminho de arquivo como evidência no corpo: não abre na PR.
São conveniência para ele não reescrever; o documento não se organiza em volta deles.

O texto alternativo de cada print no `RESUMO.md` vira a legenda da imagem na PR: escreva-o para
quem só vai ver a PR. Como a pasta vai para o repositório, nada de segredo, dado pessoal ou caminho
da máquina nos prints e nos arquivos.

## Página visual

Escrito o `RESUMO.md`, gere a página local com os prints dentro; **nunca escreva o HTML à mão**:

```bash
python ${CLAUDE_PLUGIN_ROOT}/tools/evidencia_html.py temp/evidencia/evidencia-<issue>
```

Ela sai em `temp/evidencia/evidencia-<issue>.html`, fora do que vai para o repositório: entregue o arquivo ao
dev junto do `RESUMO.md`. Pedido de resumo semanal: `--semana` (`--dias N`). O dev quer outro visual só na
máquina dele: `--copiar-modelo` (`--do-projeto` para um projeto só) e edite a cópia em `~/.gateflow/modelos/`,
nunca o `references/evidencia.html`.

## Regras

1. **Não invente evidência.** Se um número não foi medido nesta conversa, diga que não foi medido —
   não estime tempo de teste nem percentual de cobertura de memória.
2. **Não abra a PR, não poste, não commite.** Nem "para adiantar". O `temp/` existe justamente para
   o material esperar pela decisão.
3. **Termine com a mensagem da parada em "pode abrir"** (`rules.md`, "Paradas"). Sem "quer que eu abra a
   PR?" — ele responde quando decidir.
