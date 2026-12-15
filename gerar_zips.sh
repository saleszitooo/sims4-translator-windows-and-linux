#!/usr/bin/env bash
# Gera os pacotes .zip portáteis do Windows (.exe via Wine) e do Linux aqui no Linux:
#   ./gerar_zips.sh            -> gera ambos (Linux .zip e Windows .zip)
#   ./gerar_zips.sh --linux    -> gera apenas dist/TheSims4Translator-linux-x64.zip
#   ./gerar_zips.sh --windows  -> gera apenas dist/TheSims4Translator-windows-x64.zip
set -euo pipefail

HERE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
cd "$HERE"

if [ -x "$HERE/.venv/bin/python3" ]; then
    PY="$HERE/.venv/bin/python3"
elif command -v python3 >/dev/null 2>&1; then
    PY="$(command -v python3)"
else
    echo "Erro: python3 não encontrado." >&2
    exit 1
fi

echo "==> Verificando dependências base no Python Linux ($PY)..."
if ! "$PY" -c "import PySide6.QtSvg, requests, cryptography, certifi" >/dev/null 2>&1; then
    "$PY" -m pip install -q -r "$HERE/requirements.txt"
fi
"$PY" "$HERE/tools/rcc_extract.py" --check >/dev/null

exec "$PY" "$HERE/tools/build_zips.py" "$@"
