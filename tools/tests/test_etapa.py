"""A etapa da tarefa, gravada no cabeçalho do plano pelo etapa.py."""
import io
import json
import re
import runpy
import unittest
from unittest import mock

from apoio import REPOSITORIO, TOOLS, Caso

BRANCH = "feat/7-algo"
ETAPAS = ("Plano", "Código", "Testes", "Verificação", "Revisão", "Evidência", "Liberação")
PLANO = (f"# Plano da issue #7 · algo\n- Branch: {BRANCH}\n- Estado: 🔵 Coding\n- Parada pendente: nenhuma\n"
         "- Próximo passo: codar\n\n## Decisões\n- Etapa: isto é texto do plano, não o campo\n")


class CasoEtapa(Caso):
    def setUp(self):
        super().setUp()
        self.raiz = self.repo()
        self.git("switch", "-q", "-c", BRANCH, cwd=self.raiz)
        self.plano = self.escreve(self.raiz, "temp/plano-7.md", PLANO)

    def etapa(self, *args, codigo=0):
        r = self.roda("etapa.py", *args, cwd=self.raiz)
        self.assertEqual(r.codigo, codigo, r.saida)
        return r.saida

    def texto(self):
        return self.plano.read_bytes().decode("utf-8")

    def campos(self):
        cabecalho = self.texto().split("\n## ")[0]
        return dict(re.findall(r"(?m)^- (Etapas? ?\w*): (.*?)\r?$", cabecalho))


class Grava(CasoEtapa):
    def test_grava_a_etapa_no_cabecalho_logo_abaixo_do_estado_e_mantem_o_resto(self):
        self.assertEqual(self.etapa("Plano").strip(), "etapa: Plano")
        self.assertEqual(self.texto(), PLANO.replace(
            "- Estado: 🔵 Coding\n", "- Estado: 🔵 Coding\n- Etapa: Plano\n- Etapas puladas: nenhuma\n"))

    def test_a_lista_e_a_da_issue_na_ordem(self):
        self.assertEqual(runpy.run_path(str(TOOLS / "etapa.py"))["ETAPAS"], ETAPAS)
        for nome in ETAPAS:
            self.etapa(nome)
            self.assertEqual(self.campos(), {"Etapa": nome, "Etapas puladas": "nenhuma"})

    def test_nome_sem_acento_ou_em_outra_caixa_e_gravado_como_esta_na_lista(self):
        for dito, gravado in (("codigo", "Código"), ("VERIFICAÇÃO", "Verificação"), (" revisao ", "Revisão")):
            with self.subTest(dito):
                self.assertIn(f"etapa: {gravado}", self.etapa(dito))
                self.assertEqual(self.campos()["Etapa"], gravado)

    def test_nome_fora_da_lista_e_recusado_e_nada_e_gravado(self):
        self.etapa("Testes")
        antes = self.texto()
        for ruim in ("Coding", "Teste", "revisão local", "", "Plano, Código", "🔵 Coding"):
            with self.subTest(ruim):
                saida = self.etapa(ruim, codigo=1)
                self.assertIn(f'BLOQUEIO: "{ruim}" não é etapa', saida)
                self.assertIn(", ".join(ETAPAS), saida)
                self.assertEqual(self.texto(), antes)

    def test_plano_antigo_com_quebra_do_windows_e_sem_linha_final_continua_inteiro(self):
        self.plano.write_bytes(b"# Plano da issue #7\r\n- Branch: " + BRANCH.encode() + b"\r\n- Estado: Coding")
        self.etapa("Testes")
        self.assertEqual(self.plano.read_bytes().decode("utf-8"),
                         f"# Plano da issue #7\r\n- Branch: {BRANCH}\r\n- Estado: Coding\r\n- Etapa: Testes\r\n"
                         "- Etapas puladas: nenhuma\r\n")

    def test_campo_escrito_a_mao_em_negrito_e_trocado_e_nao_duplicado(self):
        self.plano.write_text(PLANO.replace("- Parada", "- **Etapa:** Plano (só na fila)\n- Parada"), encoding="utf-8")
        self.etapa("Código")
        self.assertEqual(self.texto().split("\n## ")[0].count("Etapa:"), 1)
        self.assertEqual(self.campos(), {"Etapa": "Código", "Etapas puladas": "nenhuma"})


