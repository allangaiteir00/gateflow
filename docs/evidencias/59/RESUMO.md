# Evidência da issue #59: conferência visual no ui-tester

- Issue: #59
- Branch: `feat/59-conferencia-visual`, a partir da `develop` (dbfa098), com a `develop` de 044b67c já trazida
- Commits: `d1bd4f2` (a entrega) e `c2b74d2` (merge da `develop`)
- PR autorizada pelo dono em 29/11/2026, contra a `develop`

## Decidido pelo dono

- **O ganho em achar defeito não ficou provado, e a entrega entra assim.** O `ui-tester` anterior, na
  mesma tela com defeitos, também achou os 6, porque abriu 2 prints apesar da regra que mandava não
  abrir. Foi uma execução só. O que a entrega acrescenta: conferir deixa de depender de o agente
  contrariar a própria regra, há limite de prints, o relatório diz o que foi e o que não foi conferido,
  o achado vira pendência e o `check.js` avisa o transbordo sem custo de IA.
- Medir com que frequência o anterior acha (umas 3 execuções, cerca de 0,7 milhão de tokens) não foi
  feito.

## O que foi feito

### Conferência visual no `ui-tester`
Quando nenhum passo do fluxo falha, o agente tira um print da tela alterada em 1280x720 e outro em
375x812, mais um da tela vizinha quando houver, com no máximo 2 telas e 6 prints por rodada. Aponta
texto ou controle cortado, sobreposto ou fora da caixa, com ou sem guia de design. Diferença de
identidade só entra com a fonte. Cada achado tem a causa confirmada no código e vai para a evidência
como pendência; a correção visual espera o sim do dev. É a regra 6 reescrita, sem agente novo.
`front.md` e o fluxograma dizem o mesmo.

![Tela de teste em 375x812, print aberto pelo ui-tester: nomes sobrepostos à situação e ao valor, e resumo cortado](01-celular-conferido.png)

### Aviso de transbordo no `check.js`
O relatório ganhou a linha `transbordo:`: o texto que sai da própria caixa ou é cortado por uma caixa
acima. Reticências, limite de linhas, área que rola, texto só para leitor de tela e seção fechada não
contam. É aviso: não muda o resultado nem o código de saída. Na tela de teste no celular, apontou o
resumo e os 4 nomes; nas telas limpas, nada.

## Desvios

- **Revisão do diff feita por mim, sem o `multi-angle-reviewer`.** Esta sessão não abre subagente sem
  pedido. A revisão achou um caso: reticências em caixa que não corta escondiam o aviso. Corrigido, com
  caso no teste.
- **Fonte de identidade além das três da regra.** Sem guia nem tela vizinha, o agente citou também o
  estilo compartilhado (`base.css`) como fonte. Mantive o texto: o achado tinha fonte verificável.
- **Gasto acima do estimado.** Estimei 0,5 a 0,8 milhão de tokens para as 5 execuções; foram 951 mil
  (US$ 0,99 a preço de tabela).
- **Número da tarefa:** G30, porque o G29 foi usado por outra issue entre o plano e a criação.
- **Fica de fora:** sobreposição sem transbordo e imagem fora da caixa no `check.js` (ficam com o
  print); correção visual automática; caso de eval.
- **A #13 está em andamento** e pode mexer em `agents/`; não há PR aberta com os mesmos arquivos.

## O que sustenta isso

### Execuções do `ui-tester`
`claude -p --agent gateflow:ui-tester`, Sonnet 5.5, sem janela, só com a configuração do projeto, nas
telas do piloto da #39. Uma execução por linha.

| Agente | Tela | Guia e tela vizinha | Defeitos achados | Prints | Tokens | Custo | Tempo |
|---|---|---|---|---|---|---|---|
| novo | com 6 defeitos | com | 6 de 6, com o corte e a sobreposição | 3 | 178 mil | US$ 0,23 | 59 s |
| novo | com 6 defeitos | sem | corte, sobreposição e mais 3 | 2 | 180 mil | US$ 0,17 | 57 s |
| novo | limpa | com | nada a apontar | 3 | 187 mil | US$ 0,18 | 49 s |
| novo | limpa | sem | nada a apontar | 2 | 166 mil | US$ 0,16 | 46 s |
| anterior | com 6 defeitos | com | 6 de 6 | 2 | 240 mil | US$ 0,24 | 69 s |

