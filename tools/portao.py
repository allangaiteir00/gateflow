"""Hook PreToolUse: confere o push e a abertura de PR de uma tarefa com o checks.py.

  python portao.py        (a entrada do hook, em JSON, vem pela stdin)
Só age quando há plano em andamento (temp/plano-*.md) para a branch enviada; fora disso não imprime
nada. Exceção: `gh pr create` com o `--head` em variável, havendo tarefa em andamento, pede a
confirmação. Com bloqueio, nega; sem bloqueio, pede a confirmação do dev. A decisão vai no JSON e o
código de saída é sempre 0. GATEFLOW_PORTOES=0 desliga. Trava contra descuido, não contra quem quer
passar: alias, script e `bash -c` não são lidos.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))  # o -I tira a pasta do script do caminho de importação

from retomada import branch_do, em_andamento, git  # noqa: E402

PRAZO = 90  # segundos para todas as conferências, abaixo do timeout do hooks.json
# o que pode vir antes do programa num comando
ANTES = {"if", "then", "else", "elif", "do", "while", "until", "!", "time", "exec", "command", "nohup", "env", "sudo"}
MUDA_PASTA = {"cd", "chdir", "pushd", "set-location", "push-location", "sl"}
VOLTA_PASTA = {"popd", "pop-location"}
GIT_COM_VALOR = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
PUSH_COM_VALOR = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}
# as opções do `gh pr create` que pedem valor
PR_COM_VALOR = {"-a", "--assignee", "-B", "--base", "-b", "--body", "-F", "--body-file", "-H", "--head", "-l",
                "--label", "-m", "--milestone", "-p", "--project", "--recover", "-r", "--reviewer", "-T",
                "--template", "-t", "--title", "-R", "--repo"}


def sem_blocos(texto, ps):
    """Tira o corpo de heredoc (Bash) e de here-string (PowerShell): é texto, não comando."""
    if ps:
        return re.sub(r"@(['\"])[ \t]*\r?\n(?:.*?\r?\n)??\1@", "''", texto, flags=re.S)
    linhas, resto = [], texto.split("\n")
    while resto:
        linha = resto.pop(0)
        linhas.append(linha)
        for fim in re.findall(r"(?<!<)<<(?!<)-?[ \t]*['\"\\]?([A-Za-z_][\w.-]*)", linha):
            # sem a linha de fechamento não é heredoc (`1<<n`, `<<` entre aspas): nada é descartado
            # dentro de `$(`, o Bash também fecha com `FIM)`, e o que vem depois de FIM é comando
            com_parentese = fim + ")" if "$(" in linha else None
            ate = next((i for i, outra in enumerate(resto) if outra.strip() == fim
                        or (com_parentese and outra.lstrip().startswith(com_parentese))), None)
            if ate is not None:
                sobra = resto[ate].strip().removeprefix(fim)
                resto[:ate + 1] = [sobra] if sobra else []
    return "\n".join(linhas)


def comandos(texto, ps):
    """Os comandos simples de uma linha de shell, cada um como lista de palavras já sem aspas.

    No Bash, `["("]` e `[")"]` marcam o começo e o fim de um subshell.
    """
    return le(sem_blocos(texto.replace("\r\n", "\n"), ps), 0, ps)[0]


def le(texto, i, ps, dentro=False):
    """(comandos, onde parou) a partir de `i`; com `dentro`, para no `)` que fecha um `$(`."""
    escape = "`" if ps else "\\"
    todos, palavras, palavra = [], [], None
    descarta = False  # a próxima palavra é o destino de um redirecionamento
    abertos = 0  # parênteses abertos neste trecho
    fim = len(texto)

    def fecha_palavra():
        nonlocal palavra, descarta
        if palavra is not None:
            if not descarta:
                palavras.append(palavra)
            palavra, descarta = None, False

    def fecha_comando():
        nonlocal palavras, descarta
        fecha_palavra()
        if palavras:
            todos.append(palavras)
        palavras, descarta = [], False

    while i < fim:
        c = texto[i]
        ansi = not ps and texto.startswith("$'", i)  # em $'…' a barra escapa, até a própria aspa
        if ansi:
            i += 1
            c = "'"
        if c in "'\"":
            palavra = palavra or ""
            i += 1
            while i < fim:
                d = texto[i]
                if d == c:
                    if ps and texto[i + 1:i + 2] == c:  # aspas dobradas
                        palavra += c
                        i += 2
                        continue
                    break
                if c == '"' and texto.startswith("$(", i):  # o que está no $( ) roda mesmo entre aspas
                    internos, j = le(texto, i + 2, ps, dentro=True)
                    if j < fim:  # sem achar o `)` a leitura se perdeu: o trecho segue como texto
                        todos += internos if ps else [["("], *internos, [")"]]
                        palavra += texto[i:j + 1]
                        i = j + 1
                        continue
                aspas = c == '"' and d == escape and (ps or texto[i + 1:i + 2] in ('"', "\\", "$", "`", "\n"))
                if aspas or (ansi and d == "\\"):
                    i += 1
                    d = texto[i:i + 1]
                    if d == "\n":
                        i += 1
                        continue
                palavra += d
                i += 1
        elif c == escape:
            i += 1
            if texto[i:i + 1] != "\n":  # no fim da linha, é continuação
                palavra = (palavra or "") + texto[i:i + 1]
        elif c in " \t\r":
            fecha_palavra()
        elif c == "#" and palavra is None:
            while i + 1 < fim and texto[i + 1] != "\n":
                i += 1
        elif ps and texto.startswith("<#", i):
            fecha_palavra()
            i = texto.find("#>", i + 2) + 1 or fim
        elif c in "<>":
            if palavra is not None and (palavra.isdigit() or palavra == "*"):
                palavra = None
            fecha_palavra()
            while texto[i + 1:i + 2] in ("<", ">"):
                i += 1
            duplica = re.match(r"&[\d-]", texto[i + 1:i + 3])
            if duplica:
                i += 2
            else:
                descarta = True
        elif c in ";\n|&()":
            if c == ")" and dentro and not abertos:
                break
            abertos += (c == "(") - (c == ")")
            fecha_comando()
            if c in "()" and not ps:
                todos.append([c])
        elif ps and c == "{" and (palavra or "").endswith("$"):  # ${nome}
            fecha = texto.find("}", i)
            fecha = fim - 1 if fecha < 0 else fecha
            palavra += texto[i:fecha + 1]
            i = fecha
        elif c in "{}" and (ps or (palavra is None and texto[i + 1:i + 2] in ("", " ", "\t", "\r", "\n", ";"))):
            fecha_comando()
        else:
            palavra = (palavra or "") + c
        i += 1
    fecha_comando()
    return todos, i


def programa(palavras):
    """(nome do programa, argumentos), sem atribuições, palavras do shell e `timeout N` na frente."""
    resto = list(palavras)
    while resto:
        primeira = re.sub(r"^\$[\w:]+=", "", resto[0])  # PowerShell: $saida=git push
        if primeira and primeira != resto[0]:
            resto[0] = primeira
        elif not primeira:
            resto.pop(0)
        elif primeira.casefold() in ANTES or re.match(r"[A-Za-z_]\w*\+?=", primeira):
            resto.pop(0)
        elif primeira.startswith("$") and resto[1:2] == ["="]:
            del resto[:2]
        elif primeira == "timeout":
            resto.pop(0)
            while resto and (resto[0].startswith("-") or re.fullmatch(r"[\d.]+[smhd]?", resto[0])):
                resto.pop(0)
        else:
            nome = re.split(r"[/\\]", primeira)[-1].casefold()
            return re.sub(r"\.(exe|cmd|bat)$", "", nome), resto[1:]
    return "", []


def caminho(pasta, texto):
    """Caminho escrito no comando, a partir de `pasta`; no Windows aceita o `/c/...` e o `/tmp` do Git Bash."""
    if os.name == "nt":
        texto = re.sub(r"^/([a-zA-Z])(?=/|$)", r"\1:", texto)
        if re.match(r"/tmp(/|$)", texto) and not Path(texto).exists():
            texto = tempfile.gettempdir() + texto[4:]
    return pasta / Path(texto).expanduser()


def opcoes(args, com_valor):
    """Separa as opções (nome → valor) dos argumentos soltos."""
    marcas, soltos = {}, []
    resto = iter(args)
    for a in resto:
        if a == "--":
            soltos += resto
        elif a.startswith("--"):
            nome, igual, valor = a.partition("=")
            marcas[nome] = valor if igual else next(resto, "") if nome in com_valor else ""
        elif a.startswith("-") and len(a) > 1:
            for j in range(1, len(a)):  # curtas agrupadas: a primeira que pede valor leva o resto
                nome = "-" + a[j]
                if nome in com_valor:
                    marcas[nome] = a[j + 1:].removeprefix("=") or next(resto, "")
                    break
                marcas[nome] = ""
        else:
            soltos.append(a)
    return marcas, soltos


def le_push(pasta, args):
    """O que um `git push` envia: ramos (None é a branch atual, "*" são todas); nada quando não envia."""
    marcas, soltos = opcoes(args, PUSH_COM_VALOR)
    if marcas.keys() & {"--dry-run", "-n", "--delete", "-d", "--help", "-h"}:
        return None
    if marcas.keys() & {"--all", "--branches", "--mirror"}:
        return ["*"]
    refs = soltos if "--repo" in marcas else soltos[1:]
    if not refs:
        return None if "--tags" in marcas else [None]
    ramos = []
    anterior = ""
    for ref in refs:
        eh_tag, anterior = anterior == "tag", ref
        if eh_tag or ref == "tag":
            continue
        origem, dois_pontos, destino = ref.lstrip("+").partition(":")
        if dois_pontos and not origem:
            if not destino:  # só `:` envia todas as branches que existem dos dois lados
                return ["*"]
            continue  # apaga a branch remota
        for nome in filter(None, (origem, destino)):
            if nome in ("HEAD", "@") or nome.startswith("$"):
                ramos.append(None)
            elif not nome.startswith("refs/tags/"):
                ramos.append(nome.removeprefix("refs/heads/"))
    return ramos or None


def acoes(comando, ps, pasta):
    """Os `git push` e `gh pr create` do comando, cada um com a pasta onde roda."""
    achadas = []
    anterior = pasta  # o destino do `cd -`
    pilha, subshells = [], []  # do pushd; do `( )`
    for palavras in comandos(comando, ps):
        if palavras == ["("]:
            subshells.append((pasta, anterior, list(pilha)))
            continue
        if palavras == [")"]:
            if subshells:  # o `)` de um `case` não tem par
                pasta, anterior, pilha = subshells.pop()
            continue
        nome, args = programa(palavras)
        if nome in MUDA_PASTA:
            alvo = next((a for a in args if a == "-" or not a.startswith("-")), "~")
            nova = anterior if alvo == "-" else caminho(pasta, alvo)
            if nova.is_dir():
                if nome in ("pushd", "push-location"):
                    pilha.append(pasta)
                anterior, pasta = pasta, nova
        elif nome in VOLTA_PASTA:
            if pilha:
                anterior, pasta = pasta, pilha.pop()
        elif nome == "git":
            onde, i = pasta, 0
            while i < len(args) and args[i].startswith("-"):
                if args[i] == "-C" and args[i + 1:]:
                    onde = caminho(onde, args[i + 1])
                i += 2 if args[i] in GIT_COM_VALOR else 1
            if args[i:i + 1] == ["push"]:
                ramos = le_push(onde, args[i + 1:])
                if ramos:
                    achadas.append({"tipo": "git push", "pasta": onde if onde.is_dir() else pasta, "ramos": ramos})
        elif nome == "gh":
            marcas, soltos = opcoes(args, PR_COM_VALOR)
            if soltos[:2] not in (["pr", "create"], ["pr", "new"]) or marcas.keys() & {"--help", "--dry-run"}:
                continue
            cabeca = marcas.get("--head", marcas.get("-H", ""))
            ramo = cabeca.rpartition(":")[2]
            if "$" in cabeca and ("$" in ramo or ramo.endswith((")", "}"))):
                ramo = "$"  # a branch está em variável (o `:` pode ser de dentro dela): não dá para ler
            achadas.append({"tipo": "gh pr create", "pasta": pasta, "ramos": [ramo or None],
                            "base": marcas.get("--base", marcas.get("-B")),
                            "corpo": marcas.get("--body-file", marcas.get("-F"))})
    return achadas


def worktree_da(pasta, ramo):
    """O worktree em que a branch está em uso, ou None."""
    atual = None
    for linha in git(pasta, "worktree", "list", "--porcelain").splitlines():
        if linha.startswith("worktree "):
            atual = Path(linha.removeprefix("worktree "))
        elif linha == f"branch refs/heads/{ramo}" and atual and atual.is_dir():
            return atual
    return None


def confere(acao, tarefa, ramo, plano, limite):
    """("deny" ou "ask", texto) de uma ação sobre a branch de uma tarefa."""
    # a evidência fica onde a branch está em uso ou ao lado do plano (correção feita num worktree novo)
    pastas = [p for p in (worktree_da(acao["pasta"], ramo), plano["arquivo"].parent.parent) if p]
    raiz = next((p for p in pastas if (p / "temp/evidencia" / f"evidencia-{tarefa}" / "RESUMO.md").is_file()),
                pastas[0])
    pedido = [sys.executable, "-I", str(AQUI / "checks.py"), "pr", "--issue", tarefa, "--head", ramo]
    if acao["tipo"] == "git push":
        pedido.append("--base-opcional")
    bloqueios, notas = [], []
    base = acao.get("base") or ""
    if "$" in base:
        notas.append("- aviso: não li o --base (está em variável); conferi contra a base padrão")
    elif base:
        pedido += ["--base", base]
    if acao["tipo"] == "gh pr create":
        escrito = acao["corpo"] or ""
        arquivo = caminho(acao["pasta"], escrito) if escrito and "$" not in escrito and escrito != "-" else None
        if arquivo and arquivo.is_file():
            pedido += ["--body-file", str(arquivo.resolve())]
        else:
            bloqueios.append("use --body-file com o caminho literal de um arquivo já escrito (num comando "
                             "anterior); sem ele não dá para conferir o corpo da PR")
    r = subprocess.run(pedido, cwd=raiz, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=max(1, limite - time.monotonic()))
    linhas = r.stdout.splitlines()
    bloqueios += [linha.removeprefix("BLOQUEIO: ") for linha in linhas if linha.startswith("BLOQUEIO: ")]
    titulo = f"{acao['tipo']} da tarefa {tarefa} (branch {ramo})"
    if bloqueios:
        return "deny", "\n".join([f"{titulo} barrado:", *(f"- {b}" for b in bloqueios), *notas])
    if r.returncode:
        raise RuntimeError(f"checks.py saiu com {r.returncode}")
    avisos = [*notas, *(f"- {linha}" for linha in linhas if linha.startswith("aviso: "))]
    return "ask", "\n".join([f"{titulo}: sem bloqueios. Confirme se você já liberou o envio.", *avisos])


def decide(entrada):
    """A resposta do hook, ou None quando o comando não é de uma tarefa em andamento."""
    ferramenta, comando = entrada["tool_name"], entrada["tool_input"]["command"]
    if ferramenta not in ("Bash", "PowerShell") or not re.search(r"\b(push|pr)\b", comando):
        return None
    limite = time.monotonic() + PRAZO
    pasta = Path(entrada.get("cwd") or os.getcwd())
    respostas = {}
    for acao in acoes(comando, ferramenta == "PowerShell", pasta):
        planos = em_andamento(acao["pasta"])
        if not planos:
            continue
        if acao["tipo"] == "gh pr create" and acao["ramos"] == ["$"]:
            if not all(re.fullmatch(r"plano-T\d+", p["arquivo"].stem) for p in planos):
                respostas.setdefault("ask", []).append(
                    "gh pr create: não li a branch do --head (está em variável), então não conferi a tarefa. "
                    "Confirme só se você conferiu à mão, ou escreva a branch por extenso.")
            continue
        atual = git(acao["pasta"], "branch", "--show-current").strip()
        ramos = [branch_do(p) for p in planos] if "*" in acao["ramos"] else [r or atual for r in acao["ramos"]]
        for ramo in dict.fromkeys(filter(None, ramos)):
            plano = next((p for p in planos if branch_do(p) == ramo), None)
            tarefa = plano["arquivo"].stem.removeprefix("plano-") if plano else ""
            if not plano or re.fullmatch(r"T\d+", tarefa):  # tarefa do modo Local não tem PR
                continue
            try:
                decisao, texto = confere(acao, tarefa, ramo, plano, limite)
            except Exception as e:
                decisao, texto = "ask", (f"{acao['tipo']} da tarefa {tarefa}: não consegui conferir "
                                         f"({type(e).__name__}). Confirme só se você conferiu à mão.")
            respostas.setdefault(decisao, []).append(texto)
    if not respostas:
        return None
    decisao = "deny" if "deny" in respostas else "ask"
    texto = "gateflow: " + "\n".join(respostas[decisao])
    if decisao == "deny":
        texto += "\nResolva o que falta. Não contorne nem desligue o portão: pular é decisão do dev."
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decisao,
                                   "permissionDecisionReason": texto}}


def principal():
    if os.environ.get("GATEFLOW_PORTOES", "").strip() == "0":
        return
    resposta = decide(json.loads(sys.stdin.buffer.read().decode("utf-8-sig", "replace")))
    if resposta:
        # ensure_ascii (o padrão): a saída não depende da página de código do Windows
        print(json.dumps(resposta))


if __name__ == "__main__":
    try:
        principal()
    except Exception:
        pass
