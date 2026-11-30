Revisei o diff pelo ângulo 8, contra o `CLAUDE.md` e os três guias de `docs/conventions/`. `docs/licoes.md` não existe no repositório.

ACHADO 8.1 · sugestão · skills/implementation-workflow/SKILL.md:227
- **Resumo:** o comando novo usa `python <plugin>/tools/checks.py seguranca` dentro de uma skill, mas `docs/conventions/skill_guide.md` ("Caminho do plugin leva o prefixo", linhas 62-69) pede, "em comando, skill e agente", a forma `python "${CLAUDE_PLUGIN_ROOT}/tools/preflight.py"`, e reserva o marcador próprio (`<RAIZ>`) para arquivo de apoio.
- **Cenário de falha concreto:** o cabeçalho desta skill (linha 10) só declara a raiz como `${CLAUDE_PLUGIN_ROOT}` e `<RAIZ>`. A definição de `<plugin>` que encontrei está em `commands/start.md:8` e vale para os arquivos de apoio. Quem chega ao §6 sem passar pelo `start` precisa deduzir o que é `<plugin>`. A troca é por `python "${CLAUDE_PLUGIN_ROOT}/tools/checks.py" seguranca [--base <base>]`.
- **Como você verificou:** busquei os três marcadores em `skills/`, `commands/`, `agents/` e `references/`. A linha 227 é o único `<plugin>` entre as skills, e as demais chamadas de ferramenta em skills usam `${CLAUDE_PLUGIN_ROOT}`. `references/rules.md` também usa `<plugin>`, e `tools/verifica.py:106` aceita esse prefixo e confere o arquivo citado. Por isso é sugestão, não impeditivo.

**Conferido sem violação:**
- A versão não subiu, como pede uma tarefa que vai para a `develop`.
- A regra de fluxo nova é curta, não cita número de issue nem medição e não cria agente.
- Os testes chamam a ferramenta pela linha de comando e cobrem as categorias do gatilho, os casos que liberam e os dois bloqueios novos.
- Não vi segredo, dado pessoal nem nome de empresa ou cliente no diff.

**Fora do meu ângulo, mas vale conferir:** `docs/decisions/0007-revisor-e-seguranca.md` tem links para `docs/evidencias/21/` (`medicao/README.md`, `resultados/gatilho.json` e `resultados/sondas.md`, nas linhas 15 e 40-44), e a busca nessa pasta não achou nenhum arquivo. Não contei como achado porque não encontrei regra de convenção que cubra o caso, e a evidência pode estar prevista para ser versionada depois do "pode abrir". Se não entrar na PR, os links ficam quebrados.

**Não rodado:** `python tools/verifica.py` pediu aprovação, indisponível nesta sessão. Também não rodei os testes nem o lint.

REVISÃO · ângulo 8 · achados: 1 · OK
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
