# Testes e lint

## Comandos
Na raiz do repositório:

```
python -m unittest discover -s tools/tests
ruff check .
npx --yes @biomejs/biome@2.6.9 lint --error-on-warnings
```

O ruff se instala com `pip install ruff==0.17.6`. O CI valida o manifesto com o Claude Code 2.1.330 (`claude plugin validate`, [decisão 0003](../decisions/0003-licenca-e-avisos-da-validacao.md)). As versões que valem são as de `.github/workflows/ci.yml`; ao mudar lá, mude aqui.

O `ux-check` tem teste próprio: em `tools/ux-check`, `npm ci`, `npx playwright install chromium` e `node teste-check.mjs`.

## Onde fica o teste
Um arquivo por ferramenta, `tools/tests/test_<ferramenta>.py`, só com `unittest` da biblioteca padrão.

Por quê: o CI descobre o arquivo sozinho e não há dependência para instalar.

## Rodar a ferramenta pela entrada
Chame a ferramenta com os argumentos da linha de comando e confira o código de saída e o texto impresso. A base é `tools/tests/apoio.py`.

Bom:

```python
self.gh["issue view"] = {"state": "CLOSED", "title": "Tela", "assignees": []}
r = self.roda("checks.py", "task", "7", cwd=self.projeto)
self.assertEqual(r.codigo, 1, r.saida)
self.assertIn("BLOQUEIO: a issue não está aberta", r.saida)
```

Evite: importar a função solta, que deixa de fora o argumento e o código de saída que o fluxo lê.

## Simular só o GitHub
O git é o de verdade, em pasta temporária (`repo`, `escreve`, `commita`). O `gh` responde pelo `self.gh`; sem resposta, falha. O teste não usa rede, `HOME` nem configuração de git da máquina.

Por quê: um `gh` falso no `PATH` não funciona no Windows, e git simulado não prova a regra.

## Cobrir a regra que bloqueia
Regra nova tem o caso que bloqueia e o caso que libera. Quebre a regra na ferramenta e veja o teste falhar. Teste não fixa comportamento errado: o defeito se corrige junto com o teste.

## Versão do Python
O CI usa a 3.11. Não use no teste nem na ferramenta o que só existe em versão mais nova.

## Lint
Procura erro, não estilo (`ruff.toml` e `biome.json`). Exceção nova entra por arquivo, com o motivo em comentário.

Verificado por: o CI, em toda PR.
