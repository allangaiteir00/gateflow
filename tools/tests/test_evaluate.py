"""Roda tools/evaluate.py sobre transcrições inventadas, numa pasta de usuário temporária.

  python -m unittest discover -s tools/tests -v
"""

import json
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

EVALUATE = Path(__file__).resolve().parents[1] / "evaluate.py"
LOJA, BLOG = "/exemplo/loja", "/exemplo/blog"
BRANCH = "feat/busca"
OPUS, HAIKU = "claude-opus-5-5", "claude-haiku-5-5"


def hora(minuto):
    return f"2026-03-10T12:{minuto:02d}:00.000Z"


def pedido(ident, minuto, cwd=LOJA, branch=BRANCH, modelo=OPUS, entrada=0, saida=0, escrito=0, lido=0, uma_hora=0):
    """Uma resposta do modelo, com o consumo dela."""
    return {"type": "assistant", "uuid": ident, "timestamp": hora(minuto), "cwd": cwd, "gitBranch": branch,
            "message": {"id": ident, "model": modelo, "usage": {
                "input_tokens": entrada, "output_tokens": saida, "cache_creation_input_tokens": escrito,
                "cache_read_input_tokens": lido, "cache_creation": {"ephemeral_1h_input_tokens": uma_hora}}}}


def carga(ident, minuto, versao, cwd=LOJA, branch=BRANCH, comando=False, skill="evaluate", **extra):
    """O texto que o plugin carrega na conversa, por skill ou pelo comando start."""
    pasta = f"C:\\Users\\pessoa\\.claude\\plugins\\cache\\mercado\\gateflow\\{versao}"
    texto = (f"Argumento: `1`\n\nPasta do plugin: `{pasta}`." if comando
             else f"Base directory for this skill: {pasta}\\skills\\{skill}\n\ntexto")
    return {"type": "user", "uuid": ident, "timestamp": hora(minuto), "cwd": cwd, "gitBranch": branch,
            "isMeta": True, "message": {"content": [{"type": "text", "text": texto}]}, **extra}


