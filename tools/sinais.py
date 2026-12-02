"""Catálogo dos sinais de problema que o evaluate.py aponta, e a medição deles. Sem modelo: só conta.

Cada sinal tem identificador estável, tipo, condição, o arquivo do plugin envolvido, a regra contrariada
(None quando não há), os nomes dos números que ele solta e o passo para validar. Sinal é indício para olhar, não prova de erro.
`mede` recebe, por conversa, o que o evaluate.py juntou da transcrição e devolve um item por sinal, na ordem
do catálogo, com o estado (disparado, nao_disparado, nao_medido), os números e as versões do plugin.
Sem dado não é zero: transcrição sem o campo ou no formato que o script não conhece dá nao_medido, com o
motivo. O sinal que não se aplica à conversa (sem revisão, sem ferramenta) fica de fora da conta dela.
Mudou um identificador ou o que um número conta: suba o `formato` do registro no evaluate.py.
"""

# a mesma chamada (ferramenta e entrada) com erro esse tanto de vezes seguidas, sem acerto dela no meio
REPETICOES = 3
# compactações numa conversa; nas 91 conversas medidas em 01/12/2026, 9 tinham 8 ou mais
COMPACTACOES = 8

# os números que `mede` acrescenta a todo sinal; fora destes e dos do sinal, o registro.py não envia
NUMEROS_GERAIS = ("conversas", "nao_medidas")

CATALOGO = {
    "decisao-sem-registro": {
        "tipo": "regra descumprida",
        "condicao": "achado da revisão local sem linha DECISÃO na conversa principal",
        "arquivo": "skills/implementation-workflow/SKILL.md",
        "regra": "§6: cada achado recebe uma linha DECISÃO, gravada com `checks.py decisao`",
        "numeros": ("achados", "sem_decisao", "sem_contagem"),
        "validar": "abra o relatório da revisão e procure `DECISÃO <número>` de cada achado na conversa e em "
                   "`## Decisões` do plano; se a decisão foi tomada e não gravada, o defeito é do registro",
    },
    "comando-barrado": {
        "tipo": "comando barrado",
        "condicao": "resultado de ferramenta recusado por hook",
        "arquivo": "tools/portao.py",
        "regra": "push e PR de tarefa passam pelo `checks.py pr`; `tools/tests/test_portao.py`",
        "numeros": ("barrados",),
        "validar": "veja na transcrição o comando recusado e o motivo: recusa que começa por `gateflow:` e lista "
                   "bloqueios é o portão funcionando, e aí veja se foi o roteiro que levou ao comando barrado; "
                   "recusa de outro hook, ou de comando que devia passar, é o que investigar",
    },
    "titulo-sem-estado": {
        "tipo": "etapa pulada",
        "condicao": "conversa que carregou o `start` ou o `implement-issue`, tinha a ferramenta de título e não "
                    "trocou o título nenhuma vez",
        "arquivo": "commands/start.md",
        "regra": "§3: o título muda a cada fase, com `set_session_title`",
        "numeros": ("conversas_de_tarefa", "sem_titulo"),
        "validar": "procure `set_session_title` na transcrição: sem chamada, veja se a ferramenta existia na "
                   "sessão (ToolSearch) ou se a conversa só continuou uma tarefa de outra; a de `claude -p` (a "
                   "tarefa da fila) não tem a ferramenta e não é medida",
    },
    "erro-repetido": {
        "tipo": "erro repetido",
        "condicao": f"a mesma chamada de ferramenta voltou com erro {REPETICOES} vezes seguidas ou mais",
        "arquivo": "skills/implementation-workflow/SKILL.md",
        "regra": None,
        "numeros": ("chamadas_repetidas", "maior_repeticao"),
        "validar": "ache na transcrição a chamada repetida e o erro: teste refeito depois de cada correção é ciclo "
                   "normal; se um passo do fluxo manda rodar o que falha nesse ambiente, é o passo que falta ajustar",
    },
    "compactacoes-demais": {
        "tipo": "compactações demais",
        "condicao": f"{COMPACTACOES} ou mais compactações numa conversa",
        "arquivo": "skills/implementation-workflow/SKILL.md",
        "regra": "§0: orçamento de contexto e de sessão",
        "numeros": ("compactacoes", "maior_numa_conversa"),
        "validar": "veja em Contexto e em Maiores saídas de ferramenta o que encheu a conversa: leitura "
                   "repetida, saída longa de comando ou tarefa grande demais para uma sessão",
    },
}


def _decisao(c):
    revisao = c["revisao"]
    if not revisao:
        return None
    if revisao["achados"] is None:
        return "relatório da revisão sem o fecho, ou com a quantidade que não bate"
    numeros = {k: revisao[k] for k in ("achados", "sem_decisao", "sem_contagem")}
    return revisao["sem_decisao"] > 0, numeros


def _barrado(c):
    if not c["resultados"]:
        return None
    if not c["com_permissao"]:
        return "resultados de ferramenta sem o campo permissionDecision"
    return c["barrados"] > 0, {"barrados": c["barrados"]}


def _titulo(c):
    if not c["carregou"]:
        return "conversa sem o texto que o plugin carrega: não dá para saber se é de tarefa"
    if not c["de_tarefa"] or c["sem_ferramenta"]:  # no `claude -p` o estado vai no plano, que a fila lê
        return None
    return c["titulos"] == 0, {"conversas_de_tarefa": 1, "sem_titulo": int(c["titulos"] == 0)}


def _erro(c):
    if not c["usos"]:
        return None
    if not c["resultados"]:
        return "chamadas de ferramenta sem nenhum resultado gravado"
    repetidas = [n for n in c["erros"] if n >= REPETICOES]
    return bool(repetidas), {"chamadas_repetidas": len(repetidas), "maior_repeticao": max(c["erros"], default=0)}


def _compactacoes(c):
    if c["marcas"] != c["resumos"]:
        return "marca de compactação e resumo não batem"
    return c["marcas"] >= COMPACTACOES, {"compactacoes": c["marcas"], "maior_numa_conversa": c["marcas"]}


MEDIDORES = {"decisao-sem-registro": _decisao, "comando-barrado": _barrado, "titulo-sem-estado": _titulo,
             "erro-repetido": _erro, "compactacoes-demais": _compactacoes}


def mede(conversas):
    """Um item por sinal do catálogo. Os números somam as conversas medidas (os que começam por `maior` ficam
    com o máximo); `conversas` é em quantas disparou e `nao_medidas`, quantas ficaram sem medida."""
    sinais = []
    for ident in CATALOGO:
        numeros, motivos, onde, todas = {}, [], [], set()
        for c in conversas:
            todas |= set(c["versoes"])
            medida = MEDIDORES[ident](c)
            if medida is None:
                continue
            if isinstance(medida, str):
                motivos.append(medida)
                continue
            disparou, dela = medida
            for nome, valor in dela.items():
                numeros[nome] = max(numeros.get(nome, 0), valor) if nome.startswith("maior") \
                    else numeros.get(nome, 0) + valor
            if disparou:
                onde.append(c)
        estado = "disparado" if onde else "nao_medido" if motivos else "nao_disparado"
        numeros["conversas"] = len(onde)
        if motivos:
            numeros["nao_medidas"] = len(motivos)
        versoes = {v for c in onde for v in c["versoes"]} if onde else todas
        sinais.append({"id": ident, "estado": estado, "numeros": numeros, "versoes_plugin": sorted(versoes),
                       **({"motivo": motivos[0]} if estado == "nao_medido" else {})})
    return sinais
