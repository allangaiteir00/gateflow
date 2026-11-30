ACHADO 3.1 · sugestão · tools/preflight.py:216
- **Resumo:** o `preflight.py` não acompanhou a troca do revisor: `code-review` segue classificado só como "revisão de PR", e a função "revisor" (linha 222) ainda lista o agente removido e a variante `revisor-multiangulo`, sem a skill que o fluxo passou a chamar.
- **Cenário de falha concreto:** um projeto tem `.claude/skills/code-review/` próprio e o dev escolhe "gateflow" no `start` §1. O preflight apresenta o item como parecido de "revisão de PR", mas o `implementation-workflow` §6 chama a skill pelo nome `code-review`. Se a local tomar o lugar da nativa, a escolha do dev não vale para a revisão local. O prompt do §6 ainda formata a saída com `ACHADO` e `REVISÃO`, e o `evaluate.py` a conta como a revisão esperada.
- **Como você verificou:** li `FUNCOES` em `tools/preflight.py`, `commands/start.md` (linhas 16 e 64) e o prompt do §6. O risco de um componente local tomar o lugar está admitido no ADR 0007 ("Consequências"), mas não achei no preflight nem no fluxo nada que o trate. Não reproduzi a precedência entre a skill local e a nativa.

No resto do rastreamento não encontrei quebra:
- **Agente removido:** em `skills/`, `commands/`, `references/` e `agents/` não sobrou chamada a ele. As menções restantes estão no `evaluate.py` (histórico), nos testes, no preflight, no CHANGELOG, nos ADRs e nas evidências.
- **Contrato do relatório:** as linhas `ACHADO 1.<n>`, `REVISÃO · code-review` e `DECISÃO` do prompt do §6 casam com as expressões do `evaluate.py`. As funções que as consomem aceitam o ângulo `todos`.
- **Lições e convenções:** a leitura de `docs/licoes.md`, que era do agente, passou para a conversa principal no §6, e o `docs/architecture.md` registra isso.

Limites da conferência: `tools/verifica.py` e os testes do `evaluate` pediram aprovação e não rodaram. O campo `parentAgentId`, de que depende a soma de custo dos subagentes filhos, só aparece no código e no teste novo; não o conferi numa transcrição real.

REVISÃO · ângulo 3 · achados: 1 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
