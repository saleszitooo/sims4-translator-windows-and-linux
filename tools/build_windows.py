#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera a versão Windows (pasta com o .exe, compactada em .zip).
Rode NO WINDOWS ou sob Wine via ./gerar_zips.sh:

    pip install -r requirements.txt "pyinstaller>=6.6,<7"
    python tools/build_windows.py

Resultado: dist/TheSims4Translator/TheSims4Translator.exe e dist/TheSims4Translator-windows-x64.zip
"""

import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.build_common import (  # noqa: E402
    NAME,
    clean_dir,
    copy_docs,
    main_pyinstaller_args,
    run_pyinstaller,
    transcrypt_pyinstaller_args,
)


def build_transcrypt_tool(folder: str, build_root: str) -> None:
    """Ts4Transcrypt.exe: console separado pra revelar as chaves de API (tools/ts4transcrypt.py)."""
    build_dir = os.path.join(build_root, 'windows', 'ts4transcrypt')
    args = transcrypt_pyinstaller_args(build_dir)
    run_pyinstaller(args)
    shutil.copy(os.path.join(build_dir, 'Ts4Transcrypt.exe'), os.path.join(folder, 'Ts4Transcrypt.exe'))
    shutil.copy(os.path.join(ROOT, 'Ts4transcrypt.bat'), os.path.join(folder, 'Ts4transcrypt.bat'))


def main():
    if sys.platform != 'win32':
        sys.exit('O .exe só pode ser gerado no Windows (ou no Linux via ./gerar_zips.sh / GitHub Actions).')

    dist_dir = os.path.join(ROOT, 'dist')
    build_root = os.path.join(ROOT, 'build')
    folder = os.path.join(dist_dir, NAME)
    clean_dir(folder)

    work_dir = os.path.join(build_root, 'windows', 'work')
    spec_dir = os.path.join(build_root, 'windows', 'spec')
    os.makedirs(dist_dir, exist_ok=True)
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(spec_dir, exist_ok=True)

    icon_path = os.path.join(ROOT, 'resources', 'logo.ico')
    args = main_pyinstaller_args(dist_dir, work_dir, spec_dir, icon_path=icon_path)
    run_pyinstaller(args)

    copy_docs(folder)
    build_transcrypt_tool(folder, build_root)

    archive = shutil.make_archive(
        os.path.join(dist_dir, NAME + '-windows-x64'),
        'zip',
        root_dir=dist_dir,
        base_dir=NAME,
    )
    print('Pronto:', archive)


if __name__ == '__main__':
    main()
