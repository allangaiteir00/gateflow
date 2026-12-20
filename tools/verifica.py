"""Confere o próprio plugin: sintaxe, manifestos, frontmatter, caminhos citados e versão.

  python tools/verifica.py [--base origin/main]
  python tools/verifica.py --nota
Com --base, exige versão maior quando o conteúdo do plugin mudou, com a seção dela no CHANGELOG.md.
--nota só imprime a seção da versão atual (a nota do release). Código de saída 1 quando há erro.
"""

import argparse
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[1]
MANIFESTO = ".claude-plugin/plugin.json"
REGISTRO = "CHANGELOG.md"
CONTEUDO = (".claude-plugin", "agents", "commands", "hooks", "references", "skills", "tools")
# acima de ~1.024 caracteres o Claude Code descarta o agente sem aviso
LIMITE_DESCRICAO = 550
# recomendação da Anthropic para skill (comando conta como skill): corpo abaixo disso
LIMITE_LINHAS = 500
# pastas citadas que só existem depois de rodar
GERADOS = ("tools/ux-check/screenshots",)
erros = []


def git(*args):
    r = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else None


def le_json(texto, onde):
    try:
        return json.loads(texto)
    except ValueError as e:
        erros.append(f"{onde}: JSON inválido ({e})")
        return {}


def numero(versao):
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", str(versao))
    return tuple(map(int, m.groups())) if m else None


def nota(versao):
    """Texto da seção `## X.Y.Z` do registro, sem o título; vazio quando não há."""
    arquivo = RAIZ / REGISTRO
    texto = arquivo.read_text(encoding="utf-8") if arquivo.exists() else ""
    m = re.search(rf"^## {re.escape(str(versao))}(?!\S)[^\n]*(.*?)(?=^## |\Z)", texto, re.M | re.S)
    return m[1].strip() if m else ""


ap = argparse.ArgumentParser()
ap.add_argument("--base")
ap.add_argument("--nota", action="store_true")
a = ap.parse_args()

if a.nota:
    atual = json.loads((RAIZ / MANIFESTO).read_text(encoding="utf-8")).get("version")
    if not nota(atual):
        sys.exit(f"ERRO: {REGISTRO} sem a seção da versão {atual}")
    print(nota(atual))
    sys.exit()

for p in sorted(RAIZ.glob("tools/**/*.py")):
    try:
        ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
    except SyntaxError as e:
        erros.append(f"{p.relative_to(RAIZ).as_posix()}:{e.lineno}: {e.msg}")

plugin = le_json((RAIZ / MANIFESTO).read_text(encoding="utf-8"), MANIFESTO)
mercado = le_json((RAIZ / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"), "marketplace.json")
versao = numero(plugin.get("version"))
if not versao:
    erros.append(f"{MANIFESTO}: version precisa ser X.Y.Z")
entrada = next((p for p in mercado.get("plugins", []) if p.get("name") == plugin.get("name")), None)
if not (mercado.get("name") and mercado.get("owner", {}).get("name")):
    erros.append("marketplace.json: faltam name ou owner.name")
if not entrada or entrada.get("source") != "./":
    erros.append('marketplace.json: falta a entrada do plugin com source "./"')
elif "version" in entrada:
    erros.append("marketplace.json: a versão fica só no plugin.json")

componentes = [*RAIZ.glob("agents/*.md"), *RAIZ.glob("commands/*.md"), *RAIZ.glob("skills/*/SKILL.md")]
for p in sorted(componentes):
    nome = p.relative_to(RAIZ).as_posix()
    m = re.match(r"---\n(.*?)\n---\n", p.read_text(encoding="utf-8"), re.S)
    campos = dict(re.findall(r"^([\w-]+):[ \t]*(.*)$", m[1], re.M)) if m else {}
    linhas = len(p.read_text(encoding="utf-8")[m.end() if m else 0:].splitlines())
    descricao = campos.get("description", "").strip("\"' ")
    if not descricao:
        erros.append(f"{nome}: sem description no frontmatter")
    if not nome.startswith("commands/") and not campos.get("name"):
        erros.append(f"{nome}: sem name no frontmatter")
    if nome.startswith("agents/") and len(descricao) > LIMITE_DESCRICAO:
        erros.append(f"{nome}: description com {len(descricao)} caracteres (limite {LIMITE_DESCRICAO})")
    if not nome.startswith("agents/") and linhas >= LIMITE_LINHAS:
        erros.append(f"{nome}: corpo com {linhas} linhas (limite: menos de {LIMITE_LINHAS}); leve o que é sob demanda para um arquivo de apoio")

for p in sorted(RAIZ.glob("hooks/*.json")):
    le_json(p.read_text(encoding="utf-8"), p.relative_to(RAIZ).as_posix())

for p in [*sorted(RAIZ.rglob("*.md")), *sorted(RAIZ.glob("hooks/*.json"))]:
    if "node_modules" in p.parts or "temp" in p.parts or "evidencias" in p.parts:  # evidência é histórico
        continue
    for citado in re.findall(r"(?:\$\{CLAUDE_PLUGIN_ROOT\}|<plugin>|<RAIZ>)/([\w./-]*\w)", p.read_text(encoding="utf-8")):
        if not citado.startswith(GERADOS) and not (RAIZ / citado).exists():
            erros.append(f"{p.relative_to(RAIZ).as_posix()}: cita {citado}, que não existe")

if a.base:
    antes = git("show", f"{a.base}:{MANIFESTO}")
    mudou = git("diff", "--name-only", a.base, "--", *CONTEUDO)
    if antes is None or mudou is None:
        erros.append(f"não consegui comparar com {a.base}")
    elif mudou.strip():
        anterior = numero(le_json(antes, f"{a.base}:{MANIFESTO}").get("version"))
        if versao and anterior and versao <= anterior:
            erros.append(f"o plugin mudou e a versão não subiu ({a.base} está em {'.'.join(map(str, anterior))})")
        elif versao and anterior and not nota(plugin["version"]):
            erros.append(f"{REGISTRO}: falta a seção da versão {plugin['version']}")

for e in dict.fromkeys(erros):
    print(f"ERRO: {e}")
if not erros:
    print(f"ok: {plugin.get('name')} {plugin.get('version')}, {len(componentes)} componentes")
sys.exit(1 if erros else 0)
