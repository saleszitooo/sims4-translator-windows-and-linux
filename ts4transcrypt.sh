#!/bin/sh
# Descriptografa e mostra as chaves de API salvas (veja tools/ts4transcrypt.py).
# Uso: ./ts4transcrypt.sh --<usuario>_Apikeys_Crypted.TS4CRYPT
HERE="$(dirname "$(readlink -f "$0" 2>/dev/null || echo "$0")")"

if [ -x "$HERE/Ts4Transcrypt" ]; then
    exec "$HERE/Ts4Transcrypt" "$@"
fi

if command -v python3 >/dev/null 2>&1; then
    PY=python3
elif command -v python >/dev/null 2>&1; then
    PY=python
else
    echo "Python 3 não encontrado. Instale o Python ou use o executável empacotado." >&2
    exit 1
fi

exec "$PY" "$HERE/tools/ts4transcrypt.py" "$@"
