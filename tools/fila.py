"""Fila de tarefas: diz, sem gastar tokens de modelo, quais tarefas de um escopo podem começar.

  python fila.py                              estado do escopo gravado (sem escopo, os epics)
  python fila.py epics                        epics com pendência e quantas tarefas soltas
  python fila.py escopo <n>... [--limit K]   grava o escopo (epics, tarefas soltas, ou os dois)
  python fila.py limite <K>                   quantas sessões simultâneas (padrão 5)
  python fila.py abriu <n> [--session ID]      registra a sessão aberta para a tarefa
  python fila.py libera <n>                   solta a tarefa em andamento só por branch ou registro
  python fila.py inclui <n>...                põe na fila a sub-issue nova ou o bloqueio de fora
  python fila.py pedido <n>                   o pedido da sessão da tarefa
Aceita --base e --queue <nome>. Só lê o GitHub e o git (com `git fetch`) e só escreve o registro da fila, em
<pasta comum do git>/yuni/filas/<nome>/fila.json (o `--base` do `escopo` fica nele). Um projeto tem
quantas filas quiser, cada uma com o próprio registro; sem `--queue`, vale a única que existir (ou a `1`).
A tarefa que está em duas filas é aberta só pela mais antiga, e o limite é de cada fila. `libera` e
`inclui` só com o sim do dev.
Código de saída 1: pedido recusado. 2: não deu para ler.
"""

import argparse
import contextlib
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dados import pasta_do_git  # noqa: E402
from retomada import vivo  # noqa: E402

from checks import FORA_DO_TEXTO, NENHUMA, SECAO_DE_PENDENCIAS, TIPOS_DE_PENDENCIA, base_de, cita  # noqa: E402

LIMITE_PADRAO = 5
ESPERA_DO_CI = 600  # segundos depois do merge em que o CI ainda pode não ter aparecido
BASES = ("develop", "main", "master")
DE_ROBO = ("dependabot/", "renovate/")  # o número no nome é versão, não tarefa
ESPERA_DA_TRAVA = 5  # segundos
NOME_DE_FILA = re.compile(r"[a-z0-9][a-z0-9-]{0,29}")
BATIDA_VIVA = 480  # segundos em que a batida do acompanhamento da versão anterior ainda vale
FECHA = re.compile(r"(?i)\b(?:closes|fixes|resolves) #(\d+)\b")
TRECHO_DE_CODIGO = re.compile(r"`[^`\n]*`")
ROTULOS = {"bloqueios": "Bloqueada por", "evitar": "Evitar ao mesmo tempo", "concluir": "Para concluir"}
# `- **Rótulo…:** valor`
LINHA_CANONICA = re.compile(r"[-*+] \*\*[^*]+?(?::\*\*|\*\*:)(.*)")
NOVO_BLOCO = re.compile(r"(?:[-*+]|\d+\.)\s|#{1,6}\s|\||<")
NADA = re.compile(r"(?i)(?:nada|nenhuma|nenhum)(?:, pode começar já)?")
ESPERAS = re.compile(r"(?i)depois\s+de\s+(#\d+(?:\s*(?:,|\be\b)\s*(?:de\s+)?#\d+)*)")
LISTA = re.compile(r"#\d+(?:(?:\s*[,;]\s*(?:e\s+)?|\s+e\s+)#\d+)*")
CAIXA_ABERTA = re.compile(r"\s*(?:[-*+]|\d+\.)\s*\[ ?\]\s*(.*)")
ITEM = re.compile(rf"(?i)({TIPOS_DE_PENDENCIA}) · (agente|dev) · (.+)")

CONSULTA_ISSUES = """query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    nameWithOwner
    pagina: issues(first: 50, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { number title state url body
        subIssues(first: 100) { nodes { number state url repository { nameWithOwner } } }
        blockedBy(first: 50) { nodes { number state url repository { nameWithOwner } } } }
    }
  }
}"""
CONSULTA_PRS = """query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    nameWithOwner
    pagina: pullRequests(first: 50, after: $cursor, states: [OPEN, MERGED]) {
      pageInfo { hasNextPage endCursor }
      nodes { number state url body baseRefName headRefName headRefOid isCrossRepository mergedAt
        mergeCommit { oid url statusCheckRollup { state } } }
    }
  }
}"""


def encerra(codigo, texto):
    print(texto)
    sys.exit(codigo)


def roda(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired) as erro:
        encerra(2, f"não consegui rodar o {cmd[0]}: {erro}")


def git(*args):
    """A saída do comando, ou None quando ele falha."""
    # fsmonitor é um programa que a configuração do repositório mandaria rodar
    r = roda("git", "-c", "core.fsmonitor=false", *args)
    return r.stdout.strip() if r.returncode == 0 else None


def paginas(consulta):
    """(repositório, nó) de todas as páginas da consulta."""
    cursor = None
    while True:
        depois = ["-f", f"cursor={cursor}"] if cursor else []
        r = roda("gh", "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-f", f"query={consulta}",
                 *depois)
        if r.returncode != 0:
            encerra(2, f"não consegui consultar o GitHub: {r.stderr.strip()[:300]}")
        try:
            repositorio = json.loads(r.stdout)["data"]["repository"]
            pagina = repositorio["pagina"]
            nome, nos, info = repositorio["nameWithOwner"], pagina["nodes"], pagina["pageInfo"]
        except (ValueError, KeyError, TypeError):
            encerra(2, "o GitHub respondeu num formato que não sei ler")
        for no in nos:
            yield nome, no
        if not info["hasNextPage"]:
            return
        cursor = info["endCursor"]


def normaliza(corpo):
    # o corpo escrito na página do GitHub vem com CRLF
    return (corpo or "").replace("\r\n", "\n")


def curto(ref):
    return ref.removeprefix("refs/heads/").removeprefix("refs/remotes/origin/")


def nomeia(n, ramo):
    return not ramo.startswith(DE_ROBO) and bool(cita(n, ramo))


def de_fora(vizinha):
    return f"{vizinha['repository']['nameWithOwner']}#{vizinha['number']}: {vizinha['url']}"


