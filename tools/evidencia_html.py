"""Página HTML local da evidência, montada a partir do RESUMO.md. A IA não escreve HTML.

  python evidencia_html.py <pasta> [--base REF] [--saida ARQ] [--sem-medir]
  python evidencia_html.py --semana [--dias 7]
  python evidencia_html.py --copiar-modelo [--do-projeto]

<pasta>: a evidência, com o RESUMO.md e os prints. A saída é um arquivo só, com os prints dentro, em
temp/evidencia/<nome da pasta>.html. O modelo usado é o primeiro que existir: ~/.gateflow/modelos/<projeto>.html,
~/.gateflow/modelos/evidencia.html (os dois são seus, fora do repositório) e references/evidencia.html.
"""

import argparse
import base64
import html
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import historico  # noqa: E402

BASICO = AQUI.parent / "references/evidencia.html"
IMAGEM = re.compile(r"!\[([^\]]*)\]\(([^)\n]+)\)")
TIPOS = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif", ".webp": "webp"}
ITEM = re.compile(r"^\s*(?:[-*]|(\d+)[.)])\s+(.*)$")
PARTES = {"codigo": "Produto", "teste": "Testes", "texto": "Documento"}
NAO_MEDIDO = "não medido"


def inline(texto, pasta):
    """Markdown de uma linha, com o texto sempre escapado."""
    guardados = []

    def guarda(pedaco):
        guardados.append(pedaco)
        return f"\x00{len(guardados) - 1}\x00"

    texto = texto.replace("\x00", "")
    texto = re.sub(r"`([^`]+)`", lambda m: guarda(f"<code>{html.escape(m[1])}</code>"), texto)
    texto = IMAGEM.sub(lambda m: guarda(imagem(m[1], m[2], pasta)), texto)

    def link(m):
        rotulo = html.escape(m[1])
        if not m[2].startswith(("https://", "http://")):
            return guarda(rotulo)
        return guarda(f'<a href="{html.escape(m[2])}">{rotulo}</a>')

    texto = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, texto)
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(texto, quote=False))
    while "\x00" in texto:
        texto = re.sub("\x00(\\d+)\x00", lambda m: guardados[int(m[1])], texto)
    return texto


def imagem(legenda, nome, pasta):
    """O print embutido. Só entra arquivo de imagem de dentro da pasta da evidência."""
    alvo = (pasta / nome).resolve()
    tipo = TIPOS.get(alvo.suffix.lower())
    if not (tipo and alvo.is_relative_to(pasta.resolve()) and alvo.is_file()):
        return f"<em>print não encontrado: {html.escape(nome)}</em>"
    dados = base64.b64encode(alvo.read_bytes()).decode("ascii")
    return f'<img src="data:image/{tipo};base64,{dados}" alt="{html.escape(legenda)}">'


def celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def bloco(linhas, pasta):
    """Parágrafos, listas, tabelas e blocos de código."""
    saida, paragrafo, itens, tabela, codigo = [], [], [], [], None

    def fecha():
        if paragrafo:
            saida.append(f"<p>{inline(' '.join(paragrafo), pasta)}</p>")
        if itens:
            marca = "ol" if itens[0][0] else "ul"
            saida.append(f"<{marca}>" + "".join(f"<li>{inline(t, pasta)}</li>" for _, t in itens) + f"</{marca}>")
        if tabela:
            filas = [celulas(x) for x in tabela if not re.fullmatch(r"[\s|:-]+", x)]
            saida.append("<table>" + "".join(
                "<tr>" + "".join(f"<{t}>{inline(c, pasta)}</{t}>" for c in fila) + "</tr>"
                for i, fila in enumerate(filas) for t in ["th" if i == 0 else "td"]) + "</table>")
        paragrafo.clear()
        itens.clear()
        tabela.clear()

    for linha in linhas:
        if linha.lstrip().startswith("```"):
            if codigo is None:
                fecha()
                codigo = []
            else:
                saida.append("<pre>" + html.escape("\n".join(codigo)) + "</pre>")
                codigo = None
        elif codigo is not None:
            codigo.append(linha)
        elif not linha.strip():
            fecha()
        elif linha.lstrip().startswith("|"):
            if paragrafo or itens:
                fecha()
            tabela.append(linha)
        elif m := ITEM.match(linha):
            if paragrafo or tabela:
                fecha()
            itens.append([m[1], m[2]])
        elif itens and linha[0].isspace():
            itens[-1][1] += " " + linha.strip()
        else:
            if itens or tabela:
                fecha()
            paragrafo.append(linha.strip())
    if codigo is not None:
        saida.append("<pre>" + html.escape("\n".join(codigo)) + "</pre>")
    fecha()
    return "".join(saida)


