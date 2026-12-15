# -*- coding: utf-8 -*-
"""
Locais de arquivos no Linux (XDG) e no Windows (%APPDATA%), e modo portátil.

- app_dir():     arquivos somente-leitura que acompanham o programa (prefs/, etc.)
- config_dir():  configuração do usuário   (~/.config/sims4-translator  | %APPDATA%\\sims4-translator)
- data_dir():    dicionários               (~/.local/share/sims4-translator | %APPDATA%\\sims4-translator)

No Windows, se o .exe estiver numa pasta que já tem ``dictionary`` ou ``prefs\\config.xml``
(instalação do programa original), esses dados são usados direto, sem precisar copiar nada.

Modo portátil: se existir um arquivo chamado ``portable`` (ou ``portable.txt``) ao lado do
programa, tudo é guardado dentro da pasta do programa, como na versão original para Windows.

Este módulo NÃO importa Qt de propósito, para poder ser testado sem interface gráfica.
"""

import getpass
import os
import re
import sys

from utils import winutil

APP_ID = 'sims4-translator'
IS_WINDOWS = sys.platform == 'win32'


def app_dir() -> str:
    """Pasta com os arquivos que acompanham o programa (prefs/, resources/ ...)."""
    override = os.environ.get('SIMS4_TRANSLATOR_HOME')
    if override:
        return os.path.abspath(override)
    if getattr(sys, 'frozen', False):  # PyInstaller
        return getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(sys.executable)))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _exe_dir() -> str:
    if getattr(sys, 'frozen', False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return app_dir()


def is_portable() -> bool:
    base = _exe_dir()
    markers = ['portable', 'portable.txt']
    if IS_WINDOWS and getattr(sys, 'frozen', False):
        markers += ['dictionary', os.path.join('prefs', 'config.xml')]
    return any(os.path.exists(os.path.join(base, n)) for n in markers)


def _xdg(var: str, default: str) -> str:
    value = os.environ.get(var)
    if value and os.path.isabs(value):
        return value
    return os.path.join(os.path.expanduser('~'), default)


def _appdata() -> str:
    return os.environ.get('APPDATA') or os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming')


def config_dir() -> str:
    if is_portable():
        return os.path.join(_exe_dir(), 'prefs')
    if IS_WINDOWS:
        return os.path.join(_appdata(), APP_ID)
    return os.path.join(_xdg('XDG_CONFIG_HOME', '.config'), APP_ID)


def data_dir() -> str:
    if is_portable():
        return _exe_dir()
    if IS_WINDOWS:
        return os.path.join(_appdata(), APP_ID)
    return os.path.join(_xdg('XDG_DATA_HOME', os.path.join('.local', 'share')), APP_ID)


def config_file() -> str:
    return os.path.join(config_dir(), 'config.xml')


def safe_username() -> str:
    """Nome do usuário do sistema, só com caracteres seguros pra nome de arquivo."""
    name = getpass.getuser() or 'usuario'
    return re.sub(r'[^A-Za-z0-9_-]+', '_', name)


def apikeys_file() -> str:
    """Arquivo criptografado com as chaves de API (veja utils/apikeys_crypto.py)."""
    return os.path.join(config_dir(), safe_username() + '_Apikeys_Crypted.TS4CRYPT')


def default_dictionary_dir() -> str:
    return os.path.join(data_dir(), 'dictionary')


def bundled_prefs(*parts: str) -> str:
    return os.path.join(app_dir(), 'prefs', *parts)


def user_interface_dir() -> str:
    """Pasta onde o usuário pode colocar traduções extras da interface (*.xml)."""
    return os.path.join(config_dir(), 'interface')


def ensure_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def documents_dir() -> str:
    """Pasta 'Documentos' do usuário (registro do Windows ou ~/.config/user-dirs.dirs)."""
    home = os.path.expanduser('~')
    if IS_WINDOWS:
        documents = winutil.documents_dir()  # pode estar redirecionada para o OneDrive
        if documents and os.path.isdir(documents):
            return documents
    cfg = os.path.join(_xdg('XDG_CONFIG_HOME', '.config'), 'user-dirs.dirs')
    try:
        with open(cfg, 'r', encoding='utf-8') as fp:
            for line in fp:
                line = line.strip()
                if line.startswith('XDG_DOCUMENTS_DIR='):
                    value = line.split('=', 1)[1].strip().strip('"')
                    value = value.replace('$HOME', home)
                    if value and os.path.isdir(value):
                        return value
    except OSError:
        pass
    for name in ('Documents', 'Documentos'):
        candidate = os.path.join(home, name)
        if os.path.isdir(candidate):
            return candidate
    return home


def resolve_ci(path: str) -> str:
    """
    Resolve um caminho ignorando maiúsculas/minúsculas (o Linux diferencia, o Windows não).
    Se não existir, devolve o caminho original.
    """
    if os.path.exists(path):
        return path
    drive, rest = os.path.splitdrive(path)
    parts = [p for p in rest.replace('\\', '/').split('/') if p]
    current = os.sep if rest.startswith(('/', '\\')) else ''
    for part in parts:
        base = current or '.'
        try:
            names = os.listdir(base)
        except OSError:
            return path
        match = next((n for n in names if n.lower() == part.lower()), None)
        if match is None:
            return path
        current = os.path.join(current, match) if current else match
    return current or path
