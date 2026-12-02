"""Avaliação da tarefa terminada sem avaliação: o programa que o hook de início de sessão solta."""

import json
import os
import subprocess
import time
import unittest

from apoio import Caso
from test_evaluate import pedido

BRANCH = "feat/14-x"


def plano(numero="14", branch=BRANCH, estado="✅ Merged"):
    return (f"# Plano da issue #{numero} · tela inicial\n- Branch: {branch}\n- Estado: {estado}\n"
            "- Parada pendente: nenhuma\n- Próximo passo: nada\n\n## Decisões\n")


class Base(Caso):
    def setUp(self):
        super().setUp()
        self.projeto = self.repo(origem=True)
        self.avaliacoes = []
        self.estoura = False
        self.lenta = None
        self.registros_de_sinal = []

    def _run(self, cmd, *args, **kwargs):
        if any(str(x).endswith("evaluate.py") for x in cmd):
            self.avaliacoes.append(next(x.split("=", 1)[1] for x in cmd if x.startswith("--branch=")))
            if self.estoura:
                raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))
        if any(str(x).endswith("registro.py") for x in cmd):
            self.registros_de_sinal.append(cmd[cmd.index("--recorte") + 1])
            return subprocess.CompletedProcess(cmd, 0, "", "")
        if self.lenta and "ls-files" in cmd and str(self.lenta) in cmd:
            raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout"))
        return super()._run(cmd, *args, **kwargs)

    def poe(self, texto=None, nome="plano-14.md", raiz=None, pasta="temp"):
        return self.escreve(raiz or self.projeto, f"{pasta}/{nome}", plano() if texto is None else texto)

    def conversa(self, branch=BRANCH, sessao="aaaa1111", texto=None):
        """Uma conversa da branch neste projeto, como o Claude Code grava."""
        arquivo = self.casa / ".claude/projects/exemplo" / f"{sessao}.jsonl"
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        if texto is None:
            evento = pedido(f"{sessao}-1", 1, cwd=str(self.projeto), branch=branch, entrada=10, saida=5)
            texto = json.dumps(evento, separators=(",", ":")) + "\n"
        arquivo.write_text(texto, encoding="utf-8")

    def com_commit(self, branch=BRANCH, na_base=False):
        """A branch da tarefa com um commit próprio, levado ou não à base que o repositório conhece."""
        self.git("switch", "-q", "-c", branch, cwd=self.projeto)
        self.escreve(self.projeto, f"{branch.replace('/', '-')}.txt", "x\n")
        self.git("add", "-A", cwd=self.projeto)
        self.git("commit", "-q", "-m", "tarefa", cwd=self.projeto)
        self.git("switch", "-q", "develop", cwd=self.projeto)
        if na_base:
            self.git("merge", "-q", "--no-ff", "-m", "merge", branch, cwd=self.projeto)
            self.git("push", "-q", "origin", "develop", cwd=self.projeto)

    def inicia(self, cwd=None):
        r = self.roda("avalia_terminadas.py", cwd or self.projeto)
        self.assertEqual((r.codigo, r.saida), (0, ""))

    def registros(self):
        arquivo = self.casa / ".gateflow/evaluations.jsonl"
        return [json.loads(x) for x in arquivo.read_text(encoding="utf-8").splitlines()] if arquivo.is_file() else []

    def tentativas(self):
        arquivo = self.casa / ".gateflow/avaliacao-no-inicio.json"
        if not arquivo.is_file():
            return []
        return [x["tentativas"] for x in json.loads(arquivo.read_text(encoding="utf-8")).values()]


