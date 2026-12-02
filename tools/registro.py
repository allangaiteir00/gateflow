"""Registra em issues do repositório do plugin os sinais de problema que o evaluate.py salvou.

  python registro.py [--recorte <avaliado_em>] [--etiqueta <sinal>=confirmado|a-validar]...

Só age na máquina de quem mantém o plugin: precisa de ~/.gateflow/registro.json com
{"repositorio": "<dono>/<nome>"}. Sem o arquivo, que é o padrão de quem instala, não chama o gh nem para ler.
Lê em ~/.gateflow/evaluations.jsonl o recorte com esse `avaliado_em` (sem a opção, o último) e, para cada sinal
disparado que está no catálogo do sinais.py:
- sinal que já tem issue (título `[sinal] <id> · …`, aberta ou fechada): a ocorrência entra como comentário, sem
  reabrir; ocorrência que já está lá não repete nada;
- sinal novo sem regra no catálogo: issue com a etiqueta `a validar`;
- sinal novo com regra: espera a classificação (`--etiqueta`); `confirmado` pede evidência verificável e a regra.
No máximo LIMITE issues novas por recorte; o excedente só aparece na saída.
A issue e o comentário são montados aqui, só com o identificador, os textos do catálogo, números inteiros de nome
conhecido, versões do plugin no formato X.Y.Z e a marca da ocorrência. A marca é um resumo, com um sal que só existe
nesta máquina, da chave do recorte e do sinal: não traz nem deixa descobrir projeto, branch ou conversa.
Falha do gh (sem rede, sem permissão, sem o programa) não é erro: a ocorrência fica em `pendentes` de
~/.gateflow/registro-estado.json e é tentada na rodada seguinte, como a que espera classificação. O estado guarda
também o número da issue de cada sinal, porque a busca do GitHub demora a enxergar issue recém-criada.
A saída só é 1 com `--etiqueta` mal escrita.
"""

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sinais import CATALOGO, NUMEROS_GERAIS  # noqa: E402

