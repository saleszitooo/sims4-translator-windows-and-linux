# -*- coding: utf-8 -*-
"""Conversões de texto e XML. Sem dependência de Qt."""

from xml.etree import ElementTree
from xml.dom import minidom


def text_to_edit(text):
    return text.replace('\\n', '\n') if text else ''


def text_to_stbl(text):
    return text.replace('\r', '').replace('\n', '\\n') if text else ''


def compare(text1, text2):
    return text_to_stbl(text1) == text_to_stbl(text2)


def prettify(node):
    rough = ElementTree.tostring(node, encoding='utf-8').decode('utf-8')
    reparsed = minidom.parseString(rough)
    return reparsed.toprettyxml(indent='  ', encoding='utf-8')