class Terminada(Base):
    def test_estado_concluido_grava_a_linha_com_os_sinais(self):
        self.poe()
        self.conversa()
        self.inicia()
        registro, = self.registros()
        self.assertEqual((registro["tipo"], registro["branches"]), ("branch", [BRANCH]))
        self.assertEqual(registro["total"]["entrada"], 10)
        self.assertTrue(registro["sinais"])
        self.assertFalse((self.casa / ".gateflow/avaliacao-no-inicio.lock").exists())

    def test_com_o_registro_ligado_o_recorte_gravado_vai_ao_registro(self):
        self.poe()
        self.conversa()
        self.escreve(self.casa, ".gateflow/registro.json", '{"repositorio": "dono/nome"}')
        self.inicia()
        registro, = self.registros()
        self.assertEqual(self.registros_de_sinal, [registro["avaliado_em"]])

    def test_sem_o_registro_ligado_ou_sem_linha_gravada_nada_vai_ao_registro(self):
        self.poe()
        self.conversa()
        self.inicia()
        self.poe(plano(numero="15", branch="feat/15-sem-conversa"), nome="plano-15.md")
        self.escreve(self.casa, ".gateflow/registro.json", '{"repositorio": "dono/nome"}')
        self.inicia()
        self.assertEqual(self.registros_de_sinal, [])

    def test_plano_que_a_fila_guardou_ao_limpar(self):
        """A fila só guarda o plano da tarefa entregue: o estado gravado nele não importa."""
        self.poe(plano(estado="🟡 Human Review"), pasta="temp/fila/14/temp")
        self.conversa()
        self.inicia()
        self.assertEqual(self.avaliacoes, [BRANCH])
        self.assertEqual(len(self.registros()), 1)

    def test_pr_aberta_com_a_branch_ja_na_base(self):
        for estado in ("🟣 AI Review", "🟡 Human Review", "🟠 Changes Requested", "🟢 Approved"):
            with self.subTest(estado):
                self.avaliacoes.clear()
                branch = f"feat/{ord(estado[0])}-y"
                self.com_commit(branch, na_base=True)
                self.poe(plano(branch=branch, estado=estado))
                self.inicia()
                self.assertEqual(self.avaliacoes, [branch])

    def test_a_partir_de_um_worktree_o_projeto_e_a_pasta_principal(self):
        outro = self.tmp / "outro"
        self.git("worktree", "add", "-q", "-b", "sessao-nova", str(outro), cwd=self.projeto)
        self.poe()
        self.conversa()
        self.inicia(outro)
        registro, = self.registros()
        self.assertEqual(registro["projetos"], [self.projeto.as_posix()])


class NaoAvalia(Base):
    def test_ja_avaliada(self):
        self.poe()
        self.conversa()
        self.inicia()
        antes = self.registros()
        self.inicia()
        self.assertEqual(self.avaliacoes, [BRANCH])
        self.assertEqual(self.registros(), antes)

    def test_avaliada_em_outro_projeto_nao_vale_para_este(self):
        self.poe()
        self.conversa()
        linha = {"tipo": "branch", "chave": f"{BRANCH}|||/outro/projeto", "branches": [BRANCH]}
        self.escreve(self.casa, ".gateflow/evaluations.jsonl", json.dumps(linha) + "\nlinha ilegível\n")
        self.inicia()
        self.assertEqual(self.avaliacoes, [BRANCH])

    def test_em_andamento(self):
        self.com_commit(na_base=False)
        self.conversa()
        for estado in ("⚪ Planning", "🔵 Coding", "🔴 Blocked", "🟡 Human Review", "🟣 AI Review"):
            with self.subTest(estado):
                self.poe(plano(estado=estado))
                self.inicia()
                self.assertEqual(self.avaliacoes, [])

    def test_branch_nova_sem_commit_esta_na_base_e_segue_em_andamento(self):
        self.git("branch", BRANCH, cwd=self.projeto)
        self.conversa()
        for estado in ("⚪ Planning", "🔵 Coding"):
            with self.subTest(estado):
                self.poe(plano(estado=estado))
                self.inicia()
                self.assertEqual(self.avaliacoes, [])

    def test_plano_que_nao_serve(self):
        antigo = time.time() - 31 * 24 * 3600
        casos = {"sem branch": plano(branch=""), "branch de base": plano(branch="develop"),
                 "branch que vira opção": plano(branch="--salva"), "sem estado": "# Plano\n- Branch: feat/1\n"}
        for nome, texto in casos.items():
            with self.subTest(nome):
                self.poe(texto)
                self.inicia()
                self.assertEqual(self.avaliacoes, [])
        with self.subTest("sem mexida há mais de 30 dias"):
            os.utime(self.poe(), (antigo, antigo))
            self.inicia()
            self.assertEqual(self.avaliacoes, [])
        with self.subTest("commitado"):
            self.escreve(self.projeto, ".gitignore", "")
            self.poe()
            self.commita(self.projeto)
            self.inicia()
            self.assertEqual(self.avaliacoes, [])

    def test_fora_de_um_repositorio(self):
        solta = self.tmp / "solta"
        self.poe(raiz=solta)
        for pasta in (solta, self.tmp / "nada"):
            with self.subTest(pasta.name):
                self.inicia(pasta)
                self.assertEqual(self.avaliacoes, [])
        self.assertFalse((self.casa / ".gateflow").exists())


