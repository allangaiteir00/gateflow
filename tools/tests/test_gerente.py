"""O gerenciador com um `claude` falso (um processo de verdade) e o git de verdade."""
import contextlib
import io
import json
import os
import re
import runpy
import shutil
import subprocess
import sys
import threading
import time
import unittest
from unittest import mock

from apoio import TOOLS
from test_fila import URL, CasoFila

sys.path.insert(0, str(TOOLS))
import hello  # noqa: E402  (para trocar a janela do Windows Hello por uma resposta de ensaio)

POPEN_REAL = subprocess.Popen
WHICH_REAL = shutil.which
FALSO = "claude-falso"

# lê o roteiro da pasta em que roda, anota o chamado, grava o plano e devolve o evento `result`; com `etapas`,
# grava o plano de cada uma e só segue quando o teste cria o arquivo `<pasta>.segue-<i>`
CLAUDE_FALSO = r'''
import json, os, sys, time
from pathlib import Path

dados = Path(os.environ["FALSO_DIR"])
pasta, args = Path.cwd(), sys.argv[1:]
pedido = sys.stdin.buffer.read().decode("utf-8")
sessao = args[args.index("--resume" if "--resume" in args else "--session-id") + 1]
registro = Path(os.environ["FALSO_REGISTRO"])
abertas = json.loads(registro.read_text(encoding="utf-8"))["abertas"] if registro.exists() else {}
chamada = {"pasta": pasta.name, "args": args, "pedido": pedido, "sessao": sessao,
           "reservada": sessao in abertas.values(), "envio": os.environ.get("GATEFLOW_ENVIO")}
feitas = len(list(dados.glob(f"chamada-{pasta.name}-*.json")))
(dados / f"chamada-{pasta.name}-{feitas + 1}.json").write_text(json.dumps(chamada), encoding="utf-8")
roteiro = dados / f"{pasta.name}.json"
r = json.loads(roteiro.read_text(encoding="utf-8")) if roteiro.exists() else {}
time.sleep(r.get("dorme", 0))
n =pasta.name.removeprefix("fila-")
def grava(estado, parada, passo="", mais=""):
    (pasta / "temp").mkdir(exist_ok=True)
    (pasta / "temp" / f"plano-{n}.md").write_text(
        f"# Plano da issue #{n}\n- Branch: feat/{n}-algo\n- Estado: {estado}\n{mais}"
        f"- Parada pendente: {parada}\n- Próximo passo: {passo}\n", encoding="utf-8")
for i, (estado, passo, *mais) in enumerate(r.get("etapas", []), 1):
    if estado:
        grava(estado, "nenhuma", passo, *mais)
    limite = time.time() + 50
    while not (dados / f"{pasta.name}.segue-{i}").exists() and time.time() < limite:
        time.sleep(0.05)
if n.isdigit() and r.get("plano", True):
    grava(r.get("estado", "⚪ Planning"), r.get("parada", "implemento?"), mais=r.get("cabecalho", ""))
print(json.dumps({"type": "system", "subtype": "init", "session_id": sessao}))
if r.get("sem_resultado"):
    print("caiu no meio")
else:
    tipo = r.get("tipo", "success")
    print(json.dumps({"type": "result", "subtype": tipo, "is_error": tipo != "success", "session_id": sessao,
                      "total_cost_usd": r.get("custo", 0.25), "result": r.get("texto", "TEXTO-DA-TAREFA")}))
'''


class CasoGerente(CasoFila):
    def setUp(self):
        super().setUp()
        self.falso = self.tmp / "falso"
        self.falso.mkdir()
        (self.falso / "claude.py").write_text(CLAUDE_FALSO, encoding="utf-8")
        config = self.casa / ".claude"
        (config / "sessions").mkdir(parents=True)
        self.registro = self.raiz / ".git" / "gateflow" / "filas" / "1" / "fila.json"
        ambiente = mock.patch.dict(os.environ, {
            "CLAUDE_CODE_EXECPATH": FALSO, "CLAUDE_CONFIG_DIR": str(config),
            "FALSO_DIR": str(self.falso), "FALSO_REGISTRO": str(self.registro)})
        ambiente.start()
        self.addCleanup(ambiente.stop)
        for herdada in ("GATEFLOW_ENVIO", "GATEFLOW_PORTOES"):  # o `stop` as devolve
            os.environ.pop(herdada, None)
        self.filhos = []
        self.ao_dormir = []
        self.segurados = False
        self.adiante = 0
        self.claude_no_path = "claude"
        self.falsos = {FALSO}
        self.chamados = []
        monotonico, relogio = time.monotonic, time.time
        for alvo, falso in (("subprocess.Popen", self._popen), ("time.sleep", self._dorme),
                            ("shutil.which", self._which),
                            ("time.monotonic", lambda: monotonico() + self.adiante),
                            ("time.time", lambda: relogio() + self.adiante)):
            troca = mock.patch(alvo, falso)
            troca.start()
            self.addCleanup(troca.stop)
        self.addCleanup(self.espera_turnos)

    def _popen(self, cmd, *args, **kwargs):
        if cmd[0] not in self.falsos:
            return POPEN_REAL(cmd, *args, **kwargs)
        self.chamados.append(cmd[0])
        processo = POPEN_REAL([sys.executable, str(self.falso / "claude.py"), *cmd[1:]], *args, **kwargs)
        self.filhos.append(processo)
        return processo

    def _which(self, nome, *args, **kwargs):
        return self.claude_no_path if nome == "claude" else WHICH_REAL(nome, *args, **kwargs)

    def grava_estado(self, dados):
        (self.raiz / ".git" / "gateflow" / "filas" / "1" / "gerente.json").write_text(json.dumps(dados), encoding="utf-8")

    def fila_gravada(self):
        return json.loads(self.registro.read_text(encoding="utf-8"))

    def _dorme(self, segundos):
        if segundos < 1:
            return
        self.adiante += segundos
        self.espera_turnos()
        self.assertLess(self.adiante, 3600, "o acompanhamento não voltou")
        if self.ao_dormir:
            self.ao_dormir.pop(0)()

    def espera_turnos(self):
        if self.segurados:  # o turno espera o teste: quem o solta é `segue`
            return
        for processo in self.filhos:
            processo.wait(timeout=60)

    def gerente(self, *args, codigo=0):
        r = self.roda("gerente.py", *args, cwd=self.raiz)
        self.assertEqual(r.codigo, codigo, r.saida)
        return r.saida

    def roteiro(self, nome, **dados):
        (self.falso / f"{nome}.json").write_text(json.dumps(dados), encoding="utf-8")

    def segura(self, n, *etapas, **dados):
        """O turno da tarefa grava o plano de cada etapa (estado, próximo passo e, havendo, linhas a mais do
        cabeçalho) e espera o `segue`."""
        self.roteiro(f"fila-{n}", etapas=etapas, **dados)
        if not self.segurados:
            self.segurados = True
            self.addCleanup(self.solta_turnos)

    def segue(self, n, etapa, ate=None):
        """Solta a etapa e, com `ate`, espera o plano da seguinte trazer o trecho."""
        (self.falso / f"fila-{n}.segue-{etapa}").write_text("", encoding="utf-8")
        if ate:
            self.espera_plano(n, ate)

    def espera_plano(self, n, trecho):
        plano, espera = self.pasta(n) / "temp" / f"plano-{n}.md", threading.Event()
        for _ in range(600):
            with contextlib.suppress(OSError):
                if trecho in plano.read_text(encoding="utf-8"):
                    return
            espera.wait(0.05)
        self.fail(f"o plano de #{n} não chegou a: {trecho}")

    def solta_turnos(self):
        for i in range(1, 10):
            for arquivo in self.falso.glob("fila-*.json"):
                (self.falso / f"{arquivo.stem}.segue-{i}").write_text("", encoding="utf-8")
        self.segurados = False
        self.espera_turnos()

    def chamadas(self, nome="*"):
        arquivos = sorted(self.falso.glob(f"chamada-{nome}-*.json"))
        return [json.loads(a.read_text(encoding="utf-8")) for a in arquivos]

    def estado(self):
        return json.loads((self.raiz / ".git" / "gateflow" / "filas" / "1" / "gerente.json").read_text(encoding="utf-8"))

    def pasta(self, n):
        return self.raiz / ".claude" / "worktrees" / f"fila-{n}"

    def abre(self, *tarefas):
        """Epic #1 com as tarefas; abre, espera os turnos e lê as paradas."""
        self.epic(1, *tarefas)
        self.gerente("inicia", "1")
        self.espera_turnos()
        return self.gerente("acompanha")

    def marca(self, n, **trocas):
        """A anotação que o portão grava ao perguntar ao dev sobre a parada atual da tarefa."""
        tarefa = self.estado()["tarefas"][str(n)]
        visto = {"sessao": tarefa["sessao"], "turno": tarefa["turnos"][-1]["k"], "ramo": f"feat/{n}-algo", **trocas}
        return self.escreve(self.raiz, f".git/gateflow/abrir-{n}.json", json.dumps(visto))

    def trabalha(self, n):
        """Na pasta da tarefa: branch com um commit, enviado ao remoto."""
        pasta, ramo = self.pasta(n), f"feat/{n}-algo"
        self.git("switch", "-q", "-c", ramo, cwd=pasta)
        self.escreve(pasta, f"entrega-{n}.txt", "feito")
        sha = self.commita(pasta, f"entrega {n}")
        self.git("push", "-q", "origin", ramo, cwd=pasta)
        return ramo, sha

    def entrega(self, n, corpo=""):
        ramo, sha = self.trabalha(n)
        self.mergeia(ramo)
        self.pr(50 + n, f"Closes #{n}\n\n{corpo}", cabeca=ramo, ponta=sha)
        return ramo

    def sessao_viva(self, sessao="outra", pasta=None):
        arquivo = self.casa / ".claude" / "sessions" / "1.json"
        arquivo.write_text(json.dumps({"pid": os.getpid(), "sessionId": sessao,
                                       "cwd": str(pasta or self.tmp)}), encoding="utf-8")
        return arquivo


class Abertura(CasoGerente):
    def test_previa_mostra_e_nao_grava_nem_abre(self):
        self.epic(1, 2, 3)
        self.issue(3, "- **Bloqueada por:** #2.")
        saida = self.gerente("previa", "1")
        self.assertIn("nada foi gravado nem aberto", saida)
        self.assertIn("pronta #2", saida)
        self.assertIn("esperando #3 · espera #2", saida)
        self.assertFalse(self.registro.exists())
        self.assertFalse((self.raiz / ".git" / "gateflow" / "filas" / "1" / "gerente.json").exists())
        self.assertFalse((self.raiz / ".claude").exists())
        self.assertEqual(self.chamadas(), [])

    def test_sem_fila_mostra_os_epics_e_o_acompanhamento_recusa(self):
        self.epic(1, 2)
        self.assertIn("#1 · 1 pendentes", self.gerente())
        self.assertIn("sem fila gravada", self.gerente("acompanha", codigo=1))
        self.assertEqual(self.chamadas(), [])

    def test_abre_as_prontas_cada_uma_no_seu_worktree_com_a_reserva_gravada(self):
        self.epic(1, 2, 3, 4)
        self.issue(4, "- **Bloqueada por:** #2.")
        saida = self.gerente("inicia", "1", "--modelo", "sonnet", "--esforco", "low")
        self.espera_turnos()
        self.assertIn("rodando: #2, #3", saida)
        self.assertIn("esperando #4 · espera #2", saida)
        # o turno já pode ter gravado o plano: a etapa de cada uma é opcional aqui
        self.assertRegex(saida, r"título: 🔵 · fila 1 · 0/3 concluída\(s\) · rodando #2( \w+)?, #3( \w+)? · esperando #4\n")
        for n in (2, 3):
            (chamada,) = self.chamadas(f"fila-{n}")
            self.assertTrue(chamada["reservada"], "o processo abriu antes de a sessão ir para o registro")
            self.assertTrue(chamada["pedido"].startswith(f"/gateflow:start {n}\n"), chamada["pedido"])
            args = " ".join(chamada["args"])
            for trecho in ("-p --output-format stream-json --verbose", "--permission-mode auto",
                           "--max-budget-usd 15.00", f"--session-id {chamada['sessao']}", "--model sonnet",
                           "--effort low"):
                self.assertIn(trecho, args)
            self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.pasta(n)),
                             self.git("rev-parse", "origin/develop", cwd=self.raiz))
        self.assertEqual(self.chamadas("fila-4"), [])
        self.assertEqual(self.git("status", "--porcelain", cwd=self.raiz), "")

    def test_plugin_de_uma_pasta_toma_o_lugar_do_instalado(self):
        self.epic(1, 2)
        self.gerente("inicia", "1", "--plugin", str(self.falso))
        self.espera_turnos()
        (chamada,) = self.chamadas("fila-2")
        args = chamada["args"]
        self.assertEqual(args[args.index("--plugin-dir") + 1], str(self.falso))
        trocados = json.loads(args[args.index("--settings") + 1])["enabledPlugins"]
        self.assertEqual(trocados, {"gateflow@gateflow": False, "gateflow@inline": True})

    def test_temp_nao_ignorado_pelo_projeto_vai_para_o_exclude_da_raiz(self):
        self.escreve(self.raiz, ".gitignore", "")
        self.abre(2)
        exclui = (self.raiz / ".git" / "info" / "exclude").read_text(encoding="utf-8").splitlines()
        self.assertIn("/temp/", exclui)

    def test_fila_retomada_nao_abre_a_mesma_tarefa_duas_vezes(self):
        self.abre(2, 3)
        self.gerente("inicia", "1")
        self.espera_turnos()
        self.gerente("acompanha")
        self.gerente()
        self.assertEqual([c["pasta"] for c in self.chamadas()], ["fila-2", "fila-3"])

    def test_reserva_sem_processo_avisa_so_depois_de_um_tempo_e_nao_reabre(self):
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.espera_turnos()
        dados = self.estado()
        dados["tarefas"]["2"]["turnos"] = []  # como se o programa tivesse caído antes de abrir o processo
        arquivo = self.raiz / ".git" / "gateflow" / "filas" / "1" / "gerente.json"
        arquivo.write_text(json.dumps(dados), encoding="utf-8")
        self.assertNotIn("não chegou a abrir", self.gerente("acompanha"))
        self.adiante += 61
        saida = self.gerente("acompanha")
        self.assertIn("#2 · a sessão foi reservada e não chegou a abrir", saida)
        self.assertIn("`libera 2`", saida)
        self.assertEqual(len(self.chamadas()), 1)

    def test_pasta_que_ja_existe_nao_vira_sessao(self):
        self.epic(1, 2)
        self.escreve(self.pasta(2), "meu.txt", "guardar")
        saida = self.gerente("inicia", "1")
        self.assertIn("não abri #2", saida)
        self.assertEqual(self.chamadas(), [])
        self.assertEqual(json.loads(self.registro.read_text(encoding="utf-8"))["abertas"], {})
        self.assertTrue((self.pasta(2) / "meu.txt").is_file())
        resumo = self.gerente()
        self.assertIn("pronta e não aberta: #2 · a pasta", resumo)
        self.assertIn("resolvido o motivo, rode `acompanha`", resumo)
        self.assertRegex(resumo, r"(?m)^  \[!\] ⏸ #2 tarefa 2 · com você: não abriu · a pasta")
        (self.pasta(2) / "meu.txt").unlink()
        self.pasta(2).rmdir()
        self.assertIn("abri #2", self.gerente("acompanha"))
        self.assertEqual(self.estado()["falhas"], {})

    def test_falha_ao_abrir_desfaz_a_reserva(self):
        self.epic(1, 2)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_EXECPATH": str(self.tmp / "nao-existe")}):
            saida = self.gerente("inicia", "1")
        self.assertIn("não abri #2", saida)
        self.assertEqual(json.loads(self.registro.read_text(encoding="utf-8"))["abertas"], {})
        self.assertEqual(self.estado()["tarefas"], {})
        self.assertFalse(self.pasta(2).exists())

    def test_um_acompanhamento_por_vez(self):
        self.abre(2)
        arquivo = self.raiz / ".git" / "gateflow" / "filas" / "1" / "gerente.json"
        dados = self.estado()
        pai = os.getppid()
        dados["espera"] = {"pid": pai, "batida": time.time()}
        arquivo.write_text(json.dumps(dados), encoding="utf-8")
        self.assertIn("já há um acompanhamento", self.gerente("acompanha", codigo=1))

    def test_sem_subcomando_colhe_o_que_acabou(self):
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.espera_turnos()
        saida = self.gerente()
        self.assertIn('#2 parou em "implemento?"', saida)
        self.assertIn("com você: #2", saida)

    def test_previa_e_escopo_novo_voltam_a_base_padrao(self):
        self.abre(2)
        dados = self.fila_gravada()
        dados["base"] = "main"
        self.registro.write_text(json.dumps(dados), encoding="utf-8")
        self.assertIn("base develop", self.gerente("previa", "1"))
        self.gerente("inicia", "1")
        self.assertEqual(self.fila_gravada()["base"], "")

    def test_opcoes_da_fila_gravada_ficam_quando_nao_sao_pedidas(self):
        self.epic(1, 2)
        self.gerente("inicia", "1", "--teto", "3", "--modelo", "sonnet")
        self.espera_turnos()
        saida = self.gerente("inicia", "1")
        self.assertIn("mantido da fila gravada: teto US$ 3,00, modelo sonnet", saida)
        self.gerente("inicia", "1", "--modelo", "haiku")
        opcoes = self.estado()["opcoes"]
        self.assertEqual((opcoes["teto"], opcoes["modelo"]), (3.0, "haiku"))

    def test_tarefa_nova_no_epic_entra_com_o_sim_do_dev(self):
        self.abre(2)
        self.epic(1, 2, 3)
        self.assertIn("inclui 3", self.gerente("acompanha"))
        self.assertEqual(self.chamadas("fila-3"), [])
        self.assertIn("na fila: #3", self.gerente("inclui", "3"))
        self.gerente("acompanha")
        self.espera_turnos()
        self.assertEqual(len(self.chamadas("fila-3")), 1)

    def test_libera_apaga_o_worktree_limpo_e_a_tarefa_abre_de_novo(self):
        self.abre(2)
        saida = self.gerente("libera", "2")
        self.assertIn("liberada: #2", saida)
        self.assertNotIn("mantido", saida)
        self.assertFalse(self.pasta(2).exists())
        self.assertTrue((self.raiz / "temp" / "fila" / "2" / "temp" / "plano-2.md").is_file())
        self.assertEqual(self.estado()["tarefas"], {})
        self.assertEqual(self.fila_gravada()["abertas"], {})
        self.gerente("acompanha")
        self.espera_turnos()
        primeira, segunda = self.chamadas("fila-2")
        self.assertNotEqual(primeira["sessao"], segunda["sessao"])

    def test_libera_recusa_sessao_aberta_e_mantem_worktree_com_mudanca(self):
        self.abre(2)
        arquivo = self.sessao_viva(pasta=self.pasta(2))
        self.assertIn("está aberta em outro lugar", self.gerente("libera", "2", codigo=1))
        arquivo.unlink()
        self.escreve(self.pasta(2), "rascunho.txt", "não commitado")
        saida = self.gerente("libera", "2")
        self.assertRegex(saida, r"mantido: #2 · .*mudança sem commit")
        self.assertTrue((self.pasta(2) / "rascunho.txt").is_file())

    def test_ambiente_guarda_a_configuracao_do_usuario(self):
        ambiente = runpy.run_path(str(TOOLS / "gerente.py"))["ambiente"]
        variaveis = {"CLAUDECODE": "1", "CLAUDE_CODE_GIT_BASH_PATH": "x", "CLAUDE_CODE_USE_BEDROCK": "1",
                     "CLAUDE_CODE_HOST_SESSION_ID": "x", "ANTHROPIC_BASE_URL": "x", "CLAUDE_CODE_OAUTH_TOKEN": "x",
                     "OUTRA": "x"}
        ficam = {"CLAUDE_CODE_GIT_BASH_PATH", "CLAUDE_CODE_USE_BEDROCK", "OUTRA"}
        do_terminal = {"ANTHROPIC_BASE_URL", "CLAUDE_CODE_OAUTH_TOKEN"}
        for entrada, esperadas in (("claude-desktop", ficam), ("cli", ficam | do_terminal)):
            with mock.patch.dict(os.environ, {**variaveis, "CLAUDE_CODE_ENTRYPOINT": entrada}):
                self.assertEqual(set(variaveis) & set(ambiente()), esperadas, entrada)
        for dentro_do_claude in ("1", ""):  # a liberação nunca é herdada
            with mock.patch.dict(os.environ, {"CLAUDECODE": dentro_do_claude, "GATEFLOW_ENVIO": "2:feat/2-algo"}):
                self.assertNotIn("GATEFLOW_ENVIO", ambiente())


