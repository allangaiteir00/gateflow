"""O verifica.py confere a pasta onde ele está: os testes rodam uma cópia em um plugin mínimo."""

import json
import shutil
import unittest

from apoio import TOOLS, Caso

RAIZ_DO_PLUGIN = "${CLAUDE_PLUGIN_ROOT}"
MANIFESTO = ".claude-plugin/plugin.json"
MERCADO = ".claude-plugin/marketplace.json"


def componente(nome="x", descricao="faz algo"):
    campos = {"name": nome, "description": descricao}
    return "---\n" + "".join(f"{k}: {v}\n" for k, v in campos.items() if v is not None) + "---\ntexto\n"


class Plugin(Caso):
    def setUp(self):
        super().setUp()
        self.plugin = self.tmp / "plugin"
        self.manifesto()
        self.mercado()
        self.poe("agents/a.md", componente())
        self.poe("commands/c.md", componente(nome=None))
        self.poe("skills/s/SKILL.md", componente())
        self.copia = self.plugin / "tools/verifica.py"
        self.copia.parent.mkdir()
        shutil.copy(TOOLS / "verifica.py", self.copia)

    def poe(self, caminho, texto):
        return self.escreve(self.plugin, caminho, texto)

    def manifesto(self, versao="1.0.0"):
        self.poe(MANIFESTO, json.dumps({"name": "p", "version": versao}))

    def registro(self, texto):
        self.poe("CHANGELOG.md", texto)

    def mercado(self, **troca):
        dados = {"name": "m", "owner": {"name": "dono"}, "plugins": [{"name": "p", "source": "./"}]}
        self.poe(MERCADO, json.dumps(dados | troca))

    def aprova(self, *args):
        r = self.roda(self.copia, *args)
        self.assertEqual(r.codigo, 0, r.saida)
        self.assertIn("ok: p ", r.saida)

    def reprova(self, trecho, *args):
        r = self.roda(self.copia, *args)
        self.assertEqual(r.codigo, 1, r.saida)
        self.assertIn("ERRO: ", r.saida)
        self.assertIn(trecho, r.saida)


class Conteudo(Plugin):
    def test_plugin_valido(self):
        r = self.roda(self.copia)
        self.assertEqual((r.codigo, r.saida), (0, "ok: p 1.0.0, 3 componentes\n"))

    def test_erro_de_sintaxe(self):
        for caminho in ("tools/ruim.py", "tools/sub/ruim.py"):
            with self.subTest(caminho):
                arquivo = self.poe(caminho, "def (:\n")
                self.reprova(f"{caminho}:1:")
                arquivo.unlink()

    def test_json_invalido(self):
        for arquivo, rotulo in ((MANIFESTO, MANIFESTO), (MERCADO, "marketplace.json")):
            with self.subTest(arquivo):
                self.manifesto()
                self.mercado()
                self.poe(arquivo, "{")
                self.reprova(f"{rotulo}: JSON inválido")

    def test_versao_fora_do_formato(self):
        for versao in ("1.0", "v1.0.0", "1.0.0-rc1"):
            with self.subTest(versao):
                self.manifesto(versao)
                self.reprova("version precisa ser X.Y.Z")

    def test_marketplace_incompleto(self):
        casos = [
            ({"owner": {}}, "faltam name ou owner.name"),
            ({"name": ""}, "faltam name ou owner.name"),
            ({"plugins": []}, 'falta a entrada do plugin com source "./"'),
            ({"plugins": [{"name": "outro", "source": "./"}]}, "falta a entrada do plugin"),
            ({"plugins": [{"name": "p", "source": "./sub"}]}, 'com source "./"'),
            ({"plugins": [{"name": "p", "source": "./", "version": "1.0.0"}]}, "a versão fica só no plugin.json"),
        ]
        for troca, erro in casos:
            with self.subTest(erro, troca=troca):
                self.mercado(**troca)
                self.reprova(erro)

    def test_componente_sem_description(self):
        for caminho in ("agents/a.md", "commands/c.md", "skills/s/SKILL.md"):
            with self.subTest(caminho):
                original = (self.plugin / caminho).read_text(encoding="utf-8")
                for vazia in ('""', "''"):
                    self.poe(caminho, componente(descricao=vazia))
                    self.reprova(f"{caminho}: sem description")
                self.poe(caminho, original)

    def test_sem_frontmatter(self):
        self.poe("agents/a.md", "texto\n")
        self.reprova("agents/a.md: sem description")

    def test_agente_e_skill_exigem_name(self):
        for caminho in ("agents/a.md", "skills/s/SKILL.md"):
            with self.subTest(caminho):
                original = (self.plugin / caminho).read_text(encoding="utf-8")
                self.poe(caminho, componente(nome=None))
                self.reprova(f"{caminho}: sem name")
                self.poe(caminho, original)

    def test_limite_da_description_do_agente(self):
        self.poe("agents/a.md", componente(descricao="a" * 550))
        self.aprova()
        self.poe("agents/a.md", componente(descricao="a" * 551))
        self.reprova("agents/a.md: description com 551 caracteres (limite 550)")

    def test_limite_so_vale_para_agente(self):
        self.poe("skills/s/SKILL.md", componente(descricao="a" * 600))
        self.aprova()

    def test_corpo_de_comando_e_skill_abaixo_de_500_linhas(self):
        for caminho, nome in (("commands/c.md", None), ("skills/s/SKILL.md", "x")):
            self.poe(caminho, componente(nome=nome) + "l\n" * 498)  # com "texto", 499
            self.aprova()
            self.poe(caminho, componente(nome=nome) + "l\n" * 499)
            self.reprova(f"{caminho}: corpo com 500 linhas")
            self.poe(caminho, componente(nome=nome))

    def test_caminho_citado_que_nao_existe(self):
        for marca in (RAIZ_DO_PLUGIN, "<plugin>", "<RAIZ>"):
            with self.subTest(marca):
                self.poe("docs/guia.md", f"veja `{marca}/references/some.md`.\n")
                self.reprova("docs/guia.md: cita references/some.md, que não existe")

    def test_gerados_nao_liberam_o_resto_de_tools(self):
        self.poe("docs/guia.md", "<plugin>/tools/some.py\n")
        self.reprova("docs/guia.md: cita tools/some.py, que não existe")

    def test_caminho_citado_que_existe_ou_e_gerado(self):
        self.poe("docs/guia.md", "<plugin>/agents/a.md e <plugin>/tools/ux-check/screenshots/x.png\n")
        self.aprova()

    def test_hook_com_json_invalido(self):
        self.poe("hooks/hooks.json", "{")
        self.reprova("hooks/hooks.json: JSON inválido")

    def test_hook_cita_arquivo_do_plugin(self):
        comando = json.dumps({"hooks": {"x": f'python "{RAIZ_DO_PLUGIN}/tools/some.py"'}})
        self.poe("hooks/hooks.json", comando)
        self.reprova("hooks/hooks.json: cita tools/some.py, que não existe")
        self.poe("tools/some.py", "")
        self.aprova()

    def test_nao_le_dependencia_nem_temporario(self):
        for caminho in ("tools/ux-check/node_modules/x/README.md", "temp/nota.md"):
            self.poe(caminho, "<plugin>/some.md\n")
        self.aprova()


