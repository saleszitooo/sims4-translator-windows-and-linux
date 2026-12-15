# -*- coding: utf-8 -*-
"""
Proteção das variáveis do jogo ({0.SimFirstName}, {M0.he}{F0.she}) e das tags (<b>, <font ...>).

Para os tradutores comuns (Google, MyMemory) cada variável vira um marcador numérico
"(0)" antes do envio e é restaurada depois. Para qualquer motor, ``variables_ok`` confere se a
tradução manteve as mesmas variáveis. Sem dependência de Qt.
"""

import re
from collections import Counter

PROTECTED = re.compile(r'\{[A-Za-z]{0,3}\d+(?:\.[^{}]*)?\}|<[^<>]+>|\\x0[ad]')
_GENDER = re.compile(r'\{([MF][A-Za-z]{0,2}\d+)\.')
_LITERAL_MARKER = re.compile(r'[(（]\s*(\d+)\s*[)）]')


def protect(text: str):
    """Devolve (texto com marcadores, lista de originais, primeiro número usado)."""
    # começa depois de qualquer "(n)" que já exista no texto, para não confundir os dois
    base = max((int(n) + 1 for n in _LITERAL_MARKER.findall(text)), default=0)
    items = []

    def replace(match):
        items.append(match.group(0))
        return f'({base + len(items) - 1})'

    return PROTECTED.sub(replace, text), items, base


def restore(translated: str, items: list, base: int, source: str = '') -> str:
    def replace(match):
        index = int(match.group(1)) - base
        return items[index] if 0 <= index < len(items) else match.group(0)

    # uma única passada: "(1)" nunca atinge o "(11)", e parênteses de largura total (CJK) valem
    result = _LITERAL_MARKER.sub(replace, translated)

    # os tradutores costumam inserir espaços por dentro das tags; remove só os que não existiam
    for tag in set(i for i in items if i.startswith('<')):
        escaped = re.escape(tag)
        if tag.startswith('</'):
            if not re.search(r'\s' + escaped, source):
                result = re.sub(r'[ \t]+(?=' + escaped + ')', '', result)
        elif not re.search(escaped + r'\s', source):
            result = re.sub('(' + escaped + r')[ \t]+', r'\1', result)

    return result


def signature(text: str) -> Counter:
    """Variáveis e tags presentes. Em {M0.he}{F0.she} as palavras são traduzíveis; a chave não."""
    found = Counter()
    for token in PROTECTED.findall(text or ''):
        if token.startswith('\\x'):
            continue
        gender = _GENDER.match(token)
        found['{' + gender.group(1) + '.' if gender else token] += 1
    return found


def variables_ok(source: str, translated: str) -> bool:
    return signature(source) == signature(translated)