class Falha(Base):
    """O que ficou sem avaliar não é marcado como avaliado, e a tentativa tem limite."""

    def test_transcricao_ausente_ou_ilegivel(self):
        self.poe()
        for nome, texto in (("ausente", None), ("ilegível", "\x00{isto não é json\n" * 3)):
            with self.subTest(nome):
                if texto:
                    self.conversa(texto=texto)
                self.inicia()
                self.assertEqual(self.registros(), [])

    def test_para_de_tentar_na_terceira(self):
        self.poe()
        for _ in range(5):
            self.inicia()
        self.assertEqual(self.avaliacoes, [BRANCH] * 3)
        self.assertEqual(self.tentativas(), [3])
        self.assertEqual(self.registros(), [])

    def test_a_conversa_que_aparece_depois_ainda_e_avaliada(self):
        self.poe()
        self.inicia()
        self.conversa()
        self.inicia()
        self.assertEqual(len(self.registros()), 1)

    def test_avaliacao_que_passa_do_prazo(self):
        self.poe()
        self.conversa()
        self.estoura = True
        self.inicia()
        self.assertEqual(self.registros(), [])
        self.assertEqual(self.tentativas(), [1])
        self.assertFalse((self.casa / ".gateflow/avaliacao-no-inicio.lock").exists())

    def test_git_lento_num_worktree_nao_derruba_os_outros(self):
        self.lenta = self.tmp / "lento"
        self.git("worktree", "add", "-q", "-b", "outra", str(self.lenta), cwd=self.projeto)
        self.poe(plano(numero="15", branch="feat/15-y"), nome="plano-15.md", raiz=self.lenta)
        self.poe()
        self.inicia()
        self.assertEqual(self.avaliacoes, [BRANCH])

    def test_registro_de_tentativas_ilegivel(self):
        self.poe()
        self.conversa()
        self.escreve(self.casa, ".gateflow/avaliacao-no-inicio.json", "[isto não é o registro")
        self.inicia()
        self.assertEqual(len(self.registros()), 1)


class Limites(Base):
    def test_duas_tarefas_por_inicio_de_sessao_da_mais_nova_a_mais_antiga(self):
        agora = time.time()
        for i, numero in enumerate(("1", "2", "3")):
            arquivo = self.poe(plano(numero=numero, branch=f"feat/{numero}"), nome=f"plano-{numero}.md")
            os.utime(arquivo, (agora - 100 + i, agora - 100 + i))
            self.conversa(f"feat/{numero}", sessao=f"aaaa000{numero}")
        self.inicia()
        self.assertEqual(self.avaliacoes, ["feat/3", "feat/2"])
        self.inicia()
        self.assertEqual(self.avaliacoes, ["feat/3", "feat/2", "feat/1"])
        self.assertEqual(sorted(r["alvo"] for r in self.registros()), ["feat/1", "feat/2", "feat/3"])

    def test_a_mesma_tarefa_em_dois_planos_conta_uma_vez(self):
        self.poe()
        self.poe(pasta="temp/fila/14/temp")
        self.conversa()
        self.inicia()
        self.assertEqual(self.avaliacoes, [BRANCH])

    def test_outra_avaliacao_rodando_segura_esta(self):
        self.poe()
        self.conversa()
        trava = self.escreve(self.casa, ".gateflow/avaliacao-no-inicio.lock", str(os.getpid()))
        self.inicia()
        self.assertEqual(self.avaliacoes, [])
        self.assertTrue(trava.exists())

    def test_trava_de_processo_morto_ou_velha_nao_segura(self):
        self.poe()
        morto = subprocess.Popen(["git", "--version"], stdout=subprocess.DEVNULL)
        morto.wait()
        for nome, pid, idade in (("morto", morto.pid, 60), ("velha", os.getpid(), 3600)):
            with self.subTest(nome):
                self.avaliacoes.clear()
                trava = self.escreve(self.casa, ".gateflow/avaliacao-no-inicio.lock", str(pid))
                os.utime(trava, (time.time() - idade,) * 2)
                self.inicia()
                self.assertEqual(self.avaliacoes, [BRANCH])
                self.assertFalse(trava.exists())


if __name__ == "__main__":
    unittest.main()
