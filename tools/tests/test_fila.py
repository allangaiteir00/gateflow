import json
import os
import re
import time
import unittest
from datetime import datetime, timedelta, timezone

from apoio import Caso

URL = "https://exemplo.invalid/o/r"
FORA = "https://fora.invalid"
ANTIGO = "2026-01-10T12:00:00Z"


class CasoFila(Caso):
    """Repositório com remoto local; o GitHub é inventado em `self.issues` e `self.prs`."""

    def setUp(self):
        super().setUp()
        self.raiz = self.repo(origem=True)
        self.issues = {}
        self.prs = []
        self.por_pagina = 50
        self.gh["api graphql"] = self.responde

    def responde(self, pedido):
        consulta = next(a for a in pedido if a.startswith("query="))
        nos = list(self.issues.values()) if "issues(first" in consulta else self.prs
        inicio = next((int(a.removeprefix("cursor=")) for a in pedido if a.startswith("cursor=")), 0)
        fim = inicio + self.por_pagina
        pagina = {"pageInfo": {"hasNextPage": fim < len(nos), "endCursor": str(fim)}, "nodes": nos[inicio:fim]}
        return {"data": {"repository": {"nameWithOwner": "o/r", "pagina": pagina}}}

    def issue(self, n, corpo="", aberta=True, subs=(), nativos=()):
        def vizinhas(numeros):
            # a de outro repositório vem como (repositório, número, estado)
            return {"nodes": [
                {"number": v, "state": "OPEN", "url": f"{URL}/issues/{v}", "repository": {"nameWithOwner": "o/r"}}
                if isinstance(v, int) else
                {"number": v[1], "state": v[2], "url": f"{FORA}/{v[0]}/issues/{v[1]}",
                 "repository": {"nameWithOwner": v[0]}}
                for v in numeros]}

        self.issues[n] = {"number": n, "title": f"tarefa {n}", "state": "OPEN" if aberta else "CLOSED",
                          "url": f"{URL}/issues/{n}", "body": corpo, "subIssues": vizinhas(subs),
                          "blockedBy": vizinhas(nativos)}

    def epic(self, n, *subs):
        self.issue(n, subs=subs)
        for s in subs:
            if isinstance(s, int) and s not in self.issues:
                self.issue(s)

    def pr(self, n, corpo="", estado="MERGED", base="develop", cabeca=None, ponta="0" * 40, fork=False,
           quando=ANTIGO, ci="SUCCESS"):
        commit = {"oid": "1" * 40, "url": f"{URL}/commit/{n}",
                  "statusCheckRollup": {"state": ci} if ci else None}
        self.prs.append({"number": n, "state": estado, "url": f"{URL}/pull/{n}", "body": corpo,
                         "baseRefName": base, "headRefName": cabeca or f"outra-{n}x", "headRefOid": ponta,
                         "isCrossRepository": fork, "mergedAt": quando if estado == "MERGED" else None,
                         "mergeCommit": commit if estado == "MERGED" else None})

    def fila(self, *args, cwd=None):
        return self.roda("fila.py", *args, cwd=cwd or self.raiz)

    def ok(self, *args, cwd=None):
        r = self.fila(*args, cwd=cwd)
        self.assertEqual(r.codigo, 0, r.saida)
        return r.saida

    def recusa(self, trecho, *args, codigo=1):
        r = self.fila(*args)
        self.assertEqual(r.codigo, codigo, r.saida)
        self.assertIn(trecho, r.saida)

    def linha(self, saida, n):
        """A única linha de estado da tarefa pendente."""
        achadas = re.findall(rf"(?m)^(?:pronta|em andamento|esperando) #{n} .*$", saida)
        self.assertEqual(len(achadas), 1, saida)
        return achadas[0]

    def prontas(self, saida):
        return [int(n) for n in re.findall(r"(?m)^pronta #(\d+)", saida)]

    def pendencias(self, saida):
        return re.findall(r"(?m)^pendência: .*$", saida)

    def branch(self, nome, mensagem="trabalho", arquivo=None, envia=True):
        """Branch com um commit a partir da posição atual; volta para a develop."""
        self.git("switch", "-q", "-c", nome, cwd=self.raiz)
        arquivo = arquivo or nome.replace("/", "-") + ".txt"
        self.escreve(self.raiz, arquivo, mensagem)
        sha = self.commita(self.raiz, mensagem)
        if envia:
            self.git("push", "-q", "origin", nome, cwd=self.raiz)
        self.git("switch", "-q", "develop", cwd=self.raiz)
        return sha

    def mais_um(self, nome, mensagem, envia=True):
        self.git("switch", "-q", nome, cwd=self.raiz)
        self.escreve(self.raiz, mensagem.replace(" ", "-") + ".txt", mensagem)
        sha = self.commita(self.raiz, mensagem)
        if envia:
            self.git("push", "-q", "origin", nome, cwd=self.raiz)
        self.git("switch", "-q", "develop", cwd=self.raiz)
        return sha

    def mergeia(self, nome):
        self.git("merge", "-q", "--no-ff", "-m", f"merge {nome}", nome, cwd=self.raiz)
        self.git("push", "-q", "origin", "develop", cwd=self.raiz)


class Escopo(CasoFila):
    def test_sem_escopo_lista_so_os_epics_com_pendencia(self):
        self.epic(1, 2, 3)
        self.epic(4, 5)
        self.pr(50, "Closes #5")
        self.issue(6)
        for args in ((), ("epics",)):
            saida = self.ok(*args)
            self.assertIn("#1 · 2 pendentes, 2 prontas · tarefa 1", saida)
            self.assertNotIn("#4", saida)
            self.assertIn("tarefas soltas pendentes: 1", saida)
            for tarefa in ("tarefa 2", "tarefa 3", "tarefa 6"):
                self.assertNotIn(tarefa, saida)

    def test_epics_conta_so_as_prontas(self):
        self.epic(1, 2, 3, 4)
        self.issue(3, "- **Bloqueada por:** #2.")
        self.branch("feat/4-algo")
        self.assertIn("#1 · 3 pendentes, 1 prontas", self.ok())

    def test_com_escopo_gravado_o_comando_vazio_mostra_o_estado(self):
        self.epic(1, 2)
        self.epic(3, 4)
        self.ok("escopo", "1")
        saida = self.ok()
        self.assertIn("Fila de #1 · base develop", saida)
        self.assertNotIn("#4", saida)
        self.assertIn("#3 · 1 pendentes", self.ok("epics"))

    def test_epics_e_soltas_juntos_com_epic_dentro_de_epic(self):
        self.epic(2, 3)
        self.issue(1, subs=(2,))
        self.issue(9)
        saida = self.ok("escopo", "1", "#9")
        self.assertEqual(self.prontas(saida), [3, 9])
        self.assertNotRegex(saida, r"(?m)^\w+ #[12] ")

    def test_dez_tarefas_em_quinze_linhas_cada_uma_uma_vez_sem_o_corpo(self):
        self.epic(1, *range(2, 12))
        for n in range(2, 12):
            self.issue(n, "CORPO-DA-ISSUE " * 40)
        self.issue(3, "CORPO-DA-ISSUE\n- **Bloqueada por:** #2.")
        self.branch("feat/4-algo")
        self.pr(50, "Closes #5\n\n## Pendências\n\nNenhuma")
        saida = self.ok("escopo", "1")
        sem_pendencias = [x for x in saida.splitlines() if not x.startswith("pendência:")]
        self.assertLessEqual(len(sem_pendencias), 15, saida)
        self.assertNotIn("CORPO-DA-ISSUE", saida)
        for n in (2, 3, 4, 6, 7, 8, 9, 10, 11):
            self.linha(saida, n)
        self.assertIn("entregues: concluídas #5", saida)
        self.assertNotRegex(saida, r"(?m)^(?:pronta|em andamento|esperando) #5 ")

    def test_paginas_da_consulta(self):
        self.por_pagina = 1
        self.epic(1, 2, 3)
        self.pr(50, "Closes #2")
        self.pr(51, "Closes #3")
        self.assertIn("Fila concluída", self.ok("escopo", "1"))

    def test_numero_desconhecido_nao_grava_escopo(self):
        self.epic(1, 2)
        self.recusa("#7 não é issue", "escopo", "1", "7")
        self.assertIn("Epics com pendência", self.ok())


