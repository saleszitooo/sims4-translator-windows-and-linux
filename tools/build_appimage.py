#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera o AppImage (Linux x86_64) com suporte a atualizações automáticas:
  - Atualizador interno via GitHub Releases (utils/updater.py)
  - Metadados --updateinformation / .zsync quando zsyncmake está instalado

Uso direto ou via ./gerar_appimage.sh:
    python3 tools/build_appimage.py

Resultados em dist/:
  - dist/The_Sims_4_Translator-x86_64.AppImage
  - dist/The_Sims_4_Translator-x86_64.AppImage.zsync (se zsyncmake disponível)
  - dist/ts4transcrypt-linux-x86_64.tar.gz
  - dist/TheSims4Translator/ (pasta executável completa)
"""

import os
import shutil
import stat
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
from utils.constants import GITHUB_REPO  # noqa: E402

import urllib.request  # noqa: E402

APPIMAGETOOL_URL = (
    'https://github.com/AppImage/appimagetool/releases/download/'
    'continuous/appimagetool-x86_64.AppImage'
)


def update_information_string(repo: str = GITHUB_REPO) -> str:
    """Retorna a string padrão gh-releases-zsync para appimagetool."""
    clean = (repo or '').strip().strip('/')
    if '/' not in clean:
        return ''
    owner, project = clean.split('/', 1)
    return f'gh-releases-zsync|{owner}|{project}|latest|The_Sims_4_Translator-*x86_64.AppImage.zsync'


def build_main_program(dist_dir: str, build_root: str) -> str:
    target_folder = os.path.join(dist_dir, NAME)
    clean_dir(target_folder)
    work_dir = os.path.join(build_root, 'linux', 'work')
    spec_dir = os.path.join(build_root, 'linux', 'spec')
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(spec_dir, exist_ok=True)

    args = main_pyinstaller_args(dist_dir, work_dir, spec_dir)
    run_pyinstaller(args)

    copy_docs(target_folder)
    return target_folder


def build_transcrypt_tool(folder: str, build_root: str) -> str:
    """Ts4Transcrypt: console separado para revelar as chaves de API (tools/ts4transcrypt.py)."""
    build_dir = os.path.join(build_root, 'linux', 'ts4transcrypt')
    args = transcrypt_pyinstaller_args(build_dir)
    run_pyinstaller(args)
    bin_dst = os.path.join(folder, 'Ts4Transcrypt')
    shutil.copy(os.path.join(build_dir, 'Ts4Transcrypt'), bin_dst)
    os.chmod(bin_dst, 0o755)
    sh_dst = os.path.join(folder, 'ts4transcrypt.sh')
    shutil.copy(os.path.join(ROOT, 'ts4transcrypt.sh'), sh_dst)
    os.chmod(sh_dst, 0o755)
    return os.path.join(build_dir, 'Ts4Transcrypt')


def build_appdir(pyinstaller_folder: str, appdir: str) -> None:
    clean_dir(appdir)

    bin_dir = os.path.join(appdir, 'usr', 'bin')
    shutil.copytree(pyinstaller_folder, bin_dir, symlinks=True)
    exe = os.path.join(bin_dir, NAME)
    os.chmod(exe, os.stat(exe).st_mode | stat.S_IEXEC)

    apps_dir = os.path.join(appdir, 'usr', 'share', 'applications')
    icons_dir = os.path.join(appdir, 'usr', 'share', 'icons', 'hicolor', '256x256', 'apps')
    mime_dir = os.path.join(appdir, 'usr', 'share', 'mime', 'packages')
    os.makedirs(apps_dir, exist_ok=True)
    os.makedirs(icons_dir, exist_ok=True)
    os.makedirs(mime_dir, exist_ok=True)

    desktop_src = os.path.join(ROOT, 'packaging', 'sims4-translator.desktop')
    desktop_dst_root = os.path.join(appdir, 'sims4-translator.desktop')
    shutil.copy(desktop_src, desktop_dst_root)
    shutil.copy(desktop_src, os.path.join(apps_dir, 'sims4-translator.desktop'))
    shutil.copy(os.path.join(ROOT, 'packaging', 'sims4-translator.xml'),
                os.path.join(mime_dir, 'sims4-translator.xml'))

    icon_src = os.path.join(ROOT, 'packaging', 'sims4-translator-256.png')
    shutil.copy(icon_src, os.path.join(appdir, 'sims4-translator.png'))
    shutil.copy(icon_src, os.path.join(icons_dir, 'sims4-translator.png'))

    apprun = os.path.join(appdir, 'AppRun')
    with open(apprun, 'w', encoding='utf-8') as f:
        f.write(
            '#!/bin/sh\n'
            'HERE="$(dirname "$(readlink -f "${0}")")"\n'
            f'exec "${{HERE}}/usr/bin/{NAME}" "$@"\n'
        )
    os.chmod(apprun, 0o755)


def fetch_appimagetool(dest: str) -> str:
    found = shutil.which('appimagetool')
    if found:
        return found
    if os.path.isfile(dest) and os.path.getsize(dest) > 100_000:
        os.chmod(dest, 0o755)
        return dest
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print('Baixando appimagetool...')
    urllib.request.urlretrieve(APPIMAGETOOL_URL, dest)
    os.chmod(dest, 0o755)
    return dest


def main():
    if sys.platform != 'linux':
        sys.exit('O AppImage só pode ser gerado no Linux (ou pelo GitHub Actions: .github/workflows/build.yml).')

    dist_dir = os.path.join(ROOT, 'dist')
    build_dir = os.path.join(ROOT, 'build')
    appdir = os.path.join(dist_dir, 'AppDir')
    os.makedirs(dist_dir, exist_ok=True)
    os.makedirs(build_dir, exist_ok=True)

    folder = build_main_program(dist_dir, build_dir)
    transcrypt_bin = build_transcrypt_tool(folder, build_dir)
    build_appdir(folder, appdir)

    tool_path = os.path.join(build_dir, 'appimagetool.AppImage')
    tool = fetch_appimagetool(tool_path)

    output = os.path.join(dist_dir, 'The_Sims_4_Translator-x86_64.AppImage')
    env = dict(os.environ)
    env.setdefault('ARCH', 'x86_64')

    cmd = [tool, '--appimage-extract-and-run']
    upd_info = update_information_string()
    if upd_info and shutil.which('zsyncmake'):
        cmd += ['--updateinformation', upd_info]
        print('Metadados de atualização AppImage (.zsync):', upd_info)
    else:
        print('Nota: atualizador interno (GitHub Releases) ativo no AppImage; zsyncmake não encontrado para .zsync extra.')
    cmd += [appdir, output]

    print('Rodando:', ' '.join(cmd))
    ret = os.spawnvpe(os.P_WAIT, cmd[0], cmd, env)
    if ret != 0:
        sys.exit('appimagetool falhou (código %s)' % ret)

    os.chmod(output, 0o755)
    print('Pronto:', output)

    transcrypt_stage = os.path.join(dist_dir, 'ts4transcrypt-linux-x86_64')
    clean_dir(transcrypt_stage)
    os.makedirs(transcrypt_stage)
    shutil.copy(transcrypt_bin, os.path.join(transcrypt_stage, 'Ts4Transcrypt'))
    os.chmod(os.path.join(transcrypt_stage, 'Ts4Transcrypt'), 0o755)
    shutil.copy(os.path.join(ROOT, 'ts4transcrypt.sh'), os.path.join(transcrypt_stage, 'ts4transcrypt.sh'))
    os.chmod(os.path.join(transcrypt_stage, 'ts4transcrypt.sh'), 0o755)
    transcrypt_archive = shutil.make_archive(
        transcrypt_stage, 'gztar', root_dir=dist_dir, base_dir='ts4transcrypt-linux-x86_64'
    )
    print('Pronto:', transcrypt_archive)


if __name__ == '__main__':
    main()
