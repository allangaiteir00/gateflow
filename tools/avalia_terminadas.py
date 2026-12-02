"""Avalia a tarefa que terminou sem avaliação. Quem chama é o hook de início de sessão (retomada.py), que o solta
e não espera; sem modelo.

  python -I avalia_terminadas.py <pasta do projeto>
Tarefa é o plano fora do git (temp/plano-*.md de cada worktree) com `Branch` e mexido nos últimos 30 dias; mais
velho, a transcrição pode já ter sido apagada. Terminada é a que tem o Estado concluído, a que a fila guardou ao
limpar o worktree entregue (temp/fila/<n>/temp/ da pasta principal) ou a de PR aberta (🟣 🟡 🟠 🟢) cuja branch já
está na base que o repositório conhece, sem `git fetch`. Já avaliada é a que tem linha de branch no
~/.gateflow/evaluations.jsonl com a branch e a pasta principal do projeto na chave.
Roda `evaluate.py --salva` por tarefa, uma por vez, com prazo. A linha gravada leva os `sinais`. Com o registro
ligado (~/.gateflow/registro.json, só de quem mantém o plugin), roda o registro.py desse recorte, com as proteções
dele e sem classificar: o sinal novo com regra fica pendente lá. Sem o arquivo, nada sai da máquina. Sem linha gravada a tarefa não fica avaliada: a tentativa é contada em ~/.gateflow/avaliacao-no-inicio.json
e, no limite, ela deixa de ser tentada. Uma trava deixa um só destes rodando, porque o `--salva` regrava o arquivo
inteiro. Não imprime nada, e o código de saída é sempre 0.
"""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))  # o -I tira a pasta do script do caminho de importação

import retomada  # noqa: E402
from retomada import VALIDADE, branch_do, concluido, le, raizes, vivo  # noqa: E402

# tarefas por início de sessão, vezes que uma é tentada e segundos de cada avaliação
MAXIMO = 2
TENTATIVAS = 3
PRAZO = 300
# passa do que uma rodada inteira leva: trava mais velha é de processo que morreu e teve o número reaproveitado
TRAVA_VELHA = 15 * 60
BASES = ("develop", "main", "master")
COM_PR = "🟣🟡🟠🟢"
# o nome vai para a linha de comando do evaluate.py e para a chave do registro, que separa por `|` e `,`
BRANCH = re.compile(r"[\w.][\w./+@-]*")


def git(pasta, *args):
    """O git que passa do prazo vale como sem resposta: a tarefa daquela pasta fica para o próximo início."""
    try:
        return retomada.git(pasta, *args)
    except (OSError, subprocess.SubprocessError):
        return ""


def projeto(principal):
    """A pasta como o evaluate.py a escreve na chave do registro (`pasta`, lá)."""
    c = re.sub(r"/\.claude/worktrees/.*$", "", str(principal).replace("\\", "/")).rstrip("/")
    return c.casefold() if re.match(r"[A-Za-z]:", c) else c


def avaliadas(registro):
    """{(branch, projeto): avaliado_em} das linhas de branch; a ilegível não conta."""
    feitas = {}
    try:
        linhas = registro.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return feitas
    for linha in linhas:
        try:
            r = json.loads(linha)
            if r["tipo"] == "branch":
                partes = r["chave"].split("|")
                feitas.update({(partes[0], p): r.get("avaliado_em") for p in partes[3].split(",")})
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):
            pass
    return feitas


def na_base(raiz, branch):
    """A ponta da branch, local e do remoto, já está na base: a primeira que existir, a do remoto antes."""
    def existe(ref):
        return bool(git(raiz, "rev-parse", "--verify", "-q", ref))

    refs = [f"refs/{onde}/{b}" for onde in ("remotes/origin", "heads") for b in BASES]
    base = next((r for r in refs if existe(r)), None)
    pontas = [r for r in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}") if existe(r)]
    return bool(base and pontas) and all(git(raiz, "rev-list", "--count", f"{base}..{p}").strip() == "0"
                                         for p in pontas)


