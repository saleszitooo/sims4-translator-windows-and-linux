#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Troca o conteúdo de UM arquivo dentro de resources/resource_rc.py (formato rcc do Qt 6),
sem precisar do Qt/pyside6-rcc. Ajusta sozinho os deslocamentos de quem vem depois no blob.

Uso:  python3 tools/rcc_pack.py resources/resource_rc.py theme.qss resources/theme.qss resources/resource_rc.py

Depois, confira com:  python3 tools/rcc_extract.py --check
"""
import struct
import sys
import zlib

NODE = 22


def load_blobs(rc_path):
    src = open(rc_path, encoding='utf-8').read()
    head, data_lit, rest = src.partition("qt_resource_data = ")
    names_mark = "\nqt_resource_name = "
    struct_mark = "\nqt_resource_struct = "
    tail_mark = "\ndef qInitResources"
    i1 = rest.index(names_mark)
    i2 = rest.index(struct_mark)
    i3 = rest.index(tail_mark)
    data_src = data_lit + rest[:i1]
    names_src = rest[i1 + 1:i2]
    struct_src = rest[i2 + 1:i3]
    tail = rest[i3 + 1:]
    ns = {}
    exec(compile(data_src, 'data', 'exec'), ns)
    exec(compile(names_src, 'names', 'exec'), ns)
    exec(compile(struct_src, 'struct_', 'exec'), ns)
    return head, ns['qt_resource_data'], ns['qt_resource_name'], ns['qt_resource_struct'], tail


def node_offset(i):
    return i * NODE


def read_node(struct_, i):
    o = node_offset(i)
    name_off, flags = struct.unpack_from('>IH', struct_, o)
    a, b = struct.unpack_from('>II', struct_, o + 6)
    return name_off, flags, a, b


def name_at(names, off):
    length = struct.unpack_from('>H', names, off)[0]
    return names[off + 6: off + 6 + length * 2].decode('utf-16-be')


def walk(data, names, struct_):
    """-> {path: (node_index, flags, b_offset, block_len)}"""
    out = {}

    def rec(i, prefix):
        name_off, flags, a, b = read_node(struct_, i)
        name = name_at(names, name_off) if name_off or i else ''
        path = (prefix + '/' + name) if name else prefix
        if flags & 0x02:
            for c in range(b, b + a):
                rec(c, path)
        else:
            size = struct.unpack_from('>I', data, b)[0]
            out[path.lstrip('/')] = (i, flags, b, 4 + size)

    rec(0, '')
    return out


def py_bytes_literal(data: bytes) -> str:
    """Um literal bytes válido, uma linha só (não precisa parecer com o do rcc)."""
    return repr(data)


def replace_file(rc_path, out_path, target_path, new_content: bytes):
    head, data, names, struct_, tail = load_blobs(rc_path)
    files = walk(data, names, struct_)
    if target_path not in files:
        raise SystemExit(f'{target_path!r} não encontrado; existentes: {sorted(files)}')
    idx, flags, b, old_block_len = files[target_path]

    compressed = bool(flags & 0x01)
    if compressed:
        payload = struct.pack('>I', len(new_content)) + zlib.compress(new_content, 9)
    else:
        payload = new_content
    new_block = struct.pack('>I', len(payload)) + payload
    delta = len(new_block) - old_block_len

    new_data = data[:b] + new_block + data[b + old_block_len:]

    struct_ = bytearray(struct_)
    n_nodes = len(struct_) // NODE
    for i in range(n_nodes):
        name_off, nflags, a, nb = read_node(bytes(struct_), i)
        if not (nflags & 0x02) and nb > b:  # arquivo, posicionado depois do bloco trocado
            o = node_offset(i) + 6
            struct.pack_into('>II', struct_, o, a, nb + delta)
    struct_ = bytes(struct_)

    with open(out_path, 'w', encoding='utf-8', newline='') as fp:
        fp.write(head)
        fp.write('qt_resource_data = ' + py_bytes_literal(new_data) + '\n')
        fp.write('qt_resource_name = ' + py_bytes_literal(names) + '\n')
        fp.write('qt_resource_struct = ' + py_bytes_literal(struct_) + '\n')
        fp.write(tail)

    return idx, old_block_len, len(new_block)


if __name__ == '__main__':
    rc_path, target, content_path, out_path = sys.argv[1:5]
    with open(content_path, 'rb') as fp:
        content = fp.read()
    print(replace_file(rc_path, out_path, target, content))
