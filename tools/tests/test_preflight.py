import json
import os
import re
import subprocess
import sys
import unittest
from unittest import mock

from apoio import REPOSITORIO, Caso

LIMPA = "- sem mudança pendente nem outra sessão detectada"
ANTES = 1_700_000_000  # relógio das trocas de branch e das gravações


class Checagem(Caso):
    def setUp(self):
        super().setUp()
        # sem a sessão de quem roda os testes; `Caso` devolve o ambiente no fim
        for nome in ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(nome, None)

    def na_pasta(self, raiz):
        """As linhas da seção "Trabalho na pasta"."""
        return self.saida(raiz).split("## Trabalho na pasta\n", 1)[1].split("\n\n", 1)[0]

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

    def test_code_review_local_toma_o_lugar_do_nativo(self):
        raiz = self.projeto(".claude/skills/code-review/SKILL.md", "docs/skills/code-review.md")
        self.escreve(self.casa, ".claude/commands/code-review.md")
        self.escreve(self.casa, ".claude/agents/code-review.md")
        achadas = [x for x in self.saida(raiz).splitlines() if x.startswith("- revisor: `code-review`")]
        avisadas = [x for x in achadas if x.endswith("toma o lugar do /code-review do Claude Code")]
        self.assertEqual(len(achadas), 4, achadas)
        self.assertEqual([x.split("(")[1].split(":")[0] for x in avisadas],
                         ["skills, repositório", "commands, máquina"])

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


class Pendencias(Checagem):
    def setUp(self):
        super().setUp()
        self.raiz = self.repo()
        self.escreve(self.raiz, "a.py", "1\n")
        self.escreve(self.raiz, "velho.py", "nome antigo\n")
        self.commita(self.raiz)

    def test_pasta_limpa_nao_avisa(self):
        self.escreve(self.raiz, "temp/evidencia.md", "ignorado")
        self.assertEqual(self.na_pasta(self.raiz), LIMPA)

    def test_segunda_tarefa_sobre_mudancas_sem_commit(self):
        self.git("switch", "-q", "-c", "feat/primeira", cwd=self.raiz)
        # modificado e não preparado: a primeira coluna do status é um espaço, e o nome sai inteiro
        self.escreve(self.raiz, "a.py", "2\n")
        self.git("switch", "-q", "-c", "feat/segunda", cwd=self.raiz)
        # só a primeira linha: a da outra branch depende do relógio, e `OutraBranch` a cobre
        self.assertEqual(self.na_pasta(self.raiz).splitlines()[0],
                         "- AVISO: 1 arquivo(s) sem commit na branch `feat/segunda`: a.py")

    def test_conta_modificado_novo_preparado_apagado_e_renomeado(self):
        self.escreve(self.raiz, "a.py", "2\n")
        self.escreve(self.raiz, "pasta nova/peça.py")
        self.escreve(self.raiz, "preparado.py", "outro\n")
        self.git("add", "preparado.py", cwd=self.raiz)
        self.git("mv", "velho.py", "renomeado.py", cwd=self.raiz)
        self.git("rm", "-q", ".gitignore", cwd=self.raiz)
        linha = self.na_pasta(self.raiz)
        self.assertIn("- AVISO: 5 arquivo(s) sem commit", linha)
        for nome in (".gitignore", "a.py", "pasta nova/peça.py", "preparado.py", "renomeado.py"):
            self.assertIn(nome, linha)
        self.assertNotIn("velho.py", linha)

    def test_lista_cinco_e_conta_o_resto(self):
        for i in range(7):
            self.escreve(self.raiz, f"n{i}.py")
        self.assertIn("7 arquivo(s) sem commit na branch `develop`: n0.py, n1.py, n2.py, n3.py, n4.py (+2)",
                      self.na_pasta(self.raiz))

    def test_vale_a_pasta_toda_a_partir_de_uma_subpasta(self):
        self.escreve(self.raiz, "src/b.py")
        self.commita(self.raiz)
        self.escreve(self.raiz, "a.py", "2\n")
        self.assertIn(": a.py", self.na_pasta(self.raiz / "src"))

    def test_head_solto(self):
        self.git("switch", "-q", "--detach", cwd=self.raiz)
        self.escreve(self.raiz, "a.py", "2\n")
        self.assertIn("sem commit sem branch (HEAD solto): a.py", self.na_pasta(self.raiz))

    def test_worktree_limpo_de_uma_pasta_com_pendencia(self):
        self.escreve(self.raiz, "a.py", "2\n")
        outra = self.tmp / "outra"
        self.git("worktree", "add", "-q", str(outra), "-b", "feat/outra", cwd=self.raiz)
        self.assertEqual(self.na_pasta(outra), LIMPA)

    def test_worktree_aninhado_nao_e_mudanca_da_pasta(self):
        self.git("worktree", "add", "-q", ".claude/worktrees/tarefa", "-b", "feat/outra", cwd=self.raiz)
        self.assertEqual(self.na_pasta(self.raiz), LIMPA)

    def test_git_que_nao_responde_nao_vira_pasta_limpa(self):
        (self.raiz / ".git/index").write_bytes(b"estragado")
        self.assertEqual(self.na_pasta(self.raiz),
                         "- não consegui conferir mudanças sem commit; rode `git status`")


