"""Estimativa de custo e de tempo da IA de um conjunto de tarefas, antes de começar, pelo histórico por tarefa
(~/.yuni/historico.jsonl, de historico.py). A divisão em tarefas vem pronta num arquivo; a conta é toda daqui, e a
mesma divisão com o mesmo histórico dá o mesmo resultado.

  python estima.py DIVISAO.json [--project PASTA] [--antes AAAA-MM-DD[THH:MM]] [--salva]
DIVISAO.json: {"nome": "...", "epic": 12, "modelo": "claude-...", "tarefas": [{"titulo": "...", "tamanho": "M",
"tipo": "feat", "linhas": 300, "issue": 13}]}. `nome` e `tarefas` são obrigatórios; cada tarefa tem `titulo` e
`tamanho` (P, M ou G) ou `linhas` (as adicionadas que se espera, de código, teste e texto), de onde o tamanho sai.
`tipo` é o prefixo que a branch teria (feat, fix, docs, chore); `modelo` é o da conversa que vai conduzir as tarefas.
Tamanho: P até 100 linhas adicionadas, M até 500, G acima; na tarefa do histórico, a soma de código, teste e texto.
Base: só tarefa entregue (com merge reconhecido) e com consumo medido; --antes deixa só as mergeadas antes da data
(hora local), para estimar o que já foi feito sem olhar para ele. Modelo da tarefa do histórico é o principal dela
(historico.py). Cada tarefa da divisão usa o grupo mais parecido que tenha pelo menos 5 casos, nesta ordem: projeto,
modelo, tipo e tamanho; projeto, modelo e tamanho; projeto e modelo; modelo; projeto e tamanho; projeto; tudo. Sem
grupo com 5, vale tudo o que houver, dito como poucos casos.
Faixa: a mediana, com o 1º e o 3º quartil; com poucos casos, da metade do menor ao maior mais 50%. O total soma as
medianas e as pontas. O prazo no calendário sai do tempo corrido das conversas das mesmas tarefas, uma por vez; sem
esse tempo na base, não é estimado. Sem histórico não há número: a tarefa sai "não estimado".
--salva grava a estimativa em ~/.yuni/estimativas.jsonl, uma linha por projeto e nome; a mesma substitui a
anterior. Código de saída 1 só com divisão inválida.
Acerto das anteriores: a saída diz quantas estimativas do projeto já foram comparadas com o realizado
(~/.yuni/comparacoes.jsonl, de compara.py), em quantas o real ficou dentro da faixa e o erro de cada uma; só
conta a comparação completa e, com --antes, a que terminou antes da data. Com menos de 3, avisa que ainda não dá
para orçar por ela. A comparação não muda a conta.
"""

import argparse
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))  # o -I tira a pasta do script do caminho de importação

from historico import MEDIDAS, arquivo, familia, git, grava_registro, le_linhas, modelo_principal, projeto  # noqa: E402

LIMITES = (("P", 100), ("M", 500))
TAMANHOS = ("P", "M", "G")
MINIMO = 5
MINIMO_DE_EPICS = 3
NIVEIS = (
    (("projeto", "modelo", "tipo", "tamanho"), "projeto, modelo, tipo e tamanho"),
    (("projeto", "modelo", "tamanho"), "projeto, modelo e tamanho"),
    (("projeto", "modelo"), "projeto e modelo"),
    (("modelo",), "modelo, em qualquer projeto"),
    (("projeto", "tamanho"), "projeto e tamanho, de outros modelos"),
    (("projeto",), "projeto, de outros modelos"),
    ((), "tudo o que há"),
)
CAMPOS = ("usd", "ativo_min", "corrido_min")
FORA = ("Não incluído: a coordenação da fila, a revisão do CI, sessões na nuvem, as horas de pessoa (revisão, "
        "resposta e merge), o retrabalho depois do merge e o planejamento feito fora da conversa da tarefa.")
PRECO_DE_API = ("O custo é estimativa em dólar (US$) pela tabela de preço de API, tirada do que tarefas parecidas "
                "consumiram; não é fatura nem preço de venda.")


def comparacoes():
    return arquivo().with_name("comparacoes.jsonl")


def projeto_de(pasta):
    """O projeto da pasta como o histórico o escreve: o da pasta principal, mesmo a partir de um worktree."""
    listadas = [x[9:] for x in (git(pasta, "worktree", "list", "--porcelain") or "").splitlines()
                if x.startswith("worktree ")]
    return projeto(listadas[0] if listadas else Path(pasta).resolve())


