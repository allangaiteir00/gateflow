"""Roda tools/historico.py e o `evaluate.py --salva` sobre um repositório de verdade, com merges de PR.

  python -m unittest discover -s tools/tests -v
"""

import json
import re
import subprocess
import sys
import unittest

from apoio import TOOLS, Caso, Resultado

BRANCH = "feat/7-busca"
ARQUIVOS = {"src/app.py": "a\nb\nc\n", "tests/test_app.py": "a\nb\n", "web/botao.spec.ts": "a\n",
            "README.md": "a\n", "docs/evidencias/7/RESUMO.md": "a\nb\nc\nd\ne\n", "src/logo.bin": "a\0b"}
PAI = {"data": {"repository": {"issue": {"parent": {"number": 3}}}}}


class Historico(Caso):
    def setUp(self):
        super().setUp()
        self.raiz = self.repo()

    def branch(self, nome=BRANCH, arquivos=ARQUIVOS):
        self.git("switch", "-q", "-c", nome, "develop", cwd=self.raiz)
        for caminho, texto in arquivos.items():
            self.escreve(self.raiz, caminho, texto)
        self.commita(self.raiz, "tarefa")
        self.git("switch", "-q", "develop", cwd=self.raiz)

    def entrega(self, nome=BRANCH, pr=12, arquivos=ARQUIVOS):
        """A branch com um commit e o merge dela na develop, como o GitHub o escreve."""
        self.branch(nome, arquivos)
        self.git("merge", "-q", "--no-ff", "-m", f"Merge pull request #{pr} from dono/{nome}", nome, cwd=self.raiz)
        return self.git("rev-parse", "HEAD", cwd=self.raiz)

    def conversa(self, branch=BRANCH, saida=1000):
        """Uma transcrição da branch neste projeto, com consumo."""
        destino = self.casa / ".claude/projects/exemplo/aaaa1111.jsonl"
        destino.parent.mkdir(parents=True, exist_ok=True)
        eventos = [{"type": "assistant", "uuid": f"m{i}", "timestamp": f"2026-03-10T12:0{i}:00.000Z",
                    "cwd": self.raiz.as_posix(), "gitBranch": branch,
                    "message": {"id": f"m{i}", "model": "claude-opus-5-5", "usage": {
                        "input_tokens": 0, "output_tokens": saida, "cache_creation_input_tokens": 0,
                        "cache_read_input_tokens": 0}}} for i in range(3)]
        destino.write_text("".join(json.dumps(e, separators=(",", ":")) + "\n" for e in eventos), encoding="utf-8")

    def projeto(self):
        c = self.raiz.as_posix()
        return c.casefold() if re.match(r"[A-Za-z]:", c) else c

    def linhas(self):
        arquivo = self.casa / ".gateflow/historico.jsonl"
        return [json.loads(x) for x in arquivo.read_text(encoding="utf-8").splitlines()] if arquivo.is_file() else []

    def preenche(self, *args):
        r = self.roda("historico.py", "--projeto", self.raiz, *args)
        self.assertEqual(r.codigo, 0, r.saida)
        return r


class Tamanho(Historico):
    def test_separa_codigo_teste_e_texto_e_deixa_a_evidencia_de_fora(self):
        merge = self.entrega()
        r = self.preenche()
        (linha,) = self.linhas()
        medido = linha["tamanho"]
        self.assertEqual((linha["branch"], linha["issue"], linha["prs"], linha["projeto"]),
                         (BRANCH, 7, [12], self.projeto()))
        self.assertEqual((medido["origem"], medido["commits"]), ("merge", [merge]))
        self.assertEqual(medido["codigo"], {"arquivos": 2, "adicionadas": 3, "removidas": 0})
        self.assertEqual(medido["teste"], {"arquivos": 2, "adicionadas": 3, "removidas": 0})
        self.assertEqual(medido["texto"], {"arquivos": 1, "adicionadas": 1, "removidas": 0})
        self.assertEqual((medido["arquivos"], medido["binarios"], medido["evidencia_arquivos"]), (5, 1, 1))
        # o mesmo que o git mostra no merge, menos a evidência
        numstat = self.git("diff", "--numstat", f"{merge}^1", merge, cwd=self.raiz).splitlines()
        somadas = sum(int(x.split("\t")[0]) for x in numstat if "evidencias" not in x and not x.startswith("-"))
        self.assertEqual(sum(medido[c]["adicionadas"] for c in ("codigo", "teste", "texto")), somadas)
        self.assertEqual(len(numstat), medido["arquivos"] + medido["evidencia_arquivos"])
        self.assertIsNotNone(linha["datas"]["primeiro_commit"])
        self.assertIsNotNone(linha["datas"]["merge"])
        self.assertIn("código +3 −0 · teste +3 −0 · texto +1 −0, 5 arquivo(s), pelo diff do merge", r.saida)
        self.assertIn("Fora do recorte por branch: a coordenação da fila", r.saida)

    def test_texto_com_nome_de_teste_e_texto_e_na_pasta_de_teste_e_teste(self):
        self.entrega(arquivos={"docs/test-plano.md": "a\nb\n", "tests/LEIA.md": "a\n", "src/app.py": "a\n"})
        self.preenche()
        medido = self.linhas()[0]["tamanho"]
        self.assertEqual([medido[c]["adicionadas"] for c in ("codigo", "teste", "texto")], [1, 1, 2])

    def test_linha_removida_e_arquivo_alterado_contam(self):
        self.escreve(self.raiz, "src/app.py", "a\nb\nc\n")
        self.commita(self.raiz, "antes")
        self.entrega(arquivos={"src/app.py": "a\nx\n"})
        self.preenche()
        self.assertEqual(self.linhas()[0]["tamanho"]["codigo"], {"arquivos": 1, "adicionadas": 1, "removidas": 2})

    def test_dois_merges_da_mesma_branch_somam(self):
        self.entrega(arquivos={"src/a.py": "a\n"})
        self.git("branch", "-q", "-D", BRANCH, cwd=self.raiz)
        self.entrega(pr=15, arquivos={"src/b.py": "a\nb\n"})
        self.preenche()
        (linha,) = self.linhas()
        self.assertEqual(linha["prs"], [12, 15])
        self.assertEqual(linha["tamanho"]["codigo"], {"arquivos": 2, "adicionadas": 3, "removidas": 0})

    def test_commit_direto_e_merge_sem_pr_nao_sao_tarefa(self):
        self.branch()
        self.git("merge", "-q", "--no-ff", "-m", "Merge branch 'feat/7-busca' into develop", BRANCH, cwd=self.raiz)
        r = self.preenche()
        self.assertEqual(self.linhas(), [])
        self.assertIn("Entregues na base: 0", r.saida)

    def test_merge_de_uma_base_na_outra_nao_e_tarefa(self):
        self.entrega("main", pr=30)
        r = self.preenche()
        self.assertEqual(self.linhas(), [])
        self.assertIn("Entregues na base: 0", r.saida)


