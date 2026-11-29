# Evidência da issue #3: registro de avaliação comparável entre versões

- **Branch:** `feat/3-registro-de-avaliacao`, base `develop`
- **Commits:** `c7ed5cd` (entrega) e `60e996d` (ajustes da revisão local); `d3843cb` traz a `develop` com a #9, só documentos, sem conflito
- **Arquivos:** `tools/evaluate.py`, `tools/tests/test_evaluate.py`, `skills/evaluate/SKILL.md`
- **Estado:** PR liberada pelo dev em 29/11/2026.

## Como a PR foi aberta

O dev liberou a PR sem pedir mudança. Ficam assim:

1. **O filtro por projeto deixa de contar trabalho que antes entrava, em 2 de 18 branches reais.** Uma entrega que mexeu em dois repositórios agora sai em duas partes (US$ 1,91 no dono da branch e US$ 1,08 no outro, antes 2,99 juntos). Outra, feita numa pasta irmã que já foi removida, **não é encontrada a partir do repositório ao lado**: o script só avisa a pasta, e com ela em `--projeto` saem US$ 5,06 de 6,13. Não há como somar duas pastas numa avaliação.
2. **Documentos fora dos arquivos desta tarefa não mudaram.** A arquitetura (que entrou com a #9) lista o que fica fora do repositório e ainda não tem o `evaluations.jsonl`; o README cita só o `evaluations.md`.

## O que foi feito

### Registro por avaliação
Com `--salva`, além do texto de sempre, a avaliação grava uma linha JSON em `~/.gateflow/evaluations.jsonl`. Avaliar de novo o mesmo recorte do mesmo projeto **substitui** a linha. Um recorte menor (branch com `--dia` ou `--sessao`) tem linha própria e não apaga o da branch. Linha que o script não consegue ler é mantida.

Campos, que as #4 e #5 vão estender: `formato`, `chave`, `tipo`, `alvo`, `dia`, `sessao`, `projetos`, `branches`, `versoes_plugin`, `modelos`, `avaliado_em`, `total`, `por_estado`, `conversas`, `maior_contexto`, `agentes`, `barrados`.

### Versão do plugin
Sai da conversa, nunca do plugin instalado hoje: é o número no caminho do texto que o plugin carregou. Citação desse caminho em saída de comando ou em mensagem de outra sessão não conta. Conversa em que o plugin foi atualizado no meio mostra as duas versões. Sem número no caminho, fica `desconhecida`.

### Filtro por projeto
`--branch` conta só o repositório da pasta atual (pasta principal e worktrees), ou o de `--projeto`, que aceita caminho ou trecho dele.

- Trecho que casa com mais de um repositório para e lista os candidatos.
- Evento em outro repositório fica de fora. Pasta sem git (scratchpad, pasta de plugins) acompanha a conversa.
- Se a mesma branch aparece fora do projeto, o relatório diz onde.
- Rodar fora de um repositório sem `--projeto` agora é erro; antes contava tudo.

### Preço do Haiku
Pedido do Haiku 5.5 com prompt acima de 100.000 tokens (entrada, cache escrito e cache lido) paga inteiro a faixa maior. Valores conferidos na [tabela oficial](https://platform.claude.com/docs/en/about-claude/pricing) em 29/11/2026. O Haiku 4.5 ganhou linha própria: antes saía pelo preço do 5.5, um décimo do dele.

### Relatório e skill
O relatório ganhou uma linha com projeto, versão do plugin e modelos. A skill `evaluate` passou a citar `--projeto` e o histórico em JSON para comparar versões.

### Exemplo da issue
Dois projetos inventados com a mesma branch, um na 0.7.0 e outro na 0.8.0 (saída real do script):

```text
$ evaluate.py --branch feat/busca --projeto loja --salva   (código 0)
Projeto: /exemplo/loja | versão do plugin: 0.7.0 | modelos: claude-opus-5-5
| **Total** | 0 | 100 | 0 | 50k | 0.01 | 1 |
A branch também aparece fora do projeto, sem contar: /exemplo/blog (--projeto <pasta>).

$ evaluate.py --branch feat/busca --projeto blog --salva   (código 0)
Projeto: /exemplo/blog | versão do plugin: 0.8.0 | modelos: claude-opus-5-5
| **Total** | 0 | 7k | 0 | 50k | 0.15 | 1 |
A branch também aparece fora do projeto, sem contar: /exemplo/loja (--projeto <pasta>).

$ evaluate.py --branch feat/busca --projeto exemplo --salva   (código 1)
--projeto exemplo: mais de um projeto, informe o caminho: /exemplo/blog, /exemplo/loja
```

Depois de avaliar `loja`, `blog` e `loja` de novo, o arquivo ficou com 2 linhas.

## Desvios

**Em relação à issue**
- **Linha JSON só com `--salva`.** A issue pede uma por avaliação; a skill sempre usa `--salva`, e rodar sem ele continua não gravando nada.
- **Versão nem sempre existe.** Instalação feita pelo app não traz o número no caminho. Ler o plugin instalado contraria a issue, então fica `desconhecida`. Em 18 branches reais: 7 com versão, 2 com versão em parte das conversas, 9 sem. Gravar a versão na própria conversa mexe em `preflight.py` ou `start.md`.
- **O texto continua acumulando.** Só o JSON não duplica; o `evaluations.md` segue como antes.
- **Linha de preço do Haiku 4.5**, não pedida (aprovada no plano).

**Em relação ao plano aprovado**
- O plano contava um evento pela pasta. As transcrições reais gravam, em pasta sem git, a branch que sobrou da pasta anterior; por isso essas pastas acompanham a conversa.
- Entraram: o aviso de branch fora do projeto, o erro fora de repositório, os campos `dia` e `sessao`, o tratamento de submódulo (o git lista a pasta interna) e a saída de erro em UTF-8.
- `--projeto` só vale como caminho quando tem barra (ou é `.`); nome solto é sempre trecho.

**Achados da revisão mantidos**
- Worktree fora da pasta principal e já removido não soma com o projeto: roda-se `--projeto` com o caminho dele, em registro separado.
- Projeto aberto por junção do Windows pode não ser encontrado. Não confirmei como o Claude Code grava a pasta nesse caso.
- `--projeto` apontando para uma pasta sem git soma tudo o que houver dentro dela.

**Fora do escopo**
- Planejamento feito em branch `claude/...` não entra no `--branch` (apontado pela sessão da #9).
- Modelos antigos de Opus, Sonnet e Fable saem pelo preço do atual.
- `checks.py task` acusa branch existente quando o número da issue aparece dentro de outro nome.

## O que sustenta isso

**Gate.** Escopo tirado do diff: um script, o teste dele e um texto de skill.

| Verificação | Resultado |
|---|---|
| `python -m unittest discover -s tools/tests` | 36 testes, 36 passaram, 39,9 s (Python 3.14.3, Windows), no código de `60e996d` |
| `python tools/verifica.py` | ok, 0.8.0, 12 componentes (depois de trazer a `develop`) |
| `claude plugin validate .` | passou com avisos sobre `CLAUDE.md` na raiz, licença e ícone, em arquivos que esta branch não toca |

Os testes rodam o script por subprocesso, com pasta de usuário temporária, transcrições inventadas e repositórios git criados na hora. Cobrem os três critérios da issue: campos do registro, reavaliação sem duplicar, filtro de projeto e faixa de preço (100.000 e 100.001, soma com cache, por pedido, subagente, Haiku 4.5).

**Comparação em conversas reais** (script da `develop` contra o novo, sem `--salva`, só números):

| Branches | Resultado |
|---|---|
| 15 de 18 | tokens, custo e tempo idênticos |
| 1 | mesmos tokens; custo de US$ 7,60 para 7,79, pela faixa do Haiku |
| 1 | US$ 2,99 antes; agora 1,91 no repositório dono da branch e 1,08 no outro. A soma confere |
| 1 | US$ 6,13 antes; agora 5,06 com `--projeto` na pasta removida. Os eventos de base do repositório ao lado saíram; rodando dentro dele, "nenhuma conversa", com o aviso da pasta |

Na primeira dessas duas, o segundo repositório não tem a branch no reflog: o nome veio gravado do repositório anterior, e quem rodar `--branch` lá vê esse trecho como dela. O tempo ativo aparece inteiro dos dois lados (13 min cada), porque os intervalos continuam menores que 5 minutos mesmo sem os eventos retirados.

**Revisão local.** `gateflow:multi-angle-reviewer` em três ângulos (linha a linha, comportamento mudado, simplificação) sobre `c7ed5cd`: nenhum achado impeditivo. Corrigidos com teste: repositório de fora contado quando sem branch; trecho que separava pasta principal e worktree, ou via ambiguidade em pasta sem git; nome igual a uma subpasta virando caminho; pasta sem git somando repositórios vizinhos e aparecendo como projeto; recorte parcial gravado sem dizer o filtro. Simplificações aplicadas.

**O que não rodou**
- **Segunda revisão sobre `60e996d`:** os ajustes só passaram pelos testes e pela comparação em conversas reais.
- **Python 3.11 e Linux:** não há 3.11 nesta máquina, e o CI ainda não roda estes testes (é a #6). O CI da PR confere só a sintaxe em 3.11.
- **Lint e cobertura:** o projeto não os tem.
- **`ui-tester`:** não há front.
- **Medição independente dos totais:** não faz parte desta issue; a comparação é contra o script anterior.

**Guias que faltam** (preflight): testes, arquitetura, issue, testes e lint na hora do plano. Segui o código vizinho; arquitetura e template de issue entraram depois, com a #9.

## Para colar (apêndice)

```markdown
Closes #3

## O que muda
- Cada avaliação salva grava uma linha JSON em `~/.gateflow/evaluations.jsonl` com versão do plugin, modelos, projeto e branch. Reavaliar o mesmo recorte substitui a linha.
- A versão do plugin é lida da conversa; sem número no caminho de instalação, fica "desconhecida".
- `--branch` conta só o projeto da pasta atual, ou o de `--projeto`, e avisa quando a branch aparece fora dele. Fora de um repositório, `--projeto` passa a ser obrigatório.
- Haiku 5.5 acima de 100 mil tokens por pedido usa a faixa maior; Haiku 4.5 ganhou preço próprio.

## Como foi testado
- `python -m unittest discover -s tools/tests`: 36 testes (Python 3.14, Windows).
- `python tools/verifica.py` e `claude plugin validate .`.
- Comparação com o script anterior em 18 branches reais: 15 idênticas; 1 muda só o custo (Haiku); 2 contam menos (uma entrega dividida entre dois repositórios e uma feita em pasta irmã já removida).
- Revisão local em três ângulos; os ajustes dela não passaram por segunda revisão.

## O que ficou de fora
- Somar duas pastas numa avaliação (repositório vizinho ou worktree externo removido).
- Versão em conversas de instalação sem número no caminho.
- Planejamento feito em branch `claude/...`.
- Preço de modelos antigos de Opus, Sonnet e Fable.
- Passo de teste no CI (#6).
- Linha do `evaluations.jsonl` na arquitetura.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência
```
