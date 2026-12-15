# -*- coding: utf-8 -*-
"""
Gravação segura: escreve num arquivo temporário na mesma pasta e só depois troca pelo destino.
Se algo falhar no meio (disco cheio, jogo com o arquivo aberto no Windows...), o arquivo antigo
continua inteiro. Sem dependência de Qt.
"""

import contextlib
import os
import stat
import tempfile


def _default_mode() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return 0o666 & ~mask


@contextlib.contextmanager
def atomic_path(target: str):
    target = os.path.realpath(target)  # não substitui um link simbólico por um arquivo comum
    try:
        mode = stat.S_IMODE(os.stat(target).st_mode)
    except OSError:
        mode = _default_mode()

    fd, temp = tempfile.mkstemp(prefix='.s4tr_', suffix='.tmp', dir=os.path.dirname(target))
    os.close(fd)
    try:
        yield temp
        os.chmod(temp, mode)  # o mkstemp cria com 0600
        os.replace(temp, target)
    finally:
        if os.path.exists(temp):
            os.remove(temp)


def atomic_write(target: str, data: bytes) -> None:
    with atomic_path(target) as temp:
        with open(temp, 'wb') as fp:
            fp.write(data)


def unique_backup_path(path: str) -> str:
    """mod.package.backup, mod.package.backup2, ... — um backup existente nunca é sobrescrito."""
    candidate = path + '.backup'
    number = 2
    while os.path.exists(candidate):
        candidate = f'{path}.backup{number}'
        number += 1
    return candidate
