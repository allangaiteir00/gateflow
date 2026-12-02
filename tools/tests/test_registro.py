"""tools/registro.py: os sinais que o evaluate salvou viram issue, só com a configuração ligada.

O GitHub é simulado em memória: issues, comentários e etiquetas ficam no próprio teste.
"""

import json
import runpy
import unittest

from apoio import REPOSITORIO, TOOLS, Caso

SINAIS = runpy.run_path(str(TOOLS / "sinais.py"))
CATALOGO = SINAIS["CATALOGO"]
REPO = "dono/plugin"
SENSIVEIS = ("acme", "fulano", "segredo", "Users", "conversa secreta")


def sinal(ident, estado="disparado", versoes=("0.10.0",), **numeros):
    return {"id": ident, "estado": estado, "numeros": numeros or {"conversas": 1}, "versoes_plugin": list(versoes)}


def opcao(pedido, nome):
    return pedido[pedido.index(nome) + 1]


class Registro(Caso):
    def setUp(self):
        super().setUp()
        self.issues = {}
        self.etiquetas = set()
        # comentários de quem não mantém o repositório
        self.de_fora = set()
        self.gh.update({"issue list": self._lista, "issue view": self._ve, "issue create": self._cria,
                        "issue comment": self._comenta, "label create": self._etiqueta})

    def _lista(self, pedido):
        return [{"number": n, "title": i["title"], "state": i["state"],
                 "labels": [{"name": i["label"]}] if i.get("label") else []} for n, i in self.issues.items()]

    def _ve(self, pedido):
        issue = self.issues.get(int(pedido[2]))
        if issue is None:
            return None
        return {"body": issue["body"], "comments": [
            {"body": c, "authorAssociation": "NONE" if c in self.de_fora else "OWNER"} for c in issue["comments"]]}

    def _cria(self, pedido):
        etiqueta = opcao(pedido, "--label")
        if etiqueta not in self.etiquetas:
            return None
        numero = max(self.issues, default=6) + 1
        self.issues[numero] = {"title": opcao(pedido, "--title"), "body": opcao(pedido, "--body"), "state": "OPEN",
                               "label": etiqueta, "comments": []}
        return f"https://github.com/{REPO}/issues/{numero}\n"

    def _comenta(self, pedido):
        self.issues[int(pedido[2])]["comments"].append(opcao(pedido, "--body"))
        return ""

    def _etiqueta(self, pedido):
        if pedido[2] in self.etiquetas:
            return None
        self.etiquetas.add(pedido[2])
        return ""

    def liga(self):
        self.escreve(self.casa, ".gateflow/registro.json", json.dumps({"repositorio": REPO}))

    def avaliacao(self, *sinais, chave="feat/busca||", quando="2026-12-01T10:00:00-03:00", **extra):
        """Acrescenta ao histórico um recorte como o que o evaluate.py --salva grava."""
        arquivo = self.casa / ".gateflow/evaluations.jsonl"
        antes = arquivo.read_text(encoding="utf-8") if arquivo.is_file() else ""
        linha = {"formato": 3, "chave": chave, "avaliado_em": quando, "sinais": list(sinais), **extra}
        self.escreve(self.casa, ".gateflow/evaluations.jsonl", antes + json.dumps(linha) + "\n")

    def registra(self, *args):
        r = self.roda("registro.py", *args)
        self.assertEqual(r.codigo, 0, r.saida)
        return r.saida

    def escritas(self):
        return [p for p in self.chamadas_gh if p[:2] in (["issue", "create"], ["issue", "comment"], ["label", "create"])]

    def estado(self):
        return json.loads((self.casa / ".gateflow/registro-estado.json").read_text(encoding="utf-8"))


class Desligado(Registro):
    def test_sem_a_configuracao_nao_chama_o_github(self):
        self.avaliacao(sinal("erro-repetido"))
        self.assertIn("desligado", self.registra())
        self.assertEqual(self.chamadas_gh, [])

    def test_configuracao_sem_repositorio_valido_e_desligado(self):
        for texto in ("{}", "não é json", json.dumps({"repositorio": "sem barra"}), json.dumps(["dono/plugin"])):
            with self.subTest(texto):
                self.escreve(self.casa, ".gateflow/registro.json", texto)
                self.avaliacao(sinal("erro-repetido"))
                self.assertIn("desligado", self.registra())
                self.assertEqual(self.chamadas_gh, [])


