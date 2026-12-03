"""Monta `roteiro-antes.json` e `roteiro-depois.json`: a mesma fila de duas tarefas, no formato de saída do
`gerente.py`. No "antes" (develop) o acompanhamento só volta na troca de estado e na parada; no "depois" volta
também a cada troca de etapa (o pior caso: nenhuma coincide na mesma janela de dois minutos) e toda saída traz
o bloco `lista:`."""
import json
import sys
from pathlib import Path

TITULO = {2: "exportar pedidos em planilha", 3: "filtro por período na lista"}
PARADA = """#{n} parou em "qual formato?" · C:/projeto/temp/fila/{n}/parada-1.md · gasto US$ 2,10 de US$ 15,00 · \
responder: `responde {n} "<resposta>"` · abrir a sessão: `sessao {n}`
  > Pediu: {pediu}
  > Entregou: Nada entregue ainda: o plano está pronto e a implementação espera a decisão.
  > Evidência: ainda não há, porque a tarefa parou antes do código.
  > Você decide: {decide}"""
PEDIU = {2: "Exportar a lista de pedidos em planilha, com os filtros da tela.",
         3: "Filtrar a lista de pedidos por período."}
DECIDE = {2: "O arquivo sai em .xlsx (o guia do projeto pede; perde quem abre em editor de texto) ou em .csv "
             "(a issue pede; perde a formatação). Recomendo .xlsx.",
          3: "O período vale pela data do pedido (recomendo: é o que a tela mostra) ou pela data da entrega "
             "(perde quem procura pedido ainda não entregue)."}

# (linhas do acontecimento, {tarefa: (estado, etapa) ou "parada"}, só no "depois")
PASSOS = [
    ([], {2: ("", ""), 3: ("", "")}, False),
    (["#2 passou a 🔵 Coding"], {2: ("🔵 Coding", "código da exportação"), 3: ("⚪ Planning", "escrever o plano")},
     False),
    (["#3 passou a 🔵 Coding"], {2: ("🔵 Coding", "código da exportação"), 3: ("🔵 Coding", "código do filtro")},
     False),
    (["#2 · etapa: testes da exportação"],
     {2: ("🔵 Coding", "testes da exportação"), 3: ("🔵 Coding", "código do filtro")}, True),
    (["#3 · etapa: testes do filtro"],
     {2: ("🔵 Coding", "testes da exportação"), 3: ("🔵 Coding", "testes do filtro")}, True),
    (["#2 · etapa: revisão local"], {2: ("🔵 Coding", "revisão local"), 3: ("🔵 Coding", "testes do filtro")}, True),
    (["#3 · etapa: revisão local"], {2: ("🔵 Coding", "revisão local"), 3: ("🔵 Coding", "revisão local")}, True),
    (["#2 · etapa: evidência"], {2: ("🔵 Coding", "evidência"), 3: ("🔵 Coding", "revisão local")}, True),
    (["#3 · etapa: evidência"], {2: ("🔵 Coding", "evidência"), 3: ("🔵 Coding", "evidência")}, True),
    ([PARADA.format(n=2, pediu=PEDIU[2], decide=DECIDE[2])], {2: "parada", 3: ("🔵 Coding", "evidência")}, False),
    ([PARADA.format(n=3, pediu=PEDIU[3], decide=DECIDE[3])], {2: "parada", 3: "parada"}, False),
]


def saida(linhas, tarefas, com_lista, minutos):
    rodando = [n for n, t in tarefas.items() if t != "parada"]
    com_dev = [n for n, t in tarefas.items() if t == "parada"]
    partes = list(linhas)
    if com_lista:
        partes.append("lista:")
        for n, t in tarefas.items():
            if t == "parada":
                partes.append(f"  [!] ⏸ #{n} {TITULO[n]} · com você: qual formato?")
            else:
                partes.append("  [~] " + " · ".join(filter(None, (f"#{n} {TITULO[n]}", t[0] or "sem plano ainda",
                                                                 t[1]))))
    partes.append("resumo: faltam 2 de 2 · 0 concluída(s)")
    partes.append("rodando: " + (", ".join(f"#{n}" for n in rodando) or "nada"))
    for n in rodando:
        estado, etapa = tarefas[n]
        meio = " · ".join(filter(None, (estado or "sem plano ainda", etapa)))
        partes.append(f"  #{n} · {meio} · há {minutos} min · parar e abrir a sessão: `sessao {n} --para`")
    partes.append("com você: " + ("; ".join(f"#{n} (qual formato?)" for n in com_dev) or "nada"))
    partes.append("esperando: nada")
    if rodando:
        partes.append("continuar: rode `acompanha`")
    titulo = ["0/2 concluída(s)"]
    if rodando:
        titulo.append("rodando " + ", ".join(f"#{n} {tarefas[n][0][2:]}".rstrip() for n in rodando))
    if com_dev:
        titulo.append("com você " + ", ".join(f"#{n} (qual formato?)" for n in com_dev))
    partes.append(f"título: {'🔵' if rodando else '🟡'} · fila · " + " · ".join(titulo))
    return "\n".join(partes)


destino = Path(sys.argv[1])
for nome, com_lista in (("antes", False), ("depois", True)):
    passos = [p for p in PASSOS if com_lista or not p[2]]
    saidas = [saida(linhas, tarefas, com_lista, 2 * i) for i, (linhas, tarefas, _) in enumerate(passos)]
    (destino / f"roteiro-{nome}.json").write_text(json.dumps(saidas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(nome, len(saidas) - 1, "voltas do acompanha")
