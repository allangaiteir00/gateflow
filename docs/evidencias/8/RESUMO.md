# Evidência da issue #8: validação do plugin no CI e publicação de versão

Branch `chore/8-validacao-e-versao`, contra a `develop` · commits `0c21832`, `01d77a2`, `68a8f2e` e a junção com a `develop` (`5cf5e05`) · quando este resumo foi escrito, a **PR não estava aberta**.

## O que falta você decidir
1. **PR descartável para provar o "Como testar".** Uma branch `chore/teste-manifesto-invalido` com um campo desconhecido no `plugin.json`, em PR rascunho contra a `develop`: confiro o CI vermelho no passo novo, fecho sem merge e apago a branch remota. Precisa do seu sim.
2. **Texto da licença.** Confira o `LICENSE` e a grafia do titular, "Alan Gaiteiro", copiada do `plugin.json`.

## O que foi feito
**CI.** Um passo instala o Claude Code 2.1.330, do registro público do npm, e roda `claude plugin validate --strict`. A validação não pede login nem chave. Ela pega o que o `verifica.py` deixa passar: um campo desconhecido no `plugin.json` derruba o passo.

**Liberação.** Um job novo, `liberar`, roda só no push da `main`, depois do `verificar`. Se a versão ainda não tem release, cria a tag `gateflow--vX.Y.Z` (com `claude plugin tag`) e o release, com a nota tirada do `CHANGELOG.md`. Só esse job tem permissão de escrita no repositório. Ele não cria nada quando falta a seção da versão, ou quando o plugin mudou sem versão nova. Rodar de novo depois de uma falha completa o que faltou.

**Registro de mudanças.** `CHANGELOG.md` com 0.6.0 a 0.8.0, escrito a partir do histórico. A seção de cada versão nova é escrita na branch da versão, para PRs paralelas não disputarem o arquivo. Na PR para a `main`, o `verifica.py` passa a cobrar a seção junto com a versão. `verifica.py --nota` imprime a seção.

**Licença.** Todos os direitos reservados: `LICENSE`, `license: LicenseRef-Proprietary` no `plugin.json` e a [decisão 0003](../../decisions/0003-licenca-e-avisos-da-validacao.md), que também registra os avisos aceitos.

**Documentos.** Guia de PR (liberação e manifesto), modelo de PR, README, guia de testes e arquitetura.

## Desvios e o que fica
- **O `--strict` roda sobre o repositório sem o `CLAUDE.md`.** O aviso sobre esse arquivo foi aceito, por escrito. Rodado direto na pasta, `claude plugin validate . --strict` continua falhando por ele.
- **Falta de ícone aceita** até a decisão de publicar. Ela é um aviso da checagem do diretório de plugins, que não muda o resultado do `--strict`: avisos dessa checagem só aparecem no log.
- **Tag e nota automáticas.** A issue sugeria o `claude plugin tag`; ele é usado, dentro do CI.
- **Arquivos além da lista combinada:** `tools/verifica.py` e o teste, a decisão 0003, o modelo de PR, README, guia de testes e arquitetura. Nenhum deles mudou na `develop` desde que a branch saiu, e não há PR aberta.
- **CI vermelho não impede o merge.** A API do GitHub respondeu que proteção de branch não está disponível neste repositório privado sem plano pago ou repositório público.
- **Caso mantido:** se algo chegar à `main` sem versão nova e sem mudar o plugin (só documentos, por exemplo) antes da primeira liberação com este job, ele criará a tag e o release da 0.8.0. O processo atual não prevê esse caminho.
- **Só na próxima liberação:** o critério "a próxima versão sai com tag e nota". Nenhuma tag, release ou versão foi criada agora.
- **Fora do escopo:** publicar o plugin, criar ícone e marcar versões antigas.

## O que sustenta isso
- **Testes Python:** `python -m unittest discover -s tools/tests`, 171 testes, OK, 114 s, em `68a8f2e`. A junção com a `develop` não trouxe mudança nas ferramentas Python.
- **A regra nova quebrada de propósito:** sem a cobrança da seção, o `test_verifica.py` falhou em 4 casos; aceitando `1.0.10` como `1.0.1`, falhou em 1. Restaurada em seguida.
- **Depois da junção:** `verifica.py` ok; `ruff check .` ok com o ruff 0.15.4 desta máquina (o CI usa o 0.17.6).
- **Passos novos do CI ensaiados aqui**, com o texto tirado do `ci.yml`, o CLI 2.1.330 sem credencial, um `gh` falso e um remoto local:

| Caso | Resultado |
|---|---|
| validação, como está | passa |
| campo desconhecido no `plugin.json` | falha (o `verifica.py` passa) |
| JSON inválido no `plugin.json` | falha |
| liberação com o plugin mudado e sem versão nova | falha, sem tag |
| versão nova | cria tag e release com a nota |
| rodar de novo | não faz nada |
| tag criada e release faltando | cria só o release |
| conserto só no CI depois de uma liberação que falhou | cria tag e release |
| versão nova sem seção no registro | falha, sem tag |

- **Revisão local** (sem revisão por IA no CI), com o `multi-angle-reviewer`: uma chamada linha a linha e uma de referências cruzadas com convenções, cerca de 152 mil tokens somadas. As duas deram OK, com 4 sugestões, todas aplicadas em `68a8f2e`: a guarda contra release sem versão nova, e três textos (arquitetura, guia de PR e modelo de PR). O contrato da issue foi conferido por mim. As revisões viram os dois primeiros commits; a correção foi conferida pelo ensaio.
- **Não rodou:** o CI no Linux (a PR vai rodar); o `gh release create` de verdade e a permissão de escrita (só na próxima liberação); o lint de JavaScript e o teste do `ux-check`, porque nenhum JavaScript mudou; os evals, que são da liberação; o `ui-tester`, porque não há front.

## Para colar (apêndice)

Título: `chore: valida o plugin no CI e publica tag e nota na liberação (#8)`

```markdown
Closes #8

## O que muda
- O CI instala o Claude Code 2.1.330 (npm, sem credencial) e roda `claude plugin validate --strict` sobre o repositório sem o `CLAUDE.md`.
- Job `liberar`: no push da `main` com versão nova, cria a tag `gateflow--vX.Y.Z` e o release com a seção do `CHANGELOG.md`. Só ele tem `contents: write`.
- `CHANGELOG.md` (0.6.0 a 0.8.0); `verifica.py --base` cobra a seção da versão nova e `--nota` a imprime.
- Licença fechada (`LICENSE`, `plugin.json`) e avisos aceitos registrados na decisão 0003.

## Como foi testado
- 171 testes Python; a regra nova quebrada de propósito derruba os testes.
- Passos novos do CI ensaiados no Windows com `gh` falso e remoto local, incluindo manifesto inválido e falha parcial da liberação.
- Revisão local sem pendência.

## O que ficou de fora
- "A próxima versão sai com tag e nota" só se cumpre na próxima liberação; nenhuma tag, release ou versão foi criada.
- `gh release create` e a permissão de escrita não foram exercitados.
- Publicar o plugin e criar ícone.
- CI vermelho não impede o merge: o repositório não tem proteção de branch.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
