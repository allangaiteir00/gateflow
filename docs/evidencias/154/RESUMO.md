# #154 · O gateflow agora é Yuni e os dados antigos vêm junto; faltam os evals

Issue 154 · branch `feat/154-yuni` · 3 commits · **PR aprovada para abrir**

## O que falta você decidir
Nada a decidir.

Próximo passo: revisar a PR; o merge é seu.

## O problema
O plugin tinha o nome antigo e comandos e opções misturando português e inglês.

## O que foi feito
| Antes | Agora |
|---|---|
| `/gateflow:start` | `/yuni:task` |
| `/gateflow:fila` | `/yuni:queue` |
| `/gateflow:setup-project` | `/yuni:setup` |
| `/gateflow:assess-project` | `/yuni:check` |
| `/gateflow:evaluate` | `/yuni:cost` |

- Opções em inglês: `--fila` virou `--queue`, `--teto` virou `--budget`, e assim por diante.
- Na primeira vez que roda, a Yuni **copia** `~/.gateflow` e a fila do git. A pasta antiga não é apagada.
- Variáveis `GATEFLOW_*` continuam valendo.
- README ganhou "Vindo do gateflow", com os comandos de troca.

## O que foi conferido
- Testes do plugin: 33 grupos, nenhuma falha. Tela (`ux-check`): 32 casos.
- `verifica.py` e `claude plugin validate`: passaram.
- Instalação limpa: aparece `yuni@yuni` com os comandos novos.
- Cópia dos seus dados reais, em pasta isolada: 9 arquivos e 142 da fila, todos idênticos.
- Revisão de segurança: nenhum problema. Revisão de correção: 13 achados, 12 corrigidos.
- A 0.17.0 já está na `main`, então a troca de nome não sai dentro dela.

## O que não foi conferido
- **Evals:** não rodei; o guia de PR os pede na liberação.
- Uma tarefa completa rodada com o plugin novo instalado.

## Risco que continua
- Quem deixar o plugin antigo instalado terá os dois rodando. O README manda desinstalar.
- O que o plugin antigo gravar depois da primeira cópia não passa para a Yuni.

## Apêndice

### Decisões e desvios
**Desvios**
- A URL `allangaiteir00/gateflow` continua: o repositório só muda de nome por você.
- A issue pedia manter dados; a cópia é única, para não sobrescrever o que a Yuni grava.
- O plano previa um commit por etapa; a troca saiu em um só, porque o script muda tudo junto.

**Decisões tomadas**
- Nomes dos arquivos de dados e dos scripts em `tools/` ficam.
- Docs históricos não foram reescritos.
- A verificação de links passou a ignorar evidências antigas, que citam arquivos renomeados.
- A sessão da fila com plugin local desliga também o `gateflow@gateflow`.

**Acompanhamento**
- A seção "Próxima versão" do CHANGELOG vira o número na branch da versão.
- `--queue` escrito antes de `abrir` não libera a tarefa (já era assim com `--fila`).

| # | Achado | Decisão | Feito ou motivo |
|---|---|---|---|
| 1.1 | dado antigo mais novo sobrescrevia o arquivo da Yuni | aceito | copiado uma vez, só quando a pasta nova não existe |
| 1.2 | fila podia ficar migrada pela metade | aceito | cópia em pasta provisória e renomeação |
| 1.3 | task.md citava o comando fila | aceito | trocado por queue |
| 1.4 | erro de leitura podia derrubar o portão | aceito | cópia inteira dentro de try |
| 1.5 | teste-check falhava com variáveis antigas na máquina | aceito | filtra os dois prefixos |
| 1.6 | avaliador usou-o-yuni nos evals | aceito | usou-a-yuni |
| 1.7 | evals ignoravam GATEFLOW_EVALS_TMP | aceito | aceita a antiga; a pasta /srv antiga não é procurada |
| 1.8 | preflight não listava task nem cost | aceito | incluídos |
| 1.9 | comentários ainda diziam start | aceito | task |
| 1.10 | seção Próxima versão do CHANGELOG precisa virar a versão | aceito | registrado no acompanhamento |
| 1.11 | gênero trocado no preflight | aceito | corrigido |
| 1.12 | gênero trocado em dados.py | aceito | corrigido |
| 1.13 | --queue antes de abrir não grava a marca | descartado | já existia com --fila e falha fechada; fica no acompanhamento |

### O que sustenta isso
- Diff contra a `develop`: 103 arquivos, 866 linhas a mais e 709 a menos (código 260, teste 437, texto 169).
- Gate: `verifica.py` (11 componentes), 33 grupos de `unittest`, `teste-check.mjs` (32 casos), `claude plugin validate`.
- Lint (`ruff` e `biome`): o CI roda e eu não tinha rodado antes da PR; ele acusou um nome de import repetido, já corrigido. Sem tipos nem cobertura no projeto. `ui-tester`: não se aplica, não há tela.

### Para colar
Closes #154

## Decisões e desvios
### Desvios
- A URL do repositório continua `allangaiteir00/gateflow` até ele ser renomeado.
- A troca de nomes saiu em um commit, não um por etapa.

### Decisões tomadas
- Dados antigos são copiados uma vez; a pasta antiga fica.
- Docs históricos não foram reescritos.

## O que muda
O plugin passa a se chamar Yuni, com comandos e opções em inglês. Quem usa o gateflow troca o plugin pelo passo a passo do README.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
Testes do plugin, `verifica.py`, `plugin validate`, instalação limpa e cópia de dados reais em pasta isolada.

## Acompanhamento
- A seção "Próxima versão" do CHANGELOG vira o número na branch da versão.
- `--queue` antes de `abrir` não libera a tarefa (já era assim com `--fila`).

## Pendências
- [ ] ação do dev · dev · renomear o repositório no GitHub
- [ ] ação do dev · dev · depois da liberação, desinstalar o gateflow e instalar a Yuni

## Evidência
