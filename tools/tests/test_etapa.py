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


class CasoPassos(CasoEtapa):
    def gravado(self):
        return json.loads((self.raiz / "temp/passos-7.json").read_text(encoding="utf-8"))

    def passos(self, etapa):
        return [(p["texto"], p["situacao"]) for p in self.gravado()["passos"].get(etapa, [])]


class Passos(CasoPassos):
    def test_sem_passos_nem_relato_o_arquivo_nao_e_criado(self):
        self.etapa("Plano")
        self.etapa("Testes")
        self.assertFalse((self.raiz / "temp/passos-7.json").exists())

    def test_passos_da_etapa_comecam_com_o_primeiro_fazendo_e_o_resto_em_falta(self):
        saida = self.etapa("Testes", "--passos", "Escrever o teste que falha;  Fazer passar ; ;Rodar tudo")
        self.assertEqual(saida.strip(), "etapa: Testes · passos: 3")
        self.assertEqual(self.passos("Testes"), [("Escrever o teste que falha", "fazendo"), ("Fazer passar", "falta"),
                                                 ("Rodar tudo", "falta")])
        self.assertIsNone(self.gravado()["relato"])
        self.assertIn("- Etapa: Testes\n", self.texto())

    def test_passo_fecha_o_atual_e_comeca_o_seguinte_ate_todos_feitos(self):
        self.etapa("Testes", "--passos", "a; b; c")
        self.assertEqual(self.etapa("passo").strip(), "passo 2 de 3: b")
        self.assertEqual(self.passos("Testes"), [("a", "feito"), ("b", "fazendo"), ("c", "falta")])
        self.etapa("passo")
        self.assertEqual(self.etapa("passo").strip(), "passos de Testes: todos feitos")
        self.assertEqual(self.passos("Testes"), [("a", "feito"), ("b", "feito"), ("c", "feito")])
        self.assertEqual(self.etapa("passo").strip(), "passos de Testes: todos feitos")

    def test_passo_com_numero_vai_direto_a_ele_e_pode_voltar(self):
        self.etapa("Testes", "--passos", "a; b; c")
        self.assertEqual(self.etapa("passo", "3").strip(), "passo 3 de 3: c")
        self.assertEqual(self.passos("Testes"), [("a", "feito"), ("b", "feito"), ("c", "fazendo")])
        self.etapa("passo", "1")
        self.assertEqual(self.passos("Testes"), [("a", "fazendo"), ("b", "falta"), ("c", "falta")])

    def test_passo_que_nao_existe_ou_etapa_sem_passos_recusa_e_nao_muda_nada(self):
        self.etapa("Código")
        self.assertIn("BLOQUEIO: a etapa Código não tem passos gravados", self.etapa("passo", codigo=1))
        self.etapa("Testes", "--passos", "a; b")
        antes = self.gravado()
        for ruim, aviso in (("5", "não existe o 5"), ("0", "não existe o 0"), ("dois", '"dois" não é número de passo')):
            with self.subTest(ruim):
                self.assertIn(aviso, self.etapa("passo", ruim, codigo=1))
                self.assertEqual(self.gravado(), antes)
        self.assertIn("só `passo` aceita número", self.etapa("Testes", "2", codigo=1))
        self.assertIn("`passo` só aceita o número", self.etapa("passo", "--passos", "x", codigo=1))

    def test_passos_demais_ou_vazios_sao_recusados_e_nem_a_etapa_e_gravada(self):
        self.etapa("Código")
        for ruim in ("; ;", ";".join("abcdefghi")):
            with self.subTest(ruim):
                self.assertIn("pede de 1 a 8 passos", self.etapa("Testes", "--passos", ruim, codigo=1))
                self.assertIn("- Etapa: Código\n", self.texto())
        self.assertFalse((self.raiz / "temp/passos-7.json").exists())

    def test_passo_longo_ou_com_quebra_e_gravado_em_uma_linha_cortada(self):
        self.etapa("Testes", "--passos", "primeira\nlinha\x1b[2J;" + "x" * 200)
        (primeiro, _), (segundo, _) = self.passos("Testes")
        self.assertEqual(primeiro, "primeira linha [2J")
        self.assertEqual((len(segundo), segundo[-1]), (120, "…"))

    def test_trocar_de_etapa_fecha_o_que_estava_fazendo_e_avisa_do_que_ficou_em_falta(self):
        self.etapa("Código", "--passos", "a; b; c")
        self.etapa("passo")
        saida = self.etapa("Testes", "--passos", "t")
        self.assertIn("aviso: 1 passo(s) de Código ficaram em falta", saida)
        self.assertEqual(self.passos("Código"), [("a", "feito"), ("b", "feito"), ("c", "falta")])
        self.assertEqual(self.passos("Testes"), [("t", "fazendo")])
        self.assertNotIn("aviso", self.etapa("Verificação"))
        self.assertEqual(self.passos("Testes"), [("t", "feito")])

    def test_repetir_a_etapa_sem_passos_nao_mexe_neles_e_com_passos_troca(self):
        self.etapa("Testes", "--passos", "a; b")
        self.etapa("Testes")
        self.assertEqual(self.passos("Testes"), [("a", "fazendo"), ("b", "falta")])
        self.etapa("Testes", "--passos", "c")
        self.assertEqual(self.passos("Testes"), [("c", "fazendo")])

    def test_voltar_a_uma_etapa_apaga_os_passos_dela_e_das_seguintes(self):
        self.etapa("Plano", "--passos", "p")
        self.etapa("Código", "--passos", "c")
        self.etapa("Testes", "--passos", "t")
        self.etapa("Verificação", "--passos", "v")
        self.etapa("Código")
        self.assertEqual(self.gravado()["passos"], {"Plano": [{"texto": "p", "situacao": "feito"}]})
        self.etapa("Testes")
        self.etapa("Código", "--passos", "de novo")
        self.assertEqual(self.passos("Código"), [("de novo", "fazendo")])

    def test_se_os_passos_nao_gravam_a_etapa_do_plano_nao_muda(self):
        self.etapa("Código")
        (self.raiz / "temp/passos-7.json").mkdir()
        self.assertIn("BLOQUEIO: não deu para gravar", self.etapa("Testes", "--passos", "a", codigo=1))
        self.assertIn("- Etapa: Código\n", self.texto())

    def test_arquivo_estragado_e_trocado_e_o_que_esta_fora_do_formato_nao_e_lido(self):
        arquivo = self.raiz / "temp/passos-7.json"
        arquivo.write_text("{não é json", encoding="utf-8")
        self.etapa("Testes", "--passos", "a")
        self.assertEqual(self.passos("Testes"), [("a", "fazendo")])
        arquivo.write_text(json.dumps({"passos": {"Almoço": [{"texto": "x", "situacao": "feito"}], "Testes": [
            {"texto": "bom", "situacao": "feito"}, {"texto": "ruim", "situacao": "quase"}, "solto"]},
            "relato": {"feito": "só isto"}}), encoding="utf-8")
        self.etapa("Verificação", "--passos", "v")
        self.assertEqual(self.gravado(), {"relato": None, "passos": {
            "Testes": [{"texto": "bom", "situacao": "feito"}], "Verificação": [{"texto": "v", "situacao": "fazendo"}]}})


