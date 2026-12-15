# -*- coding: utf-8 -*-
"""
Diálogo Horizon SaaS de verificação e instalação de atualizações automáticas.
"""

import threading
from typing import Optional

from PySide6.QtCore import QObject, QUrl, Qt, Signal, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)

from S4TR.Library.icons import render_icon
from S4TR.Library.theme import S4Theme
from S4TR.Library.widgets import HorizonFlagChip, HorizonPanel
from singletons.interface import interface
from utils import updater
from utils.constants import APP_NAME, PORT_VERSION


class _UpdaterSignals(QObject):
    checked = Signal(object)
    progress = Signal(int)
    status = Signal(str)
    done = Signal(bool, str)


class UpdaterDialog(QDialog):
    """Verifica lançamentos no GitHub e baixa/aplica atualizações no Linux e Windows."""

    def __init__(self, parent=None, initial_result: Optional[updater.UpdateCheckResult] = None):
        super().__init__(parent)
        self.setMinimumSize(540, 400)
        self.resize(560, 420)

        self._signals = _UpdaterSignals()
        self._signals.checked.connect(self._on_checked)
        self._signals.progress.connect(self._on_progress)
        self._signals.status.connect(self._on_status)
        self._signals.done.connect(self._on_done)

        self._result: Optional[updater.UpdateCheckResult] = initial_result
        self._busy = False
        self._cancelled = False

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        card = HorizonPanel(self)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(10)

        head_row = QHBoxLayout()
        self.lbl_title = QLabel(APP_NAME, self)
        self.lbl_title.setStyleSheet('font-size: 16px; font-weight: 800;')
        self.chip_status = HorizonFlagChip('neutral', '', self)
        head_row.addWidget(self.lbl_title, 1)
        head_row.addWidget(self.chip_status)
        card_layout.addLayout(head_row)

        self.lbl_versions = QLabel(self)
        self.lbl_versions.setObjectName('muted')
        card_layout.addWidget(self.lbl_versions)

        self.lbl_notes_title = QLabel(self)
        self.lbl_notes_title.setStyleSheet('font-weight: 700;')
        card_layout.addWidget(self.lbl_notes_title)

        self.txt_notes = QPlainTextEdit(self)
        self.txt_notes.setReadOnly(True)
        card_layout.addWidget(self.txt_notes, 1)

        self.lbl_progress = QLabel(self)
        self.lbl_progress.setObjectName('muted')
        self.lbl_progress.setVisible(False)
        card_layout.addWidget(self.lbl_progress)

        self.progress_bar = QProgressBar(self)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setVisible(False)
        card_layout.addWidget(self.progress_bar)

        root.addWidget(card, 1)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        self.btn_recheck = QPushButton(self)
        self.btn_recheck.clicked.connect(self.start_check)

        self.btn_open_release = QPushButton(self)
        self.btn_open_release.clicked.connect(self._open_release_page)

        self.btn_install = QPushButton(self)
        self.btn_install.setProperty('s4role', 'primary')
        self.btn_install.clicked.connect(self._start_install)
        self.btn_install.setVisible(False)

        self.btn_close = QPushButton(self)
        self.btn_close.clicked.connect(self.close)

        btn_row.addWidget(self.btn_recheck)
        btn_row.addWidget(self.btn_open_release)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_install)
        btn_row.addWidget(self.btn_close)
        root.addLayout(btn_row)

        self.retranslate()
        self.refresh_theme()

    def retranslate(self) -> None:
        self.setWindowTitle(interface.text('UpdaterDialog', 'Updates'))
        self.lbl_notes_title.setText(interface.text('UpdaterDialog', 'Release notes'))
        self.btn_recheck.setText(interface.text('UpdaterDialog', 'Check again'))
        self.btn_open_release.setText(interface.text('UpdaterDialog', 'Open GitHub'))
        self.btn_install.setText(interface.text('UpdaterDialog', 'Download and install'))
        self.btn_close.setText(interface.text('TranscryptDialog', 'Close'))

    def refresh_theme(self) -> None:
        p = S4Theme.P
        self.btn_recheck.setIcon(render_icon('update', p.text, size=15))
        self.chip_status.refresh_theme()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh_theme()
        if self._result is not None:
            self._apply_result(self._result)
        elif not self._busy:
            self.start_check()

    def closeEvent(self, event) -> None:
        self._cancelled = True
        super().closeEvent(event)

    def start_check(self) -> None:
        if self._busy:
            return
        self._busy = True
        self._cancelled = False
        self.btn_recheck.setEnabled(False)
        self.btn_install.setVisible(False)
        self.chip_status.set_chip('neutral', interface.text('UpdaterDialog', 'Checking...'))
        self.lbl_versions.setText(interface.text('UpdaterDialog', 'Current version: {}').format(f'v{PORT_VERSION}'))
        self.txt_notes.setPlainText(interface.text('UpdaterDialog', 'Checking GitHub Releases...'))

        def worker():
            res = updater.check_for_updates()
            self._signals.checked.emit(res)

        threading.Thread(target=worker, daemon=True).start()

    @Slot(object)
    def _on_checked(self, result: updater.UpdateCheckResult) -> None:
        self._busy = False
        self.btn_recheck.setEnabled(True)
        self._result = result
        self._apply_result(result)

    def _apply_result(self, result: updater.UpdateCheckResult) -> None:
        if result.error_message:
            self.chip_status.set_chip('unvalidated', interface.text('UpdaterDialog', 'Check failed'))
            self.lbl_versions.setText(interface.text('UpdaterDialog', 'Current version: {}').format(f'v{PORT_VERSION}'))
            self.txt_notes.setPlainText(result.error_message)
            self.btn_install.setVisible(False)
            return

        if not result.has_release or result.release is None:
            self.chip_status.set_chip('neutral', interface.text('UpdaterDialog', 'No releases'))
            self.lbl_versions.setText(interface.text('UpdaterDialog', 'Current version: {}').format(f'v{PORT_VERSION}'))
            self.txt_notes.setPlainText(interface.text('UpdaterDialog', 'No releases have been published on GitHub yet.'))
            self.btn_install.setVisible(False)
            return

        rel = result.release
        self.lbl_versions.setText(
            interface.text('UpdaterDialog', 'Current: {}  |  Latest: {}').format(f'v{PORT_VERSION}', rel.tag_name or rel.title)
        )
        self.txt_notes.setPlainText((rel.body or '').strip() or rel.title)

        if not result.is_update_available:
            self.chip_status.set_chip('translated', interface.text('UpdaterDialog', 'Up to date'))
            self.btn_install.setVisible(False)
            return

        self.chip_status.set_chip('warn', interface.text('UpdaterDialog', 'Update available'))
        asset = updater.select_platform_asset(rel)
        can_auto = asset is not None and not updater.is_source_run()
        self.btn_install.setVisible(can_auto)
        if not can_auto and updater.is_source_run():
            self.lbl_progress.setText(interface.text(
                'UpdaterDialog',
                'Running from source: use "Open GitHub" to download the latest release.'
            ))
            self.lbl_progress.setVisible(True)

    def _open_release_page(self) -> None:
        url = self._result.release.html_url if (self._result and self._result.release) else updater.releases_page_url()
        QDesktopServices.openUrl(QUrl(url))

    def _start_install(self) -> None:
        if self._busy or not (self._result and self._result.release):
            return
        asset = updater.select_platform_asset(self._result.release)
        if asset is None:
            self._open_release_page()
            return

        self._busy = True
        self._cancelled = False
        self.btn_install.setEnabled(False)
        self.btn_recheck.setEnabled(False)
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self.lbl_progress.setText(interface.text('UpdaterDialog', 'Downloading update... {}%').format(0))
        self.lbl_progress.setVisible(True)

        def shutdown():
            app = QApplication.instance()
            if app is not None:
                app.quit()

        def worker():
            try:
                ok = updater.download_and_apply(
                    asset,
                    shutdown_app=shutdown,
                    on_progress=lambda pct: self._signals.progress.emit(pct),
                    on_status=lambda st: self._signals.status.emit(st),
                    is_cancelled=lambda: self._cancelled,
                )
                self._signals.done.emit(ok, '')
            except Exception as exc:
                self._signals.done.emit(False, str(exc))

        threading.Thread(target=worker, daemon=True).start()

    @Slot(int)
    def _on_progress(self, pct: int) -> None:
        self.progress_bar.setValue(pct)
        self.lbl_progress.setText(interface.text('UpdaterDialog', 'Downloading update... {}%').format(pct))

    @Slot(str)
    def _on_status(self, status: str) -> None:
        if status == 'applying':
            self.lbl_progress.setText(interface.text('UpdaterDialog', 'Applying update and restarting...'))

    @Slot(bool, str)
    def _on_done(self, ok: bool, err: str) -> None:
        self._busy = False
        self.btn_install.setEnabled(True)
        self.btn_recheck.setEnabled(True)
        if not ok and err and not self._cancelled:
            self.progress_bar.setVisible(False)
            QMessageBox.critical(self, self.windowTitle(), err)
        elif not ok and not err and not self._cancelled:
            self.progress_bar.setVisible(False)
            self._open_release_page()