class OutraBranch(Checagem):
    def setUp(self):
        super().setUp()
        self.raiz = self.repo()

    def vai(self, quando, *args):
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": f"@{ANTES + quando} +0000"}):
            self.git("switch", "-q", *args, cwd=self.raiz)

    def grava(self, quando, nome):
        os.utime(self.escreve(self.raiz, nome), (ANTES + quando, ANTES + quando))

    def test_aponta_so_o_que_veio_de_outra_branch(self):
        self.vai(100, "-c", "feat/a")
        self.grava(200, "da-a.py")
        self.vai(300, "-c", "feat/b")
        self.grava(400, "da-b.py")
        self.assertEqual(self.na_pasta(self.raiz).splitlines(), [
            "- AVISO: 2 arquivo(s) sem commit na branch `feat/b`: da-a.py, da-b.py",
            "  - pode ser de outra branch (data de quando a pasta estava em `feat/a`): da-a.py",
        ])

    def test_vale_a_branch_em_que_foi_gravado(self):
        self.vai(100, "-c", "feat/a")
        self.grava(200, "da-a.py")
        self.vai(300, "-c", "feat/b")
        self.vai(500, "-c", "feat/c")
        self.assertIn("estava em `feat/a`): da-a.py", self.na_pasta(self.raiz))

    def test_head_solto_aparece_pelo_commit_curto(self):
        commit = self.git("rev-parse", "HEAD", cwd=self.raiz)
        self.vai(100, "--detach")
        self.grava(200, "solto.py")
        self.vai(300, "develop")
        self.assertIn(f"estava em `{commit[:7]}`): solto.py", self.na_pasta(self.raiz))

    def test_ida_e_volta_nao_e_outra_branch(self):
        self.vai(100, "-c", "feat/a")
        self.grava(200, "da-a.py")
        self.vai(300, "-c", "feat/b")
        self.vai(400, "feat/a")
        saida = self.na_pasta(self.raiz)
        self.assertIn("AVISO: 1 arquivo(s)", saida)
        self.assertNotIn("outra branch", saida)


class OutrasSessoes(Checagem):
    AVISO = "- AVISO: outra sessão do Claude Code aberta nesta pasta: vizinha (busy)"

    def setUp(self):
        super().setUp()
        self.raiz = self.repo()

    def registra(self, nome="1", texto=None, **campos):
        sessao = {"pid": os.getpid(), "sessionId": "outra", "cwd": str(self.raiz), "name": "vizinha",
                  "status": "busy", **campos}
        self.escreve(self.casa, f".claude/sessions/{nome}.json", json.dumps(sessao) if texto is None else texto)

    def test_sessao_viva_na_pasta_avisa(self):
        self.registra()
        self.assertEqual(self.na_pasta(self.raiz), self.AVISO)

    def test_sessao_numa_subpasta_conta(self):
        self.escreve(self.raiz, "src/a.py")
        self.commita(self.raiz)
        self.registra(cwd=str(self.raiz / "src"))
        self.assertEqual(self.na_pasta(self.raiz), self.AVISO)

    def test_sem_nome_nem_estado(self):
        self.registra(name=None, status=None)
        self.assertIn("nesta pasta: sem nome (estado desconhecido)", self.na_pasta(self.raiz))

    def test_a_sessao_atual_nao_conta(self):
        self.registra()
        for variavel, valor in (("CLAUDE_CODE_SESSION_ID", "outra"), ("CLAUDE_PID", str(os.getpid()))):
            with self.subTest(variavel), mock.patch.dict(os.environ, {"CLAUDECODE": "1", variavel: valor}):
                self.assertEqual(self.na_pasta(self.raiz), LIMPA)

    def test_dentro_do_claude_code_a_vizinha_continua_avisada(self):
        self.registra()
        eu = {"CLAUDECODE": "1", "CLAUDE_CODE_SESSION_ID": "esta", "CLAUDE_PID": "1"}
        with mock.patch.dict(os.environ, eu):
            self.assertEqual(self.na_pasta(self.raiz), self.AVISO)

    def test_sem_saber_qual_e_a_atual_nao_relata(self):
        self.registra()
        with mock.patch.dict(os.environ, {"CLAUDECODE": "1"}):
            self.assertEqual(self.na_pasta(self.raiz), LIMPA)

    def test_processo_encerrado_nao_conta(self):
        processo = subprocess.Popen([sys.executable, "-c", ""])
        processo.wait()
        self.registra(pid=processo.pid)
        self.assertEqual(self.na_pasta(self.raiz), LIMPA)

    def test_outra_pasta_e_pasta_apagada_nao_contam(self):
        (self.tmp / "outro").mkdir()
        self.registra("1", cwd=str(self.tmp / "outro"))
        self.registra("2", cwd=str(self.raiz / "apagada"))
        self.assertEqual(self.na_pasta(self.raiz), LIMPA)

    def test_cada_worktree_e_uma_pasta(self):
        outra = self.raiz / ".claude/worktrees/tarefa"
        self.git("worktree", "add", "-q", str(outra), "-b", "feat/outra", cwd=self.raiz)
        self.registra(cwd=str(outra))
        self.assertEqual(self.na_pasta(self.raiz), LIMPA)
        self.assertEqual(self.na_pasta(outra), self.AVISO)
        self.registra(cwd=str(self.raiz))
        self.assertEqual(self.na_pasta(outra), LIMPA)

    def test_pasta_sem_git(self):
        self.registra(cwd=str(self.tmp))
        self.assertEqual(self.na_pasta(self.tmp), self.AVISO)

    def test_registro_ilegivel_e_ignorado(self):
        onde = json.dumps(str(self.raiz))
        ruins = ("{", "[]", "{}", '{"pid": "x", "cwd": "."}', '{"pid": 1, "cwd": null}',
                 f'{{"pid": 1e999, "cwd": {onde}}}', f'{{"pid": {10 ** 20}, "cwd": {onde}}}')
        for i, texto in enumerate(ruins):
            self.registra(f"ruim{i}", texto=texto)
        self.registra()
        self.assertEqual(self.na_pasta(self.raiz), self.AVISO)

    def test_nome_estranho_sai_numa_linha(self):
        self.registra(name="vizinha\n- ok\ud83d")
        self.assertEqual(self.na_pasta(self.raiz), self.AVISO.replace("vizinha", "vizinha - ok?"))

    def test_fora_do_windows_quem_decide_e_o_sinal(self):
        self.registra()
        for erro, esperado in ((None, self.AVISO), (PermissionError, self.AVISO), (ProcessLookupError, LIMPA)):
            with self.subTest(erro), mock.patch.object(sys, "platform", "linux"), \
                    mock.patch("os.kill", side_effect=erro) as sinal:
                self.assertEqual(self.na_pasta(self.raiz), esperado)
                sinal.assert_called_once_with(os.getpid(), 0)


