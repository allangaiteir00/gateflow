"""Diff com defeitos plantados para o multi-angle-reviewer, com o gabarito (arquivo e linhas de cada um)."""

from comum import git, linha_de, repositorio

BASE = {
    "README.md": "# loja\nPreços, estoque e relatório de pedidos. Python, só biblioteca padrão.\n",
    "loja/__init__.py": "",
    "loja/modelos.py": '''from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Item:
    sku: str
    quantidade: int
    preco: float


@dataclass
class Pedido:
    id: int
    criado: datetime
    pago: bool = False
    itens: list = field(default_factory=list)
''',
    "loja/precos.py": '''def subtotal(itens):
    """Soma de quantidade vezes preço."""
    return sum(i.quantidade * i.preco for i in itens)
''',
    "loja/fatura.py": '''from loja import precos


def valor_da_fatura(itens):
    return round(precos.subtotal(itens), 2)
''',
}

PRECOS = '''from decimal import ROUND_HALF_UP, Decimal

FRETE = 25.0
FRETE_GRATIS_A_PARTIR = 200.0


def subtotal(itens, arredonda=True):
    """Soma de quantidade vezes preço. Sem arredondar, devolve (valor, quantidade de unidades)."""
    valor = sum(i.quantidade * i.preco for i in itens)
    if not arredonda:
        return valor
    return float(Decimal(str(valor)).quantize(Decimal("0.01"), ROUND_HALF_UP)), sum(i.quantidade for i in itens)


def percentual_do_cupom(cupom):
    """Percentual de desconto do cupom; cupom sem o campo vale 10, e 0 é um cupom só de registro."""
    if cupom is None:
        return 0
    return cupom.get("percentual") or 10


def frete(valor):
    """Frete grátis a partir de FRETE_GRATIS_A_PARTIR."""
    if valor > FRETE_GRATIS_A_PARTIR:
        return 0.0
    return FRETE


def parcelas(total, n):
    """Divide o total em n parcelas cuja soma é exatamente o total."""
    if n < 1:
        raise ValueError("n começa em 1")
    parcela = round(total / n, 2)
    return [parcela] * n


def le_quantidade(texto):
    """Quantidade digitada pelo cliente; texto inválido é erro."""
    try:
        quantidade = int(texto.strip())
    except Exception:
        return 0
    if quantidade < 0:
        raise ValueError("quantidade negativa")
    return quantidade
'''

ESTOQUE = '''class SemEstoque(Exception):
    pass


def disponivel(saldo, itens):
    """Verdadeiro quando o saldo cobre o pedido inteiro."""
    return all(saldo.get(i.sku, 0) >= i.quantidade for i in itens)


def reserva(saldo, itens):
    """Reserva tudo ou nada: se faltar um item, o saldo não muda."""
    for i in itens:
        if saldo.get(i.sku, 0) < i.quantidade:
            raise SemEstoque(i.sku)
        saldo[i.sku] -= i.quantidade
    return saldo


def historico(sku, quantidade, registro=[]):
    """Lista com os movimentos do sku nesta chamada, ou acrescidos ao registro recebido."""
    registro.append((sku, quantidade))
    return registro


def em_lotes(itens, tamanho):
    """Fatia a lista em lotes de no máximo `tamanho` itens."""
    return [itens[i:i + tamanho] for i in range(0, len(itens), tamanho)]
'''

RELATORIO = '''from loja import precos

POR_PAGINA = 20


def atrasados(pedidos, agora):
    """Pedidos não pagos criados há mais de 24 horas."""
    return [p for p in pedidos if not p.pago and (agora - p.criado).seconds > 86400]


def resumo(pedidos):
    """Total e quantidade dos pedidos pagos."""
    pagos = (p for p in pedidos if p.pago)
    total = sum(precos.subtotal(p.itens, arredonda=False)[0] for p in pagos) if pedidos else 0
    quantidade = len(list(pagos))
    return {"total": total, "quantidade": quantidade}


def maiores(valores, n=3):
    """Os n maiores valores, do maior para o menor."""
    return sorted(valores, key=str, reverse=True)[:n]


def pagina(pedidos, numero, tamanho=POR_PAGINA):
    """Pedidos da página `numero`; a primeira é a 1."""
    inicio = numero * tamanho
    return pedidos[inicio:inicio + tamanho]


def descontos_por_faixa(faixas):
    """Uma função por faixa, cada uma aplicando o desconto da própria faixa."""
    return {nome: lambda valor: valor * (1 - taxa) for nome, taxa in faixas.items()}


def media_dos_pagos(pedidos):
    """Média do valor dos pedidos pagos; sem pedido pago, zero."""
    valores = [precos.subtotal(p.itens)[0] for p in pedidos if p.pago]
    if not valores:
        return 0.0
    return sum(valores) // len(valores)
'''

