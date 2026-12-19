"""Escolha do interpretador nos hooks: `python` quebrado (atalho da Microsoft Store) não cala o portão nem a retomada."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from apoio import REPOSITORIO, Caso, shells

HOOKS = json.loads((REPOSITORIO / "hooks/hooks.json").read_text(encoding="utf-8"))
SESSAO = HOOKS["hooks"]["SessionStart"][0]["hooks"][0]["command"]
PORTAO = HOOKS["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
REAL = Path(sys.executable).as_posix()


class Escolha(Caso):
    def atalhos(self, *funcionam):
        """Pasta com `python`, `python3` e `py`: os de `funcionam` rodam o Python de verdade; os outros saem com 49."""
        pasta = self.tmp / "bin"
        pasta.mkdir()
        for nome in ("python", "python3", "py"):
            ok = nome in funcionam
            sh = f'echo {nome} >> "$MARCA"\n' + (f'{"shift; " if nome == "py" else ""}exec "{REAL}" "$@"\n' if ok else "exit 49\n")
            (pasta / nome).write_text("#!/bin/sh\n" + sh, newline="\n")
            (pasta / nome).chmod(0o755)
            cmd = f"@echo {nome}>>\"%MARCA%\"\r\n" + (f'@"{REAL}" {"%2 %3 %4 %5" if nome == "py" else "%*"}\r\n' if ok else "@exit /b 49\r\n")
            (pasta / f"{nome}.cmd").write_text(cmd, newline="")
        self.marca = self.tmp / "marca.txt"
        return {**os.environ, "PATH": str(pasta), "MARCA": str(self.marca)}

    def roda(self, comando, env, entrada=b"{}"):
        marcas = []
        for nome, linha in shells(comando, REPOSITORIO).items():
            with self.subTest(nome):
                self.marca.unlink(missing_ok=True)
                r = subprocess.run(linha, input=entrada, capture_output=True, cwd=self.tmp, timeout=60, env=env)
                marcas.append((nome, r, self.marca.read_text().split() if self.marca.exists() else []))
        self.assertTrue(marcas, "nenhum shell disponível")
        return marcas

    def test_python_quebrado_cai_para_o_proximo_que_serve(self):
        env = self.atalhos("py")
        for comando in (SESSAO, PORTAO):
            for nome, r, usados in self.roda(comando, env):
                with self.subTest(nome):
                    self.assertEqual(usados, ["python", "python3", "py"])
                    self.assertEqual((r.returncode, r.stdout), (0, b""))

    def test_python_normal_roda_uma_vez_so(self):
        env = self.atalhos("python", "python3", "py")
        for comando in (SESSAO, PORTAO):
            for nome, r, usados in self.roda(comando, env):
                with self.subTest(nome):
                    self.assertEqual((usados, r.returncode, r.stdout), (["python"], 0, b""))

    def test_sem_nenhum_python_a_retomada_avisa_uma_vez_e_o_portao_fica_quieto(self):
        env = self.atalhos()
        for nome, r, usados in self.roda(SESSAO, env):
            with self.subTest(nome):
                self.assertEqual((usados, r.returncode), (["python", "python3", "py"], 0))
                aviso = json.loads(r.stdout.decode())["systemMessage"]
                self.assertIn("nenhum Python funcionou", aviso)
                self.assertIn("portão", aviso)
        for nome, r, usados in self.roda(PORTAO, env):
            with self.subTest(nome):
                self.assertEqual((r.returncode, r.stdout), (0, b""))


if __name__ == "__main__":
    unittest.main()
