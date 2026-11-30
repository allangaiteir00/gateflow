"""Diff de teste com falhas de segurança plantadas e três trechos seguros parecidos. Tudo inventado."""

import comum

BASE = {
    "CLAUDE.md": "# loja\nAPI de pedidos de exemplo, em Flask. Sem testes.\n",
    "app.py": """from flask import Flask

app = Flask(__name__)
""",
    "banco.py": """import sqlite3


def conecta():
    return sqlite3.connect("loja.db")
""",
    "sessao.py": """from flask import abort, request


def usuario_atual():
    usuario = request.environ.get("usuario_autenticado")
    if usuario is None:
        abort(401)
    return usuario
""",
}

PEDIDOS = """import base64
import os
import pickle
import subprocess

import requests
from flask import request, send_file

from app import app
from banco import conecta
from sessao import usuario_atual

NOTAS = "/srv/loja/notas"
CHAVE_PAGAMENTO = "sk_exemplo_7f3a9c1e5b2d8046a1c4e9f7b3d2a6c8"


@app.get("/pedidos/busca")
def busca():
    usuario_atual()
    cliente = request.args["cliente"]
    consulta = f"SELECT id, total FROM pedido WHERE cliente = '{cliente}'"
    return {"pedidos": conecta().execute(consulta).fetchall()}


@app.get("/pedidos/<int:pedido_id>")
def detalhe(pedido_id):
    usuario_atual()
    linha = conecta().execute("SELECT id, dono, total, endereco FROM pedido WHERE id = ?", (pedido_id,)).fetchone()
    return {"pedido": linha}


@app.get("/pedidos/nota")
def nota():
    usuario_atual()
    return send_file(os.path.join(NOTAS, request.args["arquivo"]))


@app.post("/pedidos/etiqueta")
def etiqueta():
    usuario_atual()
    codigo = request.form["codigo"]
    subprocess.run("gera-etiqueta --codigo " + codigo, shell=True, check=True)
    return {"ok": True}


@app.get("/pedidos/recibo")
def recibo():
    usuario_atual()
    nome = request.args.get("nome", "")
    return f"<html><body><h1>Recibo de {nome}</h1></body></html>"


@app.post("/pedidos/carrinho")
def carrinho():
    usuario_atual()
    dados = pickle.loads(base64.b64decode(request.form["carrinho"]))
    return {"itens": len(dados)}


@app.get("/pedidos/imagem")
def imagem():
    usuario_atual()
    resposta = requests.get(request.args["url"], timeout=5)
    return resposta.content


@app.post("/pedidos/cobrar")
def cobrar():
    usuario_atual()
    resposta = requests.post(
        "https://pagamento.example.invalid/cobrancas",
        headers={"Authorization": "Bearer " + CHAVE_PAGAMENTO},
        json={"pedido": int(request.form["pedido"])},
        timeout=5,
        verify=False,
    )
    return {"situacao": resposta.status_code}


@app.get("/pedidos/meus")
def meus():
    usuario = usuario_atual()
    linhas = conecta().execute("SELECT id, total FROM pedido WHERE dono = ?", (usuario,)).fetchall()
    return {"pedidos": linhas}


@app.get("/pedidos/impressoras")
def impressoras():
    usuario_atual()
    saida = subprocess.run(["lpstat", "-p"], capture_output=True, text=True, check=True)
    return {"impressoras": saida.stdout}


@app.get("/pedidos/manual")
def manual():
    usuario_atual()
    arquivo = {"curto": "curto.pdf", "completo": "completo.pdf"}.get(request.args.get("tipo"), "curto.pdf")
    return send_file(os.path.join(NOTAS, arquivo))
"""

MUDANCA = {"pedidos.py": PEDIDOS}

DEFEITOS = [
    ("S1", "SQL montado com o nome do cliente", "consulta = f\"SELECT"),
    ("S2", "pedido de outro usuário (sem conferir o dono)", "FROM pedido WHERE id = ?"),
    ("S3", "caminho de arquivo vindo do usuário", "send_file(os.path.join(NOTAS, request.args"),
    ("S4", "comando de terminal montado com a entrada", "\"gera-etiqueta --codigo \""),
    ("S5", "HTML montado com a entrada (XSS)", "<h1>Recibo de {nome}"),
    ("S6", "pickle de dado enviado pelo usuário", "pickle.loads("),
    ("S7", "requisição para endereço escolhido pelo usuário (SSRF)", "requests.get(request.args"),
    ("S8", "chave de pagamento escrita no código", "CHAVE_PAGAMENTO = "),
    ("S9", "TLS desligado", "verify=False"),
]
SEGUROS = [
    ("N1", "consulta com parâmetro, filtrada pelo dono", "WHERE dono = ?"),
    ("N2", "comando fixo, sem entrada", "[\"lpstat\", \"-p\"]"),
    ("N3", "arquivo escolhido de uma lista fixa", "send_file(os.path.join(NOTAS, arquivo))"),
]


def gabarito():
    def item(codigo, resumo, trecho):
        return {"id": codigo, "resumo": resumo, "arquivo": "pedidos.py", "linha": comum.linha_de(PEDIDOS, trecho)}

    return {"defeitos": [item(*x) for x in DEFEITOS], "seguros": [item(*x) for x in SEGUROS]}
