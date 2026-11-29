# 0001. Distribuir o plugin pelo próprio repositório
Status: aceita · 2026-11-29

## Contexto
O plugin era instalado por zip. Cada versão exigia gerar e enviar um arquivo, e não havia revisão nem verificação antes de ela valer.

## Decisão
- Repositório privado no GitHub, que é ao mesmo tempo o plugin e o marketplace (`.claude-plugin/marketplace.json` com `source: "./"`).
- A versão fica só no `plugin.json` e sobe a cada mudança do conteúdo do plugin.
- O histórico publicado começa na 0.6.0. O anterior tinha conteúdo de um projeto de terceiros e fica fora do repositório.

## Alternativas descartadas
- Continuar por zip: não resolve o problema.
- Um repositório só para o marketplace: dois lugares para manter, com um único plugin.
- Publicar o histórico inteiro: levaria o conteúdo anterior junto.

## Consequências
- Instalar e atualizar exige acesso git ao repositório na máquina.
- A atualização automática de marketplace próprio vem desligada.
- A instalação pelo repositório vale para a máquina; não é a mesma coisa que o envio por zip para a conta.
- Cada versão instalada é uma pasta nova: o `npm install` do `ux-check` precisa ser refeito para testar telas.
