# -*- coding: utf-8 -*-

from PySide6.QtCore import QAbstractTableModel, QObject, QRunnable, QThreadPool, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QDialog, QHeaderView, QLineEdit, QStyledItemDelegate

from S4TR.Library.icons import render_icon
from S4TR.Library.theme import S4Theme
from windows.ui.options_dialog import Ui_OptionsDialog

from packer.dbpf import DbpfPackage
from packer.stbl import Stbl
from storages.records import MainRecord

from singletons.config import config
from singletons.expansions import Expansion, expansions
from singletons.interface import interface
from singletons.languages import languages
from singletons.signals import progress_signals, window_signals
from singletons.state import app_state
from singletons.translator import DEFAULT_MODELS, DEFAULT_OPENAI_URL, ENGINE_CLAUDE, ENGINE_GEMINI, ENGINE_OPENAI
from utils import qt_i18n
from utils.constants import *
from utils.functions import opendir


class DictSignals(QObject):
    finished = Signal()
    failed = Signal(str)


class DictWorker(QRunnable):

    __slots__ = ()

    def __init__(self, expansion: Expansion):
        super().__init__()
        self.expansion = expansion
        self.signals = DictSignals()

    def run(self):
        # "finished" sempre é emitido, senão a barra de progresso fica presa
        try:
            self.__build()
        except Exception as e:
            self.signals.failed.emit(f'{self.expansion.folder}: {e}')
        finally:
            self.signals.finished.emit()

    def __build(self):
        file_source = self.expansion.file_source
        file_dest = self.expansion.file_dest

        _strings = {}
        items = []

        language_source = config.value('translation', 'source')
        language_dest = config.value('translation', 'destination')

        with DbpfPackage.read(file_source) as dbfile:
            for rid in dbfile.search_stbl():
                if rid.language == language_source:
                    stbl = Stbl(rid=rid, value=dbfile[rid].content)
                    for sid, value in stbl.strings.items():
                        if value:
                            _strings[sid] = value

        with DbpfPackage.read(file_dest) as dbfile:
            for rid in dbfile.search_stbl():
                if rid.language == language_dest:
                    stbl = Stbl(rid=rid, value=dbfile[rid].content)
                    for sid, value in stbl.strings.items():
                        if sid in _strings and _strings[sid] and value:
                            items.append(
                                MainRecord(0, sid, 0, 0, _strings[sid], value, FLAG_TRANSLATED, rid, rid, None, None,
                                           None, [], ''))

        app_state.dictionaries_storage.save_standalone(self.expansion.dictionary, items)


class Model(QAbstractTableModel):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.items = []
        self.count = 0

    def rowCount(self, parent=None):
        return self.count

    def columnCount(self, parent=None):
        return 3

    def data(self, index, role=None):
        if not index.isValid():
            return None

        row = index.row()
        column = index.column()

        if row < 0 or row >= self.count:
            return None

        item = self.items[row]
        extension = isinstance(item, tuple)
        p = S4Theme.P

        if role == Qt.TextAlignmentRole:
            if column == 2:
                return int(Qt.AlignRight | Qt.AlignVCenter)

        elif role == Qt.ForegroundRole:
            if extension:
                if not item.exists:
                    return QColor(p.muted)
                elif p.dark:
                    return QColor(p.editor_simname) if item.exists_strings else QColor(p.error_fg)

        elif role == Qt.DisplayRole:
            if not column:
                return None

            if column == 1:
                return item.offset + item.name if extension else interface.text('OptionsDialog', item)

            elif column == 2:
                return item.status + ' ' if extension else None

        return None


class DelegatePaint(QStyledItemDelegate):

    def __init__(self, parent=None, model=None):
        super().__init__(parent)
        self.__model = model
        self.__found = QColor('#dceedd')
        self.__not_found = QColor('#f2c3c2')

    def paint(self, painter, option, index):
        try:
            if not S4Theme.P.dark:
                row = index.row()
                if 0 <= row < self.__model.count:
                    item = self.__model.items[row]
                    extension = isinstance(item, tuple)
                    if extension and item.exists:
                        painter.fillRect(option.rect, self.__found if item.exists_strings else self.__not_found)
        except IndexError:
            pass
        super().paint(painter, option, index)


