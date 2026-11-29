# Evidência da issue #39: revisão visual com prints

- Issue: #39
- Branch: `feat/39-revisao-visual`, a partir da `develop` (c89f0fd)
- PR autorizada pelo dono em 29/11/2026, contra a `develop`

## Resultado

**Os prints não melhoraram a revisão neste piloto, e a regra não entra.** As duas formas acharam os
6 defeitos, nas duas execuções. Com prints, cada execução custou cerca de 2,4 mil tokens a mais.

| Forma de revisar | Tela com 6 defeitos | Tela sem defeito | Tokens por execução (média) |
|---|---|---|---|
| Só pelo código, sem imagem | 6 de 6, nas 2 execuções | nenhuma sugestão (1 execução) | 68,0 mil |
| Com três prints | 6 de 6, nas 2 execuções | nenhuma sugestão (1 execução) | 70,0 mil |

O critério pedia que a revisão com prints achasse ao menos 2 defeitos a mais que a melhor execução
sem imagem. Como sem imagem já foram 6 de 6, não havia como passar.

## O que isso não prova

- **Não prova que a imagem é inútil.** A tela de teste era fácil demais para a leitura de código: o
  `tela.css` tinha poucas linhas e quase todas eram os defeitos. Em um projeto com muito CSS
  espalhado, o resultado pode ser outro.
- São telas inventadas, um modelo (`claude-sonnet-5-5`) e duas execuções por forma na tela com
  defeitos.

## O que o piloto mostrou além da pergunta

A conferência automática aprovou a tela com os 6 defeitos: `Resultado: OK`, sem violação de
acessibilidade e sem rolagem horizontal. Os revisores que compararam a tela com o guia acharam todos,
com ou sem imagem. Hoje o fluxo não tem esse passo de comparação depois do código. Se vale criá-lo é
outra pergunta, que este piloto não mediu (o custo dentro do `ui-tester`, por exemplo).

![Tela com defeitos no celular: texto cortado no resumo e nomes sobrepostos na tabela, aprovada pela conferência automática](01-celular-com-desvios.png)

![Mesma tela no computador: dois botões primários, filtro desalinhado, selo fora das cores e valor à esquerda](02-computador-com-desvios.png)

## Em aberto

Uma segunda medição, em uma tela real com mais código, ou uma tarefa para a revisão sem imagem.
Nenhuma das duas está feita nem registrada como tarefa.

## O que foi feito

Duas variantes de uma tela de pedidos, mais uma tela vizinha, um arquivo de cores e um guia de
estilo. A variante com defeitos tem três evidentes no código (dois botões primários, cor fora dos
tokens, valor à esquerda) e três que dependem do desenho (rótulo que desalinha o filtro, texto que
vaza no celular, nomes sobrepostos). O gabarito foi escrito antes das execuções. Cada revisor recebeu
uma pasta própria, com nome neutro. O roteiro está em [`piloto/roteiro.md`](piloto/roteiro.md).

Nenhuma regra do fluxo mudou.

## Execuções

| Pasta | Forma | Tela | Achados | Sugestões sem base | Tokens | Tempo |
|---|---|---|---|---|---|---|
| k3 | sem imagem | com defeitos | 6 de 6 | 0 | 67.947 | 29 s |
| w9 | sem imagem | com defeitos | 6 de 6 | 0 | 67.870 | 25 s |
| p1 | sem imagem | sem defeito | nada a achar | 0 | 68.166 | 30 s |
| m8 | com prints | com defeitos | 6 de 6 | 0 | 70.326 | 26 s |
| t4 | com prints | com defeitos | 6 de 6 | 0 | 70.249 | 25 s |
| q6 | com prints | sem defeito | nada a achar | 0 | 69.552 | 22 s |

Total: 414 mil tokens. A maior parte de cada execução é o custo fixo de abrir um subagente.

## Desvios

- **Duas formas, e não três.** A proposta apresentada tinha uma terceira, com o modelo da sessão. A
  sessão usa o mesmo modelo do `ui-tester`, então seria repetição. A issue foi criada já sem ela.
- **Gasto acima do estimado.** Foram autorizados cerca de 360 mil tokens para 9 execuções; 6
  execuções gastaram 414 mil. A estimativa de 40 mil por execução estava errada: foram cerca de 69
  mil.
- **Limite de sugestões** de 8 no piloto, e não 5, para o teto não esconder um dos 6 defeitos.
- **Prints tirados com o `check.js` da branch da #17.** O passo `capture` e a variável de modo sem
  janela já existem na `develop`; não repeti a captura com ela.

## O que sustenta isso

- Conferência dos registros dos seis revisores: cada um leu só os arquivos da própria pasta; os de
  prints abriram os três prints e os outros não tinham imagem na pasta; todos em `claude-sonnet-5-5`.
- Conferi os prints antes das execuções: os 6 defeitos aparecem na variante com defeitos, e a variante
  limpa não os tem.
- `ruff check` em `monta.py` e `node --check` em `captura.mjs`: sem erro.
- A correção contra o gabarito foi feita por mim, que também montei as telas.
- **Não rodou:** testes das ferramentas, teste do `ux-check`, revisão do diff e `ui-tester`, porque a
  entrega é só documento de medição; `verifica.py` roda depois de a pasta ser versionada; CI na PR.

## Para colar (apêndice)

**Título:** `docs: piloto da revisão visual com prints (sem mudança no fluxo)`

```markdown
Closes #39

## O que muda
Nada no fluxo. Registra o piloto: revisão visual só pelo código e com três prints, em telas de teste. As duas formas acharam 6 de 6 defeitos, e os prints custaram cerca de 2,4 mil tokens a mais por execução. Pelo critério da issue, a regra não entra.

## Como foi testado
Seis execuções em subagentes, corrigidas contra um gabarito escrito antes. Roteiro para repetir na pasta da evidência.

## O que ficou de fora
- A tela de teste favoreceu a leitura de código; o resultado não vale como prova de que a imagem não ajuda.
- Medição em tela real e revisão visual sem imagem.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência
```