class Paradas(CasoGerente):
    def test_cada_parada_aparece_uma_vez_com_a_forma_de_responder(self):
        saida = self.abre(2)
        (linha,) = re.findall(r"(?m)^#2 parou em .*$", saida)
        self.assertIn('parou em "implemento?"', linha)
        self.assertIn("gasto US$ 0,25 de US$ 15,00", linha)
        self.assertIn('responde 2 "<resposta>"', linha)
        self.assertIn("com você: #2 (implemento?)", saida)
        self.assertIn("título: 🟡 · fila 1 · 0/1 concluída(s) · com você #2 (implemento?)", saida)
        self.assertIn("\n  > TEXTO-DA-TAREFA", saida)
        arquivo = self.raiz / "temp" / "fila" / "2" / "parada-1.md"
        self.assertIn(arquivo.as_posix(), linha)
        self.assertIn("TEXTO-DA-TAREFA", arquivo.read_text(encoding="utf-8"))
        outra = self.gerente("acompanha")
        self.assertNotIn("parou em", outra)
        self.assertIn("com você: #2", outra)

    def test_a_resposta_volta_para_a_mesma_sessao_com_o_teto_que_resta(self):
        self.abre(2)
        self.roteiro("fila-2", custo=0.75, parada="posso usar a opção B?")
        self.gerente("responde", "2", "sim, implemente: ação já")
        self.espera_turnos()
        primeira, segunda = self.chamadas("fila-2")
        self.assertEqual(segunda["sessao"], primeira["sessao"])
        self.assertEqual(segunda["pedido"], "sim, implemente: ação já")
        self.assertIn("--resume", segunda["args"])
        self.assertIn("14.75", segunda["args"])
        self.assertIn("posso usar a opção B?", self.gerente("acompanha"))

    def test_relatorio_longo_sai_citado_e_cortado(self):
        self.roteiro("fila-2", texto="PRIMEIRA\n\n- abrir 2\n" + "y" * 2000)
        saida = self.abre(2)
        self.assertIn("\n  > PRIMEIRA\n  > - abrir 2\n  > yyy", saida)
        self.assertIn("y" * 1400, saida)
        self.assertNotIn("y" * 1500, saida)
        self.assertIn("\n  > (cortado; o texto inteiro está no arquivo da parada)", saida)

    def test_parada_no_modelo_repassa_so_os_blocos_dele(self):
        self.roteiro("fila-2", texto=(
            "Terminei a etapa.\n\n## Pediu\nBotão de exportar na lista.\n\n## Entregou\n- o botão\n- o teste dele\n"
            "## Evidência\n12 testes passaram.\n## Você decide\nAbrir a PR ou pedir mudança.\n"
            "## Detalhes\n| consumo | US$ 3,10 |\nCONFLITO-RESOLVIDO\n"))
        saida = self.abre(2)
        self.assertIn("\n  > Pediu: Botão de exportar na lista."
                      "\n  > Entregou: - o botão\n  > - o teste dele"
                      "\n  > Evidência: 12 testes passaram."
                      "\n  > Você decide: Abrir a PR ou pedir mudança.\n", saida)
        for fora in ("Terminei a etapa", "consumo", "CONFLITO-RESOLVIDO", "Detalhes"):
            self.assertNotIn(fora, saida)
        arquivo = (self.raiz / "temp" / "fila" / "2" / "parada-1.md").read_text(encoding="utf-8")
        for guardado in ("Terminei a etapa", "| consumo | US$ 3,10 |", "CONFLITO-RESOLVIDO", "- Gasto: US$ 0,25 de"):
            self.assertIn(guardado, arquivo)

    def test_bloco_longo_e_cortado_e_o_que_falta_e_dito(self):
        self.roteiro("fila-2", texto=f"## pediu:\n{'p' * 500}\n### Você decide\n{'d' * 700}\n")
        saida = self.abre(2)
        self.assertIn("\n  > Pediu: " + "p" * 299 + "…\n", saida)
        self.assertIn("\n  > Você decide: " + "d" * 599 + "…\n", saida)
        self.assertIn("\n  > (o relatório veio sem: Entregou, Evidência; o texto inteiro está no arquivo da parada)", saida)

    def test_titulo_quase_igual_vale_e_subtitulo_fica_no_bloco(self):
        self.roteiro("fila-2", texto=(
            "## Pediu\nX\n## Entregou\nY\n## Evidencia.\nZ\n## **Você decide?**\n### Opção A\nperde tempo\n"
            "```\n# comentário\n```\n## Detalhes\nFORA\n"))
        saida = self.abre(2)
        self.assertIn("\n  > Evidência: Z\n  > Você decide: ### Opção A\n  > perde tempo\n  > ```\n  > # comentário"
                      "\n  > ```\nlista:", saida)
        self.assertNotIn("veio sem", saida)

    def test_o_modelo_da_referencia_traz_os_blocos_que_o_programa_recorta(self):
        blocos = runpy.run_path(str(TOOLS / "gerente.py"))["BLOCOS"]
        raiz = TOOLS.parent
        modelo = (raiz / "references" / "parada-da-fila.md").read_text(encoding="utf-8")
        titulos = re.findall(r"(?m)^## (.+)$", modelo.split("```markdown")[1].split("```")[0])
        self.assertEqual(titulos[:len(blocos)], [titulo for titulo, _ in blocos])
        etapas = runpy.run_path(str(TOOLS / "gerente.py"))["ETAPAS_DO_RELATORIO"]
        bloco = modelo.split("```markdown")[1].split("## Etapas")[1].split("##")[0]
        self.assertEqual(re.findall(r"(?m)^- (.+?):", bloco), list(etapas))
        for quem in ("references/rules.md", "commands/fila.md"):
            self.assertIn("references/parada-da-fila.md", (raiz / quem).read_text(encoding="utf-8"), quem)

    def test_claude_fora_do_path_sai_com_o_caminho_do_executavel(self):
        self.claude_no_path = None
        self.abre(2)
        sessao = self.chamadas()[0]["sessao"]
        self.assertIn(f'& "{FALSO}" --resume {sessao}', self.gerente("sessao", "2"))

    def claude_na_pasta_do_usuario(self):
        local = self.escreve(self.casa, ".local/bin/claude.exe" if os.name == "nt" else ".local/bin/claude")
        self.falsos.add(str(local))
        return str(local)

    def test_a_variavel_vale_antes_do_path_e_o_path_antes_da_pasta_do_usuario(self):
        self.claude_no_path = "claude-do-path"
        self.falsos.add(self.claude_no_path)
        self.claude_na_pasta_do_usuario()
        for com_variavel, esperado in ((True, FALSO), (False, "claude-do-path")):
            if not com_variavel:
                del os.environ["CLAUDE_CODE_EXECPATH"]
            self.assertEqual(runpy.run_path(str(TOOLS / "gerente.py"))["executavel"](), esperado)
        self.abre(2)
        self.assertEqual(self.chamados, ["claude-do-path"])
        self.assertIn('"; claude --resume ', self.gerente("sessao", "2"))

    def test_claude_so_na_pasta_do_usuario_abre_a_tarefa_e_sai_no_comando_da_sessao(self):
        del os.environ["CLAUDE_CODE_EXECPATH"]
        self.claude_no_path = None
        local = self.claude_na_pasta_do_usuario()
        self.abre(2)
        self.assertEqual(self.chamados, [local])
        sessao = self.chamadas()[0]["sessao"]
        saida = self.gerente("sessao", "2")
        self.assertIn(f'"; & "{local}" --resume {sessao}\n', saida)
        self.assertIn(f'"; & "{local}" --desktop --resume {sessao}\n', saida)

    def test_sem_claude_em_lugar_nenhum_o_erro_diz_onde_procurou(self):
        del os.environ["CLAUDE_CODE_EXECPATH"]
        self.claude_no_path = None
        self.epic(1, 2)
        saida = self.gerente("inicia", "1", codigo=2)
        self.assertIn("não achei o `claude`: procurei em CLAUDE_CODE_EXECPATH, no PATH e em "
                      f"{self.casa / '.local' / 'bin' / 'claude'}", saida)
        self.assertEqual(self.chamados, [])

    def test_numero_de_processo_reaproveitado_nao_e_o_turno(self):
        self.abre(2)
        nascimento = runpy.run_path(str(TOOLS / "gerente.py"))["nascimento"]
        pai = os.getppid()
        for nasceu, acabou in ((nascimento(pai), False), ("outro", True)):
            dados = self.estado()
            turno = dados["tarefas"]["2"]["turnos"][-1]
            turno.pop("fim", None)
            turno.update(pid=pai, nasceu=nasceu)
            self.grava_estado(dados)
            self.gerente()
            self.assertEqual("fim" in self.estado()["tarefas"]["2"]["turnos"][-1], acabou, nasceu)

    def test_sessao_entregue_ao_dev_nao_e_retomada(self):
        self.abre(2)
        saida = self.gerente("sessao", "2")
        sessao = self.chamadas()[0]["sessao"]
        self.assertIn(f"claude --resume {sessao}", saida)
        self.assertIn("é sua", self.gerente("responde", "2", "sim", codigo=1))

    def test_sessao_aberta_em_outro_lugar_nao_e_retomada(self):
        self.abre(2)
        sessao = self.chamadas()[0]["sessao"]
        for dados in ({"sessao": sessao}, {"pasta": self.pasta(2)}):
            arquivo = self.sessao_viva(**dados)
            self.assertIn("está aberta em outro lugar", self.gerente("responde", "2", "sim", codigo=1))
        arquivo.unlink()
        self.assertEqual(len(self.chamadas()), 1)
        self.gerente("responde", "2", "sim")

    def test_turno_sem_resultado_ou_com_erro_vai_para_o_dev(self):
        self.roteiro("fila-2", sem_resultado=True)
        self.roteiro("fila-3", tipo="error_max_budget_usd", custo=15.0)
        self.roteiro("fila-4", tipo="error_during_execution")
        self.roteiro("fila-5", plano=False)
        self.roteiro("fila-6", parada="Nenhum.", estado="🔵 Coding")
        saida = self.abre(2, 3, 4, 5, 6)
        self.assertRegex(saida, r"#2 turno interrompido, sem resultado")
        self.assertRegex(saida, r"#3 o teto de gasto acabou")
        self.assertRegex(saida, r"#4 o turno terminou com erro \(error_during_execution\)")
        self.assertRegex(saida, r"#5 terminou sem gravar o plano")
        self.assertRegex(saida, r"#6 terminou sem parada pendente")
        self.assertNotIn('parou em "implemento?"', saida)
        self.assertIn("o teto de #3 acabou", self.gerente("responde", "3", "siga", codigo=1))
        self.roteiro("fila-3", custo=16.0)
        self.gerente("responde", "3", "siga", "--teto", "20")
        self.espera_turnos()
        self.assertIn("5.00", self.chamadas("fila-3")[1]["args"])

    def test_turno_rodando_nao_recebe_resposta(self):
        self.roteiro("fila-2", dorme=5)
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.assertIn("turno rodando", self.gerente("responde", "2", "sim", codigo=1))
        self.assertEqual(self.estado()["tarefas"]["2"]["dono"], "programa")


