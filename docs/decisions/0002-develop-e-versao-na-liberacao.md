# 0002. Branch develop e versão na liberação
Status: aceita · 2026-11-29

## Contexto
Várias tarefas passam a ser feitas em paralelo. Com versão nova em cada PR, as PRs disputam a mesma linha do `plugin.json`. Com a atualização automática ligada, cada versão na `main` chega às instalações, inclusive no meio de um projeto que está sendo medido.

## Decisão
- As tarefas entram na `develop`, sem subir a versão.
- A versão sobe só na liberação, na PR da `develop` para a `main`.
- A `main` continua sendo a branch padrão e a origem do marketplace.
- O CI cobra a versão só nas PRs contra a `main`.

## Alternativas descartadas
- Versão em cada PR direto na `main`: conflito entre PRs paralelas e instalação mudando a cada merge.
- `develop` como branch padrão: a instalação passaria a vir de trabalho não liberado.

## Consequências
- A instalação só muda quando há liberação.
- Uma instalação nova entre duas liberações recebe a `main`, que é a versão liberada.
- Issue não fecha no merge para a `develop`; fecha na PR de liberação.
- Medir uma mudança antes de liberar pede rodar o plugin a partir do repositório.
