> `<RAIZ>` = pasta do plugin gateflow, informada na skill que mandou ler este arquivo.

# Fluxo: auditar / codar / UX / codar front / QA

Como uma issue que toca front passa pelos agentes `ux-designer` e `ui-tester`, e onde cada um entra em
relação ao backend. Ordem padrão: **auditar a issue → codar o backend → `ux-designer` → codar o
front → `ui-tester`**. Complementa `references/front.md` — este arquivo é só o diagrama e a explicação de cada nó;
a regra em si vive no `front.md`.

## Fluxograma

```mermaid
flowchart TD
    A[Issue auditada<br/>seção 1 do core] --> B[Backend da issue implementado]
    B --> C{Front introduz tela ou<br/>componente novo?}
    C -->|Não — ajuste isolado<br/>de cor/espaçamento/copy| F[Implementa o ajuste direto]
    C -->|Sim| D[ux-designer audita o desenho<br/>contra a issue]

    A -.->|"exceção: paralelo ao backend,<br/>só se o desenho não depender dele"| D

    D --> E{Lacuna encontrada?}
    E -->|Sim| Q[Pergunta pro dev<br/>com trade-off — nunca decide sozinho]
    Q --> D
    E -->|Não| G[Front implementado]
    F --> G

    G --> H[Gate mecânico do front<br/>aplicação no ar pelos comandos do projeto]
    H --> I[Agente ui-tester — SEMPRE,<br/>tenha passado por ux-designer ou não]
    I --> J[check.js modo simples<br/>página sem interação relevante]
    I --> K[check.js --flow<br/>navegação/ações dos critérios de aceite,<br/>sem janela]
    J --> L{Achado crítico/sério<br/>ou passo do fluxo falhou?}
    K --> L
    L -->|Sim| M[Verifica no código antes de<br/>reportar — não é seletor errado?]
    M --> N[Corrige e roda o ui-tester de novo]
    N --> L
    L -->|Não| V[Conferência visual<br/>prints em 1280x720 e 375x812]
    V --> O[Front pronto —<br/>achado visual vai pendente na evidência]
```

A seta pontilhada (`A -.-> D`) é a **exceção**, não o caminho padrão: o `ux-designer` só entra
antes do backend estar pronto quando o desenho da tela genuinamente não depende de nada que o
backend ainda vai decidir (raro — a maioria das telas depende do contrato que o backend expõe).

## Os dois agentes, em uma frase cada

- **`ux-designer`** (`<RAIZ>/agents/ux-designer.md`) — audita o **desenho**, depois do backend
  pronto e antes de qualquer linha de front ser escrita. Só lê e pergunta; nunca decide, nunca
  gera artefato (recomenda ao orquestrador gerar um mockup quando a dúvida for mais fácil vendo
  que lendo).
- **`ui-tester`** (`<RAIZ>/agents/ui-tester.md`) — testa o **resultado**, depois do front pronto. Descreve o
  fluxo em JSON e roda pela ferramenta fixa (`check.js --flow`), **sem janela** (só abre com o
  pedido do dev) — nunca escreve Playwright. Com o fluxo passando, confere o visual da tela em
  print. Roda sempre que houver front tocado, independente do `ux-designer` ter rodado ou não.

## Por que os dois, e não um só

Um audita intenção (o que a tela *deveria* fazer, antes de existir); o outro audita fato (o que a
tela *faz de verdade*, depois de existir). Uma tela pode passar limpa pelo `ux-designer` e ainda
assim ter um bug de implementação que só aparece rodando de verdade (um seletor que não bate, um
estado de loading que trava) — é isso que o `ui-tester` pega. E uma tela pode não precisar do
`ux-designer` (ajuste isolado, sem componente novo) e ainda assim precisar do `ui-tester` (o ajuste pode
ter quebrado uma ação que já existia).

## Gatilho de "substancial" (quando o `ux-designer` entra)

Pergunta prática: essa mudança pede **mais de um controle ou estado novo**, ou é só um valor de
estilo? Só o primeiro caso aciona o `ux-designer`. Exemplos:

| Mudança | `ux-designer`? |
|---|---|
| Tela nova (parâmetros, listagem, formulário) | Sim |
| Componente novo dentro de uma tela existente (um drawer, um modal novo) | Sim |
| Ação nova que ainda não existia (um botão salvar onde só havia leitura) | Sim |
| Trocar a cor de um botão existente | Não |
| Ajustar espaçamento/alinhamento de algo já implementado | Não |
| Trocar o texto de um rótulo, sem mudar o controle | Não |

O `ui-tester`, diferente do `ux-designer`, não tem esse filtro — **qualquer front tocado** aciona a
rodada dele, do ajuste de cor à tela nova, porque o custo de rodar (a ferramenta fixa, sem
Playwright novo) é baixo e o risco de regressão silenciosa não depende do tamanho da mudança.
