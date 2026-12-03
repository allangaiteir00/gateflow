"""Roda tools/estima.py sobre um histórico escrito à mão: a conta é do script e não muda com a mesma entrada.

  python -m unittest discover -s tools/tests -v
"""

import json
import re
import unittest

from apoio import Caso

FABLE = ["claude-fable-5-2", "claude-sonnet-5-5"]
SONNET = ["claude-haiku-5-5", "claude-sonnet-5-5"]


class Estima(Caso):
    def setUp(self):
        super().setUp()
        self.raiz = self.repo()
        self.n = 0

    def projeto(self):
        c = self.raiz.as_posix()
        return c.casefold() if re.match(r"[A-Za-z]:", c) else c

    def tarefa(self, usd, ativo, linhas=300, tipo="feat", modelos=FABLE, corrido=120.0, projeto=None,
               merge="2026-03-10T12:00:00-03:00", **outros):
        """Uma linha do histórico, como o historico.py a grava."""
        self.n += 1
        projeto = projeto or self.projeto()
        branch = f"{tipo}/{self.n}-tarefa"
        medido = {"origem": "merge", "arquivos": 1, "binarios": 0, "evidencia_arquivos": 0,
                  "codigo": {"arquivos": 1, "adicionadas": linhas, "removidas": 0},
                  "teste": {"arquivos": 0, "adicionadas": 0, "removidas": 0},
                  "texto": {"arquivos": 0, "adicionadas": 0, "removidas": 0}}
        linha = {"formato": 1, "chave": f"{projeto}|{branch}", "projeto": projeto, "branch": branch, "tamanho": medido,
                 "usd": usd, "ativo_min": ativo, "corrido_min": corrido, "modelos": modelos,
                 "datas": {"merge": merge}, "nao_medido": [], **outros}
        destino = self.casa / ".gateflow/historico.jsonl"
        destino.parent.mkdir(exist_ok=True)
        with destino.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(linha, ensure_ascii=False) + "\n")

    def estima(self, tarefas=None, *args, codigo=0, **divisao):
        divisao = {"nome": "Epic de exemplo", "modelo": "claude-fable-5-2",
                   "tarefas": tarefas or [{"titulo": "Busca", "tamanho": "M", "tipo": "feat", "linhas": 300}], **divisao}
        arquivo = self.escreve(self.tmp, "divisao.json", json.dumps(divisao, ensure_ascii=False))
        r = self.roda("estima.py", arquivo, "--projeto", self.raiz, *args)
        self.assertEqual(r.codigo, codigo, r.saida)
        return r

    def gravadas(self):
        arquivo = self.casa / ".gateflow/estimativas.jsonl"
        return [json.loads(x) for x in arquivo.read_text(encoding="utf-8").splitlines()] if arquivo.is_file() else []


class Conta(Estima):
    def test_faixa_por_tarefa_e_total_com_o_numero_de_tarefas_da_base(self):
        for usd, ativo in ((2, 10), (4, 20), (6, 30), (8, 40), (10, 50)):
            self.tarefa(usd, ativo)
        r = self.estima([{"titulo": "Busca", "tamanho": "M", "tipo": "feat", "linhas": 300},
                         {"titulo": "Filtro", "linhas": 250, "tipo": "feat"}])
        self.assertIn("| 1. Busca | M | feat | 300 | 6.00 (4.00 a 8.00) | 30 (20 a 40) | "
                      "5 tarefa(s): projeto, modelo, tipo e tamanho |", r.saida)
        # sem `tamanho`, ele sai das linhas esperadas
        self.assertIn("| 2. Filtro | M | feat | 250 | 6.00 (4.00 a 8.00) |", r.saida)
        self.assertIn("| **Total (2 tarefa(s))** | | | 550 | 12.00 (8.00 a 16.00) | 60 (40 a 80) | |", r.saida)
        self.assertIn("base: 5 tarefa(s) entregue(s) com consumo medido", r.saida)
        self.assertIn("estimativa em dólar (US$) pela tabela de preço de API", r.saida)
        self.assertIn("Não incluído: a coordenação da fila", r.saida)
        self.assertNotIn("Poucos casos", r.saida)
        self.assertNotIn("erro tende a ser maior", r.saida)

    def test_mesma_divisao_e_mesmo_historico_dao_o_mesmo_resultado(self):
        for i in range(7):
            self.tarefa(1.37 * (i + 1), 11.3 * (i + 1), linhas=90 * (i + 1))
        tarefas = [{"titulo": "A", "tamanho": "P"}, {"titulo": "B", "tamanho": "G", "tipo": "fix"}]
        self.assertEqual(self.estima(tarefas).saida, self.estima(tarefas).saida)

    def test_sem_historico_nao_aparece_numero(self):
        r = self.estima()
        self.assertIn("| 1. Busca | M | feat | 300 | não estimado | não estimado | sem histórico |", r.saida)
        self.assertIn("| **Total (1 tarefa(s))** | | | 300 | não estimado | não estimado | |", r.saida)
        self.assertIn("Sem histórico de tarefa entregue com consumo medido: nada foi estimado", r.saida)
        self.assertIn("Prazo no calendário (separado do tempo da IA): não estimado, por falta de base.", r.saida)
        self.assertNotRegex(r.saida.replace("| 300 |", ""), r"\d+\.\d\d|\d+ \(")

    def test_tarefa_sem_merge_ou_sem_consumo_nao_e_base(self):
        self.tarefa(5, 20, merge=None)
        self.tarefa(None, None, nao_medido=["consumo"])
        r = self.estima()
        self.assertIn("base: 0 tarefa(s) entregue(s) com consumo medido (2 do histórico de fora", r.saida)
        self.assertIn("não estimado", r.saida)