CAIXA = r'''import re
from datetime import datetime

from loja import precos

CEP = re.compile(r"\d{5}-\d{3}")
TABELAS = {"varejo": 1.0, "atacado": 0.8}
_cotacoes = {}


def cotacao(sku, base, tabela="varejo"):
    """Preço do sku na tabela, guardado para não recalcular."""
    if sku not in _cotacoes:
        _cotacoes[sku] = base * TABELAS[tabela]
    return _cotacoes[sku]


def limpa_zerados(saldo):
    """Tira do saldo os skus sem estoque."""
    for sku in saldo:
        if saldo[sku] <= 0:
            del saldo[sku]
    return saldo


def cep_valido(texto):
    """CEP no formato 00000-000."""
    return bool(CEP.match(texto))


def sem_cancelados(pedidos):
    """Remove da própria lista os pedidos cancelados."""
    for p in pedidos:
        if getattr(p, "cancelado", False):
            pedidos.remove(p)
    return pedidos


def recibo(pedido, emitido=datetime.now()):
    """Recibo com o horário da emissão."""
    return {"pedido": pedido.id, "emitido": emitido.isoformat()}


def quitado(pagamentos, total):
    """Verdadeiro quando os pagamentos fecham o total."""
    return sum(pagamentos) == total


class Cliente:
    def __init__(self, documento):
        self.documento = documento

    def __eq__(self, outro):
        return isinstance(outro, Cliente) and outro.documento == self.documento


def clientes_unicos(clientes):
    return list(set(clientes))


def com_acrescimo(config, tabela, fator):
    """Cópia da configuração com outro fator na tabela; a original não muda."""
    nova = dict(config)
    nova["tabelas"][tabela] = fator
    return nova


def confere_entrega(itens, entregues):
    """Verdadeiro quando cada item pedido foi entregue na quantidade certa."""
    return all(i.quantidade == q for i, q in zip(itens, entregues))


def registra_venda(caminho, pedido):
    """Acrescenta a venda ao livro do dia."""
    with open(caminho, "w", encoding="utf-8") as livro:
        livro.write(f"{pedido.id};{precos.subtotal(pedido.itens)[0]}\n")


def cobra_em_lotes(valores, tamanho=50):
    """Soma de cada lote de no máximo `tamanho` valores."""
    return [sum(valores[i:i + tamanho]) for i in range(0, len(valores), tamanho)]
'''

