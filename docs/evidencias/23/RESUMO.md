# Evidência · #23 · preparar o plugin para terceiros

Branch `feat/23-preparar-para-terceiros`, sobre a `develop` (4a1453c) · commit `082e0cc` · PR liberada pelo dono ("pode abrir", 2026-11-29)
Entrega parcial (`Refs #23`): a issue continua aberta.

## Decisões e pontos em aberto
1. **Ícone:** o desenho abaixo foi apresentado, e a PR foi liberada sem pedido de ajuste.
2. **`Refs #23` na conferência da PR:** o `checks.py pr` só aceita `Closes #23`, então acusa o bloqueio "o corpo da PR não tem 'Closes #23'". A liberação inclui abrir assim mesmo, se esse for o único bloqueio. Aceitar parcial na ferramenta é melhoria para depois (não feita aqui).
3. **Antes de convidar alguém:** o convite dá acesso de escrita, porque repositório privado de conta pessoal não tem colaborador só de leitura (documentação do GitHub). A `main`, de onde o plugin é instalado, não tem proteção de branch, e a API informou que regras pedem GitHub Pro ou repositório público. O convidado também lê o histórico e as PRs. Nada foi mudado.
4. **Arquivo da sua instalação que mudou:** `~/.claude/plugins/known_marketplaces.json` foi modificado durante os testes de instalação (entrada `gateflow`, campo `lastUpdated`), entre dois testes isolados. A causa não foi verificada, não há cópia anterior do conteúdo e não mexi no arquivo. `settings.json` e `installed_plugins.json` ficaram iguais.

## O que foi feito

### README
Alguém de fora agora tem, nesta ordem: o que precisa **antes de instalar** (convite ao repositório privado, autorização escrita para usar, Claude Code no terminal, git com acesso ao GitHub, Python no comando `python`), a **instalação** com o que fazer quando o acesso falha, e uma **primeira tarefa** completa numa pasta vazia, sem GitHub, com o pedido pronto para colar, as respostas em cada parada e o que sobra no fim. O preparo para tarefas com tela ganhou seção própria, e os limites dizem o que não foi verificado.

### Ícone
`.claude-plugin/icon.png`, 512×512, sem metadados: um portão com a marca de aprovado passando. A validação do diretório de plugins deixou de acusar a falta dele.

![Ícone proposto para o plugin](01-icone.png)

### Decisão registrada
Decisão 0006 (`docs/decisions/0006-publicacao.md`): publicar fica **pendente até o comparativo da #22**; não traduzir agora; licença continua fechada; se publicar, repositório novo sem o histórico, sem reescrever este. O guia de PR foi ajustado, porque ainda dizia que a falta de ícone era aceita.

### Instalação em configuração isolada (Windows, Claude Code 2.1.330)
| Cenário | Resultado |
|---|---|
| git com acesso ao GitHub por SSH | adiciona o marketplace, instala e lista (0.8.0 da `main`) |
| só `gh`, com `gh auth setup-git`, sem SSH | SSH falha, HTTPS passa; instala e fica `enabled` |
| sem credencial nenhuma | falha com `Fetching the marketplace from GitHub failed on both attempts` |
| cópia da `develop` por pasta local | instala, com skills, agentes e hooks |

### Primeira tarefa do README, executada
Rodada com `claude -p`, Sonnet 5.5, Windows, em pasta vazia:
- com o pedido do README: plano e "crio e implemento?" → código, 12 testes e revisão sem achado → parada na evidência → commit na branch da tarefa; a branch principal ficou só com o commit inicial, sem remoto;
- conferido à parte: os 12 testes passam, um CSV válido soma 0.3 e um valor vazio para com `erro: linha 3: valor vazio`;
- consumo: 60 tokens de entrada, 65 314 de escrita de cache, 1 418 468 de leitura de cache e 27 337 de saída; cerca de 226 s e US$ 0,66 a preço de API;
- com um pedido mais curto, ele fez 3 perguntas antes do rascunho (US$ 0,085). As duas execuções somam US$ 0,745.

