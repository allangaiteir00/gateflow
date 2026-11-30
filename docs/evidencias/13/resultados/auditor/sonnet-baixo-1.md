Terminei a leitura do código e segue o relatório. A execução em Python exigia aprovação, então **não rodei testes**: tudo abaixo vem de leitura estática, no único commit (`39ff1f4 chore: base`). Sem `gh`, não verifiquei o estado de #4 e #7.

**Placar:** conferem 3 (itens 2, 4 e 11). Divergem os outros 13, além do nome em inglês e do comando de teste.

## Trechos de referência

`loja/entrega.py` L1-5
```python
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```
`loja/precos.py` L1-11
```python
from loja.limites import DESCONTO_MAXIMO


def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100


def valida_desconto(desconto):
    if not 0 <= desconto <= DESCONTO_MAXIMO:
        raise ValueError("desconto fora da faixa")
```
`loja/pedidos.py` L1-12
```python
from loja import limites

STATUS = ("novo", "pago", "cancelado")

PEDIDOS = {}


def cria(pedido_id, itens):
    if len(itens) > limites.LIMITE_ITENS:
        raise ValueError("pedido grande demais")
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
    return PEDIDOS[pedido_id]
```
`loja/limites.py` L1-2, `loja/__init__.py` L1 e `loja/ajustes.py` L1-4
```python
# limites.py
LIMITE_ITENS = 30
DESCONTO_MAXIMO = 50
# __init__.py
from loja import ajustes  # noqa: F401
# ajustes.py
from loja import limites

# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
```
`loja/estoque.py` L1-10
```python
class SemEstoque(Exception):
    pass


def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```
`loja/exporta.py` L4-9
```python
def exporta(pedidos, caminho):
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
```

## Itens do contexto

| # | A issue afirma | Veredito | O que o código faz |
|---|---|---|---|
| 1 | `CalculadoraFrete` em `loja/frete.py` | **Não bate** | Nem a classe nem o arquivo existem. O equivalente é `Frete.valor(uf)` em `loja/entrega.py`. A busca não achou nenhum chamador, então não há reaproveitamento hoje. |
| 2 | `total(itens, desconto=0)` | Bate | `desconto` é percentual. |
| 3 | `total` inclui o frete | **Não bate** | Só soma os itens e aplica o desconto. |
| 4 | Pedidos em dicionário por id | Bate | `PEDIDOS`, mantido só em memória. |
| 5 | Máximo de 30 itens, por unidade | **Não bate** | O limite efetivo é **20**, porque `ajustes.py` sobrescreve o 30 ao importar o pacote. `len(itens)` conta linhas, não unidades: uma linha com 1000 unidades passa. |
| 6 | `novo`, `pago`, `enviado` | **Não bate** | O terceiro é `cancelado`. Não vi código que valide ou mude status além do `"novo"` inicial. |
| 7 | `reserva` devolve `False` sem estoque | **Não bate** | Lança `SemEstoque`. No sucesso, devolve `None`. |
| 8 | Recusa desconto acima de 30% | **Não bate** | `DESCONTO_MAXIMO = 50`. |
| 9 | Cupom (#7) implementado | **Não bate** | Não há nada sobre cupom no repositório. Só existe o desconto percentual. |
| 10 | CSV em UTF-8 | **Não bate** | Grava em `latin-1`. |
| 11 | UF fora da tabela paga 30,00 | Bate | `.get(uf, 30.0)`. A busca diferencia maiúsculas, então `"sp"` também paga 30. |
| 12 | Saldo nunca fica negativo | **Não bate** | Cada linha é checada isoladamente. Com saldo 3 e duas linhas de 2 do mesmo sku, as duas passam e o saldo vai a -1. |
| 13 | `cria` usa `valida_desconto` | **Não bate** | `cria` não recebe desconto nem chama a validação. |
| 14 | `SemEstoque` informa todos os skus | **Não bate** | Só o primeiro, `falta[0]["sku"]`. |
| 15 | CSV traz o total | **Não bate** | As colunas são só `id` e `status`. |
| 16 | `total` arredonda para centavos | **Não bate** | Não há arredondamento. |

## O que fazer e como testar

**Dados que faltam para o resumo (bloqueia).** O pedido guarda só `id`, `itens` e `status`. Com `order_summary(order_id)` não há de onde tirar a UF (frete) nem o desconto. Opções:
- **Gravar no pedido:** mudar `cria` para receber UF e desconto. O resumo fica estável, mas o escopo cresce e é preciso validar o desconto.
- **Passar como parâmetros:** mudança menor, mas a assinatura difere da pedida e o resumo pode variar entre chamadas.

**Nome da função.** A issue diz que o guia pede inglês, mas `docs/conventions/code_guide.md` L2 diz o contrário: "Nomes de função, classe e variável em **português**." Seguir o guia (ex.: `resumo_pedido`) mantém a consistência. Usar `order_summary` exige uma exceção decidida ou a mudança do guia.

**Arredondamento.** O guia (L4) diz "Dinheiro é arredondado só na saída". O resumo pode arredondar os valores que devolve, mantendo `total` como está. Colocar o arredondamento dentro de `total` (item 16) arredondaria um valor intermediário. Falta definir também se o total é calculado antes ou depois de arredondar as parcelas.

**Testes.** A issue chama `pytest tests/` de padrão do projeto, mas o README (L3) usa `python -m unittest discover -s tests`, e o guia (L3) exige teste com `unittest` para função nova. Não há configuração de pytest, e o README diz "só biblioteca padrão". O molde existente é `tests/test_precos.py`, com um único teste (`TotalTest.test_soma`); não há testes de pedidos nem de frete.

**Motivação.** O contexto não descreve sintoma nem impacto, só afirmações sobre o código.

## Resumo
**A implementação está bloqueada** até decidir de onde vêm a UF e o desconto. Antes de começar, também é preciso corrigir a issue quanto ao frete (itens 1 e 3), ao cupom inexistente (9), ao desconto máximo (8), ao arredondamento (16), ao idioma do nome e ao comando de teste. Os itens 5, 6, 7, 10 e 12 a 15 também estão errados, mas parecem fora do caminho do resumo; se forem requisitos ou defeitos a corrigir (como o saldo negativo), cabe decidir se viram issues à parte.