- Sem guia, o defeito não achado foi o segundo botão primário, que só o guia ou a tela vizinha mostram.
- A maior parte dos tokens é cache lido; o custo é o estimado a preço de tabela.

### Custo por tela
Medido pelo crescimento do contexto no pedido que abriu os prints:

| Prints | Medido | Pela fórmula da documentação |
|---|---|---|
| 1280x720 e 375x812 | cerca de 2,0 mil tokens | 1,6 mil |
| os dois e a tela vizinha | cerca de 3,4 mil tokens | 2,8 mil |

Os pedidos seguintes releem esse trecho do cache. Uma execução não mede a diferença de custo total
contra o agente anterior: a dele gastou mais, testando mais larguras.

### Aviso de transbordo, comparado com medir o tamanho do conteúdo
Larguras 1280 e 375. "Tamanho" é `scrollWidth`/`scrollHeight` maior que a caixa; "posição" é o que
entrou no `check.js`.

| Onde | Por tamanho | Por posição |
|---|---|---|
| Tela com defeitos, celular | acha os 2 (6 linhas) | acha os 2 (2 linhas) |
| Telas limpas e vizinhas | nada | nada |
| 7 defeitos montados | 7 de 7 | 7 de 7 |
| 20 padrões legítimos montados, apontados à toa | 13 | 0 |
| 5 páginas públicas, apontamentos por página e largura | 0 a 4 | 0 |
| Wikipédia (cerca de 16,6 mil elementos), por largura | 137 e 148 | 2 |

Tempo da forma por posição: 1 a 19 ms nas telas pequenas e 0,5 a 0,7 s na Wikipédia. Os casos montados
são meus, assim como o detector, o que o favorece. Os 2 apontamentos da Wikipédia (um marcador "•") não
foram conferidos no print.

### Gate local
- `node teste-check.mjs`: 32 casos passaram (cerca de 1 min 50 s), entre eles o aviso com defeito e o
  silêncio nos cortes de propósito. Antes do merge, que não tocou o `ux-check`.
- `python tools/verifica.py`: ok, depois do merge. `description` do agente com 469 caracteres.
- `python -m unittest discover -s tools/tests`: 245 testes, OK, depois do merge.
- `biome lint` 2.6.9 e `node --check`: sem erro. `ruff check .` com a 0.15.4 (o CI usa a 0.17.6): sem
  erro.
- `claude plugin validate --strict`, sobre cópia sem o `CLAUDE.md`, antes do merge: passou.

### O que não rodou
- Limite de 2 telas, `scrollIntoTop`, fluxo com passo falho (relatório "não conferido"), tela com login,
  PDF e e-mail: a regra está escrita, sem execução que a exercite.
- Aplicação real com muito CSS, outro modelo e repetições da mesma combinação.
- O `ui-tester` chamado pelo fluxo completo (`/gateflow:start`) e os evals.
- CI: roda na PR.

Para repetir: [`medicao/`](medicao/) (`mede.mjs` compara as duas formas; `roda_ui.py`, `le_rodada.py` e
`mede_prints.py` rodam e leem o agente). As telas saem de `docs/evidencias/39/piloto/monta.py`, em
uma cópia da pasta `piloto`; o `roda_ui.py` a espera ao lado dele.

## Para colar (apêndice)

**Título:** `feat: conferência visual no ui-tester e aviso de transbordo no check.js`

```markdown
Closes #59

## O que muda
- Com o fluxo passando, o `ui-tester` olha a tela alterada em prints de computador e celular (até 2 telas e 6 prints), aponta corte, sobreposição e diferença de identidade com fonte, e deixa cada achado como pendência na evidência.
- O `check.js` avisa em `transbordo:` o texto que sai da caixa ou é cortado, sem mudar o resultado.

## Como foi testado
- `teste-check.mjs` (32 casos), `verifica.py` e testes das ferramentas.
- `ui-tester` da branch nas telas do piloto da #39: achou o corte e a sobreposição no celular com e sem guia, e não apontou nada na tela limpa.
- Custo por tela: cerca de 2,0 mil tokens com 2 prints e 3,4 mil com a tela vizinha.

## O que ficou de fora
- O agente anterior, em uma execução, também achou os 6 defeitos abrindo 2 prints: ganho de detecção não provado.
- Limite de 2 telas, fluxo com falha, login e aplicação real não foram exercitados.
- Sobreposição sem transbordo não aparece no aviso do `check.js`.
- Revisão do diff feita na própria sessão, sem o `multi-angle-reviewer`.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
```