### Revisão do histórico
Cobriu 30 branches e 29 refs de PR (151 commits, 468 blobs), 68 issues e PRs, 24 comentários, 94 edições e 61 execuções do CI, por expressões regulares próprias, sem ferramenta dedicada.
- Nenhuma chave, token, chave privada, senha real, CPF, CNPJ ou telefone encontrado.
- Os commits levam o e-mail pessoal de quem os fez.
- Commits anteriores à versão 0.8.0 guardam trechos específicos de um projeto de terceiros; nenhum nome de empresa ou cliente foi achado. A `develop` atual não tem as sobras.
- Identificadores de sessões de medição aparecem em evidências antigas e em logs do CI (risco baixo).

Os lugares exatos foram informados ao dono fora do repositório. Nada foi apagado nem reescrito.

## Desvios
- **Máquina ou conta limpa** (como testar da issue): não feita. No lugar, configuração isolada nesta máquina, que ainda usa o git, o Python e o login dela.
- **Alguém de fora conclui uma tarefa só com o README** (aceite): não provado. A instalação foi testada com a versão da `main`, e o exemplo rodou à parte, com o plugin da `develop` carregado de uma pasta, aprovações de comandos pré-liberadas, sem MCP nem configurações do usuário. Instalar e concluir com o mesmo plugin, e com outra pessoa, fica pendente.
- **Publicação:** a decisão está registrada como pendente, à espera da #22.
- **Licença:** já existia e não mudou.
- **O que o README novo ainda não alcança:** a `main` segue com o README antigo até a liberação.

## O que sustenta isso
Escopo do diff: `README.md`, `docs/conventions/pr_guide.md`, `docs/decisions/0006-publicacao.md` e o ícone; nenhum código.

| Conferência | Resultado |
|---|---|
| `python tools/verifica.py` | ok: gateflow 0.8.0, 12 componentes |
| `claude plugin validate .` | passa, com 1 aviso (`CLAUDE.md` na raiz, já aceito) e a nota de `network.hosts` não declarado; checagem do diretório sem nada a relatar |
| `claude plugin validate --strict` em cópia sem `CLAUDE.md` | passa |
| `python -m unittest discover -s tools/tests` | 304 testes OK, 433 s |
| `ruff check .` | OK na 0.15.4; o CI usa a 0.17.6 |
| Biome 2.6.9 | OK |
| `git diff --check` e links locais | limpos |

Os testes unitários, o ruff, o Biome e o `--strict` rodaram antes dos ajustes da revisão, que mudaram só documentação; `verifica`, `validate`, `diff --check` e links foram repetidos depois.

**Revisão:** uma passada do `gateflow:multi-angle-reviewer` (contrato da issue, convenções, exatidão do README). Nada impeditivo; quatro sugestões, todas aplicadas: o guia de PR desatualizado, o nome da branch principal no exemplo, o comando `claude` nos pré-requisitos e o que o convite entrega, na decisão.

**Não rodado:** `ui-tester` e teste do `ux-check` (nenhuma tela nem código mudou; o preparo do `ux-check` descrito no README foi conferido contra o código, não executado), evals (são de antes de cada versão), macOS e Linux, Python diferente do 3.14.3, conta do GitHub sem acesso.

## Fica para depois (a #23 continua aberta)
- Decidir sobre publicar, com o comparativo da #22.
- Prova com outra pessoa em máquina limpa, de preferência já na versão liberada.
- Se publicar: rever a licença, criar o repositório novo, tratar o e-mail dos commits, declarar `network.hosts` e decidir de novo sobre o inglês.

## Para colar (corpo da PR)

Refs #23

## O que muda
- README: o que é preciso antes de instalar, como instalar e conferir, e uma primeira tarefa do começo ao fim.
- Ícone do plugin em `.claude-plugin/icon.png`.
- Decisão 0006: publicação pendente até a #22, sem tradução agora, licença fechada, repositório novo se publicar. Guia de PR ajustado.

## Como foi testado
- `verifica.py`, `claude plugin validate` (normal e `--strict`), 304 testes, ruff 0.15.4 e Biome 2.6.9.
- Instalação com configuração isolada no Windows, com SSH, só com `gh` e sem credencial.
- A primeira tarefa do README executada até o commit, com o plugin carregado de uma pasta.
- Uma revisão local, sem achado impeditivo; sugestões aplicadas.

## O que ficou de fora
- A decisão final de publicar, que depende da #22.
- Prova em máquina limpa, com outra pessoa, em macOS e Linux.
- Instalar e concluir uma tarefa com o mesmo plugin, de ponta a ponta.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência
