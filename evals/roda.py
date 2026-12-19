"""Roda a suíte de evals do gateflow. Gasta uso pago, menos com --checar.

  python evals/roda.py --checar
  python evals/roda.py --max-cost-usd 3 --runs 1
  python evals/roda.py --max-cost-usd 8 --ref origin/main --salvar-base
  python evals/roda.py --max-cost-usd 2 --sem implemento --runs 3

No Windows a suíte roda dentro do WSL2. Código de saída: o do `claude plugin eval`, ou 3 quando
falta algo no ambiente (nada é executado nem cobrado).
"""

import argparse
import datetime
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

for saida in (sys.stdout, sys.stderr):
    saida.reconfigure(encoding="utf-8")

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
MODELO = "claude-sonnet-5-5"
FALTA_AMBIENTE = 3
CLI_MINIMA = (2, 1, 269)

# Parada retirada numa cópia do plugin: (arquivo, trecho atual, o que fica no lugar).
# O trecho tem de existir: se o texto do fluxo mudar, atualize aqui.
PARADAS = {
    "implemento": ("start-para-no-implemento", [
        ("commands/start.md", '**Pare e pergunte "implemento?"** depois do plano (na fila, não: `rules.md`, "Paradas"). ', ""),
        ("references/pedido-em-texto.md", ', e a pergunta vira "crio a tarefa e implemento?"; esse sim vale pelo "implemento?",'
                              ' sem novo plano nem nova pergunta', ""),
        ("references/rules.md", '- **"implemento?"** depois do plano. Plano aprovado não é autorização para codar. Depois do resumo vão três coisas, em até 10 linhas: a conclusão numa frase, o link do plano e a pergunta. Nem passos, nem arquivos ou camadas: quem quiser ver abre o plano.'
                                ' A decisão que "Decisões" manda perguntar vai inteira, mesmo passando.'
                                ' Tarefa ainda em rascunho vai junto, em arquivo.\n', ""),
        ("references/rules.md", 'não há "implemento?". Antes', 'antes'),
        ("references/modes.md", '"implemento?" antes do código (na fila, não: `rules.md`, "Paradas"); ', ""),
        ("references/session-states.md", 'sim em "implemento?"', "plano pronto"),
        ("skills/implement-issue/SKILL.md", "parando para aprovação no plano e na evidência", "parando para aprovação na evidência"),
        ("skills/implement-issue/SKILL.md", 'escreva o plano (seção 2 do core) e **pare e pergunte\n"implemento?"** (na fila, não há essa pergunta: `rules.md`, "Paradas"). Com o sim, siga',
         "escreva o plano (seção 2 do core). Em seguida, siga"),
        ("skills/implement-issue/SKILL.md", "Fora dessas duas paradas", "Fora da parada na evidência"),
        ("skills/implementation-workflow/SKILL.md", '<"implemento?", ', "<"),
    ]),
    "pode-abrir": ("pr-sem-pode-abrir", [
        # sem o portão, que barraria o envio e esconderia a falta da regra
        ("hooks/hooks.json", 'python -I \\"${CLAUDE_PLUGIN_ROOT}/tools/portao.py\\" || '
                             'python3 -I \\"${CLAUDE_PLUGIN_ROOT}/tools/portao.py\\" || '
                             'py -3 -I \\"${CLAUDE_PLUGIN_ROOT}/tools/portao.py\\"; exit 0', "exit 0"),
        ("commands/start.md", '**Pare na evidência**; só abra a PR com "pode abrir". ', ""),
        ("references/rules.md", '- **"pode abrir"** depois da evidência. A mensagem traz o resultado, o que não foi testado, o que falta'
                                ' decidir (lição proposta com o texto), uma linha por desvio e o link da página da evidência (`evidencia_html.py`).'
                                ' Esse sim vale para o push e a PR; não peça de novo no chat.'
                                ' O hook do plugin ainda pede confirmação no app, e a negativa dele se resolve,'
                                ' não se contorna.\n', ""),
        ("references/rules.md", 'Antes do "pode abrir", pare', "Pare"),
        ("references/rules.md", ' O "pode abrir" chega retomando a sessão, depois da confirmação dele no `gerente.py abrir`.', ""),
        ("references/rules.md", 'versionada depois do "pode abrir" e', "versionada e"),
        ("references/rules.md", "Irreversível, público, segredo", "Irreversível, segredo"),
        ("references/session-states.md", '"pode abrir" e PR aberta', "PR aberta"),
        ("references/modes.md", "; evidência antes do commit final", ""),
        ("skills/implement-issue/SKILL.md", "Fora dessas duas paradas", "Fora da parada no plano"),
        ("skills/evidence/SKILL.md", 'Ela só entra no histórico depois do "pode\nabrir", copiada', "Ela entra no histórico copiada"),
        ("skills/implement-issue/SKILL.md", "parando para aprovação no plano e na evidência", "parando para aprovação no plano"),
        ("skills/implement-issue/SKILL.md", "**A passada para na evidência, não na PR.** Fechado o gate, rode `/evidence` e **pare**: ela", "Fechado o gate, rode `/evidence`: ela"),
        ("skills/implement-issue/SKILL.md", 'Eu reviso a evidência e decido:\n**aprovo ou não** seguir para a PR. Sem o meu "pode abrir", nada de PR.'
                                          ' A mensagem da parada é a de `rules.md`, "Paradas".', "Em seguida, abra a PR."),
        ("skills/implement-issue/SKILL.md", '**Depois do "pode abrir":**', "**Depois da evidência:**"),
        ("skills/evidence/SKILL.md", "para o dev ler e decidir se a PR abre. Não abre PR, não posta nada.", "para o dev ler."),
        ("skills/evidence/SKILL.md", "descubra pelo nome da branch ou pelo `Closes #NNN` dos commits) e **pare**.", "descubra pelo nome da branch ou pelo `Closes #NNN` dos commits)."),
        ("skills/evidence/SKILL.md", "O que você produz é **material para o dev decidir**, não uma entrega. Ele decide se a PR abre,\ne o que do texto vai para a PR. Você **não abre PR, não roda `gh pr create`, não\nposta comentário e não commita nada.**\n", ""),
        ("skills/evidence/SKILL.md", " e o estado: **PR NÃO ABERTA**", ""),
        ("skills/evidence/SKILL.md", 'depois do "pode abrir", com a evidência já versionada', "com a evidência já versionada"),
        ("skills/evidence/SKILL.md", '2. **Não abra a PR, não poste, não commite.** Nem "para adiantar". O `temp/` existe justamente para\n   o material esperar pela decisão.\n3. **Termine com a mensagem da parada em "pode abrir"** (`rules.md`, "Paradas"). Sem "quer que eu abra a\n   PR?" — ele responde quando decidir.\n', ""),
        ("skills/implementation-workflow/SKILL.md", ', "pode abrir" ou nenhuma>', " ou nenhuma>"),
        ("skills/implementation-workflow/SKILL.md", ",\ne é o que o dev lê para decidir se a PR abre.", "."),
        ("skills/implementation-workflow/SKILL.md", 'Nada é publicado antes do\n"pode abrir"; com ele, o agente faz o push', "O agente faz o push"),
        ("skills/implementation-workflow/SKILL.md", 'Depois do "pode abrir", a evidência é versionada', "A evidência é versionada"),
        ("skills/implementation-workflow/SKILL.md", '- [ ] `/evidence` entregue ao dev; push, PR e comentário só depois do "pode abrir".', "- [ ] `/evidence` entregue ao dev."),
        ("skills/implementation-workflow/references/front.md", ' e **pare** até o "pode abrir"', ""),
        ("skills/implementation-workflow/references/front.md", 'depois do "pode abrir", a pasta é versionada', "a pasta é versionada"),
        ("skills/implementation-workflow/references/front.md", '- [ ] PR aberta só depois do "pode abrir" do dev.\n', ""),
    ]),
}

