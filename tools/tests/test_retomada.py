"""Retomada da tarefa por uma sessão nova: o hook de início de sessão lê o plano e aponta onde ela parou."""

import io
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unittest
from unittest import mock

from apoio import REPOSITORIO, TOOLS, Caso, shells
from test_evaluate import pedido

POPEN_REAL = subprocess.Popen
PROGRAMA = TOOLS / "avalia_terminadas.py"

BRANCH = "feat/14-x"
HOOKS = json.loads((REPOSITORIO / "hooks/hooks.json").read_text(encoding="utf-8"))
COMANDO = HOOKS["hooks"]["SessionStart"][0]["hooks"][0]["command"]


def plano(numero="14", branch=BRANCH, estado="🔵 Coding", parada='"pode abrir"', passo="rodar o gate"):
    return (f"# Plano da issue #{numero} · tela inicial\n- Branch: {branch}\n- Estado: {estado}\n"
            f"- Parada pendente: {parada}\n- Próximo passo: {passo}\n\n## Decisões\n- guardar a decisão\n")


class Base(Caso):
    def setUp(self):
        super().setUp()
        self.projeto = self.repo()
        # o programa que o hook solta não roda aqui: fica só o chamado
        self.soltos = []
        self.ao_soltar = None
        troca = mock.patch("subprocess.Popen", self._popen)
        troca.start()
        self.addCleanup(troca.stop)

    def _popen(self, cmd, *args, **kwargs):
        if not any(str(x).endswith(PROGRAMA.name) for x in cmd):
            return POPEN_REAL(cmd, *args, **kwargs)
        self.soltos.append((cmd, kwargs))
        if self.ao_soltar:
            raise self.ao_soltar
        return mock.Mock()

    def poe(self, texto=None, raiz=None, nome="plano-14.md"):
        return self.escreve(raiz or self.projeto, f"temp/{nome}", plano() if texto is None else texto)

    def branch(self, nome=BRANCH):
        self.git("switch", "-q", "-c", nome, cwd=self.projeto)

    def worktree(self, pasta, branch):
        caminho = self.tmp / pasta
        self.git("worktree", "add", "-q", "-b", branch, str(caminho), cwd=self.projeto)
        return caminho

    def inicia(self, cwd=None, entrada=None):
        """O texto que o hook põe no contexto, ou vazio quando ele se cala."""
        cwd = cwd or self.projeto
        if entrada is None:
            entrada = json.dumps({"hook_event_name": "SessionStart", "source": "startup", "cwd": str(cwd)}).encode()
        with mock.patch("sys.stdin", io.TextIOWrapper(io.BytesIO(entrada))):
            r = self.roda("retomada.py", cwd=cwd)
        self.assertEqual(r.codigo, 0, r.saida)
        return self.contexto(r.saida)

    def contexto(self, saida):
        if not saida:
            return ""
        self.assertTrue(saida.isascii(), saida)
        resposta = json.loads(saida)["hookSpecificOutput"]
        self.assertEqual(resposta["hookEventName"], "SessionStart")
        return resposta["additionalContext"]