class Puladas(CasoEtapa):
    def test_avancar_mais_de_uma_etapa_marca_as_do_meio(self):
        self.etapa("Plano")
        self.assertEqual(self.etapa("Verificação").strip(), "etapa: Verificação · puladas: Código, Testes")
        self.assertEqual(self.campos(), {"Etapa": "Verificação", "Etapas puladas": "Código, Testes"})
        self.etapa("Revisão")
        self.assertIn("puladas: Código, Testes, Evidência", self.etapa("Liberação"))

    def test_a_primeira_etapa_de_um_plano_sem_etapa_nao_marca_nenhuma(self):
        self.assertEqual(self.etapa("Revisão").strip(), "etapa: Revisão")
        self.assertEqual(self.campos()["Etapas puladas"], "nenhuma")

    def test_etapa_de_fora_da_lista_escrita_a_mao_vale_como_nenhuma(self):
        self.plano.write_text(PLANO.replace("- Parada", "- Etapa: programando\n- Parada"), encoding="utf-8")
        self.assertEqual(self.etapa("Revisão").strip(), "etapa: Revisão")

    def test_voltar_limpa_a_marca_da_etapa_em_diante_e_guarda_as_de_antes(self):
        self.etapa("Plano")
        self.etapa("Testes")  # pulou Código
        self.etapa("Evidência")  # pulou Verificação e Revisão
        self.assertEqual(self.campos()["Etapas puladas"], "Código, Verificação, Revisão")
        self.etapa("Testes")
        self.assertEqual(self.campos()["Etapas puladas"], "Código")
        self.etapa("Verificação")
        self.etapa("Evidência")
        self.assertEqual(self.campos()["Etapas puladas"], "Código, Revisão")

    def test_entrar_na_etapa_pulada_tira_a_marca_dela(self):
        self.etapa("Plano")
        self.etapa("Testes")
        self.etapa("Código")
        self.assertEqual(self.campos(), {"Etapa": "Código", "Etapas puladas": "nenhuma"})

    def test_repetir_a_etapa_nao_muda_as_puladas(self):
        self.etapa("Plano")
        self.etapa("Testes")
        self.etapa("Testes")
        self.assertEqual(self.campos(), {"Etapa": "Testes", "Etapas puladas": "Código"})


class Plano(CasoEtapa):
    def test_sem_plano_da_tarefa_recusa(self):
        self.plano.unlink()
        self.assertIn("BLOQUEIO: não achei o plano", self.etapa("Testes", codigo=1))

    def test_com_dois_planos_vale_o_da_branch_atual(self):
        outro = self.escreve(self.raiz, "temp/plano-8.md", PLANO.replace(BRANCH, "feat/8-outra"))
        self.etapa("Testes")
        self.assertIn("- Etapa: Testes", self.texto())
        self.assertNotIn("- Etapa: Testes", outro.read_text(encoding="utf-8"))

    def test_antes_de_a_branch_existir_vale_o_unico_plano_da_pasta(self):
        self.git("switch", "-q", "--detach", cwd=self.raiz)
        self.etapa("Plano")
        self.assertIn("- Etapa: Plano", self.texto())
        self.escreve(self.raiz, "temp/plano-8.md", PLANO.replace(BRANCH, "feat/8-outra"))
        self.assertIn("BLOQUEIO: não achei o plano", self.etapa("Código", codigo=1))

    def test_plano_passado_pelo_caminho(self):
        arquivo = self.escreve(self.tmp, "fora/plano.md", "# Plano\n- Estado: Coding\n")
        self.etapa("Testes", "--plano", arquivo)
        self.assertIn("- Etapa: Testes", arquivo.read_text(encoding="utf-8"))
        self.assertNotIn("- Etapa: Testes", self.texto())
        self.assertIn("BLOQUEIO: não achei o plano", self.etapa("Testes", "--plano", self.tmp / "nada.md", codigo=1))

    def test_a_retomada_mostra_a_etapa_e_as_puladas(self):
        self.etapa("Plano")
        self.etapa("Testes")
        with mock.patch("sys.stdin", io.TextIOWrapper(io.BytesIO(b"{}"))):
            saida = self.roda("retomada.py", cwd=self.raiz).saida
        aviso = json.loads(saida.splitlines()[0])["hookSpecificOutput"]["additionalContext"]
        self.assertIn("- Etapa: Testes\n- Etapas puladas: Código\n", aviso)


class Contrato(unittest.TestCase):
    def test_o_fluxo_cita_o_comando_e_todas_as_etapas_na_ordem(self):
        fluxo = (REPOSITORIO / "skills/implementation-workflow/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("tools/etapa.py", fluxo)
        frase = re.search(r"\(((?:\w+, ){5}\w+ e \w+)[,)]", " ".join(fluxo.split()))
        self.assertIsNotNone(frase, "o fluxo não lista as etapas")
        self.assertEqual(tuple(re.split(r", | e ", frase[1])), ETAPAS)

    def test_o_modelo_do_plano_comeca_na_primeira_etapa(self):
        fluxo = (REPOSITORIO / "skills/implementation-workflow/SKILL.md").read_text(encoding="utf-8")
        modelo = re.search(r"```markdown\n(# Plano.*?)```", fluxo, re.S)[1]
        etapa_de = runpy.run_path(str(TOOLS / "etapa.py"))["etapa_de"]
        self.assertEqual(etapa_de(re.search(r"(?m)^- Etapa: (.*)$", modelo)[1]), "Plano")


if __name__ == "__main__":
    unittest.main()
