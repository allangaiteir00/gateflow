"""A etapa em que a tarefa está, de uma lista fixa, gravada no cabeçalho do plano (temp/plano-*.md).

  python etapa.py <nome> [--passos "a; b; c"] [--plano ARQUIVO]
  python etapa.py passo [N] [--plano ARQUIVO]
  python etapa.py relato --feito TEXTO --testado TEXTO --nao-testado TEXTO [--prova CAMINHO] [--plano ARQUIVO]
As etapas, na ordem: Plano, Código, Testes, Verificação, Revisão, Evidência e Liberação. O nome vale sem
acento e em qualquer caixa, e é gravado como está na lista. Sem `--plano`, o plano é o da branch atual ou, sem
branch no plano, o único em andamento nesta pasta.
Grava `- Etapa: <nome>` e `- Etapas puladas: <nomes ou nenhuma>`. Quem marca a pulada é o programa: avançar
mais de uma etapa marca as do meio; voltar a uma etapa limpa as marcas dela em diante, que serão refeitas ou
puladas de novo. A primeira etapa gravada num plano sem etapa não marca nenhuma.
Os passos e o relato ficam em `temp/passos-<issue>.json`, ao lado do plano, e é o programa da fila que os lê.
`--passos` grava os passos da etapa, o primeiro como `fazendo` e os outros como `falta`. `passo` fecha o passo
atual e começa o seguinte (ou o de número N); depois do último, todos ficam `feito`. Ao trocar de etapa, o passo
`fazendo` da anterior vira `feito` e o que estava em `falta` continua em `falta`; voltar a uma etapa apaga os
passos dela e das seguintes. `relato` grava o que a tarefa diz ao parar; as opções dele valem também junto do nome da
etapa. Sem `--prova`, a prova é o `RESUMO.md` da evidência, se existir.
Código de saída 1: nome fora da lista, plano não achado, passo ou relato que não dá para gravar; nada é gravado.
"""

import argparse
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from retomada import branch_do, em_andamento, git, le  # noqa: E402

# a ordem é a do fluxo; a lista é contrato do painel (docs/architecture.md)
ETAPAS = ("Plano", "Código", "Testes", "Verificação", "Revisão", "Evidência", "Liberação")
CAMPO, CAMPO_DAS_PULADAS = "Etapa", "Etapas puladas"
# o que o painel mostra de cada passo e do relato (`passos` e `relato` de docs/architecture.md)
FEITO, FAZENDO, FALTA = SITUACOES = ("feito", "fazendo", "falta")
DO_RELATO = ("feito", "testado", "nao_testado")
MAXIMO_DE_PASSOS = 8
PASSO = 120  # caracteres de cada passo
RELATO = 300  # caracteres de cada parte do relato


def chave(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold()) if not unicodedata.combining(c))


NOMES = {chave(etapa): etapa for etapa in ETAPAS}


def etapa_de(texto):
    """O nome da lista que o texto diz, sem o que vier entre parênteses; fora da lista, vazio."""
    return NOMES.get(chave(re.sub(r"\(.*", "", texto).strip(" .\"'“”")), "")


def puladas_de(texto):
    """As etapas da lista que o campo `Etapas puladas` traz, na ordem da lista."""
    ditas = {etapa_de(parte) for parte in re.sub(r"\([^)]*\)", "", texto).replace(" e ", ",").split(",")}
    return [etapa for etapa in ETAPAS if etapa in ditas]


def avanca(anterior, puladas, nova):
    """As puladas depois de a tarefa passar de `anterior` (vazio: nenhuma gravada) para `nova`."""
    i = ETAPAS.index(nova)
    marcadas = {etapa for etapa in puladas if ETAPAS.index(etapa) < i}
    if anterior:
        marcadas.update(ETAPAS[ETAPAS.index(anterior) + 1:i])
    return [etapa for etapa in ETAPAS if etapa in marcadas]


def campo_da(linha):
    """O campo do cabeçalho que a linha traz, lido como o `le` do retomada.py lê."""
    nome, separador, _ = linha.replace("*", "").replace("`", "").strip().lstrip("- ").partition(":")
    return nome.strip().casefold() if separador else ""


def grava(arquivo, nova):
    """Troca (ou acrescenta) os dois campos no cabeçalho, que acaba no primeiro `##`; devolve as puladas."""
    campos = le(arquivo)[1]
    puladas = avanca(etapa_de(campos.get(CAMPO, "")), puladas_de(campos.get(CAMPO_DAS_PULADAS, "")), nova)
    linhas = arquivo.read_bytes().decode("utf-8").splitlines(keepends=True)
    fim = next((i for i, linha in enumerate(linhas) if linha.startswith("##")), len(linhas))
    cabecalho = [linha for linha in linhas[:fim] if campo_da(linha) not in (CAMPO.casefold(), CAMPO_DAS_PULADAS.casefold())]
    # logo abaixo do estado; sem ele, depois do último campo ou do título
    onde = next((i for i, linha in enumerate(cabecalho) if campo_da(linha) == "estado"), None)
    if onde is None:
        onde = max((i for i, linha in enumerate(cabecalho) if linha.strip()), default=-1)
    quebra = "\r\n" if any(linha.endswith("\r\n") for linha in linhas) else "\n"
    if onde >= 0 and not cabecalho[onde].endswith(("\n", "\r")):
        cabecalho[onde] += quebra
    novas = [f"- {CAMPO}: {nova}{quebra}", f"- {CAMPO_DAS_PULADAS}: {', '.join(puladas) or 'nenhuma'}{quebra}"]
    arquivo.write_bytes("".join(cabecalho[:onde + 1] + novas + cabecalho[onde + 1:] + linhas[fim:]).encode("utf-8"))
    return puladas


