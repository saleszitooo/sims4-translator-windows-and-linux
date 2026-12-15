# -*- coding: utf-8 -*-
"""Constantes e utilitários compartilhados pelos scripts de empacotamento."""

import os
import shutil
import stat
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = 'TheSims4Translator'

# Apenas recursos do app: nunca inclui config.xml nem chaves de API do ambiente de build.
DATA = [
    ('prefs/interface', 'prefs/interface'),
    ('prefs/languages.xml', 'prefs'),
    ('prefs/dlc.ini', 'prefs'),
    ('resources/images/logo.png', 'resources/images'),
]

DOCS = [
    'LICENSE',
    'NOTICE.md',
    'README.md',
    'CHANGELOG.md',
    'resources/fonts/LICENSE-Roboto.txt',
    'resources/fonts/LICENSE-JetBrains.txt',
]


def clean_dir(path: str) -> None:
    if os.path.exists(path):
        shutil.rmtree(path)


def run_pyinstaller(args) -> None:
    """Executa PyInstaller em processo isolado para evitar estado compartilhado."""
    subprocess.run([sys.executable, '-m', 'PyInstaller'] + list(args), cwd=ROOT, check=True)


def copy_docs(folder: str) -> None:
    for doc in DOCS:
        shutil.copy(os.path.join(ROOT, doc), folder)


def main_pyinstaller_args(dist_dir: str, work_dir: str, spec_dir: str, icon_path: str = None) -> list:
    args = [
        os.path.join(ROOT, 'main.py'),
        '--noconfirm',
        '--clean',
        '--windowed',
        '--name', NAME,
        '--hidden-import', 'PySide6.QtSvg',
        '--collect-submodules', 'S4TR',
        '--collect-data', 'certifi',
        '--distpath', dist_dir,
        '--workpath', work_dir,
        '--specpath', spec_dir,
        '--paths', ROOT,
    ]
    if icon_path:
        args += ['--icon', icon_path]
    for source, target in DATA:
        args += ['--add-data', os.path.join(ROOT, source) + os.pathsep + target]
    return args


def transcrypt_pyinstaller_args(build_dir: str) -> list:
    return [
        os.path.join(ROOT, 'tools', 'ts4transcrypt.py'),
        '--noconfirm',
        '--clean',
        '--onefile',
        '--console',
        '--name', 'Ts4Transcrypt',
        '--distpath', build_dir,
        '--workpath', os.path.join(build_dir, 'work'),
        '--specpath', build_dir,
        '--paths', ROOT,
    ]


def make_posix_zip(source_dir: str, zip_path: str, base_name: str = None) -> str:
    """Empacota uma pasta preservando permissões POSIX e symlinks em sistemas Unix."""
    parent = os.path.dirname(os.path.abspath(source_dir))
    root_name = base_name or os.path.basename(os.path.abspath(source_dir))
    if os.path.exists(zip_path):
        os.remove(zip_path)
    os.makedirs(os.path.dirname(os.path.abspath(zip_path)), exist_ok=True)

    with zipfile.ZipFile(zip_path, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for walk_root, dirs, files in os.walk(source_dir, followlinks=False):
            rel_dir = os.path.relpath(walk_root, source_dir)
            arc_dir = root_name if rel_dir == '.' else f'{root_name}/{rel_dir.replace(os.sep, "/")}'

            for dname in sorted(dirs):
                dpath = os.path.join(walk_root, dname)
                if os.path.islink(dpath):
                    _write_symlink(zf, dpath, f'{arc_dir}/{dname}')

            for fname in sorted(files):
                fpath = os.path.join(walk_root, fname)
                arcname = f'{arc_dir}/{fname}'
                if os.path.islink(fpath):
                    _write_symlink(zf, fpath, arcname)
                else:
                    mode = stat.S_IMODE(os.lstat(fpath).st_mode)
                    info = zipfile.ZipInfo.from_file(fpath, arcname)
                    info.external_attr = (stat.S_IFREG | mode) << 16
                    info.compress_type = zipfile.ZIP_DEFLATED
                    with open(fpath, 'rb') as fp:
                        zf.writestr(info, fp.read())
    return zip_path


def _write_symlink(zf: zipfile.ZipFile, src_path: str, arcname: str) -> None:
    target = os.readlink(src_path)
    info = zipfile.ZipInfo(arcname)
    info.create_system = 3  # Unix
    info.external_attr = (stat.S_IFLNK | 0o777) << 16
    zf.writestr(info, target.encode('utf-8'))