class Base(Estima):
    def test_prefere_o_mesmo_tamanho_e_o_mesmo_tipo(self):
        for _ in range(5):
            self.tarefa(3, 15, linhas=300, tipo="feat")
            self.tarefa(1, 5, linhas=300, tipo="fix")
            self.tarefa(20, 90, linhas=900, tipo="feat")
        r = self.estima([{"titulo": "Média", "tamanho": "M", "tipo": "feat"}, {"titulo": "Grande", "tamanho": "G"},
                         {"titulo": "Correção", "tamanho": "M", "tipo": "fix"}])
        self.assertIn("| 1. Média | M | feat | - | 3.00 (3.00 a 3.00) | 15 (15 a 15) | 5 tarefa(s): projeto, modelo, tipo e tamanho |", r.saida)
        self.assertIn("| 2. Grande | G | - | - | 20.00 (20.00 a 20.00) | 90 (90 a 90) | 5 tarefa(s): projeto, modelo e tamanho |", r.saida)
        self.assertIn("| 3. Correção | M | fix | - | 1.00 (1.00 a 1.00) |", r.saida)
        # sem as linhas de uma tarefa, o total de linhas não é somado
        self.assertIn("| **Total (3 tarefa(s))** | | | - | 24.00", r.saida)

    def test_modelo_principal_e_o_mais_caro_e_o_de_subagente_nao_conta(self):
        for _ in range(5):
            self.tarefa(9, 20, modelos=FABLE)
            self.tarefa(6, 45, modelos=SONNET)
        fable = self.estima()
        sonnet = self.estima(modelo="claude-sonnet-5-5")
        self.assertIn("| 9.00 (9.00 a 9.00) | 20 (20 a 20) | 5 tarefa(s)", fable.saida)
        self.assertIn("| 6.00 (6.00 a 6.00) | 45 (45 a 45) | 5 tarefa(s)", sonnet.saida)
        self.assertIn("modelo: sonnet-5-5", sonnet.saida)

    def test_sem_tarefa_do_modelo_usa_as_outras_e_avisa(self):
        for _ in range(5):
            self.tarefa(6, 45, modelos=SONNET)
        r = self.estima()
        self.assertIn("| 6.00 (6.00 a 6.00) | 45 (45 a 45) | 5 tarefa(s): projeto e tamanho, de outros modelos |", r.saida)
        self.assertIn("Sem tarefas do modelo fable-5-2 que sirvam em 1 tarefa(s): custo e tempo vêm de outros modelos "
                      "e o erro tende a ser maior.", r.saida)

    def test_poucos_casos_alargam_a_faixa_e_avisam(self):
        self.tarefa(4, 20)
        self.tarefa(8, 40)
        r = self.estima()
        self.assertIn("| 6.00 (2.00 a 12.00) | 30 (10 a 60) | 2 tarefa(s): tudo o que há (poucos casos) |", r.saida)
        self.assertIn("Poucos casos parecidos em 1 tarefa(s) (menos de 5): a faixa foi alargada", r.saida)
        # os poucos casos são deste projeto e do mesmo modelo: não há aviso de base alheia
        self.assertNotIn("erro tende a ser maior", r.saida)

    def test_poucos_casos_de_outro_projeto_e_modelo_avisam_os_dois(self):
        self.tarefa(4, 20, projeto="/outro/projeto", modelos=SONNET)
        self.tarefa(8, 40)
        r = self.estima()
        self.assertIn("Sem histórico próprio deste projeto que sirva em 1 tarefa(s)", r.saida)
        self.assertIn("Sem tarefas do modelo fable-5-2 que sirvam em 1 tarefa(s)", r.saida)

    def test_linha_do_historico_com_formato_estranho_fica_de_fora(self):
        for _ in range(5):
            self.tarefa(5, 20)
        self.tarefa(50, 200, datas=[])
        self.tarefa(50, 200, tamanho="grande")
        r = self.estima()
        self.assertIn("| 5.00 (5.00 a 5.00) | 20 (20 a 20) | 5 tarefa(s): projeto, modelo, tipo e tamanho |", r.saida)
        self.assertIn("base: 6 tarefa(s) entregue(s) com consumo medido (1 do histórico de fora", r.saida)

    def test_projeto_sem_historico_proprio_usa_o_que_ha_e_avisa(self):
        for _ in range(5):
            self.tarefa(7, 30, projeto="/outro/projeto")
        r = self.estima()
        self.assertIn("| 7.00 (7.00 a 7.00) | 30 (30 a 30) | 5 tarefa(s): modelo, em qualquer projeto |", r.saida)
        self.assertIn("Sem histórico próprio deste projeto que sirva em 1 tarefa(s): a base junta outros projetos e o "
                      "erro tende a ser maior.", r.saida)

    def test_antes_corta_o_historico(self):
        for _ in range(5):
            self.tarefa(2, 10, merge="2026-03-10T12:00:00-03:00")
            self.tarefa(50, 200, merge="2026-03-20T12:00:00-03:00")
        r = self.estima(None, "--antes", "2026-03-15")
        self.assertIn("| 2.00 (2.00 a 2.00) | 10 (10 a 10) | 5 tarefa(s)", r.saida)
        self.assertIn("base: 5 tarefa(s) entregue(s) com consumo medido, mergeadas antes de 2026-03-15 (5 do histórico "
                      "de fora", r.saida)
        self.assertIn("--antes pede uma data", self.estima(None, "--antes", "ontem", codigo=1).saida)


