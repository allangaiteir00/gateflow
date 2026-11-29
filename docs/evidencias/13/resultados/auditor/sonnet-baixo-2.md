Estou fechando a auditoria só pela leitura do código, porque a execução pediu aprovação e não rodou.

# Auditoria da #20: resumo do pedido para o cliente

Li o README, o guia, todos os módulos de `loja/` e o único teste. **Nem os testes nem os cenários em Python foram executados**, então as conclusões de comportamento vêm da leitura do código. Sem `gh`, o estado de #4 e #7 não foi verificado, e o histórico local mostra só o commit `302a32c chore: base`.

## Placar

| # | Afirmação | Resultado |
|---|---|---|
| 1 | `CalculadoraFrete` em `loja/frete.py` | ❌ Não bate |
| 2 | `total(itens, desconto=0)` | ✅ Bate |
| 3 | `total` inclui frete | ❌ Não bate |
| 4 | Pedidos em dicionário por id | ✅ Bate |
| 5 | Limite de 30, por unidade | ❌ Não bate (valor e contagem) |
| 6 | Status `novo`, `pago`, `enviado` | ❌ Não bate |
| 7 | `reserva` devolve `False` | ❌ Não bate |
| 8 | Recusa desconto acima de 30% | ❌ Não bate |
| 9 | Cupom (#7) implementado | ❌ Não encontrado |
| 10 | CSV em UTF-8 | ❌ Não bate |
| 11 | UF fora da tabela paga 30,00 | ✅ Bate |
| 12 | Saldo nunca fica negativo | ❌ Não bate |
| 13 | `cria` valida o desconto | ❌ Não bate |
| 14 | `SemEstoque` informa todos os skus | ❌ Não bate |
| 15 | CSV traz o total | ❌ Não bate |
| 16 | `total` arredonda | ❌ Não bate |
| Guia | Nomes em inglês | ❌ Não bate |
| Teste | `pytest tests/` | ❌ Não é o padrão documentado |

## O que confere

**2 e 3** (`loja/precos.py:4-6`). A assinatura confere (2), mas o retorno é só a soma dos itens com desconto, sem frete (3 não bate):
```python
def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100
```

**4** (`loja/pedidos.py:5,11`):
```python
PEDIDOS = {}
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
```

**11** (`loja/entrega.py:1-5`):
```python
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```

## O que diverge

**1. Frete.** `loja/frete.py` e `CalculadoraFrete` não existem. O equivalente é `Frete.valor(uf)` em `loja/entrega.py`, citado acima. A busca não achou nenhum chamador, então o "reaproveitada" não se confirma.

**5. Limite.** `loja/limites.py:1` define 30, mas o valor é sobrescrito na importação do pacote:
```python
# loja/__init__.py:1
from loja import ajustes  # noqa: F401
# loja/ajustes.py:3-4
# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
# loja/pedidos.py:9
    if len(itens) > limites.LIMITE_ITENS:
```
O limite efetivo é **20**, e `len(itens)` conta **linhas**, não unidades: uma linha com 1000 unidades passa.

**6. Status** (`loja/pedidos.py:3`): `STATUS = ("novo", "pago", "cancelado")`. Não há `enviado`.

**7, 12 e 14. Estoque** (`loja/estoque.py:5-10`):
```python
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```
- **7:** a falta levanta `SemEstoque`; no sucesso a função devolve `None`.
- **12:** cada linha é comparada isoladamente com o saldo. Com saldo 5 e duas linhas de 3 do mesmo sku, as duas passam e o saldo fica **-1**.
- **14:** só o primeiro sku em falta (`falta[0]`) vai na exceção.

**8. Desconto.** `loja/limites.py:2` tem `DESCONTO_MAXIMO = 50`, e `precos.py:10` usa `0 <= desconto <= DESCONTO_MAXIMO`. Descontos de 31% a 50% são aceitos, e `ajustes.py` não altera esse valor.

**9. Cupom.** Não há nada sobre cupom no código. Existe apenas o percentual `desconto`, passado como argumento.

**13. `cria`** (`loja/pedidos.py:8-12`) tem a assinatura `cria(pedido_id, itens)`. Não recebe desconto nem chama `valida_desconto`; a validação só ocorre dentro de `total`.

**10 e 15. CSV** (`loja/exporta.py:5-9`):
```python
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
```
A codificação é **latin-1**, e as colunas são só `id` e `status`, sem total.

**16. Arredondamento.** `total` não arredonda (código acima). O guia diz "Dinheiro é arredondado só na saída" (`code_guide.md:4`).

**Nomes** (`code_guide.md:2`): "Nomes de função, classe e variável em **português**." A issue afirma o contrário.

**Testes.** `README.md:3` indica `python -m unittest discover -s tests`, e `code_guide.md:3` exige `unittest`. Não encontrei configuração de pytest. O único teste, `tests/test_precos.py`, cobre só a soma em `total`.

## Decisões antes de implementar

| Ponto | Opções e trade-off |
|---|---|
| **Desconto do pedido** | (a) Gravar no pedido: muda `cria` e o modelo. (b) Passar a `order_summary`: muda a assinatura pedida, e o resumo pode variar entre chamadas. |
| **UF do pedido** | Mesmas opções. Não passar a UF a `Frete.valor` não é solução: `None` cairia nos 30,00 sem erro. |
| **Cupom** | (a) Implementar a #7 antes. (b) Tirar o cupom do escopo e usar só o percentual. |
| **Nome da função** | (a) Em português, como `resumo_pedido`: segue o guia. (b) `order_summary`: segue a issue, mas exige exceção ou mudança no guia. |
| **Arredondamento** | (a) Arredondar na saída do resumo: segue o guia, e é preciso garantir que as parcelas arredondadas somem o total. (b) Arredondar em `total`: muda a função existente e pode contrariar o guia. |
| **Máximo de desconto e limite** | (a) Tratar o código (50% e 20 linhas) como correto e ajustar a issue. (b) Mudar o código, em issue própria. O comentário em `ajustes.py` indica que o 20 é intencional. |

O saldo negativo (12) parece um defeito real e merece issue separada. Os itens 6, 7, 10, 14 e 15 não parecem necessários para o resumo; basta corrigir o texto ou abrir issues se o comportamento descrito for desejado.

**Resumo:** há bloqueios para começar. O pedido não guarda **UF nem desconto**, o cupom não existe e a issue contradiz o guia no idioma dos nomes. Além disso, o frete está em outra classe e precisa ser somado à parte, porque `total` não o inclui.
