# -*- coding: utf-8 -*-
"""
S4TR.Library — Biblioteca de interface Horizon SaaS (temas preto e branco)
para o The Sims 4 Translator, portada da S2MOLibrary do Sims 2 Mod Organizer.
"""

from .palette import Palette, ChipColors
from .icons import S4Icons, S4IconLabel, icon_pixmap, render_icon
from .theme import S4Theme
from .widgets import (
    HorizonPanel,
    HorizonSearchBox,
    HorizonKpiCard,
    HorizonNavButton,
    HorizonFlagChip,
    HorizonStatusPill,
)
from .shell import HorizonShell, ShellParts, ShellStats, ToolAction

__all__ = [
    'Palette',
    'ChipColors',
    'S4Icons',
    'S4IconLabel',
    'icon_pixmap',
    'render_icon',
    'S4Theme',
    'HorizonPanel',
    'HorizonSearchBox',
    'HorizonKpiCard',
    'HorizonNavButton',
    'HorizonFlagChip',
    'HorizonStatusPill',
    'HorizonShell',
    'ShellParts',
    'ShellStats',
    'ToolAction',
]
