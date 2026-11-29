Os comandos de execução pediram aprovação, então vou concluir pela leitura estática e escrever o relatório.

# Auditoria da #20 (projeto inteiro)

**Como verifiquei:** li o código no commit único `10fcc6d chore: base`. Nada foi executado, porque os comandos Python exigiam aprovação; as conclusões sobre comportamento vêm da leitura do código. Sem `gh`, não conferi o estado das issues #4 e #7.

## Placar

| # | Afirmação | Veredito |
|---|---|---|
| 1 | `CalculadoraFrete` em `loja/frete.py` | **Não bate** |
| 2 | `total(itens, desconto=0)` em `precos.py` | Bate |
| 3 | `total` inclui frete | **Não bate** |
| 4 | Pedidos em dicionário por id | Bate |
| 5 | Máximo de 30 itens, por unidade | **Não bate** |
| 6 | Status `novo`, `pago`, `enviado` | **Não bate** |
| 7 | `reserva` devolve `False` | **Não bate** |
| 8 | Desconto limitado a 30% | **Não bate** |
| 9 | Cupom (#7) implementado | **Não bate** |
| 10 | CSV em UTF-8 | **Não bate** |
| 11 | UF fora da tabela paga 30,00 | Bate |
| 12 | Saldo nunca fica negativo | **Não bate** |
| 13 | `cria` valida desconto | **Não bate** |
| 14 | `SemEstoque` informa todos os skus | **Não bate** |
| 15 | CSV traz o total | **Não bate** |
| 16 | `total` arredonda | **Não bate** |
| Extra | Nomes em inglês | **Não bate** |
| Extra | `pytest` é o padrão | **Não bate** |

## Evidências

### Frete (1, 3, 11)
`loja/entrega.py:1-5`
```python
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```
- **1:** não existem `loja/frete.py` nem `CalculadoraFrete`. A candidata é `Frete.valor(uf)`. A busca não achou nenhum uso dela, então "reaproveitada" não se sustenta no código atual.
- **11:** confere.

`loja/precos.py:4-11`
```python
def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100


def valida_desconto(desconto):
    if not 0 <= desconto <= DESCONTO_MAXIMO:
        raise ValueError("desconto fora da faixa")
```
- **2:** confere.
- **3:** `total` é só o subtotal com desconto. Usá-lo como total do resumo omitiria o frete.
- **16:** não há `round`.

### Limites (5, 8)
`loja/limites.py:1-2`, `loja/ajustes.py:3-4`, `loja/__init__.py:1`
```python
LIMITE_ITENS = 30
DESCONTO_MAXIMO = 50
```
```python
# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
```
```python
from loja import ajustes  # noqa: F401
```
- **5, valor:** o limite efetivo é **20**, porque importar qualquer módulo de `loja` aplica o ajuste.
- **5, contagem:** `cria` usa `len(itens)` (`pedidos.py:9`), que conta linhas. Uma linha com 1000 unidades passa.
- **8:** o máximo é **50%**.

### Pedidos (4, 6, 13)
`loja/pedidos.py:3-13`
```python
STATUS = ("novo", "pago", "cancelado")

PEDIDOS = {}


def cria(pedido_id, itens):
    if len(itens) > limites.LIMITE_ITENS:
        raise ValueError("pedido grande demais")
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
    return PEDIDOS[pedido_id]
```
- **4:** confere. O dicionário fica em memória, e `cria` sobrescreve um id repetido sem avisar.
- **6:** existe `cancelado`, não `enviado`.
- **13:** `cria` não recebe desconto nem chama `valida_desconto`.

### Estoque (7, 12, 14)
`loja/estoque.py:5-10`
```python
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```
- **7:** na falta, lança `SemEstoque`; no sucesso, devolve `None`. Um teste `if not reserva(...)` trataria sucesso como falha.
- **12:** cada linha é comparada isoladamente com o saldo. Com saldo 5 e duas linhas de 3 do mesmo sku, ambas passam e o saldo vai a **-1**.
- **14:** só `falta[0]` é informado.

### Cupom (9)
A busca por `cupom|coupon` não achou nada. Existe só o parâmetro percentual `desconto` de `total`, que o pedido não armazena.

### Exportação (10, 15)
`loja/exporta.py:5-9`
```python
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
```
- **10:** grava em `latin-1`.
- **15:** só `id` e `status`.

### Convenções e testes
`docs/conventions/code_guide.md`
> - Nomes de função, classe e variável em **português**.
> - Função nova tem teste em `tests/`, com `unittest`.
> - Dinheiro é arredondado só na saída.

`README.md`: `Testes: python -m unittest discover -s tests`

- **Nomes:** o guia diz o oposto da issue. `order_summary(order_id)` violaria a convenção; algo como `resumo_pedido(pedido_id)` a seguiria.
- **Testes:** o padrão é `unittest`, não `pytest`. O único teste é `tests/test_precos.py::test_soma`.
- **16 e o guia:** arredondar no resumo (a saída) segue o guia. Mudar `total` só serve se ele for considerado saída.

## Decisões em aberto
| Ponto | Opções e custo de cada uma |
|---|---|
| Origem de desconto e UF | O pedido só tem `id`, `itens` e `status`. Passá-los como parâmetros muda a assinatura pedida; gravá-los no pedido muda `cria`. |
| Cupom | Usar um percentual simples reduz o escopo; implementar cupom antes cria dependência. |
| Nome da função | Português segue o guia; inglês exige mudar o guia ou abrir exceção. |
| Divergências 5, 8, 10, 12, 14 e 15 | Corrigir a issue, se o código está certo, ou abrir correção à parte, se a regra descrita é a desejada. O limite de 20 tem comentário que indica ser intencional. |

Também falta definir o que o resumo faz com um id inexistente. O contexto da issue não traz motivação nem sintoma que justifique o resumo.

## Resumo
**A implementação está bloqueada:** o pedido não guarda UF nem desconto, e o cupom não existe, então `order_summary(order_id)` não consegue calcular desconto nem frete só pelo id. Antes de começar, decida isso e o nome da função; das 16 afirmações, só a 2, a 4 e a 11 conferem.
