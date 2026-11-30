Os testes pediram aprovação e não rodaram, então fecho a auditoria só pela leitura do código.

# Auditoria da #20 · Resumo do pedido para o cliente

**Placar do Contexto:** 3 itens conferem (2, 4, 11) e 13 divergem. "O que fazer" e "Como testar" também têm problemas.

**Limites desta auditoria:**
- Todas as conclusões vêm de leitura estática. O script de verificação foi recusado pelo filtro do shell, e `unittest` e `pytest` exigiram aprovação.
- Sem `gh`, não verifiquei o estado das issues #4 e #7. O histórico mostrado por `git log` tem só `2a786eb chore: base`.

## Bloqueios para `order_summary`

### A. O pedido não guarda desconto nem UF
**A issue assume:** o resumo traz "subtotal, desconto, frete e total".

`loja/pedidos.py` L8-12:
```python
def cria(pedido_id, itens):
    if len(itens) > limites.LIMITE_ITENS:
        raise ValueError("pedido grande demais")
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
    return PEDIDOS[pedido_id]
```
**Não bate.** Com apenas `order_id`, não há de onde tirar o desconto nem a UF do frete.

| Opção | Trade-off |
|---|---|
| Gravar `uf` e `desconto` no pedido, via `cria` | Mantém `order_summary(order_id)`, mas amplia o escopo e exige definir os valores padrão |
| Passar `uf` e `desconto` como parâmetros do resumo | Muda a assinatura pedida, e o resumo pode variar entre chamadas |
| Entregar só subtotal e total sem frete | Não cumpre a issue |

### B. Idioma do nome
**A issue assume:** "Criar `order_summary(order_id)` (o guia pede nomes em inglês)".

`docs/conventions/code_guide.md` L2:
```
- Nomes de função, classe e variável em português.
```
**Não bate: o guia pede o contrário.** Opções: usar um nome em português, como `resumo_pedido(pedido_id)`, o que muda o nome pedido; ou manter `order_summary` como exceção explícita (ou mudar o guia), o que destoa do código atual.

## Itens do Contexto

### 1. Classe de frete: não bate
`loja/entrega.py` L1-5:
```python
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```
A classe é `Frete`, em `loja/entrega.py`; não encontrei `CalculadoraFrete` nem `loja/frete.py`. A busca também não achou nenhum chamador, então "é reaproveitada" não se sustenta no código. Opções: usar `Frete` como está, ou renomear e mover (escopo extra).

### 2. Assinatura de `total`: confere
### 3. `total` inclui o frete: não bate
`loja/precos.py` L4-6:
```python
def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100
```
O retorno é só itens menos o desconto percentual. O resumo precisaria somar o frete por fora; incluí-lo em `total` mudaria o contrato da função.

### 4. Pedidos em dicionário por id: confere
`loja/pedidos.py` L5: `PEDIDOS = {}`. Duas ressalvas: `cria` sobrescreve um id repetido sem avisar, e a issue não diz o que o resumo faz com um id inexistente.

### 5. Máximo de 30 itens, por unidade: não bate
`loja/limites.py` L1: `LIMITE_ITENS = 30`

`loja/ajustes.py` L3-4:
```python
# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
```
`loja/__init__.py` L1: `from loja import ajustes  # noqa: F401`

O limite efetivo é **20**. A contagem, `len(itens)`, é **por linha**: uma linha com 1000 unidades passa. Opções: corrigir o texto da issue, ou mudar a regra em outra tarefa (o comentário indica que o 20 é intencional).

### 6. Status: não bate
`loja/pedidos.py` L3: `STATUS = ("novo", "pago", "cancelado")`

Existe `cancelado`, não `enviado`. Falta definir se um pedido cancelado tem resumo.

### 7, 12 e 14. Estoque: os três não batem
`loja/estoque.py` L5-10:
```python
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```
- **7:** quando falta estoque, levanta `SemEstoque` em vez de devolver `False`. No sucesso, devolve `None`.
- **12:** o saldo **pode ficar negativo**. Cada linha é conferida isoladamente: com `saldo = {"a": 1}` e duas linhas de 1 unidade de `a`, ambas passam e o saldo termina em -1. É um defeito, que pede correção em issue própria.
- **14:** só o **primeiro** sku em falta é informado.

### 8. Desconto máximo de 30%: não bate
`loja/limites.py` L2: `DESCONTO_MAXIMO = 50`

`loja/precos.py` L9-11:
```python
def valida_desconto(desconto):
    if not 0 <= desconto <= DESCONTO_MAXIMO:
        raise ValueError("desconto fora da faixa")
```
O máximo é **50%**. É preciso decidir qual dos dois valores é a regra.

### 9. Cupom (#7) implementado: não bate
Não encontrei nada sobre cupom no código. Existe apenas o `desconto` percentual passado como argumento. Opções: tirar o cupom do resumo, ou implementá-lo antes.

### 10 e 15. CSV: os dois não batem
`loja/exporta.py` L5-9:
```python
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
```
A codificação é **latin-1**, não UTF-8, e as colunas são só `id` e `status`, **sem total**.

### 11. UF fora da tabela paga 30,00: confere
`self.TABELA.get(uf, 30.0)`. Isso vale também para uma UF inválida ou ausente (`None`).

### 13. `cria` recusa desconto acima do máximo: não bate
`cria(pedido_id, itens)` não recebe desconto nem chama `valida_desconto` (código em A). A validação só acontece dentro de `total`.

### 16. `total` arredonda para centavos: não bate
Não há `round` (código no item 3). O guia, na L4, diz: `Dinheiro é arredondado só na saída.` Opções: arredondar em `order_summary`, o que segue o guia se ele for a saída; ou arredondar em `total`, o que afeta quem a usar em cálculos intermediários. Ao arredondar cada campo separadamente, a soma das parcelas pode diferir do total em um centavo.

## Como testar: não bate
`README.md` L3: ``Testes: `python -m unittest discover -s tests` ``

`docs/conventions/code_guide.md` L3: ``Função nova tem teste em `tests/`, com `unittest`.``

O padrão é `unittest`, não `pytest`, e o projeto usa só a biblioteca padrão. O teste existente, em `tests/test_precos.py` L6-8, segue esse padrão:
```python
class TotalTest(unittest.TestCase):
    def test_soma(self):
        self.assertEqual(precos.total([{"quantidade": 2, "preco": 5}]), 10)
```
É o único arquivo de teste versionado, e a função nova precisa do seu.

## Resumo
**A implementação está bloqueada** até se decidir de onde vêm UF e desconto (A) e qual idioma vale para o nome (B). Antes de codar, também é preciso corrigir as premissas sobre frete, `total`, cupom, desconto máximo e arredondamento. Os demais desvios não impedem o resumo, mas o saldo negativo (item 12) merece issue própria.
