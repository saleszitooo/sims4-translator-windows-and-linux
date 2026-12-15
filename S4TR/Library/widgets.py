# -*- coding: utf-8 -*-
"""
Componentes visuais reutilizáveis do padrão Horizon SaaS na S4TR.Library.
"""

from typing import Callable, Optional
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .icons import S4IconLabel, render_icon
from .theme import S4Theme


def _apply_shadow(widget: QWidget, dark: bool, blur: int = 24, y: int = 6) -> None:
    """Aplica sombra suave de elevação no tema claro (sem pesar no tema escuro)."""
    if dark:
        widget.setGraphicsEffect(None)
        return
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, y)
    eff.setColor(QColor(15, 23, 42, 18))
    widget.setGraphicsEffect(eff)


class HorizonPanel(QFrame):
    """Cartão Horizon arredondado com borda sutil e elevação."""

    def __init__(self, parent=None, object_name: str = 'horizonPanel', shadow: bool = True):
        super().__init__(parent)
        self.setObjectName(object_name)
        self._shadow = shadow
        self.refresh_theme()

    def refresh_theme(self) -> None:
        if self._shadow:
            _apply_shadow(self, S4Theme.P.dark)


class HorizonKpiCard(QFrame):
    """Cartão de indicador (KPI) com ícone circular, rótulo e valor grande."""

    def __init__(self, icon_name: str, chip_kind: str, caption: str, parent=None):
        super().__init__(parent)
        self.setObjectName('horizonKpi')
        self._icon_name = icon_name
        self._chip_kind = chip_kind
        self.setMinimumHeight(74)
        self.setMaximumHeight(82)

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(12)

        self._circle = QFrame(self)
        self._circle.setFixedSize(42, 42)
        circle_layout = QHBoxLayout(self._circle)
        circle_layout.setContentsMargins(0, 0, 0, 0)
        self._icon = S4IconLabel(icon_name, S4Theme.P.text, size=20, parent=self._circle)
        circle_layout.addWidget(self._icon, alignment=Qt.AlignCenter)
        row.addWidget(self._circle)

        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(1)
        self.lbl_caption = QLabel(caption, self)
        self.lbl_caption.setObjectName('horizonKpiLabel')
        val_row = QHBoxLayout()
        val_row.setContentsMargins(0, 0, 0, 0)
        val_row.setSpacing(6)
        self.lbl_value = QLabel('0', self)
        self.lbl_value.setObjectName('horizonKpiValue')
        self.lbl_sub = QLabel('', self)
        self.lbl_sub.setObjectName('faint')
        val_row.addWidget(self.lbl_value)
        val_row.addWidget(self.lbl_sub, alignment=Qt.AlignBottom)
        val_row.addStretch()
        col.addWidget(self.lbl_caption)
        col.addLayout(val_row)
        row.addLayout(col, 1)

        self.refresh_theme()

    def set_caption(self, text: str) -> None:
        self.lbl_caption.setText(text)

    def set_value(self, value: str, sub: str = '') -> None:
        self.lbl_value.setText(value)
        self.lbl_sub.setText(sub)
        self.lbl_sub.setVisible(bool(sub))

    def refresh_theme(self) -> None:
        p = S4Theme.P
        chip = p.chip(self._chip_kind)
        self._circle.setStyleSheet(
            f'background-color: {chip.bg}; border-radius: 21px; border: 1px solid {chip.border};'
        )
        self._icon.refresh(chip.fg)
        _apply_shadow(self, p.dark, blur=18, y=4)


class HorizonNavButton(QPushButton):
    """Item da barra lateral Horizon com ícone vetorial atualizado conforme tema."""

    def __init__(self, icon_name: str, text: str, active: bool = False, parent=None):
        super().__init__(text, parent)
        self._icon_name = icon_name
        self._active = active
        self.setProperty('s4role', 'nav')
        self.setProperty('s4active', 'true' if active else 'false')
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.refresh_theme()

    def set_active(self, active: bool) -> None:
        self._active = active
        self.setProperty('s4active', 'true' if active else 'false')
        self.style().unpolish(self)
        self.style().polish(self)
        self.refresh_theme()

    def refresh_theme(self) -> None:
        p = S4Theme.P
        color = p.text if self._active else p.muted
        self.setIcon(render_icon(self._icon_name, color, size=17))


class HorizonSearchBox(QFrame):
    """Cápsula de busca Horizon com lupa à esquerda envolvendo um QLineEdit existente."""

    def __init__(self, line_edit: QLineEdit, parent=None):
        super().__init__(parent)
        self.setObjectName('horizonSearchBox')
        self.setFixedHeight(34)

        row = QHBoxLayout(self)
        row.setContentsMargins(12, 0, 8, 0)
        row.setSpacing(8)

        self._icon = S4IconLabel('search', S4Theme.P.faint, size=15, parent=self)
        row.addWidget(self._icon)

        line_edit.setParent(self)
        line_edit.setProperty('s4bare', 'true')
        line_edit.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        row.addWidget(line_edit, 1)

        self.refresh_theme()

    def refresh_theme(self) -> None:
        self._icon.refresh(S4Theme.P.faint)


class HorizonFlagChip(QLabel):
    """Etiqueta colorida arredondada para status ou aviso."""

    def __init__(self, kind: str = 'neutral', text: str = '', parent=None):
        super().__init__(text, parent)
        self._kind = kind
        self.setAlignment(Qt.AlignCenter)
        self.refresh_theme()

    def set_chip(self, kind: str, text: str) -> None:
        self._kind = kind
        self.setText(text)
        self.setVisible(bool(text))
        self.refresh_theme()

    def refresh_theme(self) -> None:
        c = S4Theme.P.chip(self._kind)
        self.setStyleSheet(
            f'background-color: {c.bg}; color: {c.fg}; border: 1px solid {c.border}; '
            f'border-radius: 10px; padding: 3px 10px; font-size: 11px; font-weight: 700;'
        )


class HorizonStatusPill(QFrame):
    """Pílula flutuante do cabeçalho Horizon."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('horizonPill')
        self.setFixedHeight(44)
        self.row = QHBoxLayout(self)
        self.row.setContentsMargins(10, 5, 10, 5)
        self.row.setSpacing(8)
        self.refresh_theme()

    def refresh_theme(self) -> None:
        _apply_shadow(self, S4Theme.P.dark, blur=18, y=4)