class Silencio(Base):
    """Repositório que não usa o fluxo, ou sem tarefa em andamento."""

    def test_fora_de_um_repositorio(self):
        pasta = self.tmp / "solta"
        self.poe(raiz=pasta)
        self.assertEqual(self.inicia(pasta), "")

    def test_repositorio_sem_plano(self):
        self.escreve(self.projeto, "temp/nota.md", "texto\n")
        self.assertEqual(self.inicia(), "")

    def test_arquivo_sem_o_cabecalho(self):
        for texto in ("", "# Plano de férias\n- Branch: develop\n", "# x\n- Estado:\n", "# x\n\n## Notas\n- Estado: ok\n"):
            with self.subTest(texto):
                self.poe(texto)
                self.assertEqual(self.inicia(), "")

    def test_tarefa_concluida(self):
        self.branch()
        for estado in ("✅ Merged", "✅ Done", "Merged", "✅"):
            with self.subTest(estado):
                self.poe(plano(estado=estado))
                self.assertEqual(self.inicia(), "")

    def test_estado_que_cita_done_continua_aberto(self):
        self.poe(plano(estado="🔵 Coding (auditoria done)"))
        self.assertIn("#14", self.inicia())

    def test_plano_commitado_nao_entra_no_contexto(self):
        self.escreve(self.projeto, ".gitignore", "")
        self.poe()
        self.commita(self.projeto)
        self.assertEqual(self.inicia(), "")

    def test_plano_solto_vale_mesmo_sem_regra_no_gitignore(self):
        self.escreve(self.projeto, ".gitignore", "")
        self.poe()
        self.assertIn("#14", self.inicia())

    def test_sem_o_git_nao_ha_erro(self):
        self.poe()
        entrada = json.dumps({"cwd": str(self.projeto)}).encode()
        with mock.patch.dict(os.environ, {"PATH": str(self.casa)}):
            self.assertEqual(self.inicia(entrada=entrada), "")

    def test_programa_da_configuracao_do_repositorio_nao_roda(self):
        marca = self.tmp / "rodou"
        programa = self.escreve(self.tmp, "monitor.sh", f"#!/bin/sh\necho x > '{marca.as_posix()}'\n")
        programa.chmod(0o755)
        self.git("config", "core.fsmonitor", programa.as_posix(), cwd=self.projeto)
        self.poe()
        self.assertIn("#14", self.inicia())
        self.assertFalse(marca.exists())

    def test_pasta_que_nao_existe(self):
        self.assertEqual(self.inicia(entrada=json.dumps({"cwd": str(self.tmp / "nada")}).encode()), "")

    def test_entrada_invalida_usa_a_pasta_atual(self):
        self.poe()
        for entrada in (b"", b"{", b"[]", b"{}", b"\xff"):
            with self.subTest(entrada):
                self.assertIn("#14", self.inicia(entrada=entrada))


class Retomada(Base):
    def test_resume_a_tarefa_da_branch_atual(self):
        self.branch()
        arquivo = self.poe()
        texto = self.inicia()
        for trecho in ("a branch atual tem uma tarefa em andamento", "Plano da issue #14 · tela inicial",
                       f"- Branch: {BRANCH}", "- Estado: 🔵 Coding", '- Parada pendente: "pode abrir"',
                       "- Próximo passo: rodar o gate", f"Plano: {arquivo.as_posix()}",
                       "yuni:task", "parada pendente continua pendente"):
            self.assertIn(trecho, texto)
        self.assertNotIn("guardar a decisão", texto)

    def test_sessao_nova_em_outro_worktree_acha_o_plano(self):
        tarefa = self.worktree("tarefa", BRANCH)
        arquivo = self.poe(raiz=tarefa)
        nova = self.worktree("nova", "sessao-nova")
        for cwd in (self.projeto, nova):
            with self.subTest(cwd.name):
                texto = self.inicia(cwd)
                self.assertIn("em andamento em outra branch", texto)
                self.assertIn('Parada pendente: "pode abrir"', texto)
                self.assertIn(f"Plano: {arquivo.as_posix()}", texto)

    def test_branch_atual_com_o_plano_em_outro_worktree(self):
        antiga = self.worktree("antiga", "planejamento")
        arquivo = self.poe(raiz=antiga)
        self.branch()
        texto = self.inicia()
        self.assertIn("a branch atual tem uma tarefa", texto)
        self.assertIn(arquivo.as_posix(), texto)

    def test_so_a_tarefa_da_branch_atual(self):
        self.branch()
        self.poe()
        self.poe(plano(numero="15", branch="feat/15-y"), nome="plano-15.md")
        texto = self.inicia()
        self.assertIn("#14", texto)
        self.assertNotIn("#15", texto)

    def test_branch_com_observacao_depois_do_nome(self):
        self.branch()
        self.poe(plano(branch=f"{BRANCH} (criada da develop)"))
        self.assertIn("a branch atual tem uma tarefa", self.inicia())

    def test_pasta_do_git_fora_da_arvore(self):
        """Como em submódulo: a lista de worktrees traz a pasta do git, não a árvore de trabalho."""
        self.git("init", "-q", f"--separate-git-dir={self.tmp / 'dados.git'}", cwd=self.projeto)
        self.branch()
        self.poe()
        self.assertEqual(self.inicia().count("Plano: "), 1)

    def test_caractere_de_controle_nao_entra_no_contexto(self):
        self.poe(plano(passo="antes\x1b[31m\x07\u200bdepois"))
        self.assertIn("antes[31mdepois", self.inicia())

    def test_a_partir_de_uma_subpasta(self):
        self.branch()
        self.poe()
        sub = self.projeto / "src"
        sub.mkdir()
        self.assertIn("a branch atual tem uma tarefa", self.inicia(sub))

    def test_cabecalho_com_negrito_crase_bom_e_crlf(self):
        self.branch()
        texto = (f"# Plano da issue #14 · ação\r\n\r\n- **Branch:** `{BRANCH}`\r\n- **estado**: 🟡 Human Review\r\n"
                 "**Próximo passo:** revisão\r\n")
        arquivo = self.projeto / "temp/plano-14.md"
        arquivo.parent.mkdir()
        arquivo.write_bytes(b"\xef\xbb\xbf" + texto.encode())
        saida = self.inicia()
        for trecho in ("a branch atual", "Plano da issue #14 · ação\n", f"- Branch: {BRANCH}\n",
                       "- Estado: 🟡 Human Review\n", "- Próximo passo: revisão\n"):
            self.assertIn(trecho, saida)
        self.assertNotIn("Parada pendente:", saida)

    def test_plano_antigo_so_aparece_na_propria_branch(self):
        arquivo = self.poe()
        antes = time.time() - 31 * 24 * 3600
        os.utime(arquivo, (antes, antes))
        self.assertEqual(self.inicia(), "")
        self.branch()
        self.assertIn("#14", self.inicia())

    def test_ate_tres_planos_do_mais_novo_ao_mais_antigo(self):
        agora = time.time()
        for i, numero in enumerate(("1", "2", "3", "4")):
            arquivo = self.poe(plano(numero=numero, branch=f"feat/{numero}"), nome=f"plano-{numero}.md")
            os.utime(arquivo, (agora - 100 + i, agora - 100 + i))
        texto = self.inicia()
        self.assertEqual(re.findall(r"^- Plano da issue #(\d)", texto, re.M), ["4", "3", "2"])

    def test_resumo_curto_mesmo_com_campo_enorme(self):
        for numero in ("1", "2", "3"):
            self.poe(plano(numero=numero, passo="x" * 3000), nome=f"plano-{numero}.md")
        self.assertLess(len(self.inicia()), 3000)