class Relato(CasoPassos):
    PARTES = ("--feito", "Botão de exportar na lista.", "--testado", "Os três filtros.", "--nao-testado", "O celular.")

    def test_relato_grava_as_tres_partes_a_hora_e_a_prova_que_ja_existe(self):
        self.assertEqual(self.etapa("relato", *self.PARTES).strip(), "relato gravado · sem prova")
        relato = self.gravado()["relato"]
        self.assertGreater(relato.pop("quando"), 0)
        self.assertEqual(relato, {"feito": "Botão de exportar na lista.", "testado": "Os três filtros.",
                                  "nao_testado": "O celular.", "prova": ""})
        resumo = self.escreve(self.raiz, "temp/evidencia/evidencia-7/RESUMO.md", "# Evidência\n")
        self.assertIn(f"prova: {resumo.resolve().as_posix()}", self.etapa("relato", *self.PARTES))
        self.assertEqual(self.gravado()["relato"]["prova"], resumo.resolve().as_posix())
        longo = "docs/" + "p" * 400 + ".md"
        self.etapa("relato", *self.PARTES, "--prova", longo)  # caminho inteiro, sem corte, a partir da pasta
        self.assertEqual(self.gravado()["relato"]["prova"], (self.raiz / longo).resolve().as_posix())
        self.etapa("relato", *self.PARTES, "--prova", "https://exemplo.test/pr/1")
        self.assertEqual(self.gravado()["relato"]["prova"], "https://exemplo.test/pr/1")

    def test_relato_junto_da_etapa_grava_os_dois_e_mantem_os_passos(self):
        self.etapa("Evidência", "--passos", "Montar o resumo")
        saida = self.etapa("Liberação", *self.PARTES)
        self.assertEqual(saida.splitlines(), ["etapa: Liberação", "relato gravado · sem prova"])
        self.assertIn("- Etapa: Liberação\n", self.texto())
        self.assertEqual(self.passos("Evidência"), [("Montar o resumo", "feito")])
        self.assertEqual(self.gravado()["relato"]["nao_testado"], "O celular.")

    def test_relato_incompleto_e_recusado_e_nada_e_gravado(self):
        self.etapa("Evidência")
        saida = self.etapa("Liberação", "--feito", "algo", "--testado", " ", codigo=1)
        self.assertIn("BLOQUEIO: o relato pede", saida)
        self.assertIn("faltou --testado, --nao-testado", saida)
        self.assertIn("faltou --feito, --testado, --nao-testado", self.etapa("relato", codigo=1))
        self.assertIn("- Etapa: Evidência\n", self.texto())
        self.assertFalse((self.raiz / "temp/passos-7.json").exists())
        self.assertIn("`--passos` vai junto do nome da etapa", self.etapa("relato", *self.PARTES, "--passos", "a", codigo=1))

    def test_parte_longa_do_relato_e_cortada(self):
        self.etapa("relato", "--feito", "f" * 400, "--testado", "t", "--nao-testado", "n")
        feito = self.gravado()["relato"]["feito"]
        self.assertEqual((len(feito), feito[-1]), (300, "…"))


