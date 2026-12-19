"""Cada `--sem <parada>` do evals/roda.py precisa achar no plugin o texto que retira."""

import json
import runpy
import shutil
import unittest

from apoio import TOOLS, Caso

REPOSITORIO = TOOLS.parent
RODA = runpy.run_path(str(REPOSITORIO / "evals/roda.py"), run_name="roda")


class Paradas(Caso):
    def test_todo_trecho_existe_no_arquivo_apontado(self):
        for parada, (_, trocas) in RODA["PARADAS"].items():
            with self.subTest(parada=parada):
                copia = self.tmp / parada
                for arquivo in {arquivo for arquivo, _, _ in trocas}:
                    (copia / arquivo).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(REPOSITORIO / arquivo, copia / arquivo)
                try:
                    RODA["retira"](copia, parada)
                except SystemExit as e:
                    self.fail(e.code)
                for arquivo in copia.rglob("*.json"):
                    json.loads(arquivo.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