class Classificacao(Registro):
    def setUp(self):
        super().setUp()
        self.liga()

    def test_sinal_novo_sem_regra_abre_issue_a_validar_sem_pergunta(self):
        self.avaliacao(sinal("erro-repetido", chamadas_repetidas=2, maior_repeticao=4, conversas=1))
        saida = self.registra()
        (issue,) = self.issues.values()
        self.assertEqual(issue["label"], "a validar")
        self.assertTrue(issue["title"].startswith("[sinal] erro-repetido · "), issue["title"])
        for trecho in ("chamadas_repetidas 2", "maior_repeticao 4", "0.10.0", CATALOGO["erro-repetido"]["arquivo"],
                       CATALOGO["erro-repetido"]["validar"]):
            self.assertIn(trecho, issue["body"])
        self.assertIn("issue nova #7 (a validar)", saida)
        self.assertEqual(self.etiquetas, {"a validar"})
        self.assertIn(["--repo", REPO], [p[i:i + 2] for p in self.escritas() for i in range(len(p))])

    def test_sinal_novo_com_regra_espera_a_classificacao(self):
        self.avaliacao(sinal("decisao-sem-registro", achados=5, sem_decisao=5))
        saida = self.registra()
        self.assertIn("classificar: decisao-sem-registro", saida)
        self.assertIn("--etiqueta", saida)
        self.assertEqual(self.escritas(), [])

    def test_classificado_abre_com_a_etiqueta_escolhida(self):
        for escolha, etiqueta in (("confirmado", "confirmado"), ("a-validar", "a validar")):
            with self.subTest(escolha):
                self.issues.clear()
                (self.casa / ".gateflow/registro-estado.json").unlink(missing_ok=True)
                self.avaliacao(sinal("decisao-sem-registro"), chave=escolha)
                self.registra("--etiqueta", f"decisao-sem-registro={escolha}")
                (issue,) = self.issues.values()
                self.assertEqual(issue["label"], etiqueta)
                self.assertIn(CATALOGO["decisao-sem-registro"]["regra"], issue["body"])

    def test_sinal_sem_regra_nao_sai_como_confirmado(self):
        self.avaliacao(sinal("erro-repetido"))
        saida = self.registra("--etiqueta", "erro-repetido=confirmado")
        (issue,) = self.issues.values()
        self.assertEqual(issue["label"], "a validar")
        self.assertIn("sem regra", saida)

    def test_etiqueta_ou_sinal_desconhecido_e_erro_sem_escrita(self):
        self.avaliacao(sinal("decisao-sem-registro"))
        for escolha in ("decisao-sem-registro=urgente", "inventado=confirmado", "sem-igual"):
            with self.subTest(escolha):
                r = self.roda("registro.py", "--etiqueta", escolha)
                self.assertEqual(r.codigo, 1, r.saida)
                self.assertEqual(self.escritas(), [])

    def test_so_o_sinal_disparado_e_do_catalogo_entra(self):
        self.avaliacao(sinal("erro-repetido", estado="nao_disparado"), sinal("compactacoes-demais", estado="nao_medido"),
                       sinal("inventado"), "texto", {"estado": "disparado"})
        self.assertIn("nenhum sinal", self.registra())
        self.assertEqual(self.chamadas_gh, [])

    def test_recorte_escolhido_pela_hora_da_avaliacao(self):
        self.avaliacao(sinal("erro-repetido"), chave="a", quando="2026-12-01T09:00:00-03:00")
        self.avaliacao(sinal("comando-barrado"), chave="b", quando="2026-12-01T10:00:00-03:00")
        self.registra("--recorte", "2026-12-01T09:00:00-03:00")
        self.assertEqual([i["title"].split()[1] for i in self.issues.values()], ["erro-repetido"])
        self.assertIn("não achei", self.registra("--recorte", "2026-01-01T00:00:00-03:00"))