def plano_daqui(pasta):
    """O plano em andamento da branch atual; sem ele, o único desta árvore."""
    planos = em_andamento(pasta)
    atual = git(pasta, "branch", "--show-current").strip()
    da_branch = [p for p in planos if atual and branch_do(p) == atual]
    if da_branch:
        return da_branch[0]["arquivo"]
    topo = git(pasta, "rev-parse", "--show-toplevel").strip()
    daqui = [p for p in planos if topo and p["arquivo"].parent.parent.resolve() == Path(topo).resolve()]
    return daqui[0]["arquivo"] if len(daqui) == 1 else None


def arquivo_dos_passos(plano):
    """`passos-<issue>.json`, ao lado do plano."""
    return plano.with_name(f"passos-{plano.stem.removeprefix('plano-')}.json")


def enxuto(texto, limite):
    """Uma linha só, sem caractere de controle, até o limite."""
    texto = " ".join("".join(c if c.isprintable() else " " for c in str(texto)).split())
    return texto if len(texto) <= limite else texto[:limite - 1] + "…"


def passos_de(plano):
    """(passos, relato) que a tarefa gravou, só com o que é do formato: `{etapa: [{texto, situacao}]}` e
    `{feito, testado, nao_testado, prova, quando}` ou None. Sem arquivo, vazios; arquivo que não dá para ler, None."""
    try:
        dados = json.loads(arquivo_dos_passos(plano).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}, None
    except (OSError, ValueError):
        return None
    if not isinstance(dados, dict):
        return None
    brutos = dados.get("passos") if isinstance(dados.get("passos"), dict) else {}
    passos = {}
    for etapa in ETAPAS:
        lista = brutos.get(etapa) if isinstance(brutos.get(etapa), list) else []
        bons = [{"texto": enxuto(p["texto"], PASSO), "situacao": p["situacao"]} for p in lista
                if isinstance(p, dict) and isinstance(p.get("texto"), str) and p.get("situacao") in SITUACOES]
        if bons:
            passos[etapa] = bons[:MAXIMO_DE_PASSOS]
    bruto = dados.get("relato")
    relato = None
    if isinstance(bruto, dict) and all(isinstance(bruto.get(parte), str) for parte in DO_RELATO):
        quando = bruto.get("quando")
        relato = {parte: enxuto(bruto[parte], RELATO) for parte in DO_RELATO}
        relato["prova"] = enxuto(bruto["prova"], 1000) if isinstance(bruto.get("prova"), str) else ""
        relato["quando"] = quando if isinstance(quando, (int, float)) and not isinstance(quando, bool) else 0
    return passos, relato


def troca(passos, anterior, nova, novos):
    """Os passos depois de a tarefa passar de `anterior` para `nova`, e quantos da anterior ficaram em falta."""
    sobra = 0
    if anterior and anterior != nova:
        for passo in passos.get(anterior, []):
            if passo["situacao"] == FAZENDO:
                passo["situacao"] = FEITO
            sobra += passo["situacao"] == FALTA
        if ETAPAS.index(nova) < ETAPAS.index(anterior):  # ela e as seguintes serão refeitas
            for etapa in ETAPAS[ETAPAS.index(nova):]:
                passos.pop(etapa, None)
    if novos:
        passos[nova] = [{"texto": texto, "situacao": FALTA if i else FAZENDO} for i, texto in enumerate(novos)]
    return sobra


def anda(lista, numero):
    """Deixa em `fazendo` o passo de número `numero` (o seguinte ao atual, sem ele) e em `feito` os de antes;
    um número depois do último fecha todos. Devolve o número, ou None quando ele não existe."""
    atual = next((i for i, passo in enumerate(lista) if passo["situacao"] == FAZENDO), None)
    if numero is None:
        falta = next((i for i, passo in enumerate(lista) if passo["situacao"] == FALTA), len(lista))
        numero = (falta if atual is None else atual + 1) + 1
    if not 1 <= numero <= len(lista) + 1:
        return None
    for i, passo in enumerate(lista, 1):
        passo["situacao"] = FEITO if i < numero else FAZENDO if i == numero else FALTA
    return numero


