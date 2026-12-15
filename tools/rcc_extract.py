#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extrai os arquivos embutidos em resources/resource_rc.py (formato rcc do Qt 6) sem precisar do Qt.

Uso:  python3 tools/rcc_extract.py [pasta_destino]   (padrão: resources/)
Só grava arquivos que ainda NÃO existem (as fontes .ttf ficam fora do repositório original).
Com --check, apenas compara o conteúdo embutido com os arquivos em disco.
"""
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_blobs(rc_path):
    src = open(rc_path, encoding='utf-8').read()
    src = src.replace('from PySide6 import QtCore', '')
    src = src[:src.index('def qInitResources')]
    ns = {}
    exec(compile(src, rc_path, 'exec'), ns)
    return ns['qt_resource_data'], ns['qt_resource_name'], ns['qt_resource_struct']


def extract(data, names, struct_):
    def name_at(off):
        length = struct.unpack_from('>H', names, off)[0]
        return names[off + 6: off + 6 + length * 2].decode('utf-16-be')

    NODE = 22

    def node(i):
        o = i * NODE
        name_off, flags = struct.unpack_from('>IH', struct_, o)
        a, b = struct.unpack_from('>II', struct_, o + 6)
        return name_off, flags, a, b

    out = {}

    def walk(i, prefix):
        name_off, flags, a, b = node(i)
        name = name_at(name_off) if name_off or i else ''
        path = (prefix + '/' + name) if name else prefix
        if flags & 0x02:  # diretório: a=child_count, b=first_child
            for c in range(b, b + a):
                walk(c, path)
        else:  # arquivo: a=country/lang, b=offset dos dados
            size = struct.unpack_from('>I', data, b)[0]
            blob = data[b + 4: b + 4 + size]
            if flags & 0x01:
                blob = zlib.decompress(blob[4:])
            elif flags & 0x04:
                raise SystemExit('Arquivo comprimido com zstd não suportado: ' + path)
            out[path.lstrip('/')] = blob

    walk(0, '')
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv
    dest = os.path.abspath(args[0]) if args else os.path.join(ROOT, 'resources')
    files = extract(*load_blobs(os.path.join(ROOT, 'resources', 'resource_rc.py')))
    status = 0
    for path, blob in sorted(files.items()):
        target = os.path.join(dest, path)
        if check:
            same = os.path.exists(target) and open(target, 'rb').read() == blob
            print(('OK       ' if same else 'DIFERENTE/FALTA ') + path)
            status |= not same
        elif not os.path.exists(target):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'wb') as fp:
                fp.write(blob)
            print('extraído', path, len(blob), 'bytes')
    return status


if __name__ == '__main__':
    sys.exit(main())
