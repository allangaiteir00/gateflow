# Evidência curta · o resumo novo põe a conclusão no título e tem até 300 palavras no corpo; falta usar numa tarefa real

Tarefa sem issue · branch `docs/evidencia-curta` · commits `0284869` e `19d845e` · Estado: liberada pelo dev em 19/12/2026; PR contra a `develop`

## O que falta você decidir

Nada a decidir: a PR foi liberada.

## O que foi feito

- O modelo em `skills/evidence/SKILL.md` mudou. A ordem agora é: título com a conclusão, o que falta decidir, o que foi
  feito, o que foi conferido e, no fim, o apêndice.
- O corpo tem até 300 palavras, sem contar o que falta decidir. Decisão e achado em aberto nunca se cortam.
- Decisões, números dos testes e texto para colar foram para o apêndice. Nada deixou de ser pedido.
- O `front.md` só mudou uma frase, sobre onde vai o print.
- Exemplo: o [resumo da #149 reescrito](exemplo-149.md).

| Resumo da #149 | Antes | Depois |
|---|---|---|
| Corpo, sem o que falta decidir | 1.198 palavras | 283 palavras |
| Tempo de leitura aproximado | 6 minutos | 1,5 minuto |

## O que foi conferido

- 97 testes da evidência e das checagens: passaram.
- `verifica.py`: ok. `claude plugin validate .`: passou, com o aviso já aceito sobre o `CLAUDE.md`.
- As frases da skill de que os evals dependem continuam lá.
- Revisão local: 3 sugestões, todas corrigidas.
- **Não rodou:** os evals (pagos; rodam na liberação), a suíte inteira (só texto mudou; o CI roda) e uma tarefa real
  com o modelo novo (precisa da versão instalada).
- Desvio do plano: nenhum. Não há script que confira o limite de palavras.

## Apêndice

### Decisões e desvios

**Desvios:** nenhum.

**Decisões tomadas:**
- Limite só como regra na skill. O `checks.py pr` roda depois do "pode abrir", tarde demais para ajudar a leitura.
- A tarefa ficou no plano, sem issue no GitHub nem arquivo em `docs/tasks/`.
- O exemplo reescreve só o corpo da #149; a evidência original não mudou.

| Nº | O que foi achado | Decisão | O que foi feito |
|---|---|---|---|
| 1.1 | no bug, a reprodução e as linhas do teste ficaram sem lugar | aceito | entraram em "O que sustenta isso" |
| 1.2 | a skill e o `front.md` ainda pediam prosa e parágrafo | aceito | trocado por frases curtas e frase ou item |
| 1.3 | no modo Local o título pedia número de issue | aceito | usa `T<nnn>` |

**Acompanhamento:** nada.

### O que sustenta isso

- Diff: 2 arquivos de texto, 30 linhas a mais e 13 a menos.
- `python -m unittest test_evidencia_pr test_checks`, em `tools/tests`: 97 testes, OK, em 113 s (antes das correções da revisão, que só mudaram texto).
- `py -3 -X utf8 tools/verifica.py`: `ok: gateflow 0.15.0, 12 componentes`, depois das correções.
- Frases que `evals/roda.py` remove das skills: 24 conferidas, nenhuma faltando.
- Contagem: `wc -w` sobre o texto antes do apêndice, sem a seção do que falta decidir. A evidência original tem 1.849 palavras no total.
- Lição para `docs/licoes.md`: nenhuma.

### Para colar

```markdown
## Decisões e desvios

### Desvios
Nenhum.

### Decisões tomadas
- O limite de 300 palavras é só regra da skill, sem script: o `checks.py pr` roda depois do "pode abrir".
- Revisão local: 3 sugestões, todas corrigidas (bug no apêndice; frases curtas no lugar de prosa; `T<nnn>` no modo Local).

## O que muda

O `RESUMO.md` da evidência passa a ser lido de relance: título com a conclusão, o que falta decidir, corpo de até 300 palavras e o detalhe num apêndice. No exemplo (resumo da #149), o corpo foi de 1.198 para 283 palavras.

- [ ] Só na liberação (PR para a `main`): `version` do `plugin.json` subiu, com a seção dela no `CHANGELOG.md`

## Como foi testado
97 testes (`test_evidencia_pr`, `test_checks`), `verifica.py` e `claude plugin validate .`. Não rodaram: evals, suíte inteira e uma tarefa real com o modelo novo.

## Acompanhamento
Nada.

## Pendências
- [ ] conferência · agente · no primeiro resumo gerado com a versão nova, contar as palavras do corpo (até 300)

## Evidência

🤖 Generated with [Claude Code](https://claude.com/claude-code)
```