class Entregue(CasoFila):
    def test_so_pr_mergeada_na_base_com_closes(self):
        self.epic(1, *range(2, 10))
        self.pr(50, "Closes #2")
        self.pr(51, "fixes #3 e Resolves #4")
        self.pr(52, "Closes #5", base="main")
        self.pr(53, "Use `Closes #6` na PR.")
        self.pr(54, "```\nCloses #7\n```")
        self.pr(55, "<!-- Closes #8 -->")
        self.pr(56, "Parte da #9")
        saida = self.ok("escopo", "1", "--limite", "9")
        self.assertEqual(self.prontas(saida), [5, 6, 7, 8, 9])
        self.assertIn("entregues: concluídas #2, #3, #4", saida)

    def test_base_informada(self):
        self.epic(1, 2)
        self.pr(52, "Closes #2", base="main")
        self.git("push", "-q", "origin", "develop:main", cwd=self.raiz)
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [2])
        for args in (("--base", "main"), ("--base", "main", "escopo", "1"), ("escopo", "1", "--base", "main")):
            self.assertIn("Fila concluída", self.ok(*args))


class Bloqueio(CasoFila):
    def test_espera_o_bloqueio_ate_ele_ser_entregue(self):
        self.epic(1, 2, 3)
        self.issue(3, "- **Bloqueada por:** #2.")
        saida = self.ok("escopo", "1")
        self.assertIn("espera #2", self.linha(saida, 3))
        self.pr(50, "Closes #2")
        self.assertEqual(self.prontas(self.ok()), [3])

    def test_bloqueio_fora_da_fila_ate_o_sim(self):
        self.epic(1, 2)
        self.issue(2, "- **Bloqueada por:** #9.")
        self.issue(9)
        self.assertIn("esperando #9, fora da fila", self.linha(self.ok("escopo", "1"), 2))
        saida = self.ok("inclui", "9") + self.ok()
        self.assertIn("espera #9", self.linha(saida, 2))
        self.assertEqual(self.prontas(saida), [9])

    def test_fechada_sem_pr_mergeada_e_mostrada_com_link(self):
        self.epic(1, 2)
        self.issue(2, "- **Bloqueada por:** #9.")
        self.issue(9, aberta=False)
        saida = self.ok("escopo", "1")
        self.assertIn(f"#9 fechada sem PR mergeada na develop: {URL}/issues/9", self.linha(saida, 2))
        self.pr(50, "Closes #9")
        self.assertEqual(self.prontas(self.ok()), [2])

    def test_dependencia_nativa_soma_ao_texto(self):
        self.epic(1, 2, 3, 4)
        self.issue(4, "- **Bloqueada por:** #2.", nativos=(3,))
        self.assertIn("espera #2, #3", self.linha(self.ok("escopo", "1"), 4))
        self.pr(50, "Closes #2\nCloses #3")
        self.assertEqual(self.prontas(self.ok()), [4])

    def test_bloqueio_por_epic_solta_quando_as_tarefas_dele_saem(self):
        self.epic(1, 2)
        self.epic(5, 6, 7)
        self.issue(2, "- **Bloqueada por:** #5.")
        self.assertIn("esperando #5, fora da fila", self.linha(self.ok("escopo", "1"), 2))
        self.assertIn("espera #5", self.linha(self.ok("escopo", "1", "5"), 2))
        self.pr(50, "Closes #6")
        self.assertIn("espera #5", self.linha(self.ok(), 2))
        self.pr(51, "Closes #7")
        self.assertEqual(self.prontas(self.ok()), [2])

    def test_epic_que_bloqueia_com_tarefa_fechada_sem_entrega(self):
        self.epic(1, 2)
        self.epic(5, 6)
        self.issue(2, "- **Bloqueada por:** #5.")
        self.issue(6, aberta=False)
        linha = self.linha(self.ok("escopo", "1", "5"), 2)
        self.assertIn(f"#6 fechada sem PR mergeada na develop: {URL}/issues/6", linha)

    def test_bloqueio_de_outro_repositorio_segura_enquanto_aberto(self):
        self.epic(1, 2)
        self.issue(2, nativos=(("x/y", 2, "OPEN"),))
        linha = self.linha(self.ok("escopo", "1"), 2)
        self.assertIn(f"espera x/y#2: {FORA}/x/y/issues/2, de outro repositório", linha)
        self.issue(2, nativos=(("x/y", 2, "CLOSED"),))
        self.assertEqual(self.prontas(self.ok()), [2])

    def test_sub_issue_de_outro_repositorio_aparece_e_nao_deixa_concluir(self):
        self.issue(2, aberta=False)
        self.pr(50, "Closes #2")
        self.epic(1, 2, ("x/y", 8, "OPEN"))
        self.epic(3, ("x/y", 9, "OPEN"))
        self.issue(4, "- **Bloqueada por:** #1.")
        saida = self.ok()
        self.assertIn("#1 · 0 pendentes, 0 prontas, 1 em outro repositório", saida)
        self.assertIn("#3 · 0 pendentes, 0 prontas, 1 em outro repositório", saida)
        self.assertIn("tarefas soltas pendentes: 1", saida)
        saida = self.ok("escopo", "1")
        self.assertIn(f"fora deste repositório, sub-issue do #1: x/y#8: {FORA}/x/y/issues/8", saida)
        self.assertNotIn("Fila concluída", saida)
        self.assertIn("esperando #1, fora da fila", self.linha(self.ok("escopo", "4"), 4))
        self.epic(1, 2, ("x/y", 8, "CLOSED"))
        self.assertEqual(self.prontas(self.ok()), [4])
        saida = self.ok("escopo", "1")
        self.assertIn("Fila concluída", saida)
        self.assertNotIn("fora deste repositório", saida)

    def test_bloqueio_que_nao_existe(self):
        self.epic(1, 2)
        self.issue(2, "- **Bloqueada por:** #77.")
        self.assertIn("espera #77, que não é issue", self.linha(self.ok("escopo", "1"), 2))


