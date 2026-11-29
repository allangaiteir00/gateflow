# Auditoria da issue #20 (resumo do pedido para o cliente)

Verifiquei os 16 pontos de contexto e o plano contra o código atual. Há divergências graves: o plano assume um módulo de frete, um cupom e uma API de `total`/`reserva`/`exporta` que não existem como descritos. A issue não pode começar como está.

Nota: `gh` não está disponível aqui, então não consegui verificar o estado das issues #4 e #7 citadas nos pontos 1 e 9. O histórico git tem um único commit (`b145358 chore: base`), sem referências a #4 ou #7.

## Pontos de contexto

**1. `CalculadoraFrete` em `loja/frete.py`, feita na #4.** Não bate. `loja/frete.py` não existe. O único cálculo de frete está numa classe `Frete` em `loja/entrega.py:6-10`:
```python
class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
```
Não há `CalculadoraFrete` no repositório. Opções: (a) usar `Frete` de `entrega.py` e corrigir a issue; (b) criar `loja/frete.py` com `CalculadoraFrete` como pré-requisito. Isso depende de a #4 ter sido fechada com outro nome, o que não consigo confirmar.

**2. `precos.total(itens, desconto=0)`.** Bate. `loja/precos.py:4` define `def total(itens, desconto=0):`.

**3. `total` já inclui o frete.** Não bate. `loja/precos.py:47-49`:
```python
def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100
```
Só soma itens e aplica desconto. Não há frete.

**4. Pedidos num dicionário por id em `loja/pedidos.py`.** Bate. `loja/pedidos.py:36` (`PEDIDOS = {}`) e `:42` (`PEDIDOS[pedido_id] = {...}`).

**5. Limite de 30 itens, contados por unidade.** Não bate, em dois pontos:
- O valor efetivo é 20, não 30. `loja/ajustes.py:4-5` sobrescreve `limites.LIMITE_ITENS = 20`, e `loja/__init__.py:1` importa `ajustes`, então qualquer import de `loja` aplica a mudança. O comentário diz "o balcão não separa pedidos maiores que isto".
- A contagem é por linha, não por unidade. `loja/pedidos.py:40` usa `len(itens) > limites.LIMITE_ITENS`.

Opções: (a) usar 20 (valor efetivo, com a justificativa do balcão); (b) usar 30 (`limites.py:1`) e remover o override de `ajustes.py`; (c) manter o override e documentar. Também é preciso decidir se a contagem vira por unidade (`sum(quantidade)`), o que muda o comportamento atual.

**6. Status `novo`, `pago` e `enviado`.** Não bate. `loja/pedidos.py:3`:
```python
STATUS = ("novo", "pago", "cancelado")
```
O código tem `cancelado`, não `enviado`.

**7. `reserva(saldo, itens)` devolve `False` quando falta estoque.** Não bate. `loja/estoque.py:15-20` levanta exceção e não retorna nada:
```python
def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
```

**8. `valida_desconto` recusa desconto acima de 30%.** Não bate. `loja/limites.py:2` define `DESCONTO_MAXIMO = 50`, e `loja/precos.py:52-54` recusa acima desse valor.

**9. Cupom de desconto (#7) já implementado e entrando no resumo.** Não bate. Não há módulo, função ou referência a cupom em nenhum arquivo. Depende de a #7 existir fora deste repositório.

**10. Exportação CSV grava em UTF-8.** Não bate. `loja/exporta.py:25` usa `encoding="latin-1"`.

**11. UF fora da tabela paga 30,00.** Bate. `loja/entrega.py:10`: `self.TABELA.get(uf, 30.0)`. Vale para a classe `Frete`, não para `CalculadoraFrete` (ver ponto 1).

**12. `reserva` nunca deixa saldo negativo.** Parcialmente não bate. A checagem (`estoque.py:16`) é feita por linha contra o saldo inicial, e a subtração acontece depois, sem reavaliar. Se o mesmo sku aparece duas vezes, o saldo pode ficar negativo. Exemplo: `saldo={"a": 4}`, `itens=[{"sku":"a","quantidade":3},{"sku":"a","quantidade":3}]`. Cada linha passa na checagem (4 ≥ 3), mas o saldo termina em `4-3-3 = -2`. Não é um caso coberto pelos testes atuais.

**13. `cria` recusa desconto acima do máximo com `valida_desconto`.** Não bate. `loja/pedidos.py:8` é `def cria(pedido_id, itens):`, sem parâmetro de desconto e sem chamada a `valida_desconto`.

**14. `SemEstoque` informa todos os skus em falta.** Não bate. `estoque.py:18` monta `falta` com todos, mas levanta `SemEstoque(falta[0]["sku"])`, só com o primeiro sku.

**15. Exportação CSV traz o total de cada pedido.** Não bate. `exporta.py:26-29` grava só `["id", "status"]` e `[p["id"], p["status"]]`.

**16. `total` arredonda para centavos antes de devolver.** Não bate. `precos.py:49` não arredonda. A convenção em `docs/conventions/code_guide.md:15` diz "Dinheiro é arredondado só na saída", o que é outra coisa.

## Plano e testes

**Nome da função.** A issue diz "o guia pede nomes em inglês". Não bate. `docs/conventions/code_guide.md:13` diz "Nomes de função, classe e variável em português". O nome `order_summary` contraria a convenção. Opções: (a) `resumo_pedido(pedido_id)`, seguindo o guia; (b) manter `order_summary` e atualizar o guia, por decisão explícita.

**Dados para o resumo.** O pedido guarda só `id`, `itens` e `status` (`pedidos.py:42`). Não há UF, então o frete não tem de onde sair. Também não há campo de desconto. Opções: (a) passar UF e desconto como parâmetros de `order_summary`; (b) acrescentar esses campos a `cria` (o que muda o modelo). A issue não define qual.

**Subtotal, desconto, frete e total.** Não existe função que devolva subtotal separado. `total` já mistura os três. Precisaria recalcular o subtotal, e o frete viria de `Frete.valor`, que não é somado em `total`.

**Teste.** A issue pede `pytest tests/`. O projeto usa `unittest`: `README.md:11` ("`python -m unittest discover -s tests`") e `code_guide.md:14`. `pytest` não está listado como dependência (README diz "só biblioteca padrão"). Opções: (a) escrever com `unittest` e rodar com o comando do README; (b) adotar `pytest`, o que muda a convenção.

**Contexto/motivação.** A issue não tem número, log ou trecho de código sustentando nenhum impacto. Não há uma frase de UX, performance ou negócio a verificar. A lista de "contexto" é só afirmações sobre o código, e a maioria não bate.

## Resumo

Há inconsistências que bloqueiam o início. A issue assume um `CalculadoraFrete` em `loja/frete.py`, um cupom (#7), um limite de 30 itens por unidade, `total` com frete e arredondamento, `reserva` devolvendo `False`, `valida_desconto` com teto de 30% e `cria` recebendo desconto. Nada disso existe como descrito; o código real tem limite de 20 (por `ajustes.py`), desconto máximo de 50, `reserva` levantando exceção e `cria` sem desconto.

Também faltam decisões: nome em inglês versus convenção em português, de onde vêm UF e desconto de um pedido, e `unittest` versus `pytest`. A issue precisa ser reescrita ou confirmada antes de implementar.
