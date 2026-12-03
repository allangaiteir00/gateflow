"""Roda tools/compara.py sobre uma estimativa gravada pelo estima.py e um histórico escrito à mão.

  python -m unittest discover -s tools/tests -v
"""

import json
import unittest

from test_estima import Estima

DEPOIS = "2026-04-01T12:00:00-03:00"
DIVISAO = [{"titulo": "Busca", "tamanho": "M", "tipo": "feat", "linhas": 300, "issue": 13},
           {"titulo": "Filtro", "linhas": 250, "tipo": "feat", "issue": 14}]


class Compara(Estima):
    def estimado(self, tarefas=None, **divisao):
        """A base de cinco tarefas e a estimativa gravada: cada tarefa sai 6.00 (4.00 a 8.00) e 30 (20 a 40)."""
        if not self.n:
            for usd, ativo in ((2, 10), (4, 20), (6, 30), (8, 40), (10, 50)):
                self.tarefa(usd, ativo)
        self.estima(tarefas or DIVISAO, "--salva", **{"epic": 9, **divisao})

    def feita(self, issue, usd, ativo, linhas=300, epic=9, **outros):
        self.tarefa(usd, ativo, linhas=linhas, issue=issue, epic=epic, **{"merge": DEPOIS, **outros})

    def compara(self, *args, codigo=0):
        r = self.roda("compara.py", *args, "--projeto", self.raiz)
        self.assertEqual(r.codigo, codigo, r.saida)
        return r

    def comparadas(self):
        arquivo = self.casa / ".gateflow/comparacoes.jsonl"
        return [json.loads(x) for x in arquivo.read_text(encoding="utf-8").splitlines()] if arquivo.is_file() else []


class Veredito(Compara):
    def test_previsto_realizado_e_erro_por_tarefa_e_no_total(self):
        self.estimado()
        self.feita(13, 7, 45, linhas=420)
        self.feita(14, 5, 25, linhas=200)
        r = self.compara("9")
        linhas = r.saida.splitlines()
        self.assertEqual(linhas[0], "# Previsto contra realizado: Epic de exemplo")
        # o veredito vem antes de qualquer tabela
        self.assertEqual(linhas[2], "- **Custo da IA: ficou dentro da faixa prevista.** Real US$ 12.00, previsto US$ 12.00 "
                                    "(faixa de US$ 8.00 a US$ 16.00): sem erro contra a mediana.")
        self.assertEqual(linhas[3], "- **Tempo da IA: ficou dentro da faixa prevista.** Real 70 min, previsto 60 min "
                                    "(faixa de 40 min a 80 min): 17% acima da mediana.")
        self.assertIn("| 1. Busca (#13) | 6.00 (4.00 a 8.00) | 7.00 | +17%, dentro | 30 (20 a 40) | 45 | +50%, acima | "
                      "300 | 420 | +40% |", r.saida)
        self.assertIn("| 2. Filtro (#14) | 6.00 (4.00 a 8.00) | 5.00 | -17%, dentro | 30 (20 a 40) | 25 | -17%, dentro | "
                      "250 | 200 | -20% |", r.saida)
        self.assertIn("| **Total (2 de 2 medida(s))** | 12.00 (8.00 a 16.00) | 12.00 | +0%, dentro | 60 (40 a 80) | 70 | "
                      "+17%, dentro | 550 | 620 | +13% |", r.saida)
        self.assertIn("epic: #9", r.saida)
        self.assertNotIn("incompleto", r.saida)
        self.assertNotIn("criada", r.saida)
        self.assertNotIn("gravada", r.saida)
        self.assertEqual(self.comparadas(), [])

    def test_acima_da_faixa_diz_quanto_passou_do_teto(self):
        self.estimado()
        self.feita(13, 20, 100)
        self.feita(14, 10, 50)
        r = self.compara()
        self.assertIn("**Custo da IA: ficou acima da faixa prevista.** Real US$ 30.00, previsto US$ 12.00 (faixa de "
                      "US$ 8.00 a US$ 16.00): US$ 14.00 além do teto da faixa, 150% acima da mediana.", r.saida)
        self.assertIn("**Tempo da IA: ficou acima da faixa prevista.** Real 150 min, previsto 60 min (faixa de 40 min a "
                      "80 min): 70 min além do teto da faixa, 150% acima da mediana.", r.saida)

    def test_abaixo_da_faixa_diz_quanto_faltou_para_o_piso(self):
        self.estimado()
        self.feita(13, 1, 5)
        self.feita(14, 1, 5)
        r = self.compara()
        self.assertIn("**Custo da IA: ficou abaixo da faixa prevista.** Real US$ 2.00, previsto US$ 12.00 (faixa de "
                      "US$ 8.00 a US$ 16.00): US$ 6.00 aquém do piso da faixa, 83% abaixo da mediana.", r.saida)

    def test_duas_branches_da_mesma_issue_somam(self):
        self.estimado()
        self.feita(13, 4, 20, linhas=100)
        self.feita(13, 3, 10, linhas=50, tipo="fix")
        self.feita(14, 5, 25)
        r = self.compara()
        self.assertIn("| 1. Busca (#13) | 6.00 (4.00 a 8.00) | 7.00 | +17%, dentro | 30 (20 a 40) | 30 | +0%, dentro | "
                      "300 | 150 | -50% |", r.saida)


    def test_branch_sem_merge_da_mesma_issue_soma_no_consumo_e_e_dita(self):
        self.estimado()
        self.feita(13, 4, 20, linhas=100)
        self.feita(13, 3, 10, linhas=50, tipo="fix", merge=None)
        self.feita(14, 5, 25)
        r = self.compara()
        self.assertIn("| 1. Busca (#13) | 6.00 (4.00 a 8.00) | 7.00 | +17%, dentro | 30 (20 a 40) | 30 | +0%, dentro | "
                      "300 | 100 | -67% |", r.saida)
        self.assertIn("- 1. Busca inclui o consumo de branch sem merge: fix/7-tarefa.", r.saida)

    def test_erro_menor_que_um_por_cento_nao_e_escrito_como_zero(self):
        self.estimado()
        self.feita(13, 6.02, 30)
        self.feita(14, 6.02, 30)
        r = self.compara()
        self.assertIn("(faixa de US$ 8.00 a US$ 16.00): menos de 1% acima da mediana.", r.saida)
        self.assertIn("(faixa de 40 min a 80 min): sem erro contra a mediana.", r.saida)


