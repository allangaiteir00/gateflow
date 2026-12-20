"""Quem usava o nome antigo não perde dados: tools/dados.py."""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
with tempfile.TemporaryDirectory() as casa, mock.patch.object(Path, "home", return_value=Path(casa)):
    import dados  # noqa: E402  (importar copia os dados: aqui, de uma casa vazia)


class Dados(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.raiz = Path(temporaria.name)

    def escreve(self, nome, texto, quando):
        arquivo = self.raiz / nome
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(texto, encoding="utf-8")
        os.utime(arquivo, (quando, quando))
        return arquivo

    def test_copia_e_nao_mexe_na_antiga(self):
        antigo = self.escreve("velha/sub/historico.jsonl", "a", 1000)
        dados.copia(self.raiz / "velha", self.raiz / "nova")
        self.assertEqual((self.raiz / "nova/sub/historico.jsonl").read_text(encoding="utf-8"), "a")
        self.assertEqual(antigo.read_text(encoding="utf-8"), "a")

    def test_antiga_mais_nova_passa_e_nova_mais_nova_fica(self):
        self.escreve("velha/h", "veio depois", 2000)
        self.escreve("nova/h", "antes", 1000)
        self.escreve("velha/r", "velho", 1000)
        self.escreve("nova/r", "do yuni", 2000)
        dados.copia(self.raiz / "velha", self.raiz / "nova")
        self.assertEqual((self.raiz / "nova/h").read_text(encoding="utf-8"), "veio depois")
        self.assertEqual((self.raiz / "nova/r").read_text(encoding="utf-8"), "do yuni")

    def test_fila_do_git_so_na_primeira_vez(self):
        self.escreve("gateflow/filas/a/gerente.json", "{}", 1000)
        nova = dados.pasta_do_git(self.raiz)
        arquivo = nova / "filas/a/gerente.json"
        self.assertTrue(arquivo.is_file())
        arquivo.unlink()
        dados.pasta_do_git(self.raiz)
        self.assertFalse(arquivo.exists())

    def test_variaveis_antigas_valem_e_a_nova_ganha(self):
        ambiente = {"GATEFLOW_ENVIO": "a:1", "GATEFLOW_PORTOES": "x", "GATEFLOW_HELLO": "velha", "YUNI_HELLO": "nova"}
        dados.variaveis(ambiente)
        self.assertEqual((ambiente["YUNI_SEND"], ambiente["YUNI_GATES"], ambiente["YUNI_HELLO"]), ("a:1", "x", "nova"))


if __name__ == "__main__":
    unittest.main()
