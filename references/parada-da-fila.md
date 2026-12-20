# Relatório de parada da fila

É o texto final do turno da tarefa da fila que para (`rules.md`, "Paradas"). O dev lê só os blocos antes de "Detalhes": o programa da fila (`tools/gerente.py`) repassa esses e guarda o texto inteiro no arquivo da parada.

## Modelo
```markdown
## Pediu
<o objetivo da tarefa, em uma ou duas frases>

## Entregou
<o que mudou para quem usa; desvio da issue, em uma linha cada>

## Etapas
- Testes: <o que rodou e quanto passou>
- Verificação: <lint, build e conferências do projeto>
- Revisão local: <achados e o que foi feito deles>
- Evidência: <montada, e o que ela mostra>

## Evidência
<o que provou que funciona, com número real, e o que não foi testado>

## Você decide
<a decisão que falta: opções, a perda de cada uma e a recomendação>

## Detalhes
<o resto: PR, conflito, revisão, pendências, consumo>
```

## Como escrever
- Os títulos vão escritos assim, nessa ordem, cada um numa linha `##`. Nada antes deles. Subtítulo dentro de um bloco usa `###`.
- Cada bloco tem até 300 caracteres; "Você decide", até 600; cada linha de "Etapas", até 100. O programa corta o que passar.
- Escreva para quem não viu a conversa, em linguagem simples: frase inteira, sem sigla interna nem número solto e, antes de "Detalhes", sem nome de arquivo, de função ou de código. Decisão, achado ou tarefa vão com o resumo.
- **Pediu:** o que a issue quer, não o título dela.
- **Entregou:** o resultado, não a lista de arquivos. Nada entregue ainda: diga.
- **Etapas:** só em "pode abrir", uma linha por etapa. A que não rodou: "pulada", com o motivo. Sem a linha, o programa a mostra como pulada, e a da evidência também sem o `RESUMO.md`.
- **Evidência:** o que o resultado prova e o que não foi testado, sem repetir as contagens de "Etapas". O caminho do `RESUMO.md` o programa já mostra. Sem evidência ainda: "ainda não há", com o motivo.
- **Você decide:** em "pode abrir", "abrir a PR ou pedir mudança". Nas outras paradas, a pergunta inteira (`rules.md`, "Decisões"). Lição proposta entra aqui, com o texto.
- Consumo, tabela, log e lista de arquivos só em "Detalhes".
- **Antes do relatório, grave o relato**, que o painel mostra, em palavras simples e até 300 caracteres por parte: `python <RAIZ>/tools/etapa.py relato --feito "<o que fez>" --testado "<o que testou>" --nao-testado "<o que não testou>"`. Em "pode abrir", as mesmas opções vão na chamada da etapa (`etapa.py Liberação --feito …`). A prova é o `RESUMO.md` da evidência, que o comando acha; outra, com `--prova <caminho>`.

## Exemplo
```markdown
## Pediu
Exportar a lista de pedidos em planilha, com os filtros da tela.

## Entregou
Botão "Exportar" na lista, que baixa a planilha com os filtros aplicados. Desvio: o arquivo sai em .xlsx, não em .csv, porque o guia do projeto pede.

## Etapas
- Testes: 14 novos passaram
- Verificação: lint e build sem erro
- Revisão local: 1 achado, corrigido
- Evidência: montada, com a tela da lista

## Evidência
Os 3 filtros passaram pelo ponto de entrada. A tela não foi testada no celular.

## Você decide
Abrir a PR ou pedir mudança.

## Detalhes
Gasto do evaluate, achados da revisão e pendências.
```
