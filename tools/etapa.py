"""A etapa em que a tarefa está, de uma lista fixa, gravada no cabeçalho do plano (temp/plano-*.md).

  python etapa.py <nome> [--plano ARQUIVO]
As etapas, na ordem: Plano, Código, Testes, Verificação, Revisão, Evidência e Liberação. O nome vale sem
acento e em qualquer caixa, e é gravado como está na lista. Sem `--plano`, o plano é o da branch atual ou, sem
branch no plano, o único em andamento nesta pasta.
Grava `- Etapa: <nome>` e `- Etapas puladas: <nomes ou nenhuma>`. Quem marca a pulada é o programa: avançar
mais de uma etapa marca as do meio; voltar a uma etapa limpa as marcas dela em diante, que serão refeitas ou
puladas de novo. A primeira etapa gravada num plano sem etapa não marca nenhuma.
Código de saída 1: nome fora da lista ou plano não achado; nada é gravado.
"""

import argparse
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from retomada import branch_do, em_andamento, git, le  # noqa: E402

# a ordem é a do fluxo; a lista é contrato do painel (docs/architecture.md)
ETAPAS = ("Plano", "Código", "Testes", "Verificação", "Revisão", "Evidência", "Liberação")
CAMPO, CAMPO_DAS_PULADAS = "Etapa", "Etapas puladas"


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


def principal():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="Grava a etapa da tarefa no plano.")
    p.add_argument("nome")
    p.add_argument("--plano")
    a = p.parse_args()
    nova = etapa_de(a.nome)
    if not nova:
        sys.exit(f'BLOQUEIO: "{a.nome}" não é etapa. Use uma destas: {", ".join(ETAPAS)}.')
    arquivo = Path(a.plano) if a.plano else plano_daqui(Path.cwd())
    if not arquivo or not arquivo.is_file():
        sys.exit("BLOQUEIO: não achei o plano desta tarefa (temp/plano-<issue>.md, com `Estado` e a `Branch` "
                 "atual); passe o arquivo com --plano.")
    try:
        puladas = grava(arquivo, nova)
    except (OSError, UnicodeDecodeError) as erro:
        sys.exit(f"BLOQUEIO: não deu para gravar a etapa em {arquivo.as_posix()}: {erro}")
    print(f"etapa: {nova}" + (f" · puladas: {', '.join(puladas)}" if puladas else ""))


if __name__ == "__main__":
    principal()
