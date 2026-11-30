Rastreei quem consome o `checks.py` (`portao.py`, testes, `implementation-workflow`, `rules.md`, `architecture.md`, README). A extração de `base_de`/`existe` mantém a seleção de base anterior. A saída de `task` e `pr`, que o `portao.py` lê, não mudou. Não rodei `tools/verifica.py` nem os testes: o comando exigiu aprovação.

ACHADO 3.1 · impeditivo · docs/decisions/0007-revisor-e-seguranca.md:15
- **Resumo**: o ADR 0007 aponta para arquivos em `docs/evidencias/21/` (`medicao/README.md`, nas linhas 40 e 41 `resultados/gatilho.json` e `resultados/sondas.md`) que não estão no repositório.
- **Cenário de falha concreto**: com a branch como está, quem abre o ADR para conferir "13 de 31 PRs", a sonda do `/security-review` ou a tabela da comparação cai em link quebrado, e a decisão fica sem a prova que cita.
- **Como você verificou**: `Glob docs/evidencias/21/**` não achou nada e o `ls` confirmou que a pasta não existe. `temp/` só tem `diff.patch`, sem evidência pendente de cópia. Pela leitura de `tools/verifica.py` (linhas 103-108), ele só confere citações com `<plugin>`, `<RAIZ>` ou `${CLAUDE_PLUGIN_ROOT}`, então não pega esse caso. Se os arquivos forem entrar no commit de evidência, eles precisam sair com esses mesmos caminhos.

ACHADO 3.2 · sugestão · skills/implementation-workflow/SKILL.md:228
- **Resumo**: o `checks.py seguranca` mede o diff contra `origin/<base>` quando ela existe, mas a skill manda chamar o `security-review` com `<base>...HEAD` e a saída do comando não diz qual ref usou.
- **Cenário de falha concreto**: com `develop` local atrasada e a branch criada de `origin/develop`, o gatilho olha só os commits da tarefa. Já `develop...HEAD` inclui commits alheios já mergeados, e a revisão custa mais e pode relatar achados fora da tarefa. Sem `--base`, o agente também precisa deduzir qual base o script escolheu.
- **Como você verificou**: em `tools/checks.py`, `ref = f"origin/{base}" if existe(f"origin/{base}") else base`, e nenhum `print` mostra o `ref` no caminho de sucesso. A sonda descrita no ADR (linha 41) usou `origin/develop...HEAD`, diferente do texto da skill.

ACHADO 3.3 · sugestão · skills/implementation-workflow/SKILL.md:228
- **Resumo**: o passo não prevê o modo Local (sem remoto), em que o `checks.py seguranca` funciona pela branch local, mas o `security-review` depende, segundo o ADR, do diff contra a branch padrão.
- **Cenário de falha concreto**: num projeto sem remoto, um diff com `eval(` recebe "pede /security-review". Se a skill nativa carregar o diff por `origin/HEAD`, ela falha e o fluxo para como "etapa que não pode rodar".
- **Como você verificou**: só por leitura. `references/modes.md` define o modo Local como sem remoto, e a linha 74 do ADR diz que a skill carrega o diff contra a branch padrão mesmo com intervalo restrito. Não executei a skill num repositório sem remoto, e a sonda citada não está no repositório (achado 3.1). Vale testar antes de decidir.

ACHADO 3.4 · sugestão · skills/implementation-workflow/SKILL.md:228
- **Resumo**: a skill `security-review` é nativa do Claude Code, mas o cabeçalho deste arquivo manda tratar as skills citadas como do plugin e usar o prefixo `gateflow:`.
- **Cenário de falha concreto**: o agente segue o cabeçalho, chama `gateflow:security-review`, que não existe, e trata a etapa como indisponível.
- **Como você verificou**: o cabeçalho do `SKILL.md` diz "Skills e agentes citados aqui são os do plugin: use o prefixo `gateflow:`". O `ls skills` não tem `security-review`, e o texto novo não diz que ela é nativa.

ACHADO 3.5 · sugestão · README.md:113
- **Resumo**: a seção "Validações" do README ainda lista só `tools/checks.py task|pr` e não menciona o novo subcomando `seguranca` nem a chamada ao `/security-review`.
- **Cenário de falha concreto**: quem instala o plugin lê o README e não sabe que o fluxo agora pode rodar uma revisão de segurança, com custo próprio.
- **Como você verificou**: um `Grep` por `checks.py` mostrou que `rules.md`, `architecture.md` e a skill foram atualizados, e o README, que está fora do `git diff --stat`, não.

REVISÃO · ângulo 3 · achados: 5 · REQUER MUDANÇAS
Quem chamou: depois de verificar, escreva na conversa uma linha para cada achado,
`DECISÃO <número>: aceito` ou `DECISÃO <número>: descartado (motivo)`. Aceito é o achado que
procede, corrigido agora ou registrado; descartado é o que não procede.