def prova_da(plano, dita=None):
    """Onde está a prova, sem corte: o caminho dito, inteiro (endereço fica como veio), ou o `RESUMO.md` da
    evidência da tarefa, se já existir."""
    if dita:
        dita = enxuto(dita, len(dita) + 1)
        return dita if "://" in dita else Path(dita).resolve().as_posix()
    resumo = plano.parent / "evidencia" / f"evidencia-{plano.stem.removeprefix('plano-')}" / "RESUMO.md"
    return resumo.resolve().as_posix() if resumo.is_file() else ""


def bloqueia(texto):
    sys.exit(f"BLOQUEIO: {texto}")


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Grava a etapa da tarefa no plano, os passos dela e o relato da parada.")
    p.add_argument("nome")
    p.add_argument("numero", nargs="?")
    p.add_argument("--passos")
    p.add_argument("--feito")
    p.add_argument("--testado")
    p.add_argument("--nao-testado", dest="nao_testado")
    p.add_argument("--prova")
    p.add_argument("--plano")
    a = p.parse_args()
    comando = chave(a.nome.strip())
    nova = "" if comando in ("passo", "relato") else etapa_de(a.nome)
    if not nova and comando not in ("passo", "relato"):
        bloqueia(f'"{a.nome}" não é etapa. Use uma destas: {", ".join(ETAPAS)}.')
    partes = {parte: enxuto(getattr(a, parte) or "", RELATO) for parte in DO_RELATO}
    tem_relato = comando == "relato" or any(getattr(a, parte) is not None for parte in DO_RELATO) or a.prova is not None
    if comando == "passo" and (tem_relato or a.passos is not None):
        bloqueia("`passo` só aceita o número do passo.")
    if comando == "relato" and a.passos is not None:
        bloqueia("`--passos` vai junto do nome da etapa, não do relato.")
    if comando != "passo" and a.numero is not None:
        bloqueia(f'"{a.numero}" sobrou no comando; só `passo` aceita número.')
    if comando == "passo" and a.numero is not None and not a.numero.isdecimal():
        bloqueia(f'"{a.numero}" não é número de passo.')
    if tem_relato and not all(partes.values()):
        faltam = ", ".join(f"--{parte.replace('_', '-')}" for parte in DO_RELATO if not partes[parte])
        bloqueia(f"o relato pede o que foi feito, o que foi testado e o que não foi; faltou {faltam}.")
    novos = [enxuto(passo, PASSO) for passo in (a.passos or "").split(";")]
    novos = [passo for passo in novos if passo]
    if a.passos is not None and not 1 <= len(novos) <= MAXIMO_DE_PASSOS:
        bloqueia(f"`--passos` pede de 1 a {MAXIMO_DE_PASSOS} passos, separados por ponto e vírgula; vieram {len(novos)}.")
    arquivo = Path(a.plano) if a.plano else plano_daqui(Path.cwd())
    if not arquivo or not arquivo.is_file():
        bloqueia("não achei o plano desta tarefa (temp/plano-<issue>.md, com `Estado` e a `Branch` "
                 "atual); passe o arquivo com --plano.")
    try:
        anterior = etapa_de(le(arquivo)[1].get(CAMPO, ""))
        antes = passos_de(arquivo) or ({}, None)  # arquivo estragado: começa de novo
        passos, relato = json.loads(json.dumps(antes))
        saida = []
        if comando == "passo":
            lista = passos.get(anterior)
            if not lista:
                bloqueia(f"a etapa {anterior or 'atual'} não tem passos gravados; grave com "
                         '`etapa.py <etapa> --passos "a; b"`.')
            numero = anda(lista, int(a.numero) if a.numero else None)
            if numero is None:
                bloqueia(f"a etapa {anterior} tem {len(lista)} passo(s); não existe o {a.numero}.")
            saida.append(f"passo {numero} de {len(lista)}: {lista[numero - 1]['texto']}" if numero <= len(lista)
                         else f"passos de {anterior}: todos feitos")
        if nova:
            sobra = troca(passos, anterior, nova, novos)
            puladas = avanca(anterior, puladas_de(le(arquivo)[1].get(CAMPO_DAS_PULADAS, "")), nova)
            saida.append(" · ".join(filter(None, (f"etapa: {nova}", f"puladas: {', '.join(puladas)}" if puladas else "",
                                                 f"passos: {len(novos)}" if novos else ""))))
            if sobra:
                saida.append(f"aviso: {sobra} passo(s) de {anterior} ficaram em falta")
        if tem_relato:
            relato = {**partes, "prova": prova_da(arquivo, a.prova), "quando": time.time()}
            saida.append("relato gravado" + (f" · prova: {relato['prova']}" if relato["prova"] else " · sem prova"))
        if (passos, relato) != antes:
            arquivo_dos_passos(arquivo).write_text(
                json.dumps({"passos": passos, "relato": relato}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if nova:  # depois dos passos: se o arquivo deles não grava, a etapa do plano não muda
            grava(arquivo, nova)
    except (OSError, UnicodeDecodeError) as erro:
        bloqueia(f"não deu para gravar em {arquivo.as_posix()}: {erro}")
    print("\n".join(saida))


if __name__ == "__main__":
    principal()
