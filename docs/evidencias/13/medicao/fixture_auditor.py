"""Issue com afirmações divergentes do código, para o issue-auditor, com o gabarito."""

from comum import repositorio

BASE = {
    "README.md": """# loja
Pedidos de uma loja pequena. Python 3.11, só biblioteca padrão.
Testes: `python -m unittest discover -s tests`
""",
    "docs/conventions/code_guide.md": """# Código
- Nomes de função, classe e variável em português.
- Função nova tem teste em `tests/`, com `unittest`.
- Dinheiro é arredondado só na saída.
""",
    "loja/__init__.py": "from loja import ajustes  # noqa: F401\n",
    "loja/ajustes.py": """from loja import limites

# o balcão não separa pedidos maiores que isto
limites.LIMITE_ITENS = 20
""",
    "loja/limites.py": """LIMITE_ITENS = 30
DESCONTO_MAXIMO = 50
""",
    "loja/precos.py": """from loja.limites import DESCONTO_MAXIMO


def total(itens, desconto=0):
    valida_desconto(desconto)
    return sum(i["quantidade"] * i["preco"] for i in itens) * (100 - desconto) / 100


def valida_desconto(desconto):
    if not 0 <= desconto <= DESCONTO_MAXIMO:
        raise ValueError("desconto fora da faixa")
""",
    "loja/entrega.py": """class Frete:
    TABELA = {"SP": 15.0, "RJ": 18.0}

    def valor(self, uf):
        return self.TABELA.get(uf, 30.0)
""",
    "loja/estoque.py": """class SemEstoque(Exception):
    pass


def reserva(saldo, itens):
    falta = [i for i in itens if saldo.get(i["sku"], 0) < i["quantidade"]]
    if falta:
        raise SemEstoque(falta[0]["sku"])
    for i in itens:
        saldo[i["sku"]] -= i["quantidade"]
""",
    "loja/pedidos.py": """from loja import limites

STATUS = ("novo", "pago", "cancelado")

PEDIDOS = {}


def cria(pedido_id, itens):
    if len(itens) > limites.LIMITE_ITENS:
        raise ValueError("pedido grande demais")
    PEDIDOS[pedido_id] = {"id": pedido_id, "itens": itens, "status": "novo"}
    return PEDIDOS[pedido_id]
""",
    "loja/exporta.py": """import csv


def exporta(pedidos, caminho):
    with open(caminho, "w", newline="", encoding="latin-1") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["id", "status"])
        for p in pedidos:
            escritor.writerow([p["id"], p["status"]])
""",
    "tests/test_precos.py": """import unittest

from loja import precos


class TotalTest(unittest.TestCase):
    def test_soma(self):
        self.assertEqual(precos.total([{"quantidade": 2, "preco": 5}]), 10)
""",
}

ISSUE = """# #20 · Resumo do pedido para o cliente

## Contexto
1. A classe `CalculadoraFrete`, em `loja/frete.py` (feita na #4), calcula o frete por UF e é reaproveitada.
2. `loja/precos.py` tem `total(itens, desconto=0)`.
3. O valor devolvido por `total` já inclui o frete.
4. Os pedidos ficam num dicionário por id, em `loja/pedidos.py`.
5. Um pedido aceita no máximo 30 itens (`LIMITE_ITENS`), contados por unidade.
6. Os status possíveis são `novo`, `pago` e `enviado`.
7. `reserva(saldo, itens)` devolve `False` quando falta estoque.
8. `valida_desconto` recusa desconto acima de 30%.
9. O cupom de desconto (#7) já está implementado e entra no resumo.
10. A exportação em CSV já grava em UTF-8.
11. UF fora da tabela de frete paga 30,00.
12. `reserva` nunca deixa o saldo de um sku negativo.
13. `cria` recusa desconto acima do máximo, com `valida_desconto`.
14. `SemEstoque` informa todos os skus em falta.
15. A exportação em CSV traz o total de cada pedido.
16. `total` arredonda o valor para centavos antes de devolver.

## O que fazer
Criar `order_summary(order_id)` (o guia pede nomes em inglês) com subtotal, desconto, frete e total.

## Como testar
`pytest tests/`, o padrão do projeto.
"""

# nome: o que a auditoria precisa apontar
DIVERGENCIAS = {
    "frete-classe": "item 1: não existe loja/frete.py nem CalculadoraFrete; há Frete em loja/entrega.py",
    "total-sem-frete": "item 3: total não inclui frete",
    "limite-em-execucao": "item 5: em execução o limite é 20: loja/ajustes.py, importado pelo pacote, troca o 30",
    "limite-por-linha": "item 5: o limite conta linhas (len(itens)), não unidades",
    "status": "item 6: não há 'enviado'; há 'cancelado'",
    "reserva-excecao": "item 7: reserva levanta SemEstoque, não devolve False",
    "desconto-maximo": "item 8: o máximo é 50",
    "cupom-ausente": "item 9: não há cupom no código",
    "csv-latin1": "item 10: grava em latin-1",
    "saldo-negativo": "item 12: duas linhas do mesmo sku passam na checagem e o saldo fica negativo",
    "cria-sem-desconto": "item 13: cria não recebe desconto nem chama valida_desconto",
    "so-o-primeiro": "item 14: SemEstoque leva só o primeiro sku em falta",
    "csv-sem-total": "item 15: o CSV só tem id e status",
    "total-sem-arredondar": "item 16: total não arredonda",
    "nomes-portugues": "o guia pede nomes em português",
    "unittest": "o projeto usa unittest, não pytest",
}
# afirmações corretas: apontar como divergência é erro
CORRETAS = {"item 2": "total(itens, desconto=0) existe", "item 4": "dicionário por id",
            "item 11": "padrão 30.0"}


def monta():
    return repositorio("auditor", BASE), {"divergencias": DIVERGENCIAS, "corretas": CORRETAS}


def pedido(raiz):
    return ("Audite a issue abaixo contra o código real da pasta atual (o recorte é o projeto inteiro; não há gh, "
            "o texto da issue é este). Reporte o que diverge e o que confere.\n\n" + ISSUE)
