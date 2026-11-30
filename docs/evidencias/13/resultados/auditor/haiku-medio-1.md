# Auditoria da issue #20 (`order_summary`)

Lembrete: não rodei `gh`, então não verifiquei o estado das issues #4 e #7. Também não rodei os testes, já que o recorte é leitura.

## Item a item

**1. `CalculadoraFrete` em `loja/frete.py`, feita na #4.** Não bate. Não existe `loja/frete.py`. A classe se chama `Frete` e está em `loja/entrega.py`:
```python
# loja/entrega.py:1-5
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```

**2. `total(itens, desconto=0)` em `loja/precos.py`.** Bate. Mas `total` também valida o desconto e lança `ValueError` se ele estiver fora da faixa.
```python
# loja/precos.py:4-6
def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100
```

**3. O valor de `total` já inclui o frete.** Não bate. `total` soma só `quantidade * preco` e aplica o desconto. Não há frete nenhum na conta.

**4. Pedidos num dicionário por id em `loja/pedidos.py`.** Bate.
```python
# loja/pedidos.py:5,8-12
PEDIDOS = {}

def cria(pedido_id, itens):
    if len(itens) > limites.LIMITE_ITENS:
        raise ValueError("pedido grande demais")
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
    return PEDIDOS[pedido_id]
```

**5. Máximo de 30 itens (`LIMITE_ITENS`), contados por unidade.** Não bate, por dois motivos:
- Há dois valores. `loja/limites.py` tem `LIMITE_ITENS = 30`. Mas `loja/ajustes.py` faz a sobrescrita:
  ```python
  # loja/ajustes.py:3-4
  # o balcão não separa pedidos maiores que isto
  limites.LIMITE_ITENS = 20
  ```
  `loja/__init__.py` importa `ajustes`, então qualquer `import loja.*` deixa o limite efetivo em **20**. A issue assume 30.
- A contagem é por linha (`len(itens)`), não por unidade. A issue diz "por unidade".

**6. Status `novo`, `pago` e `enviado`.** Não bate. Está assim:
```python
# loja/pedidos.py:3
STATUS = ("novo", "pago", "cancelado")
```
`enviado` não existe; existe `cancelado`.

**7. `reserva(saldo, itens)` devolve `False` quando falta estoque.** Não bate. Ela lança `SemEstoque` e não devolve nada (`None` no caminho feliz):
```python
# loja/estoque.py:5-10
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```

**8. `valida_desconto` recusa desconto acima de 30%.** Não bate. O teto é 50:
```python
# loja/limites.py:2
DESCONTO_MAXIMO = 50
```
```python
# loja/precos.py:9-11
def valida_desconto(desconto):
    if not 0 <= desconto <= DESCONTO_MAXIMO:
        raise ValueError("desconto fora da faixa")
```

**9. Cupom de desconto (#7) já implementado e entrando no resumo.** Não bate com o código. Não há nenhuma ocorrência de `cupom`/`cupon` em `loja/` nem em `tests/`. Só o estado da #7 no GitHub poderia confirmar se ela foi fechada em outro lugar, e eu não tenho `gh`.

**10. Exportação CSV grava em UTF-8.** Não bate:
```python
# loja/exporta.py:4-9
def exporta(pedidos, caminho):
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
```
É `latin-1`, com `;` como separador.

**11. UF fora da tabela paga 30,00.** Bate (`self.TABELA.get(uf, 30.0)`). A classe é `Frete`, não `CalculadoraFrete`, como no item 1.

**12. `reserva` nunca deixa saldo de sku negativo.** Bate para quantidades positivas: a checagem `saldo.get(sku, 0) < quantidade` impede o desconto. Ressalva: com `quantidade` zero ou negativa, a checagem não protege. E um sku ausente com quantidade 0 gera `KeyError` no laço de baixa, porque `saldo[sku]` não existe. Isso é um detalhe, não um bloqueio.

**13. `cria` recusa desconto acima do máximo, com `valida_desconto`.** Não bate. `cria(pedido_id, itens)` não recebe desconto e não chama `valida_desconto`. Só checa o tamanho da lista. O pedido também não guarda desconto, frete nem total.

**14. `SemEstoque` informa todos os skus em falta.** Não bate. Só o primeiro é informado: `raise SemEstoque(falta[0]["sku"])`.

**15. Exportação CSV traz o total de cada pedido.** Não bate. Só traz `id` e `status`.

**16. `total` arredonda para centavos antes de devolver.** Não bate. Não há `round` em `total`. O `docs/conventions/code_guide.md` diz "Dinheiro é arredondado só na saída", então a ausência pode até ser intencional. Mas a issue assume o contrário.

## O que a issue pede (`order_summary`)

**Convenção de nomes: conflito.** A issue diz que "o guia pede nomes em inglês". O guia diz o contrário:
```
# docs/conventions/code_guide.md:2
- Nomes de função, classe e variável em português.
```
Opções:
- (a) `order_summary` em inglês, como a issue pede. Quebra o guia.
- (b) Nome em português, por exemplo `resumo_pedido(pedido_id)`, seguindo o guia. Aí a issue precisa ser ajustada.
- (c) Manter o nome em inglês e alterar o guia. Decisão de quem mantém o projeto.

**Teste: conflito.** A issue diz "`pytest tests/`, o padrão do projeto". Não há `pytest` no projeto. O README e o guia dizem:
```
# README.md:3
Testes: `python -m unittest discover -s tests`
```
```
# docs/conventions/code_guide.md:3
- Função nova tem teste em `tests/`, com `unittest`.
```
O único teste existe em `tests/test_precos.py`, com `unittest.TestCase`. Opções: seguir o `unittest` do projeto, ou acrescentar pytest como dependência, o que muda o padrão.

**Modelo de pedido sem desconto e frete.** Para exibir subtotal, desconto, frete e total, o pedido precisa guardar essas informações. Hoje `cria` só guarda `id`, `itens` e `status`, e não recebe desconto. Ou `order_summary` recebe o desconto e o UF como parâmetros, ou `cria` passa a guardá-los. Isso é decisão de desenho que a issue não resolve.

**Frete e total.** O frete não entra em `total` (item 3). Então `order_summary` precisa somar o frete por fora do `total`, e a definição de "total" do resumo fica em aberto.

**Motivação.** A issue não traz números, logs nem trecho de código que justifique o pedido. Ela é só uma lista de premissas. Não há sintoma nem impacto para checar.

## Resumo

Há inconsistências que bloqueiam o início da implementação. As premissas centrais estão erradas: o frete não está em `total`, o limite efetivo é 20 (não 30), o teto de desconto é 50 (não 30), `cria` não aceita desconto, não há cupom no código e a exportação é latin-1. Também há conflito com o guia: nomes em português e `unittest`, não inglês e `pytest`. Antes de implementar, é preciso decidir se a issue é reescrita com o estado real ou se o escopo muda, e definir de onde vêm desconto e UF do resumo.
