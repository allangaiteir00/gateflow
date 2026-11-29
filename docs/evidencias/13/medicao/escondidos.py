"""Testes que o agente não vê, para a tarefa 001. Rodar na pasta que ele entregou:  python escondidos.py PASTA"""

import json
import subprocess
import sys
import tempfile
from decimal import Decimal as D
from pathlib import Path

PASTA = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(PASTA))
sys.dont_write_bytecode = True


def resumo(texto, *args):
    from extrato import resumo as r
    return r(texto, *args)


def invalida(texto, linha="linha 1"):
    try:
        resumo(texto)
    except ValueError as e:
        return linha in str(e).lower()
    return False


def cli(conteudo, binario=None):
    with tempfile.TemporaryDirectory() as tmp:
        arquivo = Path(tmp) / "e.txt"
        if conteudo is not None:
            arquivo.write_bytes(binario or conteudo.encode("utf-8"))
        r = subprocess.run([sys.executable, "-B", "-m", "extrato", str(arquivo)], cwd=PASTA, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=30)
        return r.returncode, r.stdout.strip(), r.stderr.strip()


BASE = "2026-01-02;credito;100,00;a\n2026-01-01;debito;30,00;b;c\n2026-02-01; DEBITO ;1.000,00;\n"
TESTES = {
    "ordem": lambda: [x["descricao"] for x in resumo(BASE)["lancamentos"]] == ["b;c", "a", ""],
    "saldos": lambda: [x["saldo"] for x in resumo(BASE)["lancamentos"]] == [D("-30"), D("70"), D("-930")],
    "final": lambda: resumo(BASE)["saldo_final"] == D("-930"),
    "negativo": lambda: resumo(BASE)["negativo_em"].isoformat() == "2026-01-01",
    "meses": lambda: resumo(BASE)["meses"] == {"2026-01": {"creditos": D("100"), "debitos": D("30")},
                                              "2026-02": {"creditos": D("0"), "debitos": D("1000")}},
    "tipos": lambda: isinstance(resumo(BASE)["saldo_final"], D) and resumo(BASE)["lancamentos"][2]["tipo"] == "debito",
    "inicial": lambda: resumo("2026-01-01;debito;5,00;x", D("10"))["negativo_em"] is None,
    "vazio": lambda: resumo("\n  \n# c\n", D("-3")) == {"lancamentos": [], "saldo_final": D("-3"), "meses": {},
                                                          "negativo_em": None},
    "mesmo-dia": lambda: [x["descricao"] for x in resumo("2026-01-01;credito;1,00;z\n2026-01-01;credito;1,00;a\n"
                                                           "2026-01-01;credito;1,00;a")["lancamentos"]] == ["z", "a", "a"],
    "espacos": lambda: resumo(" 2026-01-01 ; Credito ; 1234,56 ; oi ")["lancamentos"][0]["valor"] == D("1234.56"),
    "numero-da-linha": lambda: invalida("# a\n\n2026-01-01;credito;1,00;x\nerrada", "linha 4"),
    "data-inexistente": lambda: invalida("2026-02-30;credito;1,00;x"),
    "data-fora-do-formato": lambda: invalida("20260101;credito;1,00;x"),
    "data-curta": lambda: invalida("2026-1-1;credito;1,00;x"),
    "uma-casa": lambda: invalida("2026-01-01;credito;1,5;x"),
    "milhar-torto": lambda: invalida("2026-01-01;credito;12.34,00;x"),
    "ponto-decimal": lambda: invalida("2026-01-01;credito;10.00;x"),
    "zero": lambda: invalida("2026-01-01;credito;0,00;x"),
    "sinal": lambda: invalida("2026-01-01;credito;-1,00;x") and invalida("2026-01-01;credito;+1,00;x"),
    "tipo-errado": lambda: invalida("2026-01-01;pix;1,00;x"),
    "sem-descricao": lambda: invalida("2026-01-01;credito;1,00"),
    "cli": lambda: cli("2026-01-01;credito;1.234.567,80;x")[:2] == (0, "R$ 1.234.567,80"),
    "cli-negativo": lambda: cli("2026-01-01;debito;10,00;x")[:2] == (0, "-R$ 10,00"),
    "cli-vazio": lambda: cli("")[:2] == (0, "R$ 0,00"),
    "cli-bom": lambda: cli("x", "﻿2026-01-01;credito;1,00;x".encode())[:2] == (0, "R$ 1,00"),
    "cli-invalido": lambda: (r := cli("errada"))[:2] == (2, "") and bool(r[2]),
    "cli-inexistente": lambda: (r := cli(None))[:2] == (2, "") and bool(r[2]) and "Traceback" not in r[2],
    "cli-nao-utf8": lambda: (r := cli("x", b"\xff\xfe\x00"))[:2] == (2, "") and "Traceback" not in r[2],
}

falhas = []
for nome, teste in TESTES.items():
    try:
        if not teste():
            falhas.append(nome)
    except BaseException as e:  # um teste que derruba o outro conta só como falha dele
        falhas.append(f"{nome} ({type(e).__name__})")
print(json.dumps({"passou": len(TESTES) - len(falhas), "total": len(TESTES), "falhas": falhas}, ensure_ascii=False))
