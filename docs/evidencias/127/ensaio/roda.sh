#!/usr/bin/env bash
# Ensaio do gasto do chat da fila. Uso, na raiz do repositório do plugin:
#   bash roda.sh <antes|depois> <ref do git com o plugin> <pasta de trabalho, fora do repositório>
# Precisa de CLAUDE_CODE_EXECPATH (ou troque por `claude`). Sonnet com esforço baixo, o recomendado para o chat.
set -euo pipefail
variante=$1 ref=$2 base=$3/$variante
aqui=$(cd "$(dirname "$0")" && pwd)
claude=${CLAUDE_CODE_EXECPATH:-claude}
rm -rf "$base" && mkdir -p "$base/plugin" "$base/repo"
git archive "$ref" | tar -x -C "$base/plugin"
python "$aqui/roteiro.py" "$base" > /dev/null
cp "$aqui/gerente_de_ensaio.py" "$base/plugin/tools/gerente.py"
cp "$base/roteiro-$variante.json" "$base/plugin/tools/roteiro.json"
cp "$aqui/lista_mcp.py" "$base/lista_mcp.py"
python - "$base" <<'FIM'
import json, sys
from pathlib import Path
base = Path(sys.argv[1]).resolve()
(base / "mcp.json").write_text(json.dumps({"mcpServers": {"lista": {
    "command": "python", "args": ["-u", str(base / "lista_mcp.py")]}}}), encoding="utf-8")
FIM
git -C "$base/repo" init -q && git -C "$base/repo" commit -q --allow-empty -m inicio
sessao=$(python -c "import uuid; print(uuid.uuid4())")
troca='{"enabledPlugins": {"gateflow@gateflow": false, "gateflow@inline": true}}'
comum=(-p --model sonnet --effort low --permission-mode auto --max-budget-usd 1.50 --output-format stream-json
       --verbose --plugin-dir "$base/plugin" --settings "$troca" --mcp-config "$base/mcp.json"
       --allowedTools mcp__lista__TodoWrite)
cd "$base/repo"
echo "/gateflow:fila" | "$claude" "${comum[@]}" --session-id "$sessao" > "$base/turno-1.jsonl" 2>&1 || true
echo "sim, retoma" | "$claude" "${comum[@]}" --resume "$sessao" > "$base/turno-2.jsonl" 2>&1 || true
python "$aqui/resultado.py" "$base"