def secoes(texto):
    """(título, linha de cabeçalho, [(nome, linhas)]). Para no Apêndice, que fica só no .md."""
    titulo, cabeca, achadas, cercado = "", [], [], False
    for linha in texto.splitlines():
        cercado ^= linha.lstrip().startswith("```")
        m = None if cercado else re.match(r"^(#{1,4})\s+(.*)$", linha)
        if m and len(m[1]) == 1 and not titulo:
            titulo = m[2].strip()
        elif m:
            if m[2].strip().casefold() == "apêndice":
                break
            achadas.append((m[2].strip(), []))
        elif achadas:
            achadas[-1][1].append(linha)
        else:
            cabeca.append(linha)
    return titulo, cabeca, achadas


def passos(linhas, pasta):
    """A lista numerada: com print, passo ao lado da captura; sem print nenhum, fluxo em cartões."""
    antes, itens, depois, vazia = [], [], [], False
    for linha in linhas:
        m = ITEM.match(linha)
        if m and m[1] and not depois:
            itens.append([m[2]])
        elif not itens:
            antes.append(linha)
        # depois de linha vazia, texto na margem já não é do passo
        elif depois or (vazia and linha.strip() and not linha[0].isspace() and not linha.startswith("!")):
            depois.append(linha)
        elif linha.strip():
            itens[-1].append(linha.strip())
        vazia = not linha.strip()
    if not itens:
        return bloco(linhas, pasta)
    prontos = []
    for i, item in enumerate(itens, 1):
        tudo = " ".join(item)
        figuras = "".join(imagem(a, n, pasta) for a, n in IMAGEM.findall(tudo))
        texto = f'<div><span class="bola">{i}</span>{inline(IMAGEM.sub("", tudo).strip(), pasta)}</div>'
        prontos.append((texto, figuras))
    if any(f for _, f in prontos):
        meio = "".join(f'<div class="c passo">{t}<div>{f}</div></div>' for t, f in prontos)
    else:
        meio = '<div class="fluxo">' + "".join(f'<div class="c">{t}</div>' for t, _ in prontos) + "</div>"
    return bloco(antes, pasta) + meio + bloco(depois, pasta)


def cartao(titulo, corpo, classe=""):
    return f'<div class="c {classe}"><b>{html.escape(titulo)}</b>{corpo}</div>' if corpo else ""


def do_resumo(pasta):
    texto = (pasta / "RESUMO.md").read_text(encoding="utf-8-sig")
    titulo, cabeca, achadas = secoes(re.sub(r"(?s)<!--.*?-->", "", texto))
    partes = {"titulo": html.escape(re.sub(r"^\S*\d+\s*·\s*", "", titulo) or "Evidência")}
    if sub := bloco(cabeca, pasta):
        partes["sub"] = f'<div class="sub">{sub}</div>'
    cartoes = {"o problema": ("problema", "Problema", ""), "o que foi feito": ("solucao", "Solução", ""),
               "o que foi conferido": ("conferido", "✓ Verificado", "ok"),
               "o que não foi conferido": ("nao_conferido", "✗ Não verificado", "nao"),
               "risco que continua": ("risco", "! Risco que continua", "risco")}
    outras = []
    for nome, linhas in achadas:
        chave = nome.casefold()
        if chave == "passo a passo":
            if corpo := passos(linhas, pasta):
                partes["passos"] = "<h2>Passo a passo</h2>" + corpo
            continue
        corpo = bloco(linhas, pasta)
        if not corpo:
            continue
        if chave == "o que falta você decidir":
            partes["decidir"] = f'<div class="c voce"><strong>⚠ Falta você decidir</strong>{corpo}</div>'
        elif chave in cartoes:
            marcador, rotulo, classe = cartoes[chave]
            partes[marcador] = partes.get(marcador, "") + cartao(rotulo, corpo, classe)
        else:
            outras.append(f"<h2>{inline(nome, pasta)}</h2><div class=\"c\">{corpo}</div>")
    if outras:
        partes["outras"] = "".join(outras)
    return partes


def numeros(valores):
    return '<div class="g n">' + "".join(
        f'<div class="c num"><b>{html.escape(str(v))}</b><span>{html.escape(r)}</span></div>'
        for v, r in valores) + "</div>"