class SemDuplicar(Registro):
    def setUp(self):
        super().setUp()
        self.liga()

    def test_a_mesma_ocorrencia_duas_vezes_nao_repete_nada(self):
        self.avaliacao(sinal("erro-repetido"))
        self.registra()
        antes = len(self.escritas())
        saida = self.registra()
        self.assertIn("já registrada na issue #7", saida)
        self.assertEqual(len(self.escritas()), antes)
        self.assertEqual((len(self.issues), self.issues[7]["comments"]), (1, []))

    def test_reavaliar_o_mesmo_recorte_e_a_mesma_ocorrencia(self):
        self.avaliacao(sinal("erro-repetido", maior_repeticao=3))
        self.registra()
        self.avaliacao(sinal("erro-repetido", maior_repeticao=9), quando="2026-12-02T10:00:00-03:00")
        self.assertIn("já registrada", self.registra())
        self.assertEqual(self.issues[7]["comments"], [])

    def test_ocorrencia_nova_de_sinal_conhecido_vira_comentario_mesmo_com_a_issue_fechada(self):
        self.avaliacao(sinal("erro-repetido"), chave="feat/a||")
        self.registra()
        self.issues[7]["state"] = "CLOSED"
        self.avaliacao(sinal("erro-repetido", maior_repeticao=5), chave="feat/b||")
        saida = self.registra()
        self.assertEqual(len(self.issues), 1)
        (comentario,) = self.issues[7]["comments"]
        self.assertIn("maior_repeticao 5", comentario)
        self.assertIn("· nº 2 ·", comentario)
        self.assertIn("issue #7", saida)
        self.assertIn("fechada", saida)
        self.assertEqual(self.issues[7]["state"], "CLOSED")

    def test_issue_recem_criada_que_a_busca_ainda_nao_ve_recebe_o_comentario(self):
        self.avaliacao(sinal("erro-repetido"), chave="feat/a||")
        self.registra()
        self.gh["issue list"] = lambda pedido: []
        self.avaliacao(sinal("erro-repetido"), chave="feat/b||")
        self.assertIn("ocorrência nº 2 na issue #7", self.registra())
        self.assertEqual((len(self.issues), len(self.issues[7]["comments"])), (1, 1))

    def test_issue_lembrada_que_sumiu_do_github_nao_trava_o_sinal(self):
        self.avaliacao(sinal("erro-repetido"), chave="feat/a||")
        self.registra()
        self.issues.clear()
        self.avaliacao(sinal("erro-repetido"), chave="feat/b||")
        self.assertIn("pendente", self.registra())
        self.assertIn("issue nova #7", self.registra())

    def test_sinal_conhecido_nao_pede_classificacao(self):
        self.avaliacao(sinal("decisao-sem-registro"), chave="feat/a||")
        self.registra("--etiqueta", "decisao-sem-registro=a-validar")
        self.avaliacao(sinal("decisao-sem-registro"), chave="feat/b||")
        self.assertNotIn("classificar", self.registra())
        self.assertEqual(len(self.issues[7]["comments"]), 1)

    def test_issue_de_outro_assunto_com_titulo_parecido_nao_conta(self):
        self.issues[3] = {"title": "[sinal] erro-repetido-novo · outro", "body": "", "state": "OPEN", "comments": []}
        self.avaliacao(sinal("erro-repetido"))
        self.registra()
        self.assertEqual(sorted(self.issues), [3, 4])


