"""Tokens, custo estimado e tempo das conversas de uma entrega. Lê ~/.claude/projects.

  python evaluate.py [--branch NOME | --dia AAAA-MM-DD | --sessao ID] [--projeto TRECHO]... [--salva]

Exclusões opcionais em ~/.gateflow/exclusoes.json:
  {"sessoes": ["<id da conversa>"], "intervalos": [{"inicio": "<ISO>", "fim": "<ISO>"}]}
Com --branch, só entram os eventos dessa branch; os da base (main, master, develop) entram apenas em
conversa que não passou por outra branch de entrega. A branch provisória de um worktree (claude/<pasta>
ou worktree-<pasta>), onde o planejamento acontece, conta como a base. O estado de cada evento,
inclusive dos subagentes, é o do título vigente no horário dele. Conversa copiada em duas pastas conta
uma vez, e o histórico que uma bifurcação copia fica só com a original.
--branch só conta o projeto da pasta atual, ou o de --projeto (pasta ou trecho do caminho); repetido,
--projeto soma os projetos.
Tempo: o ativo soma os intervalos de menos de 5 min da conversa principal e das skills isoladas dela
(context: fork), que a deixam parada; o corrido vai do primeiro ao último evento; a espera pelo dev vai da
última atividade do agente até a mensagem ou a resposta dele.
A versão do plugin é a do caminho do texto que ele carregou na conversa; sem esse caminho, "desconhecida".
Rendimento da revisão: revisor é o subagente que chamou a skill code-review (e, no histórico, o
multi-angle-reviewer); o custo dele soma o dos subagentes que ele abriu. Os achados saem das linhas ACHADO e REVISÃO
do relatório; aceito e descartado, das linhas "DECISÃO <número>: aceito|descartado" da conversa principal, ligadas ao
relatório mais recente já entregue com aquele número na mesma conversa. Rodada é um lote: abre outra a chamada que
começa depois de outra do lote terminar.
Comando barrado por hook é o resultado cujo evento traz permissionDecision de recusa com origem hook; o texto do
resultado não conta, e transcrição sem esse campo não soma.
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

from context import primeiro_pedido

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
# US$ por milhão de tokens: entrada, saída, cache 5 min, cache 1 h, cache lido. Atualize quando mudar.
# A chave é o modelo e a versão: depois dela só cabe data ou sufixo, nunca outro número de versão.
PRECO = {"opus-5-5": (4, 20, 5, 8, 0.2),
         **dict.fromkeys(("opus-5", "opus-4-8", "opus-4-7", "opus-4-6", "opus-4-5"), (5, 25, 6.25, 10, 0.5)),
         **dict.fromkeys(("opus-4-1", "opus-4"), (15, 75, 18.75, 30, 1.5)),
         "sonnet-5-5": (2, 10, 2.5, 4, 0.1), "sonnet-5": (2, 10, 2.5, 4, 0.2),
         **dict.fromkeys(("sonnet-4-6", "sonnet-4-5", "sonnet-4"), (3, 15, 3.75, 6, 0.3)),
         "haiku-5-5": (0.1, 0.5, 0.125, 0.2, 0.01), "haiku-4-5": (1, 5, 1.25, 2, 0.1),
         "fable-5-2": (8, 40, 10, 16, 0.2), "fable-5-1": (10, 50, 12.5, 20, 0.25), "fable-5": (10, 50, 12.5, 20, 1)}
SEM_OUTRA_VERSAO = r"(?!\d)(?!-\d{1,2}(?!\d))"
# pedido com prompt (entrada + cache escrito + cache lido) acima do limite paga inteiro a outra faixa
FAIXA = {"haiku-5-5": (100_000, (0.5, 2.5, 0.625, 1, 0.05))}
EMOJIS = "⚪🔵🟣🟡🟠🟢✅🔴"
CAMPOS = ("entrada", "saída", "cache escrito", "cache lido")
# os mesmos campos no registro JSON
NOMES = ("entrada", "saida", "cache_escrito", "cache_lido")
SEM_BRANCH = {"HEAD", None, ""}
BASES = {"main", "master", "develop"} | SEM_BRANCH
# texto que o próprio plugin carrega na conversa: o caminho da instalação traz a versão
CARREGADO = re.compile(r"(?:^Base directory for this skill: |Pasta do plugin: `)[^`\n]*?"
                       r"plugins[\\/]cache[\\/][^\\/`\n]+[\\/]gateflow[\\/](\d+\.\d+\.\d+)")
WORKTREE = re.compile(r"/\.claude/worktrees/([^/]+)")
# texto que chega como mensagem do usuário sem ter sido digitado pelo dev
AUTOMATICO = re.compile(r"<(task-notification|side-sessions-event|ci-monitor-event|local-command-|artifact-)")
INTERRUPCAO = "[Request interrupted"
# ferramentas que param o agente até o dev responder
PERGUNTAS = {"AskUserQuestion", "ExitPlanMode"}
MAIORES = 5
SKILL_DE_REVISAO = "code-review"
# agente que revisava antes da skill; continua contado nas conversas antigas
REVISOR_ANTIGO = "multi-angle-reviewer"
# linhas fixas do relatório: prompt da revisão local (implementation-workflow §6) e, no antigo, o ângulo no fecho
ACHADO = re.compile(r"ACHADO (\d+\.\d+)\s*·\s*(impeditivo|sugestão)\b", re.I)
FECHO = re.compile(r"REVISÃO\s*·\s*(?:code-review|ângulo\s+(\d+(?:\s*\+\s*\d+)*))\s*·\s*achados:\s*(\d+)", re.I)
DECISAO = re.compile(r"DECISÃO (\d+\.\d+)\s*:\s*(aceito|descartado)\b", re.I)
MARCACAO = re.compile(r"^(?:\s|[>#-]|\d+[.)]\s)+")

ap = argparse.ArgumentParser()
ap.add_argument("--branch")
ap.add_argument("--dia")
ap.add_argument("--projeto", action="append")
ap.add_argument("--sessao")
ap.add_argument("--salva", action="store_true")
a = ap.parse_args()
if not (a.branch or a.dia or a.sessao):
    a.branch = subprocess.run(["git", "branch", "--show-current"], capture_output=True, text=True).stdout.strip()
    if a.branch in ("", "main", "master", "develop"):
        sys.exit("na branch base: informe --branch, --dia ou --sessao")
if a.dia and not (a.projeto or a.branch):
    a.projeto = [Path.cwd().name]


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


@functools.lru_cache(maxsize=None)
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


@functools.lru_cache(maxsize=None)
def pastas_da_branch():
    return {str(e.get("cwd") or "") for f in ARQUIVOS for e in le(f) if e.get("gitBranch") == a.branch}


def pastas_do_projeto(pedido):
    """Pastas em que a branch é contada num projeto; a primeira o identifica no registro."""
    # nome solto é trecho, mesmo havendo aqui uma subpasta igual
    caminho = pedido or "."
    if not pedido or (re.search(r"[\\/]|^\.\.?$", caminho) and Path(caminho).is_dir()):
        onde = Path(caminho).resolve()
        raizes = raizes_git(onde)
        if not (raizes or pedido):
            sys.exit("fora de um repositório: informe --projeto")
        return raizes or [str(onde)]
    trecho = pedido.replace("\\", "/").casefold()
    achadas = topos((raizes_git(c) or [c])[0] for c in pastas_da_branch()
                    if trecho in limpa(c).casefold() and not sem_repositorio(c))
    if not achadas:
        sys.exit(f"--projeto {pedido}: nenhuma pasta com a branch {a.branch}")
    if len(achadas) > 1:
        sys.exit(f"--projeto {pedido}: mais de um projeto, informe o caminho: {', '.join(achadas)}")
    return raizes_git(achadas[0]) or achadas


ARQUIVOS = list(TRANSCRICOES.glob("*/*.jsonl"))
if a.branch:
    ARQUIVOS = [f for f in ARQUIVOS
                if f'"gitBranch":"{a.branch}"' in f.read_text(encoding="utf-8", errors="ignore")]
PEDIDOS = [pastas_do_projeto(p) for p in a.projeto or [None]] if a.branch else []
# a pasta principal de cada projeto pedido, sem repetir
PROJETOS = list({pasta(pastas[0]): pastas[0] for pastas in PEDIDOS}.values())
RAIZES = [pasta(p) for pastas in PEDIDOS for p in pastas]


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
    return next((r[1] for x in blocos(e) if (r := CARREGADO.search(str(x.get("text") or "")))), None)


def provisoria(e):
    """Branch criada junto com o worktree: o planejamento roda nela antes da branch da tarefa."""
    r = WORKTREE.search(str(e.get("cwd") or "").replace("\\", "/"))
    return bool(r) and e.get("gitBranch") in (f"claude/{r[1]}", f"worktree-{r[1]}")


def partes_de(c):
    """Conteúdo de mensagem ou de resultado como lista de blocos."""
    if isinstance(c, str):
        return [{"type": "text", "text": c}]
    return [x for x in c if isinstance(x, dict)] if isinstance(c, list) else []


def blocos(e):
    m = e.get("message")
    return partes_de(m.get("content")) if isinstance(m, dict) else []


def texto_de(e):
    return "\n".join(str(x.get("text") or "") for x in blocos(e) if x.get("type") == "text")


def do_dev(e):
    """Mensagem digitada pelo dev; aviso automático e recado de outra sessão não contam."""
    if e.get("type") != "user" or any(e.get(k) for k in ("isMeta", "isSidechain", "isCompactSummary")):
        return False
    origem = e["origin"].get("kind") if isinstance(e.get("origin"), dict) else None
    if origem:
        return origem == "human"
    if any(x.get("type") == "tool_result" for x in blocos(e)):
        return False
    texto = re.sub(r"(?s)<system-reminder\b.*?</system-reminder\b[^>]*>", "", texto_de(e)).strip()
    if not texto:
        return any(x.get("type") in ("image", "document") for x in blocos(e))
    return not (AUTOMATICO.match(texto) or texto.startswith(INTERRUPCAO))


def atividade(e):
    """Sinal de que o agente estava trabalhando, ou foi interrompido, neste horário."""
    if e.get("type") == "assistant":
        return True
    return e.get("type") == "user" and (texto_de(e).startswith(INTERRUPCAO)
                                        or any(x.get("type") == "tool_result" for x in blocos(e)))


def unidos(intervalos):
    """Os mesmos intervalos sem sobreposição."""
    juntos = []
    for i, f in sorted((i, f) for i, f in intervalos if i and f):
        if juntos and i <= juntos[-1][1]:
            juntos[-1][1] = max(juntos[-1][1], f)
        else:
            juntos.append([i, f])
    return juntos


EXCLUIDOS = unidos(INTERVALOS_FORA)


def duracao(inicio, fim):
    """Segundos entre dois horários, sem os intervalos excluídos."""
    excluidos = sum(max(0.0, (min(f, fim) - max(i, inicio)).total_seconds()) for i, f in EXCLUIDOS)
    return max(0.0, (fim - inicio).total_seconds() - excluidos)


def tipo_do_agente(arquivo):
    try:
        tipo = json.loads(arquivo.with_suffix(".meta.json").read_text(encoding="utf-8")).get("agentType")
    except (OSError, ValueError, AttributeError):
        tipo = None
    return tipo or next((e["attributionAgent"] for e in le(arquivo) if e.get("attributionAgent")), "desconhecido")


def pai_do_agente(arquivo):
    """Id do subagente que abriu este; None quando foi a conversa principal."""
    try:
        return json.loads(arquivo.with_suffix(".meta.json").read_text(encoding="utf-8")).get("parentAgentId")
    except (OSError, ValueError, AttributeError):
        return None


def soma_dos_filhos(custos, pais, revisoes):
    """Custo de cada revisão com o dos subagentes abaixo dela."""
    total = collections.Counter({r: custos[r] for r in revisoes})
    for execucao, usd in custos.items():
        # revisão aberta por outra revisão já entrou com o próprio custo: somar acima contaria duas vezes
        acima, passados = None if execucao in revisoes else pais.get(execucao), {execucao}
        while acima and acima not in passados:
            if acima in revisoes:
                total[acima] += usd
                break
            passados.add(acima)
            acima = pais.get(acima)
    return total


def vigente(marcos, t, antes):
    """Valor do último marco até o horário t."""
    i = bisect.bisect_right([m for m, _ in marcos], t) - 1
    return marcos[i][1] if i >= 0 else antes


def linhas_fixas(texto, padrao):
    """Linhas que começam pelo padrão, sem a marcação do Markdown."""
    for linha in texto.split("\n"):
        r = padrao.match(MARCACAO.sub("", re.sub(r"[*`]", "", linha)))
        if r:
            yield r


def le_relatorio(texto):
    """Ângulo e achados de um relatório com fecho; achados é None se a quantidade declarada não bate."""
    fechos = list(linhas_fixas(texto, FECHO))
    if not fechos:
        return None
    linhas = [(r[1], r[2].lower()) for r in linhas_fixas(texto, ACHADO)]
    achados = dict(linhas)
    confere = len(achados) == len(linhas) == int(fechos[-1][2])
    # a revisão pela skill não separa ângulos
    return {"angulo": re.sub(r"\s", "", fechos[-1][1] or "todos"), "achados": achados if confere else None}


def entregas(eventos):
    """Relatórios que um subagente entregou, cada um com a primeira resposta do turno dele. Um recado de fora
    (com origem) abre outro turno; no turno vale o que saiu pelo SubagentHandback e, sem ele, o texto."""
    turnos = [[]]
    for e in eventos:
        if e.get("type") == "assistant":
            turnos[-1].append(e)
        elif e.get("origin"):
            turnos.append([])
    lidos = {}
    for turno in turnos:
        devolvidos = [(e, str((x.get("input") or {}).get("message") or "")) for e in turno for x in blocos(e)
                      if x.get("type") == "tool_use" and x.get("name") == "SubagentHandback"]
        respostas = [(e, texto_de(e)) for e in turno]
        for candidatos in (devolvidos, respostas):
            legiveis = [(e, texto, r) for e, texto in candidatos if (r := le_relatorio(texto))]
            for e, texto, r in legiveis:
                # o mesmo texto repetido é o mesmo relatório
                lidos.setdefault(texto, (e, r, turno[0]))
            if legiveis:
                break
    return list(lidos.values())


def chamadas_do_revisor(execucoes, custos):
    """Uma chamada por relatório entregue; execução sem relatório legível vale uma, sem contagem, que termina
    na última resposta."""
    chamadas = []
    for (revisor, execucao), eventos in execucoes.items():
        respostas = [(hora(e["timestamp"]), e) for e in eventos if e.get("type") == "assistant"]
        if not respostas:
            continue
        sem_relatorio = (respostas[-1][1], {"angulo": "-", "achados": None}, respostas[0][1])
        anterior = None
        for e, relatorio, abertura in entregas(eventos) or [sem_relatorio]:
            # a primeira chamada leva o custo da execução; a retomada começa quando ela volta a responder
            inicio, usd = respostas[0][0], custos[execucao]
            if anterior:
                desde, usd = hora(abertura["timestamp"]), 0
                inicio = next((h for h, _ in respostas if h > anterior and h >= desde), anterior)
            anterior = hora(e["timestamp"])
            chamadas.append({"revisor": revisor, "inicio": inicio, "fim": anterior, "usd": usd, "decisoes": {},
                             **relatorio})
    return sorted(chamadas, key=lambda c: c["inicio"])


def numera_rodadas(chamadas, sessao):
    """Nas chamadas em ordem de início, abre rodada a que começa depois de outra da rodada terminar."""
    rodada, fins = 0, []
    for c in chamadas:
        if not rodada or any(fim <= c["inicio"] for fim in fins):
            rodada, fins = rodada + 1, []
        fins.append(c["fim"])
        c["rodada"] = (sessao, rodada)


def decide(chamadas, texto, quando):
    """Liga cada linha DECISÃO ao relatório mais recente, já entregue, que tem o número; a última vale."""
    for r in linhas_fixas(texto, DECISAO):
        com_o_numero = [c for c in chamadas if c["fim"] <= quando and r[1] in (c["achados"] or {})]
        if com_o_numero:
            max(com_o_numero, key=lambda c: c["fim"])["decisoes"][r[1]] = r[2].lower()


def rendimento(chamadas):
    """Contagem de um conjunto de chamadas; sem nenhum relatório contável, os achados ficam sem número."""
    contaveis = [c for c in chamadas if c["achados"] is not None]
    achados = [(classe, c["decisoes"].get(n)) for c in contaveis for n, classe in c["achados"].items()]
    contagem = {"achados": len(achados),
                "impeditivos": sum(classe == "impeditivo" for classe, _ in achados),
                "aceitos": sum(d == "aceito" for _, d in achados),
                "descartados": sum(d == "descartado" for _, d in achados),
                "sem_decisao": sum(d is None for _, d in achados)}
    if not contaveis:
        contagem = dict.fromkeys(contagem)
    return {"rodadas": len({c["rodada"] for c in chamadas}), "chamadas": len(chamadas),
            "sem_contagem": len(chamadas) - len(contaveis), **contagem,
            "usd": round(sum(c["usd"] for c in chamadas), 6)}


# conversas do recorte, agrupadas pelo id (uma conversa pode ter cópia em mais de uma pasta)
grupos, ignoradas = collections.defaultdict(list), set()
for f in ARQUIVOS:
    if a.sessao and not f.stem.startswith(a.sessao):
        continue
    if a.dia and not a.branch and not any(p.lower() in f.parent.name.lower() for p in a.projeto):
        continue
    if f.stem[:8] in SESSOES_FORA:
        ignoradas.add(f.stem[:8])
        continue
    grupos[f.stem].append(f)


def ordem(grupo):
    """A bifurcação vem depois: o histórico que ela copiou fica com a conversa de origem."""
    sessao, arquivos = grupo
    bifurcada = any('"via":"fork"' in f.read_text(encoding="utf-8", errors="ignore") for f in arquivos)
    horarios = [h for f in arquivos for e in le(f) if (h := hora(e.get("timestamp")))]
    inicio, fim = (min(horarios).timestamp(), max(horarios).timestamp()) if horarios else (0, 0)
    # entre bifurcações do mesmo começo, quem parou antes é a mais antiga da cadeia
    return bifurcada, inicio, fim, sessao


estados, semprec, recortadas = collections.defaultdict(collections.Counter), set(), 0
# respostas e eventos já contados, em qualquer conversa
vistos, copiados = set(), set()
registrado, alheias = collections.defaultdict(set), set()
por_agente, usd_tipo = collections.defaultdict(collections.Counter), collections.Counter()
saidas, por_conversa = collections.defaultdict(collections.Counter), []
revisoes = []
for sessao, arquivos in sorted(grupos.items(), key=ordem):
    principal, subagentes = [], {}
    for f in arquivos:
        principal += [e for e in le(f) if hora(e.get("timestamp"))]
        for x in f.with_suffix("").glob("subagents/*.jsonl"):
            subagentes.setdefault(x.name, x)
    unicos = {}
    for e in principal:
        unicos.setdefault(e.get("uuid") or id(e), e)
    principal = sorted(unicos.values(), key=lambda e: e["timestamp"])
    # cada evento com o agente que o gerou e a execução dele (None na conversa principal)
    eventos = [("desconhecido" if e.get("isSidechain") else "principal", None, e) for e in principal]
    # execuções que chamaram a skill de revisão, e quem abriu cada subagente
    pela_skill, pais = set(), {}
    for nome, x in subagentes.items():
        agente, execucao = tipo_do_agente(x), f"{sessao}/{nome}"
        dele = list(le(x))
        eventos += [(agente, execucao, e) for e in dele]
        # a chamada que voltou com erro não é revisão, mesmo que o subagente tenha relatado depois
        falharam = {y.get("tool_use_id") for e in dele for y in blocos(e)
                    if y.get("type") == "tool_result" and y.get("is_error")}
        if any(y.get("type") == "tool_use" and y.get("name") == "Skill" and y.get("id") not in falharam
               and (y.get("input") or {}).get("skill") == SKILL_DE_REVISAO for e in dele for y in blocos(e)):
            pela_skill.add(execucao)
        if pai := pai_do_agente(x):
            pais[execucao] = f"{sessao}/agent-{pai}.jsonl"
    # execuções de skill isolada (context: fork): o que elas fazem conta como trabalho da conversa
    isoladas = {f"{sessao}/agent-{r.get('agentId')}.jsonl" for e in principal
                if isinstance(r := e.get("toolUseResult"), dict) and r.get("status") == "forked"}
    if a.branch:
        da_branch = [e for _, _, e in eventos if e.get("gitBranch") == a.branch]
        alheias |= {e.get("cwd") for e in da_branch if not do_projeto(e)}
        if not any(no_projeto(e) for e in da_branch):
            continue
    base = BASES | ({e.get("gitBranch") for _, _, e in eventos if provisoria(e)} - {a.branch})
    outra_entrega = bool(a.branch) and any(e.get("gitBranch") not in base | {a.branch}
                                           for e in principal if no_projeto(e))

    def vale(e):
        t = hora(e.get("timestamp"))
        if not t or fora(t) or e.get("uuid") in copiados or (a.dia and t.date().isoformat() != a.dia):
            return False
        if a.branch:
            b = e.get("gitBranch")
            return do_projeto(e) and (b == a.branch or (b in base and not outra_entrega))
        return True

    # linha do tempo dos estados, pelas trocas de título da própria conversa
    marcos, titulo = [], sessao[:8]
    for e in principal:
        titulo = e.get("customTitle") or e.get("aiTitle") or titulo
        for x in blocos(e):
            if x.get("type") == "tool_use" and str(x.get("name")).endswith("set_session_title"):
                r = re.match(rf"\s*([{EMOJIS}] [^·]+?)\s*·", str((x.get("input") or {}).get("title")))
                if r:
                    marcos.append((hora(e["timestamp"]), r[1]))
    cargas = [(hora(e["timestamp"]), v) for e in principal if (v := versao_carregada(e))]
    primeira = cargas[0][1] if cargas else "desconhecida"

    s, agentes, trabalho = collections.Counter(), collections.Counter(), []
    desta = collections.defaultdict(set)
    custos, tipos = collections.defaultdict(collections.Counter), collections.Counter()
    ferramentas, execucoes = collections.defaultdict(collections.Counter), collections.defaultdict(set)
    chamadas = {x.get("id"): str(x.get("name")) for _, _, e in eventos for x in blocos(e) if x.get("type") == "tool_use"}
    devolvidos, compactacoes, horarios, contados = set(), {}, [], set()
    do_revisor, custo_execucao, falas = collections.defaultdict(list), collections.Counter(), []
    for agente, execucao, ev in eventos:
        sec = execucao is not None
        if not vale(ev):
            if not sec and ev.get("uuid") not in copiados:
                recortadas += 1
            continue
        t = hora(ev["timestamp"])
        horarios.append(t)
        if ev.get("uuid"):
            contados.add(ev["uuid"])
        estado = vigente(marcos, t, "sem estado")
        revisor = SKILL_DE_REVISAO if execucao in pela_skill else (
            agente if sec and agente.split(":")[-1] == REVISOR_ANTIGO else None)
        if revisor and ev.get("type") in ("assistant", "user"):
            do_revisor[revisor, execucao].append(ev)
        elif agente == "principal" and ev.get("type") == "assistant":
            falas.append((texto_de(ev), t))
        acompanha = not sec or execucao in isoladas
        if acompanha:
            trabalho.append((t, estado))
        if agente == "principal" and ev.get("subtype") == "compact_boundary":
            c = ev.get("compactMetadata") or {}
            compactacoes[ev.get("uuid") or t] = (t, {"automatica": c.get("trigger") == "auto",
                                                     "antes": c.get("preTokens"), "depois": c.get("postTokens")})
        m = ev.get("message") or {}
        for x in blocos(ev):
            if acompanha and x.get("type") == "tool_use" and x.get("name") in ("Agent", "Task"):
                agentes[str((x.get("input") or {}).get("subagent_type") or "geral")] += 1
            elif x.get("type") == "tool_result":
                ident = x.get("tool_use_id")
                if ident in devolvidos:
                    continue
                devolvidos.add(ident)
                d = ev.get("permissionDecision")
                if isinstance(d, dict) and (d.get("decision"), d.get("source")) == ("reject", "hook"):
                    s["barrados"] += 1
                partes = partes_de(x.get("content"))
                ferramentas[chamadas.get(ident, "desconhecida")].update(
                    resultados=1, imagens=sum(y.get("type") == "image" for y in partes),
                    caracteres=sum(len(str(y.get("text") or "")) for y in partes if y.get("type") == "text"))
        u = m.get("usage")
        resposta = m.get("id") or sessao
        if ev.get("type") != "assistant" or not u or resposta in vistos:
            continue
        vistos.add(resposta)
        h1 = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
        escrito = u.get("cache_creation_input_tokens") or 0
        v = (u.get("input_tokens") or 0, u.get("output_tokens") or 0, escrito, u.get("cache_read_input_tokens") or 0)
        familia = next((k for k in PRECO if re.search(k + SEM_OUTRA_VERSAO, str(m.get("model")))), None)
        p = PRECO.get(familia)
        if familia in FAIXA and v[0] + v[2] + v[3] > FAIXA[familia][0]:
            p = FAIXA[familia][1]
        if sum(v):
            desta["versoes"].add(vigente(cargas, t, primeira))
            desta["modelos"].add(str(m.get("model")))
            execucoes[agente].add(execucao or sessao)
            if ev.get("gitBranch") in SEM_BRANCH or sem_repositorio(str(ev.get("cwd") or "")):
                desta["sem_git"].add(ev.get("cwd"))
            else:
                desta["pastas"].add(ev.get("cwd"))
                desta["branches"].add(ev.get("gitBranch"))
        parcelas = (0.0,) * len(CAMPOS)
        if p:
            parcelas = (v[0] * p[0] / 1e6, v[1] * p[1] / 1e6, ((escrito - h1) * p[2] + h1 * p[3]) / 1e6,
                        v[3] * p[4] / 1e6)
        elif sum(v):
            semprec.add(str(m.get("model")))
        tipos.update(dict(zip(CAMPOS, parcelas, strict=True)))
        for alvo in (s, estados[estado], custos[agente]):
            alvo.update(dict(zip(CAMPOS, v)))
            alvo["usd"] += sum(parcelas)
        if agente == "principal":
            s["contexto"] = max(s["contexto"], v[0] + v[2] + v[3])
        if execucao:
            custo_execucao[execucao] += sum(parcelas)

    trabalho.sort(key=lambda x: x[0])
    for (anterior, _), (t, estado) in zip(trabalho, trabalho[1:], strict=False):
        if (t - anterior).total_seconds() < 300:
            s["ativo"] += (t - anterior).total_seconds()
            estados[estado]["ativo"] += (t - anterior).total_seconds()

    # espera pelo dev: do último sinal do agente até a mensagem ou a resposta dele, as duas pontas no recorte
    ultima = None
    cronologia = sorted(((h, execucao, e) for _, execucao, e in eventos if (h := hora(e.get("timestamp")))),
                        key=lambda x: x[0])
    for t, execucao, ev in cronologia:
        digitada = execucao is None and do_dev(ev)
        respondida = execucao is None and any(
            x.get("type") == "tool_result" and chamadas.get(x.get("tool_use_id")) in PERGUNTAS for x in blocos(ev))
        if ultima and (digitada or respondida) and vale(ev) and vale(ultima[1]):
            espera = duracao(ultima[0], t)
            s["espera"] += espera
            estados[vigente(marcos, ultima[0], "sem estado")]["espera"] += espera
        if atividade(ev):
            ultima = (t, ev)
        elif digitada:
            ultima = None

    copiados |= contados

    if s["ativo"] or s["saída"]:
        for nome, valores in desta.items():
            registrado[nome] |= valores
        for agente, quais in execucoes.items():
            por_agente[agente].update(custos[agente])
            por_agente[agente]["execucoes"] += len(quais)
        usd_tipo.update(tipos)
        custo_da_revisao = soma_dos_filhos(custo_execucao, pais, {execucao for _, execucao in do_revisor})
        chamadas_revisao = chamadas_do_revisor(do_revisor, custo_da_revisao)
        numera_rodadas(chamadas_revisao, sessao)
        for texto_dito, quando in falas:
            decide(chamadas_revisao, texto_dito, quando)
        revisoes += chamadas_revisao
        for nome, valores in ferramentas.items():
            saidas[nome].update(valores)
        pedidos = [x for f in arquivos if (x := primeiro_pedido(f))]
        por_conversa.append({
            "id": sessao, "titulo": titulo[:60], "s": s, "agentes": agentes,
            "inicio": min(horarios), "fim": max(horarios),
            "inicial": min(pedidos, key=lambda x: x["quando"])["tokens"] if pedidos else None,
            "compactacoes": [c for _, c in sorted(compactacoes.values(), key=lambda x: x[0])]})

aviso = (f"A branch também aparece fora do projeto, sem contar: {', '.join(topos(alheias))} (--projeto <pasta>)."
         if alheias else "")
if not por_conversa:
    sys.exit("nenhuma conversa encontrada"
             + (f" no projeto {', '.join(PROJETOS)}. {aviso}".rstrip() if a.branch else ""))


def fmt(n):
    return f"{n / 1e6:.1f}M" if n >= 1e6 else f"{n / 1e3:.0f}k" if n >= 1000 else str(n)


def linha(nome, s):
    return f"| {nome} | " + " | ".join(fmt(s[c]) for c in CAMPOS) + f" | {s['usd']:.2f} | {s['ativo'] / 60:.0f} |"


def tabela(titulo, colunas, filas):
    corpo = ["| " + " | ".join(str(v).replace("|", "/") for v in f) + " |" for f in (colunas, *filas)]
    return ["", f"### {titulo}", corpo[0], "|---" * len(colunas) + "|", *corpo[1:]]


def parte(valor, todo):
    return f"{valor / todo:.0%}" if todo else "-"


def minutos(segundos):
    return f"{segundos / 60:.0f}"


def resumo_compactacoes(lista):
    cada = ", ".join(f"{fmt(c['antes'] or 0)} → {fmt(c['depois'] or 0)} ({'auto' if c['automatica'] else 'manual'})"
                     for c in lista)
    return f"{len(lista)}: {cada}" if lista else "0"


total = collections.Counter()
for c in por_conversa:
    total.update({k: v for k, v in c["s"].items() if k != "contexto"})
alvo = a.branch or a.dia or a.sessao
projetos = PROJETOS or topos(registrado["pastas"] or registrado["sem_git"])
versoes, modelos = sorted(registrado["versoes"]), sorted(registrado["modelos"])
cab = "| " + " | ".join(("", *CAMPOS, "US$", "min")) + " |\n" + "|---" * 7 + "|"
por_conversa.sort(key=lambda c: -c["s"]["usd"])
saida = [f"## Avaliação: {alvo} ({datetime.now():%Y-%m-%d %H:%M})", "",
         f"Projeto: {', '.join(projetos) or '-'} | versão do plugin: {', '.join(versoes) or '-'} | "
         f"modelos: {', '.join(modelos) or '-'}", "", cab, linha("**Total**", total), "",
         "### Por conversa", cab]
saida += [linha(c["titulo"].replace("|", "/"), c["s"]) for c in por_conversa]
saida += ["", "### Por estado do título", cab]
saida += [linha(e, s) for e, s in sorted(estados.items(), key=lambda x: -x[1]["usd"])]

ordenadas = sorted(saidas.items(), key=lambda x: (-x[1]["caracteres"], x[0]))
escritos = sum(s["caracteres"] for _, s in ordenadas)
demais = ordenadas[MAIORES:]
if demais:
    soma = sum((s for _, s in demais), collections.Counter())
    demais = [(f"demais ({len(demais)})", soma)]
corrido = duracao(min(c["inicio"] for c in por_conversa), max(c["fim"] for c in por_conversa))

saida += tabela("Custo por agente", ("agente", "execuções", *CAMPOS, "US$", "% do US$"), [
    (nome, s["execucoes"], *(fmt(s[c]) for c in CAMPOS), f"{s['usd']:.2f}", parte(s["usd"], total["usd"]))
    for nome, s in sorted(por_agente.items(), key=lambda x: -x[1]["usd"])])
saida += tabela("Custo por tipo de token", ("tipo", "tokens", "US$", "% do US$"), [
    (c, fmt(total[c]), f"{usd_tipo[c]:.2f}", parte(usd_tipo[c], total["usd"])) for c in CAMPOS])
revisao = {}
for nome in sorted({c["revisor"] for c in revisoes}):
    dele = [c for c in revisoes if c["revisor"] == nome]
    revisao[nome] = {**rendimento(dele), "por_angulo": {
        angulo: rendimento([c for c in dele if c["angulo"] == angulo])
        for angulo in sorted({c["angulo"] for c in dele})}}
if revisao:
    saida += tabela("Rendimento da revisão",
                    ("revisor", "ângulo", "rodadas", "chamadas", "sem contagem", "achados", "impeditivos", "aceitos",
                     "descartados", "sem decisão", "US$"),
                    [(nome, angulo, *("-" if r[k] is None else r[k] for k in (
                        "rodadas", "chamadas", "sem_contagem", "achados", "impeditivos", "aceitos", "descartados",
                        "sem_decisao")), f"{r['usd']:.2f}")
                     for nome, dele in revisao.items()
                     for angulo, r in (*dele["por_angulo"].items(), ("total", dele))])
    saida += ["", "Aceito e descartado são o que a conversa principal anotou, não prova de que o achado procede. "
              "Sem contagem: relatório sem o fecho (formato antigo ou interrompido) ou com a quantidade que não bate; "
              "os achados dele não entram."]
saida += tabela("Contexto (conversa principal)", ("conversa", "inicial", "máximo", "compactações"), [
    (c["titulo"], fmt(c["inicial"]) if c["inicial"] else "-", fmt(c["s"]["contexto"]),
     resumo_compactacoes(c["compactacoes"])) for c in por_conversa])
saida += tabela("Maiores saídas de ferramenta", ("ferramenta", "resultados", "caracteres", "% do texto", "imagens"), [
    (nome, s["resultados"], fmt(s["caracteres"]), parte(s["caracteres"], escritos), s["imagens"])
    for nome, s in ordenadas[:MAIORES] + demais])
saida += tabela("Tempo (min)", ("conversa", "corrido", "ativo", "esperando o dev"), [
    ("**Total**", minutos(corrido), minutos(total["ativo"]), minutos(total["espera"])),
    *((c["titulo"], minutos(duracao(c["inicio"], c["fim"])), minutos(c["s"]["ativo"]), minutos(c["s"]["espera"]))
      for c in por_conversa)])
saida += tabela("Tempo por estado do título (min)", ("estado", "ativo", "esperando o dev"), [
    (e, minutos(s["ativo"]), minutos(s["espera"]))
    for e, s in sorted(estados.items(), key=lambda x: -(x[1]["ativo"] + x[1]["espera"]))])
agentes = sum((c["agentes"] for c in por_conversa), collections.Counter())
maior_contexto = max(c["s"]["contexto"] for c in por_conversa)
contadas = sorted(c["id"] for c in por_conversa)
saida += ["", f"Conversas: {len(por_conversa)} | maior contexto: {fmt(maior_contexto)} | "
          f"agentes: {dict(agentes) or 'nenhum'} | comandos barrados por hook: {total['barrados']}",
          "Custo estimado por tabela de API; revisão do CI e sessões na nuvem ficam de fora.",
          "Também fica de fora o que o Claude Code não grava na transcrição, como o pedido que compacta o contexto.",
          "Espera de menos de 5 min entra no ativo e na espera; pedido de permissão não é gravado e não conta. "
          "No total, ativo e espera somam as conversas e podem passar do corrido."]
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


def consumo(s):
    return {**{n: s[c] for n, c in zip(NOMES, CAMPOS, strict=True)}, "usd": round(s["usd"], 6)}


def tempos(s):
    return {"ativo_min": round(s["ativo"] / 60, 1), "espera_dev_min": round(s["espera"] / 60, 1)}


def medidas(s):
    return {**consumo(s), **tempos(s)}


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
    filtro = ",".join(sorted(pasta(p) for p in PROJETOS) if a.branch
                      else sorted({p.casefold() for p in a.projeto}) if a.dia else [])
    sessoes = ",".join(contadas) if a.sessao else ""
    historico = destino.with_suffix(".jsonl")
    grava_registro(historico, {
        "formato": 2,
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
        "conversas": contadas,
        "maior_contexto": maior_contexto,
        "corrido_min": round(corrido / 60, 1),
        "por_agente": {nome: {"execucoes": s["execucoes"], **consumo(s)} for nome, s in por_agente.items()},
        "usd_por_tipo": {n: round(usd_tipo[c], 6) for n, c in zip(NOMES, CAMPOS, strict=True)},
        "por_conversa": {c["id"]: {
            "contexto_inicial": c["inicial"], "contexto_maximo": c["s"]["contexto"],
            "compactacoes": c["compactacoes"], "corrido_min": round(duracao(c["inicio"], c["fim"]) / 60, 1),
            **tempos(c["s"])}
            for c in por_conversa},
        "saida_ferramentas": {
            "caracteres": escritos, "imagens": sum(s["imagens"] for _, s in ordenadas),
            "maiores": [{"ferramenta": nome, "resultados": s["resultados"], "caracteres": s["caracteres"],
                         "imagens": s["imagens"]} for nome, s in ordenadas[:MAIORES]]},
        "revisao": revisao,
        "agentes": dict(agentes),
        "barrados": total["barrados"],
    })
    print(f"\nsalvo em {destino} e {historico}")