def tabela(colunas, filas):
    return "<table><tr>" + "".join(f"<th>{c}</th>" for c in colunas) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in f) + "</tr>" for f in filas) + "</table>"


def mudancas(raiz, pares):
    """{parte: [alterados, novos, removidos, linhas +, linhas −]}, sem os arquivos da própria evidência."""
    contas = {}
    for de, ate in pares:
        status = historico.git(raiz, "diff", "--name-status", "-z", "--no-renames", de, ate)
        linhas = historico.git(raiz, "diff", "--numstat", "-z", "--no-renames", de, ate)
        if status is None or linhas is None:
            return {}
        campos = status.split("\0")
        for letra, caminho in zip(campos[::2], campos[1::2], strict=False):
            if (classe := historico.classe(caminho)) in PARTES:
                contas.setdefault(classe, [0] * 5)[{"A": 1, "D": 2}.get(letra, 0)] += 1
        for item in filter(None, linhas.split("\0")):
            mais, menos, caminho = item.split("\t", 2)
            if (classe := historico.classe(caminho)) in PARTES and mais != "-":
                contas[classe][3] += int(mais)
                contas[classe][4] += int(menos)
    return contas


def do_git(raiz, base, medir):
    """Selo, números e tabela de onde mudou."""
    branch = (historico.git(raiz, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    base = historico.base_de(raiz, base)
    merges = historico.entregas(raiz, base).get(branch, []) if base else []
    selo, aberto = "AINDA NÃO ENTREGUE", " aberto"
    if merges:
        aberto = ""
        principal = next((r for r in ("refs/remotes/origin/main", "refs/heads/main") if historico.existe(raiz, r)), None)
        if principal and historico.git(raiz, "merge-base", "--is-ancestor", merges[0][0], principal) is not None:
            selo = "ENTREGUE NA MAIN"
        else:
            selo = "ENTREGUE NA DEVELOP · FALTA LIBERAR"
        ponta = f"refs/heads/{branch}"
        if historico.existe(raiz, ponta) and historico.git(raiz, "merge-base", "--is-ancestor", ponta, base) is None:
            selo, aberto = "ENTREGUE EM PARTE · HÁ COMMITS FORA", " aberto"
    trecho = historico.trechos(raiz, branch, base, merges)
    contas = mudancas(raiz, trecho[1]) if trecho else {}
    if medir and base:
        # o evaluate grava a linha da branch no histórico; sem transcrição, fica "não medido"
        try:
            subprocess.run([sys.executable, str(AQUI / "evaluate.py"), f"--branch={branch}",
                            f"--projeto={historico.projeto(raiz)}", "--salva"], cwd=AQUI, timeout=historico.PRAZO,
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError):
            pass
    chave = f"{historico.projeto(raiz)}|{branch}"
    linha = next((x for x in historico.le_linhas(historico.arquivo()) if x.get("chave") == chave), {})
    total = [sum(c[i] for c in contas.values()) for i in range(5)] if contas else None
    partes = {"selo": f'<span class="selo{aberto}">{selo}</span>', "numeros": numeros([
        (sum(total[:3]) if total else NAO_MEDIDO, "arquivos"),
        (f"+{total[3]} −{total[4]}" if total else NAO_MEDIDO, "linhas"),
        (minutos(linha.get("ativo_min")), "tempo da IA"),
        (dolar(linha.get("usd")), "custo estimado")])}
    if contas:
        partes["onde"] = "<h2>Onde o código mudou</h2>" + tabela(
            ("Parte", "Alterado", "Novo", "Removido", "Linhas"),
            [(nome, *c[:3], f"+{c[3]} −{c[4]}") for k, nome in PARTES.items() if (c := contas.get(k))])
    return partes


def minutos(v):
    return NAO_MEDIDO if v is None else f"{v:.0f} min"


def dolar(v):
    return NAO_MEDIDO if v is None else f"US$ {v:.2f}".replace(".", ",")


def da_semana(raiz, dias):
    """As tarefas do projeto no histórico que mudaram nos últimos `dias`."""
    corte = datetime.now().astimezone() - timedelta(days=dias)
    nome, achadas = historico.projeto(raiz), []
    for r in historico.le_linhas(historico.arquivo()):
        datas = r.get("datas") or {}
        quando = datas.get("merge") or datas.get("ultimo_commit")
        if r.get("projeto") == nome and quando and datetime.fromisoformat(quando) >= corte:
            achadas.append((datetime.fromisoformat(quando), r))
    base = historico.base_de(raiz, None)
    entregues = historico.entregas(raiz, base) if base else {}
    filas = []
    for quando, r in sorted(achadas, key=lambda x: x[0]):
        titulo = r.get("branch")
        for resumo in Path(raiz).glob(f"docs/evidencias/{r.get('issue')}/RESUMO.md"):
            for primeira in resumo.read_text(encoding="utf-8-sig").strip().splitlines()[:1]:
                titulo = re.sub(r"^#\s+(\S*\d+\s*·\s*)?", "", primeira)
        entregue = (r.get("datas") or {}).get("merge") or r.get("branch") in entregues
        filas.append((titulo, f"{quando:%d/%m}", "entregue" if entregue else "em andamento",
                      minutos(r.get("ativo_min")), dolar(r.get("usd"))))

    def soma(campo):
        valores = [r[campo] for _, r in achadas if r.get(campo) is not None]
        return (sum(valores) if valores else None), len(achadas) - len(valores)

    (tempo, sem_tempo), (usd, sem_usd) = soma("ativo_min"), soma("usd")
    linhas = [(r.get("tamanho") or {}).get(k) or {} for _, r in achadas for k in PARTES]
    partes = {"titulo": f"Últimos {dias} dias: {len(achadas)} tarefa(s)", "numeros": numeros([
        (len(achadas), "tarefas"),
        (f"+{sum(x.get('adicionadas', 0) for x in linhas)} −{sum(x.get('removidas', 0) for x in linhas)}", "linhas"),
        (minutos(tempo), f"tempo da IA ({sem_tempo} sem medida)" if sem_tempo else "tempo da IA"),
        (dolar(usd), f"custo estimado ({sem_usd} sem medida)" if sem_usd else "custo estimado")])}
    if filas:
        partes["outras"] = tabela(("Tarefa", "Data", "Estado", "IA", "Custo"), filas)
    return partes


def modelos(raiz):
    meus = Path.home() / ".gateflow/modelos"
    return meus / f"{Path(historico.projeto(raiz)).name}.html", meus / "evidencia.html"


def monta(raiz, partes, saida):
    modelo = next((m for m in modelos(raiz) if m.is_file()), BASICO)
    texto = modelo.read_text(encoding="utf-8-sig")
    faltam = [k for k in partes if f"{{{{{k}}}}}" not in texto]
    # uma passada só: marcador escrito dentro do resumo não é preenchido de novo
    pagina = re.sub(r"\{\{(\w+)\}\}", lambda m: partes.get(m[1], ""), texto)
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(pagina, encoding="utf-8", newline="\n")
    print(f"Página: {saida}\nModelo: {modelo}")
    if faltam:
        print(f"AVISO: o modelo não tem lugar para: {', '.join(faltam)}")


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("pasta", nargs="?")
    ap.add_argument("--base")
    ap.add_argument("--saida")
    ap.add_argument("--sem-medir", action="store_true")
    ap.add_argument("--semana", action="store_true")
    ap.add_argument("--dias", type=int, default=7)
    ap.add_argument("--copiar-modelo", action="store_true")
    ap.add_argument("--do-projeto", action="store_true")
    a = ap.parse_args()
    raiz = (historico.git(".", "rev-parse", "--show-toplevel") or "").strip()
    if not raiz:
        sys.exit("fora de um repositório git")
    if a.copiar_modelo:
        destino = modelos(raiz)[0 if a.do_projeto else 1]
        if destino.exists():
            sys.exit(f"já existe, não sobrescrevo: {destino}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(BASICO.read_bytes())
        print(f"Edite à vontade: {destino}")
    elif a.semana:
        monta(raiz, da_semana(raiz, a.dias),
              Path(a.saida or f"{raiz}/temp/evidencia/semana-{datetime.now():%Y-%m-%d}.html").resolve())
    else:
        pasta = Path(a.pasta or "").resolve()
        if not (a.pasta and (pasta / "RESUMO.md").is_file()):
            sys.exit("informe a pasta da evidência, com o RESUMO.md")
        partes = {**do_resumo(pasta), **do_git(raiz, a.base, not a.sem_medir)}
        monta(raiz, partes, Path(a.saida or f"{raiz}/temp/evidencia/{pasta.name}.html").resolve())


if __name__ == "__main__":
    principal()
