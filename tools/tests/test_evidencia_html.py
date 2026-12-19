import base64
import json
from datetime import datetime

from apoio import Caso

PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")

RESUMO = """# #7 · A lista passou a filtrar

Issue #7 · **PR NÃO ABERTA**

## O que falta você decidir

Próximo passo: abrir a PR <script>alert(1)</script> {{risco}}

## O que foi feito

Um filtro.

### Passo a passo

1. Abra a lista.
   ![tela](01.png)
2. Filtre.
   ![fora](../segredo.png)

## Apêndice

nao deve aparecer
"""


class Pagina(Caso):
    def prepara(self, resumo=RESUMO):
        raiz = self.repo()
        self.git("checkout", "-q", "-b", "7-filtro", cwd=raiz)
        self.escreve(raiz, "app.py", "a\nb\n")
        self.escreve(raiz, "tests/test_app.py", "c\n")
        self.commita(raiz)
        pasta = raiz / "temp/evidencia/evidencia-7"
        self.escreve(pasta, "RESUMO.md", resumo)
        (pasta / "01.png").write_bytes(PNG)
        (pasta.parent / "segredo.png").write_bytes(PNG)
        return raiz

    def gera(self, raiz, *args):
        r = self.roda("evidencia_html.py", "temp/evidencia/evidencia-7", "--sem-medir", *args, cwd=raiz)
        self.assertEqual(r.codigo, 0, r.saida)
        return r.saida, (raiz / "temp/evidencia/evidencia-7.html").read_text(encoding="utf-8")

    def test_monta_com_prints_numeros_e_texto_escapado(self):
        _, pagina = self.gera(self.prepara())
        self.assertIn("A lista passou a filtrar</h1>", pagina)
        self.assertIn("data:image/png;base64,", pagina)
        self.assertEqual(pagina.count("data:image/png"), 1)  # o print de fora da pasta não entra
        self.assertIn("print não encontrado", pagina)
        self.assertNotIn("<script>", pagina)
        self.assertIn("{{risco}}", pagina)  # marcador escrito no resumo fica como texto
        self.assertNotIn("nao deve aparecer", pagina)
        self.assertNotIn("Risco que continua", pagina)  # seção ausente não vira cartão
        self.assertIn("<td>Produto</td><td>0</td><td>1</td><td>0</td><td>+2 −0</td>", pagina)
        self.assertIn("não medido</b><span>custo estimado", pagina)
        self.assertIn("AINDA NÃO ENTREGUE", pagina)

    def test_sem_print_vira_fluxo(self):
        _, pagina = self.gera(self.prepara("# T\n\n## Passo a passo\n\n1. Um\n2. Dois\n"))
        self.assertIn('class="fluxo"', pagina)

    def test_texto_fora_da_lista_e_print_com_espaco(self):
        raiz = self.prepara("# T\n\n## Passo a passo\n\nAntes.\n\n1. Um\n   ![a](tela 1.png)\n\nDepois.\n")
        (raiz / "temp/evidencia/evidencia-7/tela 1.png").write_bytes(PNG)
        pagina = self.gera(raiz)[1]
        self.assertIn("<p>Antes.</p>", pagina)
        self.assertIn("<p>Depois.</p>", pagina)
        self.assertIn("data:image/png", pagina)

    def test_entregue_na_develop(self):
        raiz = self.prepara()
        self.git("checkout", "-q", "develop", cwd=raiz)
        self.git("merge", "-q", "--no-ff", "-m", "Merge pull request #9 from dono/7-filtro", "7-filtro", cwd=raiz)
        self.git("checkout", "-q", "7-filtro", cwd=raiz)
        self.assertIn("ENTREGUE NA DEVELOP · FALTA LIBERAR", self.gera(raiz)[1])
        self.escreve(raiz, "novo.py", "d\n")
        self.commita(raiz)
        self.assertIn("HÁ COMMITS FORA", self.gera(raiz)[1])

    def test_modelo_da_maquina_vale_sobre_o_basico_e_o_do_projeto_sobre_os_dois(self):
        raiz = self.prepara()
        self.assertEqual(self.roda("evidencia_html.py", "--copiar-modelo", cwd=raiz).codigo, 0)
        self.assertEqual(self.roda("evidencia_html.py", "--copiar-modelo", cwd=raiz).codigo, 1)
        meu = self.casa / ".gateflow/modelos/evidencia.html"
        meu.write_text("MEU {{titulo}}", encoding="utf-8")
        saida, pagina = self.gera(raiz)
        self.assertTrue(pagina.startswith("MEU "))
        self.assertIn("AVISO", saida)
        self.escreve(meu.parent, "projeto.html", "DO PROJETO {{titulo}}")
        self.assertTrue(self.gera(raiz)[1].startswith("DO PROJETO "))

    def test_semana_soma_so_o_projeto_e_o_periodo(self):
        raiz = self.prepara()
        agora = datetime.now().astimezone().isoformat()
        nome = raiz.as_posix().casefold() if raiz.drive else raiz.as_posix()
        base = {"projeto": nome, "usd": 1.5, "ativo_min": 10, "datas": {"merge": agora}}
        linhas = [{**base, "branch": "7-a"}, {**base, "branch": "velha", "datas": {"merge": "2000-01-01T00:00:00+00:00"}},
                  {**base, "branch": "outra", "projeto": "x"}]
        self.escreve(self.casa, ".gateflow/historico.jsonl", "".join(json.dumps(x) + "\n" for x in linhas))
        r = self.roda("evidencia_html.py", "--semana", cwd=raiz)
        self.assertEqual(r.codigo, 0, r.saida)
        pagina = next((raiz / "temp/evidencia").glob("semana-*.html")).read_text(encoding="utf-8")
        self.assertIn("1 tarefa(s)", pagina)
        self.assertIn("US$ 1,50", pagina)
        self.assertNotIn("velha", pagina)
