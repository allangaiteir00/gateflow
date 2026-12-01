import subprocess
import unittest

from apoio import Caso

LINK = "https://github.com/dono/repo/blob/" + "a" * 40 + "/docs/evidencias/7/RESUMO.md"
SEM_PENDENCIA = "## Pendências\nNenhuma\n"


def pr_aberta(autor="outra", estado="OPEN", branch="feat/x", corpo="Closes #7", numero=3):
    return {"number": numero, "state": estado, "headRefName": branch, "body": corpo, "author": {"login": autor}}


def sem_relacao():
    return pr_aberta(branch="feat/outra", corpo="nada", numero=1)


def lista_de_prs(*prs):
    """`gh pr list` que respeita --state e --limit; PR sem estado conta como aberta."""
    def responde(pedido):
        opcao = dict(zip(pedido[2::2], pedido[3::2], strict=True))
        estado = opcao.get("--state", "open")
        achadas = [p for p in prs if estado == "all" or p.get("state", "OPEN") == estado.upper()]
        return achadas[: int(opcao.get("--limit", 30))]
    return responde


class Tarefa(Caso):
    def setUp(self):
        super().setUp()
        self.projeto = self.repo()
        self.gh["api user"] = "eu"
        self.gh["pr list"] = []
        self.issue()

    def issue(self, estado="OPEN", donos=()):
        self.gh["issue view"] = {"state": estado, "title": "Tela",
                                 "assignees": [{"login": d} for d in donos]}

    def checa(self):
        return self.roda("checks.py", "task", "7", cwd=self.projeto)

    def bloqueia(self, trecho):
        r = self.checa()
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn(f"BLOQUEIO: {trecho}", r.saida)

    def libera(self):
        r = self.checa()
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertIn("sem bloqueios", r.saida)
        return r.saida

    def test_aberta_e_sem_dono_libera(self):
        saida = self.libera()
        self.assertIn("issue #7 [OPEN] Tela | responsável: ninguém", saida)
        self.assertNotIn("aviso", saida)

    def test_fechada_bloqueia(self):
        self.issue(estado="CLOSED")
        self.bloqueia("a issue não está aberta")

    def test_com_outra_pessoa_bloqueia(self):
        self.issue(donos=["outra"])
        self.bloqueia("a issue está com outra")

    def test_comigo_libera(self):
        self.issue(donos=["outra", "eu"])
        self.libera()

    def test_sem_saber_quem_sou_issue_com_dono_bloqueia(self):
        del self.gh["api user"]
        self.issue(donos=["outra"])
        self.bloqueia("a issue está com outra")

    def test_pr_aberta_de_outra_pessoa_bloqueia(self):
        self.gh["pr list"] = lista_de_prs(sem_relacao(), pr_aberta())
        self.bloqueia("PR #3 [OPEN] de outra já trata a issue")

    def test_toda_palavra_que_fecha_a_issue_liga_a_pr(self):
        for corpo in ("Closes #7", "fixes #7", "RESOLVES #7"):
            with self.subTest(corpo):
                self.gh["pr list"] = lista_de_prs(sem_relacao(), pr_aberta(corpo=corpo))
                self.bloqueia("PR #3")

    def test_minha_pr_aberta_so_avisa(self):
        self.gh["pr list"] = [pr_aberta(autor="eu")]
        self.assertIn("aviso: PR #3 [OPEN] de eu já trata a issue", self.libera())

    def test_pr_fechada_de_outra_pessoa_so_avisa(self):
        self.gh["pr list"] = lista_de_prs(pr_aberta(estado="MERGED"))
        self.assertIn("aviso: PR #3 [MERGED]", self.libera())

    def test_pr_ligada_pelo_nome_da_branch(self):
        self.gh["pr list"] = [pr_aberta(branch="feat/7-tela", corpo=None)]
        self.bloqueia("PR #3")

    def test_numero_maior_nao_casa(self):
        for branch in ("feat/17-x", "feat/71-x"):
            self.git("branch", branch, cwd=self.projeto)
        self.gh["pr list"] = [pr_aberta(branch="feat/17-x", corpo="Closes #70"),
                              pr_aberta(branch="feat/71-x", corpo="Closes #17")]
        saida = self.libera()
        self.assertNotIn("aviso", saida)

    def test_branch_so_no_remoto_avisa(self):
        self.git("update-ref", "refs/remotes/origin/feat/7-tela", "HEAD", cwd=self.projeto)
        self.assertIn("aviso: branch existente: origin/feat/7-tela", self.libera())

    def test_branch_com_o_numero_avisa(self):
        self.git("branch", "feat/7-tela", cwd=self.projeto)
        self.assertIn("aviso: branch existente: feat/7-tela", self.libera())

    def test_gh_falhando_avisa_sem_bloquear(self):
        del self.gh["issue view"]
        del self.gh["pr list"]
        saida = self.libera()
        self.assertIn("aviso: não consegui consultar o GitHub (gh issue view)", saida)
        self.assertIn("aviso: não consegui consultar o GitHub (gh pr list)", saida)