class Linhas(CasoFila):
    def corpos(self, *corpos):
        numeros = range(100, 100 + len(corpos))
        self.epic(1, *numeros)
        for n, corpo in zip(numeros, corpos, strict=True):
            self.issue(n, corpo)
        for n in (10, 12, 15):
            self.issue(n, aberta=False)
            self.pr(n + 500, f"Closes #{n}")
        return numeros, self.ok("escopo", "1", "--limite", "99")

    def test_linhas_legiveis(self):
        numeros, saida = self.corpos(
            "## Dependências\n\n- **Bloqueada por:** nada, pode começar já.\n- **Evitar ao mesmo tempo:** nada.",
            "- **Bloqueada por:** nenhuma.",
            "- **Bloqueada por:** #10.\n- **Evitar ao mesmo tempo que**: nada",
            "- **Bloqueada por:** #10, #12 e #15.",
            "- **Bloqueada por:** #10 (usa o formato (do registro), com a #99); #12 (mexe em `a.md`, `## X`).",
            "* **Bloqueada por:** #10, e #12.\r\n\r\nTexto depois.",
            "```\nBloqueada por: o que for\n```\n<!--\n- Bloqueada por: x\n-->\nSem dependência.",
            "- **Bloqueada por:** #10.\n- **Para concluir:** o dev no app.",
        )
        # a ordem é a da prioridade, que tem os testes dela
        self.assertEqual(sorted(self.prontas(saida)), list(numeros), saida)

    def test_outro_formato_de_linha_e_visto_e_nao_libera(self):
        numeros, saida = self.corpos(
            "1. **Bloqueada por:** #10",
            "> - **Bloqueada por:** #10",
            "- [ ] **Bloqueada por:** #10",
            "- [x] Bloqueada por #10",
            "## Bloqueada por\n\n- #10",
            "| Bloqueada por | #10 |",
            "- __Bloqueada por:__ #10",
            "- **Bloqueado por** #10",
        )
        self.assertEqual(self.prontas(saida), [], saida)
        for n in numeros:
            self.assertIn('linha "Bloqueada por" ilegível', self.linha(saida, n))

    def test_bloqueado_no_masculino_e_lido(self):
        numeros, saida = self.corpos("- **Bloqueado por:** #10.", "Texto sobre o que foi bloqueado.")
        self.assertEqual(self.prontas(saida), list(numeros), saida)

    def test_linha_ilegivel_nao_libera_nem_adivinha(self):
        numeros, saida = self.corpos(
            "- **Bloqueada por:** nada para o piloto; a PR espera a #10.",
            "- **Bloqueada por:**",
            "Bloqueada por #10",
            "- **Bloqueada por:** #10.\n- **Bloqueada por:** #12.",
            "- **Bloqueada por:** #10,\n  #12.",
            "- **Bloqueada por:** #10\ne também a #12",
            "- **Bloqueada por:** #10 #12",
            "**Bloqueada por:** #10",
            "- **Evitar ao mesmo tempo:** a #10, se der.",
        )
        self.assertEqual(self.prontas(saida), [], saida)
        for n in numeros:
            linha = self.linha(saida, n)
            rotulo = "Evitar ao mesmo tempo" if n == numeros[-1] else "Bloqueada por"
            self.assertIn(f'linha "{rotulo}" ilegível: {URL}/issues/{n}', linha)
            self.assertNotRegex(linha, r"espera #|esperando #\d+, fora")


class Conflito(CasoFila):
    def test_vale_nos_dois_sentidos(self):
        for declara in (2, 3):
            with self.subTest(declara=declara):
                self.issues.clear()
                self.epic(1, 2, 3)
                self.issue(declara, f"- **Evitar ao mesmo tempo:** #{5 - declara}.")
                for andando, parada in ((2, 3), (3, 2)):
                    self.issue(9)
                    self.ok("escopo", "1")
                    self.ok("abriu", str(andando))
                    saida = self.ok()
                    self.assertIn(f"evitar junto de #{andando}, em andamento", self.linha(saida, parada))
                    self.ok("libera", str(andando))

    def test_linha_ilegivel_aparece_na_tarefa_em_andamento(self):
        self.epic(1, 2, 3)
        self.issue(2, "- **Evitar ao mesmo tempo:** a outra.")
        self.branch("feat/2-algo")
        self.branch("feat/3-algo")
        saida = self.ok("escopo", "1")
        self.assertIn(f'linha "Evitar ao mesmo tempo" ilegível: {URL}/issues/2', self.linha(saida, 2))
        self.assertNotIn("ilegível", self.linha(saida, 3))

    def test_sem_conflito_as_duas_saem(self):
        self.epic(1, 2, 3)
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [2, 3])

    def test_entre_duas_prontas_so_a_primeira(self):
        self.epic(1, 2, 3, 4)
        self.issue(3, "- **Evitar ao mesmo tempo:** #2.")
        saida = self.ok("escopo", "1")
        self.assertEqual(self.prontas(saida), [2, 4])
        self.assertIn("evitar junto de #2, que vem antes", self.linha(saida, 3))

    def test_em_andamento_fora_da_fila_tambem_segura(self):
        self.epic(1, 2)
        self.issue(2, "- **Evitar ao mesmo tempo:** #9.")
        self.issue(9)
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [2])
        self.branch("feat/9-algo")
        self.assertIn("evitar junto de #9", self.linha(self.ok(), 2))


class Limite(CasoFila):
    def test_padrao_cinco_e_ajustavel(self):
        self.epic(1, *range(2, 9))
        saida = self.ok("escopo", "1")
        self.assertEqual(self.prontas(saida), [2, 3, 4, 5, 6])
        self.assertIn("limite de 5 sessões", self.linha(saida, 7))
        self.ok("limite", "7")
        self.assertEqual(len(self.prontas(self.ok())), 7)
        self.assertEqual(self.prontas(self.ok("escopo", "1", "--limite", "2")), [2, 3])

    def test_o_que_esta_em_andamento_ocupa_vaga(self):
        self.epic(1, 2, 3, 4)
        self.ok("escopo", "1", "--limite", "2")
        self.branch("feat/4-algo")
        saida = self.ok()
        self.assertIn("1 de 2 em andamento", saida)
        self.assertEqual(self.prontas(saida), [2])

    def test_sessao_registrada_ocupa_vaga_mesmo_fora_do_escopo(self):
        self.epic(1, 2)
        self.epic(3, 4)
        self.ok("escopo", "1", "--limite", "1")
        self.ok("abriu", "2")
        saida = self.ok("escopo", "3")
        self.assertIn("1 de 1 em andamento", saida)
        self.assertIn("limite de 1 sessões", self.linha(saida, 4))

    def test_limite_zero(self):
        self.recusa("o limite começa em 1", "limite", "0", codigo=2)


