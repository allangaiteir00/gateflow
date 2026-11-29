import json
import re
import unittest

from apoio import REPOSITORIO, Caso


class Checagem(Caso):
    def projeto(self, *arquivos, remoto=False):
        raiz = self.repo()
        for caminho in arquivos:
            self.escreve(raiz, caminho)
        if remoto:
            self.git("remote", "add", "origin", "https://exemplo.invalid/dono/repo.git", cwd=raiz)
        return raiz

    def checa(self, raiz, *args):
        return self.roda("preflight.py", *args, cwd=raiz)

    def saida(self, raiz):
        r = self.checa(raiz)
        self.assertEqual(r.codigo, 0, r.saida)
        return r.saida

    def acha(self, guia, caminho):
        """Se o preflight reconhece `caminho` como o guia, num projeto só com ele."""
        raiz = self.projeto(caminho)
        saida = self.saida(raiz)
        (raiz / caminho).unlink()
        linha = next(x for x in saida.splitlines() if re.match(rf"- (ok|FALTA\*?)\s+{re.escape(guia)}", x))
        if linha.startswith("- ok"):
            self.assertEqual(linha.split(": ", 1)[1], caminho)
            return True
        return False


class Guias(Checagem):
    def setUp(self):
        super().setUp()
        self._raiz = None

    def projeto(self, *arquivos, remoto=False):
        # `acha` reaproveita o mesmo repositório entre os subtestes
        if self._raiz is None:
            self._raiz = super().projeto(remoto=remoto)
        for caminho in arquivos:
            self.escreve(self._raiz, caminho)
        return self._raiz

    def reconhece(self, guia, *caminhos):
        for caminho in caminhos:
            with self.subTest(caminho):
                self.assertTrue(self.acha(guia, caminho), caminho)

    def ignora(self, guia, *caminhos):
        for caminho in caminhos:
            with self.subTest(caminho):
                self.assertFalse(self.acha(guia, caminho), caminho)

    def test_asterisco_nao_atravessa_pasta(self):
        self.ignora("Decisões (ADR)", "docs/decisions/antigas/0001.md")

    def test_pastas_fora_da_busca(self):
        pastas = (".claude", ".venv", "venv", ".tmp", "__pycache__", "dist", "build")
        self.ignora("Testes", *(f"{p}/test_a.py" for p in pastas))

    def test_testes(self):
        self.reconhece("Testes", "tests/a.py", "tools/tests/a.py", "src/test/A.java", "test_a.py",
                       "src/a.test.js", "testes/a.py", "teste_a.py", "tools/ux-check/teste-check.mjs",
                       "teste-a.js", "src/teste-a.ts")

    def test_nao_sao_testes(self):
        self.ignora("Testes", "docs/teste-de-carga.md", "teste.py", "contestes/a.py",
                    "node_modules/x/a.test.js", "temp/test_a.py")

    def test_guia_de_testes(self):
        self.reconhece("Guia de testes", "docs/conventions/testes_guide.md", "docs/conventions/test_guide.md",
                       "docs/testing.md")
        self.ignora("Guia de testes", "docs/conventions/pr_guide.md", "testes_guide.md")

    def test_lint_e_hooks(self):
        self.reconhece("Lint e hooks", ".pre-commit-config.yaml", "pyproject.toml", "ruff.toml", ".ruff.toml",
                       "biome.json", "biome.jsonc", ".eslintrc.json", "eslint.config.js")


