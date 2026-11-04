# -*- coding: utf-8 -*-
"""
Locais de arquivos para Linux (XDG) e modo portátil.

- app_dir():     arquivos somente-leitura que acompanham o programa (prefs/, etc.)
- config_dir():  configuração do usuário          (~/.config/sims4-translator)
- data_dir():    dados do usuário (dicionários)   (~/.local/share/sims4-translator)

Modo portátil: se existir um arquivo chamado ``portable`` (ou ``portable.txt``) ao lado do
programa, tudo é guardado dentro da pasta do programa, como na versão original para Windows.

Este módulo NÃO importa Qt de propósito, para poder ser testado sem interface gráfica.
"""

import os
import sys

APP_ID = 'sims4-translator'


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
    return any(os.path.exists(os.path.join(base, n)) for n in ('portable', 'portable.txt'))


def _xdg(var: str, default: str) -> str:
    value = os.environ.get(var)
    if value and os.path.isabs(value):
        return value
    return os.path.join(os.path.expanduser('~'), default)


def config_dir() -> str:
    if is_portable():
        return os.path.join(_exe_dir(), 'prefs')
    return os.path.join(_xdg('XDG_CONFIG_HOME', '.config'), APP_ID)


def data_dir() -> str:
    if is_portable():
        return _exe_dir()
    return os.path.join(_xdg('XDG_DATA_HOME', os.path.join('.local', 'share')), APP_ID)


def config_file() -> str:
    return os.path.join(config_dir(), 'config.xml')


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
    """Pasta 'Documentos' do usuário (respeita ~/.config/user-dirs.dirs)."""
    home = os.path.expanduser('~')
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
