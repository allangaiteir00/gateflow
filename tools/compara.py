"""Previsto contra realizado de uma estimativa gravada (~/.yuni/estimativas.jsonl, de estima.py), quando as
tarefas dela terminam. O realizado vem do histórico por tarefa (~/.yuni/historico.jsonl, de historico.py); a conta
é toda daqui.

  python compara.py [ALVO] [--project PASTA] [--issue POSICAO=NUMERO]... [--salva]
ALVO é o número do epic (`9` ou `#9`) ou o nome da estimativa, só entre as do projeto; sem ALVO vale a única que
houver. --issue dá a issue de uma tarefa da estimativa pela posição dela (`--issue 2=57`), para a estimativa feita
antes de as issues existirem.
Realizado de uma tarefa: as linhas do histórico do projeto com a issue dela, somadas quando há mais de uma branch.
Só conta a tarefa entregue (com merge reconhecido) e com consumo medido; a outra fica "não medida", com o motivo, e
não vira zero. Branch da mesma issue sem merge e com consumo medido soma no custo e no tempo da tarefa entregue, e a
saída diz qual; as linhas são só as das branches entregues. Issue repetida em duas tarefas da estimativa é erro. Tarefa criada depois da estimativa é a do histórico com o mesmo epic e issue que a estimativa não
tinha: aparece à parte, e só é procurada quando a estimativa tem o número do epic.
Veredito, de custo e de tempo da IA: o realizado das tarefas estimadas e medidas, mais o das criadas depois, contra a
soma das faixas dessas mesmas tarefas estimadas: dentro, acima ou abaixo da faixa, com a distância até a ponta dela e
o erro contra a mediana. Com tarefa não medida o total é incompleto, e o veredito vale só para as medidas. Linhas são
as adicionadas (código, teste e texto) contra as esperadas, sem faixa.
--salva grava a comparação em ~/.yuni/comparacoes.jsonl, uma linha por projeto e nome; a mesma substitui a
anterior. É dela que o estima.py tira quantas estimativas já foram comparadas e em quantas o real ficou na faixa.
Código de saída 1 sem estimativa que sirva ou com argumento inválido.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))  # o -I tira a pasta do script do caminho de importação

from estima import FORA, comparacoes, escreve, instante, numero, projeto_de  # noqa: E402
from historico import MEDIDAS, arquivo, grava_registro, le_linhas  # noqa: E402

PONTAS = ("mediana", "de", "ate")
# campo, rótulo no veredito, casas e como o valor é escrito
CONSUMO = (("usd", "Custo da IA", 2, "US$ {:.2f}"), ("ativo_min", "Tempo da IA", 0, "{:.0f} min"))
PRECO_DE_API = ("O custo, dos dois lados, é estimativa em dólar (US$) pela tabela de preço de API; não é fatura nem "
                "preço de venda.")


def faixa_de(tarefa, campo):
    """A faixa estimada do campo, ou None quando a tarefa saiu "não estimado" ou a linha veio estranha."""
    f = tarefa.get(campo)
    return f if isinstance(f, dict) and all(numero(f.get(k)) for k in PONTAS) else None


def realizado(linhas):
    """O que a tarefa consumiu, pelas linhas dela no histórico, ou {"motivo": ...} quando não há como medir."""
    if not linhas:
        return {"motivo": "sem linha no histórico"}
    entregues = []
    for x in linhas:
        datas = x.get("datas")
        quando = instante(datas.get("merge")) if isinstance(datas, dict) else None
        if quando:
            entregues.append((quando, x))
    if not entregues:
        return {"motivo": "sem merge reconhecido na base"}
    if not all(numero(x.get("usd")) and numero(x.get("ativo_min")) for _, x in entregues):
        return {"motivo": "consumo não medido"}
    try:
        linhas_reais = sum(x["tamanho"][c]["adicionadas"] for _, x in entregues for c in MEDIDAS)
    except (KeyError, TypeError):
        linhas_reais = None
    # o que a issue gastou em branch que não entrou na base também é custo dela
    feitas = {id(x) for _, x in entregues}
    sem_merge = [x for x in linhas if id(x) not in feitas and numero(x.get("usd")) and numero(x.get("ativo_min"))]
    gastaram = [*(x for _, x in entregues), *sem_merge]
    return {"usd": round(sum(x["usd"] for x in gastaram), 2),
            "ativo_min": round(sum(x["ativo_min"] for x in gastaram), 2), "linhas": linhas_reais,
            "merge": max(quando for quando, _ in entregues).isoformat(timespec="seconds"),
            "branches": sorted(str(x.get("branch")) for _, x in entregues),
            "sem_merge": sorted(str(x.get("branch")) for x in sem_merge)}


def medida(real):
    return "motivo" not in real


def erro(previsto, real):
    return round((real - previsto) / previsto * 100, 1) if previsto else None


def confronto(previsto, real):
    """O real contra a faixa: {previsto, real, erro_pct (contra a mediana), posicao}."""
    return {"previsto": previsto, "real": round(real, 2), "erro_pct": erro(previsto["mediana"], real),
            "posicao": "acima" if real > previsto["ate"] else "abaixo" if real < previsto["de"] else "dentro"}


def compara(estimativa, historico, trocas):
    """(tarefas da estimativa com o realizado, tarefas criadas depois). `historico` é só o do projeto."""
    tarefas = []
    for i, t in enumerate((t for t in estimativa.get("tarefas") or [] if isinstance(t, dict)), 1):
        issue = trocas.get(i, t.get("issue"))
        real = (realizado([x for x in historico if x.get("issue") == issue]) if numero(issue)
                else {"motivo": "sem issue na estimativa (informe com --issue)"})
        tarefas.append({**t, "issue": issue if numero(issue) else None, "real": real})
    estimadas = {t["issue"] for t in tarefas}
    epic, depois = estimativa.get("epic"), {}
    if numero(epic):
        for x in historico:
            if x.get("epic") == epic and numero(x.get("issue")) and x["issue"] not in estimadas:
                depois.setdefault(x["issue"], []).append(x)
    return tarefas, [{"issue": n, "branches": sorted(str(x.get("branch")) for x in linhas), "real": realizado(linhas)}
                     for n, linhas in sorted(depois.items())]


def total(tarefas, extras, campo):
    """O confronto do campo nas tarefas estimadas e medidas, com o das criadas depois somado ao real; None sem par."""
    pares = [(faixa_de(t, campo), t["real"][campo]) for t in tarefas if faixa_de(t, campo) and medida(t["real"])]
    if not pares:
        return None
    das_estimadas = sum(real for _, real in pares)
    por_fora = sum(e["real"][campo] for e in extras if medida(e["real"]))
    c = confronto({k: round(sum(f[k] for f, _ in pares), 2) for k in PONTAS}, das_estimadas + por_fora)
    return {**c, "das_estimadas": round(das_estimadas, 2), "criadas_depois": round(por_fora, 2),
            "sem_as_criadas_depois": confronto(c["previsto"], das_estimadas)}


def total_de_linhas(tarefas, extras):
    pares = [(t["linhas"], t["real"]["linhas"]) for t in tarefas
             if numero(t.get("linhas")) and medida(t["real"]) and t["real"]["linhas"] is not None]
    if not pares:
        return None
    previsto, das_estimadas = sum(p for p, _ in pares), sum(r for _, r in pares)
    por_fora = sum(e["real"]["linhas"] or 0 for e in extras if medida(e["real"]))
    return {"previsto": previsto, "real": das_estimadas + por_fora, "das_estimadas": das_estimadas,
            "erro_pct": erro(previsto, das_estimadas + por_fora)}


def pct(valor):
    return "-" if valor is None else f"{valor:+.0f}%"


def veredito(rotulo, c, molde):
    if not c:
        return f"**{rotulo}: sem tarefa estimada e medida, não há o que comparar.**"
    p, real, e = c["previsto"], c["real"], c["erro_pct"]
    quanto = {"acima": f"{molde.format(real - p['ate'])} além do teto da faixa, ",
              "abaixo": f"{molde.format(p['de'] - real)} aquém do piso da faixa, ", "dentro": ""}[c["posicao"]]
    mediana = ("sem erro contra a mediana" if not e
               else f"{f'{abs(e):.0f}%' if abs(e) >= 0.5 else 'menos de 1%'} {'acima' if e > 0 else 'abaixo'} da mediana")
    return (f"**{rotulo}: ficou {c['posicao']} da faixa prevista.** Real {molde.format(real)}, previsto "
            f"{molde.format(p['mediana'])} (faixa de {molde.format(p['de'])} a {molde.format(p['ate'])}): "
            f"{quanto}{mediana}.")


def celulas(tarefa, campo, casas):
    """Previsto, real e erro de uma tarefa num campo de consumo, como texto da tabela."""
    f, real = faixa_de(tarefa, campo), tarefa["real"]
    if not medida(real):
        return escreve(f, casas), "não medida", "-"
    valor = f"{real[campo]:.{casas}f}"
    if not f:
        return escreve(f, casas), valor, "-"
    c = confronto(f, real[campo])
    return escreve(f, casas), valor, f"{pct(c['erro_pct'])}, {c['posicao']}"


def celulas_de_linhas(tarefa):
    previsto, real = tarefa.get("linhas"), tarefa["real"]
    if not medida(real):
        return "-" if previsto is None else previsto, "não medida", "-"
    if real["linhas"] is None:
        return "-" if previsto is None else previsto, "-", "-"
    return ("-" if previsto is None else previsto, real["linhas"],
            pct(erro(previsto, real["linhas"])) if numero(previsto) else "-")


def relatorio(estimativa, tarefas, extras, totais, linhas, nome_do_projeto):
    medidas = sum(1 for t in tarefas if medida(t["real"]))
    extras_medidas = [e for e in extras if medida(e["real"])]
    saida = [f"# Previsto contra realizado: {estimativa['nome']}", ""]
    saida += ["- " + veredito(rotulo, totais[campo], molde) for campo, rotulo, _, molde in CONSUMO]
    faltam = len(tarefas) - medidas
    sem_faixa = sum(1 for t in tarefas if medida(t["real"]) and not all(faixa_de(t, c) for c, *_ in CONSUMO))
    if faltam or len(extras_medidas) < len(extras):
        saida.append(f"Total incompleto: {faltam} de {len(tarefas)} tarefa(s) da estimativa sem medição"
                     + (f" e {len(extras) - len(extras_medidas)} criada(s) depois sem medição"
                        if len(extras_medidas) < len(extras) else "")
                     + "; o veredito vale só para as medidas.")
    if sem_faixa:
        saida.append(f"{sem_faixa} tarefa(s) medida(s) tinha(m) saído \"não estimado\" em custo ou em tempo: fica(m) fora do veredito desse campo.")
    if extras_medidas and any(totais.values()):
        saida.append(f"O realizado inclui {len(extras_medidas)} tarefa(s) criada(s) depois da estimativa "
                     f"(US$ {sum(e['real']['usd'] for e in extras_medidas):.2f} e "
                     f"{sum(e['real']['ativo_min'] for e in extras_medidas):.0f} min), que ela não previa.")
    epic = estimativa.get("epic")
    saida += ["", f"Projeto: {nome_do_projeto} | epic: {f'#{epic}' if numero(epic) else 'não informado'} | estimativa "
              f"feita em {estimativa.get('feita_em') or 'data desconhecida'}"
              + (f", só com o histórico anterior a {estimativa['antes']}" if estimativa.get("antes") else ""), "",
              "| Tarefa | Custo previsto (US$) | Custo real | Erro | Tempo previsto (min) | Tempo real | Erro | "
              "Linhas previstas | Linhas reais | Erro |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i, t in enumerate(tarefas, 1):
        nome = f"{i}. {str(t.get('titulo')).replace('|', '/')}" + (f" (#{t['issue']})" if t["issue"] else "")
        saida.append(f"| {nome} | " + " | ".join(str(x) for x in (
            *celulas(t, "usd", 2), *celulas(t, "ativo_min", 0), *celulas_de_linhas(t))) + " |")

    def do_total(campo, casas):
        c = totais[campo]
        if not c:
            return "-", "-", "-"
        sem = c["sem_as_criadas_depois"]
        return escreve(c["previsto"], casas), f"{sem['real']:.{casas}f}", f"{pct(sem['erro_pct'])}, {sem['posicao']}"

    saida.append(f"| **Total ({medidas} de {len(tarefas)} medida(s))** | " + " | ".join(str(x) for x in (
        *do_total("usd", 2), *do_total("ativo_min", 0),
        *((linhas["previsto"], linhas["das_estimadas"], pct(erro(linhas["previsto"], linhas["das_estimadas"])))
          if linhas else ("-", "-", "-")))) + " |")
    saida += ["", "O previsto é a mediana, com a faixa entre parênteses; o erro é o real contra a mediana, e diz se o "
              "real ficou dentro, acima ou abaixo da faixa. O total soma só as tarefas estimadas e medidas."]
    for i, t in enumerate(tarefas, 1):
        if not medida(t["real"]):
            saida.append(f"- Não medida: {i}. {t.get('titulo')}: {t['real']['motivo']}.")
    saida += [f"- {nome} inclui o consumo de branch sem merge: {', '.join(real['sem_merge'])}."
              for nome, real in (*((f"{i}. {t.get('titulo')}", t["real"]) for i, t in enumerate(tarefas, 1)),
                                 *((f"#{e['issue']}", e["real"]) for e in extras)) if real.get("sem_merge")]
    if extras:
        saida += ["", "## Tarefas criadas depois da estimativa", "",
                  "| Tarefa | Custo real (US$) | Tempo real (min) | Linhas reais |", "|---|---|---|---|"]
        for e in extras:
            real, nome = e["real"], f"#{e['issue']} ({', '.join(e['branches'])})"
            saida.append(f"| {nome} | {real['usd']:.2f} | {real['ativo_min']:.0f} | "
                         f"{'-' if real['linhas'] is None else real['linhas']} |" if medida(real)
                         else f"| {nome} | não medida | não medida | não medida |")
        saida += [f"- Não medida: #{e['issue']}: {e['real']['motivo']}." for e in extras if not medida(e["real"])]
    elif not numero(epic):
        saida += ["", "A estimativa não tem o número do epic: tarefa criada depois dela não foi procurada."]
    if faltam:
        saida += ["", "O `historico.py`, na pasta do projeto, põe no histórico as tarefas já entregues."]
    saida += ["", FORA, PRECO_DE_API]
    return "\n".join(saida)


def escolhe(estimativas, alvo):
    """A estimativa pedida; sai com a lista quando não há uma só que sirva."""
    achadas = estimativas
    if alvo:
        limpo = alvo.strip().lstrip("#")
        achadas = [e for e in estimativas if limpo.isdigit() and e.get("epic") == int(limpo)] or [
            e for e in estimativas if str(e.get("nome")).casefold() == alvo.strip().casefold()]
    if len(achadas) == 1:
        return achadas[0]
    if not estimativas:
        sys.exit("não há estimativa gravada deste projeto: grave uma com `estima.py DIVISAO.json --salva`")
    lista = "\n".join(f"- {e.get('nome')}" + (f" (epic #{e['epic']})" if numero(e.get("epic")) else "")
                      for e in estimativas)
    sys.exit(("mais de uma estimativa serve" if achadas else "nenhuma estimativa serve")
             + ": informe o epic ou o nome de uma delas\n" + lista)


def le_trocas(pedidas, tarefas):
    trocas = {}
    for pedida in pedidas:
        posicao, _, issue = pedida.partition("=")
        if not (posicao.isdigit() and issue.lstrip("#").isdigit() and 1 <= int(posicao) <= tarefas):
            sys.exit(f"--issue pede POSICAO=NUMERO, com a posição de 1 a {tarefas}: {pedida}")
        trocas[int(posicao)] = int(issue.lstrip("#"))
    return trocas


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("alvo", nargs="?")
    ap.add_argument("--project", dest="projeto", default=".")
    ap.add_argument("--issue", action="append", default=[])
    ap.add_argument("--salva", action="store_true")
    a = ap.parse_args()
    nome_do_projeto = projeto_de(a.projeto)
    estimativa = escolhe([e for e in le_linhas(arquivo().with_name("estimativas.jsonl"))
                          if e.get("projeto") == nome_do_projeto and isinstance(e.get("nome"), str)], a.alvo)
    trocas = le_trocas(a.issue, len([t for t in estimativa.get("tarefas") or [] if isinstance(t, dict)]))
    historico = [x for x in le_linhas(arquivo()) if x.get("projeto") == nome_do_projeto]
    tarefas, extras = compara(estimativa, historico, trocas)
    issues = [t["issue"] for t in tarefas if t["issue"] is not None]
    if repetidas := sorted({n for n in issues if issues.count(n) > 1}):
        sys.exit("issue em mais de uma tarefa da estimativa, o que contaria o realizado dela duas vezes: "
                 + ", ".join(f"#{n}" for n in repetidas))
    totais = {campo: total(tarefas, extras, campo) for campo, *_ in CONSUMO}
    linhas = total_de_linhas(tarefas, extras)
    print(relatorio(estimativa, tarefas, extras, totais, linhas, nome_do_projeto))
    if a.salva:
        reais = [x["real"] for x in (*tarefas, *extras)]
        destino = comparacoes()
        destino.parent.mkdir(parents=True, exist_ok=True)
        grava_registro(destino, {
            "formato": 1, "chave": estimativa.get("chave") or f"{nome_do_projeto}|{estimativa['nome']}",
            "projeto": nome_do_projeto, "nome": estimativa["nome"], "epic": estimativa.get("epic"),
            "modelo": estimativa.get("modelo"), "estimada_em": estimativa.get("feita_em"),
            "terminada_em": max((r["merge"] for r in reais if medida(r)), key=instante, default=None),
            "tarefas": {"estimadas": len(tarefas), "medidas": sum(1 for t in tarefas if medida(t["real"])),
                        "criadas_depois": len(extras)},
            "completo": all(medida(r) for r in reais) and bool(tarefas)
            and all(faixa_de(t, campo) for t in tarefas for campo, *_ in CONSUMO),
            **totais, "linhas": linhas,
            "comparada_em": datetime.now().astimezone().isoformat(timespec="seconds")})
        print(f"Comparação gravada em {destino}")


if __name__ == "__main__":
    principal()