LIMITE = 2
ETIQUETAS = {
    "confirmado": ("0E8A16", "Sinal com evidência conferida e regra escrita: pode virar tarefa de correção"),
    "a validar": ("FBCA04", "Sinal a validar: suspeita, causa desconhecida ou ideia de melhoria"),
}
FECHO = {
    "confirmado": "Quem registrou conferiu a evidência na própria máquina e há regra escrita: pode virar tarefa de "
                  "correção. Corrigir depende de quem mantém o plugin.",
    "a validar": "Falta validar antes de virar tarefa de correção: siga o passo acima. Repetição aumenta a "
                 "prioridade, mas não confirma causa nem solução.",
}
MARCA = re.compile(r"[0-9a-f]{12}")
NO_TEXTO = re.compile(r"Ocorrência `([0-9a-f]{12})`")
VERSAO = re.compile(r"\d+\.\d+\.\d+")
REPOSITORIO = re.compile(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+")


class SemGitHub(Exception):
    pass


def pasta():
    return Path.home() / ".gateflow"


def le_json(arquivo):
    try:
        return json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def repositorio():
    """O repositório que recebe as issues, ou None com o registro desligado."""
    dados = le_json(pasta() / "registro.json")
    nome = dados.get("repositorio") if isinstance(dados, dict) else None
    return nome if isinstance(nome, str) and REPOSITORIO.fullmatch(nome) else None


def le_estado():
    dados = le_json(pasta() / "registro-estado.json")
    dados = dados if isinstance(dados, dict) else {}
    sal = dados.get("sal")
    novas = dados.get("novas")
    pendentes = dados.get("pendentes")
    issues = dados.get("issues")
    return {"sal": sal if isinstance(sal, str) and sal else secrets.token_hex(16),
            "novas": {k: v for k, v in novas.items() if type(v) is int} if isinstance(novas, dict) else {},
            "issues": {k: v for k, v in issues.items() if k in CATALOGO and type(v) is int}
            if isinstance(issues, dict) else {},
            "pendentes": [p for p in pendentes if valida(p)] if isinstance(pendentes, list) else []}


def grava_estado(estado):
    destino = pasta() / "registro-estado.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_name(f"{destino.name}.{os.getpid()}.tmp")
    temporario.write_text(json.dumps(estado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(temporario, destino)


def valida(ocorrencia):
    """Ocorrência lida do disco: só passa a que tem sinal do catálogo e marcas no formato."""
    return (isinstance(ocorrencia, dict) and ocorrencia.get("sinal") in CATALOGO
            and all(isinstance(ocorrencia.get(k), str) and MARCA.fullmatch(ocorrencia[k])
                    for k in ("ocorrencia", "recorte")))


def marca(sal, *partes):
    return hashlib.sha256("\0".join((sal, *partes)).encode("utf-8")).hexdigest()[:12]


def le_recorte(quando):
    arquivo = pasta() / "evaluations.jsonl"
    linhas = arquivo.read_text(encoding="utf-8").splitlines() if arquivo.is_file() else []
    for linha in reversed(linhas):
        try:
            registro = json.loads(linha)
        except ValueError:
            continue
        if isinstance(registro, dict) and (quando is None or registro.get("avaliado_em") == quando):
            return registro
    return None


def ocorrencias_do(registro, sal):
    chave = str(registro.get("chave"))
    sinais = registro.get("sinais")
    for item in sinais if isinstance(sinais, list) else []:
        if not isinstance(item, dict) or item.get("estado") != "disparado" or item.get("id") not in CATALOGO:
            continue
        yield {"sinal": item["id"], "ocorrencia": marca(sal, chave, item["id"]), "recorte": marca(sal, chave),
               "numeros": item.get("numeros"), "versoes": item.get("versoes_plugin")}


def medida(ocorrencia):
    """O que da ocorrência pode sair da máquina: versões X.Y.Z e números inteiros de nome conhecido."""
    versoes = ocorrencia.get("versoes")
    versoes = sorted({v for v in versoes if isinstance(v, str) and VERSAO.fullmatch(v)}) \
        if isinstance(versoes, list) else []
    numeros = ocorrencia.get("numeros")
    numeros = numeros if isinstance(numeros, dict) else {}
    nomes = (*CATALOGO[ocorrencia["sinal"]]["numeros"], *NUMEROS_GERAIS)
    contas = [f"{nome} {numeros[nome]}" for nome in nomes if type(numeros.get(nome)) is int]
    return f"plugin {', '.join(versoes) or 'de versão desconhecida'} · {', '.join(contas) or 'sem números'}"


def titulo(ident):
    return f"[sinal] {ident} · {CATALOGO[ident]['tipo']}"


def corpo(ocorrencia, etiqueta):
    item = CATALOGO[ocorrencia["sinal"]]
    return "\n".join((
        f"Sinal `{ocorrencia['sinal']}` ({item['tipo']}), apontado pelo `evaluate` e registrado por "
        f"`tools/registro.py`. Classificação: **{etiqueta}**.",
        "",
        f"- Condição: {item['condicao']}",
        f"- Arquivo do plugin: `{item['arquivo']}`",
        f"- Regra: {item['regra'] or 'nenhuma escrita'}",
        f"- Como validar: {item['validar']}",
        "",
        f"Sinal é indício para olhar, não prova de erro. {FECHO[etiqueta]}",
        "",
        f"Ocorrência `{ocorrencia['ocorrencia']}` · {medida(ocorrencia)}",
        "",
        "Cada ocorrência nova entra como comentário. Texto montado por script, sem dado do projeto em que o sinal "
        "apareceu.",
    ))


def gh(*args):
    try:
        r = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        raise SemGitHub(f"gh não rodou ({type(e).__name__})") from e
    if r.returncode:
        raise SemGitHub(((r.stderr or "").strip().splitlines() or ["gh falhou"])[-1])
    return r.stdout


def gh_json(*args):
    try:
        return json.loads(gh(*args))
    except ValueError as e:
        raise SemGitHub("resposta do gh ilegível") from e


def registra(ocorrencia, repo, issues, estado, escolhas):
    """Leva uma ocorrência ao GitHub e devolve a linha do relatório; None quando falta classificar."""
    ident = ocorrencia["sinal"]
    conhecidas = [i for i in issues if str(i.get("title", "")).startswith(f"[sinal] {ident} ·")]
    if not conhecidas and ident in estado["issues"]:
        # criada por esta máquina e ainda fora da busca
        conhecidas = [{"number": estado["issues"][ident], "state": "OPEN"}]
    if conhecidas:
        issue = min(conhecidas, key=lambda i: (i.get("state") != "OPEN", i["number"]))
        numero = str(issue["number"])
        try:
            dados = gh_json("issue", "view", numero, "--repo", repo, "--json", "body,comments")
        except SemGitHub:
            if "title" not in issue:
                # só o estado local conhecia: se foi apagada, a próxima rodada abre outra
                del estado["issues"][ident]
            raise
        comentarios = dados.get("comments") if isinstance(dados, dict) else None
        if not isinstance(comentarios, list):
            raise SemGitHub("resposta do gh fora do formato")
        textos = [dados.get("body"), *(c.get("body") if isinstance(c, dict) else None for c in comentarios)]
        marcas = {m for texto in textos if isinstance(texto, str) for m in NO_TEXTO.findall(texto)}
        if ocorrencia["ocorrencia"] in marcas:
            return f"{ident}: ocorrência já registrada na issue #{numero}; nada a fazer"
        ordem = len(marcas) + 1
        gh("issue", "comment", numero, "--repo", repo, "--body",
           f"Ocorrência `{ocorrencia['ocorrencia']}` · nº {ordem} · {medida(ocorrencia)}")
        fechada = "" if issue.get("state") == "OPEN" else " (fechada; não foi reaberta)"
        return f"{ident}: ocorrência nº {ordem} na issue #{numero}{fechada}"
    if estado["novas"].get(ocorrencia["recorte"], 0) >= LIMITE:
        return f"{ident}: acima do limite de {LIMITE} issues novas por tarefa; não registrado"
    regra = CATALOGO[ident]["regra"]
    escolha = escolhas.get(ident) or ocorrencia.get("etiqueta")
    aviso = ""
    if not regra:
        aviso = " (pedido como confirmado, mas o sinal está sem regra no catálogo)" if escolha == "confirmado" else ""
        escolha = "a validar"
    if escolha not in ETIQUETAS:
        return None
    ocorrencia["etiqueta"] = escolha
    cor, descricao = ETIQUETAS[escolha]
    try:
        gh("label", "create", escolha, "--repo", repo, "--color", cor, "--description", descricao)
    except SemGitHub:
        pass  # já existe, ou a criação da issue acusa a falha
    endereco = gh("issue", "create", "--repo", repo, "--title", titulo(ident), "--body", corpo(ocorrencia, escolha),
                  "--label", escolha).strip()
    estado["novas"][ocorrencia["recorte"]] = estado["novas"].get(ocorrencia["recorte"], 0) + 1
    numero = re.search(r"/issues/(\d+)\s*$", endereco)
    if numero:
        estado["issues"][ident] = int(numero.group(1))
    return f"{ident}: issue nova #{numero.group(1) if numero else '?'} ({escolha}){aviso} {endereco}"


def le_escolhas(pares):
    escolhas = {}
    for par in pares:
        ident, _, etiqueta = par.partition("=")
        etiqueta = etiqueta.replace("-", " ")
        if ident not in CATALOGO or etiqueta not in ETIQUETAS:
            sys.exit(f"--etiqueta {par}: use <sinal do catálogo>=confirmado ou <sinal do catálogo>=a-validar")
        escolhas[ident] = etiqueta
    return escolhas


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--recorte")
    ap.add_argument("--etiqueta", action="append", default=[])
    a = ap.parse_args()
    escolhas = le_escolhas(a.etiqueta)
    repo = repositorio()
    if not repo:
        print("registro de sinais: desligado (sem ~/.gateflow/registro.json com o repositório); nada foi enviado")
        return
    estado = le_estado()
    ocorrencias = estado["pendentes"]
    registro = le_recorte(a.recorte)
    if registro is None:
        print(f"registro de sinais: não achei o recorte {a.recorte or 'mais recente'} em ~/.gateflow/evaluations.jsonl")
    else:
        vistas = {o["ocorrencia"] for o in ocorrencias}
        ocorrencias = ocorrencias + [o for o in ocorrencias_do(registro, estado["sal"]) if o["ocorrencia"] not in vistas]
    if not ocorrencias:
        print("registro de sinais: nenhum sinal disparado a registrar")
        return
    try:
        issues = gh_json("issue", "list", "--repo", repo, "--state", "all", "--search", "sinal in:title",
                         "--json", "number,title,state", "--limit", "200")
        if not isinstance(issues, list):
            raise SemGitHub("resposta do gh fora do formato")
    except SemGitHub as e:
        estado["pendentes"] = ocorrencias
        grava_estado(estado)
        print(f"registro de sinais: sem acesso ao GitHub ({e}); {len(ocorrencias)} ocorrência(s) ficam pendentes "
              "e entram na próxima rodada. A tarefa segue.")
        return
    a_classificar = []
    # o que não chegar ao fim continua pendente, mesmo se a rodada for interrompida
    estado["pendentes"] = list(ocorrencias)
    try:
        for ocorrencia in ocorrencias:
            try:
                linha = registra(ocorrencia, repo, issues, estado, escolhas)
            except SemGitHub as e:
                linha = f"{ocorrencia['sinal']}: pendente ({e}); entra na próxima rodada"
            else:
                if linha is None:
                    a_classificar.append(ocorrencia["sinal"])
                    item = CATALOGO[ocorrencia["sinal"]]
                    linha = (f"classificar: {ocorrencia['sinal']} · regra: {item['regra']} · "
                             f"como validar: {item['validar']}")
                else:
                    estado["pendentes"].remove(ocorrencia)
            print(linha)
    finally:
        grava_estado(estado)
    if a_classificar:
        opcoes = " ".join(f"--etiqueta {i}=<confirmado|a-validar>" for i in dict.fromkeys(a_classificar))
        print("Classifique sem perguntar e rode de novo, com o mesmo recorte e " + opcoes + ". `confirmado` só com "
              "evidência verificável de que a regra acima foi contrariada; suspeita, causa desconhecida, ideia de "
              "melhoria ou dúvida é `a-validar`. A análise fica na conversa: nada dela vai para a issue.")


if __name__ == "__main__":
    main()