class Prioridade(CasoFila):
    def test_sem_motivo_vale_o_numero(self):
        self.epic(1, 5, 3, 4)
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [3, 4, 5])

    def test_o_que_dependia_do_que_saiu_vem_primeiro(self):
        self.epic(1, 2, 3, 4, 5)
        self.issue(5, "- **Bloqueada por:** #2.")
        self.issue(4, "- **Bloqueada por:** #9.")
        self.issue(9, aberta=False)
        self.pr(50, "Closes #9", quando="2026-01-01T00:00:00Z")
        self.pr(51, "Closes #2", quando="2026-01-02T00:00:00Z")
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [5, 3, 4])

    def test_para_concluir_cumprido_que_destrava_vem_antes(self):
        self.epic(1, 3, 4, 5, 6, 7, 8)
        self.issue(4, "- **Para concluir:** nada.")
        self.issue(5, "- **Para concluir:** #2.")
        self.issue(6, "- **Bloqueada por:** #5.")
        self.issue(7, "- **Bloqueada por:** #5.")
        self.issue(8, "- **Bloqueada por:** #4.")
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [4, 3, 5])
        self.issue(2, aberta=False)
        self.pr(50, "Closes #2")
        self.assertEqual(self.prontas(self.ok()), [5, 4, 3])

    def test_merge_sem_closes_nao_apaga_a_vez_do_que_saiu(self):
        self.epic(1, 3, 4)
        self.issue(4, "- **Bloqueada por:** #2.")
        self.issue(2, aberta=False)
        self.pr(50, "Closes #2", quando="2026-01-01T00:00:00Z")
        self.pr(51, "docs: só um acerto", quando="2026-01-02T00:00:00Z")
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [4, 3])

    def test_para_concluir_em_texto_livre_nao_conta(self):
        self.epic(1, 3, 4, 5)
        self.issue(4, "- **Para concluir:** as duas respostas do dev.")
        self.issue(5, "- **Bloqueada por:** #4.")
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [3, 4])


