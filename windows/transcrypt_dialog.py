# -*- coding: utf-8 -*-
"""
Diálogo in-app do TS4-Transcrypt: permite consultar, revelar, copiar ou diagnosticar
o arquivo criptografado de chaves de API (<usuario>_Apikeys_Crypted.TS4CRYPT).
"""

import os
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from S4TR.Library.icons import render_icon
from S4TR.Library.theme import S4Theme
from S4TR.Library.widgets import HorizonFlagChip, HorizonPanel
from singletons.config import config
from singletons.interface import interface
from tools.ts4transcrypt import FIELD_LABELS, SENSITIVE_KEYS, inspect_ts4crypt_file
from utils import apikeys_crypto, paths


class TranscryptDialog(QDialog):
    """Consulta integrada do TS4-Transcrypt no Sims 4 Translator."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(640, 480)
        self.resize(680, 520)

        self._current_path = paths.apikeys_file()
        self._revealed = False
        self._values = {}
        self._rows = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        # Cabeçalho + Status
        top_card = HorizonPanel(self)
        top_layout = QVBoxLayout(top_card)
        top_layout.setContentsMargins(16, 14, 16, 14)
        top_layout.setSpacing(8)

        title_row = QHBoxLayout()
        self.lbl_title = QLabel(self)
        self.lbl_title.setStyleSheet('font-size: 16px; font-weight: 800;')
        self.chip_status = HorizonFlagChip('neutral', '', self)
        title_row.addWidget(self.lbl_title, 1)
        title_row.addWidget(self.chip_status)
        top_layout.addLayout(title_row)

        self.lbl_desc = QLabel(self)
        self.lbl_desc.setObjectName('muted')
        self.lbl_desc.setWordWrap(True)
        top_layout.addWidget(self.lbl_desc)

        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        self.txt_file = QLineEdit(self)
        self.txt_file.setReadOnly(True)
        self.txt_file.setObjectName('monospace')
        self.btn_browse = QPushButton(self)
        self.btn_browse.clicked.connect(self._browse_file)
        self.btn_default = QPushButton(self)
        self.btn_default.clicked.connect(self._use_default_file)
        path_row.addWidget(self.txt_file, 1)
        path_row.addWidget(self.btn_browse)
        path_row.addWidget(self.btn_default)
        top_layout.addLayout(path_row)

        root.addWidget(top_card)

        # Cartão com campos descriptografados
        keys_card = HorizonPanel(self)
        keys_layout = QVBoxLayout(keys_card)
        keys_layout.setContentsMargins(16, 14, 16, 14)
        keys_layout.setSpacing(10)

        self.lbl_error = QLabel(self)
        self.lbl_error.setWordWrap(True)
        self.lbl_error.setVisible(False)
        keys_layout.addWidget(self.lbl_error)

        form = QFormLayout()
        form.setSpacing(8)
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)

        for key, default_label in FIELD_LABELS:
            lbl = QLabel(default_label, self)
            field_row = QHBoxLayout()
            field_row.setContentsMargins(0, 0, 0, 0)
            field_row.setSpacing(6)

            edit = QLineEdit(self)
            edit.setReadOnly(True)
            edit.setObjectName('monospace')
            if key in SENSITIVE_KEYS:
                edit.setEchoMode(QLineEdit.Password)

            btn_copy = QPushButton(self)
            btn_copy.setFixedWidth(34)
            btn_copy.clicked.connect(lambda _=False, k=key: self._copy_key(k))

            field_row.addWidget(edit, 1)
            field_row.addWidget(btn_copy)
            form.addRow(lbl, field_row)
            self._rows[key] = (lbl, edit, btn_copy)

        keys_layout.addLayout(form)
        root.addWidget(keys_card, 1)

        # Rodapé de ações
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.btn_reveal = QPushButton(self)
        self.btn_reveal.clicked.connect(self._toggle_reveal)

        self.btn_reset_store = QPushButton(self)
        self.btn_reset_store.clicked.connect(self._reset_broken_store)
        self.btn_reset_store.setVisible(False)

        self.btn_close = QPushButton(self)
        self.btn_close.setProperty('s4role', 'primary')
        self.btn_close.setDefault(True)
        self.btn_close.clicked.connect(self.close)

        btn_row.addWidget(self.btn_reveal)
        btn_row.addWidget(self.btn_reset_store)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

        self.retranslate()
        self.refresh_theme()

    def retranslate(self) -> None:
        self.setWindowTitle(interface.text('TranscryptDialog', 'TS4-Transcrypt — API Key Inspector'))
        self.lbl_title.setText(interface.text('TranscryptDialog', 'TS4-Transcrypt — Encrypted API Keys'))
        self.lbl_desc.setText(interface.text(
            'TranscryptDialog',
            'Keys are encrypted with your OS username and computer name in a .TS4CRYPT file. '
            'Only the same user on this same computer can decrypt them.'
        ))
        self.btn_browse.setText(interface.text('TranscryptDialog', 'Open file...'))
        self.btn_default.setText(interface.text('TranscryptDialog', 'Current user'))
        self.btn_reset_store.setText(interface.text('TranscryptDialog', 'Reset unreadable file'))
        self.btn_close.setText(interface.text('TranscryptDialog', 'Close'))
        self._update_reveal_label()
        for _, (_, _, btn_copy) in self._rows.items():
            btn_copy.setToolTip(interface.text('MainWindow', 'Copy'))

    def _update_reveal_label(self) -> None:
        key_txt = 'Hide keys' if self._revealed else 'Reveal keys'
        self.btn_reveal.setText(interface.text('TranscryptDialog', key_txt))

    def refresh_theme(self) -> None:
        p = S4Theme.P
        self.lbl_error.setStyleSheet(f'color: {p.error_fg}; font-weight: 600;')
        self.btn_reveal.setIcon(render_icon('eye', p.text, size=15))
        for _, (_, _, btn_copy) in self._rows.items():
            btn_copy.setIcon(render_icon('copy', p.text, size=14))
        self.chip_status.refresh_theme()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_theme()
        self.load_file(self._current_path)

    def _browse_file(self) -> None:
        start_dir = os.path.dirname(self._current_path) if self._current_path else paths.config_dir()
        filename, _ = QFileDialog.getOpenFileName(
            self,
            interface.text('TranscryptDialog', 'Open file...'),
            start_dir,
            'TS4CRYPT (*.TS4CRYPT *.ts4crypt);;All (*)',
        )
        if filename:
            self.load_file(filename)

    def _use_default_file(self) -> None:
        self.load_file(paths.apikeys_file())

    def load_file(self, path: str) -> None:
        self._current_path = path
        self.txt_file.setText(path)
        self._values = {}
        self.lbl_error.setVisible(False)
        self.btn_reset_store.setVisible(False)

        if not os.path.isfile(path):
            self.chip_status.set_chip('warn', interface.text('TranscryptDialog', 'Not created yet'))
            for key, (_, edit, btn_copy) in self._rows.items():
                edit.setText('')
                edit.setPlaceholderText(interface.text('TranscryptDialog', '(empty)'))
                btn_copy.setEnabled(False)
            return

        try:
            data = inspect_ts4crypt_file(path)
        except (OSError, apikeys_crypto.ApiKeysDecryptError) as exc:
            self.chip_status.set_chip('unvalidated', interface.text('TranscryptDialog', 'Decrypt failed'))
            self.lbl_error.setText(str(exc))
            self.lbl_error.setVisible(True)
            is_default = os.path.abspath(path) == os.path.abspath(paths.apikeys_file())
            self.btn_reset_store.setVisible(is_default and config.api_store_broken)
            for _, edit, btn_copy in self._rows.values():
                edit.setText('')
                btn_copy.setEnabled(False)
            return

        self.chip_status.set_chip('translated', interface.text('TranscryptDialog', 'Decrypted OK'))
        self._values = data
        for key, (_, edit, btn_copy) in self._rows.items():
            val = data.get(key) or ''
            edit.setText(val)
            edit.setPlaceholderText(interface.text('TranscryptDialog', '(empty)') if not val else '')
            btn_copy.setEnabled(bool(val))

    def _toggle_reveal(self) -> None:
        self._revealed = not self._revealed
        mode = QLineEdit.Normal if self._revealed else QLineEdit.Password
        for key, (_, edit, _) in self._rows.items():
            if key in SENSITIVE_KEYS:
                edit.setEchoMode(mode)
        self._update_reveal_label()

    def _copy_key(self, key: str) -> None:
        val = self._values.get(key) or ''
        if val:
            QApplication.clipboard().setText(val)

    def _reset_broken_store(self) -> None:
        resp = QMessageBox.question(
            self,
            self.windowTitle(),
            interface.text(
                'TranscryptDialog',
                'Overwrite the unreadable .TS4CRYPT file with an empty store so you can save new API keys?'
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if resp == QMessageBox.StandardButton.Yes:
            config.reset_api_store()
            self.load_file(paths.apikeys_file())
