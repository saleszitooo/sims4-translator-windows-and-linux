# -*- coding: utf-8 -*-
"""Diálogo Sobre o Sims 4 Translator no estilo Horizon SaaS."""

from PySide6.QtCore import QUrl, Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from S4TR.Library.widgets import HorizonPanel
from singletons.interface import interface
from utils import updater
from utils.constants import APP_AUTHOR, APP_NAME, PORT_VERSION
from windows.splash_window import load_splash_pixmap


class AboutDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(460, 380)
        self.setMaximumWidth(520)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        card = HorizonPanel(self)
        col = QVBoxLayout(card)
        col.setContentsMargins(20, 20, 20, 18)
        col.setSpacing(8)

        lbl_logo = QLabel(self)
        lbl_logo.setAlignment(Qt.AlignCenter)
        pm = load_splash_pixmap()
        if not pm.isNull():
            lbl_logo.setPixmap(pm.scaled(88, 88, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        col.addWidget(lbl_logo)

        self.lbl_title = QLabel(f'{APP_NAME} v{PORT_VERSION}', self)
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setStyleSheet('font-size: 18px; font-weight: 800;')
        col.addWidget(self.lbl_title)

        self.lbl_sub = QLabel(self)
        self.lbl_sub.setObjectName('muted')
        self.lbl_sub.setAlignment(Qt.AlignCenter)
        self.lbl_sub.setWordWrap(True)
        col.addWidget(self.lbl_sub)

        self.lbl_credits = QLabel(self)
        self.lbl_credits.setAlignment(Qt.AlignCenter)
        self.lbl_credits.setWordWrap(True)
        col.addWidget(self.lbl_credits)

        links_row = QHBoxLayout()
        links_row.setSpacing(8)
        links_row.addStretch()
        self.btn_github = QPushButton('GitHub', self)
        self.btn_github.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(updater.releases_page_url())))
        self.btn_qt = QPushButton('About Qt', self)
        self.btn_qt.clicked.connect(lambda: QApplication.instance().aboutQt())
        links_row.addWidget(self.btn_github)
        links_row.addWidget(self.btn_qt)
        links_row.addStretch()
        col.addLayout(links_row)

        root.addWidget(card, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_close = QPushButton(self)
        self.btn_close.setProperty('s4role', 'primary')
        self.btn_close.setDefault(True)
        self.btn_close.clicked.connect(self.close)
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

        self.retranslate()

    def retranslate(self) -> None:
        self.setWindowTitle(interface.text('AboutDialog', 'About Sims 4 Translator'))
        self.lbl_sub.setText(interface.text(
            'AboutDialog',
            'Native Linux & Windows mod translator for The Sims 4 with Horizon SaaS interface (S4TR.Library).'
        ))
        self.lbl_credits.setText(
            interface.text('AboutDialog', 'Port & Horizon UI: {}').format(APP_AUTHOR)
            + '\n'
            + interface.text('AboutDialog', 'Original project: voky1 (MIT License)')
            + '\n'
            + interface.text('AboutDialog', 'Fonts: Roboto & JetBrains Mono')
        )
        self.btn_qt.setText(interface.text('MainWindow', 'About Qt...'))
        self.btn_close.setText(interface.text('TranscryptDialog', 'Close'))