class Registro(CasoFila):
    def test_sub_issue_nova_so_entra_com_o_sim(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        self.epic(1, 2, 3)
        saida = self.ok()
        self.assertEqual(self.prontas(saida), [2])
        self.assertIn("nova no #1: só entra com o seu sim (inclui 3)", self.linha(saida, 3))
        self.recusa("#3 é nova no #1", "abriu", "3")
        self.ok("inclui", "3")
        self.assertEqual(self.prontas(self.ok()), [2, 3])

    def test_sub_issue_nova_em_epic_de_dentro(self):
        self.epic(2, 3)
        self.issue(1, subs=(2,))
        self.ok("escopo", "1")
        self.epic(2, 3, 4)
        self.assertIn("nova no #2", self.linha(self.ok(), 4))
        self.ok("inclui", "4")
        self.assertEqual(self.prontas(self.ok()), [3, 4])

    def test_tarefa_aberta_nao_e_oferecida_de_novo(self):
        self.epic(1, 2, 3)
        self.ok("escopo", "1")
        self.assertIn("/gateflow:start 2", self.ok("pedido", "2"))
        self.ok("abriu", "2", "--sessao", "local_abc")
        saida = self.ok()
        self.assertEqual(self.prontas(saida), [3])
        self.assertIn("sessão local_abc", self.linha(saida, 2))
        self.recusa("já tem sessão registrada", "abriu", "2")
        self.recusa("já tem sessão registrada", "pedido", "2")

    def test_o_que_abriu_recusa(self):
        self.epic(1, 2, 3, 4)
        self.issue(4, aberta=False)
        self.issue(9)
        self.recusa("sem escopo gravado", "abriu", "2")
        self.recusa("sem escopo gravado", "inclui", "2")
        self.ok("escopo", "1")
        self.pr(50, "Closes #3")
        for trecho, n in (("já foi entregue", "3"), ("está fechada", "4"), ("não está na fila", "9"),
                          ("não é issue", "77")):
            self.recusa(trecho, "abriu", n)

    def test_chat_novo_em_outro_worktree_retoma(self):
        self.epic(1, 2, 3)
        self.ok("escopo", "1", "--limite", "3")
        self.ok("abriu", "2")
        outro = self.tmp / "outro"
        self.git("worktree", "add", "-q", "--detach", str(outro), cwd=self.raiz)
        saida = self.ok(cwd=outro)
        self.assertIn("Fila de #1 · base develop · 1 de 3", saida)
        self.assertIn("sessão aberta pela fila", self.linha(saida, 2))
        self.assertTrue((self.raiz / ".git/gateflow/filas/1/fila.json").is_file())
        self.assertEqual(self.git("status", "--porcelain", cwd=self.raiz), "")

    def test_libera_branch_que_continua_existindo(self):
        self.epic(1, 2, 3)
        self.issue(3, "- **Evitar ao mesmo tempo:** #2.")
        self.ok("escopo", "1")
        sha = self.branch("claude/2-algo")
        saida = self.ok()
        self.assertIn("branch claude/2-algo", self.linha(saida, 2))
        self.assertIn("evitar junto de #2", self.linha(saida, 3))
        self.assertIn("branches mantidas: claude/2-algo", self.ok("libera", "2"))
        saida = self.ok()
        self.assertEqual(self.prontas(saida), [2])
        self.assertEqual(self.git("rev-parse", "claude/2-algo", cwd=self.raiz), sha)
        self.assertEqual(self.git("rev-parse", "origin/claude/2-algo", cwd=self.raiz), sha)
        self.recusa("#2 não está em andamento", "libera", "2")
        self.mais_um("claude/2-algo", "voltei")
        self.assertIn("branch claude/2-algo", self.linha(self.ok(), 2))

    def test_liberada_continua_solta_com_a_mesma_ponta_em_outra_referencia(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        self.branch("claude/2-algo", envia=False)
        self.ok("libera", "2")
        self.git("push", "-q", "origin", "claude/2-algo", cwd=self.raiz)
        self.assertEqual(self.prontas(self.ok()), [2])
        self.git("branch", "-q", "-D", "claude/2-algo", cwd=self.raiz)
        self.assertEqual(self.prontas(self.ok()), [2])

    def test_branch_apagada_no_remoto_deixa_de_contar(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        self.branch("feat/2-algo")
        self.git("branch", "-q", "-D", "feat/2-algo", cwd=self.raiz)
        self.assertIn("branch feat/2-algo", self.linha(self.ok(), 2))
        # apagada por outra pessoa: a referência continua no clone
        self.git("branch", "-q", "-D", "feat/2-algo", cwd=self.tmp / "origem.git")
        self.assertEqual(self.prontas(self.ok()), [2])
        self.assertTrue(self.git("rev-parse", "origin/feat/2-algo", cwd=self.raiz))

    def test_nome_de_branch_de_fork_ou_de_robo_nao_conta(self):
        self.epic(1, 2, 3, 4)
        self.pr(50, "sem closes", estado="OPEN", cabeca="feat/2-algo", fork=True)
        self.branch("dependabot/npm/lib-3")
        self.pr(51, "sobe a lib", estado="OPEN", cabeca="dependabot/npm/lib-3")
        self.branch("renovate/lib-4")
        saida = self.ok("escopo", "1")
        self.assertEqual(self.prontas(saida), [2, 3, 4])
        self.pr(52, "Closes #2", estado="OPEN", cabeca="outra", fork=True)
        self.assertIn(f"PR {URL}/pull/52", self.linha(self.ok(), 2))

    def test_comando_grava_sobre_o_que_outro_gravou_enquanto_ele_lia(self):
        self.epic(1, 2, 3)
        self.ok("escopo", "1")
        arquivo = self.raiz / ".git/gateflow/filas/1/fila.json"

        def outro_grava_no_meio(pedido):
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            dados["abertas"]["3"] = "outro_chat"
            arquivo.write_text(json.dumps(dados), encoding="utf-8")
            return self.responde(pedido)

        self.gh["api graphql"] = outro_grava_no_meio
        self.ok("abriu", "2")
        abertas = json.loads(arquivo.read_text(encoding="utf-8"))["abertas"]
        self.assertEqual(abertas, {"2": "", "3": "outro_chat"})

    def test_trava_de_outro_comando(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        trava = self.escreve(self.raiz, ".git/gateflow/filas/1/fila.trava", "")
        for args in (("abriu", "2"), ("limite", "3")):
            self.recusa("registro travado", *args, codigo=2)
        self.assertEqual(self.prontas(self.ok()), [2])
        trava.unlink()
        self.ok("abriu", "2")
        self.assertFalse(trava.exists())

    def test_base_do_escopo_vale_nos_outros_comandos(self):
        self.epic(1, 2, 3)
        self.pr(52, "Closes #2", base="main")
        self.git("push", "-q", "origin", "develop:main", cwd=self.raiz)
        self.ok("escopo", "1", "--base", "main")
        self.assertIn("base main", self.ok())
        self.assertIn("`origin/main`", self.ok("pedido", "3"))
        self.recusa("#2 já foi entregue", "abriu", "2")
        self.assertIn("base develop", self.ok("escopo", "1"))
        self.assertIn("base develop", self.ok())

    def test_libera_registro_de_sessao(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        self.ok("abriu", "2")
        self.ok("libera", "2")
        self.assertEqual(self.prontas(self.ok()), [2])
        self.ok("abriu", "2")

    def test_nao_libera_com_pr_aberta(self):
        self.epic(1, 2, 3)
        self.ok("escopo", "1")
        self.pr(50, "Closes #2", estado="OPEN")
        self.pr(51, "sem closes", estado="OPEN", cabeca="feat/3-algo")
        saida = self.ok()
        for n, pr in ((2, 50), (3, 51)):
            self.assertIn(f"PR {URL}/pull/{pr}", self.linha(saida, n))
            self.recusa("tem PR aberta", "libera", str(n))

    def test_branch_com_outro_numero_nao_conta(self):
        self.epic(1, 2)
        self.branch("feat/12-algo")
        self.branch("release/1.2.0")
        self.assertEqual(self.prontas(self.ok("escopo", "1")), [2])

    def test_pedido_so_da_tarefa_pronta(self):
        self.epic(1, 2, 3, 4)
        self.issue(3, "- **Bloqueada por:** #2.")
        self.issue(9)
        self.recusa("sem escopo gravado", "pedido", "2")
        self.ok("escopo", "1")
        self.branch("feat/4-algo")
        self.recusa("#3 não está pronta: espera #2", "pedido", "3")
        self.recusa("#4 não está pronta: branch feat/4-algo", "pedido", "4")
        self.recusa("#9 não está na fila", "pedido", "9")
        self.assertIn("/gateflow:start 2", self.ok("pedido", "2"))

    def test_pedido(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        saida = self.ok("pedido", "2")
        for trecho in ("/gateflow:start 2", "`origin/develop` atualizada", "já está num worktree próprio",
                       "contra a `develop`", "`Closes #2`", "`## Pendências`"):
            self.assertIn(trecho, saida)
        self.assertNotIn("pr_guide", saida)
        self.escreve(self.raiz, "docs/conventions/pr_guide.md", "regras")
        self.assertIn("(docs/conventions/pr_guide.md)", self.ok("pedido", "2"))


class Ci(CasoFila):
    def entrega(self, **pr):
        self.epic(1, 2)
        self.issue(2, aberta=False)
        self.pr(50, "Closes #2", **pr)
        return self.ok("escopo", "1")

    def test_verde_conclui(self):
        saida = self.entrega()
        self.assertEqual(self.pendencias(saida), [])
        self.assertIn("Fila concluída", saida)

    def test_vermelho(self):
        for estado in ("FAILURE", "ERROR"):
            with self.subTest(estado=estado):
                self.prs.clear()
                saida = self.entrega(ci=estado)
                self.assertEqual(self.pendencias(saida),
                                 [f"pendência: CI vermelho · #2 · no merge da PR #50 · {URL}/commit/50"])
                self.assertIn("entregues: com pendência #2", saida)
                self.assertNotIn("Fila concluída", saida)

    def test_rodando(self):
        saida = self.entrega(ci="PENDING")
        self.assertIn("espera · #2 · CI rodando", self.pendencias(saida)[0])
        self.assertNotIn("Fila concluída", saida)

    def test_sem_resultado_ainda_logo_depois_do_merge(self):
        self.issue(9, aberta=False)
        self.pr(40, "Closes #9")
        agora = datetime.now(timezone.utc)
        saida = self.entrega(ci=None, quando=agora.isoformat())
        self.assertIn("CI rodando", self.pendencias(saida)[0])
        self.prs[-1]["mergedAt"] = (agora - timedelta(hours=1)).isoformat()
        self.assertEqual(self.pendencias(self.ok()), [])

    def test_base_sem_ci_e_dita_e_nao_e_pendencia(self):
        saida = self.entrega(ci=None, quando=datetime.now(timezone.utc).isoformat())
        self.assertIn("sem CI na develop", saida)
        self.assertEqual(self.pendencias(saida), [])
        self.assertIn("Fila concluída", saida)

    def test_ci_vermelho_so_pende_na_tarefa_sem_merge_mais_novo(self):
        self.epic(1, 2, 3)
        self.pr(49, "Closes #2\nCloses #3", ci="FAILURE", quando="2026-01-01T00:00:00Z")
        self.pr(50, "Closes #2", quando="2026-01-02T00:00:00Z")
        saida = self.ok("escopo", "1")
        self.assertEqual(self.pendencias(saida),
                         [f"pendência: CI vermelho · #3 · no merge da PR #49 · {URL}/commit/49"])
        self.assertIn("entregues: com pendência #3; concluídas #2", saida)

    def test_vale_o_ultimo_merge_da_tarefa(self):
        self.pr(49, "Closes #2", ci="FAILURE", quando="2026-01-01T00:00:00Z")
        saida = self.entrega()
        self.assertEqual(self.pendencias(saida), [])


class CommitFora(CasoFila):
    def setUp(self):
        super().setUp()
        self.epic(1, 2)
        self.issue(2, aberta=False)

    def entrega(self, ponta, **pr):
        self.pr(50, "Closes #2", cabeca="feat/2-x", ponta=ponta, **pr)

    def test_commit_depois_do_merge(self):
        ponta = self.branch("feat/2-x")
        self.mergeia("feat/2-x")
        self.entrega(ponta)
        self.assertIn("Fila concluída", self.ok("escopo", "1"))
        sha = self.mais_um("feat/2-x", "ficou de fora")
        saida = self.ok()
        self.assertEqual(self.pendencias(saida), [
            f'pendência: commit fora da base · #2 · {sha[:7]} "ficou de fora" em feat/2-x · {URL}/pull/50'])
        self.assertNotIn("Fila concluída", saida)

    def test_commit_so_local_e_contagem(self):
        ponta = self.branch("feat/2-x")
        self.mergeia("feat/2-x")
        self.entrega(ponta)
        self.mais_um("feat/2-x", "um", envia=False)
        self.mais_um("feat/2-x", "dois", envia=False)
        (linha,) = self.pendencias(self.ok("escopo", "1"))
        self.assertIn('"um" e mais 1 em feat/2-x', linha)

    def test_levado_por_outra_branch_nao_conta(self):
        ponta = self.branch("feat/2-x")
        self.mergeia("feat/2-x")
        self.entrega(ponta)
        sha = self.mais_um("feat/2-x", "foi por outra")
        self.branch("fix/outra", "antes", arquivo="antes.txt")
        self.git("switch", "-q", "fix/outra", cwd=self.raiz)
        self.git("cherry-pick", sha, cwd=self.raiz)
        self.git("switch", "-q", "develop", cwd=self.raiz)
        self.mergeia("fix/outra")
        self.assertIn("Fila concluída", self.ok("escopo", "1"))

    def test_merge_squash(self):
        self.branch("feat/2-x")
        ponta = self.mais_um("feat/2-x", "segundo")
        self.git("merge", "-q", "--squash", "feat/2-x", cwd=self.raiz)
        self.commita(self.raiz, "feat: tudo junto")
        self.git("push", "-q", "origin", "develop", cwd=self.raiz)
        self.entrega(ponta)
        self.assertIn("Fila concluída", self.ok("escopo", "1"))
        self.mais_um("feat/2-x", "depois do squash")
        (linha,) = self.pendencias(self.ok())
        self.assertIn('"depois do squash" em feat/2-x', linha)

    def test_branch_local_parada_antes_da_ponta_mergeada_por_squash(self):
        self.branch("feat/2-x")
        clone = self.tmp / "clone"
        self.git("clone", "-q", str(self.tmp / "origem.git"), str(clone), cwd=self.tmp)
        self.git("switch", "-q", "feat/2-x", cwd=clone)
        self.escreve(clone, "segundo.txt", "segundo")
        ponta = self.commita(clone, "segundo")
        self.git("push", "-q", "origin", "feat/2-x", cwd=clone)
        self.git("switch", "-q", "develop", cwd=clone)
        self.git("merge", "-q", "--squash", "feat/2-x", cwd=clone)
        self.commita(clone, "feat: tudo junto")
        self.git("push", "-q", "origin", "develop", cwd=clone)
        # no GitHub a ponta fica na referência da PR, mesmo com a branch apagada
        self.git("push", "-q", "origin", f"{ponta}:refs/pull/50/head", cwd=clone)
        self.git("push", "-q", "origin", "--delete", "feat/2-x", cwd=clone)
        self.entrega(ponta)
        self.assertIn("Fila concluída", self.ok("escopo", "1"))
        self.mais_um("feat/2-x", "nunca enviado", envia=False)
        (linha,) = self.pendencias(self.ok())
        self.assertIn('"trabalho" e mais 1 em feat/2-x', linha)

    def test_branch_apagada_com_pr_aberta_ou_de_fork(self):
        ponta = self.branch("feat/2-x")
        self.entrega(ponta, fork=True)
        self.mais_um("feat/2-x", "sobra")
        self.assertEqual(self.pendencias(self.ok("escopo", "1")), [])
        self.prs[0]["isCrossRepository"] = False
        self.assertEqual(len(self.pendencias(self.ok())), 1)
        self.pr(51, "outra parte", estado="OPEN", cabeca="feat/2-x")
        self.assertEqual(self.pendencias(self.ok()), [])
        self.prs.pop()
        self.git("branch", "-q", "-D", "feat/2-x", cwd=self.raiz)
        self.assertEqual(len(self.pendencias(self.ok())), 1)
        self.git("branch", "-q", "-D", "feat/2-x", cwd=self.tmp / "origem.git")
        self.assertEqual(self.pendencias(self.ok()), [])


class Abandonada(CasoFila):
    def test_tarefa_fechada_sem_entrega_aparece_e_nao_deixa_concluir(self):
        self.epic(1, 2, 3)
        self.issue(2, aberta=False)
        self.issue(3, aberta=False)
        self.pr(50, "Closes #3")
        saida = self.ok("escopo", "1")
        self.assertIn(f"fechada sem entrega #2 · {URL}/issues/2 · tarefa 2", saida)
        self.assertNotIn("fechada sem entrega #3", saida)
        self.assertNotIn("Fila concluída", saida)


class Caixas(CasoFila):
    def entrega(self, corpo):
        self.epic(1, 2)
        self.issue(2, aberta=False)
        self.prs.clear()
        self.pr(50, "Closes #2\n\n" + corpo)
        return self.ok("escopo", "1")

    def test_caixa_aberta_vira_uma_linha_com_tipo_e_link(self):
        saida = self.entrega("## Pendências\n\n- [ ] conferência · dev · abrir a tela\n"
                             "- [ ] Tarefa Sugerida · Agente · separar o módulo\n- [ ] sem formato nenhum\n\n"
                             "## Outra\n\n- [ ] decisão · dev · fora da seção\n🤖 Generated")
        self.assertEqual(self.pendencias(saida), [
            f"pendência: conferência · #2 · dev · abrir a tela · {URL}/pull/50",
            f"pendência: tarefa sugerida · #2 · agente · separar o módulo · {URL}/pull/50",
            f"pendência: sem tipo · #2 · sem formato nenhum · {URL}/pull/50"])
        self.assertNotIn("Fila concluída", saida)

    def test_marcada_nenhuma_ou_fora_do_texto_nao_pende(self):
        for corpo in ("## Pendências\n\n- [x] conferência · dev · feita · ok",
                      "## Pendências\n\nNenhuma",
                      "## Pendências\n\n- [ ] Nenhuma",
                      "## Pendências\n\n<!--\n- [ ] decisão · dev · exemplo\n-->\nNenhuma",
                      "## Pendências\n\n```\n- [ ] decisão · dev · exemplo\n```",
                      "- [ ] decisão · dev · sem a seção"):
            with self.subTest(corpo=corpo):
                self.assertIn("Fila concluída", self.entrega(corpo))

    def test_a_espera_depois_do_corte_continua_valendo(self):
        self.issue(7, aberta=False)
        longo = "medir " * 40
        self.entrega(f"## Pendências\n\n- [ ] espera · agente · {longo}· depois de #7")
        self.pr(60, "Closes #7")
        (linha,) = self.pendencias(self.ok())
        self.assertIn("…", linha)
        self.assertIn("espera cumprida (#7)", linha)

    def test_corpo_com_crlf(self):
        saida = self.entrega("## Pendências\r\n\r\n- [ ] ação do dev · dev · publicar\r\n")
        self.assertEqual(self.pendencias(saida),
                         [f"pendência: ação do dev · #2 · dev · publicar · {URL}/pull/50"])

    def test_espera_cumprida_e_avisada(self):
        corpo = "## Pendências\n\n- [ ] espera · agente · medir · depois de #7"
        self.issue(7)
        (linha,) = self.pendencias(self.entrega(corpo))
        self.assertNotIn("cumprida", linha)
        self.assertNotIn("fechada sem", linha)
        self.issue(7, aberta=False)
        (linha,) = self.pendencias(self.ok())
        self.assertIn("#7 fechada sem entrega", linha)
        self.pr(60, "Closes #7")
        (linha,) = self.pendencias(self.ok())
        self.assertIn("espera cumprida (#7)", linha)

    def test_espera_por_pr_mergeada(self):
        self.epic(1, 2)
        self.issue(2, aberta=False)
        self.pr(50, "Closes #2\n\n## Pendências\n\n- [ ] espera · agente · medir · depois de #61")
        self.pr(61, "sem closes", base="main")
        (linha,) = self.pendencias(self.ok("escopo", "1"))
        self.assertIn("espera cumprida (#61)", linha)

    def test_a_espera_vale_para_todos_os_numeros_da_lista(self):
        self.epic(1, 2)
        self.issue(2, aberta=False)
        self.pr(50, "Closes #2\n\n## Pendências\n\n- [ ] espera · agente · medir · Depois de #61, #62 e de #63")
        for n in (61, 62, 63):
            self.pr(n, "sem closes", base="main")
        (linha,) = self.pendencias(self.ok("escopo", "1"))
        for n in (61, 62, 63):
            self.assertIn(f"espera cumprida (#{n})", linha)


class SoLe(CasoFila):
    def test_o_github_so_e_consultado_e_so_o_registro_e_escrito(self):
        self.epic(1, 2, 3)
        comum = self.raiz / ".git"
        self.ok()
        self.assertFalse((comum / "gateflow").exists())
        self.ok("escopo", "1")
        antes = (comum / "gateflow/filas/1/fila.json").read_bytes()
        self.ok()
        self.ok("pedido", "2")
        self.assertEqual((comum / "gateflow/filas/1/fila.json").read_bytes(), antes)
        self.ok("abriu", "2")
        self.assertEqual([p.name for p in (comum / "gateflow").iterdir()], ["filas"])
        self.assertEqual([p.name for p in (comum / "gateflow/filas").iterdir()], ["1"])
        self.assertEqual([p.name for p in (comum / "gateflow/filas/1").iterdir()], ["fila.json"])
        self.assertEqual(self.git("status", "--porcelain", cwd=self.raiz), "")
        for pedido in self.chamadas_gh:
            self.assertEqual(pedido[:2], ["api", "graphql"])
            consulta = next(a for a in pedido if a.startswith("query="))
            self.assertTrue(consulta.startswith("query=query("), consulta)
            self.assertNotIn("mutation", consulta)

    def test_busca_o_que_esta_no_remoto(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        clone = self.tmp / "clone"
        self.git("clone", "-q", str(self.tmp / "origem.git"), str(clone), cwd=self.tmp)
        self.git("switch", "-q", "-c", "feat/2-de-fora", cwd=clone)
        self.commita(clone, "trabalho")
        self.git("push", "-q", "origin", "feat/2-de-fora", cwd=clone)
        self.assertIn("branch feat/2-de-fora", self.linha(self.ok(), 2))

    def test_falha_do_gh_ou_do_fetch_sai_com_2_sem_gravar(self):
        self.epic(1, 2)
        for resposta in (None, "não é json", {"data": {"repository": None}}):
            with self.subTest(resposta=resposta):
                self.gh["api graphql"] = resposta
                self.assertEqual(self.fila("escopo", "1").codigo, 2)
        self.gh["api graphql"] = self.responde
        self.git("remote", "set-url", "origin", str(self.tmp / "sumiu.git"), cwd=self.raiz)
        self.recusa("`git fetch origin` falhou", "escopo", "1", codigo=2)
        self.assertFalse((self.raiz / ".git/gateflow").exists())

    def test_registro_corrompido(self):
        arquivo = self.escreve(self.raiz, ".git/gateflow/filas/1/fila.json", "{")
        for texto in ("{", "[]", json.dumps({"escopo": []})):
            arquivo.write_text(texto, encoding="utf-8")
            self.recusa("registro da fila ilegível", codigo=2)

    def test_fora_de_um_repositorio(self):
        r = self.roda("fila.py", cwd=self.tmp)
        self.assertEqual(r.codigo, 2, r.saida)


if __name__ == "__main__":
    unittest.main()


class AnteriorEmPr(CasoFila):
    """A dependente começa quando a anterior tem PR aberta; sem PR, espera como antes."""

    def anterior_em_pr(self, ramo="feat/2-algo", **mais):
        sha = self.branch(ramo)
        self.pr(50, "Closes #2", estado="OPEN", cabeca=ramo, ponta=sha, **mais)
        return ramo, sha

    def prepara(self):
        self.epic(1, 2, 3)
        self.issue(3, "- **Bloqueada por:** #2.")

    def test_bloqueio_com_pr_aberta_libera_e_sem_pr_continua_esperando(self):
        self.prepara()
        self.assertIn("espera #2", self.linha(self.ok("escopo", "1"), 3))
        self.anterior_em_pr()
        saida = self.ok()
        self.assertEqual(self.prontas(saida), [3])
        self.assertIn("depende de #2 (PR #50): mergear primeiro a anterior", self.linha(saida, 3))

    def test_pr_de_fork_ou_contra_outra_base_nao_libera(self):
        self.prepara()
        self.ok("escopo", "1")
        self.pr(50, "Closes #2", estado="OPEN", cabeca="feat/2-algo", fork=True)
        self.assertIn("espera #2", self.linha(self.ok(), 3))
        self.prs.clear()
        self.pr(51, "Closes #2", estado="OPEN", cabeca="feat/2-algo", base="outra")
        self.assertIn("espera #2", self.linha(self.ok(), 3))

    def test_epic_bloqueando_so_libera_com_todas_as_tarefas_entregues_ou_em_pr(self):
        self.epic(1, 2, 3, 4)
        self.epic(5, 2, 3)
        self.issue(4, "- **Bloqueada por:** #5.")
        self.ok("escopo", "1")
        self.pr(50, "Closes #2", estado="OPEN", cabeca="feat/2-algo")
        self.assertNotIn(4, self.prontas(self.ok()))
        self.pr(51, "Closes #3", estado="OPEN", cabeca="feat/3-algo")
        self.assertIn(4, self.prontas(self.ok()))

    def test_anterior_nao_segura_a_propria_dependente_mas_as_demais_sim(self):
        self.epic(1, 2, 3, 4)
        self.issue(3, "- **Bloqueada por:** #2.\n- **Evitar ao mesmo tempo:** #2, #4.")
        self.anterior_em_pr()
        saida = self.ok("escopo", "1")
        self.assertEqual(self.prontas(saida), [3])
        self.assertNotIn("evitar junto de #2", saida)
        self.assertIn("evitar junto de #3, que vem antes", self.linha(saida, 4))

    def test_fechada_sem_merge_para_a_dependente_com_o_motivo(self):
        self.prepara()
        self.pr(50, "Closes #2", estado="CLOSED", cabeca="feat/2-algo")
        saida = self.ok("escopo", "1")
        self.assertIn(f"PR #50 de #2 fechada sem merge: {URL}/pull/50", self.linha(saida, 3))
        self.assertNotIn(3, self.prontas(saida))

    def test_rumo_da_dependente_em_andamento(self):
        self.prepara()
        ramo, _ = self.anterior_em_pr()
        self.ok("escopo", "1")
        # a branch da dependente nasce da base, já com a ponta da anterior
        self.git("switch", "-q", "-c", "feat/3-algo", ramo, cwd=self.raiz)
        self.git("push", "-q", "origin", "feat/3-algo", cwd=self.raiz)
        self.git("switch", "-q", "develop", cwd=self.raiz)
        saida = self.ok()
        self.assertNotIn("atualizar #3", saida)
        # commit novo na anterior: a dependente recebe por merge
        novo = self.mais_um(ramo, "mais um")
        self.prs[0]["headRefOid"] = novo
        saida = self.ok()
        self.assertIn("atualizar #3 · #2 tem commit novo: receba a ponta da PR #50", saida)
        # a dependente recebe a ponta nova por merge; a anterior é mergeada: ela recebe a base
        self.git("switch", "-q", "feat/3-algo", cwd=self.raiz)
        self.git("merge", "-q", "--no-edit", novo, cwd=self.raiz)
        self.git("push", "-q", "origin", "feat/3-algo", cwd=self.raiz)
        self.git("switch", "-q", "develop", cwd=self.raiz)
        self.mergeia(ramo)
        self.prs[0].update(state="MERGED", mergedAt=ANTIGO, mergeCommit={"oid": "1" * 40, "url": f"{URL}/c",
                                                                          "statusCheckRollup": {"state": "SUCCESS"}})
        self.assertIn("atualizar #3 · #2 foi mergeada: receba a `origin/develop` por merge", self.ok())
        # anterior fechada sem merge: a dependente para
        self.prs[0].update(state="CLOSED", mergedAt=None, mergeCommit=None)
        saida = self.ok()
        self.assertIn("parar #3 · #2: a PR #50 foi fechada sem merge na develop", saida)


class VariasFilas(CasoFila):
    """Cada fila tem o próprio registro; a tarefa que está em duas é aberta por uma só."""

    def registro(self, nome):
        return json.loads((self.raiz / f".git/gateflow/filas/{nome}/fila.json").read_text(encoding="utf-8"))

    def test_fila_nova_nao_muda_a_que_ja_existe(self):
        self.epic(1, 2, 3)
        self.epic(10, 11)
        self.ok("escopo", "1", "--limite", "2")
        self.ok("abriu", "2")
        arquivo = self.raiz / ".git/gateflow/filas/1/fila.json"
        antes = arquivo.read_bytes()
        self.assertEqual(self.prontas(self.ok("escopo", "10", "--fila", "b", "--limite", "1")), [11])
        self.ok("abriu", "11", "--fila", "b")
        self.ok("limite", "4", "--fila", "b")
        self.assertEqual(arquivo.read_bytes(), antes)
        self.assertEqual(self.registro("b")["escopo"], [10])
        self.assertEqual(self.registro("b")["abertas"], {"11": ""})
        self.assertEqual(self.prontas(self.ok("--fila", "1")), [3])

    def test_sem_nome_com_duas_filas_pede_qual(self):
        self.epic(1, 2)
        self.epic(10, 11)
        self.ok("escopo", "1")
        self.ok("escopo", "10", "--fila", "b")
        self.recusa("há mais de uma fila (1, b): diga qual com --fila", codigo=1)
        self.recusa("nome de fila", "--fila", "Com Espaço", codigo=2)

    def test_mesma_tarefa_em_duas_filas_e_aberta_pela_mais_antiga(self):
        self.epic(1, 2, 3)
        self.ok("escopo", "1")
        saida = self.ok("escopo", "3", "--fila", "b")
        self.assertEqual(self.prontas(saida), [])
        self.assertIn("na fila 1, que a abre", self.linha(saida, 3))
        self.recusa("#3 é da fila 1, que a abre", "abriu", "3", "--fila", "b")
        self.assertEqual(self.registro("b")["abertas"], {})
        self.assertEqual(self.prontas(self.ok("--fila", "1")), [2, 3])
        self.ok("abriu", "3", "--fila", "1")
        linha = self.linha(self.ok("--fila", "b"), 3)
        self.assertTrue(linha.startswith("em andamento #3"), linha)
        self.assertIn("aberta pela fila 1", linha)

    def test_quem_ja_tem_sessao_fica_com_a_tarefa(self):
        self.epic(1, 2, 3)
        self.ok("escopo", "3", "--fila", "b")
        self.ok("abriu", "3", "--fila", "b")
        saida = self.ok("escopo", "1", "--fila", "a")
        self.assertEqual(self.prontas(saida), [2])
        self.assertIn("aberta pela fila b", self.linha(saida, 3))
        self.recusa("#3 é da fila b", "abriu", "3", "--fila", "a")

    def test_limite_e_de_cada_fila(self):
        self.epic(1, 2, 3)
        self.epic(10, 11, 12, 3)
        self.ok("escopo", "1", "--limite", "1")
        self.ok("abriu", "2")
        # a tarefa da outra fila em andamento não ocupa o limite desta
        saida = self.ok("escopo", "10", "--fila", "b", "--limite", "1")
        self.assertEqual(self.prontas(saida), [11])
        self.ok("abriu", "11", "--fila", "b")
        self.assertIn("limite de 1 sessões", self.linha(self.ok("--fila", "b"), 12))
        self.assertIn("limite de 1 sessões", self.linha(self.ok("--fila", "1"), 3))

    def test_tarefa_das_duas_em_andamento_conta_nas_duas(self):
        self.epic(1, 2, 3)
        self.epic(10, 11, 3)
        self.ok("escopo", "1", "--limite", "1")
        self.ok("escopo", "10", "--fila", "b", "--limite", "1")
        self.ok("abriu", "3", "--fila", "1")
        self.assertIn("limite de 1 sessões", self.linha(self.ok("--fila", "b"), 11))

    def test_registro_ilegivel_de_uma_fila_nao_derruba_a_outra(self):
        self.epic(1, 2)
        self.ok("escopo", "1")
        self.escreve(self.raiz, ".git/gateflow/filas/b/fila.json", "{")
        self.assertEqual(self.prontas(self.ok("--fila", "1")), [2])
        self.recusa("registro da fila ilegível", "--fila", "b", codigo=2)

    def test_registro_da_versao_anterior_vira_a_fila_1(self):
        self.epic(1, 2, 3)
        self.ok("escopo", "1")
        self.ok("abriu", "2")
        pasta = self.raiz / ".git/gateflow"
        novo = pasta / "filas/1/fila.json"
        salvo = json.loads(novo.read_text(encoding="utf-8"))
        del salvo["criada"]
        self.escreve(self.raiz, ".git/gateflow/fila.json", json.dumps(salvo))
        self.escreve(self.raiz, ".git/gateflow/gerente.json", json.dumps({"tarefas": {"2": {}}}))
        novo.unlink()
        novo.parent.rmdir()
        self.assertEqual(self.prontas(self.ok()), [3])
        self.assertFalse((pasta / "fila.json").exists())
        self.assertFalse((pasta / "gerente.json").exists())
        self.assertEqual(self.registro("1")["abertas"], {"2": ""})
        self.assertTrue((pasta / "filas/1/gerente.json").is_file())
        # a que veio da versão anterior é a mais antiga
        self.ok("escopo", "3", "--fila", "b")
        self.assertIn("na fila 1, que a abre", self.linha(self.ok("--fila", "b"), 3))

    def test_acompanhamento_antigo_vivo_segura_a_migracao(self):
        self.epic(1, 2)
        self.escreve(self.raiz, ".git/gateflow/fila.json", json.dumps(
            {"escopo": [1], "conhecidas": {"1": [2]}, "limite": 5, "abertas": {}, "liberadas": {}, "base": ""}))
        gerente = self.escreve(self.raiz, ".git/gateflow/gerente.json", json.dumps(
            {"espera": {"pid": os.getpid(), "batida": time.time()}}))
        self.recusa("acompanhamento da versão anterior rodando")
        self.assertFalse((self.raiz / ".git/gateflow/filas/1").exists())
        gerente.write_text(json.dumps({"espera": {"pid": os.getpid(), "batida": time.time() - 3600}}), encoding="utf-8")
        self.assertEqual(self.prontas(self.ok()), [2])