def tamanho_de(linhas):
    return next((nome for nome, teto in LIMITES if linhas <= teto), "G")


def instante(texto):
    """A data com fuso, ou None; a que vem sem fuso é hora local."""
    try:
        quando = datetime.fromisoformat(str(texto))
    except ValueError:
        return None
    return quando if quando.tzinfo else quando.astimezone()


def numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def caso(linha):
    """A tarefa do histórico como base de estimativa, ou None se não foi entregue ou não tem consumo medido."""
    datas = linha.get("datas")
    quando = instante(datas.get("merge")) if isinstance(datas, dict) else None
    if not (quando and numero(linha.get("usd")) and numero(linha.get("ativo_min"))):
        return None
    medido, branch = linha.get("tamanho"), str(linha.get("branch") or "")
    try:
        tamanho = tamanho_de(sum(medido[c]["adicionadas"] for c in MEDIDAS)) if medido else None
    except (KeyError, TypeError):
        tamanho = None
    corrido = linha.get("corrido_min")
    return {"projeto": linha.get("projeto"), "modelo": modelo_principal(linha.get("modelos")),
            "tipo": branch.split("/")[0] if "/" in branch else None, "tamanho": tamanho, "quando": quando,
            "usd": linha["usd"], "ativo_min": linha["ativo_min"], "corrido_min": corrido if numero(corrido) else None}


def quartil(ordenados, q):
    onde = q * (len(ordenados) - 1)
    baixo = int(onde)
    alto = min(baixo + 1, len(ordenados) - 1)
    return ordenados[baixo] + (ordenados[alto] - ordenados[baixo]) * (onde - baixo)


def faixa(valores):
    """{mediana, de, ate} dos valores, ou None sem nenhum; com poucos, a faixa é alargada."""
    ordenados = sorted(valores)
    if not ordenados:
        return None
    de, ate = ((quartil(ordenados, 0.25), quartil(ordenados, 0.75)) if len(ordenados) >= MINIMO
               else (ordenados[0] * 0.5, ordenados[-1] * 1.5))
    return {"mediana": round(statistics.median(ordenados), 2), "de": round(de, 2), "ate": round(ate, 2)}


def base_de(alvo, casos):
    """(casos, descrição) do grupo mais parecido com pelo menos MINIMO casos; sem ele, tudo o que há."""
    for campos, descricao in NIVEIS:
        if any(alvo[c] is None for c in campos):
            continue
        grupo = [x for x in casos if all(x[c] == alvo[c] for c in campos)]
        if len(grupo) >= MINIMO or not campos:
            return grupo, descricao
    return [], NIVEIS[-1][1]


