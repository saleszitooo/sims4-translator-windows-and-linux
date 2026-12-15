#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cria um .package de exemplo (uma tabela STBL em inglês) para testes."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from packer.dbpf import DbpfPackage  # noqa: E402
from packer.resource import ResourceID  # noqa: E402
from packer.stbl import Stbl  # noqa: E402


def make_sample(path: str) -> None:
    rid = ResourceID(group=0x80000000, instance=0x0000000000001234, type=0x220557DA)
    table = Stbl(rid)
    table.add(1, 'Hello {0.SimFirstName}!')
    table.add(2, 'Line one\nLine two')
    with DbpfPackage.write(path) as package:
        package.put(rid, table.binary)


if __name__ == '__main__':
    make_sample(sys.argv[1] if len(sys.argv) > 1 else 'sample.package')
