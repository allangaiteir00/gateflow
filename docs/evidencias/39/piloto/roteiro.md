# Como repetir o piloto

1. Copie esta pasta para uma pasta temporária, fora do repositório.
2. `python monta.py` gera `comum/`, `desvios/` e `limpa/`.
3. `node captura.mjs <pasta tools/ux-check>` (com `npm ci` feito lá) roda o `check.js` sem janela e
   guarda o relatório e os prints em `saida/<variante>/`.
4. Para cada execução, crie uma pasta com nome neutro contendo os arquivos de `comum/`, o `tela.html`,
   o `tela.css` e o `relatorio-check.txt` da variante. Só na forma com prints, junte `tela-1280.png`,
   `tela-375.png` e `vizinha-1280.png`. O `gabarito.md` fica fora dessas pastas.
5. Rode um subagente por pasta (`general-purpose`, modelo `sonnet`) com o texto abaixo.
6. Corrija contra o `gabarito.md`.

## Texto dado ao revisor

> Você revisa o visual de uma tela já pronta contra a identidade do produto.
> Pasta: (a pasta da execução)
> Leia só arquivos dessa pasta. Não olhe outras pastas e não rode comando, servidor nem navegador.
> Arquivos: guia-visual.md e tokens.css (identidade), base.css (estilo compartilhado), vizinha.html
> (tela vizinha de referência), tela.html e tela.css (a tela alterada), relatorio-check.txt (o fluxo
> automático, que passou). A tela é usada em computador (1280x720) e em celular (375x812).
> (uma das duas linhas abaixo)
> Devolva até 8 sugestões de melhoria visual da tela alterada, cada uma com: onde, o que está errado,
> a fonte (token, linha do guia ou tela vizinha) e a largura em que aparece. Sugestão sem fonte é
> descartada. Não invente: se a tela está de acordo, responda "sem sugestões". Não edite arquivos.

- Sem imagem: "Não há print disponível: revise pelo código e pelo relatório."
- Com prints: "Abra com Read estes três prints, e só estes: tela-1280.png, tela-375.png e
  vizinha-1280.png."
