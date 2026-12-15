# -*- coding: utf-8 -*-
"""
HorizonShell da S4TR.Library — reproduz a arquitetura Horizon SaaS do S2MO
adaptada para abrigar a interface verdadeira do The Sims 4 Translator.
"""

from dataclasses import dataclass, field
from typing import Callable, List, Optional
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMenuBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .icons import render_icon
from .theme import S4Theme
from .widgets import (
    HorizonKpiCard,
    HorizonNavButton,
    HorizonPanel,
    HorizonSearchBox,
    HorizonStatusPill,
)


@dataclass
class ToolAction:
    id: str
    label: str
    tip: str = ''
    icon: str = ''
    section: str = 'workspace'
    on_click: Optional[Callable[[], None]] = None


@dataclass
class ShellStats:
    total: int = 0
    packages: int = 0
    validated: int = 0
    translated: int = 0
    partial: int = 0
    unvalidated: int = 0
    package_name: str = ''


@dataclass
class ShellParts:
    app_name: str = 'Sims 4 Translator'
    app_sub: str = 'Mod Translator'
    version_text: str = ''
    page_title: str = 'Tradutor'
    logo_pixmap: Optional[QPixmap] = None
    menu_bar: Optional[QMenuBar] = None

    # Widgets centrais do aplicativo
    search_edit: Optional[QWidget] = None
    search_toggle: Optional[QWidget] = None
    filter_buttons: List[QWidget] = field(default_factory=list)
    files_combo: Optional[QWidget] = None
    instances_combo: Optional[QWidget] = None
    colorbar: Optional[QWidget] = None
    tableview: Optional[QWidget] = None
    progress_widget: Optional[QWidget] = None

    # Ações laterais e callbacks do cabeçalho
    nav_actions: List[ToolAction] = field(default_factory=list)
    cta_title: str = 'Pronto para traduzir?'
    cta_sub: str = ''
    cta_button_text: str = 'Finalizar pacote'
    on_cta_click: Optional[Callable[[], None]] = None
    on_toggle_theme: Optional[Callable[[], None]] = None
    on_open_transcrypt: Optional[Callable[[], None]] = None
    on_open_updates: Optional[Callable[[], None]] = None
    on_open_options: Optional[Callable[[], None]] = None


