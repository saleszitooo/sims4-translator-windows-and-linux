# -*- coding: utf-8 -*-
"""Gera e aplica o tema Horizon SaaS (preto ou branco) via S4TR.Library."""

from S4TR.Library.theme import S4Theme
from singletons.config import config


def stylesheet() -> str:
    theme_name = config.theme_name
    palette = S4Theme.apply(theme_name)
    return S4Theme.build_stylesheet(palette)
