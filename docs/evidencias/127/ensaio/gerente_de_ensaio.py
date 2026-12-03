"""Gerente de ensaio: no lugar do `tools/gerente.py`, devolve as saídas de `roteiro.json`, uma a cada
`acompanha`. Não abre tarefa, não lê o GitHub nem o git."""
import json
import sys
import time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
aqui = Path(__file__).resolve().parent
saidas = json.loads((aqui / "roteiro.json").read_text(encoding="utf-8"))
passo = aqui / "passo.txt"
k = int(passo.read_text(encoding="utf-8")) if passo.exists() else 0
pedido = sys.argv[1:]
with (aqui / "chamadas.log").open("a", encoding="utf-8") as registro:
    registro.write(" ".join(pedido) + "\n")
if pedido[:1] == ["acompanha"]:
    if k + 1 >= len(saidas):
        print("recusado: o roteiro do ensaio acabou")
        sys.exit(1)
    time.sleep(5)
    k += 1
    passo.write_text(str(k), encoding="utf-8")
elif pedido:
    print("recusado: o ensaio só tem o `acompanha`")
    sys.exit(1)
print(saidas[k])
