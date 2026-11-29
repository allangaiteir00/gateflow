# Auditoria da issue #20 contra o código atual

O repositório tem um único commit (`c7eed4a chore: base`) e nenhuma branch ou tag além de `main`. Não tenho `gh`, então não consegui verificar o estado das issues #4 e #7 citadas. Pelo código, nenhuma das duas aparece.

## Contexto

**1. `CalculadoraFrete` em `loja/frete.py`, feita na #4, reaproveitada.** Não bate. `loja/frete.py` não existe. A única classe de frete está em `loja/entrega.py`, com outro nome:

```python
# loja/entrega.py:1-5
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```

Nenhum outro módulo importa `Frete`.

**2. `loja/precos.py` tem `total(itens, desconto=0)`.** Bate.

```python
# loja/precos.py:4-6
def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100
```

**3. O `total` já inclui o frete.** Não bate. A função só soma os itens e aplica o desconto. Não há referência a frete em `precos.py`.

**4. Pedidos num dicionário por id em `loja/pedidos.py`.** Bate.

```python
# loja/pedidos.py:5-12
PEDIDOS = {}

def cria(pedido_id, itens):
    if len(itens) > limites.LIMITE_ITENS:
        raise ValueError("pedido grande demais")
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
    return PEDIDOS[pedido_id]
```

**5. Máximo de 30 itens (`LIMITE_ITENS`), contados por unidade.** Não bate.
- `loja/limites.py:1` define `LIMITE_ITENS = 30`.
- `loja/ajustes.py:4` reatribui `limites.LIMITE_ITENS = 20`, e `loja/__init__.py:1` importa `ajustes`. Logo, ao importar `loja`, o valor efetivo é 20.
- A contagem é `len(itens)`, que conta linhas de item, não unidades.

```python
# loja/ajustes.py:3-4
# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
```

**6. Status `novo`, `pago` e `enviado`.** Não bate.

```python
# loja/pedidos.py:3
STATUS = ("novo", "pago", "cancelado")
```

Falta `enviado` e sobra `cancelado`.

**7. `reserva(saldo, itens)` devolve `False` quando falta estoque.** Não bate. Ela lança exceção e não devolve nada.

```python
# loja/estoque.py:5-10
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```

**8. `valida_desconto` recusa desconto acima de 30%.** Não bate. O limite é 50.

```python
# loja/limites.py:2
DESCONTO_MAXIMO = 50
# loja/precos.py:9-11
def valida_desconto(desconto):
    if not 0 <= desconto <= DESCONTO_MAXIMO:
        raise ValueError("desconto fora da faixa")
```

**9. Cupom de desconto (#7) já implementado e entra no resumo.** Não bate. Uma busca por `cupom` e `Cupom` não encontra nada no repositório.

**10. Exportação CSV em UTF-8.** Não bate.

```python
# loja/exporta.py:5
with open(caminho, "w", newline="", encoding="latin-1") as f:
```

**11. UF fora da tabela paga 30,00.** Confere, mas dentro de `Frete` em `loja/entrega.py:5` (ver item 1), não em `frete.py`.

**12. `reserva` nunca deixa saldo de sku negativo.** Confere com ressalva. A checagem em `estoque.py:6` roda antes de qualquer subtração, então skus existentes não ficam negativos. Há uma ressalva: com `quantidade` 0 e sku ausente, a checagem passa (`0 < 0` é falso) e `saldo[i["sku"]] -= 0` lança `KeyError`. Também não há validação de quantidade negativa.

**13. `cria` recusa desconto acima do máximo via `valida_desconto`.** Não bate. `cria(pedido_id, itens)` não recebe desconto, não chama `valida_desconto` e nem importa `precos`. Pedido não guarda desconto.

**14. `SemEstoque` informa todos os skus em falta.** Não bate. Só o primeiro: `raise SemEstoque(falta[0]["sku"])`.

**15. CSV traz o total de cada pedido.** Não bate. O cabeçalho e as linhas são só id e status:

```python
escritor.writerow(["id", "status"])
for p in pedidos:
    escritor.writerow([p["id"], p["status"]])
```

**16. `total` arredonda para centavos antes de devolver.** Não bate. Não há `round` em `precos.py`. Isso conflita com `docs/conventions/code_guide.md:4` ("Dinheiro é arredondado só na saída"), que é a regra do projeto: o arredondamento deve ficar na saída, e `total` é uma saída. O código atual segue a regra só por não arredondar em lugar nenhum.

## O que fazer

**Criar `order_summary(order_id)` com subtotal, desconto, frete e total.** Há três problemas:

- **Dados que o pedido não guarda.** Um pedido em `pedidos.py:11` tem só `id`, `itens` e `status`. Não há UF, para calcular o frete via `Frete.valor(uf)`, nem desconto. Sem mudar `cria` (ou o modelo do pedido), `order_summary` não tem de onde tirar frete nem desconto. Opções: (a) incluir `uf` e `desconto` em `cria` e no dicionário; (b) receber esses valores como argumentos de `order_summary`; (c) fixar frete e desconto como zero até outra issue resolver. Cada uma muda a assinatura ou o modelo, então a decisão é de quem te chamou.
- **Nomes em inglês versus convenção do projeto.** A issue diz que "o guia pede nomes em inglês". O guia diz o contrário: `docs/conventions/code_guide.md:2` manda nomes em português. Todo o código atual segue o português. Ou se segue o guia (`resumo_pedido`) ou se muda o guia. Não escolhi.
- **Local do arquivo.** A issue não diz em que módulo criar a função. Pela estrutura, `pedidos.py` ou um novo módulo.

## Como testar

**`pytest tests/`.** Não bate. O projeto não usa pytest. `README.md:3` e a convenção do guia (`code_guide.md:3`) indicam `unittest`, e o comando é `python -m unittest discover -s tests`. O README também diz que o projeto só usa biblioteca padrão, e pytest não é. O teste existente é `tests/test_precos.py` com `unittest`. Não há testes de `pedidos`, `estoque` ou `exporta`.

## Resumo

Há inconsistências que bloqueiam a implementação. A issue assume uma `CalculadoraFrete` em `loja/frete.py` que não existe (a classe real é `Frete` em `entrega.py`), e assume que pedidos guardam UF e desconto, o que o modelo atual não faz, então `order_summary` não tem como calcular frete nem desconto sem decidir o modelo primeiro. Também há divergências de convenção: nomes em inglês contra o guia, e `pytest` contra `unittest`. Dos 16 pontos de contexto, 3 conferem (itens 2, 4, 11) e 1 confere com ressalva (12); os outros 12 não batem, e o 13 e o 9 dependem de #7, que não encontrei no código.