class NaoMedida(Compara):
    def test_tarefa_sem_medicao_fica_nao_medida_e_o_total_diz_que_esta_incompleto(self):
        self.estimado()
        self.feita(13, 7, 45, linhas=420)
        r = self.compara("--salva")
        self.assertIn("| 2. Filtro (#14) | 6.00 (4.00 a 8.00) | não medida | - | 30 (20 a 40) | não medida | - | 250 | "
                      "não medida | - |", r.saida)
        self.assertIn("Total incompleto: 1 de 2 tarefa(s) da estimativa sem medição; o veredito vale só para as "
                      "medidas.", r.saida)
        self.assertIn("- Não medida: 2. Filtro: sem linha no histórico.", r.saida)
        # o previsto do veredito é só o da tarefa medida, não o do epic inteiro
        self.assertIn("**Custo da IA: ficou dentro da faixa prevista.** Real US$ 7.00, previsto US$ 6.00 (faixa de "
                      "US$ 4.00 a US$ 8.00): 17% acima da mediana.", r.saida)
        self.assertIn("| **Total (1 de 2 medida(s))** | 6.00 (4.00 a 8.00) | 7.00 | +17%, dentro | 30 (20 a 40) | 45 | "
                      "+50%, acima | 300 | 420 | +40% |", r.saida)
        self.assertIn("O `historico.py`, na pasta do projeto, põe no histórico as tarefas já entregues.", r.saida)
        gravada, = self.comparadas()
        self.assertIs(gravada["completo"], False)
        self.assertEqual(gravada["tarefas"], {"estimadas": 2, "medidas": 1, "criadas_depois": 0})

    def test_sem_merge_ou_sem_consumo_nao_e_zero(self):
        self.estimado()
        self.feita(13, 7, 45, merge=None)
        self.feita(14, None, None, nao_medido=["consumo"])
        r = self.compara()
        self.assertIn("- Não medida: 1. Busca: sem merge reconhecido na base.", r.saida)
        self.assertIn("- Não medida: 2. Filtro: consumo não medido.", r.saida)
        self.assertIn("**Custo da IA: sem tarefa estimada e medida, não há o que comparar.**", r.saida)
        self.assertIn("| **Total (0 de 2 medida(s))** | - | - | - | - | - | - | - | - | - |", r.saida)
        self.assertIn("Total incompleto: 2 de 2 tarefa(s)", r.saida)

    def test_tarefa_de_outro_projeto_com_a_mesma_issue_nao_conta(self):
        self.estimado()
        self.feita(13, 7, 45, projeto="/outro/projeto")
        self.assertIn("- Não medida: 1. Busca: sem linha no histórico.", self.compara().saida)

    def test_estimativa_sem_issue_pede_a_issue_e_aceita_pela_posicao(self):
        self.estimado([{"titulo": "Busca", "tamanho": "M", "tipo": "feat"}], epic=None)
        self.feita(13, 7, 45, epic=None)
        r = self.compara()
        self.assertIn("- Não medida: 1. Busca: sem issue na estimativa (informe com --issue).", r.saida)
        self.assertIn("A estimativa não tem o número do epic: tarefa criada depois dela não foi procurada.", r.saida)
        r = self.compara("--issue", "1=13")
        self.assertIn("| 1. Busca (#13) | 6.00 (4.00 a 8.00) | 7.00 | +17%, dentro |", r.saida)
        self.assertNotIn("incompleto", r.saida)
        for errada in ("2=13", "1=treze", "13"):
            self.assertIn("--issue pede POSICAO=NUMERO", self.compara("--issue", errada, codigo=1).saida)

    def test_issue_repetida_em_duas_tarefas_sai_com_erro(self):
        self.estimado()
        self.feita(13, 7, 45)
        r = self.compara("--issue", "2=13", "--salva", codigo=1)
        self.assertIn("issue em mais de uma tarefa da estimativa, o que contaria o realizado dela duas vezes: #13",
                      r.saida)
        self.assertEqual(self.comparadas(), [])


