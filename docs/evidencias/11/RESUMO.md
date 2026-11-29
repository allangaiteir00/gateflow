# Evidência · #11 Reduzir o contexto fixo antes do trabalho

Branch `feat/11-contexto-inicial`, a partir da `develop` (aed6092). PR autorizada com os pontos abaixo em aberto.

Commits:
- `5f69b3e` feat: contexto inicial no assess-project
- `747782a` fix: ajustes da revisao local

## Em aberto
1. **Medida antes e depois (critério de aceite).** Há o "antes"; o "depois" depende da limpeza, que é do dev. Para comparar igual:
   1. no app, abrir uma sessão nova neste projeto e mandar `oi`;
   2. desligar o que não se usa, pelo [roteiro](../../../skills/assess-project/references/context-cleanup.md);
   3. abrir outra sessão nova, mandar `oi` e comparar as duas com `python tools/context.py`.
2. **O `assess-project` com o texto novo não rodou.** A execução pelo terminal falhou por login expirado e, além disso, listou o gateflow instalado (0.8.0), não o da branch.
3. **`/skill-doctor` no app desktop** não está documentado nem foi testado. Se o app o reconhecer, o roteiro muda.

## O que foi feito
**Número do contexto inicial** (`tools/context.py`, novo). O modelo não executa `/context`, então o script lê a transcrição e soma o que o primeiro pedido de cada conversa levou: entrada, cache escrito e cache lido. Mostra as últimas conversas do projeto, com os worktrees, marca a atual e não imprime conteúdo.

| conversa | quando | onde | modelo | tokens |
|---|---|---|---|---|
| 78125231 (esta) | 2026-11-29 12:59 | claude-desktop | claude-sonnet-5-5 | 73.556 |
| 9ea61123 | 2026-11-29 12:59 | claude-desktop | claude-sonnet-5-5 | 73.509 |
| 3753910e | 2026-11-29 12:36 | claude-desktop | claude-sonnet-5-5 | 76.458 |
| 47576e3f | 2026-11-29 12:36 | claude-desktop | claude-sonnet-5-5 | 76.560 |
| 2f937c4c | 2026-11-29 12:36 | claude-desktop | claude-sonnet-5-5 | 76.482 |

Este é o **antes**, sem limpeza: nas 9 conversas do projeto encontradas, todas no app desktop, o primeiro pedido foi de 72.151 a 76.560 tokens. As primeiras mensagens são diferentes entre si, por isso a comparação pede a mesma.

**`assess-project`.** Passa a rodar o script, mostra o número no relatório, indica `/context` e `/skill-doctor` e aponta o roteiro, que só é lido se você quiser limpar. Continua só lendo.

**Roteiro de limpeza** (`skills/assess-project/references/context-cleanup.md`, novo): medir, ver o que ocupa, achar o que está parado, desligar (tabela com app desktop e terminal) e medir de novo.

**Arquitetura:** dois trechos de `docs/architecture.md` citam o script.

### Comandos conferidos na documentação oficial (29/11/2026)
| Comando | Terminal | App desktop |
|---|---|---|
| `/context` | [documentado](https://code.claude.com/docs/en/commands), e `all` expande | [documentado](https://code.claude.com/docs/en/desktop); `all` não é citado lá |
| `/skill-doctor` | [documentado](https://code.claude.com/docs/en/skills), 2.1.252 ou mais novo | não documentado |

## Desvios
- **Script novo em `tools/`**, fora dos arquivos previstos para a tarefa. Aprovado no plano; segue o guia de escrita ("o que a máquina pode conferir vai para `tools/`"). Nenhuma outra tarefa em andamento usa o arquivo.
- **`/context all` só para o terminal.** A issue pede orientar `/context all`; no app desktop o texto manda `/context`.
- **`/skill-doctor` com ressalva** de que não está documentado para o app desktop.
- **Sem teste versionado:** `tools/tests/` é de outra tarefa. A prova abaixo ficou fora do repositório.
- **Achados da revisão, os três corrigidos:** contava conversa começada em outra pasta e movida para o projeto; errava a raiz em submódulo e em git anterior ao 2.31; o roteiro não cobria a barra lateral com **Plugins** nem servidor MCP posto em arquivo.
- **"Não há aviso de contexto" (`rules.md`)** foi examinado na revisão: a medição entra no relatório do `assess-project`, não avisa nada durante a tarefa.
- **Seguiu sem `/gateflow:setup-project`**, com guia de testes, testes e lint em falta: são da #6.
- **Fora do escopo:** desligar skills ou conectores da conta, antecipar para o portfólio, a janela de compactação (#10), o README e, na liberação, registrar em qual tarefa do portfólio a versão entrou.
- **Limite conhecido:** o número inclui a primeira mensagem, e app e terminal carregam coisas diferentes.

## O que sustenta isso
Escopo pelo diff: 4 arquivos, 125 linhas a mais e 7 a menos; um script Python e três documentos.

- `python tools/verifica.py`, depois das correções: `ok: gateflow 0.8.0, 12 componentes`.
- `claude plugin validate .` (binário 2.1.330 do app), depois das correções: passou com avisos. Os que apareceram na primeira rodada são do repositório, não do diff: `CLAUDE.md` na raiz, licença e ícone ausentes.
- Prova do script com pasta de usuário falsa e repositórios temporários, depois das correções: **14 casos, 0 falhas**. Cobre sem conversa, linha inválida, subagente, uso zerado, worktree, projeto vizinho, ordem, cópia, `--ultimas`, conversa atual ausente ou em outra pasta, pasta sem git, subpasta e submódulo.
- Script contra as transcrições reais: saiu a tabela acima; a conversa movida de outra pasta, apontada na revisão, deixou de aparecer.
- Revisão por `gateflow:multi-angle-reviewer` sobre `5f69b3e`: convenções sem achado; linha a linha sem impeditivo e com 3 sugestões, aplicadas em `747782a`. As correções não passaram por nova rodada do revisor. O trecho do desktop sobre a barra lateral com **Plugins** foi conferido por dois agentes; um deles só o obteve resumido.

### Não rodado
- `assess-project` com o texto novo (ponto 2 em aberto).
- Python 3.11, Linux e um git antigo real: a prova rodou só neste Windows.
- Teste do `ux-check` e `ui-tester`: nada de JavaScript nem de tela mudou.
- Tempo das rodadas e cobertura: não medidos.

## Para colar (apêndice)

```markdown
Closes #11

## O que muda
- `tools/context.py`: mostra os tokens do primeiro pedido das conversas do projeto, lidos da transcrição.
- `assess-project` mostra esse contexto inicial, indica `/context` e `/skill-doctor` e aponta um roteiro curto de limpeza. Quem desliga skill, plugin ou conector é o dev.
- `docs/architecture.md` cita o script.
- `/skill-doctor` não está documentado para o app desktop; o texto diz isso.

## Como foi testado
- `python tools/verifica.py` e `claude plugin validate .`
- Prova local do script (14 casos, sem teste versionado) e execução sobre transcrições reais
- Revisão local por convenções e linha a linha

## O que ficou de fora
- Medida depois da limpeza, que é do dev
- Execução do `assess-project` com o texto novo
- Teste versionado do script
- Registrar, na liberação, em qual tarefa do portfólio a versão entrou

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu

## Evidência
```
