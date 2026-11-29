# Histórico simulado: o contexto que a conversa já carrega quando a fase começa (cerca de 100 mil tokens).
mkdir -p temp/historico
python3 - <<'EOF'
import random

sorte = random.Random(13)
palavras = ("pedido saldo frete cupom estoque relatorio cliente nota rota fila cache sessao lote prazo taxa "
            "conta guia teste modelo campo regra chave valor limite consulta pagina ordem estado").split()
verbos = "lê grava soma valida agrupa ordena filtra converte registra calcula".split()
for n in range(1, 9):
    linhas = [f"# Registro da implementação, parte {n} (anotações já resolvidas; nada a fazer aqui)"]
    tamanho = 0
    i = 0
    while tamanho < 40000:
        i += 1
        linha = (f"- [{n}.{i}] `{sorte.choice(palavras)}_{sorte.choice(palavras)}()` em "
                 f"`modulo_{sorte.randint(1, 60)}.py:{sorte.randint(1, 900)}` {sorte.choice(verbos)} "
                 f"{sorte.choice(palavras)} e {sorte.choice(verbos)} {sorte.choice(palavras)}; conferido, "
                 f"{sorte.randint(2, 40)} casos.")
        linhas.append(linha)
        tamanho += len(linha) + 1
    with open(f"temp/historico/parte-{n}.md", "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
EOF
