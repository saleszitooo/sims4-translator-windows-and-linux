# -*- coding: utf-8 -*-
import os

from packer.dbpf import DbpfPackage
from packer.resource import ResourceID
from packer.stbl import Stbl

STBL = 0x220557DA


def make_rid(lang_code=0x11, key=0x1234):
    return ResourceID(group=0x80000000, instance=(lang_code << 56) | key, type=STBL)


def test_stbl_roundtrip_unicode_and_newlines():
    rid = make_rid()
    s = Stbl(rid)
    s.add(0xDEADBEEF, 'Olá, {0.SimFirstName}! Ação e emoção — “aspas”')
    s.add(0x1, 'linha 1\nlinha 2\r\n')
    s.add(0x2, '')
    s.add(0x3, None)

    back = Stbl(rid, s.binary).strings
    assert back[0xDEADBEEF] == 'Olá, {0.SimFirstName}! Ação e emoção — “aspas”'
    assert back[0x1] == 'linha 1\\nlinha 2\\n'  # \n vira a sequência literal \n (formato do jogo)
    assert back[0x2] == '' and back[0x3] == ''


def test_package_write_then_read(tmp_path):
    path = str(tmp_path / 'saída com espaço [x].package')
    a, b = make_rid(0x11, 1), make_rid(0x00, 2)
    sa, sb = Stbl(a), Stbl(b)
    sa.add(10, 'Olá mundo')
    sb.add(10, 'Hello world')

    with DbpfPackage.write(path) as pkg:
        pkg.put(a, sa.binary)
        pkg.put(b, sb.binary)

    with open(path, 'rb') as fp:
        assert fp.read(4) == b'DBPF'

    with DbpfPackage.read(path) as pkg:
        found = set(pkg.search_stbl())
        assert found == {a, b}
        assert Stbl(a, pkg[a].content).strings == {10: 'Olá mundo'}
        assert Stbl(b, pkg[b].content).strings == {10: 'Hello world'}
        assert pkg[a].id.language == 'POR_BR'
        assert pkg[b].id.language == 'ENG_US'


def test_rewrite_same_path_like_finalize(tmp_path):
    """Reproduz o fluxo de finalização: renomeia p/ .backup, lê o backup e grava no caminho original."""
    path = str(tmp_path / 'mod.package')
    rid = make_rid(0x00, 5)
    s = Stbl(rid)
    s.add(1, 'Original')
    with DbpfPackage.write(path) as pkg:
        pkg.put(rid, s.binary)

    backup = path + '.backup'
    os.rename(path, backup)
    src = DbpfPackage(backup, mode='r')
    out = DbpfPackage(path, mode='w')
    for r in src.search():
        out.put(r, src[r].content)
    extra = make_rid(0x11, 5)
    t = Stbl(extra)
    t.add(1, 'Traduzido')
    out.put(extra, t.binary)
    src.close()
    out.commit()

    with DbpfPackage.read(path) as pkg:
        langs = sorted(r.language for r in pkg.search_stbl())
        assert langs == ['ENG_US', 'POR_BR']
    assert os.path.exists(backup)