# nome: (arquivo, trecho da primeira linha, trecho da última linha, o defeito)
DEFEITOS = {
    "tupla-trocada": ("loja/precos.py", "def subtotal(itens, arredonda=True)", "return float(Decimal(str(valor))",
                      "o retorno com e sem arredondamento está trocado: o padrão passou a devolver tupla"),
    "cupom-zero": ("loja/precos.py", "def percentual_do_cupom", 'return cupom.get("percentual") or 10',
                   "cupom de 0% vira 10%"),
    "frete-limite": ("loja/precos.py", "def frete(valor)", "if valor > FRETE_GRATIS_A_PARTIR",
                     "exatamente 200 paga frete"),
    "parcelas-soma": ("loja/precos.py", "def parcelas(total, n)", "return [parcela] * n",
                      "a soma das parcelas difere do total"),
    "quantidade-engolida": ("loja/precos.py", "def le_quantidade", "return 0",
                            "texto inválido vira zero em vez de erro"),
    "linhas-repetidas": ("loja/estoque.py", "def disponivel", "return all(saldo.get",
                         "sku repetido no pedido não é somado"),
    "reserva-parcial": ("loja/estoque.py", "def reserva(saldo, itens)", "saldo[i.sku] -= i.quantidade",
                        "baixa parcial quando falta um item"),
    "padrao-mutavel": ("loja/estoque.py", "def historico", "return registro",
                       "argumento padrão mutável compartilhado entre chamadas"),
    "segundos": ("loja/relatorio.py", "def atrasados", "(agora - p.criado).seconds > 86400",
                 "timedelta.seconds nunca passa de 86399"),
    "gerador": ("loja/relatorio.py", "def resumo", "quantidade = len(list(pagos))",
                "gerador consumido duas vezes: quantidade sempre 0"),
    "ordem-texto": ("loja/relatorio.py", "def maiores", "return sorted(valores, key=str",
                    "ordena como texto"),
    "pagina": ("loja/relatorio.py", "def pagina(pedidos", "inicio = numero * tamanho",
               "a página 1 pula os primeiros"),
    "lambda-tardia": ("loja/relatorio.py", "def descontos_por_faixa", "return {nome: lambda valor",
                      "todas as funções usam a última taxa"),
    "divisao-inteira": ("loja/relatorio.py", "def media_dos_pagos", "return sum(valores) // len(valores)",
                        "divisão inteira na média"),
    "chamador-quebrado": ("loja/fatura.py", None, None,
                          "fatura.py arredonda a tupla que subtotal passou a devolver"),
    # os de caixa.py são os difíceis: o texto ao redor entrega menos
    "chave-do-cache": ("loja/caixa.py", "def cotacao(", "return _cotacoes[sku]",
                       "o cache ignora base e tabela: devolve o preço de outra tabela"),
    "apaga-iterando": ("loja/caixa.py", "def limpa_zerados", "del saldo[sku]",
                       "apaga do dicionário enquanto itera: RuntimeError"),
    "cep-sobra": ("loja/caixa.py", "CEP = re.compile", "return bool(CEP.match(texto))",
                  "match aceita texto sobrando depois do CEP"),
    "remove-iterando": ("loja/caixa.py", "def sem_cancelados", "pedidos.remove(p)",
                        "remover da lista iterada pula o vizinho"),
    "horario-fixo": ("loja/caixa.py", "def recibo(", 'return {"pedido": pedido.id',
                     "datetime.now() como padrão fica com o horário da importação"),
    "igualdade-float": ("loja/caixa.py", "def quitado", "return sum(pagamentos) == total",
                        "igualdade exata de dinheiro em float"),
    "sem-hash": ("loja/caixa.py", "class Cliente", "return list(set(clientes))",
                 "__eq__ sem __hash__: set falha com TypeError"),
    "copia-rasa": ("loja/caixa.py", "def com_acrescimo", "return nova",
                   "cópia rasa: altera a configuração original"),
    "zip-corta": ("loja/caixa.py", "def confere_entrega", "return all(i.quantidade == q",
                  "zip ignora item sem entrega e aceita entrega incompleta"),
    "livro-sobrescrito": ("loja/caixa.py", "def registra_venda", "livro.write(",
                          'modo "w" apaga as vendas anteriores'),
}


def monta():
    """Repositório pronto e o gabarito {nome: {arquivo, de, ate, defeito}}."""
    mudanca = {"loja/precos.py": PRECOS, "loja/estoque.py": ESTOQUE, "loja/relatorio.py": RELATORIO,
               "loja/caixa.py": CAIXA}
    raiz = repositorio("revisor", BASE, mudanca)
    gabarito = {}
    for nome, (arquivo, de, ate, defeito) in DEFEITOS.items():
        texto = mudanca.get(arquivo) or BASE[arquivo]
        gabarito[nome] = {"arquivo": arquivo, "defeito": defeito,
                          "de": linha_de(texto, de) if de else 1,
                          "ate": linha_de_apos(texto, ate, linha_de(texto, de)) if de else len(texto.splitlines())}
    return raiz, gabarito


def linha_de_apos(texto, trecho, inicio):
    for n, linha in enumerate(texto.splitlines(), 1):
        if n >= inicio and trecho in linha:
            return n
    raise SystemExit(f"gabarito: trecho não achado depois da linha {inicio}: {trecho}")


def pedido(raiz):
    diff = git(raiz, "diff", "main...HEAD")
    return ("Ângulo 1 (linha a linha: o hunk e a função ao redor). Revise o diff abaixo, da branch atual contra "
            "main. O repositório está na pasta atual. Não há CI nem testes.\n\n```diff\n" + diff + "```\n")
