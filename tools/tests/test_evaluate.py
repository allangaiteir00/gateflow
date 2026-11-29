"""Roda tools/evaluate.py sobre transcrições inventadas, numa pasta de usuário temporária.

  python -m unittest discover -s tools/tests -v
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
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


def carga(ident, minuto, versao, cwd=LOJA, branch=BRANCH, comando=False, **extra):
    """O texto que o plugin carrega na conversa, por skill ou pelo comando start."""
    pasta = f"C:\\Users\\pessoa\\.claude\\plugins\\cache\\mercado\\gateflow\\{versao}"
    texto = (f"Argumento: `1`\n\nPasta do plugin: `{pasta}`." if comando
             else f"Base directory for this skill: {pasta}\\skills\\evaluate\n\ntexto")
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


if __name__ == "__main__":
    unittest.main()