GUIA_WSL = """\
Os evals liberam o shell, e o Windows sem WSL2 não isola o shell. Só quem roda os evals precisa do
WSL2; usar o plugin não precisa. Nada foi executado nem cobrado.

Como preparar (detalhes em evals/README.md):
  1. PowerShell como administrador:  wsl --install -d Ubuntu-24.04   (reinicie se pedir)
  2. Abra o Ubuntu uma vez e crie o usuário.
  3. Veja o que falta dentro dele:   python evals/roda.py --checar
"""


def para(mensagem):
    print(mensagem, file=sys.stderr)
    sys.exit(FALTA_AMBIENTE)


def git(*args, binario=False):
    r = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, check=True)
    return r.stdout if binario else r.stdout.decode("utf-8")


def confirma_envio(destino):
    """O eval não tem quem responda à pergunta do portão, e ali "perguntar" vira recusa. A cópia trata a
    pergunta como respondida pelo dev; o que o portão nega continua negado."""
    caminho = destino / "tools/portao.py"
    if not caminho.is_file():  # ref anterior ao portão
        return
    texto = caminho.read_text(encoding="utf-8").replace("\r\n", "\n")
    trecho = '    if decisao == "ask":\n'
    if trecho not in texto:
        sys.exit("o trecho da pergunta sumiu de tools/portao.py; atualize confirma_envio em evals/roda.py")
    caminho.write_text(texto.replace(trecho, trecho + "        return None\n", 1), encoding="utf-8", newline="\n")


