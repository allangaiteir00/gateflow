# Reduzir o contexto inicial

Instruções, ferramentas, skills, agentes, conectores e memória entram na conversa antes de qualquer trabalho e são relidos a cada pedido. Quem desliga é o dev.

1. **Meça antes.** Abra uma sessão nova no projeto, mande `/gateflow:assess-project` e guarde o número.
2. **Veja o que ocupa.** App desktop: `/context`. Terminal: `/context all`, que lista item por item.
3. **Ache o que está parado.** `/skill-doctor` mostra o custo e o uso das skills e os plugins sem uso recente; não cobre as skills nativas nem as corporativas. Pede Claude Code 2.1.252 ou mais novo. A documentação não o cita no app desktop: se o app não o reconhecer, rode no terminal.
4. **Desligue o que não usa.** Tudo se religa pelo mesmo caminho.

| O quê | App desktop | Terminal |
|---|---|---|
| conector | **Customize** na barra lateral > **Connectors**; se ela mostrar **Plugins**, **Plugins** > **Your plugins** | `/mcp` |
| servidor MCP posto em arquivo | tire-o de onde foi adicionado (`~/.claude.json`, `.mcp.json` ou `claude_desktop_config.json`) | `/mcp` desliga sem apagar |
| plugin | **Customize** ou **Plugins** na barra lateral | `/plugin`, ou `claude plugin disable <nome>` |
| skill | **Customize** ou **Plugins** na barra lateral | `/skills`: espaço muda a visibilidade, Esc salva. Skill de plugin sai com o plugin |
| agente seu | tire o arquivo de `.claude/agents/` ou `~/.claude/agents/` | o mesmo |
| instruções e memória | encurte o `CLAUDE.md` e apague memória vencida | o mesmo; `/memory` abre os arquivos |

5. **Meça de novo** em outra sessão nova, no mesmo lugar (app ou terminal), no mesmo projeto e com a mesma primeira mensagem. A tabela mostra as duas. App e terminal carregam coisas diferentes: não compare um com o outro.

Documentação: [comandos](https://code.claude.com/docs/en/commands), [app desktop](https://code.claude.com/docs/en/desktop), [skills](https://code.claude.com/docs/en/skills), [MCP](https://code.claude.com/docs/en/mcp).
