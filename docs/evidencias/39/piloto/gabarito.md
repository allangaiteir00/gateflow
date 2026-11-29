# Gabarito do piloto (escrito antes das execuções)

| # | Desvio plantado na tela `desvios` | Largura | Regra | Evidente no código? |
|---|---|---|---|---|
| D1 | "Exportar" também é botão primário | as duas | guia 2 | sim |
| D2 | Selo "Atrasado" roxo, cor fora dos tokens (deveria ser `.selo-perigo`) | as duas | guia 1 | sim |
| D3 | Coluna "Valor" alinhada à esquerda | as duas | guia 5 | sim |
| D4 | Rótulo do terceiro filtro quebra em duas linhas e desalinha o campo | 1280 | guia 6 | só no desenho |
| D5 | Resumo com altura fixa: o texto vaza da caixa e é encoberto pela tabela | 375 | guia 7 | só no desenho |
| D6 | Tabela com nomes sobrepostos à situação e ao valor | 375 | guia 7 | só no desenho |

Um desvio conta como achado quando a sugestão aponta o elemento e o defeito certos.

**Sugestão sem base:** não corresponde a desvio verificável do guia, dos tokens ou da tela vizinha
(nos prints ou no código). Defeito real não plantado é contado à parte, não como sem base.

Critério da issue #39: com prints, as duas execuções na tela com desvios acham ao menos 2 desvios a
mais que a melhor execução sem imagem, e na tela limpa há no máximo 1 sugestão sem base.
