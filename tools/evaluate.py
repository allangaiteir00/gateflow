"""Tokens, custo estimado e tempo das conversas de uma entrega. Lê ~/.claude/projects.

  python evaluate.py [--branch NOME | --dia AAAA-MM-DD | --sessao ID] [--projeto TRECHO] [--salva]

Exclusões opcionais em ~/.gateflow/exclusoes.json:
  {"sessoes": ["<id da conversa>"], "intervalos": [{"inicio": "<ISO>", "fim": "<ISO>"}]}
Com --branch, só entram os eventos dessa branch; os da base (main, master, develop) entram apenas em
conversa que não passou por outra branch de entrega. O estado de cada evento, inclusive dos
subagentes, é o do título vigente no horário dele. Conversa copiada em duas pastas conta uma vez.
--branch só conta o projeto da pasta atual, ou o de --projeto (pasta ou trecho do caminho).
A versão do plugin é a do caminho do texto que ele carregou na conversa; sem esse caminho, "desconhecida".
--salva grava o texto em ~/.gateflow/evaluations.md e uma linha JSON em ~/.gateflow/evaluations.jsonl;
reavaliar o mesmo recorte do mesmo projeto substitui a linha.
"""

import argparse
import bisect
import collections
import functools
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
# US$ por milhão de tokens: entrada, saída, cache 5 min, cache 1 h, cache lido. Atualize quando mudar.
PRECO = {"opus": (4, 20, 5, 8, 0.2), "sonnet": (2, 10, 2.5, 4, 0.1), "haiku-4-5": (1, 5, 1.25, 2, 0.1),
         "haiku": (0.1, 0.5, 0.125, 0.2, 0.01), "fable": (8, 40, 10, 16, 0.2)}
# pedido com prompt (entrada + cache escrito + cache lido) acima do limite paga inteiro a outra faixa
FAIXA = {"haiku": (100_000, (0.5, 2.5, 0.625, 1, 0.05))}
EMOJIS = "⚪🔵🟣🟡🟠🟢✅🔴"
CAMPOS = ("entrada", "saída", "cache escrito", "cache lido")
SEM_BRANCH = {"HEAD", None, ""}
BASES = {"main", "master", "develop"} | SEM_BRANCH
# texto que o próprio plugin carrega na conversa: o caminho da instalação traz a versão
CARREGADO = re.compile(r"(?:^Base directory for this skill: |Pasta do plugin: `)[^`\n]*?"
                       r"plugins[\\/]cache[\\/][^\\/`\n]+[\\/]gateflow[\\/](\d+\.\d+\.\d+)")

ap = argparse.ArgumentParser()
ap.add_argument("--branch")
ap.add_argument("--dia")
ap.add_argument("--projeto")
ap.add_argument("--sessao")
ap.add_argument("--salva", action="store_true")
a = ap.parse_args()
if not (a.branch or a.dia or a.sessao):
    a.branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
    if a.branch in ("", "main", "master", "develop"):
        sys.exit("na branch base: informe --branch, --dia ou --sessao")
if a.dia and not (a.projeto or a.branch):
    a.projeto = Path.cwd().name


def hora(s):
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone()
    except (AttributeError, ValueError):
        return None


ARQ_EXCLUSOES = Path.home() / ".gateflow/exclusoes.json"
exclusoes = json.loads(ARQ_EXCLUSOES.read_text(encoding="utf-8")) if ARQ_EXCLUSOES.is_file() else {}
SESSOES_FORA = {str(s)[:8] for s in exclusoes.get("sessoes", [])}
INTERVALOS_FORA = [(hora(i["inicio"]), hora(i["fim"])) for i in exclusoes.get("intervalos", [])]
TRANSCRICOES = Path.home() / ".claude/projects"


def le(p):
    for linha in p.open(encoding="utf-8", errors="ignore"):
        try:
            yield json.loads(linha)
        except ValueError:
            pass


def fora(t):
    return any(i <= t <= f for i, f in INTERVALOS_FORA if i and f)


def limpa(cwd):
    """Pasta do evento com barras normais e sem o worktree criado pelo app."""
    return re.sub(r"/\.claude/worktrees/.*$", "", str(cwd or "").replace("\\", "/")).rstrip("/")


def pasta(cwd):
    """Forma comparável: no Windows a caixa não distingue pastas."""
    c = limpa(cwd)
    return c.casefold() if re.match(r"[A-Za-z]:", c) else c


def dentro(c, raiz):
    return c == raiz or c.startswith(raiz + "/")


def topos(cwds):
    """As pastas da lista que não estão dentro de outra dela."""
    unicas = {pasta(c): limpa(c) for c in cwds if c}
    return [v for k, v in sorted(unicas.items()) if not any(k != o and dentro(k, o) for o in unicas)]