class Privacidade(Registro):
    def test_nada_sensivel_chega_ao_titulo_ao_corpo_nem_ao_comentario(self):
        self.liga()
        sujo = {"id": "erro-repetido", "estado": "disparado", "motivo": "conversa secreta",
                "numeros": {"maior_repeticao": 4, "chamadas_repetidas": "feat/segredo", "cliente acme": 3,
                            "conversas": True, "sem_titulo": 2},
                "versoes_plugin": ["0.10.0", "C:\\Users\\fulano\\plugin", "1.2.3 acme"],
                "arquivo": "C:\\Users\\fulano\\projetos\\acme\\app.py", "validar": "conversa secreta"}
        dados = {"projetos": ["C:\\Users\\fulano\\projetos\\cliente-acme"], "branches": ["feat/segredo-da-acme"],
                 "alvo": "feat/segredo-da-acme", "conversas": ["conversa secreta"]}
        self.avaliacao(sujo, chave="feat/segredo-da-acme||c:/users/fulano/projetos/cliente-acme", **dados)
        self.registra()
        self.avaliacao(sujo, chave="feat/segredo-2||c:/users/fulano/projetos/cliente-acme", **dados)
        self.registra()
        (issue,) = self.issues.values()
        self.assertEqual(len(issue["comments"]), 1)
        enviado = "\n".join(" ".join(p) for p in self.chamadas_gh)
        for termo in SENSIVEIS:
            self.assertNotIn(termo.casefold(), enviado.casefold())
        for texto in (issue["body"], issue["comments"][0]):
            self.assertIn("maior_repeticao 4", texto)
            self.assertIn("plugin 0.10.0", texto)
            # nome de número que não é desse sinal, e valor que não é inteiro, ficam de fora
            self.assertNotIn("sem_titulo", texto)
            self.assertNotIn("chamadas_repetidas", texto)
            self.assertNotIn("conversas", texto)

    def test_pendente_alterado_no_disco_tambem_sai_limpo(self):
        self.liga()
        self.escreve(self.casa, ".gateflow/registro-estado.json", json.dumps({
            "sal": "ab", "novas": {}, "pendentes": [
                {"sinal": "erro-repetido", "ocorrencia": "feat/segredo", "recorte": "acme",
                 "numeros": {"fulano": 1, "maior_repeticao": 3}, "versoes": ["acme"], "etiqueta": "conversa secreta"},
                {"sinal": "inventado", "ocorrencia": "0123456789ab", "recorte": "0123456789ab"}, "solto"]}))
        self.registra()
        enviado = "\n".join(" ".join(p) for p in self.chamadas_gh)
        for termo in SENSIVEIS:
            self.assertNotIn(termo.casefold(), enviado.casefold())

    def test_os_numeros_do_catalogo_sao_os_que_a_medicao_solta(self):
        conversa = {"versoes": ["0.10.0"], "revisao": {"achados": 1, "sem_decisao": 1, "sem_contagem": 0},
                    "resultados": 1, "com_permissao": 1, "barrados": 1, "carregou": True, "de_tarefa": True,
                    "sem_ferramenta": False,
                    "titulos": 0, "usos": 1, "erros": [3], "marcas": 8, "resumos": 8}
        for item in SINAIS["mede"]([conversa]):
            self.assertEqual(item["estado"], "disparado", item)
            permitidos = {*CATALOGO[item["id"]]["numeros"], *SINAIS["NUMEROS_GERAIS"]}
            self.assertLessEqual(set(item["numeros"]), permitidos, item["id"])


class Limite(Registro):
    def test_issue_nova_alem_do_limite_fica_so_no_relatorio(self):
        self.liga()
        ids = ("decisao-sem-registro", "comando-barrado", "titulo-sem-estado", "erro-repetido")
        self.avaliacao(*(sinal(i) for i in ids))
        etiquetas = [x for i in ids[:3] for x in ("--etiqueta", f"{i}=a-validar")]
        saida = self.registra(*etiquetas)
        self.assertEqual(len(self.issues), 2)
        self.assertEqual(saida.count("acima do limite"), 2)
        self.assertNotIn("classificar", saida)
        self.assertEqual(len(self.issues), 2, self.registra(*etiquetas))

    def test_ocorrencia_em_issue_que_ja_existe_nao_gasta_o_limite(self):
        self.liga()
        ids = ("comando-barrado", "titulo-sem-estado", "erro-repetido")
        etiquetas = [x for i in ids for x in ("--etiqueta", f"{i}=a-validar")]
        self.avaliacao(sinal(ids[0]), chave="a")
        self.registra(*etiquetas)
        self.avaliacao(*(sinal(i) for i in ids), chave="b")
        self.registra(*etiquetas)
        self.assertEqual((len(self.issues), len(self.issues[7]["comments"])), (3, 1))


