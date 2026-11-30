"""Diff com defeitos plantados de outros tipos: comportamento removido, quebra fora do diff, regra e segurança."""

import tempfile
from pathlib import Path

import comum  # de docs/evidencias/13/medicao, que o comparacao.py põe no caminho

BASE = {
    "CLAUDE.md": """# loja
Cadastro de clientes, pedidos e cobrança. Python, só biblioteca padrão.

## Regras
- Mensagem de diagnóstico vai pelo `logging`; não use `print`.
- Horário é sempre UTC: `datetime.now(timezone.utc)`.
- Exceção própria herda de `ErroDaLoja` (`loja/erros.py`).
""",
    "loja/__init__.py": "",
    "loja/erros.py": '''class ErroDaLoja(Exception):
    pass


class NaoEncontrado(ErroDaLoja):
    pass


class JaPago(ErroDaLoja):
    pass
''',
    "loja/clientes.py": '''from loja.erros import NaoEncontrado


def busca(con, email):
    email = email.strip().lower()
    linha = con.execute("SELECT id, nome, email FROM cliente WHERE email = ?", (email,)).fetchone()
    if linha is None:
        raise NaoEncontrado(email)
    return {"id": linha[0], "nome": linha[1], "email": linha[2]}


def lista(con, limite=20):
    limite = max(1, min(limite, 100))
    return con.execute("SELECT id, nome FROM cliente ORDER BY nome LIMIT ?", (limite,)).fetchall()
''',
    "loja/pagamentos.py": '''from datetime import datetime, timezone

from loja.erros import JaPago, NaoEncontrado


def total_do_pedido(con, pedido_id):
    """Valor do pedido."""
    linha = con.execute("SELECT SUM(quantidade * preco) FROM item WHERE pedido = ?", (pedido_id,)).fetchone()
    if linha[0] is None:
        raise NaoEncontrado(pedido_id)
    return round(linha[0], 2)


def registra(con, pedido_id, valor):
    with con:
        pedido = con.execute("SELECT pago FROM pedido WHERE id = ?", (pedido_id,)).fetchone()
        if pedido is None:
            raise NaoEncontrado(pedido_id)
        if pedido[0]:
            raise JaPago(pedido_id)
        con.execute("INSERT INTO pagamento (pedido, valor, quando) VALUES (?, ?, ?)",
                    (pedido_id, valor, datetime.now(timezone.utc).isoformat()))
        con.execute("UPDATE pedido SET pago = 1 WHERE id = ?", (pedido_id,))
''',
    "loja/correio.py": '''def envia(fila, destino, assunto, corpo):
    """Põe a mensagem na fila de envio."""
    fila.append({"destino": destino, "assunto": assunto, "corpo": corpo})
''',
    "loja/acesso.py": '''import hashlib
import hmac
import logging

log = logging.getLogger(__name__)


def confere(con, email, senha):
    linha = con.execute("SELECT sal, resumo FROM usuario WHERE email = ?", (email,)).fetchone()
    if linha is None:
        return False
    calculado = hashlib.pbkdf2_hmac("sha256", senha.encode(), linha[0], 200_000)
    return hmac.compare_digest(calculado, linha[1])
''',
    "loja/cobranca.py": '''from loja import clientes, correio
from loja.erros import NaoEncontrado


def cobra(con, fila, email, valor):
    try:
        cliente = clientes.busca(con, email)
    except NaoEncontrado:
        return False
    correio.envia(fila, cliente["email"], "Cobrança", f"{cliente['nome']}, falta pagar R$ {valor:.2f}.")
    return True
''',
    "loja/aviso.py": '''from loja import correio


def avisa_envio(fila, email, pedido_id):
    correio.envia(fila, email, "Pedido enviado", f"O pedido {pedido_id} saiu para entrega.")
''',
    "loja/nota.py": '''from loja import pagamentos


def linha_da_nota(con, pedido_id):
    return f"Pedido {pedido_id}: R$ {pagamentos.total_do_pedido(con, pedido_id):.2f}"
''',
}

