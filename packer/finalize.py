# -*- coding: utf-8 -*-
"""
"Finalizar pacote": grava a tradução dentro do próprio mod (ou numa cópia). Sem dependência de Qt.

Cuidados:
- o mod original só é trocado depois que o arquivo novo foi gravado por completo;
- o backup é uma cópia que nunca sobrescreve um backup anterior;
- strings que já existiam na tabela de destino e não estão na tradução são mantidas;
- os demais recursos são copiados byte a byte, sem recomprimir.
"""

import os
import shutil

from packer.dbpf import DbpfPackage
from packer.stbl import Stbl
from utils.atomic import atomic_path, unique_backup_path


class NotAPackageError(ValueError):
    pass


def _merge(original: dict, translated: Stbl) -> Stbl:
    merged = Stbl(translated.rid)
    for key, value in original.items():
        merged.add(key, value)
    for key, value in translated.items():
        merged.add(key, value)
    return merged


def _same_file(a: str, b: str) -> bool:
    return os.path.exists(b) and os.path.samefile(a, b)


def finalize_package(source: str, target: str, tables: dict, language: str,
                     backup: bool = True, progress=None):
    """
    tables: {ResourceID de destino: Stbl}. Devolve o caminho do backup criado (ou None).
    """
    backup_path = None
    pending = dict(tables)
    by_instance = {rid.instance: rid for rid in pending}

    with atomic_path(target) as temp:
        # o pacote de origem precisa estar fechado antes da troca (exigência do Windows)
        with DbpfPackage.read(source) as src:
            if not src.is_valid():
                raise NotAPackageError(source)

            resources = list(src.search())
            if progress:
                progress(len(resources))

            if backup and _same_file(source, target):
                backup_path = unique_backup_path(source)
                shutil.copy2(source, backup_path)

            with DbpfPackage.write_direct(temp) as out:
                for rid in resources:
                    match = None
                    if rid.language == language:
                        match = rid if rid in pending else by_instance.get(rid.instance)

                    if match in pending:
                        original = Stbl(rid, src[rid].content).strings
                        out.put(match, _merge(original, pending.pop(match)).binary)
                    else:
                        out.put_raw(rid, src[rid])

                    if progress:
                        progress(None)

                for rid, table in pending.items():
                    out.put(rid, table.binary)

    return backup_path
