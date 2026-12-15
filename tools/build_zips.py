#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gera os pacotes .zip portáteis do Windows (.exe) e do Linux diretamente no Linux:
  - Linux portátil:   dist/TheSims4Translator-linux-x64.zip
  - Windows portátil: dist/TheSims4Translator-windows-x64.zip (via Wine + Python Windows + PyInstaller)

Uso direto ou via ./gerar_zips.sh:
    python3 tools/build_zips.py             # gera ambos (.zip Linux e .zip Windows)
    python3 tools/build_zips.py --linux     # só Linux portátil
    python3 tools/build_zips.py --windows   # só Windows portátil
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import build_appimage  # noqa: E402
from tools.build_common import NAME, clean_dir, make_posix_zip  # noqa: E402
from tools.make_sample import make_sample  # noqa: E402

DEFAULT_WIN_PYTHON_URL = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe'


def default_cache_dir() -> str:
    env_dir = os.environ.get('S4TR_WINBUILD_CACHE', '').strip()
    if env_dir:
        return os.path.abspath(env_dir)
    xdg_cache = os.environ.get('XDG_CACHE_HOME', '').strip() or os.path.join(os.path.expanduser('~'), '.cache')
    return os.path.join(xdg_cache, 's4tr-winbuild')


def ensure_linux_pyinstaller() -> None:
    try:
        subprocess.run(
            [sys.executable, '-m', 'PyInstaller', '--version'],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        print('==> Instalando PyInstaller no Python Linux...')
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'pyinstaller>=6.6,<7'], check=True)


def build_linux_zip(skip_smoke: bool = False) -> str:
    """Compila o executável portátil do Linux e gera dist/TheSims4Translator-linux-x64.zip."""
    if not sys.platform.startswith('linux'):
        sys.exit('O build portátil do Linux deve ser executado no Linux.')

    ensure_linux_pyinstaller()

    dist_dir = os.path.join(ROOT, 'dist')
    build_root = os.path.join(ROOT, 'build')
    os.makedirs(dist_dir, exist_ok=True)
    os.makedirs(build_root, exist_ok=True)

    print('==> Compilando executável portátil Linux (PyInstaller)...')
    folder = build_appimage.build_main_program(dist_dir, build_root)
    build_appimage.build_transcrypt_tool(folder, build_root)

    if not skip_smoke:
        print('==> Testando binário portátil Linux...')
        exe = os.path.join(folder, NAME)
        with tempfile.TemporaryDirectory() as tmp:
            sample_pkg = os.path.join(tmp, 'sample.package')
            make_sample(sample_pkg)
            env = dict(os.environ)
            env['QT_QPA_PLATFORM'] = 'offscreen'
            subprocess.run([exe, '--smoke-test', sample_pkg], env=env, check=True)

    zip_path = os.path.join(dist_dir, f'{NAME}-linux-x64.zip')
    print(f'==> Compactando {zip_path} (preservando permissões executáveis)...')
    make_posix_zip(folder, zip_path, base_name=NAME)
    print('Pronto (Linux):', zip_path)
    return zip_path


def _wine_env(wineprefix: str) -> dict:
    env = dict(os.environ)
    env['WINEPREFIX'] = wineprefix
    env['WINEARCH'] = 'win64'
    env['WINEDEBUG'] = '-all'
    # Impede janelas interativas de instalação de Mono/Gecko no Wine.
    env['WINEDLLOVERRIDES'] = 'mscoree,mshtml='
    env['PYTHONUTF8'] = '1'
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PIP_DISABLE_PIP_VERSION_CHECK'] = '1'
    return env


def _wait_wineserver(env: dict) -> None:
    ws = shutil.which('wineserver')
    if ws:
        subprocess.run([ws, '-w'], env=env, check=False)


def _download_with_progress(url: str, dest: str) -> None:
    tmp_dest = dest + '.part'
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f'==> Baixando Python Windows 64-bit: {url}')
    last_pct = [-1]

    def hook(blocks, block_size, total_size):
        if total_size > 0:
            pct = min(100, int(blocks * block_size * 100 / total_size))
            if pct >= last_pct[0] + 10 or pct == 100:
                last_pct[0] = pct
                print(f'    download: {pct}%', flush=True)

    try:
        urllib.request.urlretrieve(url, tmp_dest, reporthook=hook)
        os.replace(tmp_dest, dest)
    except Exception:
        if os.path.exists(tmp_dest):
            os.remove(tmp_dest)
        raise


