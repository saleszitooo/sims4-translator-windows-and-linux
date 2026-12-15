# -*- coding: utf-8 -*-
"""
Gerenciador de tema da S4TR.Library (Horizon SaaS — temas Branco e Preto).
Gera a folha de estilo QSS completa e permite troca ao vivo sem reiniciar.
"""

from typing import Callable, List
from PySide6.QtWidgets import QApplication

from .palette import Palette


class _ThemeManager:
    def __init__(self) -> None:
        self._palette: Palette = Palette.white()
        self._translator: Callable[[str], str] = lambda k: k
        self._listeners: List[Callable[[Palette], None]] = []

    @property
    def palette(self) -> Palette:
        return self._palette

    @property
    def P(self) -> Palette:
        return self._palette

    @property
    def is_dark(self) -> bool:
        return self._palette.dark

    @property
    def current(self) -> str:
        return self._palette.name

    def set_translator(self, fn: Callable[[str], str]) -> None:
        self._translator = fn

    def t(self, key: str) -> str:
        return self._translator(key)

    def subscribe(self, fn: Callable[[Palette], None]) -> None:
        if fn not in self._listeners:
            self._listeners.append(fn)

    def unsubscribe(self, fn: Callable[[Palette], None]) -> None:
        if fn in self._listeners:
            self._listeners.remove(fn)

    def apply(self, name: str = 'light', app: QApplication = None) -> Palette:
        self._palette = Palette.create(name)
        target_app = app or QApplication.instance()
        if target_app is not None:
            target_app.setStyleSheet(self.build_stylesheet(self._palette))
        for fn in list(self._listeners):
            try:
                fn(self._palette)
            except RuntimeError:
                pass
        return self._palette

    def build_stylesheet(self, p: Palette = None) -> str:
        p = p or self._palette
        img_theme = 'dark' if p.dark else 'light'
        return f"""
* {{
    font-family: {p.font_sans};
    font-size: 12px;
    outline: none;
    border: none;
}}

QMainWindow,
QDialog,
QMessageBox {{
    color: {p.text};
    background-color: {p.window_bg};
}}

/* ---- Cards e superfícies Horizon ---- */
QFrame#horizonSidebar {{
    background-color: {p.surface};
    border-right: 1px solid {p.surface_border};
}}
QFrame#horizonPanel,
QFrame#horizonKpi {{
    background-color: {p.surface};
    border: 1px solid {p.surface_border};
    border-radius: {p.panel_radius}px;
}}
QFrame#horizonPill {{
    background-color: {p.surface};
    border: 1px solid {p.surface_border};
    border-radius: 22px;
}}
QFrame#horizonCtaCard {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {p.cta_from}, stop:1 {p.cta_to});
    border-radius: 18px;
    border: 1px solid {p.surface_border};
}}
QFrame#horizonSearchBox {{
    background-color: {p.input_bg};
    border: 1px solid {p.border};
    border-radius: 16px;
}}
QFrame#horizonSearchBox:focus-within {{
    border: 1px solid {p.border_focus};
}}
QFrame#horizonFilterBar {{
    background-color: {p.input_bg};
    border: 1px solid {p.border};
    border-radius: 12px;
}}
QFrame#horizonDivider {{
    background-color: {p.border};
    max-height: 1px;
    min-height: 1px;
}}
QFrame#horizonVDivider {{
    background-color: {p.border};
    max-width: 1px;
    min-width: 1px;
}}

/* ---- Textos ---- */
QLabel {{
    background: transparent;
    color: {p.text};
}}
QLabel:disabled {{
    color: {p.text_disabled};
}}
QLabel#muted {{
    color: {p.muted};
}}
QLabel#faint {{
    color: {p.faint};
}}
QLabel#horizonCaption {{
    color: {p.faint};
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.6px;
}}
QLabel#horizonTitle {{
    color: {p.text};
    font-size: 22px;
    font-weight: 700;
}}
QLabel#horizonBrandTitle {{
    color: {p.text};
    font-size: 14px;
    font-weight: 800;
}}
QLabel#horizonBrandSub {{
    color: {p.faint};
    font-size: 11px;
    font-weight: 600;
}}
QLabel#horizonKpiValue {{
    color: {p.text};
    font-size: 20px;
    font-weight: 700;
}}
QLabel#horizonKpiLabel {{
    color: {p.muted};
    font-size: 11px;
    font-weight: 600;
}}
QLabel#horizonCtaTitle {{
    color: {p.cta_text};
    font-size: 14px;
    font-weight: 800;
}}
QLabel#horizonCtaSub {{
    color: {p.cta_sub};
    font-size: 11px;
}}

/* ---- Navegação lateral ---- */
QPushButton[s4role="nav"] {{
    background-color: transparent;
    color: {p.muted};
    border: none;
    border-radius: 10px;
    padding: 0 10px;
    min-height: 31px;
    height: 31px;
    text-align: left;
    font-size: 12.5px;
    font-weight: 600;
}}
QPushButton[s4role="nav"]:hover {{
    background-color: {p.tool_bg_hover};
    color: {p.text};
}}
QPushButton[s4role="nav"]:disabled {{
    color: {p.text_disabled};
    border: none;
    background-color: transparent;
}}
QPushButton[s4role="nav"][s4active="true"] {{
    background-color: {p.nav_active_bg};
    color: {p.text};
    font-weight: 700;
}}

/* ---- Botão CTA da barra lateral ---- */
QPushButton#horizonCtaBtn {{
    background-color: {p.cta_btn_bg};
    color: {p.cta_btn_fg};
    border: none;
    border-radius: 11px;
    min-height: 36px;
    height: 36px;
    font-size: 13px;
    font-weight: 800;
    padding: 0 14px;
}}
QPushButton#horizonCtaBtn:hover {{
    background-color: {p.cta_btn_hover};
}}
QPushButton#horizonCtaBtn:disabled {{
    opacity: 0.6;
}}

/* ---- Botões da pílula / ícones ---- */
QToolButton[s4role="pillIcon"],
QPushButton[s4role="pillIcon"] {{
    background-color: {p.input_bg};
    color: {p.tool_fg};
    border: 1px solid {p.border};
    border-radius: 15px;
    min-width: 30px;
    max-width: 30px;
    min-height: 30px;
    max-height: 30px;
    padding: 0;
}}
QToolButton[s4role="pillIcon"]:hover,
QPushButton[s4role="pillIcon"]:hover {{
    background-color: {p.tool_bg_hover};
    color: {p.text};
}}
QPushButton[s4role="langChip"] {{
    background-color: {p.input_bg};
    color: {p.text};
    border: 1px solid {p.border};
    border-radius: 15px;
    height: 30px;
    min-height: 30px;
    padding: 0 12px;
    font-size: 11px;
    font-weight: 700;
}}
QPushButton[s4role="langChip"]:hover {{
    background-color: {p.tool_bg_hover};
}}

/* ---- Barra de menus ---- */
QMenuBar {{
    background-color: transparent;
    color: {p.text};
    padding: 2px 4px;
    spacing: 2px;
}}
QMenuBar::item {{
    color: {p.muted};
    background-color: transparent;
    border-radius: 8px;
    padding: 5px 10px;
    font-weight: 600;
}}
QMenuBar::item:selected {{
    background-color: {p.tool_bg_hover};
    color: {p.text};
}}

/* ---- Menus e listas suspensas ---- */
QMenu,
QComboBox QAbstractItemView {{
    background-color: {p.popup};
    border: 1px solid {p.border};
    border-radius: 12px;
    padding: 4px;
    color: {p.text};
    selection-background-color: {p.selected};
    selection-color: {p.selected_text};
}}
QComboBox QAbstractItemView::item {{
    background-color: {p.popup};
    color: {p.text};
    padding: 4px 10px;
    min-height: 26px;
    border-radius: 8px;
}}
QMenu::item {{
    padding: 5px 14px 5px 28px;
    height: 24px;
    margin: 1px 2px;
    color: {p.text};
    min-width: 140px;
    border-radius: 8px;
}}
QMenu::item:selected:!disabled,
QComboBox QAbstractItemView::item:selected:!disabled,
QComboBox QAbstractItemView::item:focus:!disabled {{
    background-color: {p.selected};
    color: {p.selected_text};
}}
QMenu::icon,
QComboBox QAbstractItemView::icon {{
    position: absolute;
    top: 4px;
    left: 8px;
}}
QMenu::item:disabled,
QComboBox QAbstractItemView::item:disabled {{
    color: {p.text_disabled};
}}
QMenu::indicator {{
    width: 16px;
    height: 16px;
}}
QMenu::indicator:non-exclusive:unchecked,
QMenu::indicator:exclusive:unchecked {{
    image: none;
}}
QMenu::indicator:non-exclusive:checked,
QMenu::indicator:exclusive:checked {{
    image: url(:/images/{img_theme}/checked.png);
    position: absolute;
    top: 4px;
    left: 7px;
}}
QMenu::indicator:non-exclusive:checked:selected,
QMenu::indicator:exclusive:checked:selected {{
    image: url(:/images/{img_theme}/checked_hover.png);
    position: absolute;
    top: 4px;
    left: 7px;
}}
QMenu::separator {{
    height: 1px;
    background: {p.border};
    margin: 4px 8px;
}}
QMenu::right-arrow {{
    image: url(:/images/{img_theme}/menu_right_arrow.png);
    margin-right: 7px;
}}
QMenu::right-arrow:selected:!disabled {{
    image: url(:/images/{img_theme}/menu_right_arrow_hover.png);
}}
QMenu::right-arrow:disabled {{
    image: url(:/images/{img_theme}/menu_right_arrow_disabled.png);
}}

/* ---- Barra de ferramentas integrada ---- */
QToolBar {{
    color: {p.text};
    background: transparent;
    border: none;
    padding: 0px;
    spacing: 6px;
}}
QToolBar::separator {{
    width: 6px;
    background: transparent;
}}
QToolButton {{
    border-radius: 9px;
    color: {p.tool_fg};
    background-color: {p.surface};
    border: 1px solid {p.border};
    margin: 0;
    padding: 3px;
    min-width: 24px;
    min-height: 24px;
}}
QToolButton:hover {{
    background-color: {p.tool_bg_hover};
    color: {p.text};
}}
QToolButton:pressed {{
    background-color: {p.hover};
}}
QToolButton:checked {{
    border: 1px solid {p.border_focus};
    background-color: {p.nav_active_bg};
}}
QToolButton:disabled {{
    color: {p.text_disabled};
}}
QFrame#horizonFilterBar QToolButton {{
    border: 1px solid transparent;
    border-radius: 7px;
    background-color: transparent;
    margin: 0;
    padding: 2px;
    min-width: 24px;
    min-height: 24px;
}}
QFrame#horizonFilterBar QToolButton:hover {{
    background-color: {p.tool_bg_hover};
    border-color: {p.border_light};
}}
QFrame#horizonFilterBar QToolButton:pressed {{
    background-color: {p.hover};
}}
QFrame#horizonFilterBar QToolButton:checked {{
    background-color: {p.nav_active_bg};
    border: 1px solid {p.border};
}}

/* ---- Botões ---- */
QPushButton {{
    border-radius: {p.ctrl_radius}px;
    text-align: center;
    color: {p.text};
    border: 1px solid {p.border};
    background-color: {p.surface};
    padding: 0 14px;
    min-width: 28px;
    height: 30px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {p.tool_bg_hover};
}}
QPushButton:pressed {{
    background-color: {p.hover};
}}
QPushButton:focus {{
    border: 1px solid {p.border_focus};
}}
QPushButton:disabled {{
    color: {p.text_disabled};
    border: 1px solid {p.border_light};
    background-color: {p.input_bg};
}}
QPushButton[s4role="nav"]:disabled {{
    color: {p.text_disabled};
    border: none;
    background-color: transparent;
}}
QPushButton::default,
QPushButton[s4role="primary"] {{
    border: 1px solid {p.accent};
    color: {p.accent_text};
    background-color: {p.accent};
}}
QPushButton::default:hover,
QPushButton[s4role="primary"]:hover {{
    opacity: 0.9;
}}

/* ---- Campos de entrada ---- */
QLineEdit,
QTextEdit {{
    background-color: {p.input_bg};
    border: 1px solid {p.border};
    color: {p.text};
    border-radius: {p.ctrl_radius}px;
    min-width: 60px;
    selection-background-color: {p.selected};
    selection-color: {p.selected_text};
    padding: 0 8px;
}}
QLineEdit {{
    height: 30px;
}}
QLineEdit[s4bare="true"] {{
    background-color: transparent;
    border: none;
    padding: 0;
    height: 26px;
}}
QTextEdit:focus,
QLineEdit:focus {{
    background-color: {p.plain_edit};
    border: 1px solid {p.border_focus};
}}
QLineEdit[s4bare="true"]:focus {{
    background-color: transparent;
    border: none;
}}
QTextEdit:disabled,
QLineEdit:disabled,
QLineEdit:read-only {{
    border: 1px solid {p.border_light};
    background-color: {p.input_bg};
    color: {p.muted};
}}

QPlainTextEdit {{
    background-color: {p.plain_edit};
    border: 1px solid {p.border};
    border-radius: 12px;
    color: {p.text};
    selection-background-color: {p.selected};
    selection-color: {p.selected_text};
    font-family: {p.font_mono};
    padding: 4px;
}}
QPlainTextEdit:focus {{
    border: 1px solid {p.border_focus};
}}

/* ---- ComboBox ---- */
QComboBox {{
    padding-right: 22px;
    padding-left: 10px;
    border: 1px solid {p.border};
    background-color: {p.input_bg};
    color: {p.text};
    height: 30px;
    min-width: 50px;
    selection-background-color: {p.selected};
    selection-color: {p.selected_text};
    border-radius: {p.ctrl_radius}px;
    font-weight: 500;
}}
QComboBox:hover {{
    background-color: {p.tool_bg_hover};
}}
QComboBox:focus, QComboBox:on {{
    border: 1px solid {p.border_focus};
}}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 22px;
    border-left: 0;
}}
QComboBox::down-arrow {{
    image: url(:/images/{img_theme}/arrow_down.png);
}}
QComboBox:disabled {{
    border-color: {p.border_light};
    color: {p.text_disabled};
}}

/* ---- Tabela e Cabeçalho ---- */
QTableView {{
    border: 1px solid {p.border};
    border-radius: 12px;
    background: {p.plain_edit};
    color: {p.text};
    selection-background-color: {p.selected};
    selection-color: {p.selected_text};
}}
QHeaderView {{
    border: none;
    border-bottom: 1px solid {p.border};
    background-color: {p.surface_alt};
    color: {p.text};
    border-radius: 0;
    min-width: 30px;
}}
QHeaderView::section {{
    border: none;
    border-right: 1px solid {p.border_light};
    background-color: transparent;
    color: {p.muted};
    font-weight: 700;
    height: 28px;
    min-width: 30px;
    padding: 0 4px;
}}
QHeaderView::section:last {{
    border-right: none;
}}
QHeaderView::section:hover {{
    background-color: {p.hover};
}}
QHeaderView::down-arrow,
QHeaderView::up-arrow {{
    image: none;
    width: 0;
}}

/* ---- Barra de progresso e ColorBar ---- */
QColorBar {{
    border: 1px solid {p.border};
    border-radius: 5px;
    background-color: {p.input_bg};
}}
TranslatedWidget {{
    background: {p.bar_translated};
}}
ValidatedWidget {{
    background: {p.bar_validated};
}}
ProgressWidget {{
    background: {p.bar_progress};
}}
UnvalidatedWidget {{
    background: {p.bar_unvalidated};
}}

QProgressBar {{
    border: 1px solid {p.border};
    background-color: {p.progressbar_bg};
    border-radius: 6px;
    color: {p.text};
    height: 12px;
    text-align: center;
}}
QProgressBar::chunk {{
    background-color: {p.accent};
    border-radius: 5px;
}}

/* ---- Abas, grupos, caixas de seleção e rolagem ---- */
QTabWidget::pane {{
    border: 1px solid {p.border};
    border-radius: 14px;
    background-color: {p.surface};
    top: -1px;
    padding: 6px;
}}
QTabBar::tab {{
    padding: 7px 14px;
    margin-right: 4px;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    border: 1px solid {p.border};
    border-bottom: none;
    background-color: {p.input_bg};
    color: {p.muted};
    font-weight: 600;
}}
QTabBar::tab:selected {{
    background-color: {p.surface};
    color: {p.text};
    border-top: 2px solid {p.accent};
    font-weight: 700;
}}

QGroupBox {{
    margin-top: 10px;
    padding: 12px 10px 8px 10px;
    border-radius: 14px;
    border: 1px solid {p.border};
    background-color: {p.surface};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    color: {p.text};
    font-weight: 700;
    left: 10px;
    padding: 0 4px;
}}

QCheckBox, QRadioButton {{
    spacing: 6px;
    color: {p.text};
    margin-bottom: 3px;
}}
QCheckBox:disabled, QRadioButton:disabled {{
    color: {p.text_disabled};
}}
QCheckBox::indicator, QRadioButton::indicator {{
    width: 16px;
    height: 16px;
}}
QCheckBox::indicator:unchecked, QCheckBox::indicator:unchecked:hover,
QCheckBox::indicator:unchecked:focus, QCheckBox::indicator:unchecked:pressed {{
    image: url(:/images/{img_theme}/checkbox_unchecked.png);
}}
QCheckBox::indicator:checked, QCheckBox::indicator:checked:hover,
QCheckBox::indicator:checked:focus, QCheckBox::indicator:checked:pressed {{
    image: url(:/images/{img_theme}/checkbox_checked.png);
}}
QCheckBox::indicator:indeterminate, QCheckBox::indicator:checked:disabled {{
    image: url(:/images/{img_theme}/checkbox_checked_disabled.png);
}}
QCheckBox::indicator:unchecked:disabled {{
    image: url(:/images/{img_theme}/checkbox_unchecked_disabled.png);
}}
QRadioButton::indicator:unchecked, QRadioButton::indicator:unchecked:hover,
QRadioButton::indicator:unchecked:focus, QRadioButton::indicator:unchecked:pressed {{
    image: url(:/images/{img_theme}/radio_unchecked.png);
}}
QRadioButton::indicator:checked, QRadioButton::indicator:checked:hover,
QRadioButton::indicator:checked:focus, QRadioButton::indicator:checked:pressed {{
    image: url(:/images/{img_theme}/radio_checked.png);
}}
QRadioButton::indicator:indeterminate, QRadioButton::indicator:checked:disabled {{
    image: url(:/images/{img_theme}/radio_checked_disabled.png);
}}
QRadioButton::indicator:unchecked:disabled {{
    image: url(:/images/{img_theme}/radio_unchecked_disabled.png);
}}

QScrollBar {{
    border: 0;
    background: transparent;
    height: 10px;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle {{
    background: {p.scrollbar};
    min-width: 24px;
    min-height: 24px;
    border-radius: 5px;
}}
QScrollBar::handle:hover {{
    background: {p.scrollbar_hover};
}}
QScrollBar::add-line, QScrollBar::sub-line,
QScrollBar::add-page, QScrollBar::sub-page {{
    background: none;
    border: none;
    width: 0;
    height: 0;
}}

QToolTip {{
    background-color: {p.popup};
    border: 1px solid {p.border};
    border-radius: 8px;
    color: {p.text};
    padding: 4px 8px;
}}

QSplitter::handle {{
    background-color: transparent;
}}
QSplitter::handle:hover {{
    background-color: {p.border};
    border-radius: 3px;
}}

ReplaceDialog QComboBox {{
    background-color: {p.input_bg};
}}
TranslateDialog QTextEdit {{
    font-family: {p.font_mono};
}}
#monospace {{
    font-family: {p.font_mono};
}}
#muted {{
    color: {p.muted};
}}
"""


S4Theme = _ThemeManager()