class CriadaDepois(Compara):
    def test_tarefa_criada_depois_aparece_a_parte_e_entra_no_realizado(self):
        self.estimado()
        self.feita(13, 6, 30)
        self.feita(14, 6, 30)
        self.feita(15, 3, 12, linhas=80)
        self.feita(20, 50, 200, epic=8)
        r = self.compara("#9", "--salva")
        self.assertIn("## Tarefas criadas depois da estimativa", r.saida)
        self.assertIn("| #15 (feat/8-tarefa) | 3.00 | 12 | 80 |", r.saida)
        self.assertNotIn("#20", r.saida)
        self.assertIn("**Custo da IA: ficou dentro da faixa prevista.** Real US$ 15.00, previsto US$ 12.00 (faixa de "
                      "US$ 8.00 a US$ 16.00): 25% acima da mediana.", r.saida)
        self.assertIn("O realizado inclui 1 tarefa(s) criada(s) depois da estimativa (US$ 3.00 e 12 min), que ela não "
                      "previa.", r.saida)
        # a tabela das estimadas não soma a criada depois
        self.assertIn("| **Total (2 de 2 medida(s))** | 12.00 (8.00 a 16.00) | 12.00 | +0%, dentro |", r.saida)
        gravada, = self.comparadas()
        self.assertIs(gravada["completo"], True)
        self.assertEqual((gravada["usd"]["real"], gravada["usd"]["criadas_depois"], gravada["usd"]["posicao"]),
                         (15.0, 3.0, "dentro"))
        self.assertEqual(gravada["tarefas"]["criadas_depois"], 1)

    def test_estimativa_sem_a_faixa_de_tempo_ainda_mostra_a_criada_depois(self):
        self.estimado()
        arquivo = self.casa / ".gateflow/estimativas.jsonl"
        gravada = json.loads(arquivo.read_text(encoding="utf-8"))
        for t in gravada["tarefas"]:
            t["ativo_min"] = None
        arquivo.write_text(json.dumps(gravada, ensure_ascii=False) + "\n", encoding="utf-8")
        self.feita(13, 6, 30)
        self.feita(14, 6, 30)
        self.feita(15, 3, 12)
        r = self.compara()
        self.assertIn("**Tempo da IA: sem tarefa estimada e medida, não há o que comparar.**", r.saida)
        self.assertIn("O realizado inclui 1 tarefa(s) criada(s) depois da estimativa (US$ 3.00 e 12 min)", r.saida)
        self.assertIn("2 tarefa(s) medida(s) tinha(m) saído \"não estimado\" em custo ou em tempo: fica(m) fora do veredito desse campo.", r.saida)

    def test_criada_depois_sem_medicao_deixa_o_total_incompleto(self):
        self.estimado()
        self.feita(13, 6, 30)
        self.feita(14, 6, 30)
        self.feita(15, 3, 12, merge=None)
        r = self.compara("--salva")
        self.assertIn("| #15 (feat/8-tarefa) | não medida | não medida | não medida |", r.saida)
        self.assertIn("Total incompleto: 0 de 2 tarefa(s) da estimativa sem medição e 1 criada(s) depois sem medição",
                      r.saida)
        self.assertIs(self.comparadas()[0]["completo"], False)


