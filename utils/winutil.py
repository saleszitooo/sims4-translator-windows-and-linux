# -*- coding: utf-8 -*-
"""
Consultas específicas do Windows (registro e API). É o único módulo que usa winreg/ctypes.windll;
em outros sistemas todas as funções devolvem vazio. Sem dependência de Qt.
"""

import locale
import os
import sys

IS_WINDOWS = sys.platform == 'win32'


def _registry(hive: str, key: str, name: str):
    if not IS_WINDOWS:
        return None
    import winreg
    root = {'HKCU': winreg.HKEY_CURRENT_USER, 'HKLM': winreg.HKEY_LOCAL_MACHINE}[hive]
    try:
        with winreg.OpenKey(root, key) as handle:
            return winreg.QueryValueEx(handle, name)[0]
    except OSError:
        return None


def documents_dir():
    value = _registry('HKCU', r'Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders', 'Personal')
    return os.path.expandvars(value) if value else None


def ui_language():
    """Idioma do Windows, ex.: 'pt_BR'."""
    if not IS_WINDOWS:
        return None
    import ctypes
    try:
        return locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage())
    except (AttributeError, OSError):
        return None


def steam_root():
    return _registry('HKCU', r'Software\Valve\Steam', 'SteamPath')


def game_install_dirs():
    result = []
    for key in (r'SOFTWARE\Maxis\The Sims 4', r'SOFTWARE\WOW6432Node\Maxis\The Sims 4'):
        value = _registry('HKLM', key, 'Install Dir')
        if value:
            result.append(value)
    return result


def set_app_id(app_id: str) -> None:
    """Faz a barra de tarefas usar o ícone do programa."""
    if not IS_WINDOWS:
        return
    import ctypes
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)
    except (AttributeError, OSError):
        pass
