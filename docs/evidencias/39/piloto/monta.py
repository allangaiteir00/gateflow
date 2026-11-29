"""Gera as telas do piloto: comum/, desvios/ e limpa/ ao lado deste arquivo."""
from pathlib import Path

RAIZ = Path(__file__).parent


def grava(nome, texto):
    destino = RAIZ / nome
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8", newline="\n")


grava("comum/tokens.css", """:root {
  --cor-primaria: #1d4ed8;
  --cor-primaria-texto: #ffffff;
  --cor-texto: #1f2937;
  --cor-texto-suave: #4b5563;
  --cor-fundo: #f9fafb;
  --cor-superficie: #ffffff;
  --cor-borda: #d1d5db;
  --cor-sucesso: #166534;
  --cor-sucesso-fundo: #dcfce7;
  --cor-alerta: #854d0e;
  --cor-alerta-fundo: #fef9c3;
  --cor-perigo: #991b1b;
  --cor-perigo-fundo: #fee2e2;
  --espaco-1: 4px;
  --espaco-2: 8px;
  --espaco-4: 16px;
  --espaco-6: 24px;
  --fonte-base: 14px;
  --fonte-titulo: 24px;
  --raio: 6px;
}
""")

grava("comum/base.css", """* { box-sizing: border-box; }
body { margin: 0; font: var(--fonte-base)/1.5 system-ui, sans-serif; color: var(--cor-texto); background: var(--cor-fundo); }
.topo { display: flex; flex-wrap: wrap; gap: var(--espaco-4); padding: var(--espaco-2) var(--espaco-4); background: var(--cor-superficie); border-bottom: 1px solid var(--cor-borda); }
.topo a { color: var(--cor-texto-suave); text-decoration: none; }
.topo a[aria-current] { color: var(--cor-primaria); font-weight: 600; }
main { max-width: 960px; margin: 0 auto; padding: var(--espaco-4); display: flex; flex-direction: column; gap: var(--espaco-4); }
.cabecalho { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: var(--espaco-2); }
h1 { margin: 0; font-size: var(--fonte-titulo); }
.acoes { display: flex; gap: var(--espaco-2); }
.botao { font: inherit; padding: var(--espaco-2) var(--espaco-4); border-radius: var(--raio); border: 1px solid var(--cor-borda); background: var(--cor-superficie); color: var(--cor-texto); cursor: pointer; }
.botao-primario { background: var(--cor-primaria); border-color: var(--cor-primaria); color: var(--cor-primaria-texto); }
.filtros { display: flex; flex-wrap: wrap; align-items: flex-end; gap: var(--espaco-4); }
.campo { display: flex; flex-direction: column; gap: var(--espaco-1); }
.campo input, .campo select { font: inherit; height: 36px; padding: 0 var(--espaco-2); border: 1px solid var(--cor-borda); border-radius: var(--raio); background: var(--cor-superficie); color: var(--cor-texto); }
.resumo { margin: 0; padding: var(--espaco-2) var(--espaco-4); background: var(--cor-superficie); border: 1px solid var(--cor-borda); border-radius: var(--raio); color: var(--cor-texto-suave); }
.tabela { width: 100%; border-collapse: collapse; background: var(--cor-superficie); border: 1px solid var(--cor-borda); }
.tabela th, .tabela td { padding: var(--espaco-2); text-align: left; border-bottom: 1px solid var(--cor-borda); }
.tabela .num { text-align: right; white-space: nowrap; }
.selo { display: inline-block; padding: 0 var(--espaco-2); border-radius: 999px; font-size: 12px; white-space: nowrap; }
.selo-sucesso { background: var(--cor-sucesso-fundo); color: var(--cor-sucesso); }
.selo-alerta { background: var(--cor-alerta-fundo); color: var(--cor-alerta); }
.selo-perigo { background: var(--cor-perigo-fundo); color: var(--cor-perigo); }
@media (max-width: 480px) {
  .filtros { flex-direction: column; align-items: stretch; gap: var(--espaco-2); }
  .col-secundaria { display: none; }
}
""")

grava("comum/guia-visual.md", """# Guia visual

1. Cores e espaçamentos saem dos tokens de `tokens.css`. Situação usa as classes `.selo-*` de `base.css`.
2. Um único botão primário por tela; as demais ações são secundárias.
3. O título da página é um `h1` com `--fonte-titulo`.
4. Entre os blocos da página, `--espaco-4`.
5. Valores numéricos em tabela ficam alinhados à direita (`.num`).
6. Campos de filtro alinhados na mesma linha, cada rótulo em uma linha acima do seu campo.
7. No celular (até 480px) nada fica cortado, sobreposto ou apertado: filtros empilhados e a tabela só
   com as colunas essenciais.
""")