class Escolha(Compara):
    def test_sem_estimativa_gravada_sai_com_erro(self):
        self.assertIn("não há estimativa gravada deste projeto", self.compara(codigo=1).saida)

    def test_com_mais_de_uma_pede_o_epic_ou_o_nome(self):
        self.estimado()
        self.estimado(nome="Outro epic", epic=10)
        r = self.compara(codigo=1)
        self.assertIn("mais de uma estimativa serve", r.saida)
        self.assertIn("- Epic de exemplo (epic #9)", r.saida)
        self.assertIn("- Outro epic (epic #10)", r.saida)
        self.assertIn("nenhuma estimativa serve", self.compara("11", codigo=1).saida)
        self.assertIn("# Previsto contra realizado: Outro epic", self.compara("10").saida)
        self.assertIn("# Previsto contra realizado: Outro epic", self.compara("outro EPIC").saida)


class EstimativaSeguinte(Compara):
    def epic_comparado(self, nome, epic, issue, usd):
        self.estimado([{"titulo": "Busca", "tamanho": "M", "tipo": "feat", "issue": issue}], nome=nome, epic=epic)
        self.feita(issue, usd, 30, epic=epic)
        self.compara(str(epic), "--salva")

    def test_a_estimativa_seguinte_mostra_quantos_epics_e_em_quantos_o_real_ficou_na_faixa(self):
        self.assertIn("Nenhuma estimativa deste projeto foi comparada com o realizado: ainda não dá para confiar na "
                      "estimativa para orçar.", self.estima().saida)
        self.epic_comparado("Primeiro", 9, 13, 6)
        self.epic_comparado("Segundo", 10, 14, 30)
        r = self.estima()
        self.assertIn("Estimativas deste projeto já comparadas com o realizado: 2 epic(s). O custo real ficou dentro "
                      "da faixa em 1 e o tempo da IA em 2.", r.saida)
        self.assertRegex(r.saida, r"Erro do custo contra a mediana: Primeiro \+0%, Segundo \+\d+%\.")
        self.assertIn("Poucos epics comparados (menos de 3): ainda não dá para confiar na estimativa para orçar.",
                      r.saida)
        self.epic_comparado("Terceiro", 11, 15, 6)
        r = self.estima()
        self.assertIn("já comparadas com o realizado: 3 epic(s).", r.saida)
        self.assertNotIn("ainda não dá para confiar", r.saida)

    def test_comparacao_incompleta_ou_de_outro_projeto_nao_conta(self):
        self.estimado()
        self.feita(13, 6, 30)
        self.compara("--salva")
        with (self.casa / ".gateflow/comparacoes.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"chave": "x|y", "projeto": "/outro/projeto", "nome": "y", "completo": True,
                                 "usd": {"posicao": "dentro"}, "ativo_min": {"posicao": "dentro"}}) + "\n")
            fh.write("linha quebrada\n")
        r = self.estima()
        self.assertIn("1 comparação(ões) com total incompleto não entra(m) nessa conta.", r.saida)
        self.assertIn("Nenhuma estimativa deste projeto foi comparada com o realizado", r.saida)

    def test_antes_so_conta_a_comparacao_terminada_antes_da_data(self):
        self.epic_comparado("Primeiro", 9, 13, 6)
        self.assertIn("já comparadas com o realizado: 1 epic(s).", self.estima(None, "--antes", "2026-04-02").saida)
        self.assertIn("Nenhuma estimativa deste projeto foi comparada", self.estima(None, "--antes", "2026-03-15").saida)

    def test_a_mesma_comparacao_substitui_a_anterior(self):
        self.estimado()
        self.feita(13, 6, 30)
        self.compara("--salva")
        self.feita(14, 6, 30)
        r = self.compara("--salva")
        self.assertIn("Comparação gravada em", r.saida)
        gravada, = self.comparadas()
        self.assertEqual((gravada["chave"], gravada["epic"], gravada["completo"], gravada["tarefas"]["medidas"]),
                         (f"{self.projeto()}|Epic de exemplo", 9, True, 2))
        self.assertTrue(gravada["terminada_em"].startswith("2026-04-01T12:00:00"))


if __name__ == "__main__":
    unittest.main()