class OptionsDialog(QDialog, Ui_OptionsDialog):

    def __init__(self, parent):
        super().__init__(parent)
        self.setupUi(self)

        self.main_window = parent

        self.cb_backup.setChecked(bool(config.value('save', 'backup')))
        self.cb_experemental.setChecked(bool(config.value('save', 'experemental')))
        self.cb_strong.setChecked(bool(config.value('dictionaries', 'strong')))
        self.cb_auto_update.setChecked(bool(config.value('updates', 'auto_check')))

        for lang in interface.languages:
            self.cb_language.addItem(lang.name, lang.code)

        self.cb_language.setCurrentIndex(interface.current_index)

        for k in languages.locales:
            self.cb_source.addItem(k)
            self.cb_dest.addItem(k)

        self.cb_source.setCurrentText(config.value('translation', 'source'))
        self.cb_dest.setCurrentText(config.value('translation', 'destination'))

        self.cb_backup.clicked.connect(self.checkbox_click)
        self.cb_experemental.clicked.connect(self.checkbox_click)
        self.cb_strong.clicked.connect(self.checkbox_click)
        self.cb_auto_update.clicked.connect(self.checkbox_click)

        self.txt_path.setText(config.value('dictionaries', 'gamepath'))

        # motores de IA: (campo, chave) — cada campo grava direto na configuração
        self.__ai_fields = [
            (self.txt_gemini_key, 'gemini_key'), (self.txt_gemini_model, 'gemini_model'),
            (self.txt_openai_url, 'openai_url'), (self.txt_openai_key, 'openai_key'),
            (self.txt_openai_model, 'openai_model'),
            (self.txt_claude_key, 'claude_key'), (self.txt_claude_model, 'claude_model'),
        ]
        self.__secret_actions = []
        for edit, key in self.__ai_fields:
            edit.setText(config.value('api', key) or '')
            edit.textChanged.connect(self.change_ai_field)
            if edit.echoMode() == QLineEdit.Password:
                self.__attach_eye_action(edit)

        self.txt_gemini_model.setPlaceholderText(DEFAULT_MODELS[ENGINE_GEMINI])
        self.txt_openai_model.setPlaceholderText(DEFAULT_MODELS[ENGINE_OPENAI])
        self.txt_openai_url.setPlaceholderText(DEFAULT_OPENAI_URL)
        self.txt_claude_model.setPlaceholderText(DEFAULT_MODELS[ENGINE_CLAUDE])

        self.btn_transcrypt.clicked.connect(self.open_transcrypt)

        self.cb_language.currentIndexChanged.connect(self.interface_change)
        self.cb_theme.currentIndexChanged.connect(self.theme_change)
        self.cb_source.currentIndexChanged.connect(self.language_change)
        self.cb_dest.currentIndexChanged.connect(self.language_change)

        self.txt_path.textChanged.connect(self.change_path)
        self.btn_path.clicked.connect(self.select_path)

        self.btn_build.clicked.connect(self.build_click)

        self.culling_timer = QTimer()
        self.culling_timer.setSingleShot(True)
        self.culling_timer.timeout.connect(self.refresh)

        self.start_culling_timer()
        self.blank = Model()
        self.model = Model()
        self.model.items = expansions.items
        self.model.count = len(self.model.items)
        self.tableview.setModel(self.model)

        header = self.tableview.verticalHeader()
        header.setSectionResizeMode(QHeaderView.Fixed)
        header.setDefaultSectionSize(26)

        self.tableview.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.tableview.setColumnWidth(2, 150)
        self.tableview.setColumnHidden(0, True)

        self._delegate = DelegatePaint(self.tableview, model=self.model)
        self.tableview.setItemDelegate(self._delegate)

        self.__pool = QThreadPool()
        self.__progress = 0
        self.__errors = []

        self.retranslate()
        self._refresh_theme_icons()

    def __attach_eye_action(self, edit: QLineEdit) -> None:
        action = edit.addAction(render_icon('eye', S4Theme.P.muted, size=14), QLineEdit.TrailingPosition)

        def toggle():
            showing = edit.echoMode() == QLineEdit.Normal
            edit.setEchoMode(QLineEdit.Password if showing else QLineEdit.Normal)

        action.triggered.connect(toggle)
        self.__secret_actions.append(action)

    def _refresh_theme_icons(self) -> None:
        p = S4Theme.P
        self.btn_transcrypt.setIcon(render_icon('key', p.text, size=15))
        self.lbl_api_broken.setStyleSheet(f'color: {p.error_fg}; font-weight: 600;')
        for act in self.__secret_actions:
            act.setIcon(render_icon('eye', p.muted, size=14))

    @property
    def building(self) -> bool:
        return self.__progress > 0

    def retranslate(self):
        self.setWindowTitle(interface.text('OptionsDialog', 'Options and dictionaries'))
        self.gb_interface.setTitle(interface.text('OptionsDialog', 'Interface'))
        self.cb_backup.setText(interface.text('OptionsDialog', 'Create backup package before finalization'))
        self.cb_experemental.setText(interface.text('OptionsDialog',
                                                    'Saving translation without conflicts (experemental)'))
        self.cb_strong.setText(interface.text('OptionsDialog',
                                              'Do not use automatic translation from other dictionaries'))
        self.cb_auto_update.setText(interface.text('OptionsDialog', 'Check for updates automatically on startup'))
        self.gb_path.setTitle(interface.text('OptionsDialog', 'Game path'))
        self.gb_lang.setTitle(interface.text('OptionsDialog', 'Languages'))
        self.label_source.setText(interface.text('OptionsDialog', 'Source'))
        self.label_dest.setText(interface.text('OptionsDialog', 'Destination'))
        self.btn_build.setText(interface.text('OptionsDialog', 'Build dictionaries'))
        self.tabs.setTabText(self.tabs.indexOf(self.tab_general), interface.text('OptionsDialog', 'General'))
        self.tabs.setTabText(self.tabs.indexOf(self.tab_dictionaries), interface.text('OptionsDialog', 'Dictionaries'))

        self.tabs.setTabText(self.tabs.indexOf(self.tab_translators), interface.text('OptionsDialog', 'Translators'))
        self.lbl_ai_hint.setText(interface.text(
            'OptionsDialog', 'AI translators appear in the translator list once an API key is set. '
                             'Leave the model empty to use the default. Keys are encrypted and stored only '
                             'on this computer; use the Ts4Transcrypt tool to reveal them.'))
        self.btn_transcrypt.setText(interface.text('OptionsDialog', 'TS4-Transcrypt...'))
        if config.api_store_broken:
            self.lbl_api_broken.setText(interface.text(
                'OptionsDialog',
                'Could not decrypt the existing .TS4CRYPT file on this user/computer. '
                'Open TS4-Transcrypt to inspect or reset it before saving new keys.'
            ))
            self.lbl_api_broken.setVisible(True)
        else:
            self.lbl_api_broken.setVisible(False)

        self.gb_gemini.setTitle('Gemini (Google AI)')
        self.gb_openai.setTitle(interface.text('OptionsDialog', 'OpenAI / compatible (ChatGPT, DeepSeek, Grok, Ollama...)'))
        self.gb_claude.setTitle('Claude (Anthropic)')
        key, model, url = (interface.text('OptionsDialog', 'API key'), interface.text('OptionsDialog', 'Model'),
                           interface.text('OptionsDialog', 'Server URL'))
        self.lbl_gemini_key.setText(key)
        self.lbl_gemini_model.setText(model)
        self.lbl_openai_url.setText(url)
        self.lbl_openai_key.setText(key)
        self.lbl_openai_model.setText(model)
        self.lbl_claude_key.setText(key)
        self.lbl_claude_model.setText(model)

        self.lbl_language.setText(interface.text('OptionsDialog', 'Language'))
        self.lbl_theme.setText(interface.text('OptionsDialog', 'Theme'))

        version = interface.version
        if version and version != APP_VERSION:
            self.lbl_language_hint.setText(interface.text('OptionsDialog', 'The translation version differs from the application version, so the interface may not be fully translated'))
            self.lbl_language_hint.setVisible(True)
        else:
            self.lbl_language_hint.setVisible(False)

        authors = interface.authors
        if authors:
            self.lbl_language_authors.setText(interface.text('OptionsDialog', 'by {}').format(authors))
            self.lbl_language_authors.setVisible(True)
        else:
            self.lbl_language_authors.setVisible(False)

        self.cb_theme.blockSignals(True)
        self.cb_theme.clear()
        self.cb_theme.addItem(interface.text('OptionsDialog', 'Light'), 'light')
        self.cb_theme.addItem(interface.text('OptionsDialog', 'Dark'), 'dark')
        if config.is_dark_theme():
            self.cb_theme.setCurrentIndex(1)
        self.cb_theme.blockSignals(False)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def start_culling_timer(self):
        self.culling_timer.start(50)

    def refresh(self):
        self.tableview.setModel(self.blank)
        self.model = Model()
        self.model.items = expansions.items
        self.model.count = len(self.model.items)
        self.tableview.setModel(self.model)
        self._delegate = DelegatePaint(self.tableview, model=self.model)
        self.tableview.setItemDelegate(self._delegate)

    def open_transcrypt(self):
        if hasattr(self.main_window, 'open_transcrypt'):
            self.main_window.open_transcrypt(self)
            # Atualiza caso o usuário tenha resetado um .TS4CRYPT quebrado e salvo novas chaves
            for edit, key in self.__ai_fields:
                edit.blockSignals(True)
                edit.setText(config.value('api', key) or '')
                edit.blockSignals(False)
            self.retranslate()

    def change_ai_field(self):
        for edit, key in self.__ai_fields:
            config.set_value('api', key, edit.text().strip())

    def change_path(self):
        config.set_value('dictionaries', 'gamepath', self.txt_path.text())
        self.start_culling_timer()

    def select_path(self):
        directory = opendir(config.value('dictionaries', 'gamepath'))
        if directory:
            self.txt_path.setText(directory)

    def language_change(self):
        config.set_value('translation', 'source', self.cb_source.currentText())
        config.set_value('translation', 'destination', self.cb_dest.currentText())
        self.start_culling_timer()
        if hasattr(self.main_window, 'update_horizon_stats'):
            self.main_window.update_horizon_stats()

    def theme_change(self):
        theme_name = self.cb_theme.currentData() or 'light'
        config.set_value('interface', 'theme', theme_name)
        S4Theme.apply(theme_name)
        self._refresh_theme_icons()
        self.tableview.viewport().update()
        self.lbl_theme_hint.setVisible(False)

    def interface_change(self):
        config.set_value('interface', 'language', self.cb_language.currentData())
        interface.reload()
        qt_i18n.apply(config.value('interface', 'language'))
        self.retranslate()
        self.model.layoutChanged.emit()
        self.main_window.edit_dialog.retranslate()
        self.main_window.export_dialog.retranslate()
        self.main_window.import_dialog.retranslate()
        self.main_window.replace_dialog.retranslate()
        self.main_window.translate_dialog.retranslate()
        if hasattr(self.main_window, 'transcrypt_dialog'):
            self.main_window.transcrypt_dialog.retranslate()
        if hasattr(self.main_window, 'updater_dialog'):
            self.main_window.updater_dialog.retranslate()
        if hasattr(self.main_window, 'about_dialog'):
            self.main_window.about_dialog.retranslate()
        self.main_window.retranslate()
        self.main_window.toolbar.retranslate()
        self.main_window.tableview.refresh()

    def checkbox_click(self):
        config.set_value('save', 'backup', self.cb_backup.isChecked())
        config.set_value('save', 'experemental', self.cb_experemental.isChecked())
        config.set_value('dictionaries', 'strong', self.cb_strong.isChecked())
        config.set_value('updates', 'auto_check', self.cb_auto_update.isChecked())

    def build_click(self):
        exists = expansions.exists()

        if exists and not self.building:
            self.__progress = len(exists)
            self.__errors = []
            self.btn_build.setEnabled(False)

            progress_signals.initiate.emit(interface.text('System', 'Build dictionaries...'), self.__progress)

            for exp in exists:
                worker = DictWorker(exp)
                worker.setAutoDelete(True)
                worker.signals.finished.connect(self.__finished)
                worker.signals.failed.connect(self.__failed)
                self.__pool.start(worker)

    @Slot()
    def __finished(self):
        progress_signals.increment.emit()
        self.__progress -= 1
        if self.__progress <= 0:
            self.__progress = 0
            self.btn_build.setEnabled(True)
            progress_signals.finished.emit()
            if self.__errors:
                window_signals.message.emit(interface.text('Messages', 'Could not open these files:')
                                            + '\n\n' + '\n'.join(self.__errors))

    @Slot(str)
    def __failed(self, text: str):
        self.__errors.append(text)

    def close_click(self):
        self.close()