class Prazo(Estima):
    def test_prazo_aparece_separado_com_a_suposicao(self):
        for corrido in (60, 120, 180, 240, 300):
            self.tarefa(5, 20, corrido=corrido)
        r = self.estima()
        self.assertIn("Prazo no calendário (separado do tempo da IA): cerca de 3.0 (2.0 a 4.0) horas corridas, supondo "
                      "uma tarefa por vez", r.saida)

    def test_sem_tempo_corrido_na_base_o_prazo_nao_e_estimado(self):
        for _ in range(5):
            self.tarefa(5, 20, corrido=None)
        r = self.estima()
        self.assertIn("| 5.00 (5.00 a 5.00) | 20 (20 a 20) |", r.saida)
        self.assertIn("Prazo no calendário (separado do tempo da IA): não estimado, por falta de base.", r.saida)


class Guarda(Estima):
    def test_salva_grava_e_a_mesma_estimativa_substitui_a_anterior(self):
        for _ in range(5):
            self.tarefa(5, 20)
        self.assertNotIn("gravada", self.estima().saida)
        self.assertEqual(self.gravadas(), [])
        r = self.estima(None, "--salva", epic=9)
        self.assertIn("Estimativa gravada em", r.saida)
        self.estima([{"titulo": "Busca", "tamanho": "M"}, {"titulo": "Filtro", "tamanho": "M"}], "--salva", epic=9)
        self.estima(None, "--salva", nome="Outra")
        primeira, outra = self.gravadas()
        self.assertEqual((primeira["chave"], primeira["epic"], primeira["modelo"], primeira["base"]),
                         (f"{self.projeto()}|Epic de exemplo", 9, "fable-5-2", {"tarefas": 5, "fora": 0}))
        self.assertEqual(len(primeira["tarefas"]), 2)
        self.assertEqual(primeira["total"]["usd"], {"mediana": 10.0, "de": 10.0, "ate": 10.0})
        self.assertEqual(primeira["tarefas"][0]["base"]["casos"], 5)
        self.assertEqual(outra["nome"], "Outra")

    def test_divisao_invalida_sai_com_erro_e_nao_grava(self):
        r = self.estima([{"titulo": "Sem tamanho"}, {"tamanho": "M"}, {"titulo": "X", "tamanho": "GG"}], "--salva",
                        codigo=1)
        self.assertIn("tarefa 1: informe `tamanho` (P, M ou G) ou `linhas`", r.saida)
        self.assertIn("tarefa 2: falta `titulo`", r.saida)
        self.assertIn("tarefa 3: `tamanho` é P, M ou G", r.saida)
        r = self.estima([{"titulo": "X", "tamanho": "M", "tipo": 5}], codigo=1)
        self.assertIn("tarefa 1: `tipo` é um texto", r.saida)
        self.assertIn("`modelo` é um texto", self.estima(modelo=["x"], codigo=1).saida)
        self.assertEqual(self.gravadas(), [])


if __name__ == "__main__":
    unittest.main()
