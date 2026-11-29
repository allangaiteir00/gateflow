import unittest

from apoio import Caso

LINK = "https://github.com/dono/repo/blob/" + "a" * 40 + "/docs/evidencias/7/RESUMO.md"


def pr_aberta(autor="outra", estado="OPEN", branch="feat/x", corpo="Closes #7", numero=3):
    return {"number": numero, "state": estado, "headRefName": branch, "body": corpo, "author": {"login": autor}}


class Tarefa(Caso):
    def setUp(self):
        super().setUp()
        self.projeto = self.repo()
        self.gh["api user"] = "eu"
        self.gh["pr list"] = []
        self.issue()

    def issue(self, estado="OPEN", donos=()):
        self.gh["issue view"] = {"state": estado, "title": "Tela",
                                 "assignees": [{"login": d} for d in donos]}

    def checa(self):
        return self.roda("checks.py", "task", "7", cwd=self.projeto)

    def bloqueia(self, trecho):
        r = self.checa()
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn(f"BLOQUEIO: {trecho}", r.saida)

    def libera(self):
        r = self.checa()
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertIn("sem bloqueios", r.saida)
        return r.saida

    def test_aberta_e_sem_dono_libera(self):
        saida = self.libera()
        self.assertIn("issue #7 [OPEN] Tela | responsável: ninguém", saida)
        self.assertNotIn("aviso", saida)

    def test_fechada_bloqueia(self):
        self.issue(estado="CLOSED")
        self.bloqueia("a issue não está aberta")

    def test_com_outra_pessoa_bloqueia(self):
        self.issue(donos=["outra"])
        self.bloqueia("a issue está com outra")

    def test_comigo_libera(self):
        self.issue(donos=["outra", "eu"])
        self.libera()

    def test_pr_aberta_de_outra_pessoa_bloqueia(self):
        self.gh["pr list"] = [pr_aberta()]
        self.bloqueia("PR #3 [OPEN] de outra já trata a issue")

    def test_minha_pr_aberta_so_avisa(self):
        self.gh["pr list"] = [pr_aberta(autor="eu")]
        self.assertIn("aviso: PR #3 [OPEN] de eu já trata a issue", self.libera())

    def test_pr_fechada_de_outra_pessoa_so_avisa(self):
        self.gh["pr list"] = [pr_aberta(estado="MERGED")]
        self.assertIn("aviso: PR #3 [MERGED]", self.libera())

    def test_pr_ligada_pelo_nome_da_branch(self):
        self.gh["pr list"] = [pr_aberta(branch="feat/7-tela", corpo=None)]
        self.bloqueia("PR #3")

    def test_numero_maior_nao_casa(self):
        self.git("branch", "feat/17-x", cwd=self.projeto)
        self.gh["pr list"] = [pr_aberta(branch="feat/71", corpo="Closes #70")]
        saida = self.libera()
        self.assertNotIn("aviso", saida)

    def test_branch_com_o_numero_avisa(self):
        self.git("branch", "feat/7-tela", cwd=self.projeto)
        self.assertIn("aviso: branch existente: feat/7-tela", self.libera())

    def test_gh_falhando_avisa_sem_bloquear(self):
        del self.gh["issue view"]
        del self.gh["pr list"]
        saida = self.libera()
        self.assertIn("aviso: não consegui consultar o GitHub (gh issue view)", saida)
        self.assertIn("aviso: não consegui consultar o GitHub (gh pr list)", saida)


class AntesDaPR(Caso):
    def setUp(self):
        super().setUp()
        self.projeto = self.repo(origem=True)
        self.git("switch", "-q", "-c", "feat/tela", cwd=self.projeto)
        self.resumo = self.escreve(self.projeto, "temp/evidencia/evidencia-7/RESUMO.md", "ok")
        self.gh["pr list"] = []

    def checa(self, corpo=None, *args):
        if corpo is not None:
            args += ("--body-file", self.escreve(self.tmp, "corpo.md", corpo))
        return self.roda("checks.py", "pr", "--issue", "7", *args, cwd=self.projeto)

    def bloqueia(self, trecho, *args):
        r = self.checa(*args)
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: ", r.saida)
        self.assertIn(trecho, r.saida)

    def libera(self, *args):
        r = self.checa(*args)
        self.assertEqual(r.codigo, 0, r.saida)
        return r.saida

    def adr(self, nome="0003-minha.md"):
        self.escreve(self.projeto, f"docs/decisions/{nome}", "adr")
        self.commita(self.projeto)

    def test_tudo_certo_libera(self):
        saida = self.libera(f"Closes #7\n\n## Evidência\n[RESUMO.md]({LINK})\n")
        self.assertEqual(saida.strip(), "sem bloqueios")

    def test_sem_base_bloqueia(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("branch", "-D", "develop", cwd=self.projeto)
        self.bloqueia("não achei a branch base")

    def test_na_propria_base_bloqueia(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.bloqueia("você está na própria base (develop)")

    def test_develop_vale_antes_da_main(self):
        self.git("branch", "main", cwd=self.projeto)
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.bloqueia("própria base (develop)")

    def test_sem_develop_a_base_e_a_main(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("branch", "-m", "develop", "main", cwd=self.projeto)
        self.git("switch", "-q", "main", cwd=self.projeto)
        self.bloqueia("própria base (main)")

    def test_sem_evidencia_bloqueia(self):
        self.resumo.unlink()
        self.bloqueia("falta a evidência: temp/evidencia/evidencia-7/RESUMO.md")

    def test_corpo_sem_closes_bloqueia(self):
        self.bloqueia("não tem 'Closes #7'", f"Closes #70\n[RESUMO.md]({LINK})")

    def test_caminho_como_texto_nao_vale_como_evidencia(self):
        self.bloqueia("link absoluto para o RESUMO.md", "Closes #7\ndocs/evidencias/7/RESUMO.md")

    def test_link_de_branch_nao_vale_como_evidencia(self):
        link = "https://github.com/dono/repo/blob/develop/docs/evidencias/7/RESUMO.md"
        self.bloqueia("link absoluto para o RESUMO.md", f"Closes #7\n[RESUMO.md]({link})")

    def test_branch_atrasada_avisa(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.commita(self.projeto, "avanco")
        self.git("push", "-q", cwd=self.projeto)
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.assertIn("aviso: a branch está atrás de origin/develop", self.libera())

    def test_numero_repetido_com_pr_aberta_bloqueia(self):
        self.adr()
        self.gh["pr list"] = [{"number": 4, "headRefName": "feat/outra",
                               "files": [{"path": "docs/decisions/0003-alheia.md"}]}]
        self.bloqueia("número 0003 em docs/decisions também usado pela PR #4")

    def test_numero_repetido_ignora_a_propria_branch_e_outro_numero(self):
        self.adr()
        self.gh["pr list"] = [
            {"number": 4, "headRefName": "feat/tela", "files": [{"path": "docs/decisions/0003-alheia.md"}]},
            {"number": 5, "headRefName": "feat/outra", "files": [{"path": "docs/decisions/0004-alheia.md"}]},
        ]
        self.libera()

    def test_sem_arquivo_numerado_nao_consulta_o_github(self):
        self.libera()
        self.assertEqual(self.chamadas_gh, [])


if __name__ == "__main__":
    unittest.main()