def corta(texto, limite):
    texto = "".join(c for c in texto if c.isprintable()).strip()
    return texto if len(texto) <= limite else texto[:limite - 1] + "…"


def numeros(lista):
    return ", ".join(f"#{n}" for n in lista)


@contextlib.contextmanager
def travado(arquivo):
    """Um processo por vez grava o arquivo."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    trava = arquivo.with_suffix(".trava")
    fim = time.monotonic() + ESPERA_DA_TRAVA
    while True:
        try:
            trava.touch(exist_ok=False)
            break
        except OSError:
            if time.monotonic() > fim:
                encerra(2, f"registro travado; se nenhum outro comando está rodando, apague {trava}")
            time.sleep(0.05)
    try:
        yield
    finally:
        trava.unlink(missing_ok=True)


def grava_json(arquivo, dados):
    """Troca o arquivo de uma vez: quem lê nunca vê a metade."""
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    novo = arquivo.with_suffix(".novo")
    novo.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    fim = time.monotonic() + ESPERA_DA_TRAVA
    while True:
        try:
            os.replace(novo, arquivo)
            return
        except PermissionError:
            # no Windows, a troca é recusada enquanto outro processo lê o arquivo
            if time.monotonic() > fim:
                raise
            time.sleep(0.05)


def dependencia(corpo, rotulo):
    """Os números da linha; [] sem linha ou com "nada"; None quando não dá para ler sem ambiguidade."""
    linhas = FORA_DO_TEXTO.sub("", corpo).split("\n")
    # em lista, citação, caixa, tabela, título ou outro negrito, a linha é vista e dada como ilegível
    nome = rotulo.replace("Bloqueada", "Bloquead[ao]")
    candidata = re.compile(rf"(?i)[\s>|#]*(?:(?:[-*+]|\d+\.)\s+)?(?:\[[ x]?\]\s*)?[\s*_]*{nome}(?![^\W_])")
    achadas = [i for i, linha in enumerate(linhas) if candidata.match(linha)]
    if len(achadas) != 1:
        return None if achadas else []
    i = achadas[0]
    canonica = LINHA_CANONICA.fullmatch(linhas[i].rstrip())
    seguinte = linhas[i + 1] if i + 1 < len(linhas) else ""
    if not canonica or (seguinte.strip() and not NOVO_BLOCO.match(seguinte)):
        return None
    valor = canonica[1]
    # o que vai entre parênteses é explicação, mesmo quando cita número
    while (menor := re.sub(r"\([^()]*\)", "", valor)) != valor:
        valor = menor
    valor = valor.strip().rstrip(".").rstrip()
    if NADA.fullmatch(valor):
        return []
    return [int(n) for n in re.findall(r"\d+", valor)] if LISTA.fullmatch(valor) else None


def le_json(arquivo):
    """O objeto gravado no arquivo, ou None: quem lê o arquivo de outra fila não cai com ele."""
    try:
        dados = json.loads(Path(arquivo).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def registro_vazio():
    return {"escopo": [], "conhecidas": {}, "limite": LIMITE_PADRAO, "abertas": {}, "liberadas": {}, "base": ""}


def confere_registro(salvo):
    """O registro lido, com o que a versão anterior não gravava; ValueError se não é um registro."""
    try:
        if any(not isinstance(salvo[chave], type(valor)) for chave, valor in registro_vazio().items()):
            raise ValueError
        salvo.setdefault("criada", 0)  # a fila de antes das várias filas é a mais antiga
        if isinstance(salvo["criada"], bool) or not isinstance(salvo["criada"], (int, float)):
            raise ValueError
    except (KeyError, TypeError) as erro:
        raise ValueError from erro
    return salvo


def nome_de_fila(texto):
    if not NOME_DE_FILA.fullmatch(texto):
        raise argparse.ArgumentTypeError("nome de fila: até 30 letras minúsculas, números e hífen")
    return texto


def pasta_das_filas():
    """Onde ficam as filas do projeto, uma pasta por fila. Vale para todos os worktrees do clone."""
    comum = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    if not comum:
        encerra(2, "rode dentro do repositório da tarefa")
    raiz = pasta_do_git(comum) / "filas"
    migra(raiz)
    return raiz


def migra(raiz):
    """A fila única da versão anterior (`yuni/fila.json` e `gerente.json`) vira a fila `1`."""
    antigos = [raiz.parent / nome for nome in ("fila.json", "gerente.json")]
    if (raiz / "1").exists() or not any(a.is_file() for a in antigos):
        return
    with travado(raiz / "reservas"):
        if (raiz / "1").exists():
            return
        espera = (le_json(antigos[1]) or {}).get("espera")
        try:
            rodando = bool(espera) and vivo(int(espera["pid"])) and time.time() - espera["batida"] < BATIDA_VIVA
        except (KeyError, TypeError, ValueError):
            rodando = False
        if rodando:
            # ele gravaria de novo os arquivos antigos, e a fila ficaria em dois lugares
            encerra(1, f"há um acompanhamento da versão anterior rodando (processo {espera['pid']}); espere-o "
                       "sair, ou pare-o, e rode de novo")
        (raiz / "1").mkdir(parents=True)
        for antigo in antigos:
            if antigo.is_file():
                os.replace(antigo, raiz / "1" / antigo.name)


def nomes(raiz):
    """As filas gravadas, as de número primeiro e em ordem."""
    achados = [p.name for p in raiz.iterdir() if p.is_dir()] if raiz.is_dir() else []
    return sorted(achados, key=lambda nome: (not nome.isdigit(), int(nome) if nome.isdigit() else 0, nome))


def ativas(raiz):
    """As filas com escopo. A de registro ilegível conta: quem a escolher recebe o erro dela."""
    achadas = []
    for nome in nomes(raiz):
        arquivo = raiz / nome / "fila.json"
        dados = le_json(arquivo)
        if (dados or {}).get("escopo") or (arquivo.exists() and dados is None):
            achadas.append(nome)
    return achadas


def livre(raiz):
    """O menor número que ainda não é nome de fila."""
    usados = set(nomes(raiz))
    return next(str(i) for i in range(1, len(usados) + 2) if str(i) not in usados)


class Registro:
    """O que uma fila precisa lembrar entre um chat e outro. Fica fora do versionamento."""

    def __init__(self, nome=None, raiz=None):
        self.raiz = raiz or pasta_das_filas()
        self.nome = nome or self.padrao()
        self.pasta = self.raiz / self.nome
        self.arquivo = self.pasta / "fila.json"
        self.dados, self.vizinhas = {}, {}
        self.le()

    def padrao(self):
        """Sem `--queue`: a única fila que existe."""
        todas, com_escopo = nomes(self.raiz), ativas(self.raiz)
        if len(com_escopo) > 1:
            encerra(1, f"há mais de uma fila ({', '.join(com_escopo)}): diga qual com --queue <nome>")
        if com_escopo:
            return com_escopo[0]
        return todas[0] if len(todas) == 1 else "1"  # sem fila com escopo: a que sobrou, ou a primeira

    def le(self):
        """Atualiza `dados` no lugar, para quem já os tem em mãos."""
        lido = {**registro_vazio(), "criada": 0}
        if self.arquivo.exists():
            try:
                lido = confere_registro(json.loads(self.arquivo.read_text(encoding="utf-8")))
            except (OSError, ValueError, TypeError):
                encerra(2, f"registro da fila ilegível: {self.arquivo} (conserte ou apague o arquivo)")
        self.dados.clear()
        self.dados.update(lido)
        self.le_vizinhas()

    def le_vizinhas(self):
        """{nome: registro} das outras filas com escopo; a ilegível fica de fora e não derruba esta."""
        self.vizinhas.clear()
        for nome in nomes(self.raiz):
            if nome != self.nome and (dados := le_json(self.raiz / nome / "fila.json")):
                with contextlib.suppress(ValueError):
                    if confere_registro(dados)["escopo"]:
                        self.vizinhas[nome] = dados

    def gravado(self):
        return self.arquivo.exists()

    @contextlib.contextmanager
    def trava(self):
        """Um comando grava por vez, sobre o que está no disco agora; saindo sem erro, grava."""
        with travado(self.arquivo):
            self.le()
            yield
            grava_json(self.arquivo, self.dados)


class Fila:
    def __init__(self, base, registro):
        self.registro = registro
        self.reg = registro.dados
        if git("fetch", "--quiet", "origin") is None:
            encerra(2, "o `git fetch origin` falhou; sem ele o estado das branches pode estar velho")
        self.base = base or base_de(SimpleNamespace(base=None))
        if not self.base:
            encerra(2, "não achei a branch base; informe --base")
        self.ref = next((r for r in (f"refs/remotes/origin/{self.base}", f"refs/heads/{self.base}")
                         if git("rev-parse", "--verify", "-q", r)), None)
        if not self.ref:
            encerra(2, f"não achei a branch base {self.base}")
        self.issues = {}
        for repositorio, no in paginas(CONSULTA_ISSUES):
            daqui, fora = {}, {}
            for campo in ("subIssues", "blockedBy"):
                daqui[campo], fora[campo] = [], []
                for v in no[campo]["nodes"]:
                    if v["repository"]["nameWithOwner"] == repositorio:
                        daqui[campo].append(v["number"])
                    elif v["state"] == "OPEN":
                        # de outro repositório não há como ver a entrega: vale o aberta ou fechada do GitHub
                        fora[campo].append(v)
            self.issues[no["number"]] = {
                "titulo": no["title"], "aberta": no["state"] == "OPEN", "url": no["url"],
                "corpo": normaliza(no["body"]), "epic": bool(no["subIssues"]["nodes"]),
                "subs": daqui["subIssues"], "subs_fora": fora["subIssues"],
                "nativos": daqui["blockedBy"], "nativos_fora": fora["blockedBy"]}
        self.prs = [no for _, no in paginas(CONSULTA_PRS)]
        self.mergeadas = sorted((p for p in self.prs if p["state"] == "MERGED" and p["baseRefName"] == self.base),
                                key=lambda p: p["mergedAt"])
        self.entregas = {}
        for p in self.mergeadas:
            for n in self.fechadas_por(p):
                self.entregas.setdefault(n, []).append(p)
        # sem prune, a referência de branch apagada no remoto continua no clone
        remoto = git("ls-remote", "--heads", "origin")
        if remoto is None:
            encerra(2, "não consegui listar as branches do remoto")
        no_servidor = {linha.split("\t")[1].removeprefix("refs/heads/") for linha in remoto.splitlines()}
        self.refs = {}
        formato = "--format=%(refname)%09%(objectname)%09%(symref)"
        for linha in (git("for-each-ref", formato, "refs/heads", "refs/remotes/origin") or "").splitlines():
            ref, sha, *simbolica = linha.split("\t")
            nome = curto(ref)
            apagada = ref.startswith("refs/remotes/") and nome not in no_servidor
            if not any(simbolica) and not apagada and nome not in (*BASES, self.base):
                self.refs[ref] = (nome, sha)
        self._dependencias = {}

    def fechadas_por(self, pr):
        texto = TRECHO_DE_CODIGO.sub("", FORA_DO_TEXTO.sub("", normaliza(pr["body"])))
        return list(dict.fromkeys(int(n) for n in FECHA.findall(texto)))

    # estado de uma tarefa

    def entregue(self, n):
        return n in self.entregas

    def pendente(self, n):
        return n in self.issues and self.issues[n]["aberta"] and not self.entregue(n)

    def atendido(self, n):
        """Entregue; o epic, quando todas as tarefas abaixo dele foram."""
        if self.entregue(n):
            return True
        return (n in self.issues and self.issues[n]["epic"] and not self.externas(n)
                and all(self.entregue(f) for f in self.arvore(n)))

    def pr_aberta(self, n):
        # o nome da branch de um fork é de quem a abriu: só o `Closes` vale
        return next((p for p in self.prs if p["state"] == "OPEN" and (n in self.fechadas_por(p) or (
            not p["isCrossRepository"] and nomeia(n, p["headRefName"])))), None)

    def pr_da_branch(self, ramo):
        """A PR aberta desta branch do próprio repositório, ou None."""
        return next((p for p in self.prs if p["state"] == "OPEN" and not p["isCrossRepository"]
                     and p["headRefName"] == ramo), None)

    def pr_da_base(self, n):
        """A PR aberta da tarefa, do próprio repositório e contra a base: a que libera a dependente."""
        pr = self.pr_aberta(n)
        return pr if pr and not pr["isCrossRepository"] and pr["baseRefName"] == self.base else None

    def tarefas_de(self, b):
        """A tarefa, ou as tarefas abaixo do epic."""
        return sorted(self.arvore(b)) if b in self.issues and self.issues[b]["epic"] else [b]

    def com_pr(self, b):
        """O bloqueio que não está entregue, mas cuja entrega toda já está em PR aberta."""
        if b not in self.issues or not self.issues[b]["aberta"] or self.externas(b):
            return False
        faltam = [t for t in self.tarefas_de(b) if not self.entregue(t)]
        return bool(faltam) and all(self.issues[t]["aberta"] and self.pr_da_base(t) for t in faltam)

    def anteriores(self, n):
        """[(tarefa, PR aberta)] dos bloqueios de `n` que ainda não estão na base."""
        achadas = {}
        for b in self.bloqueios(n):
            for t in self.tarefas_de(b):
                if t in self.issues and not self.entregue(t) and (pr := self.pr_da_base(t)):
                    achadas[t] = pr
        return sorted(achadas.items())

    def garante(self, pr):
        """Traz a ponta da PR para o clone; devolve o commit, ou None se não deu."""
        oid = pr["headRefOid"]
        if git("cat-file", "-e", f"{oid}^{{commit}}") is None:
            git("fetch", "--quiet", "origin", f"refs/pull/{pr['number']}/head")
        return oid if git("cat-file", "-e", f"{oid}^{{commit}}") is not None else None

    def rumo(self, n, ref):
        """O que a branch `ref` da dependente `n` precisa das anteriores: [(tarefa, "merge" ou "para", texto)]."""
        passos = []
        base_dentro = git("merge-base", "--is-ancestor", self.ref, ref) is not None
        for b in self.bloqueios(n):
            for t in self.tarefas_de(b):
                if t not in self.issues:
                    continue
                if self.entregue(t):
                    # só quem recebeu a ponta da PR de #t precisa da base; as demais já partiram dela
                    recebeu = any(p["state"] == "MERGED" and t in self.fechadas_por(p)
                                  and git("merge-base", "--is-ancestor", p["headRefOid"], ref) is not None
                                  for p in self.prs)
                    if recebeu and not base_dentro:
                        passos.append((t, "merge", f"#{t} foi mergeada: receba a `origin/{self.base}` por merge"))
                elif pr := self.pr_da_base(t):
                    oid = self.garante(pr)
                    if oid and git("merge-base", "--is-ancestor", oid, ref) is None:
                        passos.append((t, "merge", f"#{t} tem commit novo: receba a ponta da PR #{pr['number']} "
                                                   f"(`git merge {oid[:9]}`)"))
                elif (fechada := next((p for p in self.prs if p["state"] == "CLOSED" and t in self.fechadas_por(p)),
                                       None)) or not self.issues[t]["aberta"]:
                    quem = f"a PR #{fechada['number']} foi fechada" if fechada else "a issue foi fechada"
                    passos.append((t, "para", f"#{t}: {quem} sem merge na {self.base}; pare e avise o dev"))
        return passos

    def branches(self, n):
        """As branches da tarefa que valem: a liberada só volta quando a ponta muda."""
        soltas = {(curto(ref), sha) for ref, sha in self.reg["liberadas"].get(str(n), {}).items()}
        return {ref: sha for ref, (nome, sha) in self.refs.items()
                if nomeia(n, nome) and (nome, sha) not in soltas}

    def andamento(self, n):
        if not self.pendente(n):
            return None
        sinais = []
        if pr := self.pr_aberta(n):
            sinais.append(f"PR {pr['url']}")
        if str(n) in self.reg["abertas"]:
            sessao = self.reg["abertas"][str(n)]
            sinais.append(f"sessão {sessao}" if sessao else "sessão aberta pela fila")
        elif dona := self.de_outra(n, so_sessao=True):
            sinais.append(f"aberta pela fila {dona}")
        if not pr and (nomes := list(dict.fromkeys(self.refs[ref][0] for ref in self.branches(n)))):
            sinais.append(f"branch {nomes[0]}" + (f" e mais {len(nomes) - 1}" if len(nomes) > 1 else ""))
        return "; ".join(sinais) or None

    def de_outra(self, n, so_sessao=False):
        """A fila que abre a tarefa no lugar desta: a que já tem sessão para ela ou, sem `so_sessao`, a mais
        antiga que a tem no escopo. None quando é esta."""
        vizinhas = self.registro.vizinhas
        if com_sessao := next((nome for nome, v in vizinhas.items() if str(n) in v["abertas"]), None):
            return com_sessao
        if so_sessao:
            return None
        # a que ainda não foi gravada (a prévia) é a mais nova
        minha = (self.reg["criada"] if self.registro.gravado() else float("inf"), self.registro.nome)
        antigas = sorted((v["criada"], nome) for nome, v in vizinhas.items() if (v["criada"], nome) < minha
                         and self.tarefas(v["escopo"], v["conhecidas"]).get(n, 0) is None)
        return antigas[0][1] if antigas else None

    def dependencias(self, n):
        if n not in self._dependencias:
            corpo = self.issues[n]["corpo"]
            self._dependencias[n] = {chave: dependencia(corpo, rotulo) for chave, rotulo in ROTULOS.items()}
        return self._dependencias[n]

    def bloqueios(self, n):
        return sorted({*(self.dependencias(n)["bloqueios"] or []), *self.issues[n]["nativos"]} - {n})

    def conflitos(self, n):
        """"Evitar ao mesmo tempo" vale nos dois sentidos, mesmo declarado num lado só."""
        meus = set(self.dependencias(n)["evitar"] or [])
        deles = {m for m in self.issues if self.pendente(m) and n in (self.dependencias(m)["evitar"] or [])}
        anteriores = {t for b in self.bloqueios(n) for t in self.tarefas_de(b)}
        seguintes = {m for m in deles if any(n in self.tarefas_de(b) for b in self.bloqueios(m))}
        return (meus | deles) - {n} - anteriores - seguintes

    # escopo

    def tarefas(self, raizes, sabidas=None):
        """{tarefa: epic em que é nova, ou None}: o epic se abre nas sub-issues e não é tarefa. `sabidas` são as
        sub-issues conhecidas de outra fila; sem elas, as desta."""
        achadas, vistas = {}, set()
        sabidas = self.reg["conhecidas"] if sabidas is None else sabidas

        def desce(n, nova_em):
            if n not in self.issues or (n, nova_em) in vistas:
                return
            vistas.add((n, nova_em))
            subs = self.issues[n]["subs"]
            if not self.issues[n]["epic"]:
                if n not in achadas or nova_em is None:
                    achadas[n] = nova_em
                return
            conhecidas = sabidas.get(str(n), [])
            for s in subs:
                desce(s, nova_em or (None if s in conhecidas else n))

        for n in raizes:
            desce(n, None)
        return achadas

    def conhece(self, n):
        """Grava como conhecidas as sub-issues de hoje, em toda a árvore."""
        restam, vistas = [n], set()
        while restam:
            atual = restam.pop()
            if atual in self.issues and atual not in vistas:
                vistas.add(atual)
                self.reg["conhecidas"][str(atual)] = self.issues[atual]["subs"]
                restam += self.issues[atual]["subs"]

    def caminho(self, raizes, alvo, trilha=()):
        for n in raizes:
            if n == alvo:
                return [*trilha, n]
            if n in self.issues and n not in trilha:
                if achado := self.caminho(self.issues[n]["subs"], alvo, (*trilha, n)):
                    return achado
        return None

    # o que pode começar

    def motivos(self, n, fila, nova_em):
        """Por que a tarefa pendente ainda não pode começar."""
        motivos = []
        if nova_em:
            motivos.append(f"nova no #{nova_em}: só entra com o seu sim (inclui {n})")
        if dona := self.de_outra(n):
            motivos.append(f"na fila {dona}, que a abre")
        motivos += [self.ilegivel(n, chave) for chave in ("bloqueios", "evitar")
                    if self.dependencias(n)[chave] is None]
        motivos += [f"espera {de_fora(v)}, de outro repositório" for v in self.issues[n]["nativos_fora"]]
        na_fila = []
        for b in self.bloqueios(n):
            if self.atendido(b) or self.com_pr(b):
                continue
            if b not in self.issues:
                motivos.append(f"espera #{b}, que não é issue deste repositório")
            elif not self.issues[b]["aberta"]:
                motivos.append(self.sem_entrega(b))
            else:
                # no epic, o que falta são as tarefas abaixo dele
                faltam = sorted(f for f in self.arvore(b) if not self.entregue(f))
                if sem_merge := [f for f in faltam if self.pr_fechada(f)]:
                    motivos += [f"PR #{self.pr_fechada(f)['number']} de #{f} fechada sem merge: "
                                f"{self.pr_fechada(f)['url']}" for f in sem_merge]
                elif fechadas := [f for f in faltam if not self.issues[f]["aberta"]]:
                    motivos += [self.sem_entrega(f) for f in fechadas]
                elif set(faltam) <= fila.keys() and not self.externas(b):
                    na_fila.append(b)
                else:
                    motivos.append(f"esperando #{b}, fora da fila")
        if na_fila:
            motivos.append(f"espera {numeros(na_fila)}")
        if juntas := sorted(c for c in self.conflitos(n) if self.andamento(c)):
            motivos.append(f"evitar junto de {numeros(juntas)}, em andamento")
        return motivos

    def pr_fechada(self, n):
        """A PR fechada sem merge da tarefa que não tem outra aberta."""
        if self.pr_aberta(n) or self.entregue(n):
            return None
        return next((p for p in self.prs if p["state"] == "CLOSED" and n in self.fechadas_por(p)), None)

    def sem_entrega(self, n):
        return f"#{n} fechada sem PR mergeada na {self.base}: {self.issues[n]['url']}"

    def ilegivel(self, n, chave):
        return f'linha "{ROTULOS[chave]}" ilegível: {self.issues[n]["url"]}'

    def prioridade(self, pendentes):
        # o último merge que entregou tarefa: o de documentação ou de versão não apaga a vez
        saiu = set(next((f for p in reversed(self.mergeadas) if (f := self.fechadas_por(p))), []))

        def chave(n):
            concluir = self.dependencias(n)["concluir"]
            pronta_para_concluir = concluir is not None and all(self.atendido(c) for c in concluir)
            destrava = sum(n in self.bloqueios(m) for m in pendentes) if pronta_para_concluir else 0
            return (not saiu.intersection(self.bloqueios(n)), -destrava, n)

        return chave

    # depois do merge

    def depois_do_merge(self, entregues):
        """O que ficou aberto nas entregas, e se a base não tem CI.

        Cada achado tem as `tarefas`, a `linha` que o dev lê e, quando é uma caixa de pendência, o `item`.
        """
        prs = {}
        for n in entregues:
            for p in self.entregas[n]:
                prs.setdefault(p["number"], (p, []))[1].append(n)
        tem_ci = any((p["mergeCommit"] or {}).get("statusCheckRollup") for p in self.mergeadas)
        achados = []
        for numero, (pr, tarefas) in sorted(prs.items()):
            quem = numeros(tarefas)
            # o CI que vale é o do último merge de cada tarefa
            if ultimas := [n for n in tarefas if self.entregas[n][-1]["number"] == numero]:
                achados += [achado(ultimas, linha) for linha in self.ci(pr, numeros(ultimas), tem_ci)]
            achados += [achado(tarefas, self.escreve_item(item, quem), item) for item in self.itens(pr)]
        achados += [achado(tarefas, linha) for tarefas, linha in self.commits_de_fora(prs)]
        return achados, bool(prs) and not tem_ci

    def ci(self, pr, quem, tem_ci):
        commit = pr["mergeCommit"] or {}
        estado = (commit.get("statusCheckRollup") or {}).get("state")
        link = commit.get("url") or pr["url"]
        if estado in ("FAILURE", "ERROR"):
            return [f"CI vermelho · {quem} · no merge da PR #{pr['number']} · {link}"]
        idade = (datetime.now(timezone.utc) - datetime.fromisoformat(pr["mergedAt"])).total_seconds()
        if estado in ("PENDING", "EXPECTED") or (estado is None and tem_ci and idade < ESPERA_DO_CI):
            return [f"espera · {quem} · CI rodando no merge da PR #{pr['number']} · {link}"]
        return []

    def commits_de_fora(self, prs):
        """Commit da branch da tarefa que não chegou à base. O levado por outra branch o `git cherry` desconta."""
        abertas = {p["headRefName"] for p in self.prs if p["state"] == "OPEN"}
        cabecas = {}
        for pr, tarefas in prs.values():
            if not pr["isCrossRepository"] and pr["headRefName"] not in (*BASES, self.base, *abertas):
                cabecas.setdefault(pr["headRefName"], (pr, set()))[1].update(tarefas)
        achados = []
        for cabeca, (pr, tarefas) in sorted(cabecas.items()):
            commits = {}
            refs = [ref for ref, (nome, _) in self.refs.items() if nome == cabeca]
            pontas = self.pontas(cabeca) if refs else []
            for ref in refs:
                # o que a PR levou não conta, mesmo com merge por squash: a branch parada antes da ponta
                # mergeada não tem nada de fora, e na que passou dela o limite é a ponta
                if any(git("merge-base", "--is-ancestor", ref, ponta) is not None for ponta in pontas):
                    continue
                limite = next(([p] for p in reversed(pontas)
                               if git("merge-base", "--is-ancestor", p, ref) is not None), [])
                saida = git("cherry", "-v", self.ref, ref, *limite)
                if saida is None:
                    encerra(2, f"não consegui comparar {cabeca} com a {self.base}")
                for linha in saida.splitlines():
                    if linha.startswith("+ "):
                        _, sha, assunto = (linha.split(" ", 2) + [""])[:3]
                        commits[sha] = assunto
            if commits:
                sha, assunto = next(iter(commits.items()))
                resto = f" e mais {len(commits) - 1}" if len(commits) > 1 else ""
                tarefas = sorted(tarefas)
                achados.append((tarefas, f"commit fora da base · {numeros(tarefas)} · {sha[:7]} "
                                f"\"{corta(assunto, 60)}\"{resto} em {cabeca} · {pr['url']}"))
        return achados

    def pontas(self, cabeca):
        """As pontas que as PRs dessa branch levaram para a base, da mais antiga à mais nova."""
        achadas = []
        for p in self.mergeadas:
            if p["headRefName"] == cabeca:
                if git("cat-file", "-e", f"{p['headRefOid']}^{{commit}}") is None:
                    # enviada de outra máquina e apagada do remoto: o GitHub ainda a guarda na PR
                    git("fetch", "--quiet", "origin", f"refs/pull/{p['number']}/head")
                achadas.append(p["headRefOid"])
        return achadas

    def itens(self, pr):
        """As caixas abertas da seção `## Pendências` da PR, inteiras."""
        limpo = FORA_DO_TEXTO.sub("", normaliza(pr["body"]))
        achados = []
        for secao in SECAO_DE_PENDENCIAS.findall(limpo):
            for linha in secao.split("\n"):
                caixa = CAIXA_ABERTA.fullmatch(linha.rstrip())
                if not caixa or NENHUMA.match(caixa[1]):
                    continue
                item = ITEM.fullmatch(caixa[1])
                achados.append(SimpleNamespace(
                    tipo=item[1].lower() if item else None, dono=item[2].lower() if item else None,
                    texto=item[3] if item else caixa[1], caixa=caixa[1], pr=pr,
                    esperas=[int(n) for lista in ESPERAS.findall(caixa[1]) for n in re.findall(r"\d+", lista)]))
        return achados

    def escreve_item(self, item, quem):
        cabeca = f"{item.tipo} · {quem} · {item.dono}" if item.tipo else f"sem tipo · {quem}"
        espera = "".join(self.situa_espera(n) for n in item.esperas)
        return f"{cabeca} · {corta(item.texto, 150)}{espera} · {item.pr['url']}"

    def cumprida(self, n):
        """A espera "depois de #n": a tarefa entregue ou a PR mergeada."""
        return self.atendido(n) or any(p["number"] == n and p["state"] == "MERGED" for p in self.prs)

    def situa_espera(self, n):
        if self.cumprida(n):
            return f" · espera cumprida (#{n})"
        if n in self.issues and not self.issues[n]["aberta"]:
            return f" · #{n} fechada sem entrega"
        return ""

    # saídas

    def titulo(self, n):
        return corta(self.issues[n]["titulo"], 60)

    def classifica(self):
        """As tarefas do escopo por estado; `prontas` na ordem de prioridade."""
        escopo, limite = self.reg["escopo"], self.reg["limite"]
        tarefas = self.tarefas(escopo)
        pendentes = [n for n in sorted(tarefas) if self.pendente(n)]
        entregues = [n for n in sorted(tarefas) if self.entregue(n)]
        abandonadas = [n for n in sorted(tarefas) if n not in pendentes and n not in entregues]
        andando = {n: sinal for n in pendentes if (sinal := self.andamento(n))}
        espera = {n: m for n in pendentes if n not in andando and (m := self.motivos(n, tarefas, tarefas[n]))}
        ocupadas = set(andando) | {int(n) for n in self.reg["abertas"] if self.andamento(int(n))}
        prontas = []
        for n in sorted(set(pendentes) - set(andando) - set(espera), key=self.prioridade(pendentes)):
            conflitos = self.conflitos(n)
            if antes := next((p for p in prontas if p in conflitos), None):
                espera[n] = [f"evitar junto de #{antes}, que vem antes"]
            elif len(ocupadas) + len(prontas) >= limite:
                espera[n] = [f"limite de {limite} sessões"]
            else:
                prontas.append(n)
        return SimpleNamespace(tarefas=tarefas, entregues=entregues, pendentes=pendentes, andando=andando,
                               espera=espera, prontas=prontas, ocupadas=ocupadas, abandonadas=abandonadas)

    def externas(self, raiz):
        """[(issue, sub-issue aberta de outro repositório)] na árvore da issue."""
        achadas, restam, vistas = [], [raiz], set()
        while restam:
            n = restam.pop()
            if n in self.issues and n not in vistas:
                vistas.add(n)
                restam += self.issues[n]["subs"]
                achadas += [(n, v) for v in self.issues[n]["subs_fora"]]
        return achadas

    def de_outro_repositorio(self):
        return sorted({(pai, de_fora(v)) for n in self.reg["escopo"] for pai, v in self.externas(n)})

    def estado(self):
        escopo, limite = self.reg["escopo"], self.reg["limite"]
        c = self.classifica()
        entregues, andando, espera = c.entregues, c.andando, c.espera
        prontas, ocupadas = c.prontas, c.ocupadas
        print(f"Fila de {numeros(escopo)} · base {self.base} · {len(ocupadas)} de {limite} em andamento")
        for n in prontas:
            print(f"pronta #{n}{self.depende_de(n)} · {self.titulo(n)}")
        for n, sinal in andando.items():
            aviso = f" · {self.ilegivel(n, 'evitar')}" if self.dependencias(n)["evitar"] is None else ""
            print(f"em andamento #{n} · {sinal}{aviso}{self.depende_de(n)} · {self.titulo(n)}")
            for linha in self.rumos(n):
                print(linha)
        for n in sorted(espera):
            print(f"esperando #{n} · {'; '.join(espera[n])} · {self.titulo(n)}")
        for n in c.abandonadas:
            print(f"fechada sem entrega #{n} · {self.issues[n]['url']} · {self.titulo(n)}")
        fora = self.de_outro_repositorio()
        for pai, qual in fora:
            print(f"fora deste repositório, sub-issue do #{pai}: {qual}")
        achados, sem_ci = self.depois_do_merge(entregues)
        devendo = [n for n in entregues if any(n in a.tarefas for a in achados)]
        concluidas = [n for n in entregues if n not in devendo]
        partes = [f"{rotulo} {numeros(lista)}" for rotulo, lista in
                  (("com pendência", devendo), ("concluídas", concluidas)) if lista]
        if partes:
            print(f"entregues: {'; '.join(partes)}")
        if sem_ci:
            print(f"sem CI na {self.base}: nenhum merge tem conferência para ler")
        for a in achados:
            print(f"pendência: {a.linha}")
        if not c.pendentes and not c.abandonadas and not achados and not fora:
            print("Fila concluída: nada pendente.")

    def depende_de(self, n):
        """A ordem de merge: as PRs abertas de que a tarefa depende, a mergear antes dela."""
        quem = [f"#{t} (PR #{pr['number']})" for t, pr in self.anteriores(n)]
        return f" · depende de {', '.join(quem)}: mergear primeiro a anterior" if quem else ""

    def rumos(self, n):
        """As linhas `atualizar` e `parar` da tarefa em andamento, a partir da branch que ela já tem."""
        refs = list(self.branches(n))
        if not refs or not self.bloqueios(n):
            return []
        return [f"{'atualizar' if acao == 'merge' else 'parar'} #{n} · {texto}"
                for _, acao, texto in self.rumo(n, refs[0])]

    def epics(self, como="grave o escopo com: fila.py escopo <epics ou tarefas>"):
        filhas = {s for i in self.issues.values() for s in i["subs"]}
        print(f"Epics com pendência ({como})")
        algum = False
        for n, issue in sorted(self.issues.items()):
            if not issue["epic"] or n in filhas:
                continue
            # aqui nenhuma é "nova": o epic ainda não está em fila nenhuma
            tarefas = self.arvore(n)
            pendentes = [t for t in tarefas if self.pendente(t)]
            fora = self.externas(n)
            if pendentes or fora:
                na_fila = dict.fromkeys(tarefas)
                prontas = [t for t in pendentes if not self.andamento(t) and not self.motivos(t, na_fila, None)]
                algum = True
                resto = f", {len(fora)} em outro repositório" if fora else ""
                print(f"#{n} · {len(pendentes)} pendentes, {len(prontas)} prontas{resto} · {self.titulo(n)}")
        if not algum:
            print("nenhum")
        soltas = [n for n, i in self.issues.items() if self.pendente(n) and not i["epic"] and n not in filhas]
        print(f"tarefas soltas pendentes: {len(soltas)}")

    def arvore(self, raiz):
        """As tarefas (sem sub-issue) abaixo da issue."""
        folhas, restam, vistas = set(), [raiz], set()
        while restam:
            n = restam.pop()
            if n in self.issues and n not in vistas:
                vistas.add(n)
                restam += self.issues[n]["subs"]
                if not self.issues[n]["epic"]:
                    folhas.add(n)
        return folhas

    # comandos que gravam

    def exige_pendente(self, n):
        if n not in self.issues:
            encerra(1, f"#{n} não é issue deste repositório")
        if self.entregue(n):
            encerra(1, f"#{n} já foi entregue")
        if not self.issues[n]["aberta"]:
            encerra(1, f"#{n} está fechada")

    def escopo(self, escolhidas):
        for n in escolhidas:
            if n not in self.issues:
                encerra(1, f"#{n} não é issue deste repositório")
        self.reg["escopo"], self.reg["conhecidas"] = list(dict.fromkeys(escolhidas)), {}
        self.reg["criada"] = self.reg["criada"] or time.time()
        for n in escolhidas:
            self.conhece(n)

    def abriu(self, n, sessao):
        self.exige_pendente(n)
        tarefas = self.tarefas(self.reg["escopo"])
        if n not in tarefas:
            encerra(1, f"#{n} não está na fila; para entrar: inclui {n}")
        if tarefas[n]:
            encerra(1, f"#{n} é nova no #{tarefas[n]}; com o sim do dev: inclui {n}")
        if str(n) in self.reg["abertas"]:
            encerra(1, f"#{n} já tem sessão registrada; não abra outra")
        # a reserva vale entre as filas: duas não abrem a mesma tarefa, nem no mesmo instante
        with travado(self.registro.raiz / "reservas"):
            self.registro.le_vizinhas()
            if dona := self.de_outra(n):
                encerra(1, f"#{n} é da fila {dona}, que a abre; não abra outra sessão")
            self.reg["abertas"][str(n)] = sessao or ""
            grava_json(self.registro.arquivo, self.reg)

    def libera(self, n):
        self.exige_pendente(n)
        if pr := self.pr_aberta(n):
            encerra(1, f"#{n} tem PR aberta, não dá para liberar: {pr['url']}")
        if not self.andamento(n):
            encerra(1, f"#{n} não está em andamento")
        self.reg["abertas"].pop(str(n), None)
        soltas = self.branches(n)
        self.reg["liberadas"].setdefault(str(n), {}).update(soltas)
        nomes = list(dict.fromkeys(self.refs[ref][0] for ref in soltas))
        return f"liberada: #{n}" + (f" (branches mantidas: {', '.join(nomes)})" if nomes else "")

    def inclui(self, n):
        if n not in self.issues:
            encerra(1, f"#{n} não é issue deste repositório")
        trilha = self.caminho(self.reg["escopo"], n)
        if not trilha:
            self.exige_pendente(n)
            self.reg["escopo"].append(n)
        else:
            for pai, filha in zip(trilha, trilha[1:], strict=False):
                conhecidas = self.reg["conhecidas"].setdefault(str(pai), [])
                if filha not in conhecidas:
                    conhecidas.append(filha)
        self.conhece(n)

    def pedido(self, n):
        self.exige_pendente(n)
        if str(n) in self.reg["abertas"]:
            encerra(1, f"#{n} já tem sessão registrada; não abra outra")
        c = self.classifica()
        if n not in c.tarefas:
            encerra(1, f"#{n} não está na fila; para entrar: inclui {n}")
        if n not in c.prontas:
            encerra(1, f"#{n} não está pronta: {c.andando.get(n) or '; '.join(c.espera[n])}")
        raiz = git("rev-parse", "--show-toplevel") or "."
        guia = "docs/conventions/pr_guide.md"
        regras = f" ({guia})" if (Path(raiz) / guia).is_file() else ""
        depende = "".join(
            (" Já recebeu por merge a ponta da PR #%d (#%d): no corpo da PR diga de quais tarefas e PRs depende e "
             "que o merge vai na ordem, anterior primeiro." if i == 0 else " E a da PR #%d (#%d).")
            % (pr["number"], t) for i, (t, pr) in enumerate(self.anteriores(n)))
        return (f"/yuni:task {n}\n"
                f"Você já está num worktree próprio desta tarefa, criado da `origin/{self.base}` atualizada: crie "
                f"nele a branch. PR contra a `{self.base}`, com `Closes #{n}` e a seção `## Pendências`. Siga as "
                f"regras de PR do repositório{regras}.{depende}")


def achado(tarefas, linha, item=None):
    return SimpleNamespace(tarefas=tarefas, linha=linha, item=item)


def numero(texto):
    return int(texto.removeprefix("#"))


def positivo(texto):
    valor = int(texto)
    if valor < 1:
        raise argparse.ArgumentTypeError("o limite começa em 1")
    return valor


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    comum = argparse.ArgumentParser(add_help=False)
    # sem SUPPRESS, o padrão do subcomando apagaria o --base escrito antes dele
    comum.add_argument("--base", default=argparse.SUPPRESS)
    comum.add_argument("--queue", dest="fila", type=nome_de_fila, default=argparse.SUPPRESS)
    ap = argparse.ArgumentParser(parents=[comum])
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("epics", parents=[comum])
    p = sub.add_parser("escopo", parents=[comum])
    p.add_argument("issues", nargs="+", type=numero)
    p.add_argument("--limit", dest="limite", type=positivo)
    sub.add_parser("limite", parents=[comum]).add_argument("valor", type=positivo)
    p = sub.add_parser("abriu", parents=[comum])
    p.add_argument("issue", type=numero)
    p.add_argument("--session", dest="sessao")
    sub.add_parser("libera", parents=[comum]).add_argument("issue", type=numero)
    sub.add_parser("inclui", parents=[comum]).add_argument("issues", nargs="+", type=numero)
    sub.add_parser("pedido", parents=[comum]).add_argument("issue", type=numero)
    args = ap.parse_args()

    registro = Registro(getattr(args, "fila", None))
    if args.cmd == "limite":
        with registro.trava():
            registro.dados["limite"] = args.valor
        print(f"limite: {args.valor} sessões")
        return
    if args.cmd in ("abriu", "inclui", "pedido") and not registro.dados["escopo"]:
        encerra(1, "sem escopo gravado; comece por: fila.py escopo <epics ou tarefas>")
    informada = getattr(args, "base", None)
    # o escopo novo volta à base padrão; os outros comandos seguem a gravada com ele
    fila = Fila(informada or (None if args.cmd == "escopo" else registro.dados["base"]), registro)
    if args.cmd == "pedido":
        print(fila.pedido(args.issue))
    elif args.cmd == "abriu":
        with registro.trava():
            fila.abriu(args.issue, args.sessao)
        print(f"registrada: #{args.issue}")
    elif args.cmd == "libera":
        with registro.trava():
            texto = fila.libera(args.issue)
        print(texto)
    elif args.cmd == "inclui":
        with registro.trava():
            for n in args.issues:
                fila.inclui(n)
        print(f"na fila: {numeros(args.issues)}")
    elif args.cmd == "escopo":
        with registro.trava():
            fila.escopo(args.issues)
            registro.dados["limite"] = args.limite or registro.dados["limite"]
            registro.dados["base"] = informada or ""
        fila.estado()
    elif args.cmd is None and registro.dados["escopo"]:
        fila.estado()
    else:
        fila.epics()


if __name__ == "__main__":
    principal()