class Relatorio(Checagem):
    def test_sem_remoto_sugere_o_modo_local(self):
        saida = self.saida(self.projeto())
        self.assertIn("Git: sim | remoto: não", saida)
        self.assertIn("Modo sugerido: Local (MVP)", saida)
        self.assertIn("estágio considerado: mvp", saida)
        self.assertIn("- FALTA* README", saida)
        self.assertIn("- FALTA  Guia de testes", saida)
        self.assertIn("Essenciais faltando: 2", saida)

    def test_com_remoto_sugere_github(self):
        saida = self.saida(self.projeto("README.md", "CLAUDE.md", remoto=True))
        self.assertIn("Modo sugerido: GitHub", saida)
        self.assertIn("estágio considerado: produto", saida)
        self.assertIn("- ok     README: README.md", saida)
        self.assertIn("- FALTA* Guia de testes", saida)

    def test_essenciais_do_produto(self):
        saida = self.saida(self.projeto(remoto=True))
        self.assertIn("Essenciais faltando: 11", saida)
        self.assertIn("- FALTA  Exemplo de ambiente (.env.example)", saida)

    def test_pasta_sem_git(self):
        saida = self.saida(self.tmp)
        self.assertIn("Git: não", saida)

    def test_roda_a_partir_de_uma_subpasta(self):
        raiz = self.projeto("README.md", "src/a.py")
        saida = self.saida(raiz / "src")
        self.assertIn(f"# Checagem do projeto: {raiz}", saida)
        self.assertIn("- ok     README: README.md", saida)

    def test_nada_parecido(self):
        saida = self.saida(self.projeto())
        self.assertIn("## Parecidos com o gateflow\n- nenhum", saida)
        self.assertIn("Escolha registrada: nenhuma", saida)

    def test_parecidos_no_repositorio_e_na_maquina(self):
        raiz = self.projeto(".claude/skills/review-pr/SKILL.md", ".claude/agents/outro.md")
        self.escreve(self.casa, ".claude/agents/ui-tester.md")
        self.escreve(self.casa, ".claude/plugins/synced/conta/outro/skills/evidence/SKILL.md")
        self.escreve(self.casa, ".claude/plugins/synced/conta/gateflow/skills/evaluate/SKILL.md")
        saida = self.saida(raiz)
        self.assertIn("- revisão de PR: `review-pr` (skills, repositório", saida)
        self.assertIn("- teste de tela: `ui-tester` (agents, máquina", saida)
        self.assertIn("- evidência: `outro:evidence` (skills, plugin da conta)", saida)
        self.assertNotIn("gateflow:evaluate", saida)
        self.assertIn("skills do repositório: review-pr", saida)
        self.assertIn("agents do repositório: outro", saida)

    def test_situacao_do_gh(self):
        raiz = self.projeto()
        self.assertIn("- gh: sem autenticação ou ausente", self.saida(raiz))
        self.gh["auth status"] = "ok"
        self.assertIn("- gh: autenticado", self.saida(raiz))


class Escolha(Checagem):
    def test_grava_e_mostra_a_escolha(self):
        raiz = self.projeto()
        arquivo = self.escreve(self.casa, ".gateflow/choices.json", '{"outro/projeto": "maquina"}')
        for valor in ("gateflow", "maquina", "projeto"):
            with self.subTest(valor):
                r = self.checa(raiz, "--escolha", valor)
                self.assertEqual(r.codigo, 0, r.saida)
                self.assertIn("escolha registrada", r.saida)
                self.assertIn(f"Escolha registrada: {valor}", self.saida(raiz))
        gravado = json.loads(arquivo.read_text(encoding="utf-8"))
        self.assertEqual(sorted(gravado.values()), ["maquina", "projeto"])
        self.assertEqual(gravado["outro/projeto"], "maquina")

    def test_escolha_invalida_nao_grava(self):
        raiz = self.projeto()
        for args in (["--escolha"], ["--escolha", "outra"]):
            with self.subTest(args):
                r = self.checa(raiz, *args)
                self.assertEqual(r.codigo, 1, r.saida)
                self.assertIn("use: --escolha", r.saida)
        self.assertFalse((self.casa / ".gateflow/choices.json").exists())


class EsteRepositorio(Checagem):
    def test_nao_falta_teste_guia_de_testes_nem_lint(self):
        saida = self.saida(REPOSITORIO)
        for guia in ("Testes", "Guia de testes", "Lint e hooks"):
            with self.subTest(guia):
                self.assertIn(f"- ok     {guia}: ", saida)


if __name__ == "__main__":
    unittest.main()
