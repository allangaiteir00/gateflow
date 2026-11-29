import unittest
from pathlib import Path

from apoio import Caso

PASTA = "docs/evidencias/7"
SITE = "https://github.com/dono/repo"


class Versionada(Caso):
    """Evidência commitada e enviada."""

    def setUp(self):
        super().setUp()
        self.projeto = self.repo(origem=True)
        self.escreve(self.projeto, f"{PASTA}/RESUMO.md", "![Tela `inicial`](tela.png)\n")
        self.escreve(self.projeto, f"{PASTA}/tela.png", "png")
        self.escreve(self.projeto, f"{PASTA}/erro.PNG", "png")
        self.escreve(self.projeto, f"{PASTA}/notas.txt", "x")
        self.sha = self.commita(self.projeto, "evidencia")
        self.envia()
        self.gh["repo view"] = {"nameWithOwner": "dono/repo"}

    def envia(self):
        self.git("push", "-q", "origin", "develop", cwd=self.projeto)

    def secao(self, *args, pasta=PASTA):
        return self.roda("evidencia_pr.py", pasta, *args, cwd=self.projeto)

    def bloqueia(self, trecho, *args, **kwargs):
        r = self.secao(*args, **kwargs)
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn(f"BLOQUEIO: {trecho}", r.saida)


class Secao(Versionada):
    def test_links_e_prints_apontam_para_o_commit(self):
        self.escreve(self.projeto, "outro.txt", "x")
        self.commita(self.projeto, "fora da pasta")
        self.envia()
        r = self.secao()
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertTrue(r.saida.startswith("## Evidência\n"), r.saida)
        self.assertIn(f"[RESUMO.md]({SITE}/blob/{self.sha}/{PASTA}/RESUMO.md)", r.saida)
        self.assertIn(f"[pasta da evidência]({SITE}/tree/{self.sha}/{PASTA}) (commit `{self.sha[:7]}`)", r.saida)
        self.assertIn(f"![Tela inicial]({SITE}/raw/{self.sha}/{PASTA}/tela.png)", r.saida)
        self.assertIn(f"![erro]({SITE}/raw/{self.sha}/{PASTA}/erro.PNG)", r.saida)
        self.assertNotIn("notas.txt", r.saida)

    def test_aceita_barras_do_windows(self):
        windows = PASTA.replace("/", "\\")
        for pasta in (windows, windows + "\\", "\\" + windows, PASTA + "/"):
            with self.subTest(pasta):
                r = self.secao(pasta=pasta)
                self.assertEqual(r.codigo, 0, r.saida)
                self.assertIn(f"/blob/{self.sha}/{PASTA}/RESUMO.md", r.saida)
                self.assertIn(f"/tree/{self.sha}/{PASTA})", r.saida)
                self.assertIn(f"/raw/{self.sha}/{PASTA}/tela.png", r.saida)

    def test_sem_prints_diz_que_nao_ha_tela(self):
        for nome in ("tela.png", "erro.PNG"):
            (self.projeto / PASTA / nome).unlink()
        self.commita(self.projeto)
        self.envia()
        self.assertIn("Sem prints: a entrega não tem tela.", self.secao().saida)

    def test_fora_de_repositorio_bloqueia(self):
        r = self.roda("evidencia_pr.py", PASTA, cwd=self.tmp)
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: fora de um repositório git", r.saida)

    def test_sem_resumo_bloqueia(self):
        self.bloqueia("não achei docs/evidencias/8/RESUMO.md", pasta="docs/evidencias/8")
        self.escreve(self.projeto, "docs/evidencias/8/tela.png", "png")
        self.bloqueia("não achei docs/evidencias/8/RESUMO.md", pasta="docs/evidencias/8")

    def test_print_novo_sem_commit_bloqueia(self):
        self.escreve(self.projeto, f"{PASTA}/nova.png", "png")
        self.bloqueia(f"{PASTA} tem mudança sem commit")
        self.git("add", PASTA, cwd=self.projeto)
        self.bloqueia(f"{PASTA} tem mudança sem commit")

    def test_mudanca_sem_commit_bloqueia(self):
        self.escreve(self.projeto, f"{PASTA}/RESUMO.md", "mudou")
        self.bloqueia(f"{PASTA} tem mudança sem commit")

    def test_pasta_ignorada_pelo_git_bloqueia(self):
        self.escreve(self.projeto, "temp/evidencia/RESUMO.md", "x")
        self.bloqueia("temp/evidencia não está em nenhum commit", pasta="temp/evidencia")

    def test_commit_sem_push_bloqueia(self):
        self.escreve(self.projeto, f"{PASTA}/RESUMO.md", "mudou")
        sha = self.commita(self.projeto)
        self.bloqueia(f"o commit {sha[:7]} ainda não foi enviado")

    def test_gh_sem_acesso_bloqueia(self):
        del self.gh["repo view"]
        self.bloqueia("gh sem acesso ao repositório")


class CorpoDaPR(Versionada):
    """`--pr`: o corpo enviado ao GitHub."""

    def edita(self, corpo):
        enviado = []

        def grava(pedido):
            self.assertEqual(pedido[2], "12")
            enviado.append(Path(pedido[pedido.index("--body-file") + 1]).read_text(encoding="utf-8"))
            return ""

        self.gh["pr view"] = {"body": corpo}
        self.gh["pr edit"] = grava
        r = self.secao("--pr", "12")
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertIn("PR #12: seção Evidência atualizada", r.saida)
        return enviado[0]

    def test_troca_a_secao_antiga_e_mantem_o_resto(self):
        corpo = self.edita("Closes #7\r\n\r\n## Evidência\r\nvelha\r\n\r\n## Fora\r\nnada\r\n\r\n"
                           "🤖 Generated with X\r\n")
        self.assertTrue(corpo.startswith("Closes #7\n"), corpo)
        self.assertNotIn("velha", corpo)
        self.assertEqual(corpo.count("## Evidência"), 1)
        self.assertIn("## Fora\nnada", corpo)
        self.assertIn(self.sha, corpo)
        self.assertLess(corpo.index("## Fora"), corpo.index("## Evidência"))
        self.assertLess(corpo.index("## Evidência"), corpo.index("🤖 Generated with X"))

    def test_troca_a_secao_que_e_a_ultima(self):
        for assinatura in ("\n\n🤖 Generated with X", ""):
            with self.subTest(assinatura=bool(assinatura)):
                corpo = self.edita(f"Closes #7\n\n## Evidência\nvelha\n{assinatura}")
                self.assertTrue(corpo.startswith("Closes #7\n\n## Evidência\n"), corpo)
                self.assertNotIn("velha", corpo)
                self.assertEqual(corpo.count("## Evidência"), 1)
                self.assertEqual(corpo.count("🤖 Generated with X"), int(bool(assinatura)))

    def test_acrescenta_no_fim_quando_falta(self):
        corpo = self.edita("Closes #7")
        self.assertTrue(corpo.startswith("Closes #7\n\n## Evidência\n"), corpo)

    def test_pr_ilegivel_bloqueia(self):
        self.bloqueia("não consegui ler a PR #12", "--pr", "12")

    def test_falha_ao_editar_bloqueia(self):
        self.gh["pr view"] = {"body": "x"}
        # sem resposta para "pr edit", o corpo temporário sobra: apaga no fim
        self.gh["pr edit"] = lambda pedido: self.addCleanup(Path(pedido[-1]).unlink, missing_ok=True)
        self.bloqueia("não consegui editar a PR #12", "--pr", "12")


if __name__ == "__main__":
    unittest.main()