class Quadro(CasoGerente):
    """Durante o turno, o estado e a etapa saem do plano da tarefa."""

    LINHA = r"(?m)^  #{n} · {resto} · há \d+ min · parar e abrir a sessão: `sessao {n} --para`$"

    def inicia(self, *tarefas):
        self.epic(1, *tarefas)
        return self.gerente("inicia", "1")

    def test_cada_tarefa_rodando_sai_com_o_estado_e_a_etapa_do_plano(self):
        self.segura(2, ["🔵 Coding", "rodar os testes"])
        self.segura(3, [None, None], plano=False)
        self.inicia(2, 3)
        self.espera_plano(2, "rodar os testes")
        saida = self.gerente()
        self.assertIn("rodando: #2, #3", saida)
        self.assertRegex(saida, self.LINHA.format(n=2, resto="🔵 Coding · rodar os testes"))
        self.assertRegex(saida, self.LINHA.format(n=3, resto="sem plano ainda"))

    def test_plano_sem_etapa_ou_com_texto_de_controle_nao_quebra_a_linha(self):
        self.segura(2, ["🔵 Coding", ""])
        self.segura(3, ["🔵 Coding\x1b[2J", "x" * 300])
        self.inicia(2, 3)
        self.espera_plano(2, "Coding")
        self.espera_plano(3, "xxx")
        saida = self.gerente()
        self.assertRegex(saida, self.LINHA.format(n=2, resto="🔵 Coding"))
        self.assertNotIn("\x1b", saida)
        self.assertNotIn("x" * 81, saida)

    def test_acompanhamento_volta_quando_o_estado_muda_no_meio_do_turno(self):
        self.segura(2, ["⚪ Planning", "auditar a issue"], ["⚪ Planning", "escrever o plano"],
                    ["🔵 Coding", "testes que falham"])
        self.inicia(2)
        self.espera_plano(2, "auditar a issue")
        # a troca só de etapa não acorda na hora: o acompanhamento dorme de novo e vê a de estado
        self.ao_dormir = [lambda: self.segue(2, 1, "escrever o plano"), lambda: self.segue(2, 2, "testes que falham")]
        saida = self.gerente("acompanha")
        self.assertEqual(self.ao_dormir, [])
        self.assertIn("#2 passou a 🔵 Coding", saida)
        self.assertNotIn("passou a ⚪ Planning", saida)
        self.assertRegex(saida, self.LINHA.format(n=2, resto="🔵 Coding · testes que falham"))
        self.assertIn("continuar: rode `acompanha`", saida)
        self.assertNotIn("fim", self.estado()["tarefas"]["2"]["turnos"][-1])
        self.assertEqual(len(self.chamadas()), 1)

    def test_troca_so_de_etapa_acorda_depois_da_espera_e_a_lista_traz_a_etapa_nova(self):
        self.segura(2, ["🔵 Coding", "codar"], ["🔵 Coding", "rodar os testes"])
        self.inicia(2)
        self.espera_plano(2, "codar")
        self.ao_dormir = [lambda: self.segue(2, 1, "rodar os testes")]
        antes = self.adiante
        saida = self.gerente("acompanha")
        self.assertEqual(self.ao_dormir, [])
        self.assertGreaterEqual(self.adiante - antes, 120)  # uma volta dessas a cada dois minutos, no máximo
        self.assertIn("#2 · etapa: rodar os testes", saida)
        self.assertNotIn("passou a", saida)
        self.assertRegex(saida, r"(?m)^  \[~\] #2 tarefa 2 · 🔵 Coding · rodar os testes$")
        self.assertIn("continuar: rode `acompanha`", saida)
        self.assertEqual(self.estado()["tarefas"]["2"]["passo"], "rodar os testes")
        self.assertEqual(len(self.chamadas()), 1)

    def test_etapa_que_o_acompanhamento_ve_pela_primeira_vez_nao_acorda(self):
        self.segura(2, ["🔵 Coding", "codar"])
        self.inicia(2)
        self.espera_plano(2, "codar")
        self.ao_dormir = [lambda: None] * 30 + [lambda: self.segue(2, 1)]
        saida = self.gerente("acompanha")  # só volta com o fim do turno
        self.assertEqual(self.ao_dormir, [])
        self.assertNotIn("· etapa:", saida)

    def test_etapa_que_o_plano_ganha_depois_de_vazia_nao_acorda(self):
        self.segura(2, ["🔵 Coding", ""], ["🔵 Coding", "codar"])
        self.inicia(2)
        self.espera_plano(2, "Coding")
        self.gerente()  # grava o estado, ainda sem etapa
        self.ao_dormir = [lambda: self.segue(2, 1, "codar")] + [lambda: None] * 30 + [lambda: self.segue(2, 2)]
        saida = self.gerente("acompanha")
        self.assertEqual(self.ao_dormir, [])
        self.assertNotIn("· etapa:", saida)

    def test_etapa_da_lista_fixa_sai_no_quadro_e_fica_gravada_com_as_puladas(self):
        self.segura(2, ["⚪ Planning", "planejar"], ["🔵 Coding", "rodar o lint", "- Etapa: verificacao\n- Etapas puladas: Testes (sem teste)\n"])
        self.inicia(2)
        self.espera_plano(2, "planejar")
        self.ao_dormir = [lambda: self.segue(2, 1, "rodar o lint")]
        self.gerente("acompanha")
        resto = re.escape("🔵 Coding · Verificação (pulou: Testes) · rodar o lint")
        saida = self.gerente()
        self.assertRegex(saida, self.LINHA.format(n=2, resto=resto))
        self.assertRegex(saida, rf"(?m)^  \[~\] #2 tarefa 2 · {resto}$")
        tarefa = self.estado()["tarefas"]["2"]
        self.assertEqual((tarefa["etapa"], tarefa["puladas"], tarefa["passo"]),
                         ("Verificação", ["Testes"], "Verificação (pulou: Testes) · rodar o lint"))

    def test_muitas_puladas_nao_tiram_o_proximo_passo_do_quadro(self):
        puladas = "Código, Testes, Verificação, Revisão, Evidência"
        self.segura(2, ["🔵 Coding", "p" * 79 + "FIM", f"- Etapa: Liberação\n- Etapas puladas: {puladas}\n"])
        self.inicia(2)
        self.espera_plano(2, "FIM")
        self.assertIn(f"🔵 Coding · Liberação (pulou: {puladas}) · {'p' * 79}… · há", self.gerente())

    def test_nome_fora_da_lista_no_plano_nao_vira_etapa(self):
        self.segura(2, ["⚪ Planning", "planejar"], ["🔵 Coding", "codar", "- Etapa: programando\n- Etapas puladas: almoço, Plano\n"])
        self.inicia(2)
        self.espera_plano(2, "planejar")
        self.ao_dormir = [lambda: self.segue(2, 1, "codar")]
        self.gerente("acompanha")
        self.assertRegex(self.gerente(), self.LINHA.format(n=2, resto=re.escape("🔵 Coding · (pulou: Plano) · codar")))
        tarefa = self.estado()["tarefas"]["2"]
        self.assertEqual((tarefa["etapa"], tarefa["puladas"]), ("", ["Plano"]))

    def test_plano_antigo_sem_etapa_continua_lido_e_fica_sem_etapa(self):
        self.segura(2, ["⚪ Planning", "planejar"], ["🔵 Coding", "codar"])
        self.inicia(2)
        self.espera_plano(2, "planejar")
        self.ao_dormir = [lambda: self.segue(2, 1, "codar")]
        self.gerente("acompanha")
        self.assertRegex(self.gerente(), self.LINHA.format(n=2, resto="🔵 Coding · codar"))
        tarefa = self.estado()["tarefas"]["2"]
        self.assertEqual((tarefa["estado"], tarefa["passo"], tarefa["etapa"], tarefa["puladas"]),
                         ("🔵 Coding", "codar", "", []))

    def test_troca_de_etapa_da_lista_acorda_como_a_do_proximo_passo(self):
        self.segura(2, ["🔵 Coding", "", "- Etapa: Código\n"], ["🔵 Coding", "", "- Etapa: Testes\n"])
        self.inicia(2)
        self.espera_plano(2, "Código")
        self.ao_dormir = [lambda: self.segue(2, 1, "Testes")]
        saida = self.gerente("acompanha")
        self.assertIn("#2 · etapa: Testes", saida)
        self.assertEqual(self.estado()["tarefas"]["2"]["etapa"], "Testes")

    def test_etapa_do_fim_do_turno_fica_gravada_e_o_turno_seguinte_nao_a_apaga(self):
        self.roteiro("fila-2", estado="🔵 Coding", parada="pode abrir", cabecalho="- Etapa: Liberação\n")
        self.inicia(2)
        self.gerente("acompanha")
        self.assertEqual(self.estado()["tarefas"]["2"]["etapa"], "Liberação")
        self.segura(2, [None, None])
        self.gerente("responde", "2", "falta um teste")
        tarefa = self.estado()["tarefas"]["2"]
        self.assertEqual((tarefa["etapa"], tarefa["puladas"]), ("Liberação", []))
        self.assertNotIn("passo", tarefa)

    def etapa(self, n, *args):
        """A tarefa roda o etapa.py na pasta dela."""
        r = self.roda("etapa.py", *args, "--plano", self.pasta(n) / "temp" / f"plano-{n}.md", cwd=self.pasta(n))
        self.assertEqual(r.codigo, 0, r.saida)

    def test_passos_que_a_tarefa_grava_ficam_no_estado_durante_o_turno_e_nao_acordam_o_chat(self):
        self.segura(2, ["🔵 Coding", "codar"], ["🟣 AI Review", "revisar", "- Etapa: Código\n"])
        self.inicia(2)
        self.espera_plano(2, "codar")
        self.etapa(2, "Código", "--passos", "Escrever o botão; Conferir na tela")
        esperado = {"Código": [{"texto": "Escrever o botão", "situacao": "feito"},
                               {"texto": "Conferir na tela", "situacao": "fazendo"}]}
        vistos = []  # o que já estava guardado na volta seguinte à do passo, sem nada mais ter mudado
        self.ao_dormir = ([lambda: self.etapa(2, "passo"), lambda: vistos.append(self.estado()["tarefas"]["2"].get("passos"))]
                          + [lambda: None] * 30  # mais que a espera da etapa
                          + [lambda: self.segue(2, 1, "revisar")])
        saida = self.gerente("acompanha")
        self.assertEqual(self.ao_dormir, [])
        self.assertEqual(vistos, [esperado])
        self.assertIn("#2 passou a 🟣 AI Review", saida)
        self.assertNotIn("· etapa:", saida)
        tarefa = self.estado()["tarefas"]["2"]
        self.assertNotIn("fim", tarefa["turnos"][-1])
        self.assertEqual(tarefa["passos"], esperado)

    def test_relato_da_parada_fica_no_estado_e_o_de_um_turno_anterior_nao_volta(self):
        self.segura(2, ["🔵 Coding", "montar a evidência"], estado="🔵 Coding", parada="pode abrir")
        self.inicia(2)
        self.espera_plano(2, "montar a evidência")
        self.etapa(2, "Evidência", "--passos", "Montar o resumo")
        self.etapa(2, "Liberação", "--feito", "O botão de exportar.", "--testado", "Os três filtros.",
                   "--nao-testado", "O celular.")
        self.segue(2, 1)
        self.filhos[-1].wait(timeout=60)  # fora do Windows, o turno segurado que o teste não colhe parece vivo
        self.gerente("acompanha")
        tarefa = self.estado()["tarefas"]["2"]
        self.assertEqual(tarefa["relato"], {"feito": "O botão de exportar.", "testado": "Os três filtros.",
                                            "nao_testado": "O celular.", "prova": ""})
        self.assertEqual(tarefa["passos"], {"Evidência": [{"texto": "Montar o resumo", "situacao": "feito"}]})
        self.roteiro("fila-2", estado="🔵 Coding", parada="qual formato?")  # responde e para sem relato novo
        self.gerente("responde", "2", "falta um teste")
        self.assertNotIn("relato", self.estado()["tarefas"]["2"])
        self.filhos[-1].wait(timeout=60)
        self.gerente("acompanha")
        tarefa = self.estado()["tarefas"]["2"]
        self.assertIn("fim", tarefa["turnos"][-1])
        self.assertNotIn("relato", tarefa)
        self.assertEqual(list(tarefa["passos"]), ["Evidência"])

    def test_arquivo_de_passos_ilegivel_nao_apaga_o_que_ja_estava_guardado(self):
        # o fim do turno não muda o estado: senão o acompanhamento poderia voltar antes de o turno acabar
        self.segura(2, ["🔵 Coding", "codar"], estado="🔵 Coding", parada="qual formato?")
        self.inicia(2)
        self.espera_plano(2, "codar")
        self.etapa(2, "Código", "--passos", "Escrever o botão")
        estraga = lambda: (self.pasta(2) / "temp" / "passos-2.json").write_text("{pela metade", encoding="utf-8")  # noqa: E731
        self.ao_dormir = [estraga, lambda: (self.segue(2, 1), self.filhos[-1].wait(timeout=60))]
        saida = self.gerente("acompanha")
        tarefa = self.estado()["tarefas"]["2"]
        self.assertIn("fim", tarefa["turnos"][-1], saida)
        self.assertEqual(tarefa["passos"], {"Código": [{"texto": "Escrever o botão", "situacao": "fazendo"}]})

    def test_sessao_para_o_turno_que_roda_e_entrega_a_tarefa_ao_dev(self):
        self.segura(2, ["🔵 Coding", "codar"])
        self.inicia(2)
        self.espera_plano(2, "codar")
        # sem o `--para`, o pedido de abrir a sessão não derruba o que está rodando
        self.assertIn("sessao 2 --para", self.gerente("sessao", "2", codigo=1))
        self.assertEqual(self.estado()["tarefas"]["2"]["dono"], "programa")
        saida = self.gerente("sessao", "2", "--para")
        self.assertIn("#2 · parei o turno que rodava", saida)
        self.assertIn("o gasto dele não entra na conta", saida)
        self.assertIn(f"claude --resume {self.chamadas()[0]['sessao']}", saida)
        self.assertNotIn("rodando: #2", saida)
        self.filhos[0].wait(timeout=30)
        tarefa = self.estado()["tarefas"]["2"]
        self.assertEqual(tarefa["dono"], "dev")
        self.assertIn("fim", tarefa["turnos"][-1])
        self.assertIn("é sua", self.gerente("responde", "2", "sim", codigo=1))
        self.assertIn("com você: #2 (sessão do dev)", self.gerente())


