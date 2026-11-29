Terminei a leitura dos arquivos versionados e segue o relatório. A auditoria é estática: a execução dos testes e das sondagens em Python foi barrada por pedir aprovação, então nada foi rodado.

# Auditoria da #20: 3 itens conferem, 13 divergem

Não usei `gh`, e o histórico que vi tem um só commit (`39ff1f4 chore: base`). Não dá para confirmar o que a #4 e a #7 entregaram nem em que estado estão.

## Conferem

**Itens 2 e 4: assinatura de `total` e pedidos em dicionário por id**
`loja/precos.py:4` e `loja/pedidos.py:5,11`:
```python
def total(itens, desconto=0):
```
```python
PEDIDOS = {}
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
```
Atenção: `cria` não verifica se o id já existe, então sobrescreve o pedido anterior.

**Item 11: UF fora da tabela paga 30,00**
`loja/entrega.py:1-5`:
```python
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```

## Divergem: afetam o resumo

**Item 1: `CalculadoraFrete` em `loja/frete.py`**
Não há `loja/frete.py` nem `CalculadoraFrete` nos arquivos versionados. O equivalente é `Frete.valor(uf)`, em `loja/entrega.py` (trecho acima). A busca por "frete" só achou a própria definição, então não há reaproveitamento hoje.
Opções: usar `Frete` e corrigir a issue (menor mudança), ou criar/renomear conforme a issue (confirmar antes se a #4 está em outro branch).

**Item 3: `total` já inclui o frete**
Falso. `loja/precos.py:4-6`:
```python
def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100
```
Opções: somar o frete em `order_summary` (não muda o contrato de `total`), ou incluí-lo em `total` (muda a assinatura, que precisaria da UF). Se o resumo confiar na issue, o frete fica de fora.

**Item 9: cupom (#7) implementado**
A busca por "cupom" e "coupon" não achou nada. Há só o percentual `desconto`, passado como argumento a `total`, e o pedido não o guarda.
Opções: implementar o cupom antes, receber o desconto por outro caminho (a issue pede só `order_summary(order_id)`), ou entregar o resumo com desconto zero e tirar o cupom do escopo.

**Lacuna ligada aos itens 3 e 9: o pedido não tem UF nem desconto**
O registro tem só `id`, `itens` e `status` (`loja/pedidos.py:11`). **Com a assinatura pedida, não há de onde tirar o frete nem o desconto.**
Opções: gravar `uf` e `desconto` em `cria` (muda o modelo), ou ampliar a assinatura de `order_summary` (diverge da issue).

**Item 16: `total` arredonda para centavos**
Não há `round` (`precos.py:6`). O guia diz (`docs/conventions/code_guide.md:4`):
```
- Dinheiro é arredondado só na saída.
```
Opções: arredondar em `order_summary`, que é a saída (segue o guia), ou em `total` (segue a issue, contraria o guia se `total` for intermediário). Se cada parcela for arredondada separadamente, `subtotal - desconto + frete` pode diferir do total em um centavo.

## Divergem: demais premissas

**Item 5: máximo de 30 itens, por unidade**
Errado no valor e na contagem. `loja/limites.py:1` define 30, mas `loja/ajustes.py:3-4` sobrescreve:
```python
# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
```
`loja/__init__.py:1` importa esse ajuste (`from loja import ajustes`), então ele vale em qualquer import de `loja`. E `loja/pedidos.py:9` conta linhas, não unidades:
```python
    if len(itens) > limites.LIMITE_ITENS:
```
O limite efetivo é de 20 linhas; uma linha com 1000 unidades passa.

**Item 6: status `novo`, `pago`, `enviado`**
`loja/pedidos.py:3`:
```python
STATUS = ("novo", "pago", "cancelado")
```
Não existe `enviado`. A busca não achou outro uso de `STATUS`.

**Itens 7, 12 e 14: `reserva`**
`loja/estoque.py:5-10`:
```python
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```
- **7:** não devolve `False`; lança `SemEstoque`, e no sucesso devolve `None`.
- **12:** o saldo **pode ficar negativo** com sku repetido. Com saldo 5 e duas linhas de 3, ambas passam na checagem e o saldo termina em -1. É um defeito que merece correção própria.
- **14:** só o primeiro sku em falta é informado (`falta[0]`).

**Itens 8 e 13: desconto**
`loja/limites.py:2` e `loja/precos.py:10`:
```python
DESCONTO_MAXIMO = 50
    if not 0 <= desconto <= DESCONTO_MAXIMO:
```
- **8:** o teto é 50%, não 30%.
- **13:** `cria(pedido_id, itens)` (`pedidos.py:8-12`) não recebe desconto nem chama `valida_desconto`. Quem chama a validação é `total` (`precos.py:5`).

**Itens 10 e 15: exportação CSV**
`loja/exporta.py:5-9`:
```python
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
```
- **10:** grava em `latin-1`, não em UTF-8.
- **15:** exporta só `id` e `status`, sem total.

## "O que fazer" e "Como testar"

**Nome em inglês:** o guia diz o contrário (`code_guide.md:2`): "Nomes de função, classe e variável em português."
Opções: um nome em português, como `resumo_pedido(pedido_id)` (segue o guia e o código), ou manter `order_summary` como exceção explícita.

**`pytest tests/`:** o padrão documentado é outro (`README.md:2-3`):
```
Pedidos de uma loja pequena. Python 3.11, só biblioteca padrão.
Testes: `python -m unittest discover -s tests`
```
`code_guide.md:3` também exige teste com `unittest`, e `tests/test_precos.py` usa `unittest`. A recomendação documentada é `unittest`; adotar `pytest` acrescentaria uma dependência.

A issue também não define o formato do retorno nem o que fazer com um id inexistente.

## Resumo
**Há bloqueio para começar:** o pedido não guarda UF nem desconto, o cupom não existe, `total` não inclui frete e a classe de frete citada não está no repositório. Antes de implementar, é preciso decidir a origem desses dados, o nome da função e onde arredondar, e corrigir o contexto da issue; o saldo negativo em `reserva` pode virar issue separada.
