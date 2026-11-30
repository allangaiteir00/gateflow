"""Confere, pelo local, quais defeitos plantados da #13 têm achado próprio em cada relatório da fixture.

  python docs/evidencias/12/medicao/confere.py

O local sozinho não conta: o que sobra (e uma amostra dos que casam) se confere lendo o relatório.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
AQUI = Path(__file__).resolve().parent
REPO = Path(subprocess.run(["git", "-C", str(AQUI), "rev-parse", "--show-toplevel"], capture_output=True, text=True,
                           check=True).stdout.strip())
GABARITO = json.loads((REPO / "docs/evidencias/13/resultados/revisor.json").read_text(encoding="utf-8"))["gabarito"]
ACHADO = re.compile(r"^ACHADO \S+ · \S+ · (\S+?):(\d+)", re.M)

for relatorio in sorted((AQUI.parent / "resultados").glob("defeitos-*.md")):
    locais = [(arquivo, int(linha)) for arquivo, linha in ACHADO.findall(relatorio.read_text(encoding="utf-8"))]
    sem = [nome for nome, d in GABARITO.items()
           if not any(a == d["arquivo"] and d["de"] <= n <= d["ate"] for a, n in locais)]
    print(f"{relatorio.stem}: {len(locais)} achados | {len(GABARITO) - len(sem)} de {len(GABARITO)} com achado no "
          f"local | sem: {', '.join(sem) or 'nenhum'}")
