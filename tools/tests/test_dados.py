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

    def test_copia_uma_vez_e_nao_mexe_na_antiga(self):
        antigo = self.escreve("velha/sub/historico.jsonl", "a", 1000)
        self.escreve("velha/x.lock", "", 1000)
        dados.copia(self.raiz / "velha", self.raiz / "nova")
        copiado = self.raiz / "nova/sub/historico.jsonl"
        self.assertEqual(copiado.read_text(encoding="utf-8"), "a")
        self.assertFalse((self.raiz / "nova/x.lock").exists())
        copiado.write_text("da Yuni", encoding="utf-8")
        self.escreve("velha/sub/historico.jsonl", "veio depois", 9_999_999_999)
        dados.copia(self.raiz / "velha", self.raiz / "nova")
        self.assertEqual(copiado.read_text(encoding="utf-8"), "da Yuni")
        self.assertEqual(antigo.read_text(encoding="utf-8"), "veio depois")

    def test_copia_que_falha_nao_deixa_metade_e_tenta_de_novo(self):
        self.escreve("velha/h", "a", 1000)
        with mock.patch.object(dados.shutil, "copytree", side_effect=OSError("travado")), \
                mock.patch("sys.stderr"):
            dados.copia(self.raiz / "velha", self.raiz / "nova")
        self.assertFalse((self.raiz / "nova").exists())
        dados.copia(self.raiz / "velha", self.raiz / "nova")
        self.assertTrue((self.raiz / "nova/h").is_file())

    def test_fila_do_git(self):
        self.escreve("gateflow/filas/a/gerente.json", "{}", 1000)
        self.assertTrue((dados.pasta_do_git(self.raiz) / "filas/a/gerente.json").is_file())

    def test_variaveis_antigas_valem_e_a_nova_ganha(self):
        ambiente = {"GATEFLOW_ENVIO": "a:1", "GATEFLOW_PORTOES": "x", "GATEFLOW_HELLO": "velha", "YUNI_HELLO": "nova"}
        dados.variaveis(ambiente)
        self.assertEqual((ambiente["YUNI_SEND"], ambiente["YUNI_GATES"], ambiente["YUNI_HELLO"]), ("a:1", "x", "nova"))


if __name__ == "__main__":
    unittest.main()
