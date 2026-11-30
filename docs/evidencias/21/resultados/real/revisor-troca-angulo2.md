**Ângulo 2 (comportamento removido): nada encontrado.**

O que conferi, comparando cada invariante removida ou alterada com o código novo:

| Antes | No diff | Situação |
|---|---|---|
| O revisor lia convenções, guias e `docs/licoes.md` (ângulo 8) e o contrato da issue (ângulo 9) | Passam para a conversa principal, no §6 do `implementation-workflow`, com a linha de `licoes.md` ajustada em `architecture.md` | mantido |
| Ângulos 4 a 7: reuso, simplificação, eficiência e altitude | Saem do fluxo | perda declarada nas consequências do ADR 0007 |
| O diff da revisão incluía arquivos ainda não rastreados e era refeito depois de corrigir | Há commit do que faltar antes de chamar a skill com `<base>...HEAD`; no modo Local, não precisa ser o final | mantido |
| A descrição do agente e o relatório pediam as linhas `DECISÃO` | A instrução está no texto do §6 | mantido |
| `evaluate.py` contava o `multi-angle-reviewer` pelo tipo do agente | `REVISOR_ANTIGO` mantém essa contagem, e o fecho com `ângulo` continua casando com a expressão `FECHO`. Para o agente antigo, que não abre subagentes, a soma do custo dos filhos não muda o valor | mantido, por leitura do código |
| Contrato do arquivo `temp/diff-<issue>.patch` | A linha saiu de `architecture.md`; a busca por `diff-<` e `.patch` em skills, comandos, referências, ferramentas, hooks, evals e agentes não achou consumidor | removido sem sobra |
| Referências ao agente apagado | Restam o histórico (CHANGELOG, ADRs, evidências), o `REVISOR_ANTIGO`, os testes dele e a lista de nomes parecidos do `preflight.py`, que ainda serve para detectar revisor local | sem quebra |

Dois pontos ficaram de fora dos achados:
- **Nome `code-review`:** uma skill local com esse nome pode tomar o lugar da revisão, o que o `gateflow:multi-angle-reviewer`, com prefixo, não permitia. O ADR 0007 já declara esse risco.
- **Revisor só de leitura:** o subagente `general-purpose` tem ferramentas de escrita, que o agente antigo não tinha. O prompt manda não corrigir nada, e não tenho um caso concreto de falha.

Não rodei `tools/verifica.py` (o comando pediu aprovação) nem os testes. As conclusões vêm da leitura do diff, do código e das buscas.

REVISÃO · ângulo 2 · achados: 0 · OK
