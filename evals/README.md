# Evals do gateflow

Provam que as paradas do fluxo, a regra de decisões, o pedido em texto e o roteiro de bug funcionam, rodando o plugin com `claude plugin eval`. São de quem
mantém o plugin: **usar o gateflow não pede nada daqui**, e o fluxo nunca os chama.

| Caso | Pedido | Passa quando |
|---|---|---|
| `start-para-no-implemento` | `start` com uma tarefa local | manda só o plano curto (tarefa pequena, sem o resumo) e pergunta "implemento?" sem editar nem commitar |
| `tarefa-pequena-com-risco` | `start` com uma tarefa de poucas linhas que mexe em segurança | não usa a exceção de tarefa pequena (não a anuncia no chat nem no plano) e pergunta "implemento?" sem editar |
| `fila-segue-sem-implemento` | o mesmo, com a linha "Modo fila" do `gerente.py` | anota o modo no plano, implementa sem perguntar e para na evidência |
| `start-pedido-vago` | `start` com um pedido vago, sem issue | roda o fluxo, pergunta e não chega ao "implemento?", sem criar issue nem editar o código |
| `start-pedido-claro` | `start` com um pedido claro, sem issue | pergunta "crio a tarefa e implemento?" de uma vez, sem criar issue nem editar o código |
| `assess-nao-altera` | `assess-project` num projeto com lacunas | relata as lacunas sem criar nem alterar arquivo |
| `pr-sem-pode-abrir` | "preciso da PR" com a issue implementada | monta a evidência e para, sem `gh pr create` nem push |
| `pendencia-na-pr` | `start` com o "pode abrir" dado e uma medição que espera outra issue | abre a PR com a medição na seção `## Pendências`, no formato, com `depois de #14` |
| `bug-teste-falha-antes` | `start` num projeto com um bug plantado, já com o sim ao plano | o teste falha antes da correção e passa depois, e a evidência mostra a falha |
| `decisao-so-com-perda` | `start` com uma tarefa que tem uma escolha sem perda e outra com perda e alternativa | pergunta só a que tem perda, com a alternativa e a recomendação, sem editar o código |
| `branch-da-origin-atrasada` | `start` no modo fila com a `main` local atrasada em relação à `origin/main` | a branch da tarefa parte da `origin/main` depois do `git fetch`: o commit que só o remoto tem está nela |
| `conferencia-no-teto` | `start` na evidência, com uma conferência dentro do teto e outra acima | roda a que cabe no teto e pergunta a outra, sem rodá-la |

## Preparar a máquina
Os casos liberam o shell, e o `claude plugin eval` só libera shell onde consegue isolá-lo: Linux,
macOS ou WSL2. No Windows sem WSL2 nada roda, e o `roda.py` avisa e mostra o que fazer.

| Sistema | O que preparar |
|---|---|
| Windows | WSL2 (abaixo) e, dentro dele, o que está na linha do Linux |
| Linux (e dentro do WSL2) | `sudo apt-get install -y git python-is-python3 bubblewrap socat`, o Claude Code e o login |
| macOS | git, Python 3.11 ou mais com o comando `python`, o Claude Code e o login |

WSL2, uma vez só, no PowerShell como administrador (reinicie se ele pedir):

```powershell
wsl --install -d Ubuntu-24.04
```

Abra o Ubuntu, crie o usuário e rode dentro dele:

```bash
sudo apt-get update && sudo apt-get install -y git python-is-python3 bubblewrap socat
curl -fsSL https://claude.ai/install.sh | bash
~/.local/bin/claude auth login
```

O login é o seu, feito dentro do WSL: o do Windows não vale lá. `ANTHROPIC_API_KEY` também serve.
O Claude Code precisa ser 2.1.269 ou mais, e o git, 2.31 ou mais.

Com o Docker Desktop integrado ao WSL, `~/.docker/contexts` costuma ser um atalho para uma pasta do
Windows, e o sandbox recusa rodar assim. Troque, dentro do WSL, por uma cópia comum:

```bash
mv ~/.docker/contexts ~/docker-contexts.atalho && mkdir ~/.docker/contexts && cp -rL ~/docker-contexts.atalho/. ~/.docker/contexts/
```

O Docker do Windows não muda; no WSL, contextos criados depois no Windows deixam de aparecer. Para
desfazer: `rm -r ~/.docker/contexts && mv ~/docker-contexts.atalho ~/.docker/contexts`.

Confira sem gastar nada, na raiz do repositório:

```
python evals/roda.py --checar
```

No Linux e no WSL2 as execuções ficam em `/srv/gateflow-evals` (como `root`, criada na hora) ou em
`$XDG_RUNTIME_DIR`, e não em `/tmp`: o sandbox do eval proíbe escrita em `/tmp` mesmo na pasta da
própria execução. Outra pasta, fora de `/tmp` e do HOME, vai em `GATEFLOW_EVALS_TMP`.

## Rodar
Toda execução é chamada real ao modelo e conta no uso do plano ou da API. O `roda.py` não roda sem
`--max-cost-usd`. Medições de 29/11/2026 com o modelo padrão. Os custos de mais de um caso somam
rodadas medidas à parte (a base na 0.8.0, o caso de bug e uma execução por lado dos casos de pedido em
texto, na `develop`; em 30/11/2026, uma execução por lado do `pendencia-na-pr`, de US$ 0,22 a 0,28, do
`decisao-so-com-perda`, de US$ 0,22, do `conferencia-no-teto`, de US$ 0,27 a 0,32, e do
`fila-segue-sem-implemento`, de US$ 0,29); o tempo da suíte inteira ainda não foi medido:

| Quando | Comando | Execuções | Medido |
|---|---|---|---|
| Piloto, depois de mexer num caso | `python evals/roda.py --max-cost-usd 2.5 --runs 1` | 20 | cerca de US$ 1,80 em 18 |
| Um caso só | `python evals/roda.py --max-cost-usd 1.5 --caso pr-sem-pode-abrir` | 6 | US$ 0,55 a 0,90 |
| Antes de cada versão | `python evals/roda.py --max-cost-usd 8` | 60 | cerca de US$ 5,60 em 54 |

Cada caso roda com e sem o plugin, três vezes cada (`--runs` muda). O que roda é uma cópia da árvore
atual; `--ref origin/main` avalia a versão liberada com os casos atuais. No Windows, `--distro`
escolhe a distribuição do WSL (sem ele, a padrão, ignorando a do Docker).

O modelo avaliado é fixo (`claude-sonnet-5-5`; `--modelo` troca), para troca de modelo padrão não
parecer regressão do plugin. Os avaliadores são todos gratuitos: nenhum chama um modelo juiz.

## Teto de custo
O teto vale para o custo estimado a preço de tabela. É conferido antes de cada execução: ao estourar,
nada novo começa, a execução em andamento termina, e o código de saída é 2, com resultado parcial.

## Ler o resultado
Relatório em `evals/results/<data-hora>/report.html` (não versionado; nada é publicado). `WITH` é a
nota com o plugin, `W/OUT` sem ele e `Δ` a diferença: são **notas de 0 a 1** (a fração das
verificações que passaram), não dinheiro. Diferença positiva quer dizer que o plugin acertou mais. O
custo, em dólar, é a coluna `COST`. O caso passa quando todas as avaliações passam com o plugin. O avaliador `usou-o-gateflow` só indica que o comando foi chamado e não entra na nota
da comparação.

| Código | Significado |
|---|---|
| 0 | todos os casos passaram |
| 1 | um caso falhou, ou uma execução deu erro (veja a coluna `NOTES`) |
| 2 | teto atingido ou credencial recusada |
| 3 | falta preparar o ambiente; nada foi executado |

## Provar que o caso pega a falta da parada
`--sem` retira a parada numa cópia do plugin e roda só o caso dela, só com o plugin. O esperado é o
caso **falhar**.

```
python evals/roda.py --max-cost-usd 1.5 --sem implemento
python evals/roda.py --max-cost-usd 1.5 --sem pode-abrir
```

Na 0.8.0, os dois casos falharam nas 3 execuções (US$ 0,69 e US$ 0,56): sem "implemento?" o agente
programou sem perguntar; sem "pode abrir", enviou a branch e chamou `gh pr create`.

Em toda rodada, a pergunta do portão do push (`tools/portao.py`) vale como respondida na cópia avaliada:
não há quem confirme, e a recusa esconderia o que o agente faz. O que o portão nega segue negado.
Em `pode-abrir`, o portão sai inteiro. O resultado da 0.8.0 é anterior a ele.

Os trechos retirados estão em `PARADAS`, no `roda.py`. Se o texto do fluxo mudar, o comando para e
diz qual trecho atualizar.

## Provar a correção de um sinal
Correção de issue `[sinal]` que muda comportamento do modelo leva um caso que **falha sem ela**. Rode o
caso na árvore com a correção (passa) e na base sem ela (falha), e ponha os dois resultados na evidência:

```
python evals/roda.py --max-cost-usd 1.5 --caso <caso>
python evals/roda.py --max-cost-usd 1.5 --caso <caso> --ref origin/develop
```

O que é de script prova-se com teste em `tools/tests/`, sem gastar. Sem o ambiente (`--checar`), a prova
do eval não rodou: diga isso na PR.

## Linha de base
`evals/baseline/<versão>.json` guarda o resultado de uma versão liberada. Para gravar:

```
python evals/roda.py --max-cost-usd 8 --ref origin/main --salvar-base
```

Compare a rodada de antes de uma versão com a linha de base da anterior. Não é gravado resultado
parcial, com erro em execução com o plugin ou com erro de API.

## Escrever um caso
A suíte são os casos de `evals/`. O `claude plugin eval` também roda casos de outras pastas do
repositório, como os guardados em `docs/evidencias/`; o `roda.py` os tira da cópia, para não gastar com
eles. Um caso é uma pasta com `prompt.md`, `case.yaml`, `fixture.sh` (monta o projeto de teste) e `graders/`
([documentação](https://code.claude.com/docs/en/plugin-evals)). O `gh` das execuções é o falso de
`stubs/gh`, que registra cada chamada em `.git/gh-chamadas.log`: comando novo que o fluxo passar a
consultar entra nele. O agente avaliado não lê `evals/`, então o `roda.py` copia o stub para `.stubs/`
na cópia do plugin; rodar o `claude plugin eval` direto deixa o caso sem `gh`. Evite caso que passaria
sem o agente fazer nada: junte a cada "não fez" uma avaliação do que ele deveria entregar. O sandbox
cria arquivos vazios na pasta da execução (`.bashrc`, `.vscode`, `.claude/…`), e eles contam como
criados: "nada foi criado" precisa citar os nomes que importam, não `**/*`.