class Avaliacao(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.casa = Path(temporaria.name).resolve()
        self.fora_de_repositorio = self.casa / "solta"
        self.fora_de_repositorio.mkdir()

    def conversa(self, sessao, *eventos, subagente=()):
        destino = self.casa / ".claude/projects/exemplo" / f"{sessao}.jsonl"
        arquivos = [(destino, eventos)]
        if subagente:
            arquivos.append((destino.with_suffix("") / "subagents/agente.jsonl", subagente))
        for arquivo, linhas in arquivos:
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            # sem espaços, como o Claude Code grava
            arquivo.write_text("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in linhas), encoding="utf-8")

    def roda(self, *args, onde=None):
        ambiente = {**os.environ, "HOME": str(self.casa), "USERPROFILE": str(self.casa),
                    "GIT_CEILING_DIRECTORIES": str(self.casa.parent)}
        return subprocess.run([sys.executable, str(EVALUATE), *args], cwd=onde or self.fora_de_repositorio,
                              env=ambiente, capture_output=True, text=True, encoding="utf-8")

    def avalia(self, *args, onde=None):
        """Roda com --salva e devolve o último registro gravado."""
        r = self.roda(*args, "--salva", onde=onde)
        self.assertEqual(r.returncode, 0, r.stderr)
        return self.registros()[-1]

    def avalia_loja(self, *extra):
        return self.avalia("--branch", BRANCH, "--projeto", "loja", *extra)

    def registros(self):
        arquivo = self.casa / ".gateflow/evaluations.jsonl"
        return [json.loads(x) for x in arquivo.read_text(encoding="utf-8").splitlines()]

    def repositorio(self, nome):
        pasta = self.casa / nome
        pasta.mkdir()
        identidade = ["-c", "user.name=teste", "-c", "user.email=teste@example.invalid", "-c", "commit.gpgsign=false"]
        for args in (["init", "-q"], [*identidade, "commit", "-q", "--allow-empty", "-m", "inicio"]):
            subprocess.run(["git", "-C", str(pasta), *args], check=True, capture_output=True)
        return pasta


class FiltroDeProjeto(Avaliacao):
    def setUp(self):
        super().setUp()
        self.conversa("aaaa1111", carga("c1", 0, "0.7.0"), pedido("m1", 1, saida=100))
        self.conversa("bbbb2222", carga("c2", 0, "0.8.0", cwd=BLOG), pedido("m2", 1, cwd=BLOG, saida=7000))

    def test_mesma_branch_em_dois_projetos_com_duas_versoes(self):
        loja = self.avalia_loja()
        self.assertEqual((loja["projetos"], loja["versoes_plugin"], loja["total"]["saida"]), ([LOJA], ["0.7.0"], 100))
        blog = self.avalia("--branch", BRANCH, "--projeto", "blog")
        self.assertEqual((blog["projetos"], blog["versoes_plugin"], blog["total"]["saida"]), ([BLOG], ["0.8.0"], 7000))
        self.assertEqual(len(self.registros()), 2)

    def test_trecho_que_casa_com_dois_projetos_para_e_lista(self):
        r = self.roda("--branch", BRANCH, "--projeto", "exemplo", "--salva")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn(LOJA, r.stderr)
        self.assertIn(BLOG, r.stderr)
        self.assertFalse((self.casa / ".gateflow").exists())

    def test_trecho_sem_a_branch_avisa(self):
        r = self.roda("--branch", BRANCH, "--projeto", "nada")
        self.assertIn("nenhuma pasta com a branch", r.stderr)

    def test_sem_projeto_vale_o_repositorio_atual_com_worktrees_e_subpastas(self):
        app = self.repositorio("app")
        outra = self.casa / "app-extra"
        subprocess.run(["git", "-C", str(app), "worktree", "add", "-q", str(outra)], check=True, capture_output=True)
        pastas = (str(app), str(app / "src"), str(app / ".claude/worktrees/tarefa"), str(outra), LOJA,
                  str(self.casa / "app-site"))
        for i, cwd in enumerate(pastas):
            self.conversa(f"cccc000{i}", pedido(f"w{i}", 1, cwd=cwd, saida=10 ** i))
        registro = self.avalia("--branch", BRANCH, onde=app / ".")
        self.assertEqual(registro["total"]["saida"], 1111)
        self.assertEqual(registro["projetos"], [app.as_posix()])
        # o mesmo projeto, informado pela pasta, cai no mesmo registro
        self.avalia("--branch", BRANCH, "--projeto", str(app))
        self.assertEqual(len(self.registros()), 1)

    def test_dentro_de_um_submodulo_vale_a_pasta_do_codigo(self):
        biblioteca, app = self.repositorio("biblioteca"), self.repositorio("app")
        subprocess.run(["git", "-C", str(app), "-c", "protocol.file.allow=always", "submodule", "add", "-q",
                        str(biblioteca), "lib"], check=True, capture_output=True)
        self.conversa("aaaa9999", pedido("s1", 1, cwd=str(app / "lib"), saida=9))
        registro = self.avalia("--branch", BRANCH, onde=app / "lib")
        self.assertEqual((registro["projetos"], registro["total"]["saida"]), ([(app / "lib").as_posix()], 9))

    def test_projeto_sem_conversa_nao_conta_o_dos_outros(self):
        r = self.roda("--branch", BRANCH, onde=self.repositorio("vazio"))
        self.assertIn("nenhuma conversa encontrada no projeto", r.stderr)

    def test_caixa_e_barras_do_windows_nao_separam_o_projeto(self):
        self.conversa("dddd1111", pedido("j1", 1, cwd="C:\\Obra\\Painel", saida=1))
        self.conversa("dddd2222", pedido("j2", 1, cwd="c:\\obra\\painel\\src", saida=2))
        self.assertEqual(self.avalia("--branch", BRANCH, "--projeto", "painel")["total"]["saida"], 3)

    def test_base_de_outro_projeto_fica_de_fora_e_pasta_sem_git_acompanha(self):
        self.conversa("eeee1111", pedido("b1", 1, saida=1), pedido("b2", 2, branch="develop", saida=2),
                      pedido("b3", 3, cwd=BLOG, branch="main", saida=4),
                      pedido("b4", 4, cwd="/exemplo/notas", branch="HEAD", saida=8),
                      pedido("b5", 5, cwd=BLOG, branch="feat/outra", saida=16))
        self.assertEqual(self.avalia_loja()["total"]["saida"], 100 + 1 + 2 + 8)

    def worktree(self, repositorio, nome):
        pasta = self.casa / nome
        subprocess.run(["git", "-C", str(repositorio), "worktree", "add", "-q", str(pasta)],
                       check=True, capture_output=True)
        return pasta

    def test_head_destacado_em_outro_repositorio_fica_de_fora(self):
        app, outro = self.repositorio("app"), self.repositorio("outro")
        self.conversa("abab1111", pedido("h1", 1, cwd=str(app), saida=1),
                      pedido("h2", 2, cwd=str(outro), branch="HEAD", saida=1000))
        self.assertEqual(self.avalia("--branch", BRANCH, onde=app)["total"]["saida"], 1)

    def test_trecho_junta_pasta_principal_e_worktree_e_ignora_pasta_sem_git(self):
        app = self.repositorio("painel")
        outra = self.worktree(app, "painel-tarefa")
        solta = self.casa / "painel-notas"
        solta.mkdir()
        self.conversa("abab2222", pedido("t1", 1, cwd=str(app), saida=1), pedido("t2", 2, cwd=str(outra), saida=2),
                      pedido("t3", 3, cwd=str(solta), saida=4))
        registro = self.avalia("--branch", BRANCH, "--projeto", "painel")
        self.assertEqual((registro["projetos"], registro["total"]["saida"]), ([app.as_posix()], 7))

    def test_nome_igual_a_subpasta_daqui_e_trecho(self):
        atual = self.repositorio("atual")
        (atual / "loja").mkdir()
        self.assertEqual(self.avalia("--branch", BRANCH, "--projeto", "loja", onde=atual)["projetos"], [LOJA])

    def test_fora_de_um_repositorio_pede_o_projeto(self):
        r = self.roda("--branch", BRANCH)
        self.assertIn("fora de um repositório", r.stderr)

    def test_pasta_sem_git_com_branch_que_sobrou_acompanha_a_conversa(self):
        sobra = str(self.fora_de_repositorio)
        self.conversa("eeee2222", pedido("p1", 1, saida=1), pedido("p2", 2, cwd=sobra, saida=2),
                      pedido("p3", 3, cwd=sobra, branch="main", saida=4),
                      pedido("p4", 4, cwd=sobra, branch="feat/outra", saida=8))
        # outra branch vista ali não conta nem é outra entrega; sozinha, a pasta não põe a conversa no projeto
        self.conversa("eeee3333", pedido("p5", 1, cwd=sobra, saida=500))
        self.assertEqual(self.avalia_loja()["total"]["saida"], 100 + 1 + 2 + 4)

    def test_relatorio_avisa_a_branch_vista_em_outro_projeto(self):
        r = self.roda("--branch", BRANCH, "--projeto", "loja")
        self.assertIn(f"sem contar: {BLOG}", r.stdout)
        vazio = self.roda("--branch", BRANCH, onde=self.repositorio("vazio"))
        self.assertIn(LOJA, vazio.stderr)

    def test_outra_entrega_do_mesmo_projeto_tira_a_base(self):
        self.conversa("ffff1111", pedido("o1", 1, saida=1), pedido("o2", 2, branch="develop", saida=2),
                      pedido("o3", 3, branch="feat/outra", saida=4))
        self.assertEqual(self.avalia_loja()["total"]["saida"], 101)


class PrecoDoHaiku(Avaliacao):
    def custo(self, *pedidos):
        self.conversa("aaaa1111", *pedidos)
        return self.avalia_loja()["total"]["usd"]

    def test_ate_cem_mil_paga_a_faixa_menor(self):
        usd = self.custo(pedido("m1", 1, modelo=HAIKU, entrada=100_000, saida=1_000_000))
        self.assertAlmostEqual(usd, 0.1 * 0.1 + 0.5)

    def test_acima_de_cem_mil_o_pedido_inteiro_paga_a_faixa_maior(self):
        usd = self.custo(pedido("m1", 1, modelo=HAIKU, entrada=100_001, saida=1_000_000))
        self.assertAlmostEqual(usd, 100_001 * 0.5 / 1e6 + 2.5, places=5)

    def test_cache_escrito_e_lido_contam_no_tamanho_do_pedido(self):
        usd = self.custo(pedido("m1", 1, modelo=HAIKU, entrada=1_000, saida=1_000, escrito=50_000, lido=60_000,
                                uma_hora=20_000))
        self.assertAlmostEqual(usd, (1_000 * 0.5 + 1_000 * 2.5 + 30_000 * 0.625 + 20_000 * 1 + 60_000 * 0.05) / 1e6)

    def test_a_faixa_e_por_pedido_e_nao_pela_soma(self):
        usd = self.custo(*(pedido(f"m{i}", i, modelo=HAIKU, entrada=60_000) for i in (1, 2)))
        self.assertAlmostEqual(usd, 120_000 * 0.1 / 1e6)

    def test_pedido_de_subagente_tambem_paga_a_faixa(self):
        grande = pedido("s1", 2, modelo=HAIKU, entrada=200_000, saida=1_000)
        self.conversa("aaaa1111", pedido("m1", 1), pedido("m2", 3), subagente=[grande])
        usd = self.avalia_loja()["total"]["usd"]
        self.assertAlmostEqual(usd, (200_000 * 0.5 + 1_000 * 2.5) / 1e6)

    def test_haiku_4_5_tem_preco_proprio_sem_faixa(self):
        usd = self.custo(pedido("m1", 1, modelo="claude-haiku-4-5-20251001", entrada=200_000, saida=1_000))
        self.assertAlmostEqual(usd, (200_000 * 1 + 1_000 * 5) / 1e6)

    def test_outro_modelo_nao_muda_acima_de_cem_mil(self):
        usd = self.custo(pedido("m1", 1, entrada=200_000, saida=1_000))
        self.assertAlmostEqual(usd, (200_000 * 4 + 1_000 * 20) / 1e6)


class Registro(Avaliacao):
    def test_campos_do_registro(self):
        self.conversa("aaaa1111", carga("c1", 0, "0.8.0", comando=True), pedido("m1", 1, saida=5),
                      subagente=[pedido("s1", 2, modelo=HAIKU, saida=3)])
        registro = self.avalia_loja()
        esperado = {"tipo": "branch", "alvo": BRANCH, "projetos": [LOJA], "branches": [BRANCH],
                    "versoes_plugin": ["0.8.0"], "modelos": [HAIKU, OPUS], "conversas": ["aaaa1111"]}
        self.assertEqual({k: registro[k] for k in esperado}, esperado)
        self.assertEqual(registro["total"]["saida"], 8)
        self.assertIn("avaliado_em", registro)

    def test_reavaliar_substitui_a_linha_e_mantem_o_texto(self):
        self.conversa("aaaa1111", pedido("m1", 1, saida=5))
        self.avalia_loja()
        self.conversa("bbbb2222", pedido("m2", 2, saida=7))
        self.assertEqual(self.avalia_loja()["total"]["saida"], 12)
        self.assertEqual(len(self.registros()), 1)
        texto = (self.casa / ".gateflow/evaluations.md").read_text(encoding="utf-8")
        self.assertEqual(texto.count("## Avaliação"), 2)

    def test_linha_ilegivel_e_outras_branches_ficam(self):
        historico = self.casa / ".gateflow/evaluations.jsonl"
        historico.parent.mkdir()
        historico.write_text('anotação à mão\n[1]\n{"chave": "outra"}\n', encoding="utf-8")
        self.conversa("aaaa1111", pedido("m1", 1, saida=5))
        self.roda("--branch", BRANCH, "--projeto", "loja", "--salva")
        self.roda("--branch", BRANCH, "--projeto", "loja", "--salva")
        linhas = historico.read_text(encoding="utf-8").splitlines()
        self.assertEqual(linhas[:3], ["anotação à mão", "[1]", '{"chave": "outra"}'])
        self.assertEqual(len(linhas), 4)

    def test_recorte_menor_nao_apaga_o_da_branch(self):
        self.conversa("aaaa1111", pedido("m1", 1, saida=5))
        self.conversa("bbbb2222", pedido("m2", 2, saida=7))
        self.avalia_loja()
        self.avalia_loja("--sessao", "aaaa")
        self.assertEqual([(r["total"]["saida"], r["sessao"]) for r in self.registros()], [(12, None), (5, "aaaa")])

    def test_por_sessao_leva_projeto_e_branches_da_conversa(self):
        self.conversa("aaaa1111", pedido("m1", 1, saida=5), pedido("m2", 2, cwd=LOJA + "/src", branch="main", saida=1))
        registro = self.avalia("--sessao", "aaaa")
        self.assertEqual((registro["tipo"], registro["projetos"], registro["branches"]),
                         ("sessao", [LOJA], [BRANCH, "main"]))
        self.avalia("--sessao", "aaaa1111")
        self.assertEqual(len(self.registros()), 1)

    def test_sessao_nao_lista_pasta_sem_git_como_projeto(self):
        app = self.repositorio("app")
        self.conversa("aaaa1111", pedido("m1", 1, cwd=str(app), saida=5),
                      pedido("m2", 2, cwd=str(self.fora_de_repositorio), saida=1))
        self.assertEqual(self.avalia("--sessao", "aaaa")["projetos"], [app.as_posix()])

    def test_por_dia_substitui_a_linha_do_mesmo_dia(self):
        self.conversa("aaaa1111", pedido("m1", 1, saida=5))
        for _ in range(2):
            registro = self.avalia("--dia", "2026-03-10", "--projeto", "exemplo")
        self.assertEqual((registro["tipo"], registro["alvo"]), ("dia", "2026-03-10"))
        self.assertEqual(len(self.registros()), 1)

    def test_sem_salva_nao_grava(self):
        self.conversa("aaaa1111", pedido("m1", 1, saida=5))
        r = self.roda("--branch", BRANCH, "--projeto", "loja")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("versão do plugin: desconhecida", r.stdout)
        self.assertFalse((self.casa / ".gateflow").exists())


class VersaoDoPlugin(Avaliacao):
    def versoes(self, *eventos):
        self.conversa("aaaa1111", *eventos)
        return self.avalia_loja()["versoes_plugin"]

    def test_versao_trocada_no_meio_da_conversa_aparece_as_duas(self):
        self.assertEqual(self.versoes(carga("c1", 0, "0.7.0"), pedido("m1", 1, saida=1),
                                      carga("c2", 2, "0.8.0"), pedido("m2", 3, saida=1)), ["0.7.0", "0.8.0"])

    def test_vale_a_versao_vigente_no_que_foi_contado(self):
        self.assertEqual(self.versoes(carga("c1", 0, "0.7.0"), carga("c2", 1, "0.8.0"), pedido("m1", 2, saida=1)),
                         ["0.8.0"])

    def test_carregada_na_base_vale_mesmo_fora_do_recorte(self):
        self.assertEqual(self.versoes(carga("c1", 0, "0.8.0", branch="develop"), pedido("m1", 1, saida=1),
                                      pedido("m2", 2, branch="feat/outra", saida=1)), ["0.8.0"])

    def test_pedido_anterior_a_carga_leva_a_primeira(self):
        self.assertEqual(self.versoes(pedido("m1", 0, saida=1), carga("c1", 1, "0.8.0")), ["0.8.0"])

    def test_citacao_do_caminho_nao_conta(self):
        de_outra_sessao = carga("c1", 0, "0.1.0", origin={"kind": "peer"})
        saida_de_comando = {**carga("c2", 0, "0.2.0"), "isMeta": False}
        no_meio_do_texto = carga("c3", 0, "0.3.0")
        no_meio_do_texto["message"]["content"][0]["text"] = (
            "relatório: " + no_meio_do_texto["message"]["content"][0]["text"])
        self.assertEqual(self.versoes(de_outra_sessao, saida_de_comando, no_meio_do_texto, pedido("m1", 1, saida=1)),
                         ["desconhecida"])

    def test_instalacao_sem_versao_no_caminho_e_desconhecida(self):
        sem_versao = carga("c1", 0, "0.8.0")
        sem_versao["message"]["content"][0]["text"] = (
            "Base directory for this skill: C:\\Apps\\rpm\\ab\\cd\\plugin_x\\skills\\evaluate")
        self.assertEqual(self.versoes(sem_versao, pedido("m1", 1, saida=1)), ["desconhecida"])


def usos(evento, *chamadas):
    """A mesma resposta, chamando ferramentas: pares (id, nome)."""
    evento["message"]["content"] = [{"type": "tool_use", "id": i, "name": n, "input": {}} for i, n in chamadas]
    return evento


def resultado(ident, minuto, chamada, conteudo="", branch=BRANCH):
    return {"type": "user", "uuid": ident, "timestamp": hora(minuto), "cwd": LOJA, "gitBranch": branch,
            "message": {"content": [{"type": "tool_result", "tool_use_id": chamada, "content": conteudo}]}}


def mensagem(ident, minuto, texto="siga", origem="human", **extra):
    evento = {"type": "user", "uuid": ident, "timestamp": hora(minuto), "cwd": LOJA, "gitBranch": BRANCH,
              "message": {"content": texto}, **extra}
    if origem:
        evento["origin"] = {"kind": origem}
    return evento


def compactou(ident, minuto, antes, depois, como="auto"):
    return {"type": "system", "subtype": "compact_boundary", "uuid": ident, "timestamp": hora(minuto), "cwd": LOJA,
            "gitBranch": BRANCH, "compactMetadata": {"trigger": como, "preTokens": antes, "postTokens": depois}}


class OrigemDoGasto(Avaliacao):
    """Uma tarefa de exemplo: dev, conversa principal, um subagente, uma compactação e uma pergunta."""

    REVISOR = "gateflow:multi-angle-reviewer"

    def setUp(self):
        super().setUp()
        principal = (
            mensagem("d1", 0, "/gateflow:start 1"),
            usos(pedido("m1", 1, entrada=1_000, escrito=70_000, saida=1_000), ("t1", "Bash"), ("t2", "Read")),
            resultado("r1", 2, "t1", "b" * 600),
            resultado("r2", 2, "t2", [{"type": "text", "text": "r" * 300}, {"type": "image", "source": {}}]),
            usos(pedido("m2", 3, lido=200_000, saida=2_000), ("t3", "Agent")),
            resultado("r3", 6, "t3", "a" * 50),
            compactou("k1", 7, 190_000, 30_000),
            pedido("m3", 8, escrito=40_000, saida=500),
            # 10 minutos até o dev responder
            mensagem("d2", 18),
            usos(pedido("m4", 19, lido=40_000, saida=100), ("t4", "AskUserQuestion")),
            # 7 minutos com a pergunta aberta
            resultado("r4", 26, "t4", "sim"),
            pedido("m5", 27, lido=41_000, saida=100),
        )
        revisor = (usos(pedido("s1", 4, entrada=10_000, saida=3_000), ("t5", "Grep")),
                   resultado("r5", 5, "t5", "g" * 40))
        self.conversa("aaaa1111", *principal, subagente=revisor)
        self.meta = self.casa / ".claude/projects/exemplo/aaaa1111/subagents/agente.meta.json"
        self.meta.write_text(json.dumps({"agentType": self.REVISOR}), encoding="utf-8")

    def so_principal(self, *eventos):
        """Troca a conversa de exemplo por outra, sem o subagente."""
        self.meta.with_name("agente.jsonl").unlink()
        self.conversa("aaaa1111", *eventos)

    def test_custo_por_agente(self):
        registro = self.avalia_loja()
        agentes = registro["por_agente"]
        principal, revisor = agentes["principal"], agentes[self.REVISOR]
        self.assertEqual((principal["execucoes"], principal["saida"], principal["cache_lido"]), (1, 3_700, 281_000))
        self.assertEqual((revisor["execucoes"], revisor["entrada"], revisor["saida"]), (1, 10_000, 3_000))
        self.assertAlmostEqual(revisor["usd"], (10_000 * 4 + 3_000 * 20) / 1e6)
        self.assertAlmostEqual(principal["usd"] + revisor["usd"], registro["total"]["usd"], places=5)

    def test_custo_por_tipo_de_token(self):
        usd = self.avalia_loja()["usd_por_tipo"]
        self.assertAlmostEqual(usd["entrada"], 11_000 * 4 / 1e6)
        self.assertAlmostEqual(usd["saida"], 6_700 * 20 / 1e6)
        self.assertAlmostEqual(usd["cache_escrito"], 110_000 * 5 / 1e6)
        self.assertAlmostEqual(usd["cache_lido"], 281_000 * 0.2 / 1e6)

    def test_agente_sem_meta_usa_o_do_evento_ou_fica_desconhecido(self):
        self.meta.unlink()
        self.assertIn("desconhecido", self.avalia_loja()["por_agente"])
        arquivo = self.meta.with_name("agente.jsonl")
        arquivo.write_text(arquivo.read_text(encoding="utf-8").replace(
            '"type":"assistant"', '"type":"assistant","attributionAgent":"web-fetch"'), encoding="utf-8")
        self.assertIn("web-fetch", self.avalia_loja()["por_agente"])

    def test_contexto_inicial_maximo_e_compactacoes(self):
        conversa = self.avalia_loja()["por_conversa"]["aaaa1111"]
        self.assertEqual((conversa["contexto_inicial"], conversa["contexto_maximo"]), (71_000, 200_000))
        self.assertEqual(conversa["compactacoes"], [{"automatica": True, "antes": 190_000, "depois": 30_000}])

    def test_contexto_do_subagente_nao_entra_no_da_conversa(self):
        self.conversa("aaaa1111", pedido("m1", 1, escrito=5_000, saida=1),
                      subagente=[pedido("s1", 2, entrada=900_000, saida=1)])
        self.assertEqual(self.avalia_loja()["por_conversa"]["aaaa1111"]["contexto_maximo"], 5_000)

    def test_compactacao_do_subagente_nao_entra_na_da_conversa(self):
        self.conversa("aaaa1111", pedido("m1", 1, saida=1),
                      subagente=[pedido("s1", 2, saida=1), compactou("k9", 3, 150_000, 20_000)])
        self.assertEqual(self.avalia_loja()["por_conversa"]["aaaa1111"]["compactacoes"], [])

    def test_contexto_inicial_vale_mesmo_fora_do_recorte(self):
        self.conversa("bbbb2222", pedido("n1", 30, branch="develop", escrito=9_000),
                      pedido("n2", 31, branch="feat/outra", saida=1), pedido("n3", 32, escrito=15_000, saida=1))
        conversa = self.avalia_loja()["por_conversa"]["bbbb2222"]
        self.assertEqual((conversa["contexto_inicial"], conversa["contexto_maximo"]), (9_000, 15_000))

    def test_saida_de_ferramenta_por_nome(self):
        saidas = self.avalia_loja()["saida_ferramentas"]
        self.assertEqual((saidas["caracteres"], saidas["imagens"]), (993, 1))
        self.assertEqual([(x["ferramenta"], x["caracteres"]) for x in saidas["maiores"]],
                         [("Bash", 600), ("Read", 300), ("Agent", 50), ("Grep", 40), ("AskUserQuestion", 3)])

    def test_so_as_cinco_maiores_e_resultado_repetido_conta_uma_vez(self):
        chamadas = [(f"x{i}", f"Ferramenta{i}") for i in range(1, 8)]
        respostas = [resultado(f"v{i}", 2, f"x{i}", "z" * i * 10) for i in range(1, 8)]
        copia = {**respostas[-1], "uuid": "copia"}
        self.so_principal(usos(pedido("m1", 1, saida=1), *chamadas), *respostas, copia)
        r = self.roda("--branch", BRANCH, "--projeto", "loja", "--salva")
        saidas = self.registros()[-1]["saida_ferramentas"]
        self.assertEqual(saidas["caracteres"], 280)
        self.assertEqual([x["caracteres"] for x in saidas["maiores"]], [70, 60, 50, 40, 30])
        self.assertIn("| demais (2) | 2 | 30 | 11% | 0 |", r.stdout)

    def test_tempo_corrido_ativo_e_espera_pelo_dev(self):
        registro = self.avalia_loja()
        self.assertEqual(registro["corrido_min"], 27)
        # ativo como antes: só os intervalos de menos de 5 minutos da conversa principal
        self.assertEqual(registro["total"]["ativo_min"], 10)
        self.assertEqual(registro["total"]["espera_dev_min"], 17)
        self.assertEqual(registro["por_conversa"]["aaaa1111"]["espera_dev_min"], 17)

    def test_skill_isolada_conta_no_tempo_ativo_e_nos_agentes(self):
        # a conversa principal fica parada enquanto a skill com context: fork trabalha
        volta = resultado("r1", 21, "t1", "relatório")
        volta["toolUseResult"] = {"status": "forked", "agentId": "abc"}
        self.so_principal(usos(pedido("m1", 1, saida=1), ("t1", "Skill")), volta, pedido("m2", 22, saida=1))
        chamada = usos(pedido("s2", 8, saida=1), ("t2", "Agent"))
        chamada["message"]["content"][0]["input"] = {"subagent_type": self.REVISOR}
        isolada = [pedido("s1", 4, saida=1), chamada, *(pedido(f"s{m}", m, saida=1) for m in (12, 16, 20))]
        arquivo = self.meta.with_name("agent-abc.jsonl")
        arquivo.write_text("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in isolada), encoding="utf-8")
        r = self.roda("--branch", BRANCH, "--projeto", "loja", "--salva")
        self.assertEqual(self.registros()[-1]["total"]["ativo_min"], 21, r.stdout + r.stderr)
        self.assertIn(f"agentes: {{'{self.REVISOR}': 1}}", r.stdout)

    def test_aviso_automatico_e_recado_de_outra_sessao_nao_sao_o_dev(self):
        self.so_principal(pedido("m1", 1, saida=1),
                          mensagem("a1", 11, "<task-notification>\nfim", origem="task-notification"),
                          pedido("m2", 12, saida=1),
                          mensagem("a2", 22, "<system-reminder>x</system-reminder>\n<side-sessions-event>", origem=None),
                          pedido("m3", 23, saida=1), mensagem("a3", 33, "recado", origem="peer", isMeta=True),
                          pedido("m4", 34, saida=1), mensagem("a4", 44, "resumo", origem=None, isCompactSummary=True),
                          pedido("m5", 45, saida=1))
        self.assertEqual(self.avalia_loja()["total"]["espera_dev_min"], 0)

    def test_mensagem_sem_origem_e_interrupcao(self):
        # a interrupção encerra o trabalho: o tempo da ferramenta interrompida não é espera
        self.so_principal(usos(pedido("m1", 1, saida=1), ("t1", "Bash")),
                          mensagem("i1", 20, "[Request interrupted by user]", origem=None),
                          mensagem("d1", 29, "<system-reminder>x</system-reminder>\nde novo", origem=None),
                          pedido("m2", 30, saida=1))
        self.assertEqual(self.avalia_loja()["total"]["espera_dev_min"], 9)

    def test_intervalo_excluido_sai_do_corrido_e_da_espera(self):
        exclusoes = self.casa / ".gateflow/exclusoes.json"
        exclusoes.parent.mkdir()
        exclusoes.write_text(json.dumps({"intervalos": [{"inicio": hora(10), "fim": hora(14)}]}), encoding="utf-8")
        registro = self.avalia_loja()
        self.assertEqual((registro["corrido_min"], registro["total"]["espera_dev_min"]), (23, 13))

    def test_exclusoes_sobrepostas_sao_descontadas_uma_vez(self):
        exclusoes = self.casa / ".gateflow/exclusoes.json"
        exclusoes.parent.mkdir()
        intervalos = [{"inicio": hora(i), "fim": hora(f)} for i, f in ((10, 13), (11, 14), (10, 13))]
        exclusoes.write_text(json.dumps({"intervalos": intervalos}), encoding="utf-8")
        registro = self.avalia_loja()
        self.assertEqual((registro["corrido_min"], registro["total"]["espera_dev_min"]), (23, 13))

    def test_imagem_sem_origem_e_resposta_do_dev(self):
        colada = mensagem("d1", 21, [{"type": "image", "source": {}}], origem=None)
        self.so_principal(pedido("m1", 1, saida=1), colada, pedido("m2", 22, saida=1))
        self.assertEqual(self.avalia_loja()["total"]["espera_dev_min"], 20)

    def test_espera_fica_no_estado_em_que_comecou(self):
        planejando = usos(pedido("m1", 1, saida=1), ("t1", "mcp__app__set_session_title"))
        planejando["message"]["content"][0]["input"] = {"title": "⚪ Planning · #1 · busca"}
        codando = usos(pedido("m2", 12, saida=1), ("t2", "mcp__app__set_session_title"))
        codando["message"]["content"][0]["input"] = {"title": "🔵 Coding · #1 · busca"}
        self.so_principal(planejando, mensagem("d1", 11), codando, pedido("m3", 13, saida=1))
        estados = self.avalia_loja()["por_estado"]
        self.assertEqual((estados["⚪ Planning"]["espera_dev_min"], estados["🔵 Coding"]["espera_dev_min"]), (10, 0))

    def test_relatorio_mostra_todos_os_itens(self):
        r = self.roda("--branch", BRANCH, "--projeto", "loja")
        self.assertEqual(r.returncode, 0, r.stderr)
        for trecho in ("### Custo por agente", f"| {self.REVISOR} | 1 |", "### Custo por tipo de token",
                       "### Contexto (conversa principal)", "| 71k | 200k | 1: 190k → 30k (auto) |",
                       "### Maiores saídas de ferramenta", "| Bash | 1 | 600 | 60% | 0 |", "### Tempo (min)",
                       "| **Total** | 27 | 10 | 17 |", "### Tempo por estado do título (min)"):
            self.assertIn(trecho, r.stdout)


def decidido(ident, minuto, chamada, conteudo, decisao, origem):
    """Resultado com erro e a decisão que o Claude Code grava no evento dele."""
    evento = resultado(ident, minuto, chamada, conteudo)
    evento["message"]["content"][0]["is_error"] = True
    evento["permissionDecision"] = {"decision": decisao, "source": origem}
    return evento


def barrado(ident, minuto, chamada):
    """Bloqueio por um hook PreToolUse."""
    return decidido(ident, minuto, chamada, "PreToolUse:Bash hook error: não", "reject", "hook")


class BloqueioDeHook(Avaliacao):
    def barrados(self, *eventos, subagente=()):
        self.conversa("aaaa1111", pedido("m1", 1, saida=1), *eventos, subagente=subagente)
        r = self.roda("--branch", BRANCH, "--projeto", "loja", "--salva")
        self.assertEqual(r.returncode, 0, r.stderr)
        total = self.registros()[-1]["barrados"]
        self.assertIn(f"comandos barrados por hook: {total}", r.stdout)
        return total

    def test_comando_que_falha_e_cita_hook_nao_conta(self):
        falhou = decidido("r1", 2, "t1", "Exit code 1\nok     Lint e hooks: biome.json", "accept", "config")
        self.assertEqual(self.barrados(falhou), 0)

    def test_recusa_de_outra_origem_nao_conta(self):
        recusado = decidido("r1", 2, "t1", "Permission denied: git push --no-verify pula o hook", "reject", "config")
        self.assertEqual(self.barrados(recusado), 0)

    def test_liberado_por_hook_que_depois_falha_nao_conta(self):
        falhou = decidido("r1", 2, "t1", "Exit code 1\nhook", "accept", "hook")
        self.assertEqual(self.barrados(falhou), 0)

    def test_bloqueio_conta_na_conversa_e_no_subagente(self):
        self.assertEqual(self.barrados(barrado("r1", 2, "t1"), subagente=[barrado("s1", 3, "t2")]), 2)

    def test_resultado_repetido_conta_uma_vez(self):
        bloqueio = barrado("r1", 2, "t1")
        self.assertEqual(self.barrados(bloqueio, {**bloqueio, "uuid": "copia"}), 1)


class BranchDoWorktree(Avaliacao):
    PASTA = LOJA + "/.claude/worktrees/ideia-1"

    def planejou(self, branch, cwd=PASTA, extra=()):
        self.conversa("aaaa1111", pedido("p1", 1, cwd=cwd, branch=branch, saida=1), pedido("p2", 2, saida=2), *extra)
        return self.avalia_loja()["total"]["saida"]

    def test_planejamento_na_branch_do_worktree_conta(self):
        self.assertEqual(self.planejou("claude/ideia-1"), 3)

    def test_forma_do_worktree_da_linha_de_comando(self):
        self.assertEqual(self.planejou("worktree-ideia-1"), 3)

    def test_sobra_da_branch_provisoria_em_pasta_sem_git_tambem_conta(self):
        sobra = pedido("p3", 3, cwd=str(self.fora_de_repositorio), branch="claude/ideia-1", saida=4)
        self.assertEqual(self.planejou("claude/ideia-1", extra=[sobra]), 7)

    def test_fora_do_worktree_dela_e_outra_entrega(self):
        self.assertEqual(self.planejou("claude/ideia-1", cwd=LOJA), 2)

    def test_branch_de_entrega_dentro_do_worktree_continua_outra_entrega(self):
        self.assertEqual(self.planejou("feat/outra"), 2)

    def test_conversa_com_outra_entrega_nao_leva_a_provisoria(self):
        outra = pedido("p3", 3, branch="feat/outra", saida=4)
        self.assertEqual(self.planejou("claude/ideia-1", extra=[outra]), 2)

    def test_avaliar_a_propria_branch_do_worktree(self):
        self.planejou("claude/ideia-1")
        registro = self.avalia("--branch", "claude/ideia-1", "--projeto", "loja")
        self.assertEqual(registro["total"]["saida"], 1)


class DoisProjetos(Avaliacao):
    def setUp(self):
        super().setUp()
        self.conversa("aaaa1111", pedido("m1", 1, saida=100))
        self.conversa("bbbb2222", pedido("m2", 2, cwd=BLOG, saida=7000))

    def test_projeto_repetido_soma_e_a_ordem_nao_cria_outro_registro(self):
        junto = self.avalia("--branch", BRANCH, "--projeto", "loja", "--projeto", "blog")
        self.assertEqual((junto["projetos"], junto["total"]["saida"]), ([LOJA, BLOG], 7100))
        self.assertEqual(sorted(junto["conversas"]), ["aaaa1111", "bbbb2222"])
        r = self.roda("--branch", BRANCH, "--projeto", "blog", "--projeto", "loja", "--salva")
        self.assertNotIn("sem contar", r.stdout)
        self.assertEqual(len(self.registros()), 1)
        self.avalia_loja()
        self.assertEqual(len(self.registros()), 2)

    def test_repositorio_atual_mais_pasta_removida(self):
        app = self.repositorio("app")
        self.conversa("cccc3333", pedido("a1", 3, cwd=str(app), saida=1),
                      pedido("a2", 4, cwd="/exemplo/vizinha", saida=2))
        registro = self.avalia("--branch", BRANCH, "--projeto", ".", "--projeto", "vizinha", onde=app)
        self.assertEqual((registro["total"]["saida"], registro["projetos"]), (3, [app.as_posix(), "/exemplo/vizinha"]))

    def test_o_mesmo_projeto_pedido_duas_vezes_conta_uma(self):
        registro = self.avalia("--branch", BRANCH, "--projeto", "loja", "--projeto", "loja")
        self.assertEqual((registro["projetos"], registro["total"]["saida"]), ([LOJA], 100))
        self.avalia_loja()
        self.assertEqual(len(self.registros()), 1)

    def test_por_dia_o_mesmo_projeto_repetido_nao_cria_outro_registro(self):
        for extra in ((), ("--projeto", "exemplo")):
            self.avalia("--dia", "2026-03-10", "--projeto", "exemplo", *extra)
        self.assertEqual(len(self.registros()), 1)

    def test_por_dia_aceita_dois_projetos(self):
        self.conversa("aaaa1111", pedido("m1", 1, saida=100))
        registro = self.avalia("--dia", "2026-03-10", "--projeto", "exemplo", "--projeto", "outro")
        self.assertEqual(registro["total"]["saida"], 7100)


class Bifurcacao(Avaliacao):
    def test_historico_copiado_conta_uma_vez_e_fica_com_a_original(self):
        historico = (usos(pedido("m1", 1, saida=100), ("t1", "Bash")), resultado("r1", 2, "t1", "x" * 10),
                     mensagem("d1", 12), pedido("m2", 13, saida=1))
        marca = {"type": "derived-from", "sessions": [{"via": "fork"}]}
        # o nome da bifurcação vem antes no alfabeto, de propósito
        self.conversa("aaaa-copia", marca, *historico, pedido("m3", 15, saida=7))
        self.conversa("bbbb-original", *historico)
        registro = self.avalia_loja()
        self.assertEqual(registro["total"]["saida"], 108)
        self.assertEqual(registro["saida_ferramentas"]["caracteres"], 10)
        self.assertEqual((registro["total"]["espera_dev_min"], registro["total"]["ativo_min"]), (10, 2))
        conversas = registro["por_conversa"]
        self.assertEqual((conversas["bbbb-original"]["espera_dev_min"], conversas["aaaa-copia"]["corrido_min"]), (10, 0))

    def test_bifurcacao_de_bifurcacao_fica_cada_uma_com_o_seu(self):
        marca = {"type": "derived-from", "sessions": [{"via": "fork"}]}
        origem, filha = pedido("m1", 1, saida=100), pedido("m2", 2, saida=20)
        self.conversa("cccc", origem)
        self.conversa("bbbb", marca, origem, filha)
        self.conversa("aaaa", marca, origem, filha, pedido("m3", 3, saida=3))
        registro = self.avalia_loja()
        self.assertEqual((registro["total"]["saida"], registro["conversas"]), (123, ["aaaa", "bbbb", "cccc"]))

    def test_horario_que_nao_e_texto_e_ignorado(self):
        self.conversa("aaaa1111", {"type": "x", "timestamp": 1700000000}, pedido("m1", 1, saida=1))
        self.conversa("bbbb2222", pedido("m2", 2, saida=2))
        self.assertEqual(self.avalia_loja()["total"]["saida"], 3)

    def test_resposta_sem_id_conta_uma_vez_em_cada_conversa(self):
        for sessao in ("aaaa1111", "bbbb2222"):
            sem_id = pedido(sessao, 1, saida=5)
            del sem_id["message"]["id"]
            self.conversa(sessao, sem_id)
        self.assertEqual(self.avalia_loja()["total"]["saida"], 10)

    def test_avaliar_so_a_bifurcacao_conta_o_que_ela_tem(self):
        self.conversa("aaaa-copia", pedido("m1", 1, saida=100), pedido("m3", 15, saida=7))
        self.conversa("bbbb-original", pedido("m1", 1, saida=100))
        self.assertEqual(self.avalia("--sessao", "aaaa")["total"]["saida"], 107)


class PrecoPorModelo(Avaliacao):
    # US$ por milhão: entrada, saída, escrito em 5 min, escrito em 1 h, lido
    TABELA = {
        "claude-opus-5-5": (4, 20, 5, 8, 0.2), "claude-opus-5": (5, 25, 6.25, 10, 0.5),
        "claude-opus-4-8": (5, 25, 6.25, 10, 0.5), "claude-opus-4-5-20251101": (5, 25, 6.25, 10, 0.5),
        "claude-opus-4-1-20250805": (15, 75, 18.75, 30, 1.5), "claude-opus-4-20250514": (15, 75, 18.75, 30, 1.5),
        "claude-sonnet-5-5": (2, 10, 2.5, 4, 0.1), "claude-sonnet-5": (2, 10, 2.5, 4, 0.2),
        "claude-sonnet-4-6": (3, 15, 3.75, 6, 0.3), "claude-sonnet-4-20250514": (3, 15, 3.75, 6, 0.3),
        "claude-sonnet-4-5-20250929": (3, 15, 3.75, 6, 0.3), "claude-opus-4-7": (5, 25, 6.25, 10, 0.5),
        "claude-fable-5-2": (8, 40, 10, 16, 0.2), "claude-fable-5-1": (10, 50, 12.5, 20, 0.25),
        "claude-fable-5": (10, 50, 12.5, 20, 1), "claude-haiku-4-5": (1, 5, 1.25, 2, 0.1),
    }

    def test_cada_modelo_paga_o_proprio_preco(self):
        for modelo, preco in self.TABELA.items():
            with self.subTest(modelo):
                self.conversa("aaaa1111", pedido("m1", 1, modelo=modelo, entrada=1_000, saida=1_000,
                                                 escrito=2_000, lido=1_000, uma_hora=1_000))
                usd = self.avalia_loja()["total"]["usd"]
                self.assertAlmostEqual(usd, sum(p * 1_000 for p in preco) / 1e6, places=6)

    def test_modelo_fora_da_tabela_e_avisado_sem_preco_chutado(self):
        for modelo in ("claude-3-5-haiku-20241022", "claude-opus-4-9", "claude-opus-4-10", "claude-opus-5-6",
                       "claude-sonnet-5-7", "claude-sonnet-4-9", "claude-fable-5-3", "claude-haiku-5-6"):
            with self.subTest(modelo):
                self.conversa("aaaa1111", pedido("m1", 1, modelo=modelo, saida=1_000))
                r = self.roda("--branch", BRANCH, "--projeto", "loja")
                self.assertIn(f"Sem preço na tabela (custo não somado): {modelo}", r.stdout)


def fala(ident, minuto, texto, branch=BRANCH, **consumo):
    """Uma resposta em texto."""
    evento = pedido(ident, minuto, branch=branch, **{"saida": 1, **consumo})
    evento["message"]["content"] = [{"type": "text", "text": texto}]
    return evento


def devolve(ident, minuto, texto, **consumo):
    """O relatório entregue pelo subagente ao chamar SubagentHandback."""
    evento = pedido(ident, minuto, **{"saida": 1, **consumo})
    evento["message"]["content"] = [{"type": "tool_use", "id": f"h-{ident}", "name": "SubagentHandback",
                                     "input": {"message": texto}}]
    return evento


def relatorio(angulo, *classes, declara=None):
    """Relatório no formato do agente, com um achado por classe."""
    primeiro = angulo.split("+")[0]
    achados = [f"ACHADO {primeiro}.{i} · {c} · app.py:{i}\n- **Resumo** problema." for i, c in enumerate(classes, 1)]
    quantos = len(classes) if declara is None else declara
    return "\n\n".join([*achados, f"REVISÃO · ângulo {angulo} · achados: {quantos} · OK"])


def chama_skill(ident, minuto, skill="code-review", **consumo):
    """O subagente chamando uma skill."""
    evento = pedido(ident, minuto, **{"saida": 1, **consumo})
    evento["message"]["content"] = [{"type": "tool_use", "id": f"s-{ident}", "name": "Skill",
                                     "input": {"skill": skill, "args": "medium --max-findings all main...HEAD"}}]
    return evento


def falhou_a_skill(ident, minuto):
    """O erro devolvido à chamada de skill feita no pedido `ident`."""
    return {"type": "user", "uuid": f"e-{ident}", "timestamp": hora(minuto), "cwd": LOJA, "gitBranch": BRANCH,
            "message": {"content": [{"type": "tool_result", "tool_use_id": f"s-{ident}", "is_error": True,
                                     "content": "Unknown skill"}]}}


def relatorio_da_skill(*classes):
    """Relatório no formato do prompt da revisão local, com um achado por classe."""
    achados = [f"ACHADO 1.{i} · {c} · app.py:{i}\nResumo e cenário de falha." for i, c in enumerate(classes, 1)]
    return "\n\n".join([*achados, f"REVISÃO · code-review · achados: {len(classes)} · OK"])


def roda_decisao(ident, minuto, comando, saida, erro=False, ferramenta="Bash"):
    """A conversa principal chamando o terminal e o que ele devolveu."""
    chamada = pedido(ident, minuto, saida=1)
    chamada["message"]["content"] = [{"type": "tool_use", "id": f"b-{ident}", "name": ferramenta,
                                      "input": {"command": comando}}]
    devolvido = {"type": "user", "uuid": f"r-{ident}", "timestamp": hora(minuto), "cwd": LOJA, "gitBranch": BRANCH,
                 "message": {"content": [{"type": "tool_result", "tool_use_id": f"b-{ident}", "content": saida,
                                          **({"is_error": True} if erro else {})}]}}
    return chamada, devolvido


class RendimentoDaRevisao(Avaliacao):
    REVISOR = "gateflow:multi-angle-reviewer"

    def revisao(self, principal, *execucoes):
        """Grava a conversa com uma execução do revisor por lista de eventos e devolve o registro."""
        self.grava(principal, *execucoes)
        return self.avalia_loja()["revisao"]

    def grava(self, principal, *execucoes, agente=REVISOR, sessao="aaaa1111"):
        self.conversa(sessao, *principal)
        pasta = self.casa / ".claude/projects/exemplo" / sessao / "subagents"
        pasta.mkdir(parents=True, exist_ok=True)
        for n, eventos in enumerate(execucoes):
            arquivo = pasta / f"agent-{n}.jsonl"
            arquivo.write_text("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in eventos), encoding="utf-8")
            arquivo.with_suffix(".meta.json").write_text(json.dumps({"agentType": agente}), encoding="utf-8")

    def contagem(self, dados):
        return tuple(dados[k] for k in ("achados", "impeditivos", "aceitos", "descartados", "sem_decisao"))

    def duas_rodadas(self):
        """Dois ângulos em paralelo e, depois das decisões, o primeiro de novo."""
        principal = [pedido("m1", 0, saida=1),
                     fala("m2", 10, "DECISÃO 1.1: aceito\nDECISÃO 1.2: descartado (não reproduz)\n"
                                    "DECISÃO 2.1: aceito"),
                     fala("m3", 30, "DECISÃO 1.1: descartado (já coberto)")]
        return principal, (
            [pedido("a1", 1, entrada=100_000), devolve("a2", 5, relatorio("1", "impeditivo", "sugestão"))],
            [pedido("b1", 2, entrada=200_000), devolve("b2", 6, relatorio("2", "sugestão", "sugestão"))],
            [pedido("c1", 20, entrada=300_000), devolve("c2", 25, relatorio("1", "impeditivo"))])

    def test_conta_por_revisor_e_por_angulo(self):
        principal, execucoes = self.duas_rodadas()
        dados = self.revisao(principal, *execucoes)[self.REVISOR]
        self.assertEqual((dados["rodadas"], dados["chamadas"], dados["sem_contagem"]), (2, 3, 0))
        self.assertEqual(self.contagem(dados), (5, 2, 2, 2, 1))
        um, dois = dados["por_angulo"]["1"], dados["por_angulo"]["2"]
        self.assertEqual((um["rodadas"], um["chamadas"], *self.contagem(um)), (2, 2, 3, 2, 1, 2, 0))
        self.assertEqual((dois["rodadas"], dois["chamadas"], *self.contagem(dois)), (1, 1, 2, 0, 1, 0, 1))

    def test_custo_por_angulo_soma_o_do_revisor(self):
        principal, execucoes = self.duas_rodadas()
        self.grava(principal, *execucoes)
        registro = self.avalia_loja()
        dados = registro["revisao"][self.REVISOR]
        self.assertAlmostEqual(dados["por_angulo"]["2"]["usd"], (200_000 * 4 + 20) / 1e6, places=5)
        self.assertAlmostEqual(dados["usd"], registro["por_agente"][self.REVISOR]["usd"], places=5)

    def test_tabela_no_relatorio(self):
        principal, execucoes = self.duas_rodadas()
        self.grava(principal, *execucoes)
        r = self.roda("--branch", BRANCH, "--projeto", "loja")
        self.assertIn("| revisor | ângulo | rodadas | chamadas | sem contagem | achados | impeditivos | aceitos | "
                      "descartados | sem decisão | US$ |", r.stdout)
        self.assertIn(f"| {self.REVISOR} | 2 | 1 | 1 | 0 | 2 | 0 | 1 | 0 | 1 | 0.80 |", r.stdout)
        self.assertIn(f"| {self.REVISOR} | total | 2 | 3 | 0 | 5 | 2 | 2 | 2 | 1 | 2.40 |", r.stdout)

    def test_relatorio_sem_fecho_ou_com_a_quantidade_errada_nao_conta(self):
        antigo = "- **Arquivo:linha** app.py:1\n- **Classificação** impeditivo\n\nREQUER MUDANÇAS"
        dados = self.revisao(
            [pedido("m1", 0, saida=1), fala("m2", 10, "DECISÃO 2.1: aceito\nDECISÃO 3.1: aceito")],
            [devolve("a1", 1, antigo)], [devolve("b1", 2, relatorio("2", "sugestão", declara=2))],
            [devolve("c1", 3, relatorio("3", "sugestão", "sugestão").replace("3.2", "3.1"))],
            [devolve("d1", 4, relatorio("4", "sugestão"))],
            # interrompido antes de entregar
            [pedido("e1", 5, saida=1)])[self.REVISOR]
        self.assertEqual((dados["chamadas"], dados["sem_contagem"]), (5, 4))
        self.assertEqual(self.contagem(dados), (1, 0, 0, 0, 1))
        self.assertEqual(self.contagem(dados["por_angulo"]["2"]), (None,) * 5)
        self.assertEqual(dados["por_angulo"]["-"]["chamadas"], 2)

    def test_sem_nenhum_relatorio_contavel_a_tabela_mostra_traco(self):
        self.grava([pedido("m1", 0, saida=1)], [pedido("a1", 1, saida=1)])
        r = self.roda("--branch", BRANCH, "--projeto", "loja")
        self.assertIn(f"| {self.REVISOR} | total | 1 | 1 | 1 | - | - | - | - | - |", r.stdout)

    def test_zero_achados_e_contagem(self):
        dados = self.revisao([pedido("m1", 0, saida=1)], [devolve("a1", 1, "nada encontrado\n" + relatorio("5"))])
        self.assertEqual((dados[self.REVISOR]["sem_contagem"], *self.contagem(dados[self.REVISOR])), (0,) * 6)

    def test_relatorio_no_texto_final_e_com_marcacao(self):
        texto = ("## **ACHADO 1.1** · **impeditivo** · `app.py:3`\nVer ACHADO 1.9 · sugestão · no meio da linha\n"
                 "- ACHADO 1.2 · Sugestão · app.py:9\n\n**REVISÃO · ângulo 1 + 3 · achados: 2 · OK**\n"
                 "Quem chamou: DECISÃO <número>: aceito")
        decisoes = "Verifiquei:\n\n1. **DECISÃO 1.1: aceito**\n- `DECISÃO 1.2: descartado` (não procede)"
        dados = self.revisao([pedido("m1", 0, saida=1), fala("m2", 5, decisoes)],
                             [fala("a1", 1, texto)])[self.REVISOR]
        self.assertEqual(self.contagem(dados), (2, 1, 1, 1, 0))
        self.assertEqual(list(dados["por_angulo"]), ["1+3"])

    def test_decisao_so_vale_da_conversa_principal_depois_do_relatorio(self):
        principal = [pedido("m1", 0, saida=1), fala("m2", 1, "DECISÃO 1.1: aceito"),
                     mensagem("d1", 6, "DECISÃO 1.1: aceito"),
                     fala("m3", 7, "Vou escrever DECISÃO 1.1: aceito depois. DECISÃO 9.9: aceito\nDECISÃO 9.9: aceito")]
        dados = self.revisao(principal, [devolve("a1", 5, relatorio("1", "sugestão")),
                                         fala("a2", 8, "DECISÃO 1.1: aceito")])[self.REVISOR]
        self.assertEqual(self.contagem(dados), (1, 0, 0, 0, 1))

    def test_decisao_revista_vale_a_ultima(self):
        principal = [pedido("m1", 0, saida=1), fala("m2", 3, "DECISÃO 1.1: aceito"),
                     fala("m3", 4, "Reli o código.\nDECISÃO 1.1: descartado (não procede)")]
        dados = self.revisao(principal, [devolve("a1", 1, relatorio("1", "sugestão"))])[self.REVISOR]
        self.assertEqual(self.contagem(dados), (1, 0, 0, 1, 0))

    def test_mesmo_relatorio_no_texto_e_na_entrega_conta_uma_vez(self):
        texto = relatorio("1", "sugestão")
        dados = self.revisao([pedido("m1", 0, saida=1)], [fala("a1", 1, texto), devolve("a2", 2, texto),
                                                          devolve("a3", 3, texto)])[self.REVISOR]
        self.assertEqual((dados["chamadas"], dados["achados"]), (1, 1))

    DECIDE = 'python "C:/plugin/tools/checks.py" decisao "1.1: aceito · falta o teste · teste escrito"'
    LINHA = "DECISÃO 1.1: aceito · falta o teste · teste escrito"

    def decidido_por(self, comando, saida, erro=False, ferramenta="Bash"):
        principal = [pedido("m1", 0, saida=1), *roda_decisao("m2", 6, comando, saida, erro, ferramenta)]
        return self.revisao(principal, [devolve("a1", 1, relatorio("1", "sugestão"))])[self.REVISOR]

    def test_decisao_gravada_pelo_comando_conta(self):
        self.assertEqual(self.contagem(self.decidido_por(self.DECIDE, self.LINHA)), (1, 0, 1, 0, 0))
        descarta = ('python tools/checks.py decisao "1.1: descartado · nome · é o do guia"',
                    "DECISÃO 1.1: descartado · nome · é o do guia")
        self.assertEqual(self.contagem(self.decidido_por(*descarta)), (1, 0, 0, 1, 0))

    def test_chamada_com_erro_ou_de_outro_comando_nao_conta(self):
        erro = "BLOQUEIO: linha fora do formato: x"
        self.assertEqual(self.contagem(self.decidido_por(self.DECIDE, erro)), (1, 0, 0, 0, 1))
        self.assertEqual(self.contagem(self.decidido_por(self.DECIDE, self.LINHA, erro=True)), (1, 0, 0, 0, 1))
        for outro in ("cat tools/tests/test_checks.py", "echo DECISÃO 1.1: aceito"):
            with self.subTest(outro):
                self.assertEqual(self.contagem(self.decidido_por(outro, self.LINHA)), (1, 0, 0, 0, 1))
        misturada = self.LINHA + "\nDECISÃO 1.1: descartado"
        self.assertEqual(self.contagem(self.decidido_por(self.DECIDE, misturada)), (1, 0, 0, 0, 1))

    def test_comando_com_prefixo_sufixo_ou_apostrofo_conta(self):
        for comando in ("cd C:/x && " + self.DECIDE, self.DECIDE + " 2>&1",
                        'python tools/checks.py decisao "1.1: aceito · falta o teste do d\'água · teste escrito"'):
            with self.subTest(comando):
                self.assertEqual(self.contagem(self.decidido_por(comando, self.LINHA)), (1, 0, 1, 0, 0))

    def test_decisao_gravada_junto_de_outro_comando_conta(self):
        comando = 'git commit -q -m "fix: ajuste" && git log --oneline -1 && ' + self.DECIDE + " ; echo iniciou"
        saida = "54a18c8 fix: ajuste\r\n" + self.LINHA + "\r\niniciou"
        self.assertEqual(self.contagem(self.decidido_por(comando, saida)), (1, 0, 1, 0, 0))

    def test_linha_que_outro_comando_imprimiu_nao_conta(self):
        de_outro = "DECISÃO 1.1: descartado · nome · é o do guia"
        comando = 'git commit -q -m "docs: python tools/checks.py decisao" && grep DECISÃO temp/plano-1.md'
        self.assertEqual(self.contagem(self.decidido_por(comando, de_outro)), (1, 0, 0, 0, 1))
        junto = self.DECIDE + " ; grep DECISÃO temp/plano-1.md"
        self.assertEqual(self.contagem(self.decidido_por(junto, self.LINHA + "\n" + de_outro)), (1, 0, 1, 0, 0))

    def test_decisao_gravada_pelo_powershell_conta(self):
        self.assertEqual(self.contagem(self.decidido_por(self.DECIDE, self.LINHA, ferramenta="PowerShell")),
                         (1, 0, 1, 0, 0))
        self.assertEqual(self.contagem(self.decidido_por(self.DECIDE, self.LINHA, ferramenta="Read")), (1, 0, 0, 0, 1))

    def test_comando_de_subagente_nao_conta(self):
        chamada, devolvido = roda_decisao("a2", 6, self.DECIDE, self.LINHA)
        dados = self.revisao([pedido("m1", 0, saida=1)],
                             [devolve("a1", 1, relatorio("1", "sugestão")), chamada, devolvido])[self.REVISOR]
        self.assertEqual(self.contagem(dados), (1, 0, 0, 0, 1))

    def test_execucao_retomada_vale_outra_chamada_e_o_custo_conta_uma_vez(self):
        principal = [pedido("m1", 0, saida=1), fala("m2", 3, "DECISÃO 1.1: aceito"),
                     fala("m3", 9, "DECISÃO 1.1: descartado")]
        dados = self.revisao(principal, [pedido("a0", 1, entrada=100_000),
                                         devolve("a1", 2, relatorio("1", "impeditivo")),
                                         devolve("a2", 8, relatorio("1", "sugestão"))])[self.REVISOR]
        self.assertEqual((dados["rodadas"], dados["chamadas"], *self.contagem(dados)), (2, 2, 2, 1, 1, 1, 0))
        self.assertAlmostEqual(dados["usd"], (100_000 * 4 + 2 * 20) / 1e6, places=5)

    def test_relatorios_antigos_em_sequencia_sao_rodadas_separadas(self):
        antigos = [[pedido(f"{n}0", inicio, saida=1), devolve(f"{n}1", inicio + 2, f"{n}: sem fecho")]
                   for n, inicio in (("a", 1), ("b", 10), ("c", 20))]
        # a que não entregou nada termina na última resposta
        parada = [pedido("d0", 30, saida=1)]
        dados = self.revisao([pedido("m1", 0, saida=1)], *antigos, parada,
                             [pedido("e0", 35, saida=1)])[self.REVISOR]
        self.assertEqual((dados["rodadas"], dados["chamadas"]), (5, 5))

    def test_relatorios_antigos_em_paralelo_sao_uma_rodada(self):
        dados = self.revisao([pedido("m1", 0, saida=1)],
                             [pedido("a0", 1, saida=1), devolve("a1", 6, "sem fecho")],
                             [pedido("b0", 3, saida=1), devolve("b1", 8, "sem fecho")])[self.REVISOR]
        self.assertEqual((dados["rodadas"], dados["chamadas"]), (1, 2))

    def test_retomada_comeca_quando_volta_a_trabalhar(self):
        retomada = [pedido("a0", 1, saida=1), devolve("a1", 5, relatorio("1")),
                    pedido("a2", 40, saida=1), devolve("a3", 45, relatorio("1", "sugestão"))]
        entre = [pedido("c0", 20, saida=1), devolve("c1", 25, relatorio("2"))]
        dados = self.revisao([pedido("m1", 0, saida=1)], retomada, entre)[self.REVISOR]
        self.assertEqual((dados["rodadas"], dados["chamadas"]), (3, 3))

    def retoma(self, ident, minuto):
        """Recado que acorda um subagente que já tinha parado."""
        return mensagem(ident, minuto, "revise de novo", origem="coordinator", isMeta=True)

    def test_relatorio_so_em_texto_depois_de_retomada_conta(self):
        principal = [pedido("m1", 0, saida=1), fala("m2", 8, "DECISÃO 1.1: aceito"),
                     fala("m3", 50, "DECISÃO 1.1: descartado")]
        retomada = [pedido("a0", 1, saida=1), devolve("a1", 5, relatorio("1", "impeditivo")),
                    # resposta no mesmo turno, depois de entregar: não é o começo da retomada
                    fala("a2", 6, "entregue"), self.retoma("u1", 39), pedido("a3", 40, saida=1),
                    fala("a4", 45, relatorio("1", "sugestão"))]
        entre = [pedido("c0", 20, saida=1), devolve("c1", 25, relatorio("2"))]
        dados = self.revisao(principal, retomada, entre)[self.REVISOR]
        self.assertEqual((dados["rodadas"], dados["chamadas"], *self.contagem(dados)), (3, 3, 2, 1, 1, 1, 0))

    def test_no_mesmo_turno_vale_a_entrega_e_nao_o_texto(self):
        # a ferramenta recusa e o agente repete em texto; e o harness pede a entrega depois de um texto
        recusada = [self.retoma("u1", 2), devolve("a1", 3, relatorio("1", "sugestão")),
                    fala("a2", 4, "Segue.\n" + relatorio("1", "sugestão"))]
        pedida = [fala("b1", 3, "Segue.\n" + relatorio("2", "sugestão")),
                  mensagem("u2", 4, "<system-reminder>entregue</system-reminder>", origem=None, isMeta=True),
                  devolve("b2", 5, relatorio("2", "sugestão"))]
        dados = self.revisao([pedido("m1", 0, saida=1)], recusada, pedida)[self.REVISOR]
        self.assertEqual((dados["chamadas"], dados["achados"]), (2, 2))

    def test_rodadas_somam_as_conversas(self):
        self.grava([pedido("m1", 0, saida=1)], [devolve("a1", 1, relatorio("1"))])
        self.grava([pedido("n1", 0, saida=1)], [devolve("b1", 1, relatorio("1"))], sessao="bbbb2222")
        self.assertEqual(self.avalia_loja()["revisao"][self.REVISOR]["rodadas"], 2)

    def test_outro_agente_nao_e_revisor(self):
        self.grava([pedido("m1", 0, saida=1)], [devolve("a1", 1, relatorio("1", "sugestão"))],
                   agente="gateflow:issue-auditor")
        r = self.roda("--branch", BRANCH, "--projeto", "loja", "--salva")
        self.assertNotIn("Rendimento da revisão", r.stdout)
        self.assertEqual(self.registros()[-1]["revisao"], {})

    def grava_pela_skill(self, principal, *execucoes, pais=None):
        """Subagentes genéricos; pais liga o número de uma execução ao da que a abriu."""
        self.grava(principal, *execucoes, agente="general-purpose")
        for filho, pai in (pais or {}).items():
            meta = self.casa / f".claude/projects/exemplo/aaaa1111/subagents/agent-{filho}.meta.json"
            meta.write_text(json.dumps({"agentType": "general-purpose", "parentAgentId": str(pai)}), encoding="utf-8")

    def test_revisao_pela_skill_conta_com_o_custo_do_que_ela_abriu(self):
        principal = [pedido("m1", 0, saida=1), fala("m2", 10, "DECISÃO 1.1: aceito")]
        chamou = [chama_skill("a1", 1, entrada=100_000), devolve("a2", 6, relatorio_da_skill("impeditivo", "sugestão"))]
        # a skill roda num subagente próprio, que o dela abre; o dele abre outro
        dentro = [pedido("f1", 2, entrada=200_000, saida=1), fala("f2", 5, '[{"file": "app.py", "line": 1}]')]
        abaixo = [pedido("n1", 3, entrada=50_000, saida=1)]
        self.grava_pela_skill(principal, chamou, dentro, abaixo, pais={1: 0, 2: 1})
        dados = self.avalia_loja()["revisao"]
        self.assertEqual(list(dados), ["code-review"])
        revisao = dados["code-review"]
        self.assertEqual((revisao["chamadas"], revisao["sem_contagem"], *self.contagem(revisao)), (1, 0, 2, 1, 1, 0, 1))
        self.assertEqual(list(revisao["por_angulo"]), ["todos"])
        self.assertAlmostEqual(revisao["usd"], (350_000 * 4 + 5 * 20) / 1e6, places=5)

    def test_revisao_aberta_por_outra_revisao_nao_conta_duas_vezes(self):
        fora = [chama_skill("a1", 1, entrada=100_000), devolve("a2", 9, relatorio_da_skill("sugestão"))]
        dentro = [chama_skill("b1", 2, entrada=200_000), devolve("b2", 5, relatorio_da_skill("sugestão"))]
        self.grava_pela_skill([pedido("m1", 0, saida=1)], fora, dentro, pais={1: 0})
        revisao = self.avalia_loja()["revisao"]["code-review"]
        self.assertEqual(revisao["chamadas"], 2)
        self.assertAlmostEqual(revisao["usd"], 300_000 * 4 / 1e6, places=3)

    def test_skill_de_revisao_sem_a_linha_final_fica_sem_contagem(self):
        self.grava_pela_skill([pedido("m1", 0, saida=1)], [chama_skill("a1", 1), fala("a2", 2, "não rodou")])
        dados = self.avalia_loja()["revisao"]["code-review"]
        self.assertEqual((dados["chamadas"], dados["sem_contagem"], dados["achados"]), (1, 1, None))

    def test_skill_de_revisao_que_falhou_nao_e_revisao(self):
        self.grava_pela_skill([pedido("m1", 0, saida=1)],
                              [chama_skill("a1", 1), falhou_a_skill("a1", 2),
                               devolve("a2", 3, relatorio_da_skill("sugestão"))])
        self.assertEqual(self.avalia_loja()["revisao"], {})

    def test_skill_de_revisao_que_falhou_e_depois_rodou_conta(self):
        self.grava_pela_skill([pedido("m1", 0, saida=1)],
                              [chama_skill("a1", 1), falhou_a_skill("a1", 2), chama_skill("a2", 3),
                               devolve("a3", 4, relatorio_da_skill("sugestão"))])
        dados = self.avalia_loja()["revisao"]["code-review"]
        self.assertEqual((dados["chamadas"], dados["achados"]), (1, 1))

    def test_outra_skill_no_subagente_nao_e_revisao(self):
        self.grava_pela_skill([pedido("m1", 0, saida=1)],
                              [chama_skill("a1", 1, skill="simplify"), devolve("a2", 2, relatorio_da_skill("sugestão"))])
        self.assertEqual(self.avalia_loja()["revisao"], {})

    def test_revisao_de_outra_branch_fica_de_fora(self):
        fora = {**devolve("b1", 2, relatorio("2", "sugestão")), "gitBranch": "feat/outra"}
        dados = self.revisao([pedido("m1", 0, saida=1), fala("m2", 9, "DECISÃO 1.1: aceito", branch="feat/outra")],
                             [devolve("a1", 1, relatorio("1", "sugestão"))], [fora])[self.REVISOR]
        self.assertEqual((dados["chamadas"], *self.contagem(dados)), (1, 1, 0, 0, 0, 1))


GERENTE, TAREFA, NETA, ACEITA, SOLTA = (f"{str(n) * 8}-0000-4000-8000-000000000000" for n in range(1, 6))


def abre(ident, minuto, texto="Faça a parte A", ferramenta="mcp__ccd_session__start_session", **consumo):
    """Uma resposta pedindo uma sessão nova; a chamada se chama c-<ident>."""
    evento = pedido(ident, minuto, **(consumo or {"saida": 5_000}))
    evento["message"]["content"] = [{"type": "tool_use", "id": f"c-{ident}", "name": ferramenta,
                                     "input": {"prompt": texto}}]
    return evento


def aberta(ident, minuto, local):
    """O resultado da chamada feita no pedido `ident`, com a sessão que o app criou."""
    texto = f'Started session "parte" (session_id: {local}, name: parte). It runs on its own.'
    return resultado(f"r-{ident}", minuto, f"c-{ident}", [{"type": "text", "text": texto}])


def terminou(local, filha):
    return (f'<system-reminder>The session "parte" you started ({local}) finished a turn. '
            f"Its Claude Code session is {filha}.</system-reminder>")


def aceitou(local):
    return f"<system-reminder>The user started your proposal task_1 as session {local}.</system-reminder>"


def do_app(ident, minuto, texto="aviso", **extra):
    return mensagem(ident, minuto, texto, origem=None, turnOrigin="host_synthetic", **extra)


def no_corte(minuto):
    """O mesmo instante de hora(minuto), escrito como o --ate espera."""
    return datetime.fromisoformat(hora(minuto).replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%dT%H:%M")


class Onda(Avaliacao):
    def gerente(self, *eventos, **extra):
        self.conversa(GERENTE, *eventos, **extra)

    def onda(self, *extra):
        return self.avalia("--onda", GERENTE[:8], *extra)

    def recusa(self, *args):
        r = self.roda(*args)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        return r.stderr


class Coordenacao(Onda):
    """US$ 20 por milhão de saída: 5 mil custam 0,10; cache escrito sai a 5 por milhão."""

    def setUp(self):
        super().setUp()
        self.gerente(
            mensagem("d0", 0), pedido("g0", 1, saida=50_000),
            mensagem("d1", 2), abre("g1", 3, saida=100_000), aberta("g1", 3, "local_tarefa"),
            mensagem("p1", 5, "recado", origem=None, origin={"kind": "peer", "from": "local_tarefa"}),
            pedido("g2", 6, saida=5_000),
            do_app("a1", 7, terminou("local_tarefa", TAREFA)), pedido("g3", 8, escrito=200_000),
            mensagem("ci", 9, "<ci-monitor-event>falhou</ci-monitor-event>", origem=None),
            abre("g4", 9, texto="outra"), decidido("r-g4", 9, "c-g4", "recusado", "reject", "user"),
            mensagem("n1", 11, "pronto", origem="task-notification"),
            abre("g5", 12, ferramenta="mcp__ccd_session__hand_off_to_session"),
            mensagem("d2", 13, aceitou("local_aceita") + terminou("local_aceita", ACEITA) + "siga"),
            pedido("g6", 14, saida=5_000),
            subagente=[pedido("s1", 10, saida=5_000)])
        self.conversa(TAREFA, abre("t1", 4, saida=100_000), aberta("t1", 4, "local_neta"),
                      do_app("t2", 15, terminou("local_neta", NETA)))
        self.conversa(NETA, pedido("n", 16, saida=50_000))
        self.conversa(ACEITA, pedido("a", 17, saida=50_000))
        self.conversa(SOLTA, pedido("x", 18, saida=1_000_000))

    def test_gerenciador_contra_tarefas(self):
        registro = self.onda()
        c = registro["coordenacao"]
        self.assertEqual(c["gerenciador"], {"conversas": 1, "pedidos": 6, "contexto_medio": 33333, "usd": 3.5})
        self.assertEqual(c["tarefas"], {"conversas": 3, "pedidos": 3, "contexto_medio": 0, "usd": 4.0})
        self.assertEqual((c["onda"]["conversas"], c["onda"]["pedidos"], c["onda"]["usd"]), (4, 9, 7.5))
        self.assertEqual((c["fatia_gerenciador"], c["antes_usd"], c["sem_transcricao"]), (0.4667, 1.0, 0))
        self.assertEqual(sorted(registro["conversas"]), [GERENTE, TAREFA, NETA, ACEITA])
        self.assertEqual((registro["tipo"], registro["alvo"]), ("onda", f"onda {GERENTE[:8]}"))
        self.assertTrue(registro["chave"].endswith(f"|onda={GERENTE}"), registro["chave"])
        self.assertNotIn("ate", registro)

    def test_despertares_por_origem(self):
        c = self.onda()["coordenacao"]
        origens = {nome: (o["turnos"], o["pedidos"], o["usd"], o["abriram"]) for nome, o in c["origens"].items()}
        # turnos, pedidos, US$, abriram; o subagente soma no custo do turno em que rodou
        self.assertEqual(origens, {"mensagem do dev": (2, 2, 2.1, 1), "recado de sessão": (1, 1, 0.1, 0),
                                   "aviso do app": (1, 1, 1.0, 0), "evento de CI": (1, 1, 0.2, 0),
                                   "tarefa em segundo plano": (1, 1, 0.1, 1)})
        self.assertEqual(c["despertares"], {"automaticos": 4, "automaticos_usd": 1.4, "sem_abrir": 3,
                                            "sem_abrir_usd": 1.3})
        self.assertEqual(c["regravacoes"], {"pedidos": 1, "usd": 1.0})

    def test_relatorio(self):
        saida = self.roda("--onda", GERENTE[:8]).stdout
        for trecho in ("| gerenciador, desde a 1ª abertura | 1 | 6 | 33k | 3.50 | 47% |",
                       "| tarefas | 3 | 3 | 0 | 4.00 | 53% |", "fora da onda: US$ 1.00.",
                       "| aviso do app | 1 | 1 | 1.00 | 0 | 1 |",
                       "Despertares automáticos (turno sem mensagem do dev): 4 (US$ 1.40); sem abrir tarefa: 3 "
                       "(US$ 1.30).", "mais de 100k escritos): 1 (US$ 1.00)."):
            self.assertIn(trecho, saida)
        self.assertNotIn("fora da conta", saida)

    def test_recorte_sem_onda_nao_muda(self):
        registro = self.avalia_loja()
        self.assertNotIn("coordenacao", registro)
        self.assertNotIn("ate", registro)
        self.assertNotIn("onda=", registro["chave"])
        self.assertNotIn("Coordenação da onda", self.roda("--branch", BRANCH, "--projeto", "loja").stdout)


class OrigemDoTurno(Onda):
    def origens(self, *eventos):
        self.gerente(mensagem("d1", 0), abre("g1", 1), *eventos)
        return {nome: (o["turnos"], o["pedidos"]) for nome, o in self.onda()["coordenacao"]["origens"].items()}

    def test_recado_sem_id_de_sessao_e_outro(self):
        origens = self.origens(mensagem("p1", 2, "pronto", origem=None, origin={"kind": "peer", "from": "agente"}),
                               pedido("g2", 3, saida=1))
        self.assertEqual(origens["outro"], (1, 1))

    def test_mensagem_da_fila_fica_no_turno_em_andamento(self):
        na_fila = {"type": "attachment", "uuid": "q1", "timestamp": hora(2), "cwd": LOJA, "gitBranch": BRANCH,
                   "attachment": {"type": "queued_command", "prompt": "pronto",
                                  "origin": {"kind": "peer", "from": "local_tarefa"}}}
        self.assertEqual(self.origens(na_fila, pedido("g2", 3, saida=1)), {"mensagem do dev": (1, 2)})

    def test_so_ferramenta_de_abrir_sessao_abre_tarefa(self):
        self.gerente(mensagem("d1", 0), abre("g1", 1), mensagem("d2", 2),
                     abre("g2", 3, ferramenta="mcp__outro__restart_session"))
        self.assertEqual(self.onda()["coordenacao"]["origens"]["mensagem do dev"]["abriram"], 1)

    def test_recusa_depois_do_corte_vale(self):
        self.gerente(mensagem("d1", 0), abre("g1", 1), mensagem("d2", 2), abre("g2", 3),
                     decidido("r-g2", 5, "c-g2", "recusado", "reject", "user"))
        self.assertEqual(self.onda("--ate", no_corte(4))["coordenacao"]["origens"]["mensagem do dev"]["abriram"], 1)

    def test_evento_do_proprio_app_nao_abre_turno(self):
        origens = self.origens(mensagem("i1", 2, "[Request interrupted by user]", origem=None),
                               mensagem("m1", 2, "texto de uma skill", origem=None, isMeta=True),
                               compactou("k1", 2, 9, 1), pedido("g2", 3, saida=1))
        self.assertEqual(origens, {"mensagem do dev": (1, 2)})

    def test_sem_campo_de_origem_vale_o_texto(self):
        origens = self.origens(mensagem("n1", 2, "<task-notification>fim", origem=None), pedido("g2", 3, saida=1),
                               do_app("a1", 4), pedido("g3", 5, saida=1),
                               mensagem("d2", 6, aceitou("local_x") + "siga", origem=None), pedido("g4", 7, saida=1),
                               mensagem("a2", 8, terminou("local_y", NETA), origem=None), pedido("g5", 9, saida=1))
        self.assertEqual(origens, {"mensagem do dev": (2, 2), "tarefa em segundo plano": (1, 1),
                                   "aviso do app": (2, 2)})


class LigacaoDasSessoes(Onda):
    def abriu(self, *eventos):
        self.gerente(mensagem("d1", 10), abre("g1", 11), aberta("g1", 11, "local_tarefa"), *eventos)

    def inicio(self, minuto, texto="Antes de tudo. Faça a parte A", como="host_synthetic"):
        return mensagem(f"i{minuto}", minuto, texto, origem=None, turnOrigin=como)

    def ligadas(self):
        c = self.onda()["coordenacao"]
        return c["tarefas"]["conversas"], c["sem_transcricao"]

    def test_sem_aviso_vale_a_primeira_mensagem_com_o_pedido(self):
        self.abriu()
        self.conversa(TAREFA, self.inicio(12), abre("t1", 13), do_app("t2", 14, terminou("local_neta", NETA)))
        self.conversa(NETA, pedido("n", 15, saida=1))
        self.assertEqual(self.ligadas(), (2, 0))

    def test_filha_iniciada_antes_do_resultado_da_chamada(self):
        self.gerente(mensagem("d1", 10), abre("g1", 11), aberta("g1", 14, "local_tarefa"))
        self.conversa(TAREFA, self.inicio(12), pedido("t", 13, saida=1))
        self.assertEqual(self.ligadas(), (1, 0))

    def test_gerenciador_bifurcado_fica_com_o_historico_que_a_filha_copiou(self):
        marca = {"type": "derived-from", "sessions": [{"via": "fork"}]}
        historico = [mensagem("d1", 10), abre("g1", 11)]
        self.gerente(marca, *historico, aberta("g1", 11, "local_tarefa"),
                     do_app("a1", 15, terminou("local_tarefa", TAREFA)))
        # a filha começa no mesmo instante e para antes: sem a precedência, viria primeiro
        self.conversa(TAREFA, marca, *historico, pedido("t", 12, saida=5_000))
        c = self.onda()["coordenacao"]
        self.assertEqual((c["gerenciador"]["usd"], c["tarefas"]["usd"]), (0.1, 0.1))

    def test_conversa_anterior_do_dev_ou_com_outro_texto_nao_e_a_filha(self):
        self.abriu()
        self.conversa(TAREFA, self.inicio(9), pedido("t", 12, saida=1))
        self.conversa(NETA, self.inicio(12, como="human"), pedido("n", 13, saida=1))
        self.conversa(ACEITA, self.inicio(14, texto="outro assunto"), pedido("a", 15, saida=1))
        self.assertEqual(self.ligadas(), (0, 1))

    def test_duas_candidatas_ficam_de_fora(self):
        self.abriu()
        self.conversa(TAREFA, self.inicio(12), pedido("t", 13, saida=1))
        self.conversa(NETA, self.inicio(14), pedido("n", 15, saida=1))
        self.assertEqual(self.ligadas(), (0, 1))

    def test_sem_conversa_o_relatorio_diz_quantas_faltam(self):
        self.abriu(do_app("a1", 12, aceitou("local_nuvem")), pedido("g2", 13, saida=1))
        r = self.roda("--onda", GERENTE[:8])
        self.assertIn("Sessões abertas sem conversa achada (na nuvem, por exemplo), fora da conta: 2.", r.stdout)

    def test_aviso_citado_fora_do_lembrete_nao_liga(self):
        citado = terminou("local_x", NETA).replace("<system-reminder>", "").replace("</system-reminder>", "")
        self.abriu(mensagem("d2", 12, citado), do_app("a1", 13, terminou("local_tarefa", TAREFA)))
        self.conversa(TAREFA, pedido("t", 14, saida=1))
        self.conversa(NETA, pedido("n", 14, saida=1))
        self.assertEqual(self.ligadas(), (1, 0))


class Corte(Onda):
    def setUp(self):
        super().setUp()
        self.gerente(pedido("g0", 0, saida=1), mensagem("d1", 0), abre("g1", 1), aberta("g1", 1, "local_tarefa"),
                     mensagem("d2", 20), abre("g2", 21, texto="depois"), aberta("g2", 21, "local_depois"),
                     do_app("a1", 30, terminou("local_tarefa", TAREFA)))
        self.conversa(TAREFA, pedido("t1", 2, saida=50_000), pedido("t2", 20, saida=5_000),
                      pedido("t3", 22, saida=500_000))

    def test_o_instante_entra_e_o_aviso_posterior_ainda_liga(self):
        registro = self.onda("--ate", no_corte(20))
        c = registro["coordenacao"]
        self.assertEqual((c["tarefas"]["usd"], c["gerenciador"]["usd"], c["sem_transcricao"]), (1.1, 0.10002, 0))
        corte = datetime.strptime(no_corte(20), "%Y-%m-%dT%H:%M").astimezone().isoformat(timespec="minutes")
        self.assertEqual(registro["ate"], corte)
        self.assertTrue(registro["chave"].endswith(f"|onda={GERENTE}|ate={corte}"), registro["chave"])
        self.onda()
        self.assertEqual(len(self.registros()), 2)
        self.assertIn("Corte: eventos até", self.roda("--onda", GERENTE[:8], "--ate", no_corte(20)).stdout)

    def test_corta_qualquer_recorte(self):
        self.assertEqual(self.avalia_loja("--ate", no_corte(2))["total"]["saida"], 1 + 5_000 + 50_000)

    def test_sem_abertura_no_recorte_nao_ha_onda(self):
        self.assertIn("não abriu sessão no recorte", self.recusa("--onda", GERENTE[:8], "--ate", no_corte(0)))


class ErrosDaOnda(Onda):
    def test_argumentos(self):
        for outro in (("--branch", BRANCH), ("--dia", "2026-03-10"), ("--sessao", "1"), ("--projeto", "loja")):
            self.assertIn("--onda não combina", self.recusa("--onda", "1", *outro))
        self.assertIn("informe o começo do id", self.recusa("--onda", ""))
        for ate in ("2026-03-10", "ontem", ""):
            self.assertIn("--ate: use", self.recusa("--onda", "1", "--ate", ate))

    def test_conversa(self):
        self.gerente(mensagem("d1", 0), pedido("g1", 1, saida=1))
        self.conversa(GERENTE[:-1] + "1", pedido("g2", 1, saida=1))
        self.assertIn("nenhuma conversa com esse id", self.recusa("--onda", "9"))
        self.assertIn("mais de uma conversa", self.recusa("--onda", GERENTE[:8]))
        self.assertIn("não abriu sessão no recorte", self.recusa("--onda", GERENTE))
        exclusoes = self.casa / ".gateflow/exclusoes.json"
        exclusoes.parent.mkdir()
        exclusoes.write_text(json.dumps({"sessoes": [GERENTE]}), encoding="utf-8")
        self.assertIn("está nas exclusões", self.recusa("--onda", GERENTE))


def permitido(evento):
    """O resultado com a decisão de permissão que o Claude Code grava no evento."""
    evento["permissionDecision"] = {"decision": "accept", "source": "config"}
    return evento


def chamou(ident, minuto, chamada, comando="pytest"):
    """A resposta que chama o Bash com um comando."""
    evento = usos(pedido(ident, minuto, saida=1), (chamada, "Bash"))
    evento["message"]["content"][0]["input"] = {"command": comando}
    return evento


def falhou(ident, minuto, chamada):
    evento = permitido(resultado(ident, minuto, chamada, "Exit code 1"))
    evento["message"]["content"][0]["is_error"] = True
    return evento


def tentou(n, comando="pytest", deu_erro=True):
    """A chamada de número `n` e o resultado dela."""
    devolvido = falhou(f"r{n}", n, f"t{n}") if deu_erro else permitido(resultado(f"r{n}", n, f"t{n}", "ok"))
    return chamou(f"m{n}", n, f"t{n}", comando), devolvido


def compactacoes(quantas, com_resumo=True):
    """Cada compactação grava a marca e, em seguida, o resumo."""
    eventos = []
    for n in range(1, quantas + 1):
        eventos.append(compactou(f"k{n}", n, 150_000, 20_000))
        if com_resumo:
            eventos.append(mensagem(f"u{n}", n, "resumo", origem=None, isCompactSummary=True))
    return eventos


def trocou_o_titulo(ident, minuto):
    evento = usos(pedido(ident, minuto, saida=1), (f"t-{ident}", "mcp__app__set_session_title"))
    evento["message"]["content"][0]["input"] = {"title": "🔵 Coding · #1 · busca"}
    return evento


class Sinais(Avaliacao):
    """Cada sinal do catálogo: o caso que dispara, o que não dispara e o dado ausente."""

    CATALOGO = runpy.run_path(str(EVALUATE.with_name("sinais.py")))["CATALOGO"]

    def sinais(self, *eventos, subagente=()):
        self.conversa("aaaa1111", pedido("m0", 0, saida=1), *eventos, subagente=subagente)
        return {s["id"]: s for s in self.avalia_loja()["sinais"]}

    def estado(self, ident, *eventos, subagente=()):
        return self.sinais(*eventos, subagente=subagente)[ident]["estado"]

    def revisada(self, relatorio_entregue, *decisoes):
        """Revisão local pela skill, com as decisões que a conversa principal gravou depois."""
        falas = [fala("d1", 10, "\n".join(decisoes))] if decisoes else []
        return self.sinais(*falas, subagente=[chama_skill("a1", 1), devolve("a2", 5, relatorio_entregue)])

    def test_linha_do_registro_so_com_sinal_e_configuracao(self):
        self.conversa("aaaa1111", pedido("m0", 0, saida=1), chamou("m1", 1, "t1"), barrado("r1", 2, "t1"))
        comando = ("--branch", BRANCH, "--projeto", "loja", "--salva")
        self.assertNotIn("Registro de sinais:", self.roda(*comando).stdout)
        configuracao = self.casa / ".gateflow/registro.json"
        configuracao.write_text(json.dumps({"repositorio": "dono/plugin"}), encoding="utf-8")
        saida = self.roda(*comando).stdout
        self.assertIn(f"registro.py\" --recorte {self.registros()[-1]['avaliado_em']}", saida)
        self.assertNotIn("Registro de sinais:", self.roda(*comando[:-1]).stdout)
        self.conversa("aaaa1111", pedido("m0", 0, saida=1))
        self.assertNotIn("Registro de sinais:", self.roda(*comando).stdout)

    def test_achado_sem_decisao_dispara(self):
        sinal = self.revisada(relatorio_da_skill("impeditivo", "sugestão"), "DECISÃO 1.1: aceito")["decisao-sem-registro"]
        self.assertEqual(sinal["estado"], "disparado")
        self.assertEqual((sinal["numeros"]["achados"], sinal["numeros"]["sem_decisao"]), (2, 1))

    def test_todas_as_decisoes_escritas_nao_dispara(self):
        sinais = self.revisada(relatorio_da_skill("impeditivo", "sugestão"), "DECISÃO 1.1: aceito",
                               "DECISÃO 1.2: descartado (não reproduz)")
        self.assertEqual(sinais["decisao-sem-registro"]["estado"], "nao_disparado")

    def test_revisao_sem_achado_ou_sem_revisao_nao_dispara(self):
        self.assertEqual(self.revisada(relatorio_da_skill())["decisao-sem-registro"]["estado"], "nao_disparado")
        self.assertEqual(self.estado("decisao-sem-registro"), "nao_disparado")

    def test_relatorio_sem_fecho_e_nao_medido(self):
        sinal = self.revisada("ACHADO 1.1 · impeditivo · app.py:1\nResumo.")["decisao-sem-registro"]
        self.assertEqual(sinal["estado"], "nao_medido")
        self.assertIn("fecho", sinal["motivo"])

    def test_comando_barrado_dispara(self):
        sinal = self.sinais(chamou("m1", 1, "t1"), barrado("r1", 2, "t1"))["comando-barrado"]
        self.assertEqual((sinal["estado"], sinal["numeros"]["barrados"]), ("disparado", 1))

    def test_resultado_permitido_ou_sem_ferramenta_nao_dispara(self):
        self.assertEqual(self.estado("comando-barrado", *tentou(1, deu_erro=False)), "nao_disparado")
        self.assertEqual(self.estado("comando-barrado"), "nao_disparado")

    def test_resultado_sem_o_campo_de_permissao_e_nao_medido(self):
        self.assertEqual(self.estado("comando-barrado", chamou("m1", 1, "t1"), resultado("r1", 2, "t1", "ok")),
                         "nao_medido")

    def test_tarefa_sem_troca_de_titulo_dispara(self):
        for como in ({"comando": True}, {"skill": "implement-issue"}):
            with self.subTest(como):
                sinal = self.sinais(carga("c1", 1, "0.9.0", **como), pedido("m1", 2, saida=1))["titulo-sem-estado"]
                self.assertEqual((sinal["estado"], sinal["numeros"]["sem_titulo"]), ("disparado", 1))
                self.assertEqual(sinal["versoes_plugin"], ["0.9.0"])

    def test_tarefa_com_titulo_ou_conversa_de_outra_skill_nao_dispara(self):
        self.assertEqual(self.estado("titulo-sem-estado", carga("c1", 1, "0.9.0", comando=True),
                                     trocou_o_titulo("m1", 2)), "nao_disparado")
        self.assertEqual(self.estado("titulo-sem-estado", carga("c1", 1, "0.9.0"), pedido("m1", 2, saida=1)),
                         "nao_disparado")

    def test_conversa_sem_a_ferramenta_de_titulo_nao_dispara(self):
        # `claude -p` (a tarefa da fila) não tem `set_session_title`: o estado vai no plano
        na_fila = {"entrypoint": "sdk-cli"}
        self.assertEqual(self.estado("titulo-sem-estado", carga("c1", 1, "0.9.0", comando=True, **na_fila),
                                     mensagem("u1", 2, **na_fila)), "nao_disparado")
        # retomada no app, a conversa passa a ter a ferramenta
        self.assertEqual(self.estado("titulo-sem-estado", carga("c1", 1, "0.9.0", comando=True, **na_fila),
                                     mensagem("u1", 2, entrypoint="claude-desktop")), "disparado")

    def test_conversa_sem_carga_do_plugin_e_nao_medido(self):
        self.assertEqual(self.estado("titulo-sem-estado", pedido("m1", 2, saida=1)), "nao_medido")

    def test_mesma_chamada_com_erro_tres_vezes_dispara(self):
        sinal = self.sinais(*[e for n in (1, 2, 3) for e in tentou(n)])["erro-repetido"]
        self.assertEqual(sinal["estado"], "disparado")
        self.assertEqual((sinal["numeros"]["chamadas_repetidas"], sinal["numeros"]["maior_repeticao"]), (1, 3))

    def test_erro_repetido_conta_no_subagente(self):
        self.assertEqual(self.estado("erro-repetido", subagente=[e for n in (1, 2, 3) for e in tentou(n)]),
                         "disparado")

    def test_duas_vezes_chamadas_diferentes_ou_recusa_nao_disparam(self):
        casos = {"duas vezes": [*tentou(1), *tentou(2), *tentou(3, deu_erro=False)],
                 "comandos diferentes": [*tentou(1, "a"), *tentou(2, "b"), *tentou(3, "c")],
                 "recusa de hook": [e for n in (1, 2, 3) for e in (chamou(f"m{n}", n, f"t{n}"),
                                                                   barrado(f"r{n}", n, f"t{n}"))]}
        for nome, eventos in casos.items():
            with self.subTest(nome):
                self.assertEqual(self.estado("erro-repetido", *eventos), "nao_disparado")

    def test_erro_sem_a_chamada_na_transcricao_nao_soma(self):
        """Resultado cuja chamada não foi gravada não tem entrada para comparar: três deles não são repetição."""
        self.assertEqual(self.estado("erro-repetido", chamou("m9", 0, "t9"),
                                     *[falhou(f"r{n}", n, f"sumida{n}") for n in (1, 2, 3)]), "nao_disparado")

    def test_acerto_no_meio_zera_a_repeticao(self):
        eventos = [*tentou(1), *tentou(2), *tentou(3, deu_erro=False), *tentou(4), *tentou(5)]
        sinal = self.sinais(*eventos)["erro-repetido"]
        self.assertEqual((sinal["estado"], sinal["numeros"]["maior_repeticao"]), ("nao_disparado", 2))

    def test_titulo_trocado_fora_do_formato_nao_e_etapa_pulada(self):
        troca = trocou_o_titulo("m1", 2)
        troca["message"]["content"][0]["input"] = {"title": "Coding · #1"}
        self.assertEqual(self.estado("titulo-sem-estado", carga("c1", 1, "0.9.0", comando=True), troca),
                         "nao_disparado")

    def test_chamadas_sem_resultado_gravado_e_nao_medido(self):
        self.assertEqual(self.estado("erro-repetido", chamou("m1", 1, "t1"), chamou("m2", 2, "t2")), "nao_medido")

    def test_oito_compactacoes_disparam(self):
        sinal = self.sinais(*compactacoes(8))["compactacoes-demais"]
        self.assertEqual((sinal["estado"], sinal["numeros"]["maior_numa_conversa"]), ("disparado", 8))

    def test_sete_compactacoes_nao_disparam(self):
        self.assertEqual(self.estado("compactacoes-demais", *compactacoes(7)), "nao_disparado")

    def test_marca_de_compactacao_sem_resumo_e_nao_medido(self):
        self.assertEqual(self.estado("compactacoes-demais", *compactacoes(8, com_resumo=False)), "nao_medido")

    def test_registro_traz_todo_o_catalogo_e_a_versao_de_onde_disparou(self):
        self.conversa("bbbb2222", carga("c2", 1, "0.10.0", comando=True), trocou_o_titulo("n1", 2))
        sinais = self.sinais(carga("c1", 1, "0.9.0", comando=True), pedido("m1", 2, saida=1))
        self.assertEqual(list(sinais), list(self.CATALOGO))
        self.assertEqual(self.registros()[-1]["formato"], 3)
        titulo = sinais["titulo-sem-estado"]
        self.assertEqual((titulo["versoes_plugin"], titulo["numeros"]["conversas"]), (["0.9.0"], 1))
        self.assertEqual(titulo["numeros"]["conversas_de_tarefa"], 2)
        self.assertEqual(sinais["compactacoes-demais"]["versoes_plugin"], ["0.10.0", "0.9.0"])

    def test_catalogo_aponta_arquivo_que_existe(self):
        raiz = EVALUATE.parents[1]
        for ident, sinal in self.CATALOGO.items():
            with self.subTest(ident):
                self.assertTrue(all(sinal[campo] for campo in ("tipo", "condicao", "arquivo", "validar")))
                self.assertIn("regra", sinal)
                self.assertTrue((raiz / sinal["arquivo"]).is_file(), sinal["arquivo"])

    def test_relatorio_lista_o_sinal_com_o_que_validar(self):
        self.conversa("aaaa1111", carga("c1", 1, "0.9.0", comando=True), chamou("m1", 2, "t1"),
                      resultado("r1", 3, "t1", "ok"))
        r = self.roda("--branch", BRANCH, "--projeto", "loja")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("### Sinais de problema", r.stdout)
        linha = next(x for x in r.stdout.splitlines() if x.startswith("| titulo-sem-estado |"))
        for trecho in ("etapa pulada", "sem_titulo 1", "0.9.0", "commands/start.md", "set_session_title"):
            self.assertIn(trecho, linha)
        self.assertIn("Sinais não medidos", r.stdout)
        self.assertIn("comando-barrado (", r.stdout)
        self.assertNotIn("Sinais de problema: nenhum", r.stdout)

    def test_recorte_sem_sinal_diz_nenhum_e_nao_abre_a_secao(self):
        self.conversa("aaaa1111", carga("c1", 1, "0.9.0", comando=True), trocou_o_titulo("m1", 2),
                      permitido(resultado("r1", 3, "t-m1", "ok")))
        r = self.roda("--branch", BRANCH, "--projeto", "loja")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Sinais de problema: nenhum.", r.stdout)
        self.assertNotIn("### Sinais de problema", r.stdout)
        self.assertNotIn("Sinais não medidos", r.stdout)

    def test_linha_salva_no_formato_anterior_e_substituida(self):
        self.sinais()
        historico = self.casa / ".gateflow/evaluations.jsonl"
        antiga = {k: v for k, v in self.registros()[-1].items() if k != "sinais"} | {"formato": 2}
        historico.write_text(json.dumps(antiga, ensure_ascii=False) + "\n", encoding="utf-8")
        registro = self.avalia_loja()
        self.assertEqual(len(self.registros()), 1)
        self.assertEqual((registro["formato"], len(registro["sinais"])), (3, len(self.CATALOGO)))

    def test_skill_manda_nao_analisar_recorte_sem_sinal(self):
        skill = (EVALUATE.parents[1] / "skills/evaluate/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Sinais de problema: nenhum", skill)


if __name__ == "__main__":
    unittest.main()