def le_divisao(caminho):
    """A divisão conferida; sai com a lista do que está errado."""
    try:
        d = json.loads(Path(caminho).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as erro:
        sys.exit(f"divisão ilegível ({caminho}): {erro}")
    erros = []
    if not (isinstance(d, dict) and isinstance(d.get("nome"), str) and d["nome"].strip()):
        sys.exit("divisão inválida: falta `nome`")
    if not isinstance(d.get("modelo"), (str, type(None))):
        sys.exit("divisão inválida: `modelo` é um texto")
    tarefas = d.get("tarefas")
    if not (isinstance(tarefas, list) and tarefas):
        sys.exit("divisão inválida: `tarefas` precisa ter pelo menos uma tarefa")
    for i, t in enumerate(tarefas, 1):
        if not (isinstance(t, dict) and isinstance(t.get("titulo"), str) and t["titulo"].strip()):
            erros.append(f"tarefa {i}: falta `titulo`")
            continue
        linhas, tamanho = t.get("linhas"), t.get("tamanho")
        if not isinstance(t.get("tipo"), (str, type(None))):
            erros.append(f"tarefa {i}: `tipo` é um texto (feat, fix, docs ou chore)")
        if linhas is not None and not (numero(linhas) and linhas >= 0):
            erros.append(f"tarefa {i}: `linhas` precisa ser um número")
        elif tamanho is None and linhas is None:
            erros.append(f"tarefa {i}: informe `tamanho` (P, M ou G) ou `linhas`")
        elif tamanho is not None and tamanho not in TAMANHOS:
            erros.append(f"tarefa {i}: `tamanho` é P, M ou G")
    if erros:
        sys.exit("divisão inválida:\n" + "\n".join(f"- {e}" for e in erros))
    return d


def estima(divisao, casos, nome_do_projeto):
    """As tarefas estimadas e o total; o campo sem base fica None."""
    modelo = familia(divisao.get("modelo"))
    tarefas = []
    for t in divisao["tarefas"]:
        linhas = t.get("linhas")
        alvo = {"projeto": nome_do_projeto, "modelo": modelo, "tipo": t.get("tipo") or None,
                "tamanho": t.get("tamanho") or tamanho_de(linhas)}
        grupo, descricao = base_de(alvo, casos)
        tarefas.append({
            "titulo": t["titulo"].strip(), "issue": t.get("issue"), "tamanho": alvo["tamanho"], "tipo": alvo["tipo"],
            "linhas": linhas,
            "base": {"casos": len(grupo), "grupo": descricao, "poucos": 0 < len(grupo) < MINIMO,
                     "do_projeto": all(x["projeto"] == nome_do_projeto for x in grupo),
                     "do_modelo": all(x["modelo"] == modelo for x in grupo)},
            **{c: faixa([x[c] for x in grupo if x[c] is not None]) for c in CAMPOS}})
    total = {c: ({k: round(sum(t[c][k] for t in tarefas), 2) for k in ("mediana", "de", "ate")}
                 if all(t[c] for t in tarefas) else None) for c in CAMPOS}
    com_linhas = [t["linhas"] for t in tarefas if t["linhas"] is not None]
    total["linhas"] = sum(com_linhas) if len(com_linhas) == len(tarefas) else None
    return tarefas, total


def acerto(registros, nome_do_projeto, corte):
    """O que as comparações já feitas no projeto dizem das estimativas dele, em linhas de texto."""
    def posicao(r, campo):
        c = r.get(campo)
        return c.get("posicao") if isinstance(c, dict) else None

    def antes_do_corte(r):
        fim = instante(r.get("terminada_em"))
        return bool(fim and fim < corte)

    feitas = [r for r in registros if r.get("projeto") == nome_do_projeto and (not corte or antes_do_corte(r))]
    completas = [r for r in feitas if r.get("completo") is True and posicao(r, "usd") and posicao(r, "ativo_min")]
    completas.sort(key=lambda r: str(r.get("terminada_em")))
    saida = []
    if completas:
        erros = ", ".join(f"{r.get('nome')} {r['usd']['erro_pct']:+.0f}%" for r in completas[-5:]
                          if numero(r["usd"].get("erro_pct")))
        saida.append(
            f"Estimativas deste projeto já comparadas com o realizado: {len(completas)} epic(s). O custo real ficou "
            f"dentro da faixa em {sum(posicao(r, 'usd') == 'dentro' for r in completas)} e o tempo da IA em "
            f"{sum(posicao(r, 'ativo_min') == 'dentro' for r in completas)}."
            + (f" Erro do custo contra a mediana: {erros}." if erros else ""))
    if len(feitas) > len(completas):
        saida.append(f"{len(feitas) - len(completas)} comparação(ões) com total incompleto não entra(m) nessa conta.")
    if len(completas) < MINIMO_DE_EPICS:
        saida.append(("Nenhuma estimativa deste projeto foi comparada com o realizado" if not completas
                      else f"Poucos epics comparados (menos de {MINIMO_DE_EPICS})")
                     + ": ainda não dá para confiar na estimativa para orçar.")
    return saida


def escreve(f, casas=0, divisor=1):
    if not f:
        return "não estimado"
    return "{:.{c}f} ({:.{c}f} a {:.{c}f})".format(*(f[k] / divisor for k in ("mediana", "de", "ate")), c=casas)


def relatorio(divisao, tarefas, total, usadas, fora, nome_do_projeto, corte, anteriores=()):
    modelo = familia(divisao.get("modelo"))
    saida = [f"# Estimativa: {divisao['nome'].strip()}",
             f"Projeto: {nome_do_projeto} | modelo: {modelo or 'não informado'} | base: {usadas} tarefa(s) entregue(s) "
             f"com consumo medido{f', mergeadas antes de {corte}' if corte else ''}"
             f" ({fora} do histórico de fora: sem merge reconhecido{', ' if corte else ' ou '}sem consumo medido"
             f"{' ou depois do corte' if corte else ''})", "",
             "| Tarefa | Tamanho | Tipo | Linhas esperadas | Custo da IA (US$) | Tempo da IA (min) | Base |",
             "|---|---|---|---|---|---|---|"]
    for i, t in enumerate(tarefas, 1):
        base = (f"{t['base']['casos']} tarefa(s): {t['base']['grupo']}" + (" (poucos casos)" if t["base"]["poucos"] else "")
                if t["base"]["casos"] else "sem histórico")
        saida.append(f"| {i}. {t['titulo'].replace('|', '/')} | {t['tamanho']} | {t['tipo'] or '-'} | "
                     f"{'-' if t['linhas'] is None else t['linhas']} | {escreve(t['usd'], 2)} | "
                     f"{escreve(t['ativo_min'])} | {base} |")
    saida += [f"| **Total ({len(tarefas)} tarefa(s))** | | | {'-' if total['linhas'] is None else total['linhas']} | "
              f"{escreve(total['usd'], 2)} | {escreve(total['ativo_min'])} | |", "",
              "Cada número é a mediana das tarefas da base, com a faixa entre parênteses; o total soma as medianas e as "
              "pontas das faixas."]

    def quantas(teste):
        return sum(1 for t in tarefas if t["base"]["casos"] and teste(t["base"]))

    if not usadas:
        saida.append("Sem histórico de tarefa entregue com consumo medido: nada foi estimado. O `historico.py`, na "
                     "pasta do projeto, preenche o histórico com as tarefas já entregues.")
    if n := quantas(lambda b: b["poucos"]):
        saida.append(f"Poucos casos parecidos em {n} tarefa(s) (menos de {MINIMO}): a faixa foi alargada, da metade do "
                     "menor caso ao maior mais 50%.")
    if n := quantas(lambda b: not b["do_projeto"]):
        saida.append(f"Sem histórico próprio deste projeto que sirva em {n} tarefa(s): a base junta outros projetos e "
                     "o erro tende a ser maior.")
    if not modelo:
        if usadas:
            saida.append("Modelo não informado ou sem preço na tabela: a base junta todos os modelos e o erro tende a "
                         "ser maior.")
    elif n := quantas(lambda b: not b["do_modelo"]):
        saida.append(f"Sem tarefas do modelo {modelo} que sirvam em {n} tarefa(s): custo e tempo vêm de outros "
                     "modelos e o erro tende a ser maior.")
    saida.append("Prazo no calendário (separado do tempo da IA): " + (
        f"cerca de {escreve(total['corrido_min'], 1, 60)} horas corridas, supondo uma tarefa por vez e o dev "
        "respondendo no ritmo das tarefas da base; fila de merge e pausa entre tarefas não entram."
        if total["corrido_min"] else "não estimado, por falta de base."))
    saida += [*anteriores, FORA, PRECO_DE_API]
    return "\n".join(saida)


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("divisao")
    ap.add_argument("--project", dest="projeto", default=".")
    ap.add_argument("--antes")
    ap.add_argument("--salva", action="store_true")
    a = ap.parse_args()
    corte = instante(a.antes) if a.antes else None
    if a.antes and not corte:
        sys.exit("--antes pede uma data: AAAA-MM-DD ou AAAA-MM-DDTHH:MM")
    divisao = le_divisao(a.divisao)
    nome_do_projeto = projeto_de(a.projeto)
    linhas = le_linhas(arquivo())
    casos = [c for c in map(caso, linhas) if c and not (corte and c["quando"] >= corte)]
    tarefas, total = estima(divisao, casos, nome_do_projeto)
    print(relatorio(divisao, tarefas, total, len(casos), len(linhas) - len(casos), nome_do_projeto, a.antes,
                    acerto(le_linhas(comparacoes()), nome_do_projeto, corte)))
    if a.salva:
        nome = divisao["nome"].strip()
        destino = arquivo().with_name("estimativas.jsonl")
        destino.parent.mkdir(parents=True, exist_ok=True)
        grava_registro(destino, {
            "formato": 1, "chave": f"{nome_do_projeto}|{nome}", "projeto": nome_do_projeto, "nome": nome,
            "epic": divisao.get("epic"), "modelo": familia(divisao.get("modelo")), "antes": a.antes,
            "base": {"tarefas": len(casos), "fora": len(linhas) - len(casos)}, "tarefas": tarefas, "total": total,
            "feita_em": datetime.now().astimezone().isoformat(timespec="seconds")})
        print(f"Estimativa gravada em {destino}")


if __name__ == "__main__":
    principal()
