# -*- coding: utf-8 -*-
"""
Ícones vetoriais (grade 24x24, no padrão da S2MOLibrary) desenhados em qualquer tamanho/cor.
"""

from functools import lru_cache
from typing import Dict

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QLabel


class S4Icons:
    """Definições SVG dos ícones da S4TR.Library (traço limpo 24x24)."""

    PATHS: Dict[str, str] = {
        'strings': '<path d="M4 6h16M4 12h16M4 18h10"/>',
        'open': '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
        'add_file': '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M12 12v6M9 15h6"/>',
        'save': '<path d="M5 3h11l4 4v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M7 3v5h8V3M7 21v-7h10v7"/>',
        'finalize': '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M4.5 7.8L12 12l7.5-4.2M12 12v9"/>',
        'bundle': '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 12.5l9 5 9-5"/><path d="M3 16.5l9 5 9-5"/>',
        'import': '<path d="M12 3v12M7 10l5 5 5-5M4 20h16"/>',
        'export': '<path d="M12 15V3M7 8l5-5 5 5M4 20h16"/>',
        'translate': '<path d="M5 8h10M10 5v3M7 8c1 4 3 7 6 9M13 8c-1 3-3 5-6 7"/><path d="M14 20l3.5-9 3.5 9M15.2 17h4.6"/>',
        'dict': '<path d="M4 5a2 2 0 0 1 2-2h12v18H6a2 2 0 0 1-2-2z"/><path d="M8 7h6M8 11h6M4 17h14"/>',
        'replace': '<path d="M7 7h10l-3-3M17 17H7l3 3"/>',
        'validate': '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
        'undo': '<path d="M9 14L4 9l5-5"/><path d="M4 9h10a6 6 0 1 1 0 12h-3"/>',
        'search': '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.5-4.5"/>',
        'key': '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M15 8l2 2"/>',
        'shield': '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>',
        'settings': '<path d="M4 7h9M17 7h3M4 17h3M11 17h9M15 4v6M9 14v6"/>',
        'update': '<circle cx="12" cy="12" r="9"/><path d="M12 16V8M8.5 11.5L12 8l3.5 3.5"/>',
        'about': '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
        'sun': '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
        'moon': '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>',
        'eye': '<path d="M2 12s4-6 10-6 10 6 10 6-4 6-10 6-10-6-10-6z"/><circle cx="12" cy="12" r="2.5"/>',
        'copy': '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
        'warning': '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17h.01"/>',
        'close': '<path d="M6 6l12 12M18 6L6 18"/>',
        'sparkles': '<path d="M12 3l1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8z"/>',
        'file': '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/>',
    }

    @classmethod
    def has(cls, name: str) -> bool:
        return name in cls.PATHS


@lru_cache(maxsize=256)
def icon_pixmap(name: str, color: str, size: int = 20, stroke_width: float = 1.9, dpr: int = 2) -> QPixmap:
    """Renderiza um ícone vetorial em QPixmap nítido."""
    body = S4Icons.PATHS.get(name, S4Icons.PATHS['file'])
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round">'
        f'{body}</svg>'
    ).encode('utf-8')
    px_size = max(1, int(size * dpr))
    pm = QPixmap(px_size, px_size)
    pm.fill(Qt.transparent)
    renderer = QSvgRenderer(svg)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing, True)
    renderer.render(painter)
    painter.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def render_icon(name: str, color: str, size: int = 18, stroke_width: float = 1.9) -> QIcon:
    """Cria um QIcon vetorial para botões, menus e ações."""
    icon = QIcon()
    icon.addPixmap(icon_pixmap(name, color, size=size, stroke_width=stroke_width))
    return icon


class S4IconLabel(QLabel):
    """QLabel exibindo um ícone vetorial S4Icons na cor e tamanho informados."""

    def __init__(self, name: str, color: str, size: int = 20, parent=None):
        super().__init__(parent)
        self._name = name
        self._color = color
        self._size = size
        self.setFixedSize(QSize(size, size))
        self.setAlignment(Qt.AlignCenter)
        self.refresh(color)

    def refresh(self, color: str, name: str = None) -> None:
        if name is not None:
            self._name = name
        self._color = color
        self.setPixmap(icon_pixmap(self._name, self._color, size=self._size))