def terminadas(pasta):
    """A pasta principal e as branches das tarefas terminadas, da mexida por último à mais antiga."""
    todas = raizes(pasta)
    if not todas:
        return None, []
    listadas = [x.removeprefix("worktree ") for x in git(pasta, "worktree", "list", "--porcelain").splitlines()
                if x.startswith("worktree ")]
    # em submódulo, o git lista a pasta do git no lugar da árvore
    principal = next((Path(x) for x in listadas if "/.git/" not in x), todas[0])
    achados = [(raiz, a, False) for raiz in todas for a in raiz.glob("temp/plano-*.md")]
    achados += [(principal, a, True) for a in principal.glob("temp/fila/*/temp/plano-*.md")]
    soltos, tarefas = {}, {}
    for raiz, arquivo, entregue in achados:
        try:
            campos = le(arquivo)[1]
            quando = arquivo.stat().st_mtime
        except OSError:
            continue
        branch, estado = branch_do({"campos": campos}), campos.get("Estado", "")
        if not estado or branch in BASES or not BRANCH.fullmatch(branch) or time.time() - quando > VALIDADE:
            continue
        if raiz not in soltos:
            # só vale arquivo que o git não versiona: um plano commitado viria de quem escreveu o repositório
            soltos[raiz] = {(raiz / c).resolve() for c in git(raiz, "ls-files", "-z", "--others", "--", "temp").split("\0")
                            if c}
        if arquivo.resolve() not in soltos[raiz]:
            continue
        if entregue or concluido(estado) or (estado[0] in COM_PR and na_base(raiz, branch)):
            tarefas[branch] = max(quando, tarefas.get(branch, 0))
    return principal, sorted(tarefas, key=tarefas.get, reverse=True)


def trava(arquivo):
    """Cria a trava; False se outro processo, ainda vivo, a tem."""
    for _ in range(2):
        try:
            with arquivo.open("x", encoding="utf-8") as f:
                f.write(str(os.getpid()))
            return True
        except FileExistsError:
            try:
                idade = time.time() - arquivo.stat().st_mtime
                dono = int(arquivo.read_text(encoding="utf-8").strip() or 0)
            except (OSError, ValueError):
                return False
            # recém-criada e ainda sem o número: é de quem acabou de pegar
            if idade < 10 or (dono and vivo(dono) and idade < TRAVA_VELHA):
                return False
            try:
                arquivo.unlink(missing_ok=True)
            except OSError:
                return False
    return False


def le_tentativas(arquivo):
    try:
        lidas = json.loads(arquivo.read_text(encoding="utf-8"))
        return {k: v for k, v in lidas.items() if isinstance(v.get("tentativas"), int)
                and time.time() - v.get("quando", 0) < 3 * VALIDADE}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def grava(arquivo, dados):
    temporario = arquivo.with_name(f"{arquivo.name}.{os.getpid()}.tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    os.replace(temporario, arquivo)


def principal():
    casa = Path.home() / ".gateflow"
    onde, branches = terminadas(sys.argv[1] if len(sys.argv) > 1 else os.getcwd())
    if not branches:
        return
    casa.mkdir(parents=True, exist_ok=True)
    da_trava = casa / "avaliacao-no-inicio.lock"
    if not trava(da_trava):
        return
    try:
        nome = projeto(onde)
        feitas = avaliadas(casa / "evaluations.jsonl")
        contagem = casa / "avaliacao-no-inicio.json"
        tentativas = le_tentativas(contagem)
        fila = [b for b in branches if (b, nome) not in feitas
                and tentativas.get(f"{b}|{nome}", {}).get("tentativas", 0) < TENTATIVAS]
        for branch in fila[:MAXIMO]:
            chave = f"{branch}|{nome}"
            # conta antes de rodar: a que derruba o processo também gasta a tentativa
            tentativas[chave] = {"tentativas": tentativas.get(chave, {}).get("tentativas", 0) + 1,
                                 "quando": int(time.time())}
            grava(contagem, tentativas)
            try:
                # fora da pasta do projeto, para não a segurar; -E e -s: nada do ambiente entra na importação
                subprocess.run([sys.executable, "-E", "-s", str(AQUI / "evaluate.py"), f"--branch={branch}",
                                f"--projeto={onde.as_posix()}", "--salva"], cwd=AQUI, timeout=PRAZO,
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                quando = avaliadas(casa / "evaluations.jsonl").get((branch, nome))
                if isinstance(quando, str) and (casa / "registro.json").is_file():
                    subprocess.run([sys.executable, "-E", "-s", str(AQUI / "registro.py"), "--recorte", quando],
                                   cwd=AQUI, timeout=PRAZO, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError):
                pass
    finally:
        da_trava.unlink(missing_ok=True)


if __name__ == "__main__":
    try:
        principal()
    except Exception:
        pass
