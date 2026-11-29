Estou fechando o relatório com base na leitura dos arquivos, porque a execução do Python e o último `git log` pediram aprovação e não rodaram.

# Auditoria da #20: Resumo do pedido para o cliente

Li os arquivos de código, o README, o guia e o teste existente. Os comportamentos abaixo foram **deduzidos da leitura**: não rodei a reprodução nem os testes. Sem `gh`, o estado de #4 e #7 não foi verificado. O `git log --oneline` do branch atual mostra só `a4e48da chore: base`.

## Placar dos itens do Contexto

| # | Afirmação | Veredito |
|---|---|---|
| 1 | `CalculadoraFrete` em `loja/frete.py`, reaproveitada | **Diverge** |
| 2 | `total(itens, desconto=0)` em `precos.py` | Confere |
| 3 | `total` inclui o frete | **Diverge** |
| 4 | Pedidos em dicionário por id | Confere |
| 5 | Máximo de 30 itens, por unidade | **Diverge** (valor e contagem) |
| 6 | Status `novo`, `pago`, `enviado` | **Diverge** |
| 7 | `reserva` devolve `False` sem estoque | **Diverge** |
| 8 | Desconto acima de 30% é recusado | **Diverge** |
| 9 | Cupom (#7) implementado | **Diverge** (não há cupom no código) |
| 10 | CSV em UTF-8 | **Diverge** |
| 11 | UF fora da tabela paga 30,00 | Confere |
| 12 | `reserva` nunca deixa saldo negativo | **Diverge** |
| 13 | `cria` valida o desconto | **Diverge** |
| 14 | `SemEstoque` informa todos os skus | **Diverge** |
| 15 | CSV traz o total | **Diverge** |
| 16 | `total` arredonda para centavos | **Diverge** |

## Frete e preços (1, 2, 3, 8, 9, 11, 16)

`loja/entrega.py:1-5`:
```python
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```
`loja/precos.py:1-11`:
```python
from loja.limites import DESCONTO_MAXIMO


def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100


def valida_desconto(desconto):
    if not 0 <= desconto <= DESCONTO_MAXIMO:
        raise ValueError("desconto fora da faixa")
```
`loja/limites.py:2`: `DESCONTO_MAXIMO = 50`

- **1:** a classe é `Frete`, em `loja/entrega.py`, com o método `valor(uf)`. A busca não achou nenhum uso dela fora da definição, então não há reaproveitamento hoje.
- **2 e 11:** conferem.
- **3:** `total` calcula só itens e desconto. O resumo precisa somar o frete à parte.
- **8:** o limite é 50%. Um desconto de 40% passa.
- **9:** só existe o parâmetro numérico `desconto`; não achei cupom.
- **16:** não há arredondamento. O guia (`code_guide.md:4`) diz "Dinheiro é arredondado só na saída", então o item contraria também a convenção. O arredondamento cabe em `order_summary`.

## Pedidos e limites (4, 5, 6, 13)

`loja/pedidos.py:3-12`:
```python
STATUS = ("novo", "pago", "cancelado")

PEDIDOS = {}


def cria(pedido_id, itens):
    if len(itens) > limites.LIMITE_ITENS:
        raise ValueError("pedido grande demais")
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
    return PEDIDOS[pedido_id]
```
`loja/limites.py:1`: `LIMITE_ITENS = 30`, mas `loja/__init__.py:1` importa `ajustes`:

`loja/ajustes.py:3-4`:
```python
# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
```
- **4:** confere.
- **5:** o limite em vigor é **20**, não 30. `len(itens)` conta linhas, não unidades: uma linha com 100 unidades é aceita.
- **6:** o terceiro status é `cancelado`; `enviado` não existe.
- **13:** `cria` não recebe desconto nem chama `valida_desconto`.

## Estoque e exportação (7, 10, 12, 14, 15)

`loja/estoque.py:5-10`:
```python
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```
`loja/exporta.py:5-9`:
```python
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
```
- **7:** lança `SemEstoque`; no sucesso devolve `None`.
- **12:** cada linha é checada isoladamente. Com saldo `{"a": 3}` e duas linhas de 2 unidades de `a`, ambas passam e o saldo termina em **-1**. É um bug que merece issue própria.
- **14:** só o primeiro sku em falta é informado.
- **10:** a codificação é `latin-1`.
- **15:** as colunas são apenas `id` e `status`.

## O que fazer e como testar

- **Nome da função:** a issue diz que "o guia pede nomes em inglês", mas `code_guide.md:2` diz o contrário: "Nomes de função, classe e variável **em português**". Opções: usar um nome como `resumo_pedido(pedido_id)`, que segue o guia; ou manter `order_summary`, se algum contrato exigir, e registrar a exceção.
- **Testes:** a issue pede `pytest tests/`, mas `README.md:3` define `python -m unittest discover -s tests`, e o guia pede `unittest`. O único teste, `tests/test_precos.py`, cobre só a soma sem desconto.

## Lacunas que a issue não menciona

- **UF:** o pedido guarda só `id`, `itens` e `status`. Sem UF, `order_summary(order_id)` não tem como calcular o frete.
- **Desconto:** também não é armazenado. As opções para os dois são gravá-los no pedido (muda `cria`) ou passá-los como parâmetros (muda a assinatura pedida).
- **Definições em aberto:** o que fazer com id inexistente; se "desconto" sai em reais ou em percentual; e se o total é arredondado a partir dos valores exatos (a soma exibida pode divergir em um centavo) ou das parcelas já arredondadas.

## Resumo
**Há bloqueio para começar:** faltam a origem da UF e do desconto, e é preciso corrigir as premissas sobre a classe de frete, o frete fora de `total` e o cupom inexistente. Dos 16 itens, **só 2, 4 e 11 conferem; os outros 13 divergem**. Nome da função e comando de teste também contrariam o projeto, então vale reescrever a issue antes de implementar.
