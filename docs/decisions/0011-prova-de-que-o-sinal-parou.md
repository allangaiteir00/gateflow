# 0011. Como se prova que a correção fez o sinal parar

Status: aceita · 2026-12-01

Completa a [0010](0010-sinal-vira-issue-sem-pergunta.md), que leva o sinal do `evaluate` a uma issue do plugin.

## Contexto
Fechar a issue não mostra que o problema acabou. A versão instalada pode estar atrás da correção: ocorrência de
versão antiga não diz que a correção falhou. E a tarefa que corrige não sobe a versão; ela só existe na liberação.

## Decisão
- **A correção leva a prova.** A issue `confirmado` diz que a correção precisa de teste ou caso de eval que falha sem
  ela, e a tarefa que a corrige segue o roteiro de bug (`commands/start.md` §4, `references/bug-fix.md`): script se
  prova com teste; comportamento do modelo, com caso de eval (`evals/README.md`).
- **A versão da correção fica na issue.** Na liberação, `registro.py --correcao <sinal>=X.Y.Z` comenta
  ``Correção na versão `X.Y.Z` `` na issue do sinal. Vale a última registrada.
- **Cada ocorrência é comparada pela versão do plugin.** Todas as versões dela antes da correção: antes. Todas na
  versão da correção ou depois: depois. Sem versão, ou com versões dos dois lados: desconhecida, fora da conta.
- **Reincidência vai na própria issue.** A ocorrência de depois entra com a marca `reincidência`, montada pelo
  script como o resto, e a saída do registro a destaca. A issue fechada continua sem ser reaberta.
- **`registro.py --situacao`** só lê: por issue de sinal, as ocorrências de cada lado com as versões, as avaliações
  desta máquina que mediram o sinal depois da correção (a tarefa avaliada de novo conta uma vez) e a situação. Com menos de 3 dessas avaliações, a situação é
  "sem dados suficientes"; com 3 ou mais e nenhuma ocorrência, "não voltou em N avaliações"; nunca "resolvido".
- **Quantas `confirmado` procederam** sai no fim do mesmo comando: procedeu a que tem correção registrada; não
  procedeu a fechada sem correção; a aberta sem correção está sem desfecho. É a base para decidir a correção
  automática.
- **Só vale comentário de quem mantém** (dono, membro ou colaborador) como correção ou ocorrência: o repositório é
  público.

## Alternativas descartadas
- **Guardar a versão da correção num arquivo local:** não vale entre máquinas e se perde; a issue já é a fonte.
- **Tirar a versão da PR que fechou a issue:** a tarefa não sobe a versão, e a issue só fecha no merge para a `main`.
- **Comparar pela data:** quem não atualizou o plugin continua gerando ocorrência da versão antiga depois da correção.
- **Reabrir a issue na reincidência:** fechar e reabrir são de quem mantém (0010).
- **Barrar no `checks.py pr` a PR de sinal sem teste:** ele não lê a issue hoje; a cobrança fica no roteiro.

## O que não cobre
- O 3 é escolha, não medida: sinal raro pode não voltar em 3 avaliações e ainda existir.
- As avaliações sem o sinal só existem na máquina (`~/.gateflow/evaluations.jsonl`): em outra, a situação sai "sem
  dados suficientes" mesmo com a correção boa. As ocorrências vêm da issue e valem em qualquer uma.
- Sem o `--correcao` na liberação, nada é comparado: a situação diz "sem correção registrada".
- "Procedeu" mede se houve correção, não se o problema era o que o sinal dizia.
- Issue de sinal aberta por terceiro com o mesmo título ainda seria achada pelo registro (0010).

## Consequências
- A liberação ganha um passo quando leva correção de sinal (`docs/conventions/pr_guide.md`).
- O texto do comentário de correção e o trecho `· plugin <versões> ·` da ocorrência viram contrato
  (`docs/architecture.md`).