class HorizonShell(QWidget):
    """Shell principal Horizon SaaS (único layout da S4TR.Library)."""

    def __init__(self, parts: ShellParts, parent=None):
        super().__init__(parent)
        self.parts = parts
        self._nav_buttons: dict[str, HorizonNavButton] = {}
        self._section_labels: dict[str, QLabel] = {}
        self._update_available = False

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ============================================================== Barra lateral (Horizon)
        self.sidebar = QFrame(self)
        self.sidebar.setObjectName('horizonSidebar')
        self.sidebar.setFixedWidth(258)
        side_layout = QVBoxLayout(self.sidebar)
        side_layout.setContentsMargins(14, 14, 14, 14)
        side_layout.setSpacing(8)

        # Marca / Logo
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        self.lbl_logo = QLabel(self.sidebar)
        self.lbl_logo.setFixedSize(38, 38)
        self.lbl_logo.setAlignment(Qt.AlignCenter)
        if parts.logo_pixmap and not parts.logo_pixmap.isNull():
            self.lbl_logo.setPixmap(
                parts.logo_pixmap.scaled(36, 36, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        brand_col = QVBoxLayout()
        brand_col.setContentsMargins(0, 0, 0, 0)
        brand_col.setSpacing(1)
        self.lbl_brand_name = QLabel(parts.app_name, self.sidebar)
        self.lbl_brand_name.setObjectName('horizonBrandTitle')
        self.lbl_brand_sub = QLabel(parts.app_sub, self.sidebar)
        self.lbl_brand_sub.setObjectName('horizonBrandSub')
        brand_col.addWidget(self.lbl_brand_name)
        brand_col.addWidget(self.lbl_brand_sub)
        brand_row.addWidget(self.lbl_logo)
        brand_row.addLayout(brand_col, 1)
        side_layout.addLayout(brand_row)

        div = QFrame(self.sidebar)
        div.setObjectName('horizonDivider')
        side_layout.addWidget(div)

        # Navegação com rolagem
        scroll = QScrollArea(self.sidebar)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet('background: transparent;')

        nav_host = QWidget()
        nav_host.setStyleSheet('background: transparent;')
        self._nav_layout = QVBoxLayout(nav_host)
        self._nav_layout.setContentsMargins(0, 2, 0, 2)
        self._nav_layout.setSpacing(2)

        self._build_nav_items(parts.nav_actions)
        self._nav_layout.addStretch()
        scroll.setWidget(nav_host)
        side_layout.addWidget(scroll, 1)

        # Cartão inferior CTA (igual ao "Pronto para jogar?" do S2MO)
        self.cta_card = QFrame(self.sidebar)
        self.cta_card.setObjectName('horizonCtaCard')
        cta_layout = QVBoxLayout(self.cta_card)
        cta_layout.setContentsMargins(12, 12, 12, 12)
        cta_layout.setSpacing(4)
        self.lbl_cta_title = QLabel(parts.cta_title, self.cta_card)
        self.lbl_cta_title.setObjectName('horizonCtaTitle')
        self.lbl_cta_title.setAlignment(Qt.AlignCenter)
        self.lbl_cta_sub = QLabel(parts.cta_sub, self.cta_card)
        self.lbl_cta_sub.setObjectName('horizonCtaSub')
        self.lbl_cta_sub.setAlignment(Qt.AlignCenter)
        self.lbl_cta_sub.setWordWrap(True)
        self.btn_cta = QPushButton(parts.cta_button_text, self.cta_card)
        self.btn_cta.setObjectName('horizonCtaBtn')
        self.btn_cta.setCursor(Qt.PointingHandCursor)
        if parts.on_cta_click:
            self.btn_cta.clicked.connect(parts.on_cta_click)
        cta_layout.addWidget(self.lbl_cta_title)
        cta_layout.addWidget(self.lbl_cta_sub)
        cta_layout.addSpacing(4)
        cta_layout.addWidget(self.btn_cta)
        side_layout.addWidget(self.cta_card)

        root.addWidget(self.sidebar)

        # ============================================================== Conteúdo principal
        content = QWidget(self)
        content.setStyleSheet('background: transparent;')
        main_layout = QVBoxLayout(content)
        main_layout.setContentsMargins(20, 8, 20, 14)
        main_layout.setSpacing(10)

        if parts.menu_bar is not None:
            parts.menu_bar.setParent(content)
            main_layout.addWidget(parts.menu_bar)

        # Cabeçalho
        header_row = QHBoxLayout()
        header_row.setContentsMargins(2, 0, 2, 2)
        header_row.setSpacing(12)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(1)
        self.lbl_version = QLabel(parts.version_text, content)
        self.lbl_version.setObjectName('muted')
        self.lbl_page_title = QLabel(parts.page_title, content)
        self.lbl_page_title.setObjectName('horizonTitle')
        title_col.addWidget(self.lbl_version)
        title_col.addWidget(self.lbl_page_title)
        header_row.addLayout(title_col, 1)

        # Pílula de status / ações rápidas no cabeçalho
        self.header_pill = HorizonStatusPill(content)
        self.btn_lang_chip = QPushButton('ENG_US → POR_BR', self.header_pill)
        self.btn_lang_chip.setProperty('s4role', 'langChip')
        self.btn_lang_chip.setCursor(Qt.PointingHandCursor)
        if parts.on_open_options:
            self.btn_lang_chip.clicked.connect(parts.on_open_options)

        self.btn_transcrypt = QToolButton(self.header_pill)
        self.btn_transcrypt.setProperty('s4role', 'pillIcon')
        self.btn_transcrypt.setCursor(Qt.PointingHandCursor)
        self.btn_transcrypt.setToolTip('TS4-Transcrypt')
        if parts.on_open_transcrypt:
            self.btn_transcrypt.clicked.connect(parts.on_open_transcrypt)

        self.btn_theme = QToolButton(self.header_pill)
        self.btn_theme.setProperty('s4role', 'pillIcon')
        self.btn_theme.setCursor(Qt.PointingHandCursor)
        if parts.on_toggle_theme:
            self.btn_theme.clicked.connect(parts.on_toggle_theme)

        self.btn_update = QToolButton(self.header_pill)
        self.btn_update.setProperty('s4role', 'pillIcon')
        self.btn_update.setCursor(Qt.PointingHandCursor)
        if parts.on_open_updates:
            self.btn_update.clicked.connect(parts.on_open_updates)

        self.header_pill.row.addWidget(self.btn_lang_chip)
        self.header_pill.row.addWidget(self.btn_transcrypt)
        self.header_pill.row.addWidget(self.btn_theme)
        self.header_pill.row.addWidget(self.btn_update)
        header_row.addWidget(self.header_pill, alignment=Qt.AlignVCenter)
        main_layout.addLayout(header_row)

        # Cartões KPI (4 indicadores)
        kpi_row = QHBoxLayout()
        kpi_row.setContentsMargins(0, 0, 0, 0)
        kpi_row.setSpacing(10)
        self.kpi_total = HorizonKpiCard('strings', 'total', 'Strings', content)
        self.kpi_validated = HorizonKpiCard('validate', 'validated', 'Validadas', content)
        self.kpi_partial = HorizonKpiCard('replace', 'progress', 'Parciais', content)
        self.kpi_unvalidated = HorizonKpiCard('warning', 'unvalidated', 'Não traduzidas', content)
        for card in (self.kpi_total, self.kpi_validated, self.kpi_partial, self.kpi_unvalidated):
            kpi_row.addWidget(card, 1)
        main_layout.addLayout(kpi_row)

        # Painel principal (contém a interface real do Sims 4 Translator:
        # busca + filtros + seletor de arquivo/instância + ColorBar + TableView)
        self.workspace_panel = HorizonPanel(content)
        ws_layout = QVBoxLayout(self.workspace_panel)
        ws_layout.setContentsMargins(14, 12, 14, 14)
        ws_layout.setSpacing(10)

        toolbar_row = QHBoxLayout()
        toolbar_row.setContentsMargins(0, 0, 0, 0)
        toolbar_row.setSpacing(8)

        if parts.search_edit is not None:
            self.search_box = HorizonSearchBox(parts.search_edit, self.workspace_panel)
            parts.search_edit.show()
            self.search_box.setMinimumWidth(180)
            self.search_box.setMaximumWidth(250)
            toolbar_row.addWidget(self.search_box)
        else:
            self.search_box = None

        if parts.search_toggle is not None:
            parts.search_toggle.setParent(self.workspace_panel)
            parts.search_toggle.setFixedSize(34, 34)
            parts.search_toggle.setIconSize(QSize(18, 18))
            parts.search_toggle.show()
            toolbar_row.addWidget(parts.search_toggle)

        if parts.filter_buttons:
            filter_bar = QFrame(self.workspace_panel)
            filter_bar.setObjectName('horizonFilterBar')
            filter_bar.setFixedHeight(34)
            fb_layout = QHBoxLayout(filter_bar)
            fb_layout.setContentsMargins(4, 3, 4, 3)
            fb_layout.setSpacing(3)
            for idx, btn in enumerate(parts.filter_buttons):
                if idx == 4:
                    vdiv = QFrame(filter_bar)
                    vdiv.setObjectName('horizonVDivider')
                    vdiv.setFixedHeight(18)
                    fb_layout.addWidget(vdiv)
                btn.setParent(filter_bar)
                btn.setFixedSize(28, 26)
                btn.setIconSize(QSize(16, 16))
                btn.show()
                fb_layout.addWidget(btn)
            toolbar_row.addWidget(filter_bar)

        toolbar_row.addStretch(1)

        if parts.files_combo is not None:
            parts.files_combo.setParent(self.workspace_panel)
            parts.files_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            parts.files_combo.setMinimumWidth(220)
            parts.files_combo.setMaximumWidth(460)
            parts.files_combo.show()
            toolbar_row.addWidget(parts.files_combo, 6)

        if parts.instances_combo is not None:
            parts.instances_combo.setParent(self.workspace_panel)
            parts.instances_combo.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
            parts.instances_combo.setMinimumWidth(188)
            parts.instances_combo.setMaximumWidth(235)
            parts.instances_combo.show()
            toolbar_row.addWidget(parts.instances_combo, 0)

        ws_layout.addLayout(toolbar_row)

        if parts.colorbar is not None:
            parts.colorbar.setParent(self.workspace_panel)
            ws_layout.addWidget(parts.colorbar)

        if parts.tableview is not None:
            parts.tableview.setParent(self.workspace_panel)
            ws_layout.addWidget(parts.tableview, 1)

        main_layout.addWidget(self.workspace_panel, 1)

        if parts.progress_widget is not None:
            parts.progress_widget.setParent(content)
            main_layout.addWidget(parts.progress_widget)

        root.addWidget(content, 1)
        self.refresh_theme()

    def _build_nav_items(self, actions: List[ToolAction]) -> None:
        last_section = None
        for act in actions:
            if act.section != last_section:
                last_section = act.section
                cap = QLabel(act.section.upper(), self.sidebar)
                cap.setObjectName('horizonCaption')
                cap.setContentsMargins(10, 6 if self._section_labels else 2, 0, 2)
                self._section_labels[act.section] = cap
                self._nav_layout.addWidget(cap)
            btn = HorizonNavButton(
                act.icon or act.id,
                act.label,
                active=(act.id == 'strings'),
                parent=self.sidebar,
            )
            if act.tip:
                btn.setToolTip(act.tip)
            if act.on_click:
                btn.clicked.connect(act.on_click)
            self._nav_buttons[act.id] = btn
            self._nav_layout.addWidget(btn)

    def nav_button(self, action_id: str) -> Optional[HorizonNavButton]:
        return self._nav_buttons.get(action_id)

    def set_section_title(self, section_key: str, text: str) -> None:
        lbl = self._section_labels.get(section_key)
        if lbl is not None:
            lbl.setText(text.upper())

    def set_stats(self, stats: ShellStats) -> None:
        self.kpi_total.set_value(f'{stats.total:,}'.replace(',', '.'), f'({stats.packages})' if stats.packages else '')
        done = stats.validated + stats.translated
        pct = f'{(done * 100 // stats.total)}%' if stats.total else ''
        self.kpi_validated.set_value(f'{done:,}'.replace(',', '.'), pct)
        self.kpi_partial.set_value(f'{stats.partial:,}'.replace(',', '.'))
        self.kpi_unvalidated.set_value(f'{stats.unvalidated:,}'.replace(',', '.'))
        if stats.package_name:
            self.lbl_page_title.setText(stats.package_name)

    def set_update_available(self, available: bool, version: str = '') -> None:
        self._update_available = available
        p = S4Theme.P
        if available:
            self.btn_update.setIcon(render_icon('update', p.warn_fg, size=16))
            self.btn_update.setStyleSheet(
                f'background-color: {p.warn_bg}; border: 1px solid {p.warn_border}; border-radius: 15px;'
            )
            if version:
                self.btn_update.setToolTip(version)
        else:
            self.btn_update.setStyleSheet('')
            self.btn_update.setIcon(render_icon('update', p.tool_fg, size=16))

    def refresh_theme(self) -> None:
        p = S4Theme.P
        for btn in self._nav_buttons.values():
            btn.refresh_theme()
        for card in (self.kpi_total, self.kpi_validated, self.kpi_partial, self.kpi_unvalidated):
            card.refresh_theme()
        self.header_pill.refresh_theme()
        self.workspace_panel.refresh_theme()
        if self.search_box is not None:
            self.search_box.refresh_theme()

        self.btn_transcrypt.setIcon(render_icon('key', p.tool_fg, size=16))
        self.btn_theme.setIcon(render_icon('sun' if p.dark else 'moon', p.tool_fg, size=16))
        self.set_update_available(self._update_available)
