# gateflow
Plugin do Claude Code que conduz uma tarefa até a entrega. Este repositório é o plugin e também o marketplace que o distribui.

## Comandos
- conferir: `python tools/verifica.py` (na liberação, com `--base origin/main`)
- validar o manifesto: `claude plugin validate .`
- testar o ux-check: em `tools/ux-check`, `npm ci`, `npx playwright install chromium` e `node teste-check.mjs`

## Regras que não se deduzem do código
- Tarefa sai da `develop` e volta para ela, sem subir a versão.
- `version` em `.claude-plugin/plugin.json` sobe só na liberação (`develop` para `main`). Sem versão nova a mudança não chega à instalação. A versão não vai no `marketplace.json`.
- A branch padrão continua sendo a `main`: é dela que o plugin é instalado.
- Correção de processo vai neste repositório, nunca na cópia instalada.
- Nada de segredo, dado pessoal ou nome de empresa ou cliente no repositório.
- Regra de fluxo nova entra curta, de preferência fundida a uma que já exista, e sem agente novo.
- `description` de agente até 550 caracteres: muito longa, o Claude Code descarta o agente sem aviso.

## Onde ler mais
- `docs/conventions/pr_guide.md`: ao abrir branch, PR ou versão.
- `docs/decisions/`: antes de mudar como o plugin é distribuído.
- `references/rules.md`: regras que valem para quem usa o plugin.

# Compact instructions
Ao resumir a conversa, mantenha: a tarefa (número e objetivo), o caminho do plano, a branch, o estado do título da sessão, a parada pendente, as decisões do dev, o que já foi verificado e o que falta.