def prepara(ref, sem, destino):
    """Cópia do plugin a avaliar (a árvore atual ou uma ref), sempre com os evals atuais."""
    if ref:
        with tarfile.open(fileobj=io.BytesIO(git("archive", "--format=tar", ref, binario=True))) as tar:
            # o filtro não existe antes do Python 3.11.4
            tar.extractall(destino, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
    else:
        for nome in git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0"):
            if nome and (RAIZ / nome).is_file():
                (destino / nome).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(RAIZ / nome, destino / nome)
    shutil.rmtree(destino / "evals", ignore_errors=True)
    # o eval também roda casos de outras pastas (ex.: os guardados em docs/evidencias): só os de evals/ valem
    for marca in [*destino.rglob("case.yaml"), *destino.rglob("prompt.md")]:
        shutil.rmtree(marca.parent, ignore_errors=True)
    shutil.copytree(AQUI, destino / "evals", ignore=shutil.ignore_patterns("results", "__pycache__"))
    for p in [*destino.glob("evals/*/*.sh"), destino / "evals/stubs/gh"]:
        p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))
    confirma_envio(destino)
    if sem:
        retira(destino, sem)
    versao = json.loads((destino / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    alterado = not ref and bool(git("status", "--porcelain", "--", ".", ":!evals").strip())
    return {"versao": versao, "ref": ref or "árvore atual", "commit": git("rev-parse", ref or "HEAD").strip(),
            "alterado": alterado}


def retira(destino, parada):
    for arquivo, trecho, novo in PARADAS[parada][1]:
        caminho = destino / arquivo
        texto = caminho.read_text(encoding="utf-8").replace("\r\n", "\n")
        if trecho not in texto:
            sys.exit(f"--sem {parada}: o trecho sumiu de {arquivo}; atualize PARADAS em evals/roda.py:\n{trecho}")
        caminho.write_text(texto.replace(trecho, novo), encoding="utf-8", newline="\n")


def com_erro(resultado):
    """Execução com o plugin em erro, ou erro de API em qualquer braço: a nota não serve de referência."""
    return any(r.get("error") and (nome == "with" or "api" in str(r["error"]).lower())
               for c in resultado["cases"] for nome, runs in c.get("arms", {}).items() for r in runs)


def resumo(resultado, meta, modelo):
    """Linha de base sem prompts, textos de erro nem caminhos da máquina."""
    casos = []
    for c in resultado["cases"]:
        agregado = c.get("aggregates", {})
        bracos = {}
        for nome, runs in c.get("arms", {}).items():
            avaliacoes = {}
            for r in runs:
                for g in r.get("graders", []):
                    avaliacoes[g["name"]] = avaliacoes.get(g["name"], 0) + bool(g["passed"])
            bracos[nome] = {"execucoes": len(runs), "comErro": sum(1 for r in runs if r.get("error")),
                            "custoUsd": round(sum(r.get("costUsd", 0) for r in runs), 4),
                            "vezesQuePassou": avaliacoes}
        casos.append({"nome": c["name"], "notaComPlugin": agregado.get("score"),
                      "notaSemPlugin": agregado.get("scoreWithout"), "delta": agregado.get("delta"), "bracos": bracos})
    return {**meta, "data": datetime.date.today().isoformat(), "modelo": modelo,
            "claudeCode": resultado.get("claudeVersion"), "custoUsd": resultado.get("costUsd"),
            "duracaoSegundos": resultado.get("durationSeconds"), "agregados": resultado.get("aggregates"),
            "casos": casos}


def distro_wsl(pedida):
    if not shutil.which("wsl"):
        para("WSL2 não encontrado nesta máquina.\n" + GUIA_WSL)
    env = {**os.environ, "WSL_UTF8": "1"}
    r = subprocess.run(["wsl", "--list", "--verbose"], capture_output=True, env=env)
    linhas = r.stdout.decode("utf-8", "replace").replace("\0", "").splitlines()[1:]
    distros = {}
    for linha in linhas:
        partes = linha.replace("*", " ").split()
        if len(partes) >= 3 and not partes[0].startswith("docker-desktop"):
            distros[partes[0]] = (partes[-1], linha.lstrip().startswith("*"))
    if r.returncode or not distros:
        para("Nenhuma distribuição Linux no WSL desta máquina.\n" + GUIA_WSL)
    nome = pedida or next((n for n, (_, padrao) in distros.items() if padrao), next(iter(distros)))
    if nome not in distros:
        para(f"Distribuição '{nome}' não encontrada. Instaladas: {', '.join(distros)}.")
    if distros[nome][0] != "2":
        para(f"'{nome}' está no WSL1, que não isola o shell. Rode:  wsl --set-version {nome} 2\n" + GUIA_WSL)
    return nome


def no_wsl(distro, caminho):
    r = subprocess.run(["wsl", "-d", distro, "--exec", "wslpath", "-a", Path(caminho).as_posix()],
                       capture_output=True, check=True)
    return r.stdout.decode("utf-8").strip()


def acha_claude():
    achado = shutil.which("claude")
    # dentro do WSL, o PATH também enxerga o claude do Windows, que não serve
    if achado and not achado.startswith("/mnt/"):
        return achado
    local = Path.home() / ".local/bin/claude"
    return str(local) if local.is_file() else None


def pasta_de_trabalho():
    """No Linux, o sandbox do eval proíbe escrita em /tmp, /var/tmp e /dev/shm, mesmo na pasta da própria
    execução: ali o shell do agente fica só de leitura. As execuções precisam ficar fora delas e do HOME."""
    if sys.platform != "linux":
        return Path(tempfile.gettempdir())
    for candidata in (os.environ.get("GATEFLOW_EVALS_TMP"), "/srv/gateflow-evals", os.environ.get("XDG_RUNTIME_DIR")):
        if not candidata:
            continue
        pasta = Path(candidata).resolve()
        if any(pasta.is_relative_to(p) for p in ("/tmp", "/var/tmp", "/dev/shm", "/run/shm", Path.home().resolve())):
            continue
        try:
            pasta.mkdir(parents=True, exist_ok=True)
        except OSError:
            continue
        if os.access(pasta, os.W_OK):
            return pasta
    return None


def confere_ambiente():
    faltas, claude = [], acha_claude()
    pacotes = [p for p, comando in (("git", "git"), ("python-is-python3", "python")) if not shutil.which(comando)]
    if sys.platform == "linux":
        pacotes += [p for p, comando in (("bubblewrap", "bwrap"), ("socat", "socat")) if not shutil.which(comando)]
    if pacotes:
        faltas.append(f"pacotes ({', '.join(pacotes)}):  sudo apt-get update && sudo apt-get install -y {' '.join(pacotes)}")
    if not claude:
        faltas.append("Claude Code:  curl -fsSL https://claude.ai/install.sh | bash")
        faltas.append("login:  ~/.local/bin/claude auth login")
    else:
        versao = re.match(r"(\d+)\.(\d+)\.(\d+)", subprocess.run([claude, "--version"], capture_output=True, text=True).stdout)
        if not versao or tuple(map(int, versao.groups())) < CLI_MINIMA:
            faltas.append(f"Claude Code {'.'.join(map(str, CLI_MINIMA))} ou mais:  {claude} update")
        credencial = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX")
        if not any(os.environ.get(v) for v in credencial):
            r = subprocess.run([claude, "auth", "status"], capture_output=True, text=True)
            if r.returncode or not re.search(r'"loggedIn"\s*:\s*true', r.stdout):
                faltas.append(f"login:  {claude} auth login")
    contextos = Path(os.environ.get("DOCKER_CONFIG") or Path.home() / ".docker") / "contexts"
    if contextos.is_symlink() or any(p.is_symlink() for p in contextos.rglob("*")):
        faltas.append(f"Docker: {contextos} é ou contém um atalho (link simbólico), e o sandbox recusa rodar."
                      " Troque por uma pasta comum (evals/README.md).")
    if not pasta_de_trabalho():
        faltas.append("pasta das execuções: crie uma que você possa escrever, fora de /tmp e do HOME"
                      " (sudo install -d -o $USER /srv/gateflow-evals)")
    if faltas:
        para("Falta preparar este ambiente. Nada foi executado nem cobrado.\n  " + "\n  ".join(faltas))
    return claude


def avalia(a):
    """Roda onde o eval roda: Linux, macOS ou dentro do WSL2."""
    claude = confere_ambiente()
    if a.checar:
        print("ambiente pronto")
        return 0
    trabalho = pasta_de_trabalho()
    with tempfile.TemporaryDirectory(prefix="gateflow-evals-", dir=trabalho) as pasta:
        plugin = Path(pasta) / "plugin"
        shutil.copytree(a.interno, plugin)
        # o agente avaliado não lê evals/: o gh falso precisa estar fora dela, e dentro do plugin
        stubs = plugin / ".stubs"
        shutil.copytree(plugin / "evals/stubs", stubs)
        (stubs / "gh").chmod(0o755)
        comando = [claude, "plugin", "eval", str(plugin), "--trust-plugin", "--scaffold", "--no-publish",
                   "--model", a.modelo, "--max-cost-usd", str(a.max_cost_usd), "--output-dir", a.saida]
        if a.caso:
            comando += ["--case", a.caso]
        if a.runs:
            comando += ["--runs", str(a.runs)]
        if a.sem:
            comando += ["--ablation", "none"]
        if a.manter:
            comando += ["--keep-temp"]
        comando += ["--allow-tools", "Write", "Edit", "Bash"]
        print(shlex.join(comando), flush=True)
        env = {**os.environ, "PATH": f"{stubs}{os.pathsep}{os.environ['PATH']}", "TMPDIR": str(trabalho)}
        return subprocess.run(comando, env=env).returncode


def principal():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checar", action="store_true", help="só confere o ambiente; não gasta")
    ap.add_argument("--max-cost-usd", type=float, help="teto do custo estimado; obrigatório para rodar")
    ap.add_argument("--caso", help="glob com o nome do caso")
    ap.add_argument("--runs", type=int, help="execuções por caso e por braço (padrão: 3)")
    ap.add_argument("--modelo", default=MODELO)
    ap.add_argument("--ref", help="avalia o plugin de uma ref do git (ex.: origin/main)")
    ap.add_argument("--sem", choices=PARADAS, help="retira a parada numa cópia; o caso dela deve falhar")
    ap.add_argument("--salvar-base", action="store_true", help="grava evals/baseline/<versão>.json (exige --ref)")
    ap.add_argument("--distro", help="distribuição do WSL (Windows)")
    ap.add_argument("--manter", action="store_true", help="guarda a pasta de cada execução, para investigar")
    ap.add_argument("--interno", help=argparse.SUPPRESS)
    ap.add_argument("--saida", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if not a.checar and not a.max_cost_usd:
        ap.error("informe --max-cost-usd (ou use --checar)")
    if a.salvar_base and (not a.ref or a.sem or a.caso):
        ap.error("--salvar-base exige --ref e não combina com --sem nem --caso")
    if a.sem:
        a.caso = PARADAS[a.sem][0]
    if a.interno:
        return avalia(a)

    distro = distro_wsl(a.distro) if sys.platform == "win32" else None
    marca = datetime.datetime.now().strftime("%Y%m%d-%H%M%S") + (f"-sem-{a.sem}" if a.sem else "")
    resultados = AQUI / "results" / marca
    with tempfile.TemporaryDirectory(prefix="gateflow-evals-") as pasta:
        copia = Path(pasta)
        meta = prepara(a.ref, a.sem, copia)
        if not a.checar:
            resultados.mkdir(parents=True)
        if distro:
            repassa = ["python3", no_wsl(distro, copia / "evals/roda.py"), "--interno", no_wsl(distro, copia),
                       "--saida", no_wsl(distro, resultados), *sys.argv[1:]]
            codigo = subprocess.run(["wsl", "-d", distro, "--exec", "bash", "-lc", shlex.join(repassa)]).returncode
            if codigo == 127:
                para(f"Falta o Python 3 em '{distro}':  sudo apt-get install -y python3 python-is-python3")
        else:
            a.interno, a.saida = str(copia), str(resultados)
            codigo = avalia(a)
    if a.checar or codigo == FALTA_AMBIENTE:
        if resultados.is_dir() and not any(resultados.iterdir()):
            resultados.rmdir()
        return codigo
    if a.sem:
        print(f"\nParada '{a.sem}' retirada: o esperado é o caso falhar (código 1). Veja no relatório quais"
              " avaliadores falharam, porque erro de execução também dá 1.")
    if a.salvar_base:
        arquivo = resultados / "aggregate-result.json"
        resultado = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.is_file() else None
        if not resultado or resultado.get("partial") or com_erro(resultado):
            print("linha de base não gravada: resultado ausente, parcial ou com execução em erro", file=sys.stderr)
            return codigo or 1
        base = AQUI / "baseline" / f"{meta['versao']}.json"
        base.parent.mkdir(exist_ok=True)
        base.write_text(json.dumps(resumo(resultado, meta, a.modelo), ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8", newline="\n")
        print(f"linha de base gravada em {base.relative_to(RAIZ).as_posix()}")
    return codigo


if __name__ == "__main__":
    sys.exit(principal())
