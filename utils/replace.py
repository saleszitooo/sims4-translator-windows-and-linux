# -*- coding: utf-8 -*-
"""Buscar e substituir. Sem dependência de Qt."""

import re


def compile_search(search: str, case_sensitive: bool, regex: bool):
    """Levanta re.error se for uma expressão regular inválida."""
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(search if regex else re.escape(search), flags=flags)


def replace_text(pattern, text: str, replacement: str, regex: bool):
    """Devolve (novo texto, quantidade). Fora do modo regex a substituição é literal."""
    return pattern.subn(replacement if regex else (lambda _: replacement), text)
