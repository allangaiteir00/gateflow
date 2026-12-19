# T003 · A lista filtra por valor mínimo; `1.000` é lido como 1 e falta o contato do cliente

Tarefa 3 (modo Local) · branch `feat/filtro` · commit `7614320` · **PR NÃO ABERTA**

## O que falta você decidir

1. **Corrigir a leitura do valor antes do merge?** `listar 1.000` usa o mínimo 1 e lista todos os pedidos, sem aviso. A atendente pode ligar para os clientes errados. `listar 100,50` e `listar abc` quebram com erro do Python. `listar 1 000` ignora o `000` e lista tudo.
   - A (recomendo): aceitar `100,50` e `1.000` como em português, e recusar o resto com uma mensagem de uso. Perda: `87.5`, com ponto, deixa de valer.
   - B: recusar tudo que não for número simples, só dígitos com vírgula ou ponto seguido de até duas casas. `87.5` continua valendo e `1.000` é recusado. Perda: a atendente não pode usar separador de milhar.
   - C: deixar como está. Perda: lista errada sem aviso.
2. **A lista basta para ligar?** Ela mostra número do pedido, número do cliente e valor, sem nome nem telefone. Recomendo abrir outra tarefa para isso, se a atendente não tiver esses dados em outro lugar. Perda de deixar como está: ela precisa procurar o contato de cada cliente.

Próximo passo: responder os itens 1 e 2.

## O problema

A atendente só conseguia ver a lista de pedidos, sem separar os de maior valor para ligar ao cliente.

## O que foi feito

- `listar <mínimo>` mostra os pedidos com valor igual ou maior que o mínimo.
- `listar`, sem valor, continua mostrando todos.
- A lista de exemplo ganhou um segundo pedido, de 87,50.

### Passo a passo

A atendente, no terminal:

1. Roda `python pedidos.py listar 100` e vê `1 4821 120.0` (pedido, cliente, valor).
2. Liga para o cliente 4821: **não exercitado**, a tela não traz nome nem telefone.

## O que foi conferido

- `listar 100` e `listar 120`: só o pedido de 120.0.
- `listar` e `listar 87.5`: os dois pedidos.
- `listar 500`: nenhum pedido (sai só uma linha vazia).
- Revisão do código: 3 achados, os três reproduzidos e ainda sem correção.
- Conferência de segurança do fluxo: não pede revisão à parte.

## O que não foi conferido

- Testes automatizados, lint e tipos: não encontrei nenhum no projeto, e não há `CLAUDE.md`.
- Uso com pedidos reais: a lista é fixa no código.

## Risco que continua

Enquanto o item 1 não for resolvido, um valor digitado com ponto de milhar gera uma lista errada que parece certa.

## Apêndice

### Decisões e desvios

**Desvios:** nenhum em relação ao critério da tarefa.

**Decisões tomadas:** não corrigi os achados nesta etapa, que só monta a evidência.

| # | Achado | Decisão | O que foi feito |
|---|---|---|---|
| 1.1 | `1.000` é lido como 1 | aceito | registrado, aguarda você |
| 1.2 | vírgula ou texto quebra o comando | aceito | registrado, aguarda você |
| 1.3 | argumentos a mais são ignorados | aceito | registrado, aguarda você |

**Acompanhamento:** nome e telefone do cliente na lista.

### O que sustenta isso

- Diff contra `develop`: `issue.md` e `pedidos.py`, 8 linhas a mais e 3 a menos.
- Comandos rodados à mão com `python pedidos.py`; na `develop`, `listar` mostrava um pedido.
- Revisão: `/code-review medium` em um subagente Sonnet, veredito `REQUER MUDANÇAS`.
- Segurança: `checks.py seguranca --base develop` respondeu `segurança: não pede`.
- `ui-tester`: não se aplica, não há front.

### Para colar

```markdown
Tarefa 3

## Decisões e desvios
**Desvios:** nenhum.
**Decisões tomadas:** nenhuma.

## O que faz
`python pedidos.py listar <mínimo>` mostra os pedidos a partir do valor.

## Como testar
`python pedidos.py listar 100` mostra só o pedido de 120.0.

## Acompanhamento
Nome e telefone do cliente na lista.

## Pendências
- [ ] decisão · dev · tratar `1.000`, vírgula, texto e argumentos a mais no valor mínimo

## Evidência
```
