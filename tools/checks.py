"""Validações do gateflow. Só lê (git e gh).

  python checks.py task <issue>
  python checks.py pr --issue <n> [--base develop | --base-opcional] [--head BRANCH] [--body-file ARQ]
  python checks.py seguranca [--base develop]   (diz se o diff pede /security-review)
  python checks.py decisao '1.1: aceito · <o que foi achado> · <o que foi feito>' '1.2: descartado · <achado> · <motivo>'
Código de saída 1 quando há bloqueio.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
NUMERADOS = re.compile(r"^(.*/(?:migrations|decisions|adr))/(\d{3,4})[_-][^/]+$")
# o arquivo e o limite são os da seção 8 de skills/implementation-workflow/SKILL.md
LICOES, LIMITE_DAS_LICOES = "docs/licoes.md", 4000
# o formato é o do item Pendências de references/rules.md ("Fechamento")
FORMATO_DA_PENDENCIA = "- [ ] <tipo> · <agente|dev> · <o que fazer>"
TIPOS_DE_PENDENCIA = "conferência|espera|tarefa sugerida|decisão|ação do dev"
PENDENCIA = re.compile(rf"- \[[ xX]\] (?i:(?:{TIPOS_DE_PENDENCIA}) · (?:agente|dev)) · \S")
NENHUMA = re.compile(r"(?i)[ \t]*(?:[-*+] )?\**nenhuma\.?\**\.?[ \t]*$")
# o conteúdo da seção, até o próximo título ou a assinatura; fila.py lê a mesma
SECAO_DE_PENDENCIAS = re.compile(r"(?ms)^## Pendências[ \t]*$(.*?)(?=^##? |^🤖|\Z)")
# comentário e bloco de código, só os que abrem a linha: `<!--` citado no meio da frase não abre nada
FORA_DO_TEXTO = re.compile(r"(?ms)^[ \t]*(?:<!--.*?-->|(?P<cerca>`{3,}|~{3,})[^`\n]*$.*?^[ \t]*(?P=cerca))")
# a decisão sobre um achado da revisão local: o evaluate conta a saída deste subcomando (skills/implementation-workflow, §6)
DECISAO = re.compile(r"(\d+\.\d+): (aceito|descartado) · (\S.*?) · (\S.*)")
FORMATO_DA_DECISAO = "<número>: aceito|descartado · <o que foi achado> · <o que foi feito ou o motivo>"
# o gatilho do /security-review (seção 6 de skills/implementation-workflow/SKILL.md; ADR 0007)
# texto nunca conta; teste não conta nas regras de código, mas workflow ou compose de teste segue valendo
TEXTO = re.compile(r"(?i)\.md$|^docs/")
TESTE = re.compile(r"(?i)(^|/)(tests?|__tests__)/|(^|/)test_[^/]*$|[._](test|spec)\.[^/.]+$")
VALE_EM_TESTE = {"automação ou hook", "permissões do Claude Code", "ambiente ou contêiner"}
CAMINHOS_SENSIVEIS = {
    # pasta hooks/ no meio do caminho só conta com script: a de um front guarda componentes
    "automação ou hook": r"^hooks/|(^|/)(\.github|\.husky|\.githooks|\.claude/hooks)/"
                         r"|(^|/)hooks/[^/]*\.(sh|bash|py|ps1|cmd|bat|json)$",
    "permissões do Claude Code": r"(^|/)\.claude/settings[^/]*\.json$",
    "ambiente ou contêiner": r"(?i)(^|/)(\.env[^/]*|dockerfile[^/]*|[^/]*\.dockerfile|(docker-)?compose[^/]*\.ya?ml)$",
    "dependências": r"(^|/)(package(-lock)?\.json|yarn\.lock|pnpm-lock\.yaml|requirements[^/]*\.txt|pyproject\.toml"
                    r"|poetry\.lock|uv\.lock|Pipfile(\.lock)?|go\.(mod|sum)|Cargo\.(toml|lock)|Gemfile(\.lock)?"
                    r"|pom\.xml|build\.gradle(\.kts)?|composer\.(json|lock))$",
    "nome de acesso ou segredo": r"(?i)auth|login|permiss|token|secret|crypt|passw|senha",
}
LINHAS_SENSIVEIS = {
    "execução de comando": r"\bsubprocess\b|\bos\.(system|popen)\b|\bchild_process\b|\bexec(File)?Sync\b"
                           r"|\bshell\s*=\s*True|\b(exec|eval|execFile|spawn|spawnSync)\s*\(",
    "consulta ao banco": r"\.\$?(execute(many|script|Query|Update|Raw|RawUnsafe)?|query(Raw|RawUnsafe)?|raw)\s*\("
                         r"|\$(query|execute)Raw(Unsafe)?\b",
    "HTML ou desserialização sem proteção": r"(inner|outer)HTML|insertAdjacentHTML|dangerouslySetInnerHTML"
                                            r"|\bpickle\.|\byaml\.load\s*\(",
    "segredo ou TLS": r"(?i)password|secret|api_?key|private_?key|\bjwt\b|\bverify\s*=\s*False|rejectUnauthorized",
    # contato externo: rota e dado de requisição recebem de fora; a chamada de rede fala com terceiro
    "entrada de fora": r"@[\w.]+\.(route|get|post|put|patch|delete|websocket|api_route)\(\s*($|f?[\"'](/|[\"']))"
                       r"|\b(app|router|\w+Router)\.(get|post|put|patch|delete|all|use|route)\(\s*($|[\"'`]/)"
                       r"|@(Get|Post|Put|Patch|Delete|Request)(Mapping\b|\()|\[Http(Get|Post|Put|Patch|Delete)\b"
                       r"|\.Map(Get|Post|Put|Patch|Delete)\(|\bHandleFunc\(|\burlpatterns\b|\brouter\.register\("
                       r"|\bre_path\(|(?<![.\w])path\(\s*($|r?[\"'][^\"']*[\"']\s*,)"
                       r"|\bexport\s+(async\s+)?function\s+(GET|POST|PUT|PATCH|DELETE)\b"
                       r"|\brequest\.(args|form|json|files|data|values|cookies|headers|get_json|body|GET|POST|FILES"
                       r"|META|query_params|path_params)\b|\breq\.(body|query|params|headers|cookies|files?)\b"
                       r"|(?i:webhook)",
    "chamada de rede": r"\b(requests|httpx)\.(get|post|put|patch|delete|head|request|stream|Session|(Async)?Client)\("
                       r"|\burllib\.request\b|\burlopen\(|(?<![.\w])fetch\(|\b(window|globalThis)\.fetch\("
                       r"|\baiohttp\.|\baxios\b|\bHttpClient\b|\bnew\s+(WebSocket|XMLHttpRequest)\b"
                       r"|\bhttps?\.(get|request|Get|Post|NewRequest)\(|\bsocket\.socket\(",
}
bloqueios, avisos = [], []


def roda(*cmd, inteiro=False):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        if cmd[0] != "gh":
            raise
        return None  # sem o gh, ou lento: vira aviso, e os bloqueios já achados saem
    if r.returncode != 0:
        return None
    return r.stdout if inteiro else r.stdout.strip()


def gh(*args):
    saida = roda("gh", *args)
    if saida is None:
        avisos.append(f"não consegui consultar o GitHub (gh {' '.join(args[:2])}); confira à mão")
        return None
    return json.loads(saida)


def cita(n, ramo):
    """O número como parte separada do nome da branch: não dentro de palavra, hash ou versão."""
    return re.search(rf"(?<![^\W_])(?<!\d\.){n}(?![^\W_]|\.\d)", ramo)


def tarefa(n):
    eu = roda("gh", "api", "user", "--jq", ".login")
    i = gh("issue", "view", n, "--json", "state,assignees,title")
    if i:
        donos = [a["login"] for a in i["assignees"]]
        print(f"issue #{n} [{i['state']}] {i['title']} | responsável: {', '.join(donos) or 'ninguém'}")
        if i["state"] != "OPEN":
            bloqueios.append("a issue não está aberta")
        if donos and eu not in donos:
            bloqueios.append(f"a issue está com {', '.join(donos)}")
    for p in gh("pr", "list", "--state", "all", "--limit", "100", "--json", "number,state,headRefName,body,author") or []:
        if re.search(rf"(?i)(closes|fixes|resolves) #{n}\b", p["body"] or "") or cita(n, p["headRefName"]):
            texto = f"PR #{p['number']} [{p['state']}] de {p['author']['login']} já trata a issue"
            alheia = p["state"] == "OPEN" and p["author"]["login"] != eu
            (bloqueios if alheia else avisos).append(texto)
    ramos = [r for r in (roda("git", "branch", "-a", "--format=%(refname:short)") or "").splitlines() if cita(n, r)]
    if ramos:
        avisos.append(f"branch existente: {', '.join(ramos[:4])}")


def confere_corpo(a):
    try:
        corpo = Path(a.body_file).read_text(encoding="utf-8-sig")
    except UnicodeError:
        bloqueios.append(f"salve o corpo da PR em UTF-8: {a.body_file}")
        return
    # tarefa ainda sem número (plano com nome curto) não tem issue para fechar
    if a.issue.isdigit() and not re.search(rf"(?i)(closes|fixes|resolves) #{a.issue}\b", corpo):
        bloqueios.append(f"o corpo da PR não tem 'Closes #{a.issue}'")
    if not re.search(r"https://github\.com/[^/\s]+/[^/\s]+/blob/[0-9a-f]{40}/\S+/RESUMO\.md", corpo):
        bloqueios.append("o corpo da PR não tem a seção Evidência com link absoluto para o RESUMO.md "
                         "(gere com tools/evidencia_pr.py depois de versionar e enviar a evidência)")
    confere_pendencias(corpo)


def confere_pendencias(corpo):
    # o que está em comentário ou bloco de código fala do formato: não é a seção nem pendência
    limpo = FORA_DO_TEXTO.sub("", corpo)
    secoes = SECAO_DE_PENDENCIAS.findall(limpo)
    if not secoes:
        bloqueios.append("o corpo da PR não tem a seção '## Pendências' (o que sobra para depois do merge; "
                         "sem item, 'Nenhuma')")
        return
    linhas = [linha for secao in secoes for linha in secao.splitlines()]
    sem_item = any(NENHUMA.match(linha) for linha in linhas)
    # item de lista sem caixa também conta: seria uma pendência que ninguém lê depois
    itens = [linha for linha in linhas if re.match(r"([-*+]|\d+\.)\s|\s*([-*+]|\d+\.)\s*\[[ xX]?\]", linha)
             and not NENHUMA.match(linha)]
    if not itens and not sem_item:
        bloqueios.append("a seção Pendências do corpo da PR não tem item nem a linha 'Nenhuma': "
                         "uma caixa por item, ou só 'Nenhuma'")
    bloqueios.extend(f"pendência fora do formato '{FORMATO_DA_PENDENCIA}' (tipo: "
                     f"{TIPOS_DE_PENDENCIA.replace('|', ', ')}): {linha.strip()}"
                     for linha in itens if not PENDENCIA.match(linha))


def existe(ref):
    return roda("git", "rev-parse", "--verify", "-q", ref)


def base_de(a):
    return a.base or next((b for b in ("develop", "main", "master") if existe(f"origin/{b}") or existe(b)), None)


def seguranca(a):
    """Imprime cada motivo do diff desde a base (com o que ainda não foi commitado) e devolve se há algum."""
    base = base_de(a)
    if not base:
        bloqueios.append("não achei a branch base; informe --base")
        return False
    ref = f"origin/{base}" if existe(f"origin/{base}") else base
    if ref == roda("git", "branch", "--show-current"):
        bloqueios.append(f"você está na própria base ({base}): o diff desde ela não mostra os commits da tarefa")
        return False
    diff = ("git", "-c", "core.quotePath=false", "diff", "--no-renames", "--no-relative", "--no-color",
            "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", "--merge-base", ref)
    nomes = roda(*diff, "--name-only", "-z", inteiro=True)
    mudancas = roda(*diff, "--unified=0", inteiro=True)
    if nomes is None or mudancas is None:
        bloqueios.append(f"não consegui ler o diff desde {ref}")
        return False
    motivos = [(f, regra) for f in nomes.split("\0") if f and not TEXTO.search(f)
               for regra, padrao in CAMINHOS_SENSIVEIS.items()
               if re.search(padrao, f) and (regra in VALE_EM_TESTE or not TESTE.search(f))]
    arquivo, no_cabecalho = None, True
    for linha in mudancas.split("\n"):
        if linha.startswith("diff --git "):
            arquivo, no_cabecalho = None, True
        elif linha.startswith("@@"):
            no_cabecalho = False
        elif no_cabecalho:
            if linha.startswith(("--- a/", "+++ b/")):
                arquivo = linha[6:].rstrip("\t")
        elif linha[:1] in ("+", "-") and arquivo and not (TEXTO.search(arquivo) or TESTE.search(arquivo)):
            motivos += [(arquivo, regra) for regra, padrao in LINHAS_SENSIVEIS.items() if re.search(padrao, linha[1:])]
    for f, regra in dict.fromkeys(motivos):
        print(f"{f}: {regra}")
    if motivos:
        # o /security-review só lê commits, e sempre roda antes um git diff contra origin/HEAD
        print(f"intervalo: {ref}...HEAD")
        if not existe("origin/HEAD"):
            avisos.append("sem origin/HEAD o /security-review falha; rode antes: git remote set-head origin -a"
                          if roda("git", "remote", "get-url", "origin")
                          else "sem o remoto origin o /security-review não roda; anote na evidência")
    soltos = (roda("git", "-c", "core.quotePath=false", "ls-files", "--others", "--exclude-standard", "--full-name",
                   "--", ":/") or "").splitlines()
    if soltos:
        resto = f" e mais {len(soltos) - 4}" if len(soltos) > 4 else ""
        avisos.append(f"arquivo novo sem git add ficou de fora: {', '.join(soltos[:4])}{resto}")
    return bool(motivos)


def pr(a):
    raiz = Path(roda("git", "rev-parse", "--show-toplevel") or ".")
    base = base_de(a)
    if not base and not a.base_opcional:
        bloqueios.append("não achei a branch base; informe --base")
        return
    branch = a.head or roda("git", "branch", "--show-current")
    if branch == base:
        bloqueios.append(f"você está na própria base ({base})")
    resumo = raiz / "temp/evidencia" / f"evidencia-{a.issue}" / "RESUMO.md"
    if not resumo.is_file():
        bloqueios.append(f"falta a evidência: {resumo.relative_to(raiz).as_posix()}")
    if a.body_file and not Path(a.body_file).is_file():
        bloqueios.append(f"o arquivo do corpo da PR não existe: {a.body_file}")
    elif a.body_file:
        confere_corpo(a)
    if not base:
        avisos.append("não achei a branch base; atraso em relação a ela, números repetidos e o limite das lições "
                      "não foram conferidos")
        return
    ref = f"origin/{base}" if roda("git", "rev-parse", "--verify", "-q", f"origin/{base}") else base
    ponta = a.head if a.head and roda("git", "rev-parse", "--verify", "-q", a.head) else "HEAD"
    if int(roda("git", "rev-list", "--count", f"{ponta}..{ref}") or 0):
        avisos.append(f"a branch está atrás de {ref}; atualize antes")
    if roda("git", "diff", "--name-only", f"{ref}...{ponta}", "--", f":/{LICOES}"):
        # sem arquivo na ponta (apagado), roda devolve None
        texto = roda("git", "show", f"{ponta}:{LICOES}", inteiro=True) or ""
        tamanho = len(texto.removeprefix("\ufeff"))
        if tamanho > LIMITE_DAS_LICOES:
            bloqueios.append(f"{LICOES} passa de {LIMITE_DAS_LICOES} caracteres ({tamanho}); "
                             "junte ou troque lições e mostre o texto ao dev")
    meus = (roda("git", "diff", "--name-only", "--diff-filter=A", f"{ref}...{ponta}") or "").splitlines()
    novos = {(m[1], m[2]): f for f in meus if (m := NUMERADOS.match(f))}
    if novos:
        for p in gh("pr", "list", "--state", "open", "--limit", "50", "--json", "number,headRefName,files") or []:
            if p["headRefName"] == branch:
                continue
            for arq in p["files"]:
                m = NUMERADOS.match(arq["path"])
                if m and (m[1], m[2]) in novos and arq["path"] != novos[m[1], m[2]]:
                    bloqueios.append(f"número {m[2]} em {m[1]} também usado pela PR #{p['number']}")


def decisao(linhas):
    """Imprime uma linha `DECISÃO` por entrada, ou nenhuma se alguma estiver fora do formato."""
    ruins = [x for x in linhas if not DECISAO.fullmatch(x.strip())]
    for x in ruins:
        bloqueios.append(f"decisão fora do formato ({FORMATO_DA_DECISAO}): {x}")
    if not ruins:
        for x in linhas:
            n, como, achado, resto = DECISAO.fullmatch(x.strip()).groups()
            print(f"DECISÃO {n}: {como} · {achado} · {resto}")


def principal():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("task").add_argument("issue")
    p = sub.add_parser("pr")
    p.add_argument("--issue", required=True)
    p.add_argument("--base")
    p.add_argument("--base-opcional", action="store_true")  # o push não tem como informar a base (portao.py)
    p.add_argument("--head")
    p.add_argument("--body-file")
    sub.add_parser("seguranca").add_argument("--base")
    sub.add_parser("decisao").add_argument("linhas", nargs="+")
    args = ap.parse_args()
    pede = False
    if args.cmd == "decisao":
        decisao(args.linhas)
        for x in dict.fromkeys(bloqueios):
            print(f"BLOQUEIO: {x}")
        sys.exit(1 if bloqueios else 0)
    if args.cmd == "seguranca":
        pede = seguranca(args)
    elif args.cmd == "task":
        tarefa(args.issue)
    else:
        pr(args)
    for x in dict.fromkeys(bloqueios):
        print(f"BLOQUEIO: {x}")
    for x in dict.fromkeys(avisos):
        print(f"aviso: {x}")
    if not bloqueios:
        if args.cmd == "seguranca":
            print("segurança: pede /security-review" if pede else "segurança: não pede")
        else:
            print("sem bloqueios")
    sys.exit(1 if bloqueios else 0)


# fila.py importa este arquivo para ler as pendências do mesmo jeito
if __name__ == "__main__":
    principal()