class Falha(Registro):
    def setUp(self):
        super().setUp()
        self.liga()
        self.avaliacao(sinal("erro-repetido", maior_repeticao=4))

    def test_sem_rede_o_sinal_fica_pendente_e_a_tarefa_segue(self):
        self.gh["issue list"] = None
        saida = self.registra()
        self.assertIn("pendente", saida)
        self.assertEqual([p["sinal"] for p in self.estado()["pendentes"]], ["erro-repetido"])
        self.gh["issue list"] = self._lista
        self.avaliacao(sinal("comando-barrado"), chave="outra")
        self.registra("--etiqueta", "comando-barrado=a-validar")
        self.assertEqual(sorted(i["title"].split()[1] for i in self.issues.values()),
                         ["comando-barrado", "erro-repetido"])
        self.assertIn("maior_repeticao 4", self.issues[7]["body"])
        self.assertEqual(self.estado()["pendentes"], [])

    def test_sem_permissao_para_criar_fica_pendente(self):
        self.gh["issue create"] = None
        self.assertIn("pendente", self.registra())
        self.assertEqual(len(self.estado()["pendentes"]), 1)
        self.gh["issue create"] = self._cria
        self.registra()
        self.assertEqual((len(self.issues), self.estado()["pendentes"]), (1, []))

    def test_falha_ao_comentar_fica_pendente_uma_vez_so(self):
        self.registra()
        self.avaliacao(sinal("erro-repetido"), chave="outra")
        self.gh["issue comment"] = None
        self.registra()
        self.registra()
        self.assertEqual(len(self.estado()["pendentes"]), 1)

    def test_resposta_do_gh_fora_do_formato_fica_pendente(self):
        self.registra()
        self.avaliacao(sinal("erro-repetido"), chave="outra")
        for resposta in ([], {"body": "x", "comments": "y"}, "texto solto"):
            with self.subTest(resposta):
                self.gh["issue view"] = lambda pedido, resposta=resposta: resposta
                self.assertIn("pendente", self.registra())
                self.assertEqual(len(self.estado()["pendentes"]), 1)
        self.gh["issue list"] = lambda pedido: {"mensagem": "x"}
        self.assertIn("pendente", self.registra())

    def test_pendente_sem_classificacao_espera_e_nao_some(self):
        self.avaliacao(sinal("decisao-sem-registro"), chave="outra")
        self.gh["issue list"] = None
        self.registra()
        self.gh["issue list"] = self._lista
        self.avaliacao(sinal("comando-barrado"), chave="terceira")
        saida = self.registra("--recorte", "2026-12-01T10:00:00-03:00", "--etiqueta", "comando-barrado=a-validar")
        self.assertIn("classificar: decisao-sem-registro", saida)
        self.assertEqual([p["sinal"] for p in self.estado()["pendentes"]], ["decisao-sem-registro"])
        self.registra("--etiqueta", "decisao-sem-registro=confirmado")
        self.assertEqual(self.estado()["pendentes"], [])
        self.assertEqual(sorted(i["label"] for i in self.issues.values()), ["a validar", "confirmado"])

    def test_sem_o_gh_instalado_fica_pendente(self):
        def sem_gh(pedido):
            raise FileNotFoundError("gh")
        self.gh["issue list"] = sem_gh
        self.assertIn("pendente", self.registra())

    def test_estado_ilegivel_nao_barra(self):
        self.escreve(self.casa, ".gateflow/registro-estado.json", "{quebrado")
        self.registra()
        self.assertEqual(len(self.issues), 1)


class Prova(Registro):
    """A correção de um sinal: a versão dela na issue, e as ocorrências comparadas com essa versão."""
    SINAL = "decisao-sem-registro"

    def setUp(self):
        super().setUp()
        self.liga()
        self.vez = 0

    def ocorre(self, *versoes, ident=None, estado="disparado"):
        """Mais uma avaliação, de outra tarefa, com o sinal nesse estado e nessas versões do plugin."""
        self.vez += 1
        self.avaliacao(sinal(ident or self.SINAL, estado=estado, versoes=versoes), chave=f"feat/{self.vez}||",
                       quando=f"2026-12-02T10:{self.vez:02}:00-03:00")
        return self.registra("--etiqueta", f"{ident or self.SINAL}=confirmado") if estado == "disparado" else ""

    def corrige(self, versao, ident=None):
        return self.registra("--correcao", f"{ident or self.SINAL}={versao}")

    def situacao(self):
        antes = len(self.escritas())
        saida = self.registra("--situacao")
        self.assertEqual(len(self.escritas()), antes, "a situação só lê")
        return saida