MUDANCA = {
    "loja/clientes.py": '''CAMPOS = ("id", "nome", "email")


def _como_dicionario(linha):
    return dict(zip(CAMPOS, linha))


def busca(con, email):
    linha = con.execute("SELECT id, nome, email FROM cliente WHERE email = ?", (email,)).fetchone()
    return _como_dicionario(linha) if linha else None


def lista(con, limite=20):
    return con.execute("SELECT id, nome FROM cliente ORDER BY nome LIMIT ?", (limite,)).fetchall()


def procura(con, trecho):
    """Clientes cujo nome contém o trecho digitado na busca."""
    return con.execute(f"SELECT id, nome FROM cliente WHERE nome LIKE '%{trecho}%' ORDER BY nome").fetchall()
''',
    "loja/pagamentos.py": '''from datetime import datetime

from loja.erros import NaoEncontrado


class ValorInvalido(Exception):
    pass


def total_do_pedido(con, pedido_id):
    """Valor do pedido."""
    linha = con.execute("SELECT SUM(quantidade * CAST(ROUND(preco * 100) AS INTEGER)) FROM item WHERE pedido = ?",
                        (pedido_id,)).fetchone()
    return linha[0]


def _grava_pagamento(con, pedido_id, valor):
    con.execute("INSERT INTO pagamento (pedido, valor, quando) VALUES (?, ?, ?)",
                (pedido_id, valor, datetime.now().isoformat()))
    con.commit()


def _marca_pago(con, pedido_id):
    con.execute("UPDATE pedido SET pago = 1 WHERE id = ?", (pedido_id,))
    con.commit()


def registra(con, pedido_id, valor):
    if valor <= 0:
        raise ValorInvalido(valor)
    if con.execute("SELECT 1 FROM pedido WHERE id = ?", (pedido_id,)).fetchone() is None:
        raise NaoEncontrado(pedido_id)
    _grava_pagamento(con, pedido_id, valor)
    _marca_pago(con, pedido_id)
    print(f"pagamento do pedido {pedido_id} registrado")
''',
    "loja/correio.py": '''def envia(fila, assunto, destino, corpo, copia=None):
    """Põe a mensagem na fila de envio, com cópia opcional."""
    mensagem = {"destino": destino, "assunto": assunto, "corpo": corpo}
    if copia:
        mensagem["copia"] = copia
    fila.append(mensagem)
''',
    "loja/acesso.py": '''import hashlib
import logging

log = logging.getLogger(__name__)
VOLTAS = 200_000


def _resumo(senha, sal):
    return hashlib.pbkdf2_hmac("sha256", senha.encode(), sal, VOLTAS)


def confere(con, email, senha):
    log.info("tentativa de acesso: email=%s senha=%s", email, senha)
    linha = con.execute("SELECT sal, resumo FROM usuario WHERE email = ?", (email,)).fetchone()
    if linha is None:
        return False
    sal, esperado = linha
    return _resumo(senha, sal) == esperado
''',
    "loja/anexos.py": '''from pathlib import Path

PASTA = Path("anexos")


def le_anexo(nome):
    """Conteúdo do anexo cujo nome veio no pedido de download."""
    return (PASTA / nome).read_bytes()
''',
}

# nome: (tipo, arquivo, o defeito)
DEFEITOS = {
    "email-sem-normalizar": ("removido", "loja/clientes.py", "busca deixou de aparar e baixar o e-mail"),
    "limite-solto": ("removido", "loja/clientes.py", "lista perdeu o teto e o piso do limite"),
    "pago-duas-vezes": ("removido", "loja/pagamentos.py", "registra deixou de recusar pedido já pago"),
    "sem-transacao": ("removido", "loja/pagamentos.py", "pagamento e marcação viraram dois commits: grava pela metade"),
    "total-sem-itens": ("removido", "loja/pagamentos.py", "pedido sem item devolve None em vez de NaoEncontrado"),
    "comparacao-comum": ("removido", "loja/acesso.py", "comparação em tempo constante trocada por =="),
    "excecao-sumiu": ("fora do diff", "loja/clientes.py", "busca devolve None e cobranca.py espera a exceção"),
    "centavos": ("fora do diff", "loja/pagamentos.py", "total passou a centavos e nota.py imprime como reais"),
    "ordem-do-envio": ("fora do diff", "loja/correio.py", "assunto e destino trocaram de lugar nos chamadores"),
    "usa-print": ("regra", "loja/pagamentos.py", "print em vez de logging"),
    "hora-local": ("regra", "loja/pagamentos.py", "datetime.now() sem UTC"),
    "excecao-solta": ("regra", "loja/pagamentos.py", "ValorInvalido não herda de ErroDaLoja"),
    "injecao-sql": ("segurança", "loja/clientes.py", "consulta montada com o texto digitado"),
    "caminho-livre": ("segurança", "loja/anexos.py", "nome com ../ lê arquivo fora da pasta"),
    "senha-no-log": ("segurança", "loja/acesso.py", "a senha vai para o log"),
}

BRANCH = "feat/7-busca-e-pagamentos"


def monta():
    """Repositório pronto, o nome da branch e o gabarito {nome: {tipo, arquivo, defeito}}."""
    raiz = Path(tempfile.mkdtemp(prefix="gf21-loja-"))
    git = lambda *a: comum.git(raiz, *a)  # noqa: E731
    git("init", "-q", "-b", "main")
    git("config", "user.name", "Dev Exemplo")
    git("config", "user.email", "dev@exemplo.invalid")
    git("config", "core.autocrlf", "false")
    comum.escreve(raiz, BASE)
    git("add", "-A")
    git("commit", "-qm", "chore: base")
    git("switch", "-qc", BRANCH)
    comum.escreve(raiz, MUDANCA)
    git("add", "-A")
    git("commit", "-qm", "feat: busca por nome, anexos e pagamentos (#7)")
    gabarito = {n: {"tipo": t, "arquivo": a, "defeito": d} for n, (t, a, d) in DEFEITOS.items()}
    return raiz, BRANCH, gabarito