class Contrato(unittest.TestCase):
    def test_o_fluxo_manda_gravar_os_passos_e_o_relato_pelo_comando(self):
        fluxo = (REPOSITORIO / "skills/implementation-workflow/SKILL.md").read_text(encoding="utf-8")
        parada = (REPOSITORIO / "references/parada-da-fila.md").read_text(encoding="utf-8")
        for trecho in ("--passos", "etapa.py passo"):
            self.assertIn(trecho, fluxo)
        for trecho in ("tools/etapa.py relato", "--feito", "--testado", "--nao-testado"):
            self.assertIn(trecho, parada)
        situacoes = runpy.run_path(str(TOOLS / "etapa.py"))["SITUACOES"]
        arquitetura = (REPOSITORIO / "docs/architecture.md").read_text(encoding="utf-8")
        for situacao in situacoes:
            self.assertIn(f"`{situacao}`", arquitetura)

    def test_o_fluxo_cita_o_comando_e_todas_as_etapas_na_ordem(self):
        fluxo = (REPOSITORIO / "skills/implementation-workflow/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("tools/etapa.py", fluxo)
        frase = re.search(r"\(((?:\w+, ){5}\w+ e \w+)[,)]", " ".join(fluxo.split()))
        self.assertIsNotNone(frase, "o fluxo não lista as etapas")
        self.assertEqual(tuple(re.split(r", | e ", frase[1])), ETAPAS)

    def test_o_modelo_do_plano_nao_traz_a_etapa_que_so_o_comando_grava(self):
        fluxo = (REPOSITORIO / "skills/implementation-workflow/SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("- Etapa", re.search(r"```markdown\n(# Plano.*?)```", fluxo, re.S)[1])


if __name__ == "__main__":
    unittest.main()
