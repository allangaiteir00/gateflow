"""Histórico por tarefa: tamanho, tempo, custo e modelo, para servir de base a estimativas. Fica só na máquina, em
~/.yuni/historico.jsonl, uma linha JSON por tarefa (projeto e branch); a mesma tarefa substitui a linha.

  python historico.py [--project PASTA] [--base REF]
O comando preenche o histórico com as tarefas já entregues: cada merge de PR na base (`Merge pull request #N from
dono/branch`, pelo primeiro pai; a base é a develop, a main ou a master, a do remoto antes). O `evaluate.py --salva`
de uma branch grava a mesma linha, com a tarefa entregue ou não.
Tamanho: linhas adicionadas e removidas e arquivos, separados em código, teste e texto, pelo caminho do arquivo.
Evidência (pasta `evidencia`, `evidencias` ou `evidencia-<n>`) fica de fora, só com a contagem dos arquivos. Teste é
o que está em pasta `test`, `tests` ou `__tests__`, ou tem nome `test_*`, `teste-*`, `*_test.*`, `*.test.*` ou
`*.spec.*`; texto é `.md`, `.mdx`, `.txt`, `.rst` e `.adoc` fora de pasta de teste; o resto é código. Arquivo
binário conta como arquivo, sem linhas. Com merge, é o diff dele contra o primeiro pai (`origem` `merge`; mais de um merge da mesma branch soma);
sem merge, o da ponta da branch contra o ponto em que ela saiu da base (`origem` `branch`). Merge por squash ou
avanço direto não é reconhecido.
Tempo ativo, espera do dev, custo, modelos e versão do plugin vêm do evaluate.py: da linha de branch que já existe no
~/.yuni/evaluations.jsonl (medida quando a transcrição estava inteira) ou, sem ela, de uma avaliação feita agora.
O recorte é o da branch: entra o planejamento feito na conversa da tarefa, antes de a branch existir; ficam de fora a
coordenação da fila (a conversa que abriu as tarefas; `evaluate.py --wave`) e o planejamento feito em conversa que
passou por outra branch de entrega.
Epic é a issue pai no GitHub da issue cujo número abre o nome da branch (`feat/12-...`); é a única consulta à rede,
e só acontece com esse número e com o remoto `origin`.
Sem dado não é zero: o campo fica `null` e o grupo entra em `nao_medido` (`tamanho`, sem merge nem branch no
repositório; `consumo`, sem transcrição; `epic`, sem resposta do GitHub). O grupo que a tarefa já tinha medido
e a nova medida não achou continua como estava. Rodado de novo, o comando pula a tarefa que
já está no histórico pelo merge.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dados as _nome_antigo  # noqa: E402, F401  (dados e variáveis do nome antigo)

AQUI = Path(__file__).resolve().parent
BASES = ("develop", "main", "master")
MERGE = re.compile(r"Merge pull request #(\d+) from [^/\s]+/(\S+)")
ISSUE = re.compile(r"(?:[^/]+/)?(\d+)-")
EVIDENCIA = re.compile(r"(?:^|/)evidencias?(?:-[^/]+)?/", re.I)
PASTA_DE_TESTE = re.compile(r"(?:^|/)(?:tests?|__tests__)/", re.I)
NOME_DE_TESTE = re.compile(r"(?:^|/)(?:test|teste)[-_.][^/]*$|[-_.](?:test|teste|spec)\.[^./]+$", re.I)
TEXTO = (".md", ".mdx", ".txt", ".rst", ".adoc")
MEDIDAS = ("codigo", "teste", "texto")
NOMES = {"codigo": "código", "teste": "teste", "texto": "texto"}
EPIC = "query($owner:String!,$name:String!,$n:Int!){repository(owner:$owner,name:$name){issue(number:$n){parent{number}}}}"
# os campos de cada grupo que pode ficar sem medida
GRUPOS = {"tamanho": ("tamanho", "datas", "prs"), "epic": ("epic",),
          "consumo": ("ativo_min", "espera_dev_min", "corrido_min", "usd", "modelos", "versoes_plugin", "avaliado_em")}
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
# segundos de cada avaliação que o preenchimento roda
PRAZO = 300
FORA = ("Fora do recorte por branch: a coordenação da fila (a conversa que abriu as tarefas; meça com "
        "`evaluate.py --wave`) e o planejamento feito em conversa que passou por outra branch de entrega.")


def arquivo():
    return Path.home() / ".yuni/historico.jsonl"


def git(raiz, *args):
    """A saída do comando, ou None quando ele falha."""
    try:
        # fsmonitor é um programa que a configuração do repositório mandaria rodar
        r = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(raiz), *args], capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout if r.returncode == 0 else None


def projeto(pasta):
    """A pasta como o evaluate.py a escreve na chave do registro (`pasta`, lá)."""
    c = re.sub(r"/\.claude/worktrees/.*$", "", str(pasta).replace("\\", "/")).rstrip("/")
    return c.casefold() if re.match(r"[A-Za-z]:", c) else c


def familia(modelo):
    """A chave do modelo na tabela de preço, ou None sem preço conhecido."""
    return next((k for k in PRECO if re.search(k + SEM_OUTRA_VERSAO, str(modelo))), None)


def modelo_principal(modelos):
    """O modelo que conduziu a tarefa: o de maior preço de saída entre os dela (os outros são de subagente)."""
    conhecidas = sorted({f for f in map(familia, modelos or []) if f}, key=lambda f: (-PRECO[f][1], f))
    return conhecidas[0] if conhecidas else None


def le_linhas(destino):
    """Os registros legíveis de um arquivo de uma linha JSON por registro."""
    try:
        linhas = destino.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    lidas = []
    for linha in linhas:
        try:
            r = json.loads(linha)
        except ValueError:
            continue
        if isinstance(r, dict):
            lidas.append(r)
    return lidas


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


def existe(raiz, ref):
    return bool(git(raiz, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}"))


def base_de(raiz, pedida=None):
    refs = [pedida] if pedida else [f"refs/{onde}/{b}" for onde in ("remotes/origin", "heads") for b in BASES]
    return next((r for r in refs if existe(raiz, r)), None)


def entregas(raiz, base):
    """{branch: [(commit do merge, PR, data)]} dos merges de PR na base, do mais novo ao mais antigo."""
    achadas = {}
    for linha in (git(raiz, "log", "--first-parent", "--merges", "--format=%H%x09%cI%x09%s", base) or "").splitlines():
        commit, quando, assunto = linha.split("\t", 2)
        # merge de uma base na outra (a main de volta na develop) não é tarefa
        if (m := MERGE.fullmatch(assunto.strip())) and m[2] not in BASES:
            achadas.setdefault(m[2], []).append((commit, int(m[1]), quando))
    return achadas


def trechos(raiz, branch, base, merges):
    """(origem, [(de, até)]) do que a tarefa mudou, ou None sem merge nem branch que o mostre."""
    if merges:
        return "merge", [(f"{commit}^1", commit) for commit, _, _ in merges]
    ponta = next((r for r in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}") if existe(raiz, r)), None)
    if not (base and ponta):
        return None
    comum = (git(raiz, "merge-base", base, ponta) or "").strip()
    fim = (git(raiz, "rev-parse", ponta) or "").strip()
    # a ponta já está na base sem merge reconhecido (squash, avanço direto): não há diff que seja o da tarefa
    if not (comum and fim) or comum == fim:
        return None
    return "branch", [(comum, fim)]


def classe(caminho):
    if EVIDENCIA.search(caminho):
        return "evidencia"
    if PASTA_DE_TESTE.search(caminho):
        return "teste"
    # o texto com nome de teste (`docs/test-plan.md`) é texto
    if caminho.lower().endswith(TEXTO):
        return "texto"
    return "teste" if NOME_DE_TESTE.search(caminho) else "codigo"


def tamanho(raiz, trecho):
    if not trecho:
        return None
    origem, pares = trecho
    contas = {c: {"caminhos": set(), "binarios": set(), "adicionadas": 0, "removidas": 0}
              for c in (*MEDIDAS, "evidencia")}
    for de, ate in pares:
        saida = git(raiz, "diff", "--numstat", "-z", "--no-renames", de, ate)
        if saida is None:
            return None
        for item in filter(None, saida.split("\0")):
            mais, menos, caminho = item.split("\t", 2)
            conta = contas[classe(caminho)]
            conta["caminhos"].add(caminho)
            if mais == "-":
                conta["binarios"].add(caminho)
            else:
                conta["adicionadas"] += int(mais)
                conta["removidas"] += int(menos)
    medido = {c: {"arquivos": len(contas[c]["caminhos"]), "adicionadas": contas[c]["adicionadas"],
                  "removidas": contas[c]["removidas"]} for c in MEDIDAS}
    return {"origem": origem, "commits": [ate for _, ate in pares],
            "arquivos": sum(m["arquivos"] for m in medido.values()),
            "binarios": sum(len(contas[c]["binarios"]) for c in MEDIDAS), **medido,
            "evidencia_arquivos": len(contas["evidencia"]["caminhos"])}


def datas(raiz, trecho, merges):
    horas = []
    for de, ate in trecho[1] if trecho else []:
        for linha in (git(raiz, "log", "--no-merges", "--format=%aI", f"{de}..{ate}") or "").split():
            try:
                horas.append((datetime.fromisoformat(linha), linha))
            except ValueError:
                pass
    return {"primeiro_commit": min(horas)[1] if horas else None, "ultimo_commit": max(horas)[1] if horas else None,
            "merge": merges[0][2] if merges else None}


def epic_da(raiz, issue):
    """(mediu, número do epic ou None). Sem issue ou sem remoto não há epic, nem consulta."""
    if not (issue and (git(raiz, "remote", "get-url", "origin") or "").strip()):
        return True, None
    try:
        r = subprocess.run(["gh", "api", "graphql", "-F", "owner={owner}", "-F", "name={repo}", "-F", f"n={issue}",
                            "-f", f"query={EPIC}"], cwd=raiz, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
        pai = json.loads(r.stdout)["data"]["repository"]["issue"]["parent"]
        return True, pai["number"] if pai else None
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return False, None


def registra(raiz, branch, avaliacao, base=None, merges=None):
    """Grava a linha da tarefa e a devolve. `avaliacao` é o registro do evaluate.py, ou None sem transcrição."""
    base = base_de(raiz, base)
    if merges is None:
        merges = entregas(raiz, base).get(branch, []) if base else []
    trecho = trechos(raiz, branch, base, merges)
    medido = tamanho(raiz, trecho)
    issue = int(m[1]) if (m := ISSUE.match(branch)) else None
    com_epic, epic = epic_da(raiz, issue)
    avaliacao = avaliacao or {}
    total = avaliacao.get("total") or {}
    faltas = [nome for nome, falta in (("tamanho", medido is None), ("consumo", total.get("usd") is None),
                                       ("epic", not com_epic)) if falta]
    linha = {
        "formato": 1,
        "chave": f"{projeto(raiz)}|{branch}",
        "projeto": projeto(raiz),
        "branch": branch,
        "issue": issue,
        "prs": sorted(pr for _, pr, _ in merges),
        "epic": epic,
        "tamanho": medido,
        "ativo_min": total.get("ativo_min"),
        "espera_dev_min": total.get("espera_dev_min"),
        "corrido_min": avaliacao.get("corrido_min"),
        "usd": total.get("usd"),
        "modelos": avaliacao.get("modelos"),
        "versoes_plugin": avaliacao.get("versoes_plugin"),
        "datas": datas(raiz, trecho if medido else None, merges),
        "avaliado_em": avaliacao.get("avaliado_em"),
        "gravado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
        "nao_medido": faltas,
    }
    destino = arquivo()
    mantem(linha, next((x for x in le_linhas(destino) if x.get("chave") == linha["chave"]), None))
    destino.parent.mkdir(parents=True, exist_ok=True)
    grava_registro(destino, linha)
    return linha


def mantem(linha, antiga):
    """O grupo que agora ficou sem medida e a linha antiga da tarefa tinha continua com o que ela tinha."""
    if not antiga:
        return
    velhas = antiga.get("nao_medido", [])
    for grupo, campos in GRUPOS.items():
        if grupo in linha["nao_medido"] and grupo not in velhas and all(c in antiga for c in campos):
            linha.update({c: antiga[c] for c in campos})
            linha["nao_medido"].remove(grupo)


def resumo(linha):
    """A tarefa em uma linha, para o relatório."""
    medido = linha["tamanho"]
    partes = [" · ".join(f"{NOMES[c]} +{medido[c]['adicionadas']} −{medido[c]['removidas']}" for c in MEDIDAS)
              + f", {medido['arquivos']} arquivo(s), pelo diff d{'o merge' if medido['origem'] == 'merge' else 'a branch'}"
              if medido else "tamanho não medido"]
    partes.append(f"US$ {linha['usd']:.2f}, {linha['ativo_min'] or 0:.0f} min ativos" if linha["usd"] is not None
                  else "consumo não medido")
    if "epic" in linha["nao_medido"]:
        partes.append("epic não medido")
    elif linha["epic"]:
        partes.append(f"epic #{linha['epic']}")
    return f"{linha['branch']}: " + "; ".join(partes)


def avaliacoes(nome):
    """{branch: registro} das linhas de branch do evaluations.jsonl só deste projeto e sem corte; vale a última."""
    feitas = {}
    for r in le_linhas(arquivo().with_name("evaluations.jsonl")):
        partes = str(r.get("chave")).split("|")
        if r.get("tipo") == "branch" and len(partes) == 4 and partes[3] == nome:
            feitas[partes[0]] = r
    return feitas


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", dest="projeto", default=".")
    ap.add_argument("--base")
    a = ap.parse_args()
    listadas = [x[9:] for x in (git(a.projeto, "worktree", "list", "--porcelain") or "").splitlines()
                if x.startswith("worktree ") and "/.git/" not in x]
    if not listadas:
        sys.exit("fora de um repositório: informe --project")
    raiz, nome = listadas[0], projeto(listadas[0])
    base = base_de(raiz, a.base)
    if not base:
        sys.exit("não achei a branch base; informe --base")
    todas = entregas(raiz, base)
    conta = dict.fromkeys(("gravadas", "puladas", "sem_consumo", "sem_tamanho"), 0)
    print(f"Histórico de tarefas: {arquivo()}")
    for branch, merges in todas.items():
        def feita(branch=branch):
            return next((x for x in le_linhas(arquivo()) if x.get("chave") == f"{nome}|{branch}"
                         and (x.get("tamanho") or {}).get("origem") == "merge"), None)

        linha = feita()
        if linha and "epic" not in linha.get("nao_medido", []):
            conta["puladas"] += 1
            continue
        avaliacao = avaliacoes(nome).get(branch)
        # com a linha do merge só falta o epic: a consulta se repete, a avaliação não
        if not (avaliacao or linha):
            try:
                # sem linha no evaluations.jsonl: avalia agora; com transcrição, o próprio evaluate grava o histórico
                subprocess.run([sys.executable, str(AQUI / "evaluate.py"), f"--branch={branch}", f"--project={raiz}",
                                "--salva"], cwd=AQUI, timeout=PRAZO, stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError):
                pass
            avaliacao = avaliacoes(nome).get(branch)
            feito = feita()
            linha = feito if feito and "epic" not in feito.get("nao_medido", []) else None
        else:
            linha = None
        linha = linha or registra(raiz, branch, avaliacao, base, merges)
        conta["gravadas"] += 1
        conta["sem_consumo"] += "consumo" in linha["nao_medido"]
        conta["sem_tamanho"] += "tamanho" in linha["nao_medido"]
        print(f"- {resumo(linha)}")
    print(f"Entregues na base: {len(todas)} | gravadas agora: {conta['gravadas']} | já no histórico: {conta['puladas']}"
          f" | sem consumo (transcrição ausente): {conta['sem_consumo']} | sem tamanho: {conta['sem_tamanho']}")
    print(FORA)


if __name__ == "__main__":
    principal()
