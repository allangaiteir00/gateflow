"""Checa o projeto da pasta atual: modo, trabalho pendente, guias, skills parecidas e ambiente. Só lê."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
PLUGIN = Path(__file__).resolve().parents[1]
HOME = Path.home() / ".claude"

sys.path.insert(0, str(PLUGIN / "tools"))
from retomada import vivo  # noqa: E402


def roda(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    # só o fim: o espaço inicial é uma coluna do `git status`
    return r.stdout.rstrip() if r.returncode == 0 else None


raiz = Path(roda("git", "rev-parse", "--show-toplevel") or Path.cwd())
ESCOLHAS = Path.home() / ".yuni/choices.json"
try:
    escolhas = json.loads(ESCOLHAS.read_text(encoding="utf-8"))
except (OSError, ValueError):
    escolhas = {}
escolhas = {k: "yuni" if v == "gateflow" else v for k, v in escolhas.items()}  # nome antigo do plugin
chave = raiz.resolve().as_posix().lower()
if "--escolha" in sys.argv:
    valor = sys.argv[sys.argv.index("--escolha") + 1 :][:1]
    if not valor or valor[0] not in ("yuni", "projeto", "maquina"):
        sys.exit("use: --escolha yuni | projeto | maquina")
    escolhas[chave] = valor[0]
    ESCOLHAS.parent.mkdir(parents=True, exist_ok=True)
    ESCOLHAS.write_text(json.dumps(escolhas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"escolha registrada para {raiz}: {valor[0]}")
    sys.exit()
tem_git = roda("git", "rev-parse", "--is-inside-work-tree") == "true"
remoto = roda("git", "remote", "get-url", "origin") if tem_git else None


FORA = {".git", ".claude", "node_modules", ".venv", "venv", "temp", ".tmp", "__pycache__", "dist", "build"}


def lista():
    for pasta, subs, nomes in os.walk(raiz, onerror=lambda _: None):
        subs[:] = [s for s in subs if s not in FORA]
        for n in nomes:
            yield (Path(pasta) / n).relative_to(raiz).as_posix()


ARQUIVOS = sorted(lista(), key=lambda a: (a.count("/"), a))


def acha(*padroes):
    """`*` não atravessa pasta; `**/` vale zero ou mais pastas."""
    for padrao in padroes:
        rx = re.escape(padrao).replace(r"\*\*/", "(?:.*/)?").replace(r"\*", "[^/]*")
        achado = next((a for a in ARQUIVOS if re.fullmatch(rx, a)), None)
        if achado:
            return achado
    return None


def mudancas():
    """Arquivos sem commit desta pasta, ou None se o git não respondeu. Worktree aninhado não conta."""
    # sem `--no-optional-locks`, o status regrava o índice
    saida = roda("git", "--no-optional-locks", "-C", str(raiz), "status", "--porcelain", "-z", "-uall",
                 "--", ".", ":(exclude).claude/worktrees")
    if saida is None:
        return None
    campos, arquivos = iter(saida.split("\0")), []
    for campo in filter(None, campos):
        arquivos.append(campo[3:])
        if set("RC") & set(campo[:2]):
            next(campos, None)  # o nome antigo
    return arquivos


def de_outra_branch(arquivos, atual):
    """{branch: arquivos} com data de quando a pasta estava em outra branch, pelo reflog do HEAD.

    É indício: rename e cópia mantêm a data antiga, e o rebase troca de branch sem a entrada lida aqui.
    """
    log = roda("git", "-C", str(raiz), "log", "-g", "--date=unix", "--format=%gd%x09%gs", "HEAD") or ""
    # a mais nova primeiro
    trocas = re.findall(r"^HEAD@\{(\d+)\}\tcheckout: moving from (\S+) to ", log, re.MULTILINE)
    outras = {}
    for arquivo in arquivos:
        try:
            gravado = (raiz / arquivo).lstat().st_mtime
        except OSError:
            continue  # apagado: não há data
        # a primeira troca depois dessa data saiu da branch em que a pasta estava
        depois = [de for quando, de in trocas if int(quando) > gravado]
        if depois and depois[-1] != atual:
            outras.setdefault(depois[-1], []).append(arquivo)
    return outras


def raiz_de(pasta):
    return next((p for p in (pasta, *pasta.parents) if (p / ".git").exists()), pasta)


def outras_sessoes():
    """Sessões vivas do Claude Code nesta pasta, fora a atual.

    O registro é interno do Claude Code: o que não der para ler fica de fora.
    """
    meu_id, meu_pid = os.environ.get("CLAUDE_CODE_SESSION_ID"), os.environ.get("CLAUDE_PID")
    if os.environ.get("CLAUDECODE") and not (meu_id or meu_pid):
        return  # sem como separar a sessão atual das outras
    for registro in sorted((HOME / "sessions").glob("*.json")):
        try:
            s = json.loads(registro.read_text(encoding="utf-8"))
            pid, pasta = int(s["pid"]), Path(s["cwd"]).resolve()
            if str(pid) == meu_pid or (meu_id and s.get("sessionId") == meu_id):
                continue
            if not pasta.is_dir() or raiz_de(pasta) != raiz.resolve() or not vivo(pid):
                continue
            texto = f"{s.get('name') or 'sem nome'} ({s.get('status') or 'estado desconhecido'})"
        except Exception:  # formato de terceiro: nada ali derruba o preflight
            continue
        # numa linha só e sem caractere que o print recuse
        yield " ".join(texto.split()).encode("utf-8", "replace").decode("utf-8")


def alguns(arquivos):
    resto = len(arquivos) - 5
    return ", ".join(arquivos[:5]) + (f" (+{resto})" if resto > 0 else "")


# (nome, essencial no MVP, essencial no produto, padrões)
GUIAS = [
    ("README", 1, 1, ["README*"]),
    ("Instruções para a IA (CLAUDE.md ou AGENTS.md)", 1, 1, ["CLAUDE.md", "AGENTS.md"]),
    ("Guias de código (docs/conventions)", 0, 1, ["docs/conventions/*.md"]),
    ("Guia de testes", 0, 1, ["docs/**/*test*guide*.md", "docs/**/testing*.md"]),
    ("Arquitetura (docs/architecture)", 0, 1, ["docs/architecture/**/*.md", "docs/architecture.md"]),
    ("Decisões (ADR)", 0, 1, ["docs/decisions/*.md", "docs/adr/*.md"]),
    ("Guia de issue", 0, 1, ["docs/conventions/issue*", ".github/ISSUE_TEMPLATE/*"]),
    ("Template de PR", 0, 1, [".github/PULL_REQUEST_TEMPLATE.md", ".github/pull_request_template.md"]),
    ("CI", 0, 1, [".github/workflows/*.y*ml"]),
    ("Testes", 0, 1, ["**/tests/**/*", "**/test/**/*", "**/test_*.py", "**/*.test.*",
                      "**/testes/**/*", "**/teste_*.py", "**/teste-*.js", "**/teste-*.mjs", "**/teste-*.ts"]),
    ("Lint e hooks", 0, 1, [".pre-commit-config.yaml", "pyproject.toml", "ruff.toml", ".ruff.toml",
                            "biome.json*", ".eslintrc*", "eslint.config.*"]),
    ("Exemplo de ambiente (.env.example)", 0, 0, [".env.example", ".env.sample"]),
    (".gitignore", 1, 1, [".gitignore"]),
]
estagio = "produto" if remoto else "mvp"
print(f"# Checagem do projeto: {raiz}")
print(f"Git: {'sim' if tem_git else 'não'} | remoto: {remoto or 'não'}")
print(f"Modo sugerido: {'GitHub' if remoto else 'Local (MVP)'}")
print("\n## Trabalho na pasta")
pendentes = mudancas() if tem_git else []
sessoes = list(outras_sessoes())
if pendentes is None:
    print("- não consegui conferir mudanças sem commit; rode `git status`")
elif pendentes:
    atual = roda("git", "branch", "--show-current")
    onde = f"na branch `{atual}`" if atual else "sem branch (HEAD solto)"
    print(f"- AVISO: {len(pendentes)} arquivo(s) sem commit {onde}: {alguns(pendentes)}")
    for branch, arquivos in de_outra_branch(pendentes, atual).items():
        if re.fullmatch(r"[0-9a-f]{40,}", branch):
            branch = branch[:7]  # HEAD solto: o reflog guarda o commit inteiro
        print(f"  - pode ser de outra branch (data de quando a pasta estava em `{branch}`): {alguns(arquivos)}")
for sessao in sessoes:
    print(f"- AVISO: outra sessão do Claude Code aberta nesta pasta: {sessao}")
if pendentes == [] and not sessoes:
    print("- sem mudança pendente nem outra sessão detectada")
print(f"\n## Guias (estágio considerado: {estagio})")
faltam = []
for nome, mvp, prod, padroes in GUIAS:
    achado = acha(*padroes)
    essencial = mvp if estagio == "mvp" else prod
    if achado:
        print(f"- ok     {nome}: {achado}")
    else:
        print(f"- FALTA{'*' if essencial else ' '} {nome}")
        faltam += [nome] if essencial else []
print(f"Essenciais faltando: {len(faltam)}")

# nomes com a mesma função
FUNCOES = {
    "implementar": ["implement-issue", "implementar", "implementar-issue"],
    "processo": ["implementation-workflow"],
    "evidência": ["evidence", "evidencia"],
    "revisão de PR": ["review-pr", "revisar-pr", "ai-local-review"],
    "retrospectiva e avaliação": ["retro-implementacao", "evaluate", "cost", "avaliar"],
    "entrada do fluxo": ["start", "task"],
    "auditoria de issue": ["issue-auditor", "auditor-issue"],
    "teste de tela": ["ui-tester", "qa"],
    "UX": ["ux-designer"],
    "revisor": ["code-review", "multi-angle-reviewer", "revisor-multiangulo"],
}
LOCAIS = [("repositório", raiz / ".claude"), ("repositório", raiz / "docs"), ("máquina", HOME)]
print("\n## Parecidos com a Yuni")
algum, vistos = False, set()
for onde, base in LOCAIS:
    for tipo in ("skills", "agents", "commands"):
        pasta = base / tipo
        if not pasta.is_dir():
            continue
        for item in sorted(pasta.iterdir()):
            funcao = next((f for f, ns in FUNCOES.items() if item.stem in ns), None)
            if funcao:
                algum = True
                # skill ou comando de mesmo nome responde no lugar da revisão do Claude Code; agente não
                toma = item.stem == "code-review" and tipo != "agents" and base.name == ".claude"
                aviso = " — toma o lugar do /code-review do Claude Code" if toma else ""
                print(f"- {funcao}: `{item.stem}` ({tipo}, {onde}: {pasta}){aviso}")
# plugins sincronizados da conta (a própria Yuni fica de fora)
for pasta in sorted((HOME / "plugins/synced").glob("*/*/")):
    if pasta.name in ("yuni", "gateflow"):
        continue
    for tipo in ("skills", "agents", "commands"):
        for item in sorted((pasta / tipo).glob("*")):
            funcao = next((f for f, ns in FUNCOES.items() if item.stem in ns), None)
            linha = f"- {funcao}: `{pasta.name}:{item.stem}` ({tipo}, plugin da conta)"
            if funcao and linha not in vistos:
                vistos.add(linha)
                algum = True
                print(linha)
if not algum:
    print("- nenhum")
print(f"Escolha registrada: {escolhas.get(chave, 'nenhuma')}")
print("(plugins ligados só na sessão podem não aparecer: confira a lista de skills disponíveis)")
for tipo in ("skills", "agents"):
    pasta = raiz / ".claude" / tipo
    outras = [i.stem for i in pasta.iterdir()] if pasta.is_dir() else []
    print(f"{tipo} do repositório: {', '.join(sorted(outras)) or 'nenhum'}")

print("\n## Ambiente")
print(f"- gh: {'autenticado' if roda('gh', 'auth', 'status') is not None else 'sem autenticação ou ausente'}")
print(f"- node: {'sim' if shutil.which('node') else 'não'}")
print(f"- ux-check instalado: {'sim' if (PLUGIN / 'tools/ux-check/node_modules').is_dir() else 'não (npm install)'}")
# o do husky é o `.husky/pre-push` versionado (o `.husky/_` só tem atalhos); `--git-path` segue o core.hooksPath
# e o pre-commit não instalado só está na configuração
prepush = raiz / ".husky/pre-push"
if not prepush.is_file():
    prepush = raiz / (roda("git", "-C", str(raiz), "rev-parse", "--git-path", "hooks/pre-push") or "") if tem_git else raiz
if not prepush.is_file() or prepush.parent.name == "_":
    config = raiz / ".pre-commit-config.yaml"
    texto = re.sub(r"#.*", "", config.read_text(encoding="utf-8", errors="replace")) if config.is_file() else ""
    prepush = config if re.search(r"\bpre-push\b|stages:.*\bpush\b", texto) else None
if prepush:
    onde = prepush.relative_to(raiz) if prepush.is_relative_to(raiz) else prepush
    print(f"- pré-push do projeto: {onde.as_posix()} (parte do gate: rode as conferências dele antes da evidência)")
# só diz que existe: o texto é do dev
FERRAMENTAS = Path.home() / ".yuni/ferramentas.md"
print(f"- ferramentas da máquina: {FERRAMENTAS.as_posix() if FERRAMENTAS.is_file() else 'não registradas'}")
