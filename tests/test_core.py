# -*- coding: utf-8 -*-
"""Pacotes, gravação segura, variáveis, substituição e exportação (sem Qt)."""
import json
import os
from collections import namedtuple

import pytest

from packer.dbpf import DbpfPackage
from packer.finalize import finalize_package, NotAPackageError
from packer.resource import ResourceID
from packer.s4s import parse_json
from packer.stbl import Stbl
from singletons.config import config
from utils import exporters, placeholders
from utils.atomic import atomic_write, unique_backup_path
from utils.constants import *
from utils.replace import compile_search, replace_text

STBL = 0x220557DA
ENG = ResourceID(group=0x80000000, instance=0x0000000000001234, type=STBL)
BR = ResourceID(group=0x80000000, instance=0x1100000000001234, type=STBL)
OTHER = ResourceID(group=1, instance=2, type=0x034AEECB)


def table(rid, strings):
    stbl = Stbl(rid)
    for key, value in strings.items():
        stbl.add(key, value)
    return stbl


def write(path, resources):
    with DbpfPackage.write(str(path)) as package:
        for rid, content in resources.items():
            package.put(rid, content)


def read(path):
    with DbpfPackage.read(str(path)) as package:
        return {rid: package[rid].content for rid in package.search()}


@pytest.fixture
def mod(tmp_path):
    path = tmp_path / 'mod.package'
    write(path, {ENG: table(ENG, {1: 'Hello', 2: 'Bye'}).binary,
                 BR: table(BR, {1: 'Antigo', 99: 'Só no destino'}).binary,
                 OTHER: b'outro recurso' * 20})
    return path


def finalize(source, target=None, backup=True, strings=None):
    return finalize_package(str(source), str(target or source), {BR: table(BR, strings or {1: 'Olá', 2: 'Tchau'})},
                            'POR_BR', backup=backup)


# ---------------------------------------------------------------- finalização
def test_finalize_keeps_destination_only_strings_and_other_resources(mod):
    finalize(mod)
    result = read(mod)
    assert Stbl(BR, result[BR]).strings == {1: 'Olá', 2: 'Tchau', 99: 'Só no destino'}
    assert result[OTHER] == b'outro recurso' * 20
    assert Stbl(ENG, result[ENG]).strings == {1: 'Hello', 2: 'Bye'}


def test_second_finalize_does_not_overwrite_the_first_backup(mod):
    original = mod.read_bytes()
    first = finalize(mod)
    second = finalize(mod, strings={1: 'Oi'})
    assert first.endswith('.backup') and second.endswith('.backup2')
    with open(first, 'rb') as fp:
        assert fp.read() == original


def test_failed_finalize_leaves_the_mod_untouched(mod, monkeypatch):
    original = mod.read_bytes()

    def disk_full(self, rid, content):
        raise OSError('disco cheio')

    monkeypatch.setattr(DbpfPackage, 'put', disk_full)
    with pytest.raises(OSError):
        finalize(mod, backup=False)
    assert mod.read_bytes() == original
    assert os.listdir(mod.parent) == ['mod.package']  # sem temporários esquecidos


def test_finalize_as_other_file_and_group_change(mod, tmp_path):
    target = tmp_path / 'copia.package'
    low = BR._replace(group=0)
    finalize_package(str(mod), str(target), {low: table(low, {1: 'Olá'})}, 'POR_BR', backup=True)
    result = read(target)
    assert BR not in result and Stbl(low, result[low]).strings[99] == 'Só no destino'
    assert not os.path.exists(str(mod) + '.backup')


def test_finalize_refuses_something_that_is_not_a_package(tmp_path):
    bad = tmp_path / 'x.package'
    bad.write_bytes(b'DBPF' + b'\0' * 100)
    with pytest.raises(NotAPackageError):
        finalize(bad, backup=False)
    assert bad.read_bytes() == b'DBPF' + b'\0' * 100