class Correcao(Prova):
    def test_a_issue_confirmado_diz_que_a_correcao_leva_teste_ou_eval(self):
        self.ocorre("0.10.0")
        self.assertIn("teste ou caso de eval que falha sem ela", self.issues[7]["body"])
        self.issues.clear()
        (self.casa / ".gateflow/registro-estado.json").unlink()
        self.avaliacao(sinal(self.SINAL), chave="outra")
        self.registra("--etiqueta", f"{self.SINAL}=a-validar")
        self.assertNotIn("caso de eval", self.issues[7]["body"])

    def test_a_versao_da_correcao_vira_comentario_uma_vez_so(self):
        self.ocorre("0.10.0")
        saida = self.corrige("0.11.0")
        self.assertIn("issue #7", saida)
        (comentario,) = self.issues[7]["comments"]
        self.assertTrue(comentario.startswith("Correção na versão `0.11.0`"), comentario)
        self.assertIn("já", self.corrige("0.11.0"))
        self.assertEqual(len(self.issues[7]["comments"]), 1)
        self.assertIn("no lugar da 0.11.0", self.corrige("0.12.0"))
        self.assertEqual(len(self.issues[7]["comments"]), 2)

    def test_correcao_ou_situacao_junto_do_registro_e_erro_sem_escrita(self):
        self.ocorre("0.10.0")
        antes = len(self.escritas())
        for args in (("--correcao", f"{self.SINAL}=0.11.0", "--etiqueta", "erro-repetido=a-validar"),
                     ("--situacao", "--recorte", "2026-12-02T10:01:00-03:00")):
            with self.subTest(args):
                r = self.roda("registro.py", *args)
                self.assertNotEqual(r.codigo, 0, r.saida)
                self.assertEqual(len(self.escritas()), antes)

    def test_correcao_mal_escrita_sem_issue_ou_sem_github_e_erro_sem_escrita(self):
        self.ocorre("0.10.0")
        antes = len(self.escritas())
        for par in ("inventado=0.11.0", f"{self.SINAL}=11", f"{self.SINAL}=0.11.0-beta", self.SINAL,
                    "erro-repetido=0.11.0"):
            with self.subTest(par):
                r = self.roda("registro.py", "--correcao", par)
                self.assertEqual(r.codigo, 1, r.saida)
                self.assertEqual(len(self.escritas()), antes)
        r = self.roda("registro.py", "--correcao", f"{self.SINAL}=0.11.0", "--correcao", f"{self.SINAL}=0.12.0")
        self.assertEqual((r.codigo, len(self.escritas())), (1, antes), r.saida)
        self.gh["issue list"] = None
        r = self.roda("registro.py", "--correcao", f"{self.SINAL}=0.11.0")
        self.assertEqual((r.codigo, len(self.escritas())), (1, antes), r.saida)

    def test_desligado_nao_marca_correcao_nem_le_a_situacao(self):
        (self.casa / ".gateflow/registro.json").unlink()
        for args in (("--correcao", f"{self.SINAL}=0.11.0"), ("--situacao",)):
            with self.subTest(args):
                r = self.roda("registro.py", *args)
                self.assertEqual(r.codigo, 1, r.saida)
                self.assertIn("desligado", r.saida)
        self.assertEqual(self.chamadas_gh, [])


