"""Fila de tarefas: diz, sem gastar tokens de modelo, quais tarefas de um escopo podem começar.

  python fila.py                              estado do escopo gravado (sem escopo, os epics)
  python fila.py epics                        epics com pendência e quantas tarefas soltas
  python fila.py escopo <n>... [--limite K]   grava o escopo (epics, tarefas soltas, ou os dois)
  python fila.py limite <K>                   quantas sessões simultâneas (padrão 5)
  python fila.py abriu <n> [--sessao ID]      registra a sessão aberta para a tarefa
  python fila.py libera <n>                   solta a tarefa em andamento só por branch ou registro
  python fila.py inclui <n>...                põe na fila a sub-issue nova ou o bloqueio de fora
  python fila.py pedido <n>                   o pedido da sessão da tarefa
Aceita --base. Só lê o GitHub e o git (com `git fetch`) e só escreve o registro da fila, em
<pasta comum do git>/gateflow/fila.json. `libera` e `inclui` só com o sim do dev.
Código de saída 1: pedido recusado. 2: não deu para ler.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from checks import FORA_DO_TEXTO, NENHUMA, SECAO_DE_PENDENCIAS, TIPOS_DE_PENDENCIA, base_de, cita  # noqa: E402

LIMITE_PADRAO = 5
ESPERA_DO_CI = 600  # segundos depois do merge em que o CI ainda pode não ter aparecido
BASES = ("develop", "main", "master")
FECHA = re.compile(r"(?i)\b(?:closes|fixes|resolves) #(\d+)\b")
TRECHO_DE_CODIGO = re.compile(r"`[^`\n]*`")
ROTULOS = {"bloqueios": "Bloqueada por", "evitar": "Evitar ao mesmo tempo", "concluir": "Para concluir"}
# `- **Rótulo…:** valor`
LINHA_CANONICA = re.compile(r"[-*+] \*\*[^*]+?(?::\*\*|\*\*:)(.*)")
NOVO_BLOCO = re.compile(r"(?:[-*+]|\d+\.)\s|#{1,6}\s|\||<")
NADA = re.compile(r"(?i)(?:nada|nenhuma|nenhum)(?:, pode começar já)?")
LISTA = re.compile(r"#\d+(?:(?:\s*[,;]\s*(?:e\s+)?|\s+e\s+)#\d+)*")
CAIXA_ABERTA = re.compile(r"\s*(?:[-*+]|\d+\.)\s*\[ ?\]\s*(.*)")
ITEM = re.compile(rf"(?i)({TIPOS_DE_PENDENCIA}) · (agente|dev) · (.+)")

CONSULTA_ISSUES = """query($owner: String!, $name: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    nameWithOwner
    pagina: issues(first: 50, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes { number title state url body
        subIssues(first: 100) { nodes { number repository { nameWithOwner } } }
        blockedBy(first: 50) { nodes { number repository { nameWithOwner } } } }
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


def corta(texto, limite):
    texto = "".join(c for c in texto if c.isprintable()).strip()
    return texto if len(texto) <= limite else texto[:limite - 1] + "…"


def numeros(lista):
    return ", ".join(f"#{n}" for n in lista)


def dependencia(corpo, rotulo):
    """Os números da linha; [] sem linha ou com "nada"; None quando não dá para ler sem ambiguidade."""
    linhas = FORA_DO_TEXTO.sub("", corpo).split("\n")
    candidata = re.compile(rf"(?i)\s*(?:[-*+]\s+)?(?:\*\*\s*)?{rotulo}\b")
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


class Registro:
    """O que a fila precisa lembrar entre um chat e outro. Fica fora do versionamento."""

    def __init__(self):
        comum = git("rev-parse", "--path-format=absolute", "--git-common-dir")
        if not comum:
            encerra(2, "rode dentro do repositório da tarefa")
        self.arquivo = Path(comum) / "gateflow" / "fila.json"
        self.dados = {"escopo": [], "conhecidas": {}, "limite": LIMITE_PADRAO, "abertas": {}, "liberadas": {}}
        if not self.arquivo.exists():
            return
        try:
            lido = json.loads(self.arquivo.read_text(encoding="utf-8"))
            if any(not isinstance(lido[chave], type(valor)) for chave, valor in self.dados.items()):
                raise ValueError
        except (OSError, ValueError, KeyError, TypeError):
            encerra(2, f"registro da fila ilegível: {self.arquivo} (conserte ou apague o arquivo)")
        self.dados = lido

    def grava(self):
        self.arquivo.parent.mkdir(parents=True, exist_ok=True)
        novo = self.arquivo.with_suffix(".novo")
        novo.write_text(json.dumps(self.dados, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(novo, self.arquivo)


class Fila:
    def __init__(self, base, registro):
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
            daqui = {campo: [v["number"] for v in no[campo]["nodes"]
                             if v["repository"]["nameWithOwner"] == repositorio]
                     for campo in ("subIssues", "blockedBy")}
            self.issues[no["number"]] = {
                "titulo": no["title"], "aberta": no["state"] == "OPEN", "url": no["url"],
                "corpo": normaliza(no["body"]), "subs": daqui["subIssues"], "nativos": daqui["blockedBy"]}
        self.prs = [no for _, no in paginas(CONSULTA_PRS)]
        self.mergeadas = sorted((p for p in self.prs if p["state"] == "MERGED" and p["baseRefName"] == self.base),
                                key=lambda p: p["mergedAt"])
        self.entregas = {}
        for p in self.mergeadas:
            for n in self.fechadas_por(p):
                self.entregas.setdefault(n, []).append(p)
        self.refs = {}
        formato = "--format=%(refname)%09%(objectname)%09%(symref)"
        for linha in (git("for-each-ref", formato, "refs/heads", "refs/remotes/origin") or "").splitlines():
            ref, sha, *simbolica = linha.split("\t")
            nome = ref.removeprefix("refs/heads/").removeprefix("refs/remotes/origin/")
            if not any(simbolica) and nome not in (*BASES, self.base):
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

    def pr_aberta(self, n):
        return next((p for p in self.prs if p["state"] == "OPEN"
                     and (n in self.fechadas_por(p) or cita(n, p["headRefName"]))), None)

    def branches(self, n):
        """As branches da tarefa que valem: a liberada só volta quando a ponta muda."""
        soltas = self.reg["liberadas"].get(str(n), {})
        return {ref: sha for ref, (nome, sha) in self.refs.items() if cita(n, nome) and soltas.get(ref) != sha}

    def andamento(self, n):
        if not self.pendente(n):
            return None
        sinais = []
        if pr := self.pr_aberta(n):
            sinais.append(f"PR {pr['url']}")
        if str(n) in self.reg["abertas"]:
            sessao = self.reg["abertas"][str(n)]
            sinais.append(f"sessão {sessao}" if sessao else "sessão aberta pela fila")
        if not pr and (nomes := list(dict.fromkeys(self.refs[ref][0] for ref in self.branches(n)))):
            sinais.append(f"branch {nomes[0]}" + (f" e mais {len(nomes) - 1}" if len(nomes) > 1 else ""))
        return "; ".join(sinais) or None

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
        return (meus | deles) - {n}

    # escopo

    def tarefas(self, raizes):
        """{tarefa: epic em que é nova, ou None}: o epic se abre nas sub-issues e não é tarefa."""
        achadas, vistas = {}, set()

        def desce(n, nova_em):
            if n not in self.issues or (n, nova_em) in vistas:
                return
            vistas.add((n, nova_em))
            subs = self.issues[n]["subs"]
            if not subs:
                if n not in achadas or nova_em is None:
                    achadas[n] = nova_em
                return
            conhecidas = self.reg["conhecidas"].get(str(n), [])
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
        motivos += [f'linha "{ROTULOS[chave]}" ilegível: {self.issues[n]["url"]}'
                    for chave in ("bloqueios", "evitar") if self.dependencias(n)[chave] is None]
        na_fila = []
        for b in self.bloqueios(n):
            if self.entregue(b):
                continue
            if b not in self.issues:
                motivos.append(f"espera #{b}, que não é issue deste repositório")
            elif not self.issues[b]["aberta"]:
                motivos.append(f"#{b} fechada sem PR mergeada na {self.base}: {self.issues[b]['url']}")
            elif b in fila:
                na_fila.append(b)
            else:
                motivos.append(f"esperando #{b}, fora da fila")
        if na_fila:
            motivos.append(f"espera {numeros(na_fila)}")
        if juntas := sorted(c for c in self.conflitos(n) if self.andamento(c)):
            motivos.append(f"evitar junto de {numeros(juntas)}, em andamento")
        return motivos

    def prioridade(self, pendentes):
        saiu = set(self.fechadas_por(self.mergeadas[-1])) if self.mergeadas else set()

        def chave(n):
            concluir = self.dependencias(n)["concluir"]
            pronta_para_concluir = concluir is not None and all(self.entregue(c) for c in concluir)
            destrava = sum(n in self.bloqueios(m) for m in pendentes) if pronta_para_concluir else 0
            return (not saiu.intersection(self.bloqueios(n)), -destrava, n)

        return chave

    # depois do merge

    def depois_do_merge(self, entregues):
        """[(tarefas, linha)] do que ficou aberto nas entregas, e se a base não tem CI."""
        prs = {}
        for n in entregues:
            for p in self.entregas[n]:
                prs.setdefault(p["number"], (p, []))[1].append(n)
        tem_ci = any((p["mergeCommit"] or {}).get("statusCheckRollup") for p in self.mergeadas)
        achados = []
        for numero, (pr, tarefas) in sorted(prs.items()):
            quem = numeros(tarefas)
            # o CI que vale é o do último merge de cada tarefa
            if any(self.entregas[n][-1]["number"] == numero for n in tarefas):
                achados += [(tarefas, linha) for linha in self.ci(pr, quem, tem_ci)]
            achados += [(tarefas, linha) for linha in self.caixas(pr, quem)]
        achados += self.commits_de_fora(prs)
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
            for ref, (nome, _) in self.refs.items():
                if nome != cabeca:
                    continue
                # o que a PR levou não conta, mesmo com merge por squash: o limite é a ponta mergeada
                limite = next(([p["headRefOid"]] for p in reversed(self.mergeadas) if p["headRefName"] == cabeca
                               and git("merge-base", "--is-ancestor", p["headRefOid"], ref) is not None), [])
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

    def caixas(self, pr, quem):
        limpo = FORA_DO_TEXTO.sub("", normaliza(pr["body"]))
        linhas = []
        for secao in SECAO_DE_PENDENCIAS.findall(limpo):
            for linha in secao.split("\n"):
                caixa = CAIXA_ABERTA.fullmatch(linha.rstrip())
                if not caixa or NENHUMA.match(caixa[1]):
                    continue
                item = ITEM.fullmatch(caixa[1])
                texto = f"{item[1].lower()} · {quem} · {item[2].lower()} · {corta(item[3], 150)}" if item \
                    else f"sem tipo · {quem} · {corta(caixa[1], 150)}"
                espera = "".join(self.situa_espera(int(n)) for n in re.findall(r"depois de #(\d+)", caixa[1]))
                linhas.append(f"{texto}{espera} · {pr['url']}")
        return linhas

    def situa_espera(self, n):
        if self.entregue(n) or any(p["number"] == n and p["state"] == "MERGED" for p in self.prs):
            return f" · espera cumprida (#{n})"
        if n in self.issues and not self.issues[n]["aberta"]:
            return f" · #{n} fechada sem entrega"
        return ""

    # saídas

    def titulo(self, n):
        return corta(self.issues[n]["titulo"], 60)

    def estado(self):
        escopo, limite = self.reg["escopo"], self.reg["limite"]
        tarefas = self.tarefas(escopo)
        pendentes = [n for n in sorted(tarefas) if self.pendente(n)]
        entregues = [n for n in sorted(tarefas) if self.entregue(n)]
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
        print(f"Fila de {numeros(escopo)} · base {self.base} · {len(ocupadas)} de {limite} em andamento")
        for n in prontas:
            print(f"pronta #{n} · {self.titulo(n)}")
        for n, sinal in andando.items():
            print(f"em andamento #{n} · {sinal} · {self.titulo(n)}")
        for n in sorted(espera):
            print(f"esperando #{n} · {'; '.join(espera[n])} · {self.titulo(n)}")
        achados, sem_ci = self.depois_do_merge(entregues)
        devendo = [n for n in entregues if any(n in tarefas_do_achado for tarefas_do_achado, _ in achados)]
        concluidas = [n for n in entregues if n not in devendo]
        partes = [f"{rotulo} {numeros(lista)}" for rotulo, lista in
                  (("com pendência", devendo), ("concluídas", concluidas)) if lista]
        if partes:
            print(f"entregues: {'; '.join(partes)}")
        if sem_ci:
            print(f"sem CI na {self.base}: nenhum merge tem conferência para ler")
        for _, linha in achados:
            print(f"pendência: {linha}")
        if not pendentes and not achados:
            print("Fila concluída: nada pendente.")

    def epics(self):
        filhas = {s for i in self.issues.values() for s in i["subs"]}
        print("Epics com pendência (grave o escopo com: fila.py escopo <epics ou tarefas>)")
        algum = False
        for n, issue in sorted(self.issues.items()):
            if not issue["subs"] or n in filhas:
                continue
            # aqui nenhuma é "nova": o epic ainda não está em fila nenhuma
            tarefas = self.arvore(n)
            pendentes = [t for t in tarefas if self.pendente(t)]
            if pendentes:
                prontas = [t for t in pendentes if not self.andamento(t) and not self.motivos(t, tarefas, None)]
                algum = True
                print(f"#{n} · {len(pendentes)} pendentes, {len(prontas)} prontas · {self.titulo(n)}")
        if not algum:
            print("nenhum")
        soltas = [n for n, i in self.issues.items() if self.pendente(n) and not i["subs"] and n not in filhas]
        print(f"tarefas soltas pendentes: {len(soltas)}")

    def arvore(self, raiz):
        """As tarefas (sem sub-issue) abaixo da issue."""
        folhas, restam, vistas = set(), [raiz], set()
        while restam:
            n = restam.pop()
            if n in self.issues and n not in vistas:
                vistas.add(n)
                restam += self.issues[n]["subs"]
                if not self.issues[n]["subs"]:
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
        self.reg["abertas"][str(n)] = sessao or ""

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
        raiz = git("rev-parse", "--show-toplevel") or "."
        guia = "docs/conventions/pr_guide.md"
        regras = f" ({guia})" if (Path(raiz) / guia).is_file() else ""
        return (f"/gateflow:start {n}\n"
                f"Parta da `origin/{self.base}` atualizada, num worktree próprio. PR contra a `{self.base}`, "
                f"com `Closes #{n}` e a seção `## Pendências`. Siga as regras de PR do repositório{regras}.")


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
    ap = argparse.ArgumentParser(parents=[comum])
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("epics", parents=[comum])
    p = sub.add_parser("escopo", parents=[comum])
    p.add_argument("issues", nargs="+", type=numero)
    p.add_argument("--limite", type=positivo)
    sub.add_parser("limite", parents=[comum]).add_argument("valor", type=positivo)
    p = sub.add_parser("abriu", parents=[comum])
    p.add_argument("issue", type=numero)
    p.add_argument("--sessao")
    sub.add_parser("libera", parents=[comum]).add_argument("issue", type=numero)
    sub.add_parser("inclui", parents=[comum]).add_argument("issues", nargs="+", type=numero)
    sub.add_parser("pedido", parents=[comum]).add_argument("issue", type=numero)
    args = ap.parse_args()

    registro = Registro()
    if args.cmd == "limite":
        registro.dados["limite"] = args.valor
        registro.grava()
        print(f"limite: {args.valor} sessões")
        return
    if args.cmd in ("abriu", "inclui") and not registro.dados["escopo"]:
        encerra(1, "sem escopo gravado; comece por: fila.py escopo <epics ou tarefas>")
    fila = Fila(getattr(args, "base", None), registro)
    if args.cmd == "pedido":
        print(fila.pedido(args.issue))
    elif args.cmd == "abriu":
        fila.abriu(args.issue, args.sessao)
        registro.grava()
        print(f"registrada: #{args.issue}")
    elif args.cmd == "libera":
        texto = fila.libera(args.issue)
        registro.grava()
        print(texto)
    elif args.cmd == "inclui":
        for n in args.issues:
            fila.inclui(n)
        registro.grava()
        print(f"na fila: {numeros(args.issues)}")
    elif args.cmd == "escopo":
        fila.escopo(args.issues)
        registro.dados["limite"] = args.limite or registro.dados["limite"]
        registro.grava()
        fila.estado()
    elif args.cmd is None and registro.dados["escopo"]:
        fila.estado()
    else:
        fila.epics()


if __name__ == "__main__":
    principal()