def test_safe_write_keeps_permissions(tmp_path):
    path = tmp_path / 'a.dct'
    path.write_bytes(b'1')
    os.chmod(path, 0o644)
    mode = os.stat(path).st_mode
    atomic_write(str(path), b'2')
    assert path.read_bytes() == b'2' and os.stat(path).st_mode == mode
    assert unique_backup_path(str(path)) == str(path) + '.backup'


# ---------------------------------------------------------------- variáveis
def test_placeholders_roundtrip_with_many_and_literal_numbers():
    source = 'Item (1): ' + ' '.join('{%d.String}' % i for i in range(15))
    masked, items, base = placeholders.protect(source)
    assert '{' not in masked and base == 2
    assert placeholders.restore(masked, items, base, source) == source


def test_placeholders_fullwidth_parentheses_and_tag_spaces():
    source = 'Hi <b>{0.SimFirstName}</b>'
    masked, items, base = placeholders.protect(source)
    assert placeholders.restore('你好 （0） （1） （2）', items, base, source) == '你好 <b>{0.SimFirstName}</b>'


def test_variables_ok():
    ok = placeholders.variables_ok
    assert ok('{M0.he}{F0.she} {0.SimFirstName}', '{0.SimFirstName} {M0.ele}{F0.ela}')
    assert not ok('{0.SimFirstName}', '{0.PrimeiroNome}')
    assert not ok('<b>a</b>', '<b>a')


# ---------------------------------------------------------------- substituir
def test_replace_is_literal_unless_regex_is_requested():
    literal = compile_search('{0.', False, False)
    assert replace_text(literal, 'a {0.x}', r'\q{1.', False) == (r'a \q{1.x}', 1)
    regex = compile_search(r'(\d+) sims', False, True)
    assert replace_text(regex, '3 Sims', r'\1 Sim(s)', True) == ('3 Sim(s)', 1)


# ---------------------------------------------------------------- exportação
Item = namedtuple('Item', 'id source translate comment package resource')


@pytest.fixture
def items():
    config.set_value('translation', 'destination', 'POR_BR')
    other = ENG._replace(instance=0x99)
    return [Item(1, 'Hello', 'Olá', '', 'a', ENG), Item(2, 'A\\nB', 'C\\nD', 'nota', 'a', other),
            Item(3, 'x', 'y', '', 'b', ENG)]


def test_export_binary_with_two_instances_needs_a_folder_and_loses_nothing(items, tmp_path):
    assert exporters.needs_directory(EXPORT_BINARY_S4S, items, False)
    assert not exporters.needs_directory(EXPORT_JSON_S4S, items, False)
    files = exporters.export(EXPORT_BINARY_S4S, items, directory=str(tmp_path))
    ids = set()
    for path in files:
        assert path.endswith('.binary') and '_80000000_11' in os.path.basename(path)  # instância de destino no nome
        with open(path, 'rb') as fp:
            ids |= set(Stbl(BR, fp.read()).strings)
    assert ids == {1, 2, 3}


def test_export_json_roundtrip(items, tmp_path):
    path = str(tmp_path / 'x.json')
    exporters.export(EXPORT_JSON_S4S, items, filename=path)
    with open(path, encoding='utf-8') as fp:
        content = fp.read()
    assert json.loads(content)['Locale'] == 'POR_BR'
    assert [(sid, value) for sid, _, value in parse_json(content)] == [(1, 'Olá'), (2, 'C\\nD'), (3, 'y')]


def test_export_per_package_with_equal_names(items, tmp_path):
    files = exporters.export(EXPORT_XML, items, directory=str(tmp_path), package_name=lambda key: 'mod')
    assert sorted(os.path.basename(f) for f in files) == ['mod.xml', 'mod_2.xml']


def test_export_other_formats(items, tmp_path):
    for kind in (EXPORT_STBL, EXPORT_XML_DP):
        assert exporters.export(kind, items, filename=str(tmp_path / f'f{kind}'))


@pytest.mark.parametrize('content', ['', '[]', '{"Entries": 1}', '{"Entries": [{"Value": "x"}]}'])
def test_invalid_s4s_json(content):
    with pytest.raises(ValueError):
        parse_json(content)