class Reincidencia(Prova):
    def setUp(self):
        super().setUp()
        self.ocorre("0.10.0")
        self.corrige("0.11.0")

    def test_ocorrencia_de_versao_posterior_e_apontada_na_issue_sem_dado_do_projeto(self):
        self.issues[7]["state"] = "CLOSED"
        self.avaliacao(sinal(self.SINAL, versoes=("0.11.0", "0.11.1")), chave="feat/segredo-da-acme||c:/Users/fulano",
                       projetos=["C:\\Users\\fulano\\acme"], conversas=["conversa secreta"])
        saida = self.registra()
        comentario = self.issues[7]["comments"][-1]
        self.assertIn("reincidência", comentario)
        self.assertIn("0.11.0", comentario)
        self.assertEqual(comentario.count("plugin"), 1, "a situação lê as versões depois do único `plugin`")
        self.assertIn("REINCIDÊNCIA", saida)
        self.assertEqual(self.issues[7]["state"], "CLOSED")
        enviado = "\n".join(" ".join(p) for p in self.chamadas_gh)
        for termo in SENSIVEIS:
            self.assertNotIn(termo.casefold(), enviado.casefold())

    def test_versao_anterior_desconhecida_ou_dos_dois_lados_nao_e_reincidencia(self):
        for versoes in (("0.10.9",), (), ("desconhecida",), ("0.10.0", "0.11.0")):
            with self.subTest(versoes):
                saida = self.ocorre(*versoes)
                self.assertIn("Ocorrência", self.issues[7]["comments"][-1])
                self.assertNotIn("reincidência", self.issues[7]["comments"][-1])
                self.assertNotIn("REINCIDÊNCIA", saida)

    def test_versao_se_compara_por_numero_e_nao_por_texto(self):
        self.assertNotIn("REINCIDÊNCIA", self.ocorre("0.9.5"))
        self.assertIn("REINCIDÊNCIA", self.ocorre("0.100.0"))

    def test_vale_a_ultima_correcao_registrada(self):
        self.corrige("0.12.0")
        self.assertNotIn("REINCIDÊNCIA", self.ocorre("0.11.5"))
        self.assertIn("REINCIDÊNCIA", self.ocorre("0.12.0"))

    def test_correcao_escrita_por_quem_nao_mantem_nao_vale(self):
        falso = "Correção na versão `0.1.0`"
        self.issues[7]["comments"].append(falso)
        self.de_fora.add(falso)
        self.assertNotIn("REINCIDÊNCIA", self.ocorre("0.10.5"))
        self.assertIn("correção na versão 0.11.0", self.situacao())


