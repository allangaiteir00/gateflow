"""Servidor MCP de ensaio com uma ferramenta `TodoWrite`: o `claude -p` não tem a lista de tarefas do app, e
esta faz o papel dela para medir a chamada. Grava cada lista recebida em `listas.jsonl`, ao lado."""
import json
import sys
from pathlib import Path

sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
registro = Path(__file__).resolve().parent / "listas.jsonl"
FERRAMENTA = {
    "name": "TodoWrite",
    "description": "Lista de tarefas do app. Cada chamada substitui a lista inteira.",
    "inputSchema": {"type": "object", "required": ["todos"], "properties": {"todos": {
        "type": "array", "items": {"type": "object", "required": ["content", "status"], "properties": {
            "content": {"type": "string"}, "activeForm": {"type": "string"},
            "status": {"type": "string", "enum": ["pending", "in_progress", "completed"]}}}}}},
}
for linha in sys.stdin:
    if not linha.strip():
        continue
    pedido = json.loads(linha)
    if "id" not in pedido:
        continue
    metodo, parametros = pedido.get("method"), pedido.get("params") or {}
    if metodo == "initialize":
        resposta = {"protocolVersion": parametros.get("protocolVersion", "2024-11-05"),
                    "capabilities": {"tools": {}}, "serverInfo": {"name": "lista", "version": "1"}}
    elif metodo == "tools/list":
        resposta = {"tools": [FERRAMENTA]}
    elif metodo == "tools/call":
        with registro.open("a", encoding="utf-8") as arquivo:
            arquivo.write(json.dumps(parametros.get("arguments"), ensure_ascii=False) + "\n")
        resposta = {"content": [{"type": "text", "text": "Lista atualizada."}]}
    else:
        resposta = {}
    print(json.dumps({"jsonrpc": "2.0", "id": pedido["id"], "result": resposta}), flush=True)
