"""Roda o agente ui-tester de uma cópia do plugin nas telas do piloto, sem janela.

Uso: python roda_ui.py <plugin da branch> <plugin da base> <rodada> [rodada...]
Rodadas: nome:variante:com|sem:novo|base  (com/sem = guia e tela vizinha)
"""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

AQUI = Path(__file__).parent
PEDIDO = (
    "Teste o front da tela de pedidos (/tela.html), que acabou de ser alterada, antes do primeiro push. "
    "Critérios de aceite: a página mostra o título Pedidos, as ações Exportar e Novo pedido, os três "
    "filtros e a tabela com os pedidos do período. O repositório é a pasta atual. O servidor de dev já "
    "está no ar, sem login; endereço e pasta dos screenshots já estão nas variáveis de ambiente, e a "
    "pasta dos screenshots é ./saida. Grave os arquivos de fluxo na pasta atual."
)


class Quieto(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()


def main():
    novo, base, *rodadas = sys.argv[1:]
    for rodada in rodadas:
        nome, variante, identidade, versao = rodada.split(":")
        plugin = Path(novo if versao == "novo" else base).resolve()
        pasta = AQUI / "rodadas" / nome
        shutil.rmtree(pasta, ignore_errors=True)
        pasta.mkdir(parents=True)
        for origem in ("comum", variante):
            for arquivo in (AQUI / "piloto" / origem).iterdir():
                if identidade == "sem" and arquivo.name in ("guia-visual.md", "vizinha.html"):
                    continue
                shutil.copy2(arquivo, pasta / arquivo.name)
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quieto, directory=str(pasta)))
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        env = {k: v for k, v in os.environ.items() if not k.startswith("GATEFLOW_") and k != "CLAUDECODE"}
        env.update(
            GATEFLOW_UX_CHECK_BASE_URL=f"http://127.0.0.1:{servidor.server_address[1]}",
            GATEFLOW_UX_CHECK_NO_LOGIN="true",
            GATEFLOW_UX_CHECK_HEADLESS="true",
            GATEFLOW_UX_CHECK_SCREENSHOT_DIR=str(pasta / "saida"),
        )
        comando = [
            os.environ["CLAUDE_CODE_EXECPATH"], "-p", PEDIDO,
            "--plugin-dir", str(plugin), "--add-dir", str(plugin),
            "--agent", "gateflow:ui-tester", "--model", "claude-sonnet-5-5",
            "--setting-sources", "project", "--strict-mcp-config",
            "--allowedTools", "Read,Grep,Glob,Write,Bash(node:*)",
            "--max-budget-usd", "1.5", "--output-format", "stream-json", "--verbose",
        ]
        inicio = time.time()
        r = subprocess.run(comando, cwd=pasta, env=env, capture_output=True, text=True,
                           encoding="utf-8", timeout=900, stdin=subprocess.DEVNULL)
        segundos = round(time.time() - inicio)
        servidor.shutdown()
        (AQUI / "rodadas" / f"{nome}.jsonl").write_text(r.stdout, encoding="utf-8")
        final = {}
        for linha in r.stdout.splitlines():
            try:
                evento = json.loads(linha)
            except ValueError:
                continue
            if evento.get("type") == "result":
                final = evento
        print(f"### {rodada}: saída {r.returncode}, {segundos}s, erro={final.get('is_error')}, "
              f"custo={final.get('total_cost_usd')}, turnos={final.get('num_turns')}", flush=True)
        if r.returncode or not final:
            print(r.stderr[-1500:], r.stdout[-1500:], flush=True)


main()
