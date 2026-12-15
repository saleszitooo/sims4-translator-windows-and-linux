# -*- coding: utf-8 -*-
"""Detecta se o desktop usa tema escuro. Sem dependência de Qt (a parte Qt fica no config)."""

import os
import sys
import subprocess
import configparser


def _gsettings(key: str) -> str:
    try:
        out = subprocess.run(['gsettings', 'get', 'org.gnome.desktop.interface', key],
                             capture_output=True, text=True, timeout=1.5)
        return out.stdout.strip().strip("'").lower() if out.returncode == 0 else ''
    except (OSError, subprocess.SubprocessError):
        return ''


def _kde() -> bool:
    base = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    try:
        parser.read(os.path.join(base, 'kdeglobals'), encoding='utf-8')
        scheme = parser.get('General', 'ColorScheme', fallback='')
        return 'dark' in scheme.lower()
    except (configparser.Error, OSError):
        return False


def system_prefers_dark() -> bool:
    if sys.platform == 'win32':
        return False  # no Windows quem informa é o Qt (config.is_dark_theme)
    gtk_theme = os.environ.get('GTK_THEME', '').lower()
    if gtk_theme:
        return 'dark' in gtk_theme

    scheme = _gsettings('color-scheme')
    if scheme:
        return 'dark' in scheme

    theme = _gsettings('gtk-theme')
    if theme and 'dark' in theme:
        return True

    return _kde()