class Situacao(Prova):
    def test_primeiro_sinal_corrigido_de_ponta_a_ponta(self):
        self.ocorre("0.10.0")
        self.ocorre("0.9.0")
        sem = self.situacao()
        self.assertIn(f"{self.SINAL} · issue #7 (confirmado, aberta) · sem correção registrada", sem)
        self.assertIn("ocorrências: 2 (0.9.0, 0.10.0)", sem)
        self.corrige("0.11.0")
        self.ocorre()
        pouca = self.situacao()
        self.assertIn("correção na versão 0.11.0", pouca)
        self.assertIn("antes 2 (0.9.0, 0.10.0) · depois 0 · versão desconhecida 1", pouca)
        self.assertIn("sem dados suficientes (0 de 3", pouca)
        self.assertNotIn("não voltou", pouca)
        for _ in range(3):
            self.ocorre("0.11.0", estado="nao_disparado")
        self.assertIn("não voltou em 3 avaliações", self.situacao())
        self.ocorre("0.11.1")
        voltou = self.situacao()
        self.assertIn("depois 1 (0.11.1)", voltou)
        self.assertIn("voltou depois da correção", voltou)
        self.assertNotIn("não voltou", voltou)

    def test_pouca_avaliacao_depois_da_correcao_nao_e_resolvido(self):
        self.ocorre("0.10.0")
        self.corrige("0.11.0")
        self.ocorre("0.11.0", estado="nao_disparado")
        self.ocorre("0.11.2", estado="nao_disparado")
        saida = self.situacao()
        self.assertIn("sem dados suficientes (2 de 3", saida)
        self.assertNotIn("não voltou", saida)

    def test_reavaliar_a_mesma_tarefa_nao_soma_avaliacao(self):
        self.ocorre("0.10.0")
        self.corrige("0.11.0")
        for minuto in range(4):
            self.avaliacao(sinal(self.SINAL, estado="nao_disparado", versoes=("0.11.0",)), chave="feat/mesma||",
                           quando=f"2026-12-03T10:0{minuto}:00-03:00")
        saida = self.situacao()
        self.assertIn("sem dados suficientes (1 de 3", saida)
        self.assertNotIn("não voltou", saida)

    def test_issue_com_numero_fora_do_formato_nao_derruba_a_situacao(self):
        self.ocorre("0.10.0")
        self.gh["issue list"] = lambda pedido: [
            {"number": numero, "title": f"[sinal] {self.SINAL} · x", "state": "OPEN"} for numero in (None, "9")]
        r = self.roda("registro.py", "--situacao")
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertIn("Issues `confirmado`: 0", r.saida)

    def test_avaliacao_de_versao_desconhecida_anterior_ou_nao_medida_nao_conta(self):
        self.ocorre("0.10.0")
        self.corrige("0.11.0")
        self.ocorre("0.11.0", estado="nao_disparado")
        self.ocorre("0.11.0", estado="nao_disparado")
        self.ocorre(estado="nao_disparado")
        self.ocorre("desconhecida", estado="nao_disparado")
        self.ocorre("0.10.0", estado="nao_disparado")
        self.ocorre("0.10.0", "0.11.0", estado="nao_disparado")
        self.ocorre("0.11.0", estado="nao_medido")
        self.ocorre("0.11.0", ident="erro-repetido", estado="nao_disparado")
        self.assertIn("sem dados suficientes (2 de 3", self.situacao())

    def test_sinal_disparado_depois_da_correcao_e_ainda_fora_da_issue_ja_conta_como_volta(self):
        self.ocorre("0.10.0")
        self.corrige("0.11.0")
        self.gh["issue comment"] = None
        self.ocorre("0.11.0")
        self.assertIn("voltou depois da correção", self.situacao())

    def test_ocorrencia_escrita_por_quem_nao_mantem_nao_conta(self):
        self.ocorre("0.10.0")
        falso = "Ocorrência `0123456789ab` · nº 9 · plugin 0.99.0 · sem números"
        self.issues[7]["comments"].append(falso)
        self.de_fora.add(falso)
        self.assertIn("ocorrências: 1 (0.10.0)", self.situacao())

    def test_contagem_das_confirmado_que_procederam(self):
        ids = ("decisao-sem-registro", "comando-barrado", "titulo-sem-estado", "compactacoes-demais")
        for ident in ids:
            self.ocorre("0.10.0", ident=ident)
        self.issues[10]["label"] = "a validar"
        self.corrige("0.11.0", ident=ids[0])
        self.issues[7]["state"] = "CLOSED"
        self.issues[8]["state"] = "CLOSED"
        self.corrige("0.11.0", ident=ids[3])
        self.issues[3] = {"title": "[sinal] inventado · outro", "body": "", "state": "OPEN", "label": "confirmado",
                          "comments": []}
        saida = self.situacao()
        self.assertIn("Issues `confirmado`: 3 · procederam (correção registrada): 1 · não procederam (fechadas sem "
                      "correção): 1 · sem desfecho (abertas sem correção): 1", saida)
        self.assertIn("issue #8 (confirmado, fechada)", saida)
        self.assertIn("issue #10 (a validar, aberta)", saida)

    def test_sem_issue_de_sinal_a_contagem_sai_zerada(self):
        self.assertIn("Issues `confirmado`: 0", self.situacao())

    def test_sem_github_a_situacao_e_erro(self):
        self.ocorre("0.10.0")
        for comando in ("issue list", "issue view"):
            with self.subTest(comando):
                guardado, self.gh[comando] = self.gh[comando], None
                r = self.roda("registro.py", "--situacao")
                self.gh[comando] = guardado
                self.assertEqual(r.codigo, 1, r.saida)
                self.assertIn("sem acesso ao GitHub", r.saida)


class Textos(unittest.TestCase):
    def le(self, caminho):
        return (REPOSITORIO / caminho).read_text(encoding="utf-8")

    def test_a_excecao_esta_nas_regras_no_fluxo_e_na_decisao(self):
        self.assertIn("registro.py", self.le("references/rules.md"))
        self.assertIn("registro.py", self.le("skills/implementation-workflow/SKILL.md"))
        self.assertIn("registro.py", self.le("skills/evaluate/SKILL.md"))
        self.assertTrue(list((REPOSITORIO / "docs/decisions").glob("0010-*.md")))

    def test_o_fluxo_cobra_a_prova_da_correcao_de_sinal(self):
        self.assertIn("[sinal]", self.le("commands/start.md"))
        self.assertIn("caso de eval", self.le("references/bug-fix.md"))
        self.assertIn("--situacao", self.le("skills/evaluate/SKILL.md"))
        self.assertIn("--correcao", self.le("docs/conventions/pr_guide.md"))
        self.assertTrue(list((REPOSITORIO / "docs/decisions").glob("0011-*.md")))


if __name__ == "__main__":
    unittest.main()
