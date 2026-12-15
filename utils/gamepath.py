# -*- coding: utf-8 -*-
"""
Detecção automática das pastas do The Sims 4: no Windows (EA app, Origin, Steam) e no Linux
(Steam/Proton, Lutris, Heroic, Wine).
Sem dependência de Qt.
"""

import os
import re
from typing import List

from utils import paths, winutil

STEAM_APPID = '1222670'  # The Sims 4

_STEAM_ROOTS = (
    '~/.local/share/Steam',
    '~/.steam/steam',
    '~/.steam/root',
    '~/.var/app/com.valvesoftware.Steam/.local/share/Steam',
    '~/snap/steam/common/.local/share/Steam',
)

_WINE_PREFIXES = (
    '~/Games/the-sims-4',
    '~/Games/the-sims-4-ea-app',
    '~/Games/origin',
    '~/Games/ea-app',
    '~/Games/Heroic/Prefixes/default/The Sims 4',
    '~/.wine',
)

_GAME_SUBDIRS = (
    'drive_c/Program Files/EA Games/The Sims 4',
    'drive_c/Program Files (x86)/Origin Games/The Sims 4',
    'drive_c/Program Files/Electronic Arts/The Sims 4',
    'drive_c/Program Files/Steam/steamapps/common/The Sims 4',
)


def _expand(paths) -> List[str]:
    return [os.path.expanduser(p) for p in paths]


def _steam_roots() -> List[str]:
    if not paths.IS_WINDOWS:
        return _expand(_STEAM_ROOTS)
    program_files = os.environ.get('ProgramFiles(x86)') or r'C:\Program Files (x86)'
    roots = [winutil.steam_root(), os.path.join(program_files, 'Steam')]
    return [os.path.normpath(r) for r in roots if r]


def _steam_libraries() -> List[str]:
    """Lê libraryfolders.vdf para achar bibliotecas Steam em outros discos."""
    libs = []
    for root in _steam_roots():
        vdf = os.path.join(root, 'steamapps', 'libraryfolders.vdf')
        if not os.path.isdir(root):
            continue
        libs.append(root)
        try:
            with open(vdf, 'r', encoding='utf-8', errors='replace') as fp:
                for m in re.finditer(r'"path"\s+"([^"]+)"', fp.read()):
                    libs.append(m.group(1).replace('\\\\', '\\'))
        except OSError:
            pass
    seen, result = set(), []
    for lib in libs:
        real = os.path.realpath(lib)
        if real not in seen:
            seen.add(real)
            result.append(lib)
    return result


def _is_game_dir(path: str) -> bool:
    return os.path.isdir(os.path.join(path, 'Data', 'Client'))


def find_game_paths() -> List[str]:
    """Pastas de instalação do jogo encontradas (as que têm Data/Client)."""
    candidates = []
    if paths.IS_WINDOWS:
        candidates.extend(winutil.game_install_dirs())  # o que o instalador gravou no registro
        for variable in ('ProgramFiles', 'ProgramFiles(x86)'):
            base = os.environ.get(variable)
            if base:
                candidates.append(os.path.join(base, 'EA Games', 'The Sims 4'))
                candidates.append(os.path.join(base, 'Origin Games', 'The Sims 4'))
    for lib in _steam_libraries():
        candidates.append(os.path.join(lib, 'steamapps', 'common', 'The Sims 4'))
    if not paths.IS_WINDOWS:
        for prefix in _expand(_WINE_PREFIXES):
            for sub in _GAME_SUBDIRS:
                candidates.append(os.path.join(prefix, sub))
    candidates = [os.path.normpath(c) for c in candidates]
    return [c for c in dict.fromkeys(candidates) if _is_game_dir(c)]


def _documents_candidates() -> List[str]:
    docs = []
    for lib in _steam_libraries():
        docs.append(os.path.join(lib, 'steamapps', 'compatdata', STEAM_APPID, 'pfx', 'drive_c',
                                 'users', 'steamuser', 'Documents', 'Electronic Arts', 'The Sims 4'))
    for prefix in _expand(_WINE_PREFIXES):
        users = os.path.join(prefix, 'drive_c', 'users')
        try:
            names = os.listdir(users)
        except OSError:
            continue
        for user in names:
            docs.append(os.path.join(users, user, 'Documents', 'Electronic Arts', 'The Sims 4'))
            docs.append(os.path.join(users, user, 'Meus Documentos', 'Electronic Arts', 'The Sims 4'))
    docs.append(os.path.expanduser('~/Documents/Electronic Arts/The Sims 4'))
    return list(dict.fromkeys(docs))


def find_mods_dirs() -> List[str]:
    """Pastas 'Mods' do jogo encontradas."""
    if paths.IS_WINDOWS:
        return _windows_mods_dirs()
    return [os.path.join(d, 'Mods') for d in _documents_candidates()
            if os.path.isdir(os.path.join(d, 'Mods'))]


def _windows_mods_dirs() -> List[str]:
    base = os.path.join(paths.documents_dir(), 'Electronic Arts')
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return []
    # o nome da pasta muda com o idioma do jogo: "The Sims 4", "Los Sims 4", "Die Sims 4" ...
    return [os.path.join(base, n, 'Mods') for n in names
            if 'sims 4' in n.lower() and os.path.isdir(os.path.join(base, n, 'Mods'))]