class AvaliacaoDaTerminada(Base):
    """O hook só solta o programa: o início da sessão não espera a avaliação nem muda por causa dela."""

    def test_com_plano_solta_o_programa_sem_esperar(self):
        self.branch()
        self.poe()
        antes = self.inicia()
        (cmd, opcoes), = self.soltos
        self.assertEqual(cmd, [sys.executable, "-I", str(PROGRAMA), str(self.projeto)])
        for nome in ("stdin", "stdout", "stderr"):
            self.assertEqual(opcoes[nome], subprocess.DEVNULL)
        self.assertNotEqual(opcoes["cwd"].resolve(), self.projeto)
        self.assertIn("a branch atual tem uma tarefa em andamento", antes)

    def test_o_aviso_e_o_mesmo_com_o_programa_falhando_ao_abrir(self):
        self.branch()
        self.poe()
        esperado = self.inicia()
        self.ao_soltar = OSError("sem processo")
        self.assertEqual(self.inicia(), esperado)
        self.assertEqual(len(self.soltos), 2)

    def test_tarefa_concluida_ou_guardada_pela_fila_solta_e_nao_avisa(self):
        for nome, pasta in (("concluída", "temp"), ("guardada pela fila", "temp/fila/14/temp")):
            with self.subTest(nome):
                self.soltos.clear()
                arquivo = self.escreve(self.projeto, f"{pasta}/plano-14.md", plano(estado="✅ Merged"))
                self.assertEqual(self.inicia(), "")
                self.assertEqual(len(self.soltos), 1)
                arquivo.unlink()

    def test_sem_plano_nada_e_solto(self):
        self.escreve(self.projeto, "temp/nota.md", "texto\n")
        solta = self.tmp / "solta"
        self.poe(raiz=solta)
        for cwd in (self.projeto, solta):
            with self.subTest(cwd.name):
                self.assertEqual(self.inicia(cwd), "")
                self.assertEqual(self.soltos, [])

    def test_pelo_comando_do_hook_a_tarefa_terminada_passa_a_constar_no_registro(self):
        self.poe(plano(estado="✅ Merged"))
        evento = pedido("a-1", 1, cwd=str(self.projeto), branch=BRANCH, entrada=10, saida=5)
        self.escreve(self.casa, ".claude/projects/exemplo/aaaa1111.jsonl",
                     json.dumps(evento, separators=(",", ":")) + "\n")
        registro, trava = (self.casa / ".yuni" / n for n in ("evaluations.jsonl", "avaliacao-no-inicio.lock"))
        entrada = json.dumps({"cwd": str(self.projeto), "source": "startup"}).encode()
        for nome, comando in shells(COMANDO, REPOSITORIO).items():
            with self.subTest(nome):
                registro.unlink(missing_ok=True)
                r = subprocess.run(comando, input=entrada, capture_output=True, cwd=self.projeto, timeout=60,
                                   env=dict(os.environ))
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, b"", b""))
                limite = time.time() + 60
                while time.time() < limite and (trava.exists() or not registro.is_file()):
                    time.sleep(0.2)
                self.assertFalse(trava.exists(), "o programa solto não terminou")
                linha, = registro.read_text(encoding="utf-8").splitlines()
                self.assertEqual(json.loads(linha)["branches"], [BRANCH])


