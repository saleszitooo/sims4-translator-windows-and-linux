#!/usr/bin/env bash
# Gera o AppImage (Linux x86_64) com suporte a atualizações automáticas
# (GitHub Releases integrado via utils/updater.py + metadados .zsync se zsyncmake existir).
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

echo "==> Usando Python: $PY"
if ! "$PY" -c "import PySide6.QtSvg, requests, cryptography, certifi" >/dev/null 2>&1; then
    echo "==> Instalando dependências base..."
    "$PY" -m pip install -q -r "$HERE/requirements.txt"
fi

if ! "$PY" -m PyInstaller --version >/dev/null 2>&1; then
    echo "==> Instalando PyInstaller..."
    "$PY" -m pip install "pyinstaller>=6.6,<7"
fi

echo "==> Verificando recursos Qt..."
"$PY" "$HERE/tools/rcc_extract.py" --check >/dev/null

echo "==> Gerando AppImage (com atualizador automático integrado)..."
"$PY" "$HERE/tools/build_appimage.py"

APPIMAGE="$HERE/dist/The_Sims_4_Translator-x86_64.AppImage"
if [ ! -x "$APPIMAGE" ]; then
    echo "Erro: AppImage não encontrado em $APPIMAGE" >&2
    exit 1
fi

echo "==> Executando smoke test no AppImage..."
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
"$PY" "$HERE/tools/make_sample.py" "$TMP_DIR/sample.package"
QT_QPA_PLATFORM=offscreen "$APPIMAGE" --appimage-extract-and-run --smoke-test "$TMP_DIR/sample.package"

echo ""
echo "================================================================="
echo "AppImage gerado com sucesso!"
echo "  AppImage : $APPIMAGE"
if [ -f "${APPIMAGE}.zsync" ]; then
    echo "  Zsync    : ${APPIMAGE}.zsync"
fi
echo "  Chaves   : $HERE/dist/ts4transcrypt-linux-x86_64.tar.gz"
echo "  Atualizações automáticas: habilitadas (Menu Ferramentas -> Atualizações)"
echo "================================================================="