class Resumo(CasoGerente):
    """Toda saída termina com o mesmo resumo, e o título da sessão diz onde está cada tarefa."""

    FEITO = "## Pendências\n\nNenhuma"

    def test_a_saida_termina_com_o_resumo_fixo_e_o_titulo_traz_a_etapa_de_cada_tarefa(self):
        self.epic(1, 2, 3, 4, 5)
        self.issue(4, "- **Bloqueada por:** #2.")
        self.pr(55, f"Closes #5\n\n{self.FEITO}")
        self.segura(2, ["🔵 Coding", "rodar os testes"])
        self.gerente("inicia", "1")
        self.espera_plano(2, "rodar os testes")
        self.filhos[1].wait(timeout=60)  # o turno da #3 não é segurado: para em "implemento?"
        saida = self.gerente()
        self.assertRegex(saida, r"(?m)^resumo: faltam 3 de 4 · 1 concluída\(s\)\n"
                                r"rodando: #2\n"
                                r"  #2 · 🔵 Coding · rodar os testes · .*\n"
                                r"com você: #3 \(implemento\?\)\n"
                                r"esperando: #4\n"
                                r"continuar: rode `acompanha`\n"
                                r"título: 🔵 · fila 1 · 1/4 concluída\(s\) · rodando #2 Coding · "
                                r"com você #3 \(implemento\?\) · esperando #4\n\Z")
        self.assertNotIn("entregue: #5", saida)  # a lista das entregas é do fim da fila
        # a lista do app: uma linha por tarefa, e a parada com o dev não se confunde com a que roda
        self.assertRegex(saida, r"(?m)^lista:\n"
                                r"  \[~\] #2 tarefa 2 · 🔵 Coding · rodar os testes\n"
                                r"  \[!\] ⏸ #3 tarefa 3 · com você: implemento\?\n"
                                r"  \[ \] #4 tarefa 4 · esperando: .*#2.*\n"
                                r"  \[x\] #5 tarefa 5\n"
                                r"fila: 1\nresumo: ")

    def test_categoria_vazia_sai_como_nada_no_resumo_e_some_do_titulo(self):
        saida = self.abre(2)
        self.assertRegex(saida, r"(?m)^resumo: faltam 1 de 1 · 0 concluída\(s\)\n"
                                r"rodando: nada\n"
                                r"com você: #2 \(implemento\?\)\n"
                                r"esperando: nada\n"
                                r"título: 🟡 · fila 1 · 0/1 concluída\(s\) · com você #2 \(implemento\?\)\n\Z")

    def test_titulo_nao_leva_etapa_longa_nem_texto_de_controle(self):
        self.epic(1, 2)
        self.segura(2, ["🔵 Coding\x1b[2J" + "x" * 300, "codar"])
        self.gerente("inicia", "1")
        self.espera_plano(2, "codar")
        (titulo,) = re.findall(r"(?m)^título: .*$", self.gerente())
        self.assertNotIn("\x1b", titulo)
        self.assertNotIn("x" * 31, titulo)
        self.assertIn("rodando #2 Coding", titulo)

    def test_fila_que_termina_avisa_com_o_que_foi_entregue_e_nao_pede_para_continuar(self):
        self.abre(2, 3)
        self.entrega(2, self.FEITO)
        saida = self.gerente("acompanha")
        self.assertNotIn("Fila concluída", saida)
        self.assertNotIn("entregue: #2", saida)
        self.assertIn("resumo: faltam 1 de 2 · 1 concluída(s)", saida)
        self.entrega(3, self.FEITO)
        saida = self.gerente("acompanha")
        self.assertRegex(saida, r"(?m)^Fila concluída: 2 entregue\(s\), nada pendente\.\n"
                                rf"entregue: #2 · tarefa 2 · {re.escape(URL)}/pull/52\n"
                                rf"entregue: #3 · tarefa 3 · {re.escape(URL)}/pull/53\n"
                                r"lista:\n  \[x\] #2 tarefa 2\n  \[x\] #3 tarefa 3\n"
                                r"fila: 1\n"
                                r"resumo: faltam 0 de 2 · 2 concluída\(s\)\n"
                                r"rodando: nada\ncom você: nada\nesperando: nada\n"
                                r"título: ✅ · fila 1 · concluída · 2 entregue\(s\)\n\Z")
        self.assertNotIn("continuar: rode", saida)

    def test_fila_entregue_com_pendencia_lista_as_entregas_sem_dizer_concluida(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\n- [ ] ação do dev · dev · apagar o ensaio")
        saida = self.gerente("acompanha")
        self.assertNotIn("Fila concluída", saida)
        self.assertIn(f"entregue: #2 · tarefa 2 · {URL}/pull/52", saida)
        self.assertIn("título: 🟡 · fila 1 · 1/1 concluída(s) · 1 pendência(s)", saida)
        self.assertIn("lista:\n  [x] #2 tarefa 2\n  [!] ⏸ 1 pendência(s) aberta(s)\nfila: 1\nresumo:", saida)
        saida = self.gerente("encerra")
        self.assertIn(f"entregue: #2 · tarefa 2 · {URL}/pull/52", saida)
        self.assertIn("título: ✅ · fila 1 · encerrada · 1 entregue(s) · 1 pendência(s)", saida)


class PodeAbrir(CasoGerente):
    def parada(self, *tarefas):
        for n in tarefas or (2,):
            self.roteiro(f"fila-{n}", parada="pode abrir?", estado="🔵 Coding")
        return self.abre(*tarefas or (2,))

    def libera_o_envio(self, parada="Nenhuma"):
        """O dev confirma o `abrir 2`; o turno liberado termina com a `parada` pedida."""
        self.roteiro("fila-2", parada=parada, estado="🔵 Coding")
        self.marca(2)
        saida = self.gerente("abrir", "2")
        self.espera_turnos()
        return saida

    def recusa_o_abrir(self, trecho, codigo=1):
        chamadas = len(self.chamadas())
        self.assertIn(trecho, self.gerente("abrir", "2", codigo=codigo))
        self.assertEqual(len(self.chamadas()), chamadas)
        self.assertNotIn("envio", self.estado()["tarefas"]["2"])

    def para_com(self, texto, resumo=False):
        """Abre a #2 até o "pode abrir" com o relatório `texto`; devolve a saída que mostra a parada."""
        self.roteiro("fila-2", parada="pode abrir", estado="🔵 Coding", texto=texto)
        if not resumo:
            return self.abre(2)
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.espera_turnos()
        self.escreve(self.pasta(2), "temp/evidencia/evidencia-2/RESUMO.md", "ok")
        return self.gerente("acompanha")

    def test_pode_abrir_traz_o_resultado_de_cada_etapa(self):
        saida = self.para_com(
            "## Pediu\nX\n## Entregou\nY\n## Etapas\n- Testes: 12 passaram\n- **Verificação:** ruff limpo\n"
            "- revisao local: 2 achados, corrigidos\n- Evidência: montada, com 3 telas\n"
            "## Evidência\nZ\n## Você decide\nAbrir a PR ou pedir mudança.\n", resumo=True)
        self.assertIn("\n  > Entregou: Y"
                      "\n  > Etapas:"
                      "\n  > - Testes: 12 passaram"
                      "\n  > - Verificação: ruff limpo"
                      "\n  > - Revisão local: 2 achados, corrigidos"
                      "\n  > - Evidência: montada, com 3 telas"
                      "\n  > Evidência: Z\n", saida)
        self.assertNotIn("pulada", saida)
        self.assertIn("\n  > - Revisão local: 2 achados", self.gerente())  # e volta no chat retomado

    def test_etapa_sem_resultado_aparece_como_pulada(self):
        saida = self.para_com(
            f"## Pediu\nX\n## Entregou\nY\n## Etapas\n- Testes: {'t' * 200}\n- Revisão local:\n"
            "- Evidência: montada\n## Evidência\nZ\n## Você decide\nW\n")
        self.assertIn("\n  > - Testes: " + "t" * 99 + "…"
                      "\n  > - Verificação: pulada (sem resultado no relatório)"
                      "\n  > - Revisão local: pulada (sem resultado no relatório)"
                      "\n  > - Evidência: pulada (sem o RESUMO.md)\n", saida)

    def test_relatorio_fora_do_modelo_em_pode_abrir_mostra_as_etapas_puladas(self):
        saida = self.para_com("SOLTO", resumo=True)
        self.assertIn("\n  > SOLTO\n  > Etapas:\n  > - Testes: pulada", saida)
        self.assertIn("\n  > - Evidência: RESUMO.md montado\n", saida)

    def test_etapa_escrita_de_outro_jeito_ou_em_duas_linhas_nao_se_perde(self):
        saida = self.para_com(
            "## Etapas\n1. Testes (unit): 12 passaram,\n   2 falharam\n+ **Verificação** — lint ok\n"
            "- Revisão local: sem achado\n- Evidência: pulada, o app não sobe\n")
        self.assertIn("\n  > - Testes: 12 passaram, 2 falharam"
                      "\n  > - Verificação: lint ok"
                      "\n  > - Revisão local: sem achado"
                      "\n  > - Evidência: pulada, o app não sobe\n", saida)

    def test_subtitulo_etapas_continua_dentro_da_decisao(self):
        saida = self.para_com("## Você decide\nA ou B.\n### Etapas\nrecomendo A\n## Detalhes\n### Etapas\n- Testes: X\n")
        self.assertIn("\n  > Você decide: A ou B.\n  > ### Etapas\n  > recomendo A\n", saida)
        self.assertIn("\n  > - Testes: pulada", saida)

    def test_fora_do_pode_abrir_etapas_nao_e_bloco(self):
        self.roteiro("fila-2", texto="## Etapas\n1. migrar\nQual ordem?", parada="qual ordem?")
        saida = self.abre(2)
        self.assertIn("\n  > ## Etapas\n  > 1. migrar\n  > Qual ordem?\n", saida)
        self.assertNotIn("veio sem", saida)

    def test_a_parada_continua_do_programa_e_diz_como_abrir(self):
        self.roteiro("fila-2", parada="pode abrir?", estado="🔵 Coding")
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.espera_turnos()
        prova = self.escreve(self.pasta(2), "temp/evidencia/evidencia-2/RESUMO.md", "ok")
        saida = self.gerente("acompanha")
        (linha,) = re.findall(r"(?m)^#2 parou em .*$", saida)
        for trecho in ("`abrir 2`", '`responde 2 "<o que mudar>"`', "`sessao 2`", f"evidência {prova.as_posix()}"):
            self.assertIn(trecho, linha)
        self.assertIn("\n  > TEXTO-DA-TAREFA", saida)
        tarefa = self.estado()["tarefas"]["2"]
        self.assertEqual((tarefa["dono"], tarefa["parada"]["abrir"]), ("programa", True))

    def test_chat_novo_ve_de_novo_o_relatorio_da_parada_em_pode_abrir(self):
        self.parada()  # já mostrou o aviso uma vez
        self.assertNotIn("TEXTO-DA-TAREFA", self.gerente("acompanha"))
        saida = self.gerente()  # o chat retomado não o veria sem isto
        self.assertIn('#2 segue parada em "pode abrir"', saida)
        self.assertIn("\n  > TEXTO-DA-TAREFA", saida)
        self.assertIn("`abrir 2`", saida)

    def test_o_relatorio_nao_volta_depois_da_pr_aberta(self):
        self.parada()
        self.libera_o_envio(parada="pode abrir")
        self.pr(52, "Closes #2", estado="OPEN", cabeca="feat/2-algo")
        self.assertNotIn("segue parada", self.gerente())

    def test_a_confirmacao_libera_a_branch_e_retoma_a_mesma_sessao(self):
        self.parada()
        marca = self.marca(2)
        self.roteiro("fila-2", parada="Nenhuma", estado="🔵 Coding")
        saida = self.gerente("abrir", "2")
        self.espera_turnos()
        self.assertIn("#2 liberada para abrir a PR da branch feat/2-algo", saida)
        self.assertFalse(marca.exists())
        primeira, segunda = self.chamadas("fila-2")
        self.assertEqual((primeira["envio"], segunda["envio"]), (None, "2:feat/2-algo:develop"))
        self.assertEqual(segunda["sessao"], primeira["sessao"])
        self.assertTrue(segunda["pedido"].startswith("pode abrir\n"), segunda["pedido"])
        for trecho in ("`git push -u origin feat/2-algo:feat/2-algo`, sem forçar",
                       "`gh pr create --head feat/2-algo --base develop ", "`Parada pendente: nenhuma`"):
            self.assertIn(trecho, segunda["pedido"])
        self.assertIn("--resume", segunda["args"])
        proibidos = segunda["args"][segunda["args"].index("--disallowedTools") + 1:]
        self.assertEqual(proibidos, ["Bash(gh pr merge:*)", "PowerShell(gh pr merge:*)"])
        self.assertNotIn("--disallowedTools", primeira["args"])
        self.assertIn('#2 terminou o turno depois do "pode abrir"', self.gerente("acompanha"))

    def test_so_a_tarefa_liberada_leva_a_variavel(self):
        self.parada(2, 3)
        self.libera_o_envio()
        self.gerente("responde", "3", "mude o texto")
        self.espera_turnos()
        self.assertIsNone(self.chamadas("fila-3")[-1]["envio"])

    def test_a_variavel_de_fora_nao_chega_a_sessao(self):
        with mock.patch.dict(os.environ, {"GATEFLOW_ENVIO": "2:feat/2-algo"}):
            self.parada()
            self.gerente("responde", "2", "mude")
            self.espera_turnos()
        self.assertEqual([c["envio"] for c in self.chamadas()], [None, None])

    def test_a_pr_aberta_e_avisada_uma_vez_e_a_correcao_sobe_liberada(self):
        self.parada()
        self.libera_o_envio()
        self.pr(52, "Closes #2", estado="OPEN", cabeca="feat/2-algo")
        saida = self.gerente("acompanha")
        self.assertIn(f"#2 abriu a PR {URL}/pull/52; o merge é seu", saida)
        self.assertIn("PR aberta; o merge é seu", saida)
        self.assertNotIn("abriu a PR", self.gerente("inicia", "1"))
        self.gerente("responde", "2", "corrija o achado da revisão")
        self.espera_turnos()
        self.assertEqual(self.chamadas()[-1]["envio"], "2:feat/2-algo:develop")

    def test_sem_pr_aberta_a_resposta_retira_a_liberacao(self):
        self.parada()
        self.libera_o_envio(parada="pode abrir?")
        self.gerente("responde", "2", "antes de abrir, mude o nome")
        self.espera_turnos()
        self.assertEqual([c["envio"] for c in self.chamadas()], [None, "2:feat/2-algo:develop", None])
        self.assertNotIn("envio", self.estado()["tarefas"]["2"])

    def test_pr_de_fork_ou_de_outra_branch_nao_e_a_liberada(self):
        self.parada()
        self.libera_o_envio()
        self.pr(52, "Closes #2", estado="OPEN", cabeca="feat/2-algo", fork=True)
        self.pr(53, "Closes #2", estado="OPEN", cabeca="feat/2-outra")
        saida = self.gerente("acompanha")
        self.assertNotIn("abriu a PR", saida)
        self.assertNotIn("PR aberta; o merge é seu", saida)
        self.gerente("responde", "2", "mude")
        self.espera_turnos()
        self.assertIsNone(self.chamadas()[-1]["envio"])

    def test_pr_aberta_com_a_parada_esquecida_nao_pede_para_abrir_de_novo(self):
        self.parada()
        self.libera_o_envio(parada="pode abrir")
        self.pr(52, "Closes #2", estado="OPEN", cabeca="feat/2-algo")
        self.assertIn("PR aberta; o merge é seu", self.gerente("acompanha"))

    def test_so_a_parada_escrita_pode_abrir_destrava(self):
        self.roteiro("fila-2", parada="escolher o nome antes do pode abrir", estado="🔵 Coding")
        saida = self.abre(2)
        self.assertNotIn("`abrir 2`", saida)
        self.marca(2)
        self.recusa_o_abrir('não está parada em "pode abrir"')

    def test_recusa_sem_a_marca_desta_parada(self):
        self.parada()
        self.recusa_o_abrir("o portão não perguntou ao dev")
        for troca in ({"sessao": "outra"}, {"turno": 9}, {"ramo": "feat/2-outra"}):
            with self.subTest(troca):
                marca = self.marca(2, **troca)
                self.recusa_o_abrir("o portão não perguntou ao dev")
                self.assertFalse(marca.exists())

    def test_cada_pergunta_libera_uma_vez(self):
        self.parada()
        self.libera_o_envio(parada="pode abrir?")
        self.assertIn("o portão não perguntou ao dev", self.gerente("abrir", "2", codigo=1))
        self.assertEqual(len(self.chamadas()), 2)

    def test_recusa_fora_da_parada_de_abrir(self):
        self.abre(2)
        self.marca(2)
        self.recusa_o_abrir('não está parada em "pode abrir"')

    def test_recusa_sessao_aberta_em_outro_lugar_ou_do_dev(self):
        self.parada()
        self.marca(2)
        arquivo = self.sessao_viva(pasta=self.pasta(2))
        self.recusa_o_abrir("está aberta em outro lugar")
        arquivo.unlink()
        self.gerente("sessao", "2")
        self.recusa_o_abrir("é sua")

    def test_recusa_com_turno_rodando(self):
        self.roteiro("fila-2", dorme=5)
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.assertIn("turno rodando", self.gerente("abrir", "2", codigo=1))

    def test_recusa_com_o_portao_desligado(self):
        self.parada()
        self.marca(2)
        with mock.patch.dict(os.environ, {"GATEFLOW_PORTOES": "0"}):
            self.recusa_o_abrir("o portão está desligado")

    def test_recusa_sem_branch_de_tarefa_no_plano(self):
        self.parada()
        plano = self.pasta(2) / "temp" / "plano-2.md"
        for ramo in ("", "develop", "main"):
            with self.subTest(ramo):
                plano.write_text(f"# Plano\n- Branch: {ramo}\n- Parada pendente: pode abrir?\n", encoding="utf-8")
                self.marca(2, ramo=ramo)
                self.recusa_o_abrir("não diz a branch da tarefa")

    def test_o_abrir_nao_troca_a_base_da_fila(self):
        """O portão confere contra a base da fila, e a pergunta é sobre ela."""
        self.parada()
        self.marca(2)
        for args in (("abrir", "2", "--base", "main"), ("--base", "main", "abrir", "2")):
            with self.subTest(args):
                self.assertIn("usa a base da fila", self.gerente(*args, codigo=1))
        self.assertEqual(len(self.chamadas()), 1)
        self.assertNotIn("envio", self.estado()["tarefas"]["2"])

    def test_o_abrir_so_aceita_o_que_o_portao_le(self):
        """Com outro número na linha, o portão perguntaria sobre uma tarefa e o programa liberaria outra."""
        self.parada()
        marca = self.marca(2)
        for args in (("+2",), ("0_2",), (" 2",), ("--tet", "3", "2")):
            with self.subTest(args):
                self.gerente("abrir", *args, codigo=2)
        self.assertTrue(marca.exists())
        self.assertEqual(len(self.chamadas()), 1)

    def test_o_fim_do_turno_apaga_a_marca_deixada_antes_da_parada(self):
        """Um `abrir` que a própria sessão da tarefa tenta é recusado, mas o portão já anotou."""
        self.roteiro("fila-2", parada="pode abrir?", estado="🔵 Coding")
        self.epic(1, 2)
        self.gerente("inicia", "1")
        marca = self.marca(2)
        self.espera_turnos()
        self.gerente("acompanha")
        self.assertFalse(marca.exists())
        self.recusa_o_abrir("o portão não perguntou ao dev")

    def test_sem_processo_a_tarefa_nao_fica_liberada(self):
        self.parada()
        self.marca(2)
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_EXECPATH": str(self.tmp / "nao-existe")}):
            self.recusa_o_abrir("não consegui retomar #2", codigo=2)


class AbrirComHello(PodeAbrir):
    """O `abrir-hello <n>` do painel: quem confirma é o dev, na janela do Windows Hello."""

    def setUp(self):
        super().setUp()
        self.pedidos = []  # o texto de cada janela aberta
        self.durante = None  # o que acontece com a janela aberta
        self.troca_hello("confirma", self._confirma)
        self.troca_hello("no_windows", lambda: True)
        self.resposta = hello.CONFIRMADO

    def troca_hello(self, nome, falso):
        troca = mock.patch.object(hello, nome, falso)
        troca.start()
        self.addCleanup(troca.stop)

    def _confirma(self, mensagem, *prazo):
        self.pedidos.append(mensagem)
        if self.durante:
            self.durante()
        return self.resposta

    def parada(self, *tarefas, evidencia=True):
        saida = super().parada(*tarefas)
        if evidencia:
            for n in tarefas or (2,):
                self.escreve(self.pasta(n), f"temp/evidencia/evidencia-{n}/RESUMO.md", "ok")
        return saida

    def recusa(self, *trechos, codigo=1, janelas=0, args=("abrir-hello", "2")):
        chamadas = len(self.chamadas())
        saida = self.gerente(*args, codigo=codigo)
        for trecho in trechos:
            self.assertIn(trecho, saida)
        self.assertEqual(len(self.chamadas()), chamadas, "a sessão da tarefa foi retomada")
        self.assertNotIn("envio", self.estado()["tarefas"]["2"])
        self.assertEqual(len(self.pedidos), janelas)
        self.pedidos.clear()
        return saida

    def test_confirmado_libera_como_o_abrir_e_sem_a_marca_do_portao(self):
        self.parada()
        self.roteiro("fila-2", parada="Nenhuma", estado="🔵 Coding")
        saida = self.gerente("abrir-hello", "2")
        self.espera_turnos()
        self.assertIn("#2 liberada pelo Windows Hello para abrir a PR da branch feat/2-algo", saida)
        (janela,) = self.pedidos
        for trecho in ("tarefa #2", "branch feat/2-algo", "PR contra develop"):
            self.assertIn(trecho, janela)
        primeira, segunda = self.chamadas("fila-2")
        self.assertEqual((primeira["envio"], segunda["envio"]), (None, "2:feat/2-algo:develop"))
        self.assertEqual(segunda["sessao"], primeira["sessao"])
        self.assertIn("--resume", segunda["args"])
        proibidos = segunda["args"][segunda["args"].index("--disallowedTools") + 1:]
        self.assertEqual(proibidos, ["Bash(gh pr merge:*)", "PowerShell(gh pr merge:*)"])
        # o mesmo pedido que o `abrir` do chat faz à sessão
        self.gerente("responde", "2", "volte à parada")
        self.espera_turnos()
        self.roteiro("fila-2", parada="pode abrir", estado="🔵 Coding")
        self.gerente("responde", "2", "pare de novo")
        self.espera_turnos()
        self.gerente("acompanha")
        self.libera_o_envio()
        self.assertEqual(self.chamadas("fila-2")[-1]["pedido"], segunda["pedido"])

    def test_sem_a_confirmacao_nada_e_liberado(self):
        self.parada()
        for resposta in (hello.CANCELADO, hello.INDISPONIVEL, hello.SEM_RESPOSTA, hello.ERRO, "", None, True,
                         "Confirmado"):
            with self.subTest(resposta):
                self.resposta = resposta
                self.recusa("o Windows Hello não confirmou", "#2 não foi liberada", janelas=1)

    def test_nenhuma_variavel_opcao_ou_arquivo_vale_pela_confirmacao(self):
        self.parada()
        self.resposta = hello.CANCELADO
        tarefa = self.estado()["tarefas"]["2"]
        visto = {"sessao": tarefa["sessao"], "turno": tarefa["turnos"][-1]["k"], "ramo": "feat/2-algo"}
        ambiente = {"GATEFLOW_ENVIO": "2:feat/2-algo:develop", "GATEFLOW_PORTOES": "0", "GATEFLOW_HELLO": "confirmado"}
        with mock.patch.dict(os.environ, ambiente):
            self.marca(2)
            for nome in ("hello-2.json", "abrir-hello-2.json", "confirmado-2.json"):
                self.escreve(self.raiz, f".git/gateflow/{nome}", json.dumps({**visto, "resultado": "confirmado"}))
            self.recusa("o Windows Hello não confirmou", janelas=1)
        for opcao in ("--confirmado", "--sim", "--sem-hello", "--hello=confirmado"):
            with self.subTest(opcao):
                self.recusa(codigo=2, args=("abrir-hello", "2", opcao))

    def test_cada_confirmacao_vale_uma_vez(self):
        self.parada()
        self.roteiro("fila-2", parada="pode abrir", estado="🔵 Coding")
        self.gerente("abrir-hello", "2")
        self.espera_turnos()
        self.gerente("acompanha")
        self.assertEqual(len(self.pedidos), 1)
        self.resposta = hello.CANCELADO
        chamadas = len(self.chamadas())
        self.assertIn("o Windows Hello não confirmou", self.gerente("abrir-hello", "2", codigo=1))
        self.assertEqual((len(self.pedidos), len(self.chamadas())), (2, chamadas))

    def test_tarefa_que_andou_com_a_janela_aberta_e_recusada(self):
        """O dev confirma uma janela antiga: a tarefa já recebeu outra resposta e parou de novo, em outro turno."""
        self.parada()

        def anda():
            self.durante = None
            self.roteiro("fila-2", parada="pode abrir", estado="🔵 Coding")
            self.gerente("responde", "2", "mude o nome antes")
            self.espera_turnos()
            self.gerente("acompanha")
            self.assertTrue(self.estado()["tarefas"]["2"]["parada"]["abrir"])

        self.durante = anda
        saida = self.gerente("abrir-hello", "2", codigo=1)
        self.assertIn("#2 andou enquanto a janela estava aberta", saida)
        self.assertEqual([c["envio"] for c in self.chamadas("fila-2")], [None, None])
        self.assertNotIn("envio", self.estado()["tarefas"]["2"])

    def test_branch_trocada_com_a_janela_aberta_e_recusada(self):
        self.parada()
        plano = self.pasta(2) / "temp" / "plano-2.md"

        def troca():
            plano.write_text(plano.read_text(encoding="utf-8").replace("feat/2-algo", "feat/2-outra"),
                             encoding="utf-8")

        self.durante = troca
        self.recusa("#2 andou enquanto a janela estava aberta", janelas=1)

    def test_bloqueio_que_aparece_com_a_janela_aberta_recusa(self):
        self.parada()
        self.durante = (self.pasta(2) / "temp" / "evidencia" / "evidencia-2" / "RESUMO.md").unlink
        self.recusa("falta a evidência", "#2 não foi liberada", janelas=1)

    def test_branch_que_a_janela_nao_mostra_inteira_recusa(self):
        self.parada()
        plano = self.pasta(2) / "temp" / "plano-2.md"
        original = plano.read_text(encoding="utf-8")
        for ramo in ("feat/" + "x" * 130, "feat/2;rm", "feat/2:develop"):
            with self.subTest(ramo):
                plano.write_text(original.replace("feat/2-algo", ramo), encoding="utf-8")
                self.recusa("a janela não mostra inteiro", "`abrir 2`")

    def test_turno_rodando_com_a_janela_aberta_e_recusado(self):
        self.parada()

        def responde():
            self.roteiro("fila-2", dorme=5)
            self.gerente("responde", "2", "mude")

        self.durante = responde
        self.assertIn("turno rodando", self.gerente("abrir-hello", "2", codigo=1))
        self.assertIsNone(self.chamadas("fila-2")[-1]["envio"])

    def test_bloqueio_do_portao_recusa_antes_da_janela(self):
        self.parada(evidencia=False)
        self.recusa("abrir da tarefa 2 (branch feat/2-algo) barrado", "falta a evidência", "#2 não foi liberada")

    def test_sem_conseguir_conferir_os_bloqueios_recusa(self):
        self.parada()
        plano = self.pasta(2) / "temp" / "plano-2.md"
        plano.write_text(plano.read_text(encoding="utf-8").replace("feat/2-algo", "-x"), encoding="utf-8")
        self.recusa("não consegui conferir os bloqueios de #2 (RuntimeError)", "nada foi liberado", codigo=2)

    def test_fora_do_windows_recusa_sem_janela(self):
        self.parada()
        self.troca_hello("no_windows", lambda: False)
        self.recusa("só existe no Windows", "`abrir 2`")

    def test_recusa_o_que_o_abrir_recusa(self):
        self.abre(2)  # parada em "implemento?"
        self.recusa('não está parada em "pode abrir"')
        self.roteiro("fila-2", parada="pode abrir?", estado="🔵 Coding")
        self.gerente("responde", "2", "siga")
        self.espera_turnos()
        self.gerente("acompanha")
        self.escreve(self.pasta(2), "temp/evidencia/evidencia-2/RESUMO.md", "ok")
        for args in (("abrir-hello", "2", "--base", "main"), ("--base", "main", "abrir-hello", "2")):
            with self.subTest(args):
                self.recusa("usa a base da fila", args=args)
        for numero in ("+2", "0_2", " 2"):
            with self.subTest(numero):
                self.recusa(codigo=2, args=("abrir-hello", numero))
        arquivo = self.sessao_viva(pasta=self.pasta(2))
        self.recusa("está aberta em outro lugar")
        arquivo.unlink()
        self.gerente("sessao", "2")
        self.recusa("é sua")

    def test_o_abrir_do_chat_nao_abre_janela(self):
        self.parada()
        self.libera_o_envio()
        self.assertEqual(self.pedidos, [])
        self.assertEqual(self.chamadas("fila-2")[-1]["envio"], "2:feat/2-algo:develop")


class DepoisDoMerge(CasoGerente):
    def test_merge_confirmado_guarda_plano_e_remove_worktree_e_branch(self):
        self.abre(2, 3)
        ramo = self.entrega(2)
        self.escreve(self.pasta(2), "temp/evidencia/RESUMO.md", "evidência")
        self.escreve(self.pasta(2), "tools/__pycache__/x.pyc", "")
        self.escreve(self.raiz, ".git/info/exclude", ".claude/worktrees/\n__pycache__/\n")
        saida = self.gerente("acompanha")
        self.assertIn("#2 entregue (merge confirmado)", saida)
        self.assertIn(f"#2 limpa: removi o worktree e a branch {ramo}", saida)
        self.assertFalse(self.pasta(2).exists())
        self.assertEqual(self.git("branch", "--list", ramo, cwd=self.raiz), "")
        guardado = self.raiz / "temp" / "fila" / "2" / "temp"
        self.assertTrue((guardado / "plano-2.md").is_file())
        self.assertEqual((guardado / "evidencia" / "RESUMO.md").read_text(encoding="utf-8"), "evidência")
        self.assertTrue(self.pasta(3).is_dir())
        self.assertNotIn("#2 entregue", self.gerente("acompanha"))

    def mantem(self, trecho):
        saida = self.gerente("acompanha")
        self.assertRegex(saida, rf"mantido: #2 · .*{trecho}")
        self.assertTrue(self.pasta(2).is_dir())
        self.assertTrue(self.git("branch", "--list", "feat/2-algo", cwd=self.raiz))
        self.assertNotIn("mantido: #2 · " + self.pasta(2).as_posix(), self.gerente("acompanha"))
        self.assertIn("mantido: #2", self.gerente())

    def test_mudanca_sem_commit_mantem(self):
        self.abre(2)
        self.entrega(2)
        self.escreve(self.pasta(2), "rascunho.txt", "não commitado")
        self.mantem("mudança sem commit")
        (self.pasta(2) / "rascunho.txt").unlink()
        saida = self.gerente("limpa", "2")
        self.assertIn("#2 limpa", saida)
        self.assertIn("título:", saida)
        self.assertFalse(self.pasta(2).exists())
        self.assertIn("título:", self.gerente("limpa", "2"))

    def test_link_ja_copiado_nao_impede_a_limpeza(self):
        self.abre(2)
        self.entrega(2)
        try:
            os.symlink("plano-2.md", self.pasta(2) / "temp" / "atalho.md")
        except OSError:
            self.skipTest("sem permissão para criar link")
        self.escreve(self.pasta(2), "rascunho.txt", "não commitado")
        self.gerente("acompanha")
        (self.pasta(2) / "rascunho.txt").unlink()
        self.assertIn("#2 limpa", self.gerente("limpa", "2"))

    def test_branch_apagada_na_limpeza_nao_derruba_o_resumo(self):
        self.abre(2)
        self.entrega(2)
        saida = self.gerente("acompanha")
        self.assertIn("#2 limpa", saida)
        self.assertNotIn("não consegui comparar", saida)

    def test_arquivo_ignorado_que_nao_se_refaz_mantem(self):
        self.abre(2)
        self.entrega(2)
        self.escreve(self.raiz, ".git/info/exclude", ".claude/worktrees/\n.env\n")
        self.escreve(self.pasta(2), ".env", "X=1")
        self.mantem(r"fora do git que não se refaz: \.env")

    def test_commit_que_nao_foi_na_pr_mantem(self):
        self.abre(2)
        self.entrega(2)
        self.escreve(self.pasta(2), "depois.txt", "depois do merge")
        self.commita(self.pasta(2), "depois do merge")
        self.mantem("commit nela que não foi na PR mergeada")

    def test_worktree_travado_mantem_e_ensina_a_destravar(self):
        self.abre(2)
        self.entrega(2)
        self.git("worktree", "lock", "--reason", "em uso", str(self.pasta(2)), cwd=self.raiz)
        self.mantem(r"worktree travado \(em uso\); destrave: git worktree unlock")

    def test_sessao_aberta_na_pasta_mantem(self):
        self.abre(2)
        self.entrega(2)
        self.sessao_viva(pasta=self.pasta(2))
        self.mantem("há uma sessão aberta nela")

    def test_espera_o_merge_e_abre_a_dependente(self):
        self.epic(1, 2, 3)
        self.issue(3, "- **Bloqueada por:** #2.")
        self.roteiro("fila-2", parada="pode abrir?")
        self.gerente("inicia", "1")
        self.espera_turnos()
        self.gerente("acompanha")
        self.roteiro("fila-2", parada="Nenhuma")
        self.marca(2)
        self.gerente("abrir", "2")
        self.espera_turnos()
        ramo, sha = self.trabalha(2)
        self.pr(52, "Closes #2", estado="OPEN", cabeca=ramo, ponta=sha)
        saida = self.gerente("acompanha")
        self.assertIn("#2 abriu a PR", saida)
        self.assertIn("abri #3", saida)  # a PR aberta já libera a dependente, sem esperar o merge

        self.mergeia(ramo)
        self.prs.clear()
        self.pr(52, "Closes #2", cabeca=ramo, ponta=sha)
        saida = self.gerente("acompanha")
        self.assertIn("#2 entregue", saida)
        self.assertEqual([c["pasta"] for c in self.chamadas()], ["fila-2", "fila-2", "fila-3"])


class DependenteEmPr(CasoGerente):
    def anterior_em_pr(self):
        ramo = "feat/2-algo"
        self.git("switch", "-q", "-c", ramo, cwd=self.raiz)
        self.escreve(self.raiz, "anterior.txt", "anterior")
        sha = self.commita(self.raiz, "anterior")
        self.git("push", "-q", "origin", ramo, cwd=self.raiz)
        self.git("switch", "-q", "develop", cwd=self.raiz)
        self.pr(52, "Closes #2", estado="OPEN", cabeca=ramo, ponta=sha)
        return sha

    def test_a_base_atrasada_na_pasta_principal_nao_atrasa_a_tarefa(self):
        self.epic(1, 2)
        self.escreve(self.raiz, "novo.txt", "do remoto")
        self.commita(self.raiz, "avanço")
        self.git("push", "-q", "origin", "develop", cwd=self.raiz)
        self.git("reset", "-q", "--hard", "HEAD~1", cwd=self.raiz)  # a develop local fica atrasada
        self.gerente("inicia", "1")
        self.espera_turnos()
        self.assertEqual(self.git("rev-parse", "HEAD", cwd=self.pasta(2)),
                         self.git("rev-parse", "origin/develop", cwd=self.raiz))
        self.assertNotEqual(self.git("rev-parse", "develop", cwd=self.raiz),
                            self.git("rev-parse", "origin/develop", cwd=self.raiz))

    def test_dependente_abre_com_a_base_e_a_ponta_da_anterior(self):
        self.epic(1, 2, 3)
        self.issue(3, "- **Bloqueada por:** #2.")
        sha = self.anterior_em_pr()  # a anterior sai da base antiga; depois a base avança
        self.escreve(self.raiz, "base.txt", "base")
        self.commita(self.raiz, "base nova")
        self.git("push", "-q", "origin", "develop", cwd=self.raiz)
        saida = self.gerente("inicia", "1", "--limite", "2")
        self.espera_turnos()
        self.assertIn("abri #3", saida)
        pasta = self.pasta(3)
        for ponta in ("origin/develop", sha):
            self.git("merge-base", "--is-ancestor", ponta, "HEAD", cwd=pasta)
        (chamada,) = self.chamadas("fila-3")
        self.assertIn("Já recebeu por merge a ponta da PR #52 (#2)", chamada["pedido"])
        self.assertIn("de quais tarefas e PRs depende", chamada["pedido"])

    def test_conflito_com_a_anterior_e_parada_com_o_motivo(self):
        self.epic(1, 2, 3)
        self.issue(3, "- **Bloqueada por:** #2.")
        ramo = "feat/2-algo"
        self.git("switch", "-q", "-c", ramo, cwd=self.raiz)
        self.escreve(self.raiz, "x.txt", "da anterior")
        sha = self.commita(self.raiz, "anterior")
        self.git("push", "-q", "origin", ramo, cwd=self.raiz)
        self.git("switch", "-q", "develop", cwd=self.raiz)
        self.escreve(self.raiz, "x.txt", "da base")
        self.commita(self.raiz, "base")
        self.git("push", "-q", "origin", "develop", cwd=self.raiz)
        self.pr(52, "Closes #2", estado="OPEN", cabeca=ramo, ponta=sha)
        self.gerente("inicia", "3")
        self.espera_turnos()
        self.assertEqual(self.chamadas("fila-3"), [])
        self.assertFalse(self.pasta(3).exists())
        self.assertIn("conflito ao receber a PR #52 de #2", self.gerente("acompanha"))


class Pendencias(CasoGerente):
    CORPO = ("## Pendências\n\n"
             "- [ ] conferência · agente · conferir a página no ar\n"
             "- [ ] ação do dev · dev · apagar o ensaio\n"
             "- [ ] conferência · agente · medir de novo · depois de #3")

    def entregue_com_pendencia(self):
        self.abre(2, 3)
        self.entrega(2, self.CORPO)
        return self.gerente("acompanha")

    def test_cada_pendencia_uma_vez_e_so_a_do_agente_pronta_roda(self):
        saida = self.entregue_com_pendencia()
        linhas = self.pendencias(saida)
        self.assertEqual(len(linhas), 3, saida)
        for linha in linhas:
            self.assertIn(f"{URL}/pull/52", linha)
        self.espera_turnos()
        saida = self.gerente("acompanha")
        self.assertEqual(self.pendencias(saida), [])
        self.assertIn(f"conferência terminou · {URL}/pull/52", saida)
        conferencias = self.chamadas("fila-conf-*")
        self.assertEqual(len(conferencias), 1, conferencias)
        (conferencia,) = conferencias
        self.assertIn("conferir a página no ar", conferencia["pedido"])
        args = conferencia["args"]
        self.assertEqual(args[args.index("--max-budget-usd") + 1], "1.00")
        self.assertIn("Bash(git push:*)", args)
        self.assertIn("PowerShell(gh pr merge:*)", args)
        self.assertIn("condição escrita ainda não cumprida", conferencia["pedido"])
        self.assertEqual(list((self.raiz / ".claude" / "worktrees").glob("fila-conf-*")), [])
        self.gerente("acompanha")
        self.assertEqual(len(self.chamadas("fila-conf-*")), 1)

    def test_pendencia_de_fork_nao_roda(self):
        self.abre(2)
        ramo, sha = self.trabalha(2)
        self.mergeia(ramo)
        self.pr(52, "Closes #2\n\n" + self.CORPO, cabeca=ramo, ponta=sha, fork=True)
        saida = self.gerente("acompanha")
        self.assertEqual(len(self.pendencias(saida)), 3, saida)
        self.espera_turnos()
        self.assertEqual(self.estado()["pendencias"], {})
        self.assertEqual(self.chamadas("fila-conf-*"), [])

    def test_conferencia_do_dev_nao_roda(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\n- [ ] conferência · dev · olhar a tela")
        self.gerente("acompanha")
        self.assertEqual(self.estado()["pendencias"], {})

    def test_uma_conferencia_por_pr_de_cada_vez(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\n- [ ] conferência · agente · a primeira\n"
                        "- [ ] conferência · agente · a segunda")
        self.gerente("acompanha")
        self.assertEqual(len(self.estado()["pendencias"]), 1)
        self.espera_turnos()
        self.gerente("acompanha")
        self.espera_turnos()
        self.assertEqual(len(self.chamadas("fila-conf-*")), 2)

    def test_caixa_que_ganhou_resultado_sem_marcar_nao_roda_de_novo(self):
        self.abre(2)
        ramo, sha = self.trabalha(2)
        self.mergeia(ramo)
        corpo = "Closes #2\n\n## Pendências\n\n- [ ] conferência · agente · conferir"
        self.pr(52, corpo, cabeca=ramo, ponta=sha)
        self.gerente("acompanha")
        self.espera_turnos()
        self.prs[-1]["body"] = corpo + " — não deu: sem rede"  # a mesma PR, com o corpo editado
        self.gerente("acompanha")
        self.gerente("acompanha")
        self.espera_turnos()
        self.assertEqual(len(self.chamadas("fila-conf-*")), 1)

    def test_conferencia_que_nao_abre_e_tentada_de_novo(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\n- [ ] conferência · agente · conferir")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_EXECPATH": str(self.tmp / "nao-existe")}):
            saida = self.gerente("acompanha")
        self.assertIn("não consegui rodar a conferência", saida)
        self.assertEqual(self.estado()["pendencias"], {})
        self.assertEqual(list((self.raiz / ".claude" / "worktrees").glob("fila-conf-*")), [])
        self.gerente("acompanha")
        self.espera_turnos()
        self.assertEqual(len(self.chamadas("fila-conf-*")), 1)
        # interrompida entre gravar o registro e abrir o processo
        dados = self.estado()
        (registro,) = dados["pendencias"].values()
        registro.update(turnos=[], reservada=0)
        self.grava_estado(dados)
        self.gerente("acompanha")
        self.espera_turnos()
        self.assertEqual(len(self.chamadas("fila-conf-*")), 2)

    def test_conferencia_que_passa_do_prazo_e_parada(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\n- [ ] conferência · agente · conferir")
        dorme = [sys.executable, "-c", "import time; time.sleep(600)"]

        def lento(cmd, *args, **kwargs):
            if cmd[0] != FALSO:
                return POPEN_REAL(cmd, *args, **kwargs)
            processo = POPEN_REAL(dorme, *args, **kwargs)
            self.addCleanup(processo.kill)
            return processo

        with mock.patch("subprocess.Popen", lento):
            saida = self.gerente("acompanha")
            if "passou de 10 minutos" not in saida:
                saida = self.gerente("acompanha")
        self.assertIn("passou de 10 minutos", saida)

    def test_nao_conclui_com_pendencia_e_encerra_quando_o_dev_manda(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\n- [ ] ação do dev · dev · apagar o ensaio")
        saida = self.gerente("acompanha")
        self.assertIn("a fila não está concluída", saida)
        self.assertNotIn("Fila concluída", saida)
        self.assertIn("falta: ação do dev · #2 · dev · apagar o ensaio", self.gerente())
        saida = self.gerente("encerra")
        self.assertIn("fica registrada: ação do dev · #2 · dev · apagar o ensaio", saida)
        self.assertIn("encerrada pelo dev com 1 pendência", saida)
        self.assertFalse(self.registro.parent.exists())  # a fila encerrada some
        self.assertIn("sem fila gravada", self.gerente("acompanha", codigo=1))

    def test_sem_pendencia_a_fila_conclui(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\nNenhuma")
        saida = self.gerente("acompanha")
        self.assertIn("Fila concluída: 1 entregue(s), nada pendente.", saida)
        self.assertIn("título: ✅ · fila 1 · concluída · 1 entregue(s)", saida)

    def test_nao_encerra_com_tarefa_sem_entrega(self):
        self.abre(2)
        self.assertIn("tarefa sem entrega: #2", self.gerente("encerra", codigo=1))


if __name__ == "__main__":
    unittest.main()


class VariasFilas(CasoGerente):
    """Cada fila tem escopo, estado, acompanhamento, título e resumo próprios; uma não muda a outra."""

    FEITO = "## Pendências\n\nNenhuma"

    def da_fila(self, nome):
        return self.raiz / ".git" / "gateflow" / "filas" / nome

    def estado_de(self, nome):
        return json.loads((self.da_fila(nome) / "gerente.json").read_text(encoding="utf-8"))

    def foto(self, nome):
        return [(self.da_fila(nome) / a).read_bytes() for a in ("fila.json", "gerente.json")]

    def duas(self, *opcoes):
        """Fila 1 com o epic #1 (tarefa 2) e fila 2 com o epic #10 (tarefa 11), as duas paradas em "implemento?"."""
        self.epic(1, 2)
        self.epic(10, 11)
        self.gerente("inicia", "1", *opcoes)
        self.espera_turnos()
        self.gerente()
        antes = self.foto("1")
        saida = self.gerente("inicia", "10", *opcoes)
        self.espera_turnos()
        return antes, saida

    def test_fila_nova_nao_substitui_nem_altera_a_que_existe(self):
        antes, saida = self.duas()
        self.assertIn("abri #11", saida)
        self.assertIn("\nfila: 2\n", saida)
        self.assertRegex(saida, r"título: 🔵 · fila 2 · 0/1 concluída\(s\) · rodando #11")
        self.assertNotIn("#2", saida)
        self.assertEqual(self.foto("1"), antes)
        self.assertEqual(self.fila_gravada()["escopo"], [1])
        self.assertEqual(list(self.estado_de("1")["tarefas"]), ["2"])
        self.assertEqual(list(self.estado_de("2")["tarefas"]), ["11"])

    def test_repetir_o_inicia_com_o_mesmo_escopo_nao_cria_outra_fila(self):
        self.duas()
        self.assertIn("\nfila: 2\n", self.gerente("inicia", "10"))
        self.assertEqual(sorted(p.name for p in self.da_fila("1").parent.iterdir() if p.is_dir()), ["1", "2"])

    def test_cada_fila_tem_resumo_e_titulo_proprios_e_sem_nome_o_programa_as_lista(self):
        self.duas()
        lidas = len(self.chamadas_gh)
        saida = self.gerente()
        self.assertIn("fila 1: #1 · acompanhamento parado", saida)
        self.assertIn("fila 2: #10 · acompanhamento parado", saida)
        self.assertNotIn("título:", saida)
        self.assertEqual(len(self.chamadas_gh), lidas)  # a lista não lê o GitHub
        um, dois = self.gerente("--fila", "1"), self.gerente("--fila", "2")
        self.assertIn("título: 🟡 · fila 1 · 0/1 concluída(s) · com você #2 (implemento?)", um)
        self.assertIn("título: 🟡 · fila 2 · 0/1 concluída(s) · com você #11 (implemento?)", dois)
        self.assertNotIn("#11", um)
        self.assertNotIn("#2 ", dois)
        self.assertIn("há mais de uma fila (1, 2)", self.gerente("acompanha", codigo=1))

    def test_acompanhamento_de_uma_fila_nao_barra_o_da_outra(self):
        self.duas()
        dados = self.estado_de("1")
        dados["espera"] = {"pid": os.getppid(), "batida": time.time()}
        (self.da_fila("1") / "gerente.json").write_text(json.dumps(dados), encoding="utf-8")
        self.assertIn("já há um acompanhamento", self.gerente("acompanha", "--fila", "1", codigo=1))
        self.assertIn('#11 parou em "implemento?"', self.gerente("acompanha", "--fila", "2"))

    def test_resposta_vai_para_a_fila_da_tarefa_e_nao_muda_a_outra(self):
        antes, _ = self.duas()
        self.gerente("acompanha", "--fila", "2")
        self.gerente("responde", "11", "sim")
        self.espera_turnos()
        self.assertEqual(len(self.estado_de("2")["tarefas"]["11"]["turnos"]), 2)
        self.assertEqual(self.foto("1"), antes)

    def test_falha_ao_abrir_numa_fila_fica_nela(self):
        self.epic(1, 2)
        self.epic(10, 11)
        self.gerente("inicia", "1")
        self.espera_turnos()
        self.gerente()
        antes = self.foto("1")
        self.pasta(11).mkdir(parents=True)  # a pasta já existe: a fila 2 não consegue abrir a #11
        saida = self.gerente("inicia", "10")
        self.assertIn("não abri #11", saida)
        self.assertIn("11", self.estado_de("2")["falhas"])
        self.assertEqual(self.foto("1"), antes)
        self.assertNotIn("#11", self.gerente("--fila", "1"))

    def test_encerrar_uma_fila_apaga_so_a_dela(self):
        antes, _ = self.duas()
        self.gerente("acompanha", "--fila", "2")
        self.entrega(11, self.FEITO)
        self.gerente("acompanha", "--fila", "2")
        saida = self.gerente("encerra", "--fila", "2")
        self.assertIn("título: ✅ · fila 2 · encerrada · 1 entregue(s) · 0 pendência(s)", saida)
        self.assertFalse(self.da_fila("2").exists())
        self.assertEqual(self.foto("1"), antes)
        # sobrou uma fila: o comando sem nome volta a ser dela
        self.assertIn("título: 🟡 · fila 1 · 0/1 concluída(s) · com você #2 (implemento?)", self.gerente())
        # e o número da encerrada fica livre para a próxima
        self.epic(20, 21)
        self.assertIn("\nfila: 2\n", self.gerente("inicia", "20"))

    def test_mesma_tarefa_em_duas_filas_e_aberta_por_uma_so(self):
        self.epic(1, 2, 3)
        self.gerente("inicia", "1")
        self.espera_turnos()
        saida = self.gerente("inicia", "3")
        self.assertIn("\nfila: 2\n", saida)
        self.assertNotIn("abri #3", saida)
        self.assertIn("em andamento fora do programa: #3 · aberta pela fila 1", saida)
        self.assertEqual(self.estado_de("2")["tarefas"], {})
        self.assertEqual(sorted(self.estado_de("1")["tarefas"]), ["2", "3"])
        # o comando com o número da tarefa acha a fila que a abriu
        self.gerente("acompanha", "--fila", "1")
        self.gerente("responde", "3", "sim")
        self.espera_turnos()
        self.assertEqual(len(self.estado_de("1")["tarefas"]["3"]["turnos"]), 2)
        # entregue, conta como concluída nas duas
        self.entrega(3, self.FEITO)
        self.assertIn("Fila concluída: 1 entregue(s)", self.gerente("acompanha", "--fila", "2"))
        self.assertIn("resumo: faltam 1 de 2 · 1 concluída(s)", self.gerente("--fila", "1"))

    def test_tarefa_ainda_nao_aberta_espera_a_fila_mais_antiga(self):
        self.epic(1, 2, 3)
        self.gerente("inicia", "1", "--limite", "1")
        self.espera_turnos()
        saida = self.gerente("inicia", "3")
        self.assertIn("esperando #3 · na fila 1, que a abre", saida)
        self.assertEqual(self.estado_de("2")["tarefas"], {})
        self.assertFalse(self.pasta(3).exists())

    def test_o_limite_vale_em_cada_fila(self):
        self.epic(1, 2, 3)
        self.epic(10, 11, 12)
        saida = self.gerente("inicia", "1", "--limite", "1")
        self.assertIn("limite de 1 sessões", saida)
        saida = self.gerente("inicia", "10", "--limite", "1")
        self.espera_turnos()
        self.assertIn("abri #11", saida)  # a tarefa em andamento na fila 1 não ocupa o limite da 2
        self.assertIn("esperando #12 · limite de 1 sessões", saida)
        self.assertEqual(list(self.estado_de("1")["tarefas"]), ["2"])
        self.assertEqual(list(self.estado_de("2")["tarefas"]), ["11"])

    def test_fila_da_versao_anterior_vira_a_fila_1(self):
        self.abre(2)
        antes = self.foto("1")
        gateflow = self.da_fila("1").parents[1]
        for arquivo in ("fila.json", "gerente.json"):
            os.replace(self.da_fila("1") / arquivo, gateflow / arquivo)
        (self.da_fila("1") / "leitura.json").unlink()  # a versão anterior não gravava a leitura
        self.da_fila("1").rmdir()
        saida = self.gerente()
        self.assertIn("título: 🟡 · fila 1 · 0/1 concluída(s) · com você #2 (implemento?)", saida)
        self.assertEqual(self.foto("1")[0], antes[0])
        self.assertFalse((gateflow / "gerente.json").exists())
        self.gerente("responde", "2", "sim")
        self.espera_turnos()
        self.assertEqual(len(self.estado()["tarefas"]["2"]["turnos"]), 2)

    def test_conferencia_da_mesma_pr_roda_numa_fila_so(self):
        self.abre(2, 3)
        self.gerente("inicia", "2")
        self.entrega(2, "## Pendências\n\n- [ ] conferência · agente · conferir a página no ar")
        self.gerente("acompanha", "--fila", "1")
        self.espera_turnos()
        self.gerente("acompanha", "--fila", "1")
        self.assertEqual(len(self.chamadas("fila-conf-*")), 1)
        saida = self.gerente("acompanha", "--fila", "2")
        self.assertEqual(len(self.pendencias(saida)), 1, saida)  # a pendência aparece, a conferência não repete
        self.assertEqual(self.estado_de("2")["pendencias"], {})
        # a anotação vale mesmo quando o estado da fila que conferiu já não existe
        dados = self.estado_de("1")
        dados["pendencias"] = {}
        (self.da_fila("1") / "gerente.json").write_text(json.dumps(dados), encoding="utf-8")
        self.gerente("acompanha", "--fila", "2")
        self.espera_turnos()
        self.assertEqual(len(self.chamadas("fila-conf-*")), 1)


class Situacao(CasoGerente):
    """`situacao --json`: todas as filas, só do que está gravado."""

    ESTADOS = {"rodando", "esperando", "perguntou", "liberar", "parou", "pr_aberta", "sua", "entregue"}
    CAMPOS = {"numero", "titulo", "estado", "etapa", "etapas_puladas", "motivo", "gasto", "teto", "minutos",
              "ultima_fala", "passos", "relato", "pr"}

    def da_fila(self, nome):
        return self.raiz / ".git" / "gateflow" / "filas" / nome

    def situacao(self, *args):
        """A saída lida como JSON; a chamada não consulta o GitHub nem muda arquivo de fila nenhuma."""
        pastas = sorted(p for p in self.da_fila("1").parent.iterdir() if p.is_dir())
        antes = {a: a.read_bytes() for p in pastas for a in sorted(p.iterdir())}
        consultas, chamadas = len(self.chamadas_gh), len(self.chamadas())
        dados = json.loads(self.gerente("situacao", "--json", *args))
        self.assertEqual(len(self.chamadas_gh), consultas)
        self.assertEqual(len(self.chamadas()), chamadas)
        self.assertEqual({a: a.read_bytes() for p in pastas for a in sorted(p.iterdir())}, antes)
        for fila in dados["filas"]:
            for tarefa in fila["tarefas"]:
                self.assertEqual(set(tarefa), self.CAMPOS)
                self.assertIn(tarefa["estado"], self.ESTADOS)
        return dados

    def tarefa(self, n, dados=None, fila=0):
        return next(t for t in (dados or self.situacao())["filas"][fila]["tarefas"] if t["numero"] == n)

    def test_todas_as_filas_com_limite_teto_acompanhamento_e_a_hora_da_leitura(self):
        self.epic(1, 2)
        self.epic(10, 11)
        self.gerente("inicia", "1", "--limite", "2", "--teto", "9")
        self.espera_turnos()
        self.gerente()
        self.gerente("inicia", "10")
        self.espera_turnos()
        self.gerente("acompanha", "--fila", "2")
        dados = self.situacao()
        self.assertEqual((dados["versao"], dados["ilegiveis"]), (1, []))
        um, dois = dados["filas"]
        self.assertEqual({c: um[c] for c in ("nome", "limite", "teto", "acompanhando", "pode_encerrar")},
                         {"nome": "1", "limite": 2, "teto": 9.0, "acompanhando": False, "pode_encerrar": False})
        self.assertEqual((dois["nome"], dois["limite"], dois["teto"]), ("2", 5, 15.0))
        self.assertRegex(um["leitura"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual(um["tarefas"], [{
            "numero": 2, "titulo": "tarefa 2", "estado": "perguntou", "etapa": None, "etapas_puladas": [],
            "motivo": "implemento?", "gasto": 0.25, "teto": 9.0, "minutos": 0, "ultima_fala": None, "passos": {},
            "relato": None, "pr": None}])
        self.assertEqual([t["numero"] for t in dois["tarefas"]], [11])
        self.assertEqual([f["nome"] for f in self.situacao("--fila", "2")["filas"]], ["2"])

    def test_sem_o_json_o_comando_e_recusado(self):
        self.gerente("situacao", codigo=2)

    def test_sem_fila_gravada_sai_vazio_e_nada_e_criado(self):
        self.assertEqual(json.loads(self.gerente("situacao", "--json")), {"versao": 1, "filas": [], "ilegiveis": []})
        self.assertFalse((self.raiz / ".git" / "gateflow").exists())

    def test_tarefa_rodando_traz_a_etapa_do_plano_a_ultima_fala_e_o_acompanhamento(self):
        self.segura(2, ["🔵 Coding", "rodar os testes", "- Etapa: Testes\n- Etapas puladas: Código\n"])
        self.epic(1, 2, 3)
        self.issue(3, "- **Bloqueada por:** #2.")
        self.gerente("inicia", "1")
        self.espera_plano(2, "rodar os testes")
        estado = self.estado()
        saida = estado["tarefas"]["2"]["turnos"][-1]["saida"]
        falas = [{"type": "assistant", "message": {"content": [{"type": "text", "text": "Vou  começar.\n"}]}},
                 {"type": "assistant", "message": {"content": [{"type": "text", "text": "Estou testando.\x07"},
                                                               {"type": "tool_use", "name": "Bash"}]}},
                 {"type": "assistant", "parent_tool_use_id": "t1",
                  "message": {"content": [{"type": "text", "text": "fala de subagente"}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "content": "saída"}]}}]
        with open(saida, "a", encoding="utf-8") as arquivo:
            arquivo.write("".join(json.dumps(f) + "\n" for f in falas) + '{"type": "assistant", "mess')
        estado["espera"] = {"pid": os.getpid(), "batida": time.time()}
        self.grava_estado(estado)
        dados = self.situacao()
        fila = dados["filas"][0]
        self.assertEqual((fila["acompanhando"], fila["pode_encerrar"]), (True, False))
        rodando = self.tarefa(2, dados)
        self.assertEqual({c: rodando[c] for c in ("estado", "etapa", "etapas_puladas", "motivo", "ultima_fala")},
                         {"estado": "rodando", "etapa": "Testes", "etapas_puladas": ["Código"], "motivo": None,
                          "ultima_fala": "Estou testando."})
        espera = self.tarefa(3, dados)
        self.assertEqual((espera["estado"], espera["gasto"], espera["minutos"]), ("esperando", 0, 0))
        self.assertIn("#2", espera["motivo"])

    def test_passos_sao_lidos_na_hora_com_a_tarefa_rodando_e_o_relato_sai_depois_da_parada(self):
        self.segura(2, ["🔵 Coding", "codar"], estado="🔵 Coding", parada="pode abrir")
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.espera_plano(2, "codar")
        plano = self.pasta(2) / "temp" / "plano-2.md"
        for args in (("Código", "--passos", "Escrever o botão"),
                     ("Liberação", "--feito", "O botão.", "--testado", "Os filtros.", "--nao-testado", "O celular.")):
            r = self.roda("etapa.py", *args, "--plano", plano, cwd=self.pasta(2))
            self.assertEqual(r.codigo, 0, r.saida)
        passos = {"Código": [{"texto": "Escrever o botão", "situacao": "feito"}]}
        rodando = self.tarefa(2)
        self.assertEqual((rodando["estado"], rodando["passos"], rodando["relato"]), ("rodando", passos, None))
        self.segue(2, 1)
        self.filhos[-1].wait(timeout=60)  # fora do Windows, o turno segurado que o teste não colhe parece vivo
        self.gerente("acompanha")
        parada = self.tarefa(2)
        self.assertEqual((parada["estado"], parada["passos"]), ("liberar", passos))
        self.assertEqual(parada["relato"], {"feito": "O botão.", "testado": "Os filtros.",
                                            "nao_testado": "O celular.", "prova": ""})

    def test_parada_em_pode_abrir_e_liberar_e_erro_do_turno_e_parou(self):
        self.roteiro("fila-2", parada="pode abrir", estado="🔵 Coding", cabecalho="- Etapa: Liberação\n")
        self.roteiro("fila-3", tipo="error_max_budget_usd", custo=15)
        self.abre(2, 3)
        dados = self.situacao()
        libera, parou = self.tarefa(2, dados), self.tarefa(3, dados)
        self.assertEqual((libera["estado"], libera["etapa"], libera["motivo"]),
                         ("liberar", "Liberação", "Esperando você liberar"))
        self.assertEqual((parou["estado"], parou["motivo"], parou["gasto"]), ("parou", "o teto de gasto acabou", 15))

    def test_sessao_do_dev_e_sua_e_com_pr_aberta_passa_a_pr_aberta(self):
        self.roteiro("fila-3", parada="nenhuma", estado="🟡 Human Review")
        self.abre(2, 3)
        self.gerente("sessao", "2")
        sua = self.tarefa(2)
        self.assertEqual((sua["estado"], sua["motivo"]), ("sua", "Sessão com você"))
        self.assertEqual(self.tarefa(3)["estado"], "parou")
        self.pr(70, "Closes #3", estado="OPEN", cabeca="feat/3-algo")
        self.assertIsNone(self.tarefa(3)["pr"])  # o que o GitHub diz só muda quando um comando o lê
        self.gerente()
        com_pr = self.tarefa(3)
        self.assertEqual((com_pr["estado"], com_pr["motivo"], com_pr["pr"]),
                         ("pr_aberta", "PR aberta; o merge é seu", {"numero": 70, "url": f"{URL}/pull/70"}))

    def test_pr_da_branch_liberada_sem_closes_tambem_e_pr_aberta(self):
        self.roteiro("fila-2", parada="pode abrir", estado="🔵 Coding")
        self.abre(2)
        self.roteiro("fila-2", parada="nenhuma", estado="🟡 Human Review")
        self.marca(2)
        self.gerente("abrir", "2")
        self.espera_turnos()
        self.pr(70, "sem a palavra", estado="OPEN", cabeca="feat/2-algo")
        self.gerente("acompanha")
        self.assertEqual((self.tarefa(2)["estado"], self.tarefa(2)["pr"]["numero"]), ("pr_aberta", 70))

    def test_turno_gravado_pela_metade_nao_esconde_a_fila(self):
        self.abre(2)
        estado = self.estado()
        estado["tarefas"]["2"]["turnos"].append({"k": 2, "pid": 1})
        del estado["tarefas"]["2"]["pasta"]
        self.grava_estado(estado)
        dados = self.situacao()
        self.assertEqual((dados["ilegiveis"], self.tarefa(2, dados)["estado"]), ([], "rodando"))

    def test_entregue_traz_a_pr_e_a_fila_concluida_pode_encerrar(self):
        self.abre(2)
        self.entrega(2, "## Pendências\n\nNenhuma")
        self.assertIn("Fila concluída", self.gerente("acompanha"))
        dados = self.situacao()
        feita = self.tarefa(2, dados)
        self.assertEqual((feita["estado"], feita["motivo"], feita["pr"]),
                         ("entregue", None, {"numero": 52, "url": f"{URL}/pull/52"}))
        self.assertEqual((feita["titulo"], feita["gasto"]), ("tarefa 2", 0.25))
        self.assertIs(dados["filas"][0]["pode_encerrar"], True)
        (self.da_fila("1") / "leitura.json").unlink()  # sem a leitura, vale a entrega que o gerenciador gravou
        sem = self.situacao()
        self.assertEqual((self.tarefa(2, sem)["estado"], sem["filas"][0]["pode_encerrar"]), ("entregue", None))

    def test_sem_leitura_gravada_o_que_vem_do_github_sai_vazio(self):
        self.abre(2)
        (self.da_fila("1") / "leitura.json").unlink()
        dados = self.situacao()
        fila = dados["filas"][0]
        self.assertEqual((fila["leitura"], fila["pode_encerrar"], fila["limite"]), (None, None, 5))
        tarefa = self.tarefa(2, dados)
        self.assertEqual((tarefa["titulo"], tarefa["pr"], tarefa["estado"]), (None, None, "perguntou"))

    def test_fila_com_arquivo_ilegivel_e_dita_e_nao_derruba_as_outras(self):
        self.epic(1, 2)
        self.epic(10, 11)
        self.gerente("inicia", "1")
        self.espera_turnos()
        self.gerente()
        self.gerente("inicia", "10")
        self.espera_turnos()
        (self.da_fila("1") / "gerente.json").write_text("{", encoding="utf-8")
        dados = self.situacao()
        self.assertEqual((dados["ilegiveis"], [f["nome"] for f in dados["filas"]]), (["1"], ["2"]))

    def test_fila_unica_da_versao_anterior_e_lida_sem_ser_migrada(self):
        self.abre(2)
        pasta = self.da_fila("1")
        for nome in ("fila.json", "gerente.json"):
            os.replace(pasta / nome, pasta.parents[1] / nome)
        shutil.rmtree(pasta.parent)
        dados = json.loads(self.gerente("situacao", "--json"))
        self.assertEqual([(f["nome"], f["leitura"]) for f in dados["filas"]], [("1", None)])
        self.assertEqual(self.tarefa(2, dados)["estado"], "perguntou")
        self.assertFalse(pasta.parent.exists())

    def test_acompanhamento_grava_a_leitura_a_cada_volta(self):
        self.segura(2, ["🔵 Coding", "codar"])
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.espera_plano(2, "codar")
        leitura = self.da_fila("1") / "leitura.json"
        leitura.unlink()
        vistas = []
        self.ao_dormir = [lambda: vistas.append(leitura.exists()), lambda: self.segue(2, 1)]
        self.segurados = False
        self.gerente("acompanha")
        self.assertEqual(vistas, [True])


class Conversa(CasoGerente):
    """`mensagem <n>` e `conversa <n> --json`: o dev fala com a tarefa por um programa."""

    def mensagem(self, n, texto, *args, codigo=0):
        """O texto vai pela entrada padrão, como o painel envia."""
        entrada = io.TextIOWrapper(io.BytesIO(texto.encode("utf-8")), encoding="utf-8")
        with mock.patch.object(sys, "stdin", entrada):
            return self.gerente("mensagem", str(n), "-", *args, codigo=codigo)

    def conversa(self, n, *args):
        """A saída lida como JSON; a chamada não consulta o GitHub, não abre turno nem muda arquivo."""
        filas = self.raiz / ".git" / "gateflow"
        antes = {a: a.read_bytes() for a in sorted(filas.rglob("*")) if a.is_file()}
        consultas, chamadas = len(self.chamadas_gh), len(self.chamadas())
        dados = json.loads(self.gerente("conversa", str(n), "--json", *args))
        self.assertEqual(len(self.chamadas_gh), consultas)
        self.assertEqual(len(self.chamadas()), chamadas)
        self.assertEqual({a: a.read_bytes() for a in sorted(filas.rglob("*")) if a.is_file()}, antes)
        self.assertEqual(set(dados), {"versao", "numero", "fila", "rodando", "mensagens", "esperando"})
        return dados

    def roda_segurada(self, n=2):
        """A tarefa aberta, com o primeiro turno esperando o `segue`."""
        self.segura(n, ["⚪ Planning", "ler a issue"])
        self.epic(1, n)
        self.gerente("inicia", "1")
        self.espera_plano(n, "ler a issue")

    def test_tarefa_parada_recebe_o_texto_sem_mudanca_na_mesma_sessao(self):
        self.abre(2)
        texto = "  troque a opção B:\r\n\n- ação já\n\"aspas\" e $HOME\n"
        saida = self.mensagem(2, texto)
        self.espera_turnos()
        self.assertIn("mensagem entregue a #2 · teto restante US$ 14,75", saida)
        primeira, segunda = self.chamadas("fila-2")
        self.assertEqual(segunda["pedido"], texto)
        self.assertEqual(segunda["sessao"], primeira["sessao"])
        self.assertIn("--resume", segunda["args"])
        self.assertNotIn("mensagens", [c for c, v in self.estado()["tarefas"]["2"].items() if v])

    def test_mensagem_vazia_ou_para_tarefa_que_o_programa_nao_abriu_e_recusada(self):
        self.abre(2)
        self.assertIn("mensagem vazia", self.mensagem(2, " \n", codigo=1))
        self.assertIn("#9 não foi aberta pelo programa", self.gerente("mensagem", "9", "oi", codigo=1))
        self.assertEqual(len(self.chamadas()), 1)

    def test_com_o_turno_rodando_as_mensagens_ficam_guardadas_e_chegam_uma_por_turno_na_ordem(self):
        self.roda_segurada()
        self.assertIn("mensagem guardada para #2", self.mensagem(2, "primeira"))
        saida = self.gerente("mensagem", "2", "segunda")  # outro processo do programa: a primeira está no disco
        self.assertIn("(2 na espera)", saida)
        self.assertEqual([m["texto"] for m in self.estado()["tarefas"]["2"]["mensagens"]], ["primeira", "segunda"])
        self.assertEqual(len(self.chamadas()), 1)
        self.solta_turnos()
        saida = self.gerente("acompanha")
        self.assertEqual([c["pedido"] for c in self.chamadas("fila-2")[1:]], ["primeira", "segunda"])
        self.assertEqual(saida.count("mensagem entregue a #2"), 2)
        self.assertEqual(self.estado()["tarefas"]["2"]["mensagens"], [])
        self.assertIn("com você: #2 (implemento?)", saida)
        self.assertEqual(len(self.estado()["tarefas"]["2"]["turnos"]), 3)

    def test_mensagem_que_nao_da_para_entregar_avisa_e_continua_guardada_na_frente_da_nova(self):
        self.segura(2, ["⚪ Planning", "ler a issue"], custo=15.0)
        self.epic(1, 2)
        self.gerente("inicia", "1")
        self.espera_plano(2, "ler a issue")
        self.mensagem(2, "antiga")
        self.solta_turnos()
        saida = self.gerente("acompanha")
        self.assertIn("#2 · mensagem não entregue, continua guardada (1 na espera): o teto de #2 acabou", saida)
        self.assertEqual(len(self.chamadas()), 1)
        self.assertIn("o teto de #2 acabou", self.mensagem(2, "nova", codigo=1))
        self.assertEqual([m["texto"] for m in self.estado()["tarefas"]["2"]["mensagens"]], ["antiga"])
        self.roteiro("fila-2", custo=16.0)
        self.assertIn("espera as 1 enviada(s) antes dela", self.mensagem(2, "nova", "--teto", "20"))
        self.espera_turnos()
        self.assertEqual(self.chamadas("fila-2")[1]["pedido"], "antiga")
        self.assertEqual([m["texto"] for m in self.estado()["tarefas"]["2"]["mensagens"]], ["nova"])

    def test_tarefa_assumida_e_retomada_se_a_sessao_nao_esta_aberta_e_recusada_se_esta(self):
        self.abre(2)
        self.gerente("sessao", "2")
        sessao = self.chamadas()[0]["sessao"]
        for dados in ({"sessao": sessao}, {"pasta": self.pasta(2)}):
            arquivo = self.sessao_viva(**dados)
            self.assertIn("a sessão de #2 está aberta em outro lugar", self.mensagem(2, "oi", codigo=1))
        self.assertEqual(len(self.chamadas()), 1)
        self.assertFalse(self.estado()["tarefas"]["2"].get("mensagens"))
        arquivo.unlink()
        self.mensagem(2, "oi de novo")
        self.espera_turnos()
        segunda = self.chamadas("fila-2")[1]
        self.assertEqual((segunda["pedido"], segunda["sessao"]), ("oi de novo", sessao))
        self.assertEqual(self.estado()["tarefas"]["2"]["dono"], "dev")
        self.gerente()
        self.assertIn("é sua", self.gerente("responde", "2", "sim", codigo=1))

    def test_mensagem_guardada_para_tarefa_assumida_espera_a_sessao_fechar(self):
        self.roda_segurada()
        self.mensagem(2, "quando parar")
        self.gerente("sessao", "2", "--para")
        self.solta_turnos()
        arquivo = self.sessao_viva(pasta=self.pasta(2))
        self.assertIn("mensagem não entregue, continua guardada (1 na espera): a sessão de #2 está aberta",
                      self.gerente("inicia", "1"))
        self.assertEqual(len(self.chamadas()), 1)
        arquivo.unlink()
        self.assertIn("mensagem entregue a #2", self.gerente("inicia", "1"))
        self.espera_turnos()
        self.assertEqual(self.chamadas("fila-2")[1]["pedido"], "quando parar")

    def test_pode_abrir_por_mensagem_nao_libera_push_nem_pr(self):
        self.roteiro("fila-2", estado="🔵 Coding", parada="pode abrir")
        self.assertIn("abrir a PR: `abrir 2`", self.abre(2))
        os.environ["GATEFLOW_PORTOES"] = "0"  # nem com o portão desligado
        self.mensagem(2, "pode abrir")
        self.espera_turnos()
        chamada = self.chamadas("fila-2")[1]
        self.assertEqual((chamada["pedido"], chamada["envio"]), ("pode abrir", None))
        proibidos = chamada["args"][chamada["args"].index("--disallowedTools") + 1:]
        for comando in ("git push", "gh pr create", "gh pr merge"):
            self.assertIn(f"Bash({comando}:*)", proibidos)
            self.assertIn(f"PowerShell({comando}:*)", proibidos)
        self.gerente()
        tarefa = self.estado()["tarefas"]["2"]
        self.assertNotIn("envio", tarefa)
        self.assertTrue(tarefa["parada"]["abrir"])  # continua esperando o `abrir`, com a pergunta do portão
        del os.environ["GATEFLOW_PORTOES"]
        self.assertIn("o portão não perguntou ao dev", self.gerente("abrir", "2", codigo=1))

    def test_com_a_pr_aberta_a_mensagem_mantem_a_liberacao_que_o_abrir_deu(self):
        self.roteiro("fila-2", estado="🔵 Coding", parada="pode abrir")
        self.abre(2)
        self.marca(2)
        self.roteiro("fila-2", estado="🟡 Human Review", parada="nenhuma")
        self.gerente("abrir", "2")
        self.espera_turnos()
        ramo, sha = self.trabalha(2)
        self.pr(52, "Closes #2", estado="OPEN", cabeca=ramo, ponta=sha)
        self.mensagem(2, "corrija o título")
        self.espera_turnos()
        chamada = self.chamadas("fila-2")[2]
        self.assertEqual(chamada["envio"], f"2:{ramo}:develop")
        self.assertNotIn("Bash(git push:*)", chamada["args"])

    def test_conversa_traz_em_ordem_o_que_o_dev_enviou_o_que_a_tarefa_respondeu_e_o_que_espera(self):
        self.abre(2)
        self.roteiro("fila-2", texto="RESPOSTA\nem duas linhas", parada="e agora?")
        self.mensagem(2, "um\r\ndois")
        self.espera_turnos()
        self.segura(2, ["⚪ Planning", "pensando"])
        self.gerente("responde", "2", "pelo chat da fila")
        self.espera_plano(2, "pensando")
        self.mensagem(2, "esta espera")
        self.mensagem(2, "e esta também")
        dados = self.conversa(2)
        self.assertEqual((dados["versao"], dados["numero"], dados["fila"], dados["rodando"]), (1, 2, "1", True))
        vistas = [(m["de"], m["turno"], m["texto"]) for m in dados["mensagens"]]
        self.assertEqual(vistas[1:], [
            ("tarefa", 1, "TEXTO-DA-TAREFA"), ("dev", 2, "um\r\ndois"), ("tarefa", 2, "RESPOSTA\nem duas linhas"),
            ("dev", 3, "pelo chat da fila")])
        self.assertEqual(vistas[0][:2], ("programa", 1))
        self.assertIn("/gateflow:start 2", vistas[0][2])
        for m in dados["mensagens"]:
            self.assertEqual(set(m), {"de", "texto", "quando", "turno"} | ({"erro"} if m["de"] == "tarefa" else set()))
            self.assertRegex(m["quando"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual([m["erro"] for m in dados["mensagens"] if m["de"] == "tarefa"], [False, False])
        self.assertEqual([m["texto"] for m in dados["esperando"]], ["esta espera", "e esta também"])
        self.assertEqual(set(dados["esperando"][0]), {"texto", "quando"})
        self.assertEqual(self.conversa(2, "--fila", "1"), dados)

    def test_conversa_de_turno_sem_resultado_de_turno_antigo_e_de_resposta_longa(self):
        self.roteiro("fila-2", sem_resultado=True)
        self.abre(2)
        self.roteiro("fila-2", texto="x" * 70000)  # o resultado não cabe no fim da saída que é lido primeiro
        self.gerente("responde", "2", "siga")
        self.espera_turnos()
        self.gerente()
        dados = self.estado()
        for turno in dados["tarefas"]["2"]["turnos"]:
            del turno["de"]  # gravado antes de o campo existir
        self.grava_estado(dados)
        mensagens = self.conversa(2)["mensagens"]
        self.assertEqual([(m["de"], m["turno"]) for m in mensagens],
                         [("programa", 1), ("tarefa", 1), ("dev", 2), ("tarefa", 2)])
        self.assertEqual((mensagens[1]["texto"], mensagens[1]["erro"]), (None, True))
        self.assertEqual((len(mensagens[3]["texto"]), mensagens[3]["erro"]), (70000, False))

    def test_conversa_de_tarefa_que_o_programa_nao_abriu_ou_sem_o_json_e_recusada(self):
        self.assertIn("#2 não foi aberta pelo programa", self.gerente("conversa", "2", "--json", codigo=1))
        self.assertFalse((self.raiz / ".git" / "gateflow").exists())
        self.abre(2)
        self.assertIn("#3 não foi aberta pelo programa", self.gerente("conversa", "3", "--json", codigo=1))
        self.assertIn("#2 não foi aberta pelo programa",
                      self.gerente("conversa", "2", "--json", "--fila", "7", codigo=1))
        self.gerente("conversa", "2", codigo=2)

    def test_sem_pr_aberta_a_mensagem_retira_a_liberacao_que_o_abrir_deu(self):
        self.roteiro("fila-2", estado="🔵 Coding", parada="pode abrir")
        self.abre(2)
        self.marca(2)
        self.roteiro("fila-2", estado="🔵 Coding", parada="o push falhou")
        self.gerente("abrir", "2")
        self.espera_turnos()
        self.assertIsNotNone(self.chamadas("fila-2")[1]["envio"])
        self.mensagem(2, "mude o texto do botão")
        self.espera_turnos()
        chamada = self.chamadas("fila-2")[2]
        self.assertIsNone(chamada["envio"])
        self.assertIn("Bash(git push:*)", chamada["args"][chamada["args"].index("--disallowedTools") + 1:])
        self.assertNotIn("envio", self.estado()["tarefas"]["2"])