def _ensure_wine_python(cache_dir: str, win_python_url: str) -> tuple[str, dict]:
    wine_bin = shutil.which('wine')
    if not wine_bin:
        sys.exit(
            'Erro: Wine não encontrado no PATH.\n'
            'Instale o Wine (ex.: sudo apt install wine) para gerar o .zip Windows (.exe) no Linux.'
        )

    os.makedirs(cache_dir, exist_ok=True)
    wineprefix = os.path.join(cache_dir, 'wine64')
    env = _wine_env(wineprefix)

    py_win_posix = os.path.join(wineprefix, 'drive_c', 'Python312', 'python.exe')
    py_win_cmd = r'C:\Python312\python.exe'

    if not os.path.isfile(os.path.join(wineprefix, 'system.reg')):
        print(f'==> Inicializando prefixo Wine 64-bit em {wineprefix}...')
        subprocess.run([wine_bin, 'wineboot', '--init'], env=env, check=True)
        _wait_wineserver(env)

    if not os.path.isfile(py_win_posix):
        installer = os.path.join(cache_dir, os.path.basename(win_python_url))
        if not os.path.isfile(installer):
            _download_with_progress(win_python_url, installer)
        print('==> Instalando Python 3.12 Windows dentro do Wine (modo silencioso)...')
        subprocess.run(
            [
                wine_bin,
                installer,
                '/quiet',
                'InstallAllUsers=0',
                'PrependPath=1',
                'Include_doc=0',
                'Include_test=0',
                r'TargetDir=C:\Python312',
            ],
            env=env,
            check=True,
        )
        _wait_wineserver(env)

    if not os.path.isfile(py_win_posix):
        sys.exit(f'Erro: python.exe não encontrado após instalação em {py_win_posix}')

    # Garante pip e dependências Windows dentro do prefixo Wine.
    pip_check = subprocess.run(
        [wine_bin, py_win_cmd, '-m', 'pip', '--version'],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if pip_check.returncode != 0:
        print('==> Habilitando pip no Python Windows...')
        subprocess.run([wine_bin, py_win_cmd, '-m', 'ensurepip', '--upgrade'], env=env, check=True)

    dep_check = subprocess.run(
        [
            wine_bin,
            py_win_cmd,
            '-c',
            'import PySide6.QtSvg, requests, cryptography, certifi, PyInstaller',
        ],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    if dep_check.returncode != 0:
        print('==> Instalando dependências Windows no Wine (PySide6, PyInstaller, etc.)...')
        subprocess.run([wine_bin, py_win_cmd, '-m', 'pip', 'install', '--upgrade', 'pip'], env=env, check=True)
        subprocess.run(
            [
                wine_bin,
                py_win_cmd,
                '-m',
                'pip',
                'install',
                '-r',
                'requirements.txt',
                'pyinstaller>=6.6,<7',
            ],
            cwd=ROOT,
            env=env,
            check=True,
        )

    return py_win_cmd, env


def build_windows_zip(
    cache_dir: str = None,
    win_python_url: str = DEFAULT_WIN_PYTHON_URL,
    skip_smoke: bool = False,
) -> str:
    """Compila o .exe do Windows sob Wine (ou Windows nativo) e gera dist/TheSims4Translator-windows-x64.zip."""
    dist_dir = os.path.join(ROOT, 'dist')
    zip_path = os.path.join(dist_dir, f'{NAME}-windows-x64.zip')

    if sys.platform == 'win32':
        subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'build_windows.py')], cwd=ROOT, check=True)
        return zip_path

    cache = cache_dir or default_cache_dir()
    py_win_cmd, env = _ensure_wine_python(cache, win_python_url)
    wine_bin = shutil.which('wine')

    print('==> Compilando TheSims4Translator.exe e Ts4Transcrypt.exe via Wine...')
    clean_dir(os.path.join(dist_dir, NAME))
    subprocess.run([wine_bin, py_win_cmd, r'tools\build_windows.py'], cwd=ROOT, env=env, check=True)

    exe_win_posix = os.path.join(dist_dir, NAME, f'{NAME}.exe')
    if not os.path.isfile(exe_win_posix):
        sys.exit(f'Erro: {exe_win_posix} não foi gerado.')

    if not skip_smoke:
        print('==> Executando smoke test no TheSims4Translator.exe via Wine...')
        smoke_dir = os.path.join(ROOT, 'build', 'windows')
        os.makedirs(smoke_dir, exist_ok=True)
        smoke_pkg_posix = os.path.join(smoke_dir, 'smoke_sample.package')
        make_sample(smoke_pkg_posix)
        try:
            smoke_env = dict(env)
            smoke_env['QT_QPA_PLATFORM'] = 'offscreen'
            subprocess.run(
                [wine_bin, rf'dist\{NAME}\{NAME}.exe', '--smoke-test', r'build\windows\smoke_sample.package'],
                cwd=ROOT,
                env=smoke_env,
                check=True,
            )
        finally:
            if os.path.exists(smoke_pkg_posix):
                os.remove(smoke_pkg_posix)

    print('Pronto (Windows):', zip_path)
    return zip_path


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description='Gera os pacotes .zip portáteis do Sims 4 Translator (Linux e Windows via Wine).'
    )
    parser.add_argument('--linux', action='store_true', help='Gera apenas dist/TheSims4Translator-linux-x64.zip')
    parser.add_argument('--windows', action='store_true', help='Gera apenas dist/TheSims4Translator-windows-x64.zip')
    parser.add_argument('--skip-smoke', action='store_true', help='Pula o smoke test dos binários gerados')
    parser.add_argument('--cache-dir', default=None, help='Pasta de cache do prefixo Wine/Python Windows')
    parser.add_argument('--win-python-url', default=DEFAULT_WIN_PYTHON_URL, help='URL do instalador Python Windows 64-bit')
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    do_linux = args.linux or not args.windows
    do_windows = args.windows or not args.linux

    generated = []
    if do_linux:
        generated.append(build_linux_zip(skip_smoke=args.skip_smoke))
    if do_windows:
        generated.append(
            build_windows_zip(
                cache_dir=args.cache_dir,
                win_python_url=args.win_python_url,
                skip_smoke=args.skip_smoke,
            )
        )

    print('\nPacotes portáteis gerados:')
    for item in generated:
        print(' -', item)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
