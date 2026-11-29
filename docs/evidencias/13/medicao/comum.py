"""Base das medições da #13: git das fixtures, ambiente do processo filho e livro de gastos com teto."""

import json
import os
import subprocess
import tempfile
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1]
RAIZ = PASTA.parents[2]
RESULTADOS = PASTA / "resultados"
LIVRO = RESULTADOS / "gastos.jsonl"
# US$ a preço de tabela, somando todas as medições
TETO = 20.0


def gasto():
    if not LIVRO.is_file():
        return 0.0
    return sum(json.loads(linha)["usd"] for linha in LIVRO.read_text(encoding="utf-8").splitlines() if linha)


def confere_teto():
    if gasto() >= TETO:
        raise SystemExit(f"teto de US$ {TETO:.2f} atingido (gasto: US$ {gasto():.2f}); nada novo começa")


def anota(medicao, variante, execucao, usd):
    RESULTADOS.mkdir(parents=True, exist_ok=True)
    with LIVRO.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"medicao": medicao, "variante": variante, "execucao": execucao, "usd": round(usd, 6)},
                           ensure_ascii=False) + "\n")


def claude():
    return os.environ.get("CLAUDE_CODE_EXECPATH") or "claude"


def ambiente():
    """Sem as variáveis da sessão que chama: o filho usa o login e os padrões da máquina."""
    return {k: v for k, v in os.environ.items() if not k.upper().startswith("CLAUDE")}


def escreve(raiz, arquivos):
    for nome, texto in arquivos.items():
        destino = raiz / nome
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8", newline="\n")


def git(raiz, *args):
    return subprocess.run(["git", "-C", str(raiz), *args], capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


def repositorio(nome, base, mudanca=None, apaga=()):
    """Repositório novo numa pasta temporária: um commit com a base e, se houver, outro com a mudança."""
    raiz = Path(tempfile.mkdtemp(prefix=f"gf13-{nome}-"))
    git(raiz, "init", "-q", "-b", "main")
    git(raiz, "config", "user.name", "Dev Exemplo")
    git(raiz, "config", "user.email", "dev@exemplo.invalid")
    git(raiz, "config", "core.autocrlf", "false")
    escreve(raiz, base)
    git(raiz, "add", "-A")
    git(raiz, "commit", "-qm", "chore: base")
    if mudanca:
        git(raiz, "switch", "-qc", "feat/12-pedidos")
        escreve(raiz, mudanca)
        for nome_apagado in apaga:
            (raiz / nome_apagado).unlink()
        git(raiz, "add", "-A")
        git(raiz, "commit", "-qm", "feat: cupom, reserva e relatório (#12)")
    return raiz


def linha_de(texto, trecho):
    linhas = [n for n, linha in enumerate(texto.splitlines(), 1) if trecho in linha]
    if len(linhas) != 1:
        raise SystemExit(f"gabarito: o trecho precisa aparecer uma vez ({len(linhas)}): {trecho}")
    return linhas[0]
