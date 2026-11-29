# Evidência · #58 · Contar só o bloqueio de hook no evaluate

Branch `fix/58-bloqueio-de-hook`, base `develop` · commits `11cf478` (entrega) e `b746890` (merge da `develop` em `044b67c`) · 2026-11-29 · PR liberada pelo dev em 29/11/2026.

## Pontos apresentados antes de liberar a PR

1. **O `formato` do registro salvo continua 2.** Duas revisões sugeriram subir para 3, porque `barrados` mudou de regra. Mantive: a `main` não grava `evaluations.jsonl` nem `formato`, então nenhuma versão liberada gerou linha com a regra antiga. Linha salva a partir da `develop` pode ter o número antigo; reavaliar o mesmo recorte a substitui.

## O que foi feito

"Comandos barrados por hook", no `evaluate`, agora conta só o que um hook barrou. Antes, somava todo resultado de ferramenta com erro cujo texto citasse "hook": um comando que falhasse e imprimisse a linha "Lint e hooks" do `preflight.py` entrava na conta.

A contagem passou a ler o que o Claude Code grava no evento do resultado: `permissionDecision` com `decision: "reject"` e `source: "hook"`. O texto do resultado deixou de ser olhado. A contagem também passou para depois do descarte de resultado repetido, então o mesmo bloqueio não soma duas vezes na conversa. A regra está descrita no cabeçalho do `tools/evaluate.py`.

### Formato conferido antes de codar

Não havia bloqueio real nas transcrições existentes. Foi gerado um, numa execução descartável do Claude Code 2.1.330 (modelo Haiku, custo estimado por tabela de US$ 0,007), com um hook de teste passado só para ela. Nenhuma transcrição foi para o repositório.

| Caso | O que ficou gravado | Conta |
|---|---|---|
| Hook `PreToolUse` barra (código 2, `deny` ou `block`) | `decision: "reject"`, `source: "hook"`; erro com texto `PreToolUse:Bash hook error: …` | sim |
| Comando falha e cita "hook" | `decision: "accept"`, com erro | não |
| Hook falha com código 1, sem bloquear | anexo de erro; o comando roda | não |
| Hook `PostToolUse` reclama com código 2 | anexo de bloqueio; o comando já rodou | não |

### Antes e depois em transcrições reais

Mesmas transcrições, script da `develop` e script corrigido:

| Recorte | Antes | Depois | Bloqueios reais |
|---|---|---|---|
| Execução descartável acima | 4 | 3 | 3 |
| Conversas do gateflow em 2026-11-29 | 9 | 0 | nenhum encontrado na varredura das transcrições locais |

## Desvios

Nenhum desvio dos critérios da issue. Limites e o que ficou de fora:

- **Transcrição sem o campo `permissionDecision` mostra 0.** Só a versão 2.1.330 foi conferida; sem reserva por texto, como combinado no plano.
- **Falha do próprio hook que impede a ferramenta** (erro no disparo ou tempo esgotado no SDK) não é contada. A revisão leu isso no executável do Claude Code; não foi reproduzido. A regra antiga contava pelo texto.
- **Bloqueio por hook `PermissionRequest`**: pela leitura do executável feita na revisão, grava a mesma origem `hook` e entra na conta. Não foi reproduzido.
- **Bloqueio dentro de subagente**: coberto por teste com transcrição montada à mão; o campo aparece nas transcrições reais de subagente, mas nenhum bloqueio real de subagente foi observado.
- O formato é interno do Claude Code e pode mudar.
- A exceção de lint do `ruff.toml` para o `evaluate.py` continua, e a `version` não mudou.

## O que sustenta isso

Escopo do diff contra a `develop`: `tools/evaluate.py` e `tools/tests/test_evaluate.py` (48 linhas a mais, 4 a menos).

- **Teste falhando antes da correção:** dos 5 casos novos, 4 falharam no código antigo, entre eles "comando que falha e cita hook não conta" (1 em vez de 0). O de bloqueio contado passa nas duas versões, como esperado.
- **Suíte inteira depois do merge:** `python -m unittest discover -s tools/tests`, 250 testes, OK, 165 s, Python 3.14.3.
- **Lint:** `ruff check .` com a 0.17.6, instalada num ambiente temporário: passou.
- **Conferência do projeto:** `python tools/verifica.py`: `ok: gateflow 0.8.0, 12 componentes`.
- **Revisão local** (`multi-angle-reviewer`, ângulos 1, 2, 3 e 8, sobre o diff antes do merge): nenhum impeditivo. Os ângulos 3 e 8 sugeriram subir o `formato` (item acima, descartado). O ângulo 8 quebrou a regra em cópias do script e cada quebra derrubou teste: voltar à contagem por texto, ignorar a origem, ignorar a decisão e tirar o descarte de repetido. O ângulo 9 (critérios da issue) foi conferido na conversa principal.

**Não rodado:**
- `ui-tester`: não há front.
- Lint de JavaScript, `ux-check` e `claude plugin validate`: o diff não toca JavaScript nem manifesto; o CI roda na PR.
- Python 3.11, a versão do CI: não rodado localmente.
- Cobertura: o projeto não mede.

## Para colar (apêndice)

Título: `fix: contar só o bloqueio de hook no evaluate`

```markdown
Closes #58

## O que muda
"Comandos barrados por hook", no `evaluate`, passa a contar só o que um hook barrou: o resultado cujo evento traz `permissionDecision` com `decision: "reject"` e `source: "hook"`. Antes, contava todo erro cujo texto citasse "hook", como um comando que falhava e imprimia "Lint e hooks". Resultado repetido conta uma vez.

O formato foi conferido numa transcrição real do Claude Code 2.1.330, gerada com um hook de teste.

## Como foi testado
- `python -m unittest discover -s tools/tests`: 250 testes, OK. Dos 5 novos, 4 falham sem a correção.
- `ruff check .` (0.17.6) e `python tools/verifica.py`: passaram.
- Em transcrições reais, um dia de conversas deste projeto foi de 9 para 0; a execução com 3 bloqueios, de 4 para 3.

## O que ficou de fora
- Transcrição sem o campo `permissionDecision` mostra 0; só a versão 2.1.330 foi conferida.
- Falha do próprio hook que impede a ferramenta não é contada (não reproduzida).
- O `formato` do registro continua 2: a `main` não grava esse registro. Linha salva a partir da `develop` pode ter o número antigo; reavaliar o recorte a substitui.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
```