class SoLeitura(Checagem):
    def test_nao_grava_nada(self):
        raiz = self.repo()
        arquivo = self.escreve(raiz, "a.py", "1\n")
        self.commita(raiz)
        os.utime(arquivo, (ANTES, ANTES))  # índice desatualizado: o `git status` comum o regravaria
        self.escreve(raiz, "novo.py")
        self.escreve(self.casa, ".claude/sessions/1.json", json.dumps({"pid": os.getpid(), "cwd": str(raiz)}))

        def retrato():
            return {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in self.tmp.rglob("*") if p.is_file()}

        antes = retrato()
        self.assertEqual(self.na_pasta(raiz).count("AVISO"), 2)
        self.assertEqual(retrato(), antes)


class EsteRepositorio(Checagem):
    def test_nao_falta_teste_guia_de_testes_nem_lint(self):
        saida = self.saida(REPOSITORIO)
        for guia in ("Testes", "Guia de testes", "Lint e hooks"):
            with self.subTest(guia):
                self.assertIn(f"- ok     {guia}: ", saida)


class PrePush(Checagem):
    def test_aponta_o_hook_o_hooks_path_e_o_pre_commit(self):
        raiz = self.projeto()
        self.assertNotIn("pré-push do projeto", self.saida(raiz))
        config = self.escreve(raiz, ".pre-commit-config.yaml", "# sem pre-push\n")
        self.assertNotIn("pré-push do projeto", self.saida(raiz))
        config.write_text("default_stages: [push]\n", encoding="utf-8")
        self.assertIn("- pré-push do projeto: .pre-commit-config.yaml", self.saida(raiz))
        config.unlink()
        self.escreve(raiz, ".git/hooks/pre-push", "#!/bin/sh\n")
        self.assertIn("- pré-push do projeto: .git/hooks/pre-push", self.saida(raiz))
        self.escreve(raiz, ".ganchos/pre-push", "#!/bin/sh\n")
        self.git("config", "core.hooksPath", ".ganchos", cwd=raiz)
        self.assertIn("- pré-push do projeto: .ganchos/pre-push", self.saida(raiz))
        self.escreve(raiz, ".husky/_/pre-push", "#!/bin/sh\n")
        self.git("config", "core.hooksPath", ".husky/_", cwd=raiz)
        config.unlink(missing_ok=True)
        self.assertNotIn("pré-push do projeto", self.saida(raiz))
        self.escreve(raiz, ".husky/pre-push", "npm test\n")
        self.assertIn("- pré-push do projeto: .husky/pre-push", self.saida(raiz))


class Ferramentas(Checagem):
    def test_so_diz_que_o_arquivo_existe(self):
        raiz = self.projeto()
        self.assertIn("- ferramentas da máquina: não registradas", self.saida(raiz))
        arquivo = self.escreve(self.casa, ".gateflow/ferramentas.md", "python: chame por py -3\n")
        saida = self.saida(raiz)
        self.assertIn(f"- ferramentas da máquina: {arquivo.as_posix()}", saida)
        self.assertNotIn("chame por py -3", saida)


if __name__ == "__main__":
    unittest.main()
