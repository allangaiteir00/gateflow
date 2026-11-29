"""Checa o projeto da pasta atual: modo, guias, skills parecidas e ambiente. Só lê."""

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


def roda(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


raiz = Path(roda("git", "rev-parse", "--show-toplevel") or Path.cwd())
ESCOLHAS = Path.home() / ".gateflow/choices.json"
try:
    escolhas = json.loads(ESCOLHAS.read_text(encoding="utf-8"))
except (OSError, ValueError):
    escolhas = {}
chave = raiz.resolve().as_posix().lower()
if "--escolha" in sys.argv:
    valor = sys.argv[sys.argv.index("--escolha") + 1 :][:1]
    if not valor or valor[0] not in ("gateflow", "projeto", "maquina"):
        sys.exit("use: --escolha gateflow | projeto | maquina")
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
    "revisão de PR": ["review-pr", "revisar-pr", "ai-local-review", "code-review"],
    "retrospectiva e avaliação": ["retro-implementacao", "evaluate", "avaliar"],
    "entrada do fluxo": ["start"],
    "auditoria de issue": ["issue-auditor", "auditor-issue"],
    "teste de tela": ["ui-tester", "qa"],
    "UX": ["ux-designer"],
    "revisor": ["multi-angle-reviewer", "revisor-multiangulo"],
}
LOCAIS = [("repositório", raiz / ".claude"), ("repositório", raiz / "docs"), ("máquina", HOME)]
print("\n## Parecidos com o gateflow")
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
                print(f"- {funcao}: `{item.stem}` ({tipo}, {onde}: {pasta})")
# plugins sincronizados da conta (o próprio gateflow fica de fora)
for pasta in sorted((HOME / "plugins/synced").glob("*/*/")):
    if pasta.name == "gateflow":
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
