# Evidência da issue #86 · registro dos sinais em issues

- Issue: #86 (G34 · Registro dos sinais em issues: confirmado ou a validar)
- Branch: `feat/86-registro-dos-sinais`, saída da ponta da PR #98 (issue #85, sinais no evaluate)
- Commits: `500ef81` (feat), `6f15ff2` (correções da revisão local), `8988fb8` (saída em UTF-8 e números do ensaio na ADR)
- Estado: aprovada para abrir a PR

## O que falta você decidir

Nada a decidir para a PR abrir.

Lição gravada em `docs/licoes.md`, como aprovada:

> Script novo que imprime texto com acento chama `sys.stdout.reconfigure(encoding="utf-8")` no início: os testes rodam o script dentro do processo e não veem a codificação do terminal do Windows (#86)

Sem proposta ao plugin.

## O que foi feito

### Registro (`tools/registro.py`, novo)

Depois que o `evaluate` salva um recorte com sinal disparado, um script leva cada sinal ao repositório do plugin, sem pergunta:

- sinal que ainda não tem issue vira issue com a etiqueta `confirmado` ou `a validar`; o script cria as duas etiquetas se faltarem;
- sinal que já tem issue, aberta ou fechada, recebe só um comentário com a ocorrência nova, sem reabrir; a mesma ocorrência duas vezes não escreve nada;
- no máximo 2 issues novas por recorte avaliado; o excedente só aparece na saída;
- falha do `gh` (rede, permissão, programa ausente, resposta fora do formato) não barra nada: a ocorrência fica pendente no estado local e entra na rodada seguinte.

A classificação só gasta modelo quando o sinal é novo e tem regra no catálogo: o script imprime `classificar:` com a regra e o passo de validação, o modelo confere na conversa avaliada e roda de novo com `--etiqueta`. Sinal sem regra no catálogo (hoje, `erro-repetido`) sai `a validar` direto, e o script recusa `confirmado` para ele.

### Privacidade

A issue e o comentário são montados pelo script, só com: identificador do sinal, textos fixos do catálogo, números inteiros de nome conhecido, versões do plugin no formato X.Y.Z e uma marca de 12 caracteres. A marca é um resumo da chave do recorte com um sal que só existe na máquina; não dá para voltar dela a projeto ou branch. Nada da análise do modelo vai para o GitHub.

### Só para quem mantém

O registro só age com `~/.gateflow/registro.json` contendo `{"repositorio": "<dono>/<nome>"}`. Sem o arquivo, que é o padrão de quem instala, o script não chama o `gh` nem para ler, e o `evaluate` nem imprime a linha `Registro de sinais:`.

### Fluxo e documentos

`references/rules.md` ("Decisões") e o `implementation-workflow` (seções 8 e 10) dizem a única exceção ao "público pergunta sempre". A skill `evaluate` manda rodar a linha `Registro de sinais:` quando ela aparece. A ADR 0010 registra a decisão, os limites e os números do ensaio; `docs/architecture.md` e o `README.md` descrevem os dois arquivos novos de `~/.gateflow/`.

## Decisões e desvios

### Desvios

- **Título da sessão não mudou.** O fluxo pede troca a cada fase; a ferramenta `set_session_title` não existe nesta sessão. As fases ficaram só no cabeçalho do plano.
- **Ensaio real sobre um recorte cortado.** A issue pedia o ensaio com o sinal das decisões de revisão não registradas. Nenhum recorte salvo tinha esse sinal, então usei a conversa desta tarefa cortada (`--ate`) antes de eu gravar as decisões da revisão: 6 achados sem decisão. Por isso a issue desse sinal saiu `a validar`, não `confirmado`: as decisões foram gravadas minutos depois.
- **Suíte inteira não rodou aqui** (cerca de 19 min); fica para o CI. Rodei o escopo do diff.

### Decisões tomadas

- Configuração num arquivo próprio em `~/.gateflow/`, não no repositório nem em variável do projeto: nome de repositório não entra no código e quem instala não envia nada sem saber.
- Limite de 2 issues novas por recorte.
- "Sinal conhecido" é a issue cujo título começa por `[sinal] <identificador> ·`, buscada no GitHub. O estado local guarda também o número da issue criada, porque a busca demora a enxergar issue nova.
- Sinal novo com regra que ninguém classificou fica pendente e volta a pedir classificação.
- Para o ensaio criei e apaguei `~/.gateflow/registro.json`; ficou `registro-estado.json` (sal e números das issues). Fechei a issue #100 para provar o caso da fechada e reabri em seguida.

Revisão local (`code-review`, 6 achados):

| nº | achado | decisão | o que foi feito ou motivo |
|---|---|---|---|
| 1.1 | exceção não prevista no laço perdia sal, contador e pendentes | aceito | estado gravado em `finally`; resposta do `gh` fora do formato vira pendente |
| 1.2 | pendente de outro recorte sem etiqueta sumia | aceito | tudo que não conclui fica pendente, inclusive o que espera classificação |
| 1.3 | limite furava com a rodada interrompida | aceito | coberto pelo `finally` |
| 1.4 | busca do GitHub atrasa e duplicaria issue recém-criada | aceito | estado guarda o número da issue de cada sinal e esquece a que sumiu |
| 1.5 | comentários do `gh issue view` viriam paginados | descartado | o `gh` carrega todas as páginas quando o campo é pedido (não testei com issue de muitas páginas) |
| 1.6 | ADR citava evidência fora da branch | aceito | os números do ensaio estão na própria ADR |

### Acompanhamento

- Corrigir o que o sinal aponta, abrir PR ou mergear sozinho: fora, como a issue manda.
- Versão e CHANGELOG: ficam para a liberação.

## O que sustenta isso

- `python -m unittest discover -s tools/tests -p test_registro.py`: 29 testes, OK, 0,8 s. Cobrem desligado (nenhuma chamada ao `gh`), classificação, repetição, issue fechada, dados sensíveis plantados no recorte (branch, caminho, texto livre, número de nome desconhecido, versão fora do formato), limite e falhas do `gh`.
- `python -m unittest discover -s tools/tests -p test_evaluate.py -k Sinais`: 27 testes, OK, 13 s.
- Antes das correções da revisão, os arquivos `test_[evr]*.py`: 251 testes, OK, 170 s.
- Seis mutações no script (ligar sem configuração, enviar qualquer número, enviar qualquer versão, aceitar `confirmado` sem regra, tirar o limite, tirar a checagem de repetição): em todas, teste falha.
- `python -m ruff check .`: sem erro. `python tools/verifica.py`: ok, 12 componentes. `claude plugin validate .`: passou, com avisos.
- Ensaio real em 01/12/2026, plugin 0.10.0, no repositório do plugin:
  - sem a configuração: o `evaluate` não imprimiu a linha e o script disse "desligado";
  - com ela: issue #99 (`decisao-sem-registro`, `a validar`) e issue #100 (`titulo-sem-estado`, `confirmado`), etiquetas criadas pelo script;
  - mesmo recorte de novo: "ocorrência já registrada", nenhuma escrita;
  - outro recorte, com a #100 fechada: comentário "nº 2", sem reabrir;
  - o corpo da #99, lido de volta, só tem textos do catálogo, a marca, `plugin 0.10.0` e os quatro números.
- O ensaio achou um defeito que os testes não viam: a saída do script saía com acento quebrado no terminal do Windows. Corrigido no terceiro commit.
- Custo da classificação: um pedido a mais ao modelo para os dois sinais, com 729 tokens de saída, 684 de cache escrito e 88 mil de cache lido. Dá cerca de US$ 0,06 pela tabela de API, US$ 0,03 por sinal. Cresce com o tamanho da conversa; sinal conhecido ou sem regra custa zero de modelo.

Não foi rodado: a suíte inteira (CI), `tools/verifica.py --base origin/main` (é da liberação), falha de rede de verdade (só simulada) e issue com muitas páginas de comentários.

## Para colar (apêndice)

```markdown
Closes #86

Depende de #85 (PR #98): esta branch saiu da ponta dela. O merge vai na ordem, a #98 primeiro.

## Decisões e desvios

### Desvios

- Título da sessão não mudou: `set_session_title` não existe na sessão; as fases ficaram no plano.
- O ensaio real usou a conversa da própria tarefa cortada antes de as decisões da revisão serem gravadas (6 achados sem decisão); nenhum recorte salvo tinha esse sinal. A issue dele saiu `a validar`.
- A suíte inteira não rodou na máquina; fica para o CI.

### Decisões tomadas

- Registro ligado só por `~/.gateflow/registro.json` com o repositório; sem o arquivo, nenhuma chamada ao `gh`.
- Limite de 2 issues novas por recorte avaliado; o excedente só aparece na saída.
- Sinal conhecido é a issue de título `[sinal] <identificador> ·`, aberta ou fechada; ocorrência nova entra como comentário, sem reabrir.
- O modelo só classifica sinal novo que tem regra no catálogo; sem regra, o script põe `a validar` e recusa `confirmado`.
- Revisão local, 6 achados: 5 aceitos e corrigidos (estado gravado mesmo com a rodada interrompida, pendente que espera classificação não some, limite, issue recém-criada lembrada no estado, números do ensaio na ADR) e 1 descartado (paginação de comentários: o `gh` carrega todas as páginas).

## O que muda

- `tools/registro.py` (novo): leva os sinais disparados de um recorte salvo ao repositório do plugin, como issue com `confirmado` ou `a validar`, ou como comentário na issue que já existe. Texto montado por script, sem dado do projeto.
- `tools/evaluate.py`: com sinal disparado e o registro ligado, imprime a linha `Registro de sinais:` com o comando.
- `tools/sinais.py`: cada sinal diz os nomes dos números que pode enviar.
- `references/rules.md`, `implementation-workflow`, skill `evaluate`, ADR 0010, `docs/architecture.md` e `README.md`: a exceção ao "público pergunta sempre" e os limites dela.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado

- `test_registro.py`: 29 testes com `gh` simulado (desligado, classificação, repetição, issue fechada, dados sensíveis, limite, falhas). Seis mutações no script fazem teste falhar.
- Sinais do `test_evaluate.py`: 27 testes. `ruff`, `tools/verifica.py` e `claude plugin validate .` passam.
- Ensaio real com a configuração ligada: issues #99 (`a validar`) e #100 (`confirmado`), etiquetas criadas, repetição sem escrita e comentário em issue fechada sem reabrir.
- Custo da classificação: um pedido a mais para dois sinais, cerca de US$ 0,06 (US$ 0,03 por sinal) pela tabela de API.

## Acompanhamento

- Corrigir o que o sinal aponta continua sendo tarefa à parte, decidida por quem mantém.

## Pendências

- [ ] ação do dev · dev · criar `~/.gateflow/registro.json` com o repositório do plugin para ligar o registro de vez (hoje está desligado)
- [ ] decisão · dev · manter ou fechar as issues #99 e #100, abertas pelo ensaio
- [ ] ação do dev · dev · registrar na tarefa do portfólio em qual versão liberada esta mudança de fluxo entrou · depois de #86

## Evidência
```