class Preenchimento(Historico):
    def test_rodar_de_novo_nao_duplica(self):
        self.entrega()
        self.entrega("fix/9-acento", 13, {"src/b.py": "a\n"})
        primeira = self.preenche()
        antes = self.linhas()
        segunda = self.preenche()
        self.assertIn("gravadas agora: 2 | já no histórico: 0", primeira.saida)
        self.assertIn("gravadas agora: 0 | já no histórico: 2", segunda.saida)
        self.assertEqual(self.linhas(), antes)
        self.assertEqual(sorted(x["branch"] for x in antes), [BRANCH, "fix/9-acento"])

    def test_sem_transcricao_o_consumo_fica_nao_medido_e_nao_zero(self):
        self.entrega()
        r = self.preenche()
        (linha,) = self.linhas()
        self.assertEqual(linha["nao_medido"], ["consumo"])
        for campo in ("usd", "ativo_min", "espera_dev_min", "corrido_min", "modelos", "versoes_plugin", "avaliado_em"):
            self.assertIsNone(linha[campo], campo)
        self.assertIn("consumo não medido", r.saida)
        self.assertIn("sem consumo (transcrição ausente): 1", r.saida)
        self.assertEqual(linha["tamanho"]["origem"], "merge")

    def test_com_transcricao_avalia_a_tarefa_e_grava_o_consumo(self):
        self.entrega()
        self.conversa()
        self.preenche()
        (linha,) = self.linhas()
        self.assertEqual(linha["nao_medido"], [])
        # 3 respostas de 1000 tokens de saída, a US$ 20 por milhão
        self.assertEqual((linha["usd"], linha["ativo_min"], linha["modelos"]), (0.06, 2.0, ["claude-opus-5-5"]))
        self.assertEqual(linha["tamanho"]["origem"], "merge")
        avaliadas = (self.casa / ".gateflow/evaluations.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(avaliadas[0])["avaliado_em"], linha["avaliado_em"])

    def test_aproveita_a_avaliacao_que_ja_existe_sem_a_transcricao(self):
        self.entrega()
        avaliacao = {"tipo": "branch", "chave": f"{BRANCH}|||{self.projeto()}", "modelos": ["claude-opus-5-5"],
                     "versoes_plugin": ["0.9.0"], "avaliado_em": "2026-03-11T10:00:00-03:00", "corrido_min": 50.0,
                     "total": {"usd": 4.5, "ativo_min": 30.0, "espera_dev_min": 5.0}}
        # a de outro projeto e a cortada por --ate não são a tarefa
        outras = [{**avaliacao, "chave": f"{BRANCH}|||/outro/projeto", "total": {"usd": 99}},
                  {**avaliacao, "chave": f"{avaliacao['chave']}|ate=2026-03-10T10:00", "total": {"usd": 98}}]
        destino = self.casa / ".gateflow/evaluations.jsonl"
        destino.parent.mkdir()
        destino.write_text("".join(json.dumps(x) + "\n" for x in (avaliacao, *outras)), encoding="utf-8")
        self.preenche()
        (linha,) = self.linhas()
        self.assertEqual((linha["usd"], linha["ativo_min"], linha["espera_dev_min"], linha["corrido_min"]),
                         (4.5, 30.0, 5.0, 50.0))
        self.assertEqual((linha["versoes_plugin"], linha["avaliado_em"], linha["nao_medido"]),
                         (["0.9.0"], "2026-03-11T10:00:00-03:00", []))
        self.assertEqual(len(destino.read_text(encoding="utf-8").splitlines()), 3)

    def test_fora_de_repositorio_para(self):
        r = self.roda("historico.py", "--projeto", self.casa)
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("fora de um repositório", r.saida)


class Epic(Historico):
    def setUp(self):
        Caso.setUp(self)
        self.raiz = self.repo(origem=True)

    def entrega(self, *args, **kwargs):
        merge = super().entrega(*args, **kwargs)
        self.git("push", "-q", "origin", "develop", cwd=self.raiz)
        return merge

    def test_o_epic_e_a_issue_pai(self):
        self.entrega()
        self.gh["api graphql"] = PAI
        r = self.preenche()
        (linha,) = self.linhas()
        self.assertEqual((linha["epic"], linha["nao_medido"]), (3, ["consumo"]))
        self.assertIn("n=7", self.chamadas_gh[0])
        self.assertIn("epic #3", r.saida)

    def test_issue_sem_pai_nao_tem_epic(self):
        self.entrega()
        self.gh["api graphql"] = {"data": {"repository": {"issue": {"parent": None}}}}
        self.preenche()
        (linha,) = self.linhas()
        self.assertEqual((linha["epic"], linha["nao_medido"]), (None, ["consumo"]))

    def test_sem_resposta_do_github_o_epic_fica_nao_medido_e_e_tentado_de_novo(self):
        self.entrega()
        r = self.preenche()
        (linha,) = self.linhas()
        self.assertEqual((linha["epic"], linha["nao_medido"]), (None, ["consumo", "epic"]))
        self.assertIn("epic não medido", r.saida)
        self.gh["api graphql"] = PAI
        self.preenche()
        (linha,) = self.linhas()
        self.assertEqual((linha["epic"], linha["nao_medido"]), (3, ["consumo"]))

    def test_branch_sem_numero_de_issue_nao_consulta(self):
        self.entrega("chore/versao-1.2.0", 14, {"CHANGELOG.md": "a\n"})
        self.preenche()
        (linha,) = self.linhas()
        self.assertEqual((linha["issue"], linha["epic"], linha["nao_medido"]), (None, None, ["consumo"]))
        self.assertEqual(self.chamadas_gh, [])


class NoSalva(Historico):
    """O `evaluate.py --salva` de uma branch grava a linha da tarefa."""

    def salva(self, *extra):
        # processo à parte: o evaluate.py importa os vizinhos pela pasta do script
        r = subprocess.run([sys.executable, str(TOOLS / "evaluate.py"), "--branch", BRANCH, "--projeto",
                            str(self.raiz), *extra, "--salva"], cwd=self.tmp, capture_output=True, text=True,
                           encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        return Resultado(r.returncode, r.stdout)

    def test_tarefa_ainda_sem_merge_entra_pelo_diff_da_branch(self):
        self.branch()
        # a base andou depois de a branch sair: o que entrou nela não é da tarefa
        self.escreve(self.raiz, "src/outra.py", "a\nb\nc\nd\n")
        self.commita(self.raiz, "outra tarefa")
        self.conversa()
        r = self.salva()
        (linha,) = self.linhas()
        medido = linha["tamanho"]
        self.assertEqual((medido["origem"], medido["arquivos"], medido["evidencia_arquivos"]), ("branch", 5, 1))
        self.assertEqual(medido["codigo"], {"arquivos": 2, "adicionadas": 3, "removidas": 0})
        self.assertEqual((linha["usd"], linha["modelos"], linha["versoes_plugin"], linha["nao_medido"]),
                         (0.06, ["claude-opus-5-5"], ["desconhecida"], []))
        self.assertEqual((linha["prs"], linha["datas"]["merge"], linha["issue"]), ([], None, 7))
        self.assertIn("Histórico da tarefa (~/.gateflow/historico.jsonl): feat/7-busca: código +3 −0", r.saida)
        self.assertIn("pelo diff da branch; US$ 0.06, 2 min ativos", r.saida)

    def test_depois_do_merge_o_preenchimento_troca_a_linha_pela_do_merge(self):
        self.branch()
        self.conversa()
        self.salva()
        self.git("merge", "-q", "--no-ff", "-m", f"Merge pull request #12 from dono/{BRANCH}", BRANCH, cwd=self.raiz)
        self.preenche()
        (linha,) = self.linhas()
        self.assertEqual((linha["tamanho"]["origem"], linha["prs"], linha["usd"]), ("merge", [12], 0.06))

    def test_branch_ja_na_base_sem_merge_de_pr_fica_sem_tamanho(self):
        self.branch()
        self.git("merge", "-q", "--ff-only", BRANCH, cwd=self.raiz)
        self.conversa()
        r = self.salva()
        (linha,) = self.linhas()
        self.assertEqual((linha["tamanho"], linha["nao_medido"]), (None, ["tamanho"]))
        self.assertEqual(linha["datas"], {"primeiro_commit": None, "ultimo_commit": None, "merge": None})
        self.assertIn("tamanho não medido; US$ 0.06", r.saida)

    def test_medida_que_a_tarefa_ja_tinha_nao_se_perde_na_reavaliacao(self):
        self.branch()
        self.conversa()
        self.salva()
        # a branch entrou na base sem merge de PR: a reavaliação já não acha o diff dela
        self.git("merge", "-q", "--ff-only", BRANCH, cwd=self.raiz)
        self.salva()
        (linha,) = self.linhas()
        self.assertEqual((linha["tamanho"]["origem"], linha["tamanho"]["arquivos"], linha["nao_medido"]),
                         ("branch", 5, []))
        self.assertIsNotNone(linha["datas"]["primeiro_commit"])

    def test_recorte_cortado_nao_entra_no_historico(self):
        self.branch()
        self.conversa()
        r = self.salva("--ate", "2026-03-10T23:59")
        self.assertEqual(self.linhas(), [])
        self.assertNotIn("Histórico da tarefa", r.saida)


if __name__ == "__main__":
    unittest.main()