class Nota(Plugin):
    def test_imprime_so_a_secao_da_versao_atual(self):
        self.registro("# Mudanças\n\n## 1.0.1\n- depois\n\n## 1.0.0 · 2026-01-01\n- primeiro\n\n### Detalhe\n- x\n"
                      "\n## 0.9.0\n- antes\n")
        r = self.roda(self.copia, "--nota")
        self.assertEqual((r.codigo, r.saida), (0, "- primeiro\n\n### Detalhe\n- x\n"))

    def test_sem_a_secao_reprova(self):
        self.registro("## 0.9.0\n- antes\n")
        self.reprova("CHANGELOG.md sem a seção da versão 1.0.0", "--nota")


class Versao(Plugin):
    def setUp(self):
        super().setUp()
        self.git("init", "-q", "-b", "main", cwd=self.plugin)
        self.commita(self.plugin)

    def test_mudou_o_plugin_sem_subir_a_versao(self):
        self.poe("agents/a.md", componente(descricao="outra"))
        self.reprova("o plugin mudou e a versão não subiu (main está em 1.0.0)", "--base", "main")

    def test_versao_menor_reprova(self):
        for anterior, nova in (("1.0.0", "0.9.1"), ("1.0.10", "1.0.9")):
            with self.subTest(nova):
                self.manifesto(anterior)
                self.commita(self.plugin)
                self.manifesto(nova)
                self.reprova("a versão não subiu", "--base", "HEAD")

    def test_versao_compara_numero_e_nao_texto(self):
        self.manifesto("1.9.0")
        self.commita(self.plugin)
        self.manifesto("1.10.0")
        self.registro("## 1.10.0\n- algo\n")
        self.aprova("--base", "HEAD")

    def test_toda_pasta_do_plugin_pede_versao(self):
        for caminho in (".claude-plugin/novo.json", "agents/b.txt", "commands/b.txt", "hooks/b.txt",
                        "references/b.md", "skills/s/b.txt", "tools/b.py"):
            with self.subTest(caminho):
                self.poe(caminho, "")
                self.commita(self.plugin)
                self.reprova("a versão não subiu", "--base", "HEAD~1")

    def test_base_sem_manifesto_reprova(self):
        self.git("rm", "-q", "--cached", MANIFESTO, cwd=self.plugin)
        self.git("commit", "-q", "-m", "sem manifesto", cwd=self.plugin)
        self.reprova("não consegui comparar com HEAD", "--base", "HEAD")

    def test_mudou_e_subiu_a_versao(self):
        self.poe("agents/a.md", componente(descricao="outra"))
        self.manifesto("1.0.1")
        self.registro("# Mudanças\n\n## 1.0.1 · 2026-01-02\n- algo\n")
        self.aprova("--base", "main")

    def test_versao_nova_sem_secao_no_registro(self):
        self.manifesto("1.0.1")
        casos = {
            "sem arquivo": None,
            "só a versão anterior": "## 1.0.0\n- algo\n",
            "número que só começa igual": "## 1.0.10\n- algo\n",
            "seção vazia": "## 1.0.1\n\n## 1.0.0\n- algo\n",
        }
        for caso, texto in casos.items():
            with self.subTest(caso):
                if texto is not None:
                    self.registro(texto)
                self.reprova("CHANGELOG.md: falta a seção da versão 1.0.1", "--base", "main")

    def test_so_documentacao_nao_pede_versao(self):
        self.poe("docs/guia.md", "texto\n")
        self.poe("README.md", "texto\n")
        self.commita(self.plugin)
        self.aprova("--base", "HEAD~1")

    def test_sem_base_nao_cobra_versao(self):
        self.poe("agents/a.md", componente(descricao="outra"))
        self.aprova()

    def test_base_inexistente_reprova(self):
        self.reprova("não consegui comparar com origin/nada", "--base", "origin/nada")


if __name__ == "__main__":
    unittest.main()