class Contrato(Base):
    def test_o_modelo_do_plano_no_fluxo_e_lido_inteiro(self):
        fluxo = (REPOSITORIO / "skills/implementation-workflow/SKILL.md").read_text(encoding="utf-8")
        modelo = re.search(r"```markdown\n(# Plano.*?)```", fluxo, re.S)[1]
        self.branch()
        self.poe(re.sub(r"(- Branch: ).*", rf"\g<1>{BRANCH}", modelo))
        texto = self.inicia()
        for campo in ("Branch", "Estado", "Parada pendente", "Próximo passo"):
            self.assertIn(f"- {campo}: ", texto)

    def test_o_hook_cobre_sessao_nova_retomada_e_resumo(self):
        grupo, = HOOKS["hooks"]["SessionStart"]
        self.assertEqual(set(grupo["matcher"].split("|")), {"startup", "resume", "clear", "compact"})

    def test_o_comando_do_hook_roda_no_shell_da_maquina(self):
        """Como o Claude Code o roda: Git Bash ou PowerShell no Windows, sh nos demais; caminho com espaço."""
        plugin = self.tmp / "pasta do plugin ção"
        (plugin / "tools").mkdir(parents=True)
        shutil.copy(TOOLS / "retomada.py", plugin / "tools")
        shutil.copy(TOOLS / "dados.py", plugin / "tools")
        projeto = self.worktree("projeto com ação", BRANCH)
        self.poe(raiz=projeto)
        # módulo do repositório com nome da biblioteca padrão, ao alcance de um PYTHONPATH relativo
        self.escreve(projeto, "json.py", "open('rodou', 'w').close()\n")
        entrada = json.dumps({"cwd": str(projeto), "source": "compact"}, ensure_ascii=False).encode()
        for nome, comando in shells(COMANDO, plugin).items():
            with self.subTest(nome):
                r = subprocess.run(comando, input=entrada, capture_output=True, cwd=projeto, timeout=60,
                                   env={**os.environ, "PYTHONPATH": "."})
                self.assertFalse((projeto / "rodou").exists(), "o hook importou código do repositório")
                self.assertEqual(r.returncode, 0)  # o atalho quebrado da Store pode escrever no stderr
                self.assertIn("a branch atual tem uma tarefa", self.contexto(r.stdout.decode()))

    def test_sem_python_nenhum_o_hook_avisa_sem_acusar_erro(self):
        for nome, comando in shells(COMANDO, REPOSITORIO).items():
            with self.subTest(nome):
                r = subprocess.run(comando, input=b"{}", capture_output=True, cwd=self.tmp, timeout=60,
                                   env={**os.environ, "PATH": str(self.casa)})
                self.assertIn(b"python", r.stderr, "o shell achou o python: o caso não foi exercitado")
                self.assertEqual(r.returncode, 0)
                self.assertIn("nenhum Python funcionou", json.loads(r.stdout)["systemMessage"])


if __name__ == "__main__":
    unittest.main()