class AntesDaPR(Caso):
    def setUp(self):
        super().setUp()
        self.projeto = self.repo(origem=True)
        self.git("switch", "-q", "-c", "feat/tela", cwd=self.projeto)
        self.resumo = self.escreve(self.projeto, "temp/evidencia/evidencia-7/RESUMO.md", "ok")
        self.gh["pr list"] = []

    def checa(self, corpo=None, *args):
        if corpo is not None:
            args += ("--body-file", self.escreve(self.tmp, "corpo.md", corpo))
        return self.roda("checks.py", "pr", "--issue", "7", *args, cwd=self.projeto)

    def bloqueia(self, trecho, *args):
        r = self.checa(*args)
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: ", r.saida)
        self.assertIn(trecho, r.saida)

    def libera(self, *args):
        r = self.checa(*args)
        self.assertEqual(r.codigo, 0, r.saida)
        return r.saida

    def adr(self, nome="0003-minha.md"):
        self.escreve(self.projeto, f"docs/decisions/{nome}", "adr")
        self.commita(self.projeto)

    def test_gh_ausente_ou_lento_nao_esconde_os_bloqueios(self):
        self.resumo.unlink()
        self.adr()
        for erro in (FileNotFoundError("gh"), subprocess.TimeoutExpired("gh", 60)):
            def falha(pedido, erro=erro):
                raise erro

            with self.subTest(type(erro).__name__):
                self.gh["pr list"] = falha
                r = self.checa()
                self.assertEqual(r.codigo, 1, r.saida)
                self.assertIn("BLOQUEIO: falta a evidência", r.saida)
                self.assertIn("aviso: não consegui consultar o GitHub (gh pr list)", r.saida)

    def test_tudo_certo_libera(self):
        saida = self.libera(f"Closes #7\n\n{SEM_PENDENCIA}\n## Evidência\n[RESUMO.md]({LINK})\n")
        self.assertEqual(saida.strip(), "sem bloqueios")

    def corpo(self, depois_do_closes):
        return f"Closes #7\n\n{depois_do_closes}\n## Evidência\n[RESUMO.md]({LINK})\n"

    def test_commits_da_anterior_ainda_nao_mergeada_nao_bloqueiam_a_pr_dependente(self):
        self.git("switch", "-q", "-c", "feat/anterior", "develop", cwd=self.projeto)
        self.escreve(self.projeto, "docs/decisions/0003-anterior.md", "adr")
        self.commita(self.projeto, "anterior")
        self.git("push", "-q", "origin", "feat/anterior", cwd=self.projeto)
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.git("merge", "-q", "--no-edit", "feat/anterior", cwd=self.projeto)
        self.escreve(self.projeto, "tela.txt", "tela")
        self.commita(self.projeto, "tela")
        self.gh["pr list"] = [{"number": 5, "headRefName": "feat/anterior",
                               "files": [{"path": "docs/decisions/0003-anterior.md"}]}]
        saida = self.libera(self.corpo("Depende de #6 (PR #5): mergear a anterior primeiro.\n\n" + SEM_PENDENCIA))
        self.assertEqual(saida.strip(), "sem bloqueios")

    def test_corpo_sem_a_secao_pendencias_bloqueia(self):
        casos = {
            "sem a seção": "",
            "título de outro nível": "### Pendências\nNenhuma\n",
            "seção só num comentário": "<!--\n## Pendências\nNenhuma\n-->\n",
            "seção só num bloco de código": "```\n## Pendências\nNenhuma\n```\n",
            "seção só num bloco com til": "~~~\n## Pendências\nNenhuma\n~~~\n",
        }
        for nome, texto in casos.items():
            with self.subTest(nome):
                self.bloqueia("não tem a seção '## Pendências'", self.corpo(texto))

    def test_pendencias_vazias_bloqueiam(self):
        casos = {
            "nada": "## Pendências\n",
            "só o comentário do template": "## Pendências\n\n<!-- Sem item, escreva\nNenhuma. -->\n",
            "texto solto": "## Pendências\nconferir depois\n",
            "Nenhuma em outra seção": "## Pendências\n\n## O que ficou de fora\nNenhuma\n",
            "Nenhuma com um item na mesma linha": "## Pendências\nNenhuma além de medir depois da #14\n",
        }
        for nome, texto in casos.items():
            with self.subTest(nome):
                self.bloqueia("não tem item nem a linha 'Nenhuma'", self.corpo(texto))

    def test_pendencia_fora_do_formato_bloqueia(self):
        casos = (
            "- [ ] conferir o corpo",
            "- [ ] lembrete · dev · conferir o corpo",
            "- [ ] espera · equipe · medir",
            "- [ ] espera · agente ·",
            "- [ ] espera - agente - medir",
            "- [] espera · agente · medir",
            "* [ ] espera · agente · medir",
            "  - [ ] espera · agente · medir",
            "- rodar a migração",
            "1. rodar a migração",
        )
        for caixa in casos:
            with self.subTest(caixa):
                texto = f"## Pendências\n- [ ] decisão · dev · escolher o nome\n{caixa}\n"
                self.bloqueia("pendência fora do formato '- [ ] <tipo> · <agente|dev> · <o que fazer>'",
                              self.corpo(texto))

    def test_pendencias_no_formato_liberam(self):
        caixas = "\n".join((
            "- [ ] conferência · agente · conferir o corpo depois do merge",
            "- [ ] espera · agente · medir o tempo · depois de #14",
            "- [x] tarefa sugerida · dev · abrir a issue do relatório: aberta",
            "- [X] Decisão · dev · escolher o nome",
            "- [ ] ação do dev · dev · publicar a versão",
            "  - detalhe do item de cima",
            "- [ ] Decisão · Dev · escolher o provedor",
        ))
        casos = (f"## Pendências\n{caixas}\n", "## Pendências \r\nNenhuma.\r\n", "## Pendências\n- Nenhuma\n",
                 "## Pendências\n**Nenhuma.**\n", "## Pendências\nnenhuma\n")
        for texto in casos:
            with self.subTest(texto):
                self.libera(self.corpo(texto))

    def test_comentario_e_bloco_de_codigo_nao_escondem_a_secao(self):
        exemplo = "- [ ] exemplo solto"
        casos = {
            "comentário citado no meio da frase": "Tira o `<!--` do modelo.\n\n## Pendências\n<!-- x -->\nNenhuma\n",
            "cerca fechada com recuo": "```\nx\n  ```\n\n## Pendências\nNenhuma\n\n```\ny\n```\n",
            "exemplo em bloco com til": f"## Pendências\nNenhuma\n~~~\n{exemplo}\n~~~\n",
            "exemplo em bloco recuado": f"## Pendências\nNenhuma\n    ```md\n    {exemplo}\n    ```\n",
            "crases na mesma linha não abrem bloco": "```x``` é o comando\n## Pendências\nNenhuma\n```\ny\n```\n",
        }
        for nome, texto in casos.items():
            with self.subTest(nome):
                self.libera(self.corpo(texto))

    def test_caixa_fora_da_secao_nao_conta(self):
        fora = "- [ ] Só na liberação: a versão subiu\n"
        self.libera(self.corpo(f"{fora}\n{SEM_PENDENCIA}\n## Outra\n{fora}"))
        self.libera(f"Closes #7\n[RESUMO.md]({LINK})\n\n{SEM_PENDENCIA}\n🤖 Generated with X\n{fora}")

    def test_sem_base_bloqueia(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("branch", "-D", "develop", cwd=self.projeto)
        self.bloqueia("não achei a branch base")

    def test_sem_base_com_base_opcional_avisa_e_confere_o_resto(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("branch", "-D", "develop", cwd=self.projeto)
        self.assertIn("aviso: não achei a branch base", self.libera(None, "--base-opcional"))
        self.resumo.unlink()
        self.bloqueia("falta a evidência", None, "--base-opcional")

    def test_na_propria_base_bloqueia(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.bloqueia("você está na própria base (develop)")

    def test_develop_vale_antes_da_main(self):
        self.git("branch", "main", cwd=self.projeto)
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.bloqueia("própria base (develop)")

    def test_sem_develop_a_base_e_a_main(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("branch", "-m", "develop", "main", cwd=self.projeto)
        self.git("switch", "-q", "main", cwd=self.projeto)
        self.bloqueia("própria base (main)")

    def test_base_so_no_remoto_vale(self):
        self.git("branch", "-D", "develop", cwd=self.projeto)
        self.libera()

    def test_sem_develop_nem_main_a_base_e_a_master(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("branch", "-m", "develop", "master", cwd=self.projeto)
        self.git("switch", "-q", "master", cwd=self.projeto)
        self.bloqueia("própria base (master)")

    def test_base_informada_vence(self):
        self.git("switch", "-q", "-c", "release", cwd=self.projeto)
        self.bloqueia("própria base (release)", None, "--base", "release")

    def test_evidencia_de_outra_issue_nao_vale(self):
        self.resumo.unlink()
        self.escreve(self.projeto, "temp/evidencia/evidencia-8/RESUMO.md", "ok")
        self.bloqueia("falta a evidência: temp/evidencia/evidencia-7/RESUMO.md")

    def test_sem_evidencia_bloqueia(self):
        self.resumo.unlink()
        self.bloqueia("falta a evidência: temp/evidencia/evidencia-7/RESUMO.md")

    def test_corpo_sem_closes_bloqueia(self):
        for texto in ("Closes #70", "relacionada a #7"):
            with self.subTest(texto):
                self.bloqueia("não tem 'Closes #7'", f"{texto}\n[RESUMO.md]({LINK})")

    def test_outras_palavras_que_fecham_a_issue_valem(self):
        for texto in ("fixes #7", "Resolves #7", "CLOSES #7"):
            with self.subTest(texto):
                self.libera(f"{texto}\n[RESUMO.md]({LINK})\n{SEM_PENDENCIA}")

    def test_caminho_como_texto_nao_vale_como_evidencia(self):
        self.bloqueia("link absoluto para o RESUMO.md", "Closes #7\ndocs/evidencias/7/RESUMO.md")

    def test_link_que_nao_prova_a_evidencia_bloqueia(self):
        sha = "a" * 40
        casos = {
            "de branch": LINK.replace(sha, "develop"),
            "de sha curto": LINK.replace(sha, sha[:7]),
            "de outro arquivo": LINK.replace("RESUMO.md", "README.md"),
            "de pasta": LINK.replace("/blob/", "/tree/"),
            "de outro site": LINK.replace("github.com", "exemplo.invalid"),
        }
        for nome, link in casos.items():
            with self.subTest(nome):
                self.bloqueia("link absoluto para o RESUMO.md", f"Closes #7\n[RESUMO.md]({link})")

    def test_arquivo_do_corpo_que_nao_existe_bloqueia(self):
        r = self.checa(None, "--body-file", self.tmp / "nada.md")
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: o arquivo do corpo da PR não existe", r.saida)
        self.assertNotIn("Traceback", r.saida)

    def test_tarefa_sem_numero_dispensa_o_closes(self):
        self.escreve(self.projeto, "temp/evidencia/evidencia-tela/RESUMO.md", "ok")
        corpo = self.escreve(self.tmp, "corpo.md", f"[RESUMO.md]({LINK})\n{SEM_PENDENCIA}")
        r = self.roda("checks.py", "pr", "--issue", "tela", "--body-file", corpo, cwd=self.projeto)
        self.assertEqual(r.codigo, 0, r.saida)

    def test_head_informada_vale_no_lugar_da_branch_atual(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.libera(None, "--head", "feat/tela")
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.bloqueia("própria base (develop)", None, "--head", "develop")

    def test_atraso_e_numero_sao_medidos_na_head_informada(self):
        self.adr()
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.commita(self.projeto, "avanco")
        self.git("push", "-q", cwd=self.projeto)
        self.prs_com("docs/decisions/0003-alheia.md")
        r = self.checa(None, "--head", "feat/tela")
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("aviso: a branch está atrás de origin/develop", r.saida)
        self.assertIn("número 0003 em docs/decisions também usado pela PR #4", r.saida)

    def test_branch_atrasada_avisa(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.commita(self.projeto, "avanco")
        self.git("push", "-q", cwd=self.projeto)
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.assertIn("aviso: a branch está atrás de origin/develop", self.libera())

    def prs_com(self, *arquivos, branch="feat/outra"):
        """A PR da própria branch vem primeiro; a que importa, depois."""
        propria = {"number": 3, "headRefName": "feat/tela",
                   "files": [{"path": "docs/decisions/0003-alheia.md"}]}
        outra = {"number": 4, "headRefName": branch, "files": [{"path": a} for a in arquivos]}
        self.gh["pr list"] = lista_de_prs(propria, outra)

    def test_numero_repetido_com_pr_aberta_bloqueia(self):
        casos = [
            ("docs/decisions/0003-minha.md", "docs/decisions/0003-alheia.md", "0003 em docs/decisions"),
            ("docs/adr/007-minha.md", "docs/adr/007-alheia.md", "007 em docs/adr"),
            ("app/migrations/0012_minha.py", "app/migrations/0012_alheia.py", "0012 em app/migrations"),
            ("db/migrations/005-minha.sql", "db/migrations/005_alheia.sql", "005 em db/migrations"),
        ]
        for meu, _, _ in casos:
            self.escreve(self.projeto, meu, "x")
        self.commita(self.projeto)
        for _, alheio, onde in casos:
            with self.subTest(onde):
                self.prs_com(alheio)
                self.bloqueia(f"número {onde} também usado pela PR #4")

    def test_numero_repetido_sem_remoto_bloqueia(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.adr()
        self.prs_com("docs/decisions/0003-alheia.md")
        self.bloqueia("número 0003 em docs/decisions também usado pela PR #4")

    def test_branch_atrasada_sem_remoto_avisa(self):
        self.git("remote", "remove", "origin", cwd=self.projeto)
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.commita(self.projeto, "avanco")
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.assertIn("aviso: a branch está atrás de develop", self.libera())

    def test_numero_que_nao_conflita_libera(self):
        self.adr()
        casos = {
            "outro número": "docs/decisions/0004-alheia.md",
            "outra pasta": "docs/adr/0003-alheia.md",
            "o mesmo arquivo": "docs/decisions/0003-minha.md",
        }
        for nome, arquivo in casos.items():
            with self.subTest(nome):
                self.prs_com(arquivo)
                self.libera()
        with self.subTest("a própria branch"):
            self.prs_com("docs/decisions/0003-alheia.md", branch="feat/tela")
            self.libera()

    def test_alterar_arquivo_numerado_que_ja_existe_libera(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.adr("0001-antiga.md")
        self.git("push", "-q", cwd=self.projeto)
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.git("merge", "-q", "--ff-only", "develop", cwd=self.projeto)
        self.escreve(self.projeto, "docs/decisions/0001-antiga.md", "mudou")
        self.commita(self.projeto)
        self.prs_com("docs/decisions/0001-alheia.md")
        self.libera()

    def test_sem_arquivo_numerado_nao_consulta_o_github(self):
        self.libera()
        self.assertEqual(self.chamadas_gh, [])

    def licoes(self, texto):
        self.escreve(self.projeto, "docs/licoes.md", texto)
        self.commita(self.projeto)

    def test_licoes_acima_do_limite_bloqueia(self):
        self.licoes("a" * 4001)
        self.bloqueia("docs/licoes.md passa de 4000 caracteres (4001)")

    def test_licoes_no_limite_libera(self):
        # o limite conta caracteres: acentuado, o mesmo texto tem o dobro de bytes
        self.licoes("é" * 4000)
        self.libera()

    def test_espaco_no_fim_conta_no_limite(self):
        self.licoes("a" * 4000 + "\n")
        self.bloqueia("docs/licoes.md passa de 4000 caracteres (4001)")

    def test_marca_de_utf8_nao_conta_no_limite(self):
        self.licoes("\ufeff" + "a" * 4000)
        self.libera()

    def test_licoes_que_a_branch_nao_tocou_nao_bloqueia(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.licoes("a" * 4001)
        self.git("push", "-q", cwd=self.projeto)
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.git("merge", "-q", "--ff-only", "develop", cwd=self.projeto)
        self.libera()

    def test_licoes_apagadas_liberam(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.licoes("a")
        self.git("push", "-q", cwd=self.projeto)
        self.git("switch", "-q", "feat/tela", cwd=self.projeto)
        self.git("merge", "-q", "--ff-only", "develop", cwd=self.projeto)
        self.git("rm", "-q", "docs/licoes.md", cwd=self.projeto)
        self.commita(self.projeto)
        self.libera()

    def test_limite_e_medido_na_head_informada(self):
        self.licoes("a" * 4001)
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.bloqueia("docs/licoes.md passa de 4000 caracteres (4001)", None, "--head", "feat/tela")

    def test_limite_vale_rodando_de_uma_subpasta(self):
        self.licoes("a" * 4001)
        r = self.roda("checks.py", "pr", "--issue", "7", cwd=self.projeto / "docs")
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: docs/licoes.md passa de 4000 caracteres", r.saida)


class Seguranca(Caso):
    def setUp(self):
        super().setUp()
        self.projeto = self.repo()
        self.escreve(self.projeto, "app.py", "x = 1\n")
        self.commita(self.projeto, "base")
        self.git("switch", "-qc", "feat/7-tela", cwd=self.projeto)

    def checa(self, *args, pasta=None):
        return self.roda("checks.py", "seguranca", *args, cwd=pasta or self.projeto)

    def muda(self, caminho, texto):
        self.escreve(self.projeto, caminho, texto)
        self.commita(self.projeto, caminho)

    def pede(self, *motivos):
        r = self.checa()
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertEqual(r.saida.splitlines(), [
            *motivos, "intervalo: develop...HEAD",
            "aviso: sem o remoto origin o /security-review não roda; anote na evidência",
            "segurança: pede /security-review"])

    def nao_pede(self):
        r = self.checa()
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertEqual(r.saida.splitlines(), ["segurança: não pede"])

    def test_mudanca_comum_nao_pede(self):
        self.muda("app.py", "x = 2\n")
        self.nao_pede()

    def test_sem_mudanca_nao_pede(self):
        self.nao_pede()

    def test_cada_caminho_sensivel_pede(self):
        casos = {
            ".github/workflows/ci.yml": "automação ou hook",
            "hooks/hooks.json": "automação ou hook",
            ".claude/settings.json": "permissões do Claude Code",
            ".husky/pre-commit": "automação ou hook",
            "plugins/x/hooks/portao.py": "automação ou hook",
            "app/.env.example": "ambiente ou contêiner",
            "Dockerfile": "ambiente ou contêiner",
            "api.Dockerfile": "ambiente ou contêiner",
            "docker-compose.yml": "ambiente ou contêiner",
            "web/package-lock.json": "dependências",
            "requirements-dev.txt": "dependências",
            "app/Auth/regras.py": "nome de acesso ou segredo",
            "tela_login.py": "nome de acesso ou segredo",
        }
        for caminho, regra in casos.items():
            with self.subTest(caminho):
                self.git("switch", "-q", "develop", cwd=self.projeto)
                self.git("switch", "-qC", "feat/7-caso", cwd=self.projeto)
                self.muda(caminho, "y = 1\n")
                self.pede(f"{caminho}: {regra}")

    def test_cada_linha_sensivel_pede(self):
        casos = {
            "subprocess.run(comando)": "execução de comando",
            "eval(texto)": "execução de comando",
            "con.execute(consulta)": "consulta ao banco",
            "con.executescript(consulta)": "consulta ao banco",
            "cur.executemany(consulta, v)": "consulta ao banco",
            "st.executeQuery(consulta)": "consulta ao banco",
            "db.$queryRawUnsafe(consulta)": "consulta ao banco",
            "execSync(comando)": "execução de comando",
            "execFile(comando, args)": "execução de comando",
            "spawn(comando)": "execução de comando",
            "spawnSync(comando)": "execução de comando",
            "caixa.outerHTML = nome": "HTML ou desserialização sem proteção",
            "caixa.insertAdjacentHTML('beforeend', nome)": "HTML ou desserialização sem proteção",
            "prisma.$queryRaw`select ${id}`": "consulta ao banco",
            "prisma.$executeRaw`delete ${id}`": "consulta ao banco",
            "os.popen(comando)": "execução de comando",
            "tela.innerHTML = nome": "HTML ou desserialização sem proteção",
            "dados = pickle.loads(corpo)": "HTML ou desserialização sem proteção",
            "API_KEY = le()": "segredo ou TLS",
            "get(url, verify=False)": "segredo ou TLS",
        }
        for linha, regra in casos.items():
            with self.subTest(linha):
                self.muda("app.py", linha + "\n")
                self.pede(f"app.py: {regra}")

    def test_contato_externo_pede(self):
        casos = {
            '@app.route("/pedidos")': "entrada de fora",
            '@router.post("")': "entrada de fora",
            '@bp.api.get(f"/{versao}/pedidos")': "entrada de fora",
            "router.get('/pedidos', lista)": "entrada de fora",
            "app.use(`/api`, rotas)": "entrada de fora",
            '@GetMapping("/pedidos")': "entrada de fora",
            "@Post()": "entrada de fora",
            '[HttpGet("pedidos")]': "entrada de fora",
            'app.MapPost("/pedidos", Cria)': "entrada de fora",
            'http.HandleFunc("/", raiz)': "entrada de fora",
            'urlpatterns = [path("pedidos/", lista)]': "entrada de fora",
            "export async function POST(pedido) {": "entrada de fora",
            'nome = request.args["nome"]': "entrada de fora",
            "const { id } = req.params": "entrada de fora",
            "def recebe_Webhook(corpo):": "entrada de fora",
            "r = requests.get(url)": "chamada de rede",
            "async with httpx.AsyncClient() as c:": "chamada de rede",
            "import urllib.request": "chamada de rede",
            "with urlopen(url) as r:": "chamada de rede",
            "const r = await fetch(url)": "chamada de rede",
            "import axios from 'axios'": "chamada de rede",
            "private final HttpClient cliente;": "chamada de rede",
            "const s = new WebSocket(url)": "chamada de rede",
            "https.request(opcoes, trata)": "chamada de rede",
            "resp, err := http.Get(url)": "chamada de rede",
            "s = socket.socket()": "chamada de rede",
            "@router.post(": "entrada de fora",
            "app.get(": "entrada de fora",
            '    path("pedidos/<int:pk>/", views.detalhe),': "entrada de fora",
            "    path(": "entrada de fora",
            're_path(r"^pedidos/$", lista)': "entrada de fora",
            'router.register(r"pedidos", Pedidos)': "entrada de fora",
            "anexo = request.FILES['anexo']": "entrada de fora",
            'quem = request.META["REMOTE_ADDR"]': "entrada de fora",
            "pagina = request.query_params": "entrada de fora",
            "pedido = request.path_params": "entrada de fora",
            "usersRouter.get('/x', trata)": "entrada de fora",
            "router.route('/x')": "entrada de fora",
            "const anexo = req.file": "entrada de fora",
            "await window.fetch(url)": "chamada de rede",
            "async with aiohttp.ClientSession() as s:": "chamada de rede",
        }
        for linha, regra in casos.items():
            with self.subTest(linha):
                self.muda("app.py", linha + "\n")
                self.pede(f"app.py: {regra}")

    def test_o_que_so_parece_contato_externo_nao_pede(self):
        casos = (
            'valor = dados.get("/caminho")',
            "item = cache.delete(chave)",
            "linhas = cursor.fetch(10)",
            "self.prefetch(lista)",
            "requests_feitas = 0",
            "pedido = requests_do_dia.get(1)",
            'caminho = path("pedidos")',
            "@property",
            '@mock.patch("modulo.funcao")',
            "const total = req.total",
            'junto = os.path.join("a", "b")',
            "const perfil = req.filename",
        )
        for linha in casos:
            with self.subTest(linha):
                self.muda("app.py", linha + "\n")
                self.nao_pede()

    def test_nome_de_teste_nao_tira_automacao_nem_ambiente_do_gatilho(self):
        casos = {
            ".github/workflows/test_e2e.yml": "automação ou hook",
            ".github/workflows/integration.test.yml": "automação ou hook",
            "docker-compose.test.yml": "ambiente ou contêiner",
            ".claude/settings.test.json": "permissões do Claude Code",
        }
        for caminho, regra in casos.items():
            with self.subTest(caminho):
                self.git("switch", "-q", "develop", cwd=self.projeto)
                self.git("switch", "-qC", "feat/7-caso", cwd=self.projeto)
                self.muda(caminho, "y = 1\n")
                self.pede(f"{caminho}: {regra}")

    def test_hook_de_front_e_seletor_de_tela_nao_pedem(self):
        self.muda("web/src/hooks/useCart.ts", "const a = document.querySelector(b)\n")
        self.nao_pede()

    def test_diff_relativo_na_configuracao_nao_esconde_a_raiz(self):
        self.muda("app.py", "eval(x)\n")
        self.muda("pacote/outro.py", "y = 1\n")
        self.git("config", "diff.relative", "true", cwd=self.projeto)
        r = self.checa(pasta=self.projeto / "pacote")
        self.assertIn("app.py: execução de comando", r.saida)

    def test_intervalo_usa_a_referencia_do_remoto_sem_aviso(self):
        remoto = self.tmp / "origem.git"
        self.git("init", "-q", "--bare", str(remoto), cwd=self.tmp)
        self.git("remote", "add", "origin", str(remoto), cwd=self.projeto)
        self.git("push", "-q", "origin", "develop", cwd=self.projeto)
        self.muda("app.py", "eval(x)\n")
        sem_head = self.checa().saida
        self.assertIn("intervalo: origin/develop...HEAD", sem_head)
        self.assertIn("aviso: sem origin/HEAD o /security-review falha; rode antes: git remote set-head origin -a",
                      sem_head)
        self.git("remote", "set-head", "origin", "develop", cwd=self.projeto)
        self.assertEqual(self.checa().saida.splitlines(), [
            "app.py: execução de comando", "intervalo: origin/develop...HEAD", "segurança: pede /security-review"])

    def test_na_propria_base_bloqueia_em_vez_de_liberar(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.muda("app.py", "eval(x)\n")
        r = self.checa()
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: você está na própria base (develop)", r.saida)
        self.assertNotIn("segurança:", r.saida)

    def test_linha_removida_pede(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.muda("app.py", "confere(password)\n")
        self.git("switch", "-qC", "feat/7-tela", cwd=self.projeto)
        self.muda("app.py", "x = 3\n")
        self.pede("app.py: segredo ou TLS")

    def test_arquivo_apagado_pede(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.muda("antigo.py", "os.system(c)\n")
        self.git("switch", "-qC", "feat/7-tela", cwd=self.projeto)
        self.git("rm", "-q", "antigo.py", cwd=self.projeto)
        self.commita(self.projeto, "apaga")
        self.pede("antigo.py: execução de comando")

    def test_pasta_docs_fora_da_raiz_e_codigo(self):
        self.muda("src/app/docs/rota.py", "eval(x)\n")
        self.pede("src/app/docs/rota.py: execução de comando")

    def test_documento_e_teste_ficam_de_fora(self):
        for caminho in ("guia.md", "docs/exemplo.py", "tests/apoio.py", "test_app.py", "app.test.js", "app_test.go"):
            self.muda(caminho, "subprocess.run(password)\n")
        self.nao_pede()

    def test_linha_que_ja_estava_na_base_nao_conta(self):
        self.git("switch", "-q", "develop", cwd=self.projeto)
        self.muda("app.py", "subprocess.run(c)\nx = 1\n")
        self.git("switch", "-qC", "feat/7-tela", cwd=self.projeto)
        self.muda("app.py", "subprocess.run(c)\nx = 2\n")
        self.nao_pede()

    def test_o_que_nao_foi_commitado_conta(self):
        self.escreve(self.projeto, "app.py", "eval(x)\n")
        self.pede("app.py: execução de comando")

    def test_arquivo_novo_sem_add_avisa(self):
        self.escreve(self.projeto, "novo.py", "eval(x)\n")
        r = self.checa()
        self.assertIn("aviso: arquivo novo sem git add ficou de fora: novo.py", r.saida)

    def test_aviso_de_arquivo_sem_add_mostra_o_acento_e_quantos_sobraram(self):
        for nome in ("a0.py", "a1.py", "a2.py", "a3.py", "ação.py", "z/.env"):
            self.escreve(self.projeto, nome, "y = 1\n")
        self.assertIn("a0.py, a1.py, a2.py, a3.py e mais 2", self.checa().saida)
        for nome in ("a0.py", "a1.py", "a2.py", "a3.py"):
            (self.projeto / nome).unlink()
        self.assertIn("ficou de fora: ação.py, z/.env", self.checa().saida)

    def test_roda_de_uma_subpasta(self):
        self.muda("pacote/app.py", "eval(x)\n")
        r = self.checa(pasta=self.projeto / "pacote")
        self.assertIn("pacote/app.py: execução de comando", r.saida)

    def test_base_informada_vale(self):
        self.muda("app.py", "eval(x)\n")
        self.git("branch", "marco", cwd=self.projeto)
        r = self.checa("--base", "marco")
        self.assertIn("segurança: não pede", r.saida)

    def test_base_que_nao_existe_bloqueia_em_vez_de_liberar(self):
        r = self.checa("--base", "sumida")
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: não consegui ler o diff desde sumida", r.saida)
        self.assertNotIn("segurança:", r.saida)

    def test_sem_branch_base_bloqueia(self):
        self.git("branch", "-qD", "develop", cwd=self.projeto)
        r = self.checa()
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("BLOQUEIO: não achei a branch base", r.saida)


class Decisao(Caso):
    def decide(self, *linhas):
        return self.roda("checks.py", "decisao", *linhas)

    def test_imprime_uma_linha_por_decisao_com_os_dois_textos(self):
        r = self.decide("1.1: aceito · falta o teste da borda · teste escrito",
                        "1.2: descartado · nome pouco claro · é o nome do guia")
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertEqual(r.saida.splitlines(), [
            "DECISÃO 1.1: aceito · falta o teste da borda · teste escrito",
            "DECISÃO 1.2: descartado · nome pouco claro · é o nome do guia"])

    def test_linha_fora_do_formato_nao_imprime_decisao_nenhuma(self):
        boa = "1.1: aceito · falta o teste · teste escrito"
        for ruim in ("1.2: talvez · a · b", "1.2: aceito · só o achado", "1.2: aceito ·  · feito",
                     "1.2: descartado · achado · ", "aceito · a · b", "1.2 aceito · a · b", "x.2: aceito · a · b"):
            with self.subTest(ruim):
                r = self.decide(boa, ruim)
                self.assertEqual(r.codigo, 1, r.saida)
                self.assertNotIn("DECISÃO", r.saida)
                self.assertIn("BLOQUEIO:", r.saida)
                self.assertIn(ruim, r.saida)

    def test_sem_decisao_nenhuma_nao_passa(self):
        self.assertNotEqual(self.decide().codigo, 0)


if __name__ == "__main__":
    unittest.main()
