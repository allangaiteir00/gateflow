"""Confirmação pelo Windows Hello: só a resposta "confirmado" do Windows vale; o resto é recusa."""

import base64
import subprocess
import sys
import unittest
from unittest import mock

from apoio import TOOLS

sys.path.insert(0, str(TOOLS))
import hello  # noqa: E402  (é módulo, sem linha de comando: o comando que o usa é testado em test_gerente.py)

SIM = "gateflow-hello disponibilidade=Available\r\ngateflow-hello resultado="


class Confirma(unittest.TestCase):
    def pede(self, saida="", codigo=0, erro=None, windows=True):
        """(resultado de `confirma` com o PowerShell falso, chamadas feitas a ele)."""
        feito = subprocess.CompletedProcess([], codigo, saida.encode("utf-8"), b"")
        with mock.patch.object(hello, "no_windows", return_value=windows), \
                mock.patch.object(hello, "powershell", return_value="powershell-falso"), \
                mock.patch("subprocess.run", side_effect=erro, return_value=feito) as roda:
            return hello.confirma("liberar a tarefa #2\nbranch  feat/2-algo", 7), roda.call_args_list

    def test_so_a_resposta_verificada_confirma(self):
        self.assertEqual(self.pede(SIM + "Verified\r\n")[0], hello.CONFIRMADO)

    def test_o_que_nao_e_confirmacao_e_recusa(self):
        casos = (
            (SIM + "Canceled", hello.CANCELADO), (SIM + "SemResposta", hello.SEM_RESPOSTA),
            (SIM + "DeviceBusy", hello.ERRO), (SIM + "RetriesExhausted", hello.ERRO),
            (SIM + "verified", hello.ERRO), (SIM + "Verified extra", hello.ERRO),
            ("gateflow-hello disponibilidade=DeviceNotPresent", hello.INDISPONIVEL),
            ("gateflow-hello disponibilidade=NotConfiguredForUser", hello.INDISPONIVEL),
            ("gateflow-hello disponibilidade=DisabledByPolicy", hello.INDISPONIVEL),
            ("gateflow-hello disponibilidade=SemResposta", hello.SEM_RESPOSTA),
            ("gateflow-hello erro", hello.ERRO), ("", hello.ERRO), ("Verified", hello.ERRO),
            ("gateflow-hello resultado=Verified", hello.ERRO),  # sem a linha da disponibilidade
            ("gateflow-hello disponibilidade=Available", hello.ERRO),
            (SIM + "Canceled\r\ngateflow-hello resultado=Verified", hello.ERRO),
            ("aviso do PowerShell\r\n" + SIM + "Verified", hello.ERRO),
        )
        for saida, esperado in casos:
            with self.subTest(saida):
                self.assertEqual(self.pede(saida)[0], esperado)

    def test_falha_do_processo_e_recusa(self):
        self.assertEqual(self.pede(SIM + "Verified", codigo=1)[0], hello.ERRO)
        self.assertEqual(self.pede(erro=OSError("sem powershell"))[0], hello.ERRO)
        self.assertEqual(self.pede(erro=subprocess.TimeoutExpired("powershell", 37))[0], hello.SEM_RESPOSTA)

    def test_fora_do_windows_nao_ha_confirmacao_nem_processo(self):
        resultado, chamadas = self.pede(SIM + "Verified", windows=False)
        self.assertEqual((resultado, chamadas), (hello.INDISPONIVEL, []))

    def test_o_texto_vai_pela_entrada_e_nao_pelo_comando(self):
        _, (chamada,) = self.pede(SIM + "Verified")
        comando, opcoes = chamada.args[0], chamada.kwargs
        self.assertEqual(comando[0], "powershell-falso")
        self.assertNotIn("feat/2-algo", " ".join(comando))
        texto, prazo = opcoes["input"].decode("ascii").split()
        self.assertEqual(base64.b64decode(texto).decode("utf-8"), "liberar a tarefa #2 branch feat/2-algo")
        self.assertEqual((prazo, opcoes["timeout"]), ("7", 7 + hello.FOLGA))

    def test_texto_que_nao_cabe_e_recusado_sem_janela(self):
        feito = subprocess.CompletedProcess([], 0, (SIM + "Verified").encode(), b"")
        with mock.patch.object(hello, "no_windows", return_value=True), \
                mock.patch.object(hello, "powershell", return_value="powershell-falso"), \
                mock.patch("subprocess.run", return_value=feito) as roda:
            for texto in ("x" * (hello.TEXTO + 1), "", "  \n "):
                self.assertEqual(hello.confirma(texto), hello.ERRO)
            self.assertEqual(roda.call_args_list, [])
            self.assertEqual(hello.confirma("x" * hello.TEXTO), hello.CONFIRMADO)

    def test_nenhuma_variavel_muda_a_resposta(self):
        with mock.patch.dict("os.environ", {"GATEFLOW_ENVIO": "2:feat/2-algo:develop", "GATEFLOW_PORTOES": "0",
                                            "GATEFLOW_HELLO": "confirmado"}):
            self.assertEqual(self.pede(SIM + "Canceled")[0], hello.CANCELADO)


if __name__ == "__main__":
    unittest.main()