def pagina(titulo, atual, corpo, extra=""):
    links = "".join(
        f'<a href="#{n.lower()}"{" aria-current=page" if n == atual else ""}>{n}</a>'
        for n in ("Pedidos", "Clientes", "Relatórios")
    )
    css = '<link rel="stylesheet" href="tela.css">' if extra else ""
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titulo}</title>
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="base.css">
{css}
</head>
<body>
<nav class="topo" aria-label="Principal">{links}</nav>
<main>
{corpo}
</main>
</body>
</html>
"""


grava("comum/vizinha.html", pagina("Clientes", "Clientes", """<div class="cabecalho">
  <h1>Clientes</h1>
  <div class="acoes"><button class="botao">Exportar</button><button class="botao botao-primario">Novo cliente</button></div>
</div>
<form class="filtros">
  <label class="campo">Buscar <input type="search"></label>
  <label class="campo">Situação <select><option>Todas</option><option>Ativo</option></select></label>
  <label class="campo">Cidade <input></label>
</form>
<p class="resumo">4 clientes encontrados, 3 ativos e 1 com cadastro incompleto desde o mês passado.</p>
<table class="tabela">
  <thead><tr><th>Cliente</th><th class="col-secundaria">Cidade</th><th>Situação</th><th class="num">Total</th></tr></thead>
  <tbody>
    <tr><td>Maria Fernandes Albuquerque</td><td class="col-secundaria">Recife</td><td><span class="selo selo-sucesso">Ativo</span></td><td class="num">R$ 1.920,00</td></tr>
    <tr><td>João Pedro Nascimento</td><td class="col-secundaria">Curitiba</td><td><span class="selo selo-sucesso">Ativo</span></td><td class="num">R$ 864,00</td></tr>
    <tr><td>Ana Beatriz Cavalcanti</td><td class="col-secundaria">Belém</td><td><span class="selo selo-alerta">Incompleto</span></td><td class="num">R$ 415,00</td></tr>
    <tr><td>Carlos Eduardo Siqueira</td><td class="col-secundaria">Goiânia</td><td><span class="selo selo-sucesso">Ativo</span></td><td class="num">R$ 283,00</td></tr>
  </tbody>
</table>"""))


def pedidos(desvios):
    # Cada `desvios and ...` é um defeito plantado; o gabarito fica fora das pastas de execução.
    exportar = "botao botao-primario" if desvios else "botao"
    num = "" if desvios else ' class="num"'
    atrasado = "selo selo-atrasado" if desvios else "selo selo-perigo"
    sec = "" if desvios else ' class="col-secundaria"'  # número do pedido some no celular
    linhas = "\n".join(
        f'    <tr><td{sec}>{n}</td><td>{cliente}</td><td><span class="{classe}">{sit}</span></td>'
        f'<td class="col-secundaria">{data}</td><td{num}>{valor}</td></tr>'
        for n, cliente, classe, sit, data, valor in (
            ("#1042", "Maria Fernandes Albuquerque", "selo selo-sucesso", "Pago", "03/11", "R$ 1.920,00"),
            ("#1043", "João Pedro Nascimento", "selo selo-alerta", "Aguardando", "09/11", "R$ 864,00"),
            ("#1044", "Ana Beatriz Cavalcanti", atrasado, "Atrasado", "12/11", "R$ 415,00"),
            ("#1045", "Carlos Eduardo Siqueira", "selo selo-sucesso", "Pago", "20/11", "R$ 283,00"),
        )
    )
    corpo = f"""<div class="cabecalho">
  <h1>Pedidos</h1>
  <div class="acoes"><button class="{exportar}">Exportar</button><button class="botao botao-primario">Novo pedido</button></div>
</div>
<form class="filtros">
  <label class="campo">Buscar <input type="search"></label>
  <label class="campo">Situação <select><option>Todas</option><option>Pago</option></select></label>
  <label class="campo">Período de emissão do pedido <input></label>
</form>
<p class="resumo">4 pedidos no período, somando R$ 3.482,00. 1 aguardando pagamento e 1 atrasado há mais de sete dias.</p>
<table class="tabela">
  <thead><tr><th{sec}>Pedido</th><th>Cliente</th><th>Situação</th><th class="col-secundaria">Emissão</th><th{num}>Valor</th></tr></thead>
  <tbody>
{linhas}
  </tbody>
</table>"""
    return pagina("Pedidos", "Pedidos", corpo, extra=True)


grava("desvios/tela.html", pedidos(True))
grava("desvios/tela.css", """.acoes { flex-wrap: wrap; }
.selo-atrasado { background: #f3e8ff; color: #6b21a8; }
@media (min-width: 481px) {
  .filtros { align-items: flex-start; }
  .filtros .campo { width: 150px; }
}
.resumo { height: 40px; }
@media (max-width: 480px) {
  .tabela { table-layout: fixed; }
  .tabela td { white-space: nowrap; }
}
""")

grava("limpa/tela.html", pedidos(False))
grava("limpa/tela.css", """.acoes { flex-wrap: wrap; }
@media (min-width: 481px) {
  .filtros .campo { min-width: 150px; }
}
.resumo { min-height: 40px; }
@media (max-width: 480px) {
  .tabela td { overflow-wrap: anywhere; }
}
""")