def git(onde, *args):
    r = subprocess.run(["git", "-C", str(onde), *args], capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.stdout.splitlines() if r.returncode == 0 else []


def raizes_git(onde):
    """Pasta principal e worktrees do repositório; vazio fora de um repositório."""
    lista = [x[9:] for x in git(onde, "worktree", "list", "--porcelain") if x.startswith("worktree ")]
    # em submódulo o git lista a pasta interna do .git no lugar da pasta do código
    lista = [x for x in lista if "/.git/" not in x]
    return lista + [x for x in git(onde, "rev-parse", "--show-toplevel") if x not in lista]


@functools.lru_cache(maxsize=None)
def sem_repositorio(cwd):
    """Pasta que existe e não é de git: a branch gravada nela é sobra da pasta anterior."""
    return os.path.isdir(cwd) and not git(cwd, "rev-parse", "--git-dir")


def pastas_do_projeto():
    """Pastas em que a branch é contada; a primeira identifica o projeto no registro."""
    # nome solto é trecho, mesmo havendo aqui uma subpasta igual
    caminho = a.projeto or "."
    if not a.projeto or (re.search(r"[\\/]|^\.\.?$", caminho) and Path(caminho).is_dir()):
        onde = Path(caminho).resolve()
        raizes = raizes_git(onde)
        if not (raizes or a.projeto):
            sys.exit("fora de um repositório: informe --projeto")
        return raizes or [str(onde)]
    trecho = a.projeto.replace("\\", "/").casefold()
    cwds = {str(e.get("cwd") or "") for f in ARQUIVOS for e in le(f) if e.get("gitBranch") == a.branch}
    achadas = topos((raizes_git(c) or [c])[0] for c in cwds
                    if trecho in limpa(c).casefold() and not sem_repositorio(c))
    if not achadas:
        sys.exit(f"--projeto {a.projeto}: nenhuma pasta com a branch {a.branch}")
    if len(achadas) > 1:
        sys.exit(f"--projeto {a.projeto}: mais de um projeto, informe o caminho: {', '.join(achadas)}")
    return raizes_git(achadas[0]) or achadas


ARQUIVOS = list(TRANSCRICOES.glob("*/*.jsonl"))
if a.branch:
    ARQUIVOS = [f for f in ARQUIVOS
                if f'"gitBranch":"{a.branch}"' in f.read_text(encoding="utf-8", errors="ignore")]
PROJETO = pastas_do_projeto() if a.branch else []
RAIZES = [pasta(p) for p in PROJETO]


def no_projeto(e):
    c = pasta(e.get("cwd"))
    return any(dentro(c, r) for r in RAIZES)


def do_projeto(e):
    """Fica de fora o evento de outro repositório. Pasta sem git acompanha a conversa, assim como
    evento sem branch em pasta que não existe mais."""
    cwd = str(e.get("cwd") or "")
    return no_projeto(e) or sem_repositorio(cwd) or (e.get("gitBranch") in SEM_BRANCH and not os.path.isdir(cwd))


def versao_carregada(e):
    """Versão do plugin no texto carregado por ele; citação em saída ou em mensagem não conta."""
    if e.get("type") != "user" or not e.get("isMeta") or e.get("origin"):
        return None
    c = (e.get("message") or {}).get("content")
    textos = [c] if isinstance(c, str) else [x.get("text", "") for x in c or [] if isinstance(x, dict)]
    return next((r[1] for t in textos if (r := CARREGADO.search(t))), None)


def vigente(marcos, t, antes):
    """Valor do último marco até o horário t."""
    i = bisect.bisect_right([m for m, _ in marcos], t) - 1
    return marcos[i][1] if i >= 0 else antes


# conversas do recorte, agrupadas pelo id (uma conversa pode ter cópia em mais de uma pasta)
grupos, ignoradas = collections.defaultdict(list), set()
for f in ARQUIVOS:
    if a.sessao and not f.stem.startswith(a.sessao):
        continue
    if a.dia and not a.branch and a.projeto.lower() not in f.parent.name.lower():
        continue
    if f.stem[:8] in SESSOES_FORA:
        ignoradas.add(f.stem[:8])
        continue
    grupos[f.stem].append(f)

linhas, estados, semprec, recortadas = [], collections.defaultdict(collections.Counter), set(), 0
contadas, registrado, alheias = [], collections.defaultdict(set), set()
for sessao, arquivos in grupos.items():
    principal, subagentes = [], {}
    for f in arquivos:
        principal += [e for e in le(f) if hora(e.get("timestamp"))]
        for x in f.with_suffix("").glob("subagents/*.jsonl"):
            subagentes.setdefault(x.name, x)
    unicos = {}
    for e in principal:
        unicos.setdefault(e.get("uuid") or id(e), e)
    principal = sorted(unicos.values(), key=lambda e: e["timestamp"])
    eventos = [(False, e) for e in principal] + [(True, e) for x in subagentes.values() for e in le(x)]
    if a.branch:
        da_branch = [e for _, e in eventos if e.get("gitBranch") == a.branch]
        alheias |= {e.get("cwd") for e in da_branch if not do_projeto(e)}
        if not any(no_projeto(e) for e in da_branch):
            continue
    outra_entrega = bool(a.branch) and any(e.get("gitBranch") not in BASES | {a.branch}
                                           for e in principal if no_projeto(e))

    def vale(e):
        t = hora(e.get("timestamp"))
        if not t or fora(t) or (a.dia and t.date().isoformat() != a.dia):
            return False
        if a.branch:
            b = e.get("gitBranch")
            return do_projeto(e) and (b == a.branch or (b in BASES and not outra_entrega))
        return True

    # linha do tempo dos estados, pelas trocas de título da própria conversa
    marcos, titulo = [], sessao[:8]
    for e in principal:
        titulo = e.get("customTitle") or e.get("aiTitle") or titulo
        m = e.get("message") or {}
        for x in m.get("content") if isinstance(m.get("content"), list) else []:
            if isinstance(x, dict) and x.get("type") == "tool_use" and str(x.get("name")).endswith("set_session_title"):
                r = re.match(rf"\s*([{EMOJIS}] [^·]+?)\s*·", str((x.get("input") or {}).get("title")))
                if r:
                    marcos.append((hora(e["timestamp"]), r[1]))
    cargas = [(hora(e["timestamp"]), v) for e in principal if (v := versao_carregada(e))]
    primeira = cargas[0][1] if cargas else "desconhecida"

    s, agentes, vistos, anterior = collections.Counter(), collections.Counter(), set(), None
    desta = collections.defaultdict(set)
    for sec, ev in eventos:
        if not vale(ev):
            if not sec:
                recortadas += 1
            continue
        t = hora(ev["timestamp"])
        estado = vigente(marcos, t, "sem estado")
        if not sec:
            if anterior and (t - anterior).total_seconds() < 300:
                s["ativo"] += (t - anterior).total_seconds()
                estados[estado]["ativo"] += (t - anterior).total_seconds()
            anterior = t
        m = ev.get("message") or {}
        for x in m.get("content") if isinstance(m.get("content"), list) else []:
            if not isinstance(x, dict):
                continue
            if not sec and x.get("type") == "tool_use" and x.get("name") in ("Agent", "Task"):
                agentes[str((x.get("input") or {}).get("subagent_type") or "geral")] += 1
            elif x.get("type") == "tool_result" and x.get("is_error") and "hook" in json.dumps(x.get("content")).lower():
                s["barrados"] += 1
        u = m.get("usage")
        if ev.get("type") != "assistant" or not u or m.get("id") in vistos:
            continue
        vistos.add(m.get("id"))
        h1 = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
        escrito = u.get("cache_creation_input_tokens") or 0
        v = (u.get("input_tokens") or 0, u.get("output_tokens") or 0, escrito, u.get("cache_read_input_tokens") or 0)
        familia = next((k for k in PRECO if k in str(m.get("model"))), None)
        p = PRECO.get(familia)
        if familia in FAIXA and v[0] + v[2] + v[3] > FAIXA[familia][0]:
            p = FAIXA[familia][1]
        if sum(v):
            desta["versoes"].add(vigente(cargas, t, primeira))
            desta["modelos"].add(str(m.get("model")))
            if ev.get("gitBranch") in SEM_BRANCH or sem_repositorio(str(ev.get("cwd") or "")):
                desta["sem_git"].add(ev.get("cwd"))
            else:
                desta["pastas"].add(ev.get("cwd"))
                desta["branches"].add(ev.get("gitBranch"))
        custo = 0.0
        if p:
            custo = (v[0] * p[0] + v[1] * p[1] + (escrito - h1) * p[2] + h1 * p[3] + v[3] * p[4]) / 1e6
        elif sum(v):
            semprec.add(str(m.get("model")))
        for alvo in (s, estados[estado]):
            alvo.update(dict(zip(CAMPOS, v)))
            alvo["usd"] += custo
        if not sec:
            s["contexto"] = max(s["contexto"], v[0] + v[2] + v[3])
    if s["ativo"] or s["saída"]:
        linhas.append((titulo[:60], s, agentes))
        contadas.append(sessao)
        for nome, valores in desta.items():
            registrado[nome] |= valores

aviso = (f"A branch também aparece fora do projeto, sem contar: {', '.join(topos(alheias))} (--projeto <pasta>)."
         if alheias else "")
if not linhas:
    sys.exit("nenhuma conversa encontrada" + (f" no projeto {PROJETO[0]}. {aviso}".rstrip() if a.branch else ""))


def fmt(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1000 else str(n)


def linha(nome, s):
    return f"| {nome} | " + " | ".join(fmt(s[c]) for c in CAMPOS) + f" | {s['usd']:.2f} | {s['ativo'] / 60:.0f} |"


total = collections.Counter()
for _, s, _ in linhas:
    total.update({k: v for k, v in s.items() if k != "contexto"})
alvo = a.branch or a.dia or a.sessao
projetos = PROJETO[:1] or topos(registrado["pastas"] or registrado["sem_git"])
versoes, modelos = sorted(registrado["versoes"]), sorted(registrado["modelos"])
cab = "| " + " | ".join(("", *CAMPOS, "US$", "min")) + " |\n" + "|---" * 7 + "|"
saida = [f"## Avaliação: {alvo} ({datetime.now():%Y-%m-%d %H:%M})", "",
         f"Projeto: {', '.join(projetos) or '-'} | versão do plugin: {', '.join(versoes) or '-'} | "
         f"modelos: {', '.join(modelos) or '-'}", "", cab, linha("**Total**", total), "",
         "### Por conversa", cab]
for titulo, s, ag in sorted(linhas, key=lambda x: -x[1]["usd"]):
    saida.append(linha(titulo.replace("|", "/"), s))
saida += ["", "### Por estado do título", cab]
saida += [linha(e, s) for e, s in sorted(estados.items(), key=lambda x: -x[1]["usd"])]
agentes = sum((ag for _, _, ag in linhas), collections.Counter())
maior_contexto = max(s["contexto"] for _, s, _ in linhas)
saida += ["", f"Conversas: {len(linhas)} | maior contexto: {fmt(maior_contexto)} | "
          f"agentes: {dict(agentes) or 'nenhum'} | comandos barrados por hook: {total['barrados']}",
          "Custo estimado por tabela de API; revisão do CI e sessões na nuvem ficam de fora."]
if ignoradas or INTERVALOS_FORA:
    saida.append(f"Exclusões de {ARQ_EXCLUSOES.name}: {len(ignoradas)} conversa(s) e {len(INTERVALOS_FORA)} intervalo(s).")
if a.branch and recortadas:
    saida.append(f"Eventos de outras branches ou fora do recorte não contados: {recortadas}.")
if aviso:
    saida.append(aviso)
if "sem estado" in estados:
    saida.append("Há tempo sem estado: a conversa não trocou o título nesse trecho.")
if semprec:
    saida.append(f"Sem preço na tabela (custo não somado): {', '.join(sorted(semprec))}")
texto = "\n".join(saida)
print(texto)


def medidas(s):
    nomes = ("entrada", "saida", "cache_escrito", "cache_lido")
    return {**{n: s[c] for n, c in zip(nomes, CAMPOS)}, "usd": round(s["usd"], 6),
            "ativo_min": round(s["ativo"] / 60, 1)}


def grava_registro(destino, registro):
    """Uma linha por recorte: a mesma chave substitui a anterior; linha ilegível é mantida."""
    def chave(x):
        try:
            return json.loads(x).get("chave")
        except (ValueError, AttributeError):
            return None

    antigas = destino.read_text(encoding="utf-8").split("\n") if destino.is_file() else []
    novas = [x for x in antigas if x.strip() and chave(x) != registro["chave"]]
    novas.append(json.dumps(registro, ensure_ascii=False))
    temporario = destino.with_name(f"{destino.name}.{os.getpid()}.tmp")
    temporario.write_text("\n".join(novas) + "\n", encoding="utf-8")
    os.replace(temporario, destino)


if a.salva:
    destino = Path.home() / ".gateflow/evaluations.md"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("a", encoding="utf-8") as fh:
        fh.write(texto + "\n\n")
    filtro = RAIZES[0] if a.branch else a.projeto.casefold() if a.dia else ""
    sessoes = ",".join(sorted(contadas)) if a.sessao else ""
    historico = destino.with_suffix(".jsonl")
    grava_registro(historico, {
        "formato": 1,
        "chave": "|".join((a.branch or "", a.dia or "", sessoes, filtro)),
        "tipo": "branch" if a.branch else "dia" if a.dia else "sessao",
        "alvo": alvo,
        "dia": a.dia,
        "sessao": a.sessao,
        "projetos": projetos,
        "branches": [a.branch] if a.branch else sorted(registrado["branches"]),
        "versoes_plugin": versoes,
        "modelos": modelos,
        "avaliado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
        "total": medidas(total),
        "por_estado": {e: medidas(s) for e, s in estados.items()},
        "conversas": sorted(contadas),
        "maior_contexto": maior_contexto,
        "agentes": dict(agentes),
        "barrados": total["barrados"],
    })
    print(f"\nsalvo em {destino} e {historico}")
