# -*- coding: utf-8 -*-
"""
Exportação da tradução (STBL, XML, XML do Deaderpool, JSON e binário do Sims 4 Studio).
Recebe os registros da tabela e grava os arquivos. Sem dependência de Qt.
"""

import os
from xml.etree import ElementTree

from packer.s4s import dump_json
from packer.stbl import Stbl
from utils.atomic import atomic_write
from utils.constants import EXPORT_STBL, EXPORT_XML, EXPORT_XML_DP, EXPORT_JSON_S4S, EXPORT_BINARY_S4S
from utils.text import text_to_edit, text_to_stbl, prettify

EXTENSIONS = {EXPORT_STBL: 'stbl', EXPORT_XML: 'xml', EXPORT_XML_DP: 'xml',
              EXPORT_JSON_S4S: 'json', EXPORT_BINARY_S4S: 'binary'}

# formatos em que um arquivo guarda uma única tabela de strings
SINGLE_TABLE = (EXPORT_STBL, EXPORT_BINARY_S4S)


def target_rid(item):
    """Recurso no idioma de destino."""
    return item.resource.convert_instance()


def _stbl(items) -> bytes:
    table = Stbl(target_rid(items[0]))
    for item in items:
        table.add(item.id, item.translate)
    return table.binary


def _xml(items) -> bytes:
    root = ElementTree.Element('STBLXMLResources')
    content = ElementTree.SubElement(root, 'Content')
    tables = {}

    for item in items:
        rid = target_rid(item)
        if rid not in tables:
            tables[rid] = ElementTree.SubElement(content, 'Table')
            tables[rid].set('instance', rid.str_instance)
            tables[rid].set('group', rid.str_group)

        string = ElementTree.SubElement(tables[rid], 'String')
        string.set('id', '{:08x}'.format(item.id))
        ElementTree.SubElement(string, 'Source').text = text_to_edit(item.source)
        ElementTree.SubElement(string, 'Dest').text = text_to_edit(item.translate)
        if item.comment:
            ElementTree.SubElement(string, 'Comment').text = item.comment

    return prettify(root)


def _xml_dp(items) -> bytes:
    root = ElementTree.Element('StblData')
    content = ElementTree.SubElement(root, 'TextStringDefinitions')
    for item in items:
        string = ElementTree.SubElement(content, 'TextStringDefinition')
        string.set('InstanceID', '0x{:08X}'.format(item.id))
        string.set('TextString', text_to_stbl(item.translate))
    return prettify(root)


def _json(items) -> bytes:
    return dump_json(target_rid(items[0]).language,
                     [(item.id, text_to_stbl(item.translate)) for item in items])


BUILDERS = {EXPORT_STBL: _stbl, EXPORT_XML: _xml, EXPORT_XML_DP: _xml_dp,
            EXPORT_JSON_S4S: _json, EXPORT_BINARY_S4S: _stbl}


def needs_directory(kind: int, items, split: bool) -> bool:
    """Precisa de uma pasta (vários arquivos) em vez de um único arquivo?"""
    return split or (kind in SINGLE_TABLE and len({target_rid(i) for i in items}) > 1)


def _group(items, key):
    groups = {}
    for item in items:
        groups.setdefault(key(item), []).append(item)
    return groups


def export(kind: int, items: list, filename: str = None, directory: str = None,
           package_name=None) -> list:
    """
    filename:  tudo num arquivo.
    directory: um arquivo por instância; com package_name (função chave -> nome), um por pacote.
    Devolve a lista de arquivos gravados.
    """
    if not items:
        return []

    build = BUILDERS[kind]
    outputs = []

    if filename:
        outputs.append((filename, build(items)))

    elif directory:
        if package_name:
            groups = {}
            used = set()
            for key, group in _group(items, lambda i: i.package).items():
                name = package_name(key)
                number = 2
                while name.lower() in used:  # dois mods com o mesmo nome em pastas diferentes
                    name = f'{package_name(key)}_{number}'
                    number += 1
                used.add(name.lower())
                groups[name] = group
        else:
            groups = {rid.filename: group for rid, group in _group(items, target_rid).items()}

        for name, group in groups.items():
            outputs.append((os.path.join(directory, f'{name}.{EXTENSIONS[kind]}'), build(group)))

    for path, data in outputs:
        atomic_write(path, data)

    return [path for path, _ in outputs]
