# -*- coding: utf-8 -*-

import os
import threading

from PySide6.QtCore import QObject, QTimer, Qt, Signal, Slot
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import QApplication, QMainWindow, QMenu, QMessageBox

from S4TR.Library.shell import ShellStats
from S4TR.Library.theme import S4Theme
from singletons.config import config
from singletons.interface import interface
from singletons.signals import progress_signals, window_signals
from singletons.state import app_state
from singletons.translator import translator
from singletons.undo import undo
from utils import updater
from utils.constants import *
from utils.functions import open_supported, open_xml, save_package, save_xml, text_to_stbl

from .about_dialog import AboutDialog
from .edit_dialog import EditDialog
from .export_dialog import ExportDialog
from .import_dialog import ImportDialog
from .options_dialog import OptionsDialog
from .replace_dialog import ReplaceDialog
from .transcrypt_dialog import TranscryptDialog
from .translate_dialog import TranslateDialog, apply_translation, variables_warning
from .ui.main_window import Ui_MainWindow
from .updater_dialog import UpdaterDialog


class _AutoUpdateSignals(QObject):
    finished = Signal(object)


class ColumnAction(QAction):

    def __init__(self, parent=None, text=None, index=0) -> None:
        super().__init__(parent)

        self.main_window = parent
        self.setCheckable(True)

        self.__text = text
        self.__index = index

        name = self.config_name
        self.__checked = config.value('view', name) if name else False
        self.setChecked(self.__checked)
        self.triggered.connect(self.clicked)

    def retranslate(self):
        self.setText(interface.text('MainTableView', self.__text))

    @property
    def config_name(self):
        if self.__index == COLUMN_MAIN_ID:
            return 'id'
        elif self.__index == COLUMN_MAIN_INSTANCE:
            return 'instance'
        elif self.__index == COLUMN_MAIN_GROUP:
            return 'group'
        elif self.__index == COLUMN_MAIN_SOURCE:
            return 'source'
        elif self.__index == COLUMN_MAIN_COMMENT:
            return 'comment'
        return None

    def clicked(self):
        self.__checked = not self.__checked
        self.setChecked(self.__checked)
        self.main_window.tableview.setColumnHidden(self.__index, not self.__checked)
        name = self.config_name
        if name:
            config.set_value('view', name, self.__checked)


class MainWindow(QMainWindow, Ui_MainWindow):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)

        self.setAcceptDrops(True)

        self.tableview.doubleClicked.connect(self.edit_string)
        self.tableview.customContextMenuRequested.connect(self.generate_item_context_menu)

        self.action_load_file.triggered.connect(self.load_file)
        self.action_add_file.triggered.connect(self.add_file)
        self.action_save.triggered.connect(self.save)
        self.action_save_as.triggered.connect(self.save_as)
        self.action_finalize.triggered.connect(self.finalize)
        self.action_finalize_as.triggered.connect(self.finalize_as)
        self.action_load_bundle.triggered.connect(self.load_bundle)
        self.action_save_bundle.triggered.connect(self.save_bundle)
        self.action_import_translation.triggered.connect(self.import_translation)
        self.action_export_stbl.triggered.connect(self.export_translation_stbl)
        self.action_export_xml.triggered.connect(self.export_translation_xml)
        self.action_export_xml_dp.triggered.connect(self.export_translation_xml_dp)
        self.action_export_json_s4s.triggered.connect(self.export_translation_json_s4s)
        self.action_export_binary_s4s.triggered.connect(self.export_translation_binary_s4s)
        self.action_save_dictionary.triggered.connect(self.save_dictionary)
        self.action_close.triggered.connect(self.close_package)
        self.action_exit.triggered.connect(self.close)  # passa pela pergunta de salvar

        self.action_replace.triggered.connect(self.replace)
        self.action_translate_from_dictionaries.triggered.connect(self.translate_from_dict)
        self.action_validate_all_translations.triggered.connect(self.validate_2_all)
        self.action_reset_all_translations.triggered.connect(self.validate_0_all)
        self.action_translate.triggered.connect(self.batch_translate)
        self.action_undo.triggered.connect(self.undo_restore)

        self.action_colorbar.triggered.connect(self.colorbar_toggle)
        self.action_colorbar.setChecked(config.value('view', 'colorbar'))

        self.action_options.triggered.connect(self.options)
        self.action_transcrypt.triggered.connect(lambda: self.open_transcrypt())
        self.action_toggle_theme.triggered.connect(self.toggle_theme)
        self.action_check_updates.triggered.connect(self.open_updates)
        self.action_about.triggered.connect(self.open_about)

        self.action_group_original.triggered.connect(self.group_original)
        self.action_group_highbit.triggered.connect(self.group_highbit)
        self.action_group_lowbit.triggered.connect(self.group_lowbit)

        self.action_group_original.setChecked(config.value('group', 'original'))
        self.action_group_highbit.setChecked(config.value('group', 'highbit'))
        self.action_group_lowbit.setChecked(config.value('group', 'lowbit'))

        self.action_about_qt.triggered.connect(self.about_qt)

        self.action_num_standart.triggered.connect(self.num_standart)
        self.action_num_source.triggered.connect(self.num_source)
        self.action_num_xml_dp.triggered.connect(self.num_xml_dp)

        self.toolbar.search_toggle.triggered.connect(self.search_toggle)
        self.toolbar.filter_validate_0.triggered.connect(self.filter_timer_trigger)
        self.toolbar.filter_validate_1.triggered.connect(self.filter_timer_trigger)
        self.toolbar.filter_validate_2.triggered.connect(self.filter_timer_trigger)
        self.toolbar.filter_validate_3.triggered.connect(self.filter_timer_trigger)
        self.toolbar.filter_validate_4.triggered.connect(self.filter_timer_trigger)
        self.toolbar.edt_search.textChanged.connect(self.search_timer_trigger)
        self.toolbar.cb_files.currentIndexChanged.connect(self.change_file)
        self.toolbar.cb_instances.currentIndexChanged.connect(self.change_instance)

        self.colorbar.stats_changed.connect(self._on_colorbar_stats)

        self.__search_flag = SEARCH_IN_SOURCE

        self.edit_dialog = EditDialog(self)
        self.replace_dialog = ReplaceDialog(self)
        self.export_dialog = ExportDialog(self)
        self.import_dialog = ImportDialog(self)
        self.translate_dialog = TranslateDialog(self)
        self.transcrypt_dialog = TranscryptDialog(self)
        self.updater_dialog = UpdaterDialog(self)
        self.about_dialog = AboutDialog(self)

        self.tableview.set_model()
        self.edit_dialog.tableview.set_model()

        self.num_change()

        self.action_column = [
            ColumnAction(self, 'ID', COLUMN_MAIN_ID),
            ColumnAction(self, 'Instance', COLUMN_MAIN_INSTANCE),
            ColumnAction(self, 'Group', COLUMN_MAIN_GROUP),
            ColumnAction(self, 'Original', COLUMN_MAIN_SOURCE),
            ColumnAction(self, 'Comment', COLUMN_MAIN_COMMENT),
        ]

        for col in self.action_column:
            self.menu_view.insertAction(self.action_insert, col)
        self.menu_view.insertSeparator(self.action_insert)

        self.menu_view.removeAction(self.action_insert)
        self.action_insert = None

        self.filter_timer = QTimer()
        self.filter_timer.setSingleShot(True)
        self.filter_timer.timeout.connect(self.update_proxy)

        progress_signals.initiate.connect(self.__initiate_progress)
        progress_signals.increment.connect(self.__increment_progress)
        progress_signals.finished.connect(self.__finished_progress)

        window_signals.message.connect(self.__message)

        undo.signals.updated.connect(self.__undo_updated)
        undo.signals.restored.connect(self.__undo_restored)

        app_state.packages_storage.signals.loaded.connect(self.__packages_loaded)
        app_state.packages_storage.signals.closed.connect(self.__packages_closed)
        app_state.packages_storage.signals.cleared.connect(self.__packages_cleared)

        self._update_signals = _AutoUpdateSignals(self)
        self._update_signals.finished.connect(self._on_background_update_check)
        self._latest_update_result = None
        self._auto_check_started = False

        S4Theme.subscribe(self._on_theme_changed)

        self.retranslate()
        self.set_state_menu()
        self.update_horizon_stats()

    def _on_theme_changed(self, _palette) -> None:
        self.shell.refresh_theme()
        self.tableview.viewport().update()
        self.tableview.horizontalHeader().viewport().update()
        self.colorbar.update()
        self.retranslate_theme_label()

    def retranslate_theme_label(self) -> None:
        if S4Theme.P.dark:
            self.action_toggle_theme.setText(interface.text('HorizonUI', 'Switch to White Theme'))
            self.shell.btn_theme.setToolTip(interface.text('HorizonUI', 'Switch to White Theme'))
        else:
            self.action_toggle_theme.setText(interface.text('HorizonUI', 'Switch to Black Theme'))
            self.shell.btn_theme.setToolTip(interface.text('HorizonUI', 'Switch to Black Theme'))

    def retranslate(self):
        self.action_load_file.setText(interface.text('MainWindow', 'Load file...'))
        self.action_save_as.setText(interface.text('MainWindow', 'Save as...'))
        self.action_close.setText(interface.text('MainWindow', 'Close'))
        self.action_save.setText(interface.text('MainWindow', 'Save'))
        self.action_save_dictionary.setText(interface.text('MainWindow', 'Save dictionary'))
        self.action_replace.setText(interface.text('MainWindow', 'Search and replace...'))
        self.action_validate_all_translations.setText(interface.text('MainWindow', 'Validate all translations'))
        self.action_reset_all_translations.setText(interface.text('MainWindow', 'Reset all translations'))
        self.action_exit.setText(interface.text('MainWindow', 'Exit'))
        self.action_add_file.setText(interface.text('MainWindow', 'Add file...'))
        self.action_undo.setText(interface.text('MainWindow', 'Undo'))
        self.action_about_qt.setText(interface.text('MainWindow', 'About Qt...'))
        self.action_about.setText(interface.text('AboutDialog', 'About Sims 4 Translator'))
        self.action_check_updates.setText(interface.text('UpdaterDialog', 'Check for updates...'))
        self.action_options.setText(interface.text('MainWindow', 'Options...'))
        self.action_transcrypt.setText(interface.text('OptionsDialog', 'TS4-Transcrypt...'))
        self.action_export_xml.setText(interface.text('MainWindow', 'To XML...'))
        self.action_translate_from_dictionaries.setText(interface.text('MainWindow', 'Translate from dictionaries'))
        self.action_translate.setText(interface.text('MainWindow', 'Batch translate...'))
        self.action_finalize.setText(interface.text('MainWindow', 'Finalize package'))
        self.action_finalize_as.setText(interface.text('MainWindow', 'Finalize package as...'))
        self.action_export_xml_dp.setText(interface.text('MainWindow', 'To XML (Deaderpool\'s STBL editor)...'))
        self.action_group_original.setText(interface.text('MainWindow', 'Use original group'))
        self.action_group_highbit.setText(interface.text('MainWindow', 'Use high-bit'))
        self.action_export_stbl.setText(interface.text('MainWindow', 'To STBL...'))
        self.action_export_json_s4s.setText(interface.text('MainWindow', 'To JSON (Sims 4 Studio format)...'))
        self.action_export_binary_s4s.setText(interface.text('MainWindow', 'To Binary (Sims 4 Studio format)...'))
        self.action_group_lowbit.setText(interface.text('MainWindow', 'Use low-bit'))
        self.action_import_translation.setText(interface.text('MainWindow', 'Import translation...'))
        self.action_save_bundle.setText(interface.text('MainWindow', 'Save bundle...'))
        self.action_load_bundle.setText(interface.text('MainWindow', 'Load bundle...'))
        self.action_num_standart.setText(interface.text('MainWindow', 'Standart'))
        self.action_num_source.setText(interface.text('MainWindow', 'From the source file'))
        self.action_num_xml.setText(interface.text('MainWindow', 'XML format'))
        self.action_num_xml_dp.setText(interface.text('MainWindow', 'XML format (Deaderpool\'s STBL editor)'))
        self.action_colorbar.setText(interface.text('MainWindow', 'Color visualization'))
        self.menu_file.setTitle(interface.text('MainWindow', 'File'))
        self.menu_export_translation.setTitle(interface.text('MainWindow', 'Export translation'))
        self.menu_translation.setTitle(interface.text('MainWindow', 'Translation'))
        self.menu_view.setTitle(interface.text('MainWindow', 'View'))
        self.menu_numeration.setTitle(interface.text('MainWindow', 'Numeration'))
        self.menu_options.setTitle(interface.text('MainWindow', 'Options'))
        self.menu_group.setTitle(interface.text('MainWindow', 'Group'))
        self.menu_help.setTitle(interface.text('MainWindow', 'Help'))

        for col in self.action_column:
            col.retranslate()

        # Textos da barra lateral e KPIs Horizon
        self.shell.set_section_title('files', interface.text('MainWindow', 'File'))
        self.shell.set_section_title('translation', interface.text('MainWindow', 'Translation'))
        self.shell.set_section_title('tools', interface.text('HorizonUI', 'Tools'))
        nav_labels = {
            'strings': interface.text('HorizonUI', 'Strings'),
            'open': interface.text('MainWindow', 'Load file...').rstrip('.'),
            'add_file': interface.text('MainWindow', 'Add file...').rstrip('.'),
            'save': interface.text('MainWindow', 'Save'),
            'finalize': interface.text('MainWindow', 'Finalize package'),
            'batch': interface.text('MainWindow', 'Batch translate...').rstrip('.'),
            'dict': interface.text('MainWindow', 'Translate from dictionaries'),
            'replace': interface.text('MainWindow', 'Search and replace...').rstrip('.'),
            'undo': interface.text('MainWindow', 'Undo'),
            'options': interface.text('MainWindow', 'Options...').rstrip('.'),
            'transcrypt': 'TS4-Transcrypt',
            'update': interface.text('UpdaterDialog', 'Updates'),
            'about': interface.text('HorizonUI', 'About'),
        }
        for key, label in nav_labels.items():
            btn = self.shell.nav_button(key)
            if btn is not None:
                btn.setText(label)

        self.shell.kpi_total.set_caption(interface.text('HorizonUI', 'Total strings'))
        self.shell.kpi_validated.set_caption(interface.text('HorizonUI', 'Validated'))
        self.shell.kpi_partial.set_caption(interface.text('HorizonUI', 'Partial'))
        self.shell.kpi_unvalidated.set_caption(interface.text('HorizonUI', 'Untranslated'))
        self.shell.btn_update.setToolTip(interface.text('UpdaterDialog', 'Updates'))
        self.retranslate_theme_label()
        self.update_horizon_stats()

    def showEvent(self, event):
        super().showEvent(event)
        app_state.set_tableview(self.tableview)
        app_state.set_monospace(self.monospace)
        if not self._auto_check_started:
            self._auto_check_started = True
            if config.value('updates', 'auto_check') and os.environ.get('QT_QPA_PLATFORM') != 'offscreen':
                QTimer.singleShot(1200, self._check_updates_background)

    def _check_updates_background(self):
        def worker():
            res = updater.check_for_updates()
            self._update_signals.finished.emit(res)

        threading.Thread(target=worker, daemon=True).start()

    @Slot(object)
    def _on_background_update_check(self, result: updater.UpdateCheckResult):
        self._latest_update_result = result
        if result.is_update_available and result.release is not None:
            tag = result.release.tag_name or result.release.title
            self.shell.set_update_available(
                True,
                interface.text('UpdaterDialog', 'Update available: {}').format(tag),
            )

    def toggle_theme(self):
        next_theme = 'light' if S4Theme.P.dark else 'dark'
        config.set_value('interface', 'theme', next_theme)
        S4Theme.apply(next_theme)

    def open_transcrypt(self, parent=None):
        dlg = TranscryptDialog(parent) if parent is not None else self.transcrypt_dialog
        dlg.exec()

    def open_updates(self):
        if self._latest_update_result is not None:
            self.updater_dialog._result = self._latest_update_result
        self.updater_dialog.exec()

    def open_about(self):
        self.about_dialog.retranslate()
        self.about_dialog.exec()

    def handle_cta_click(self):
        storage = app_state.packages_storage
        if not storage.enabled:
            self.load_file()
        elif not storage.multiplied:
            self.finalize()
        else:
            self.batch_translate()

    @Slot(int, int, int, int)
    def _on_colorbar_stats(self, translated_count, validated_count, progress_count, unvalidated_count):
        self._apply_horizon_stats(translated_count, validated_count, progress_count, unvalidated_count)

    def update_horizon_stats(self):
        items = app_state.packages_storage.items() if app_state.packages_storage else []
        t = v = p = u = 0
        for i in items:
            if i.flag == FLAG_TRANSLATED:
                t += 1
            elif i.flag == FLAG_VALIDATED:
                v += 1
            elif i.flag in (FLAG_PROGRESS, FLAG_REPLACED):
                p += 1
            elif i.flag == FLAG_UNVALIDATED:
                u += 1
        self._apply_horizon_stats(t, v, p, u)

    def _apply_horizon_stats(self, translated_count: int, validated_count: int, progress_count: int, unvalidated_count: int):
        storage = app_state.packages_storage
        total = translated_count + validated_count + progress_count + unvalidated_count
        pkg = storage.current_package if storage else None
        pkg_count = len(storage.packages) if storage else 0

        if pkg is not None:
            page_title = pkg.fullname
        elif pkg_count > 1:
            page_title = interface.text('HorizonUI', '{} packages loaded').format(pkg_count)
        else:
            page_title = interface.text('HorizonUI', 'Mod Translator')

        self.shell.set_stats(ShellStats(
            total=total,
            packages=pkg_count,
            validated=validated_count,
            translated=translated_count,
            partial=progress_count,
            unvalidated=unvalidated_count,
            package_name=page_title,
        ))

        src_lang = config.value('translation', 'source') or 'ENG_US'
        dst_lang = config.value('translation', 'destination') or 'POR_BR'
        self.shell.btn_lang_chip.setText(f'{src_lang} → {dst_lang}')

        if not storage or not storage.enabled:
            self.shell.lbl_cta_title.setText(interface.text('HorizonUI', 'Ready to translate?'))
            self.shell.lbl_cta_sub.setText(interface.text('HorizonUI', 'Open a .package, .stbl, XML or JSON file.'))
            self.shell.btn_cta.setText(interface.text('MainWindow', 'Load file...').rstrip('.'))
        elif not storage.multiplied:
            self.shell.lbl_cta_title.setText(interface.text('HorizonUI', 'Ready to finalize?'))
            self.shell.lbl_cta_sub.setText(f'{src_lang} → {dst_lang} · {total} strings')
            self.shell.btn_cta.setText(interface.text('MainWindow', 'Finalize package'))
        else:
            self.shell.lbl_cta_title.setText(interface.text('HorizonUI', 'Ready to translate?'))
            self.shell.lbl_cta_sub.setText(f'{pkg_count} packages · {total} strings')
            self.shell.btn_cta.setText(interface.text('MainWindow', 'Batch translate...').rstrip('.'))

    def dragEnterEvent(self, event):
        event.setAccepted(False)
        files = self._dropped_files(event)
        if files and all(f.lower().endswith(SUPPORTED_EXTENSIONS) for f in files):
            event.setAccepted(True)

    def dragMoveEvent(self, event):
        super().dragMoveEvent(event)

    @staticmethod
    def _dropped_files(event):
        # toLocalFile() funciona em Linux (X11/Wayland); o antigo replace('file:///', '') removia a "/" inicial
        return [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]

    def dropEvent(self, event):
        files = self._dropped_files(event)
        if files:
            self.load(files if len(files) > 1 else files[0])

    def closeEvent(self, event):
        if self.check_modified(True):
            self.save_config()
            event.accept()
        else:
            event.ignore()

    def keyPressEvent(self, event):
        ctrl = bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)

        if event.key() == Qt.Key_F1:
            if ctrl:
                self.validate_2_all()
            else:
                self.validate_2()

        elif event.key() == Qt.Key_F2:
            self.validate_1()

        elif event.key() == Qt.Key_F4:
            if ctrl:
                self.validate_0_all()
            else:
                self.validate_0()

        elif event.key() == Qt.Key_C and ctrl:
            self.copy()

        elif event.key() == Qt.Key_V and ctrl:
            self.paste()

        elif event.key() == Qt.Key_Enter or event.key() == Qt.Key_Return:
            self.edit_string()

        elif event.key() == Qt.Key_O and ctrl:
            self.open_file()

        elif event.key() == Qt.Key_S and ctrl:
            self.save()

        elif event.key() == Qt.Key_R and ctrl:
            self.replace()

        elif event.key() == Qt.Key_Z and ctrl:
            self.undo_restore()

        elif event.key() == Qt.Key_T and ctrl:
            self.translate()

        else:
            super().keyPressEvent(event)

    def search_toggle(self):
        if self.__search_flag == SEARCH_IN_SOURCE:
            self.__search_flag = SEARCH_IN_DESTINATION
            self.toolbar.search_toggle.setIcon(QIcon(':/images/search_dest.png'))
            self.toolbar.search_toggle.setToolTip(interface.text('ToolBar', 'Search in translation'))
        elif self.__search_flag == SEARCH_IN_DESTINATION:
            self.__search_flag = SEARCH_IN_ID
            self.toolbar.search_toggle.setIcon(QIcon(':/images/search_id.png'))
            self.toolbar.search_toggle.setToolTip(interface.text('ToolBar', 'Search in ID'))
        else:
            self.__search_flag = SEARCH_IN_SOURCE
            self.toolbar.search_toggle.setIcon(QIcon(':/images/search_source.png'))
            self.toolbar.search_toggle.setToolTip(interface.text('ToolBar', 'Search in original'))

        if self.toolbar.edt_search.text():
            self.filter_timer_trigger()

    def update_current_file(self):
        key = None
        if self.toolbar.cb_files.currentIndex() > 0:
            key = self.toolbar.cb_files.currentText()
        elif self.toolbar.cb_files.count() == 2:
            key = self.toolbar.cb_files.itemText(1)
        app_state.set_current_package(key)

    def update_current_instance(self):
        instance = None
        if self.toolbar.cb_instances.currentIndex() > 0:
            instance = self.toolbar.cb_instances.currentText()
        elif self.toolbar.cb_instances.count() == 2:
            instance = self.toolbar.cb_instances.itemText(1)
        app_state.set_current_instance(int(instance, 16) if instance else 0)

    def build_instances_list(self):
        self.toolbar.cb_instances.blockSignals(True)
        self.toolbar.cb_instances.clear()
        self.toolbar.cb_instances.addItem(interface.text('ToolBar', '-- All instances --'))
        if app_state.current_package:
            package = app_state.packages_storage.find(app_state.current_package)
            self.toolbar.cb_instances.addItems(package.instances)
        self.toolbar.cb_instances.blockSignals(False)

    def change_file(self):
        self.update_current_file()
        self.build_instances_list()
        self.update_current_instance()
        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.filter_timer_trigger()

    def change_instance(self):
        self.update_current_instance()
        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.filter_timer_trigger()

    def search_timer_trigger(self):
        self.filter_timer.start(250)

    def filter_timer_trigger(self):
        self.filter_timer.start(90)

    def update_proxy(self):
        flags = []
        if not self.toolbar.filter_validate_0.isChecked():
            flags.append(FLAG_UNVALIDATED)
        if not self.toolbar.filter_validate_1.isChecked():
            flags.append(FLAG_PROGRESS)
            flags.append(FLAG_REPLACED)
        if not self.toolbar.filter_validate_2.isChecked():
            flags.append(FLAG_VALIDATED)
        if not self.toolbar.filter_validate_3.isChecked():
            flags.append(FLAG_TRANSLATED)

        cb_instances = self.toolbar.cb_instances
        cb_files = self.toolbar.cb_files
        storage = app_state.packages_storage
        storage.proxy.filter(package=cb_files.currentText() if cb_files.currentIndex() > 0 else None,
                             instance=cb_instances.currentText() if cb_instances.currentIndex() > 0 else 0,
                             text=self.toolbar.edt_search.text(),
                             mode=self.__search_flag,
                             flags=flags,
                             different=self.toolbar.filter_validate_4.isChecked())

    def set_state_menu(self):
        state = app_state.packages_storage.enabled
        multiplied = app_state.packages_storage.multiplied

        self.action_import_translation.setEnabled(state)
        self.menu_export_translation.setEnabled(state)

        self.action_add_file.setEnabled(state)
        self.action_save.setEnabled(state)
        self.action_save_as.setEnabled(state)
        self.action_save_bundle.setEnabled(multiplied)
        self.action_save_dictionary.setEnabled(state)
        self.action_close.setEnabled(state)
        self.action_replace.setEnabled(state)
        self.action_translate_from_dictionaries.setEnabled(state)
        self.action_validate_all_translations.setEnabled(state)
        self.action_reset_all_translations.setEnabled(state)
        self.action_translate.setEnabled(state)

        self.action_finalize.setEnabled(state and not multiplied)
        self.action_finalize_as.setEnabled(state and not multiplied)

        # Sincroniza estado dos botões laterais Horizon
        for nav_id, enabled in (
            ('add_file', state),
            ('save', state),
            ('finalize', state and not multiplied),
            ('batch', state),
            ('dict', state),
            ('replace', state),
            ('undo', undo.available),
        ):
            btn = self.shell.nav_button(nav_id)
            if btn is not None:
                btn.setEnabled(enabled)

        self.colorbar.resfesh()
        self.colorbar.setVisible(config.value('view', 'colorbar') and state)
        self.update_horizon_stats()

    def check_modified(self, multi: bool = False):
        package = app_state.packages_storage.current_package
        if multi and app_state.packages_storage.modified or not multi and package and package.modified:
            flags = QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel

            response = QMessageBox.question(self,
                                            self.windowTitle(),
                                            interface.text('Messages', 'Save dictionary for modified packages?'),
                                            flags,
                                            QMessageBox.StandardButton.NoButton)

            if response == QMessageBox.Yes:
                try:
                    app_state.dictionaries_storage.save(multi=multi)
                except OSError as e:  # não conseguiu salvar: não descarta o trabalho
                    QMessageBox.critical(self, self.windowTitle(), str(e))
                    return False

            return response != QMessageBox.Cancel

        return True

    @staticmethod
    def save_config():
        try:
            config.save()
        except OSError:
            pass

    def load(self, filename: str, added: bool = False):
        if filename:
            if not added and not self.check_modified(True):  # abrir outro arquivo descarta o atual
                return
            if not app_state.dictionaries_storage.loaded:
                app_state.dictionaries_storage.load()
            app_state.packages_storage.load(filename, added)

    def open_file(self, added: bool = False):
        filename = open_supported(True)
        if filename:
            self.load(filename, added)

    def load_file(self):
        self.open_file()

    def add_file(self):
        self.open_file(True)

    def import_translation(self):
        filename = open_supported()
        if filename:
            found = False

            if filename.lower().endswith('.xml'):
                found = app_state.packages_storage.check_xml(filename)
            elif filename.lower().endswith('.stbl'):
                found = app_state.packages_storage.check_stbl(filename)
            elif filename.lower().endswith('.package'):
                found = app_state.packages_storage.check_package(filename)
            elif filename.lower().endswith('.json'):
                found = app_state.packages_storage.check_json(filename)
            elif filename.lower().endswith('.binary'):
                found = app_state.packages_storage.check_binary(filename)

            if found:
                self.import_dialog.filename = filename
                self.import_dialog.exec()
            else:
                QMessageBox.information(self, self.windowTitle(),
                                        interface.text('Messages', 'Not found text records in this file!'))

    def export_translation_stbl(self):
        self.export_dialog.stbl()

    def export_translation_xml(self):
        self.export_dialog.xml()

    def export_translation_xml_dp(self):
        self.export_dialog.xml_dp()

    def export_translation_json_s4s(self):
        self.export_dialog.json_s4s()

    def export_translation_binary_s4s(self):
        self.export_dialog.binary_s4s()

    def translate_from_dict(self):
        for item in app_state.packages_storage.items():
            if item.flag == FLAG_UNVALIDATED:
                translated = app_state.dictionaries_storage.search(source=item.source)
                if translated:
                    undo.wrap(item)
                    item.translate = translated[0]
                    item.flag = FLAG_PROGRESS if len(translated) > 1 else FLAG_TRANSLATED

        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.tableview.refresh()

        undo.commit()

    def batch_translate(self):
        self.translate_dialog.exec()

    def translate(self):
        items = self.tableview.selected_items()
        if not items:
            return

        if len(items) > 1:  # várias linhas: usa a tradução em lote (não congela e tem "Parar")
            self.translate_dialog.translate_selection()
            return

        item = items[0]
        progress_signals.initiate.emit(interface.text('System', 'Translating...'), 0)
        try:
            response = translator.translate(config.value('api', 'engine'), item.source)
        finally:
            progress_signals.finished.emit()

        if response.status_code != 200:
            QMessageBox.critical(self, self.windowTitle(), response.text)
            return

        ok = apply_translation(item, response.text)
        undo.commit()
        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.tableview.refresh()

        if not ok:
            QMessageBox.warning(self, self.windowTitle(), variables_warning())

    @staticmethod
    def save_dictionary():
        app_state.dictionaries_storage.save(force=True)

    def save(self):
        package = app_state.packages_storage.current_package
        if package:
            package.save()
        else:
            self.save_as()

    @staticmethod
    def save_as():
        package = app_state.packages_storage.current_package
        filename = save_package(
            package.filename if package else 'translate_merged_' + config.value('translation',
                                                                                'destination'))
        if filename:
            app_state.packages_storage.save(filename)

    @staticmethod
    def finalize():
        package = app_state.packages_storage.current_package
        if package:
            package.finalize()

    @staticmethod
    def finalize_as():
        package = app_state.packages_storage.current_package
        if package:
            filename = save_package(package.name)
            if filename:
                package.finalize(filename)

    def load_bundle(self):
        filename = open_xml()
        if filename and self.check_modified(True):
            if not app_state.dictionaries_storage.loaded:
                app_state.dictionaries_storage.load()
            app_state.packages_storage.load_bundle(filename)

    @staticmethod
    def save_bundle():
        filename = save_xml('packages_bundle')
        if filename:
            app_state.packages_storage.save_bundle(filename)

    def edit_string(self):
        item = self.tableview.selected_item()
        if item:
            self.edit_dialog.prepare(item)
            self.edit_dialog.exec()

    def validate_selected(self, flag):
        if not app_state.packages_storage.enabled:
            return

        items = self.tableview.selected_items()
        for item in items:
            undo.wrap(item)
            item.flag = flag
            item.translate_old = None
            if flag == FLAG_UNVALIDATED:
                item.translate = item.source

        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.tableview.refresh()

        undo.commit()

    def validate_all(self, flag):
        if not app_state.packages_storage.enabled:
            return

        for item in app_state.packages_storage.items():
            undo.wrap(item)
            item.flag = flag
            item.translate_old = None
            if flag == FLAG_UNVALIDATED:
                item.translate = item.source

        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.tableview.refresh()

        undo.commit()

    def validate_0(self):
        self.validate_selected(FLAG_UNVALIDATED)

    def validate_0_all(self):
        self.validate_all(FLAG_UNVALIDATED)

    def validate_1(self):
        self.validate_selected(FLAG_PROGRESS)

    def validate_2(self):
        self.validate_selected(FLAG_VALIDATED)

    def validate_2_all(self):
        self.validate_all(FLAG_VALIDATED)

    def copy(self):
        item = self.tableview.selected_item()
        if item:
            QApplication.clipboard().setText(item.translate)

    def paste(self):
        if not app_state.packages_storage.enabled:
            return

        paste = text_to_stbl(QApplication.clipboard().text())
        for item in self.tableview.selected_items():
            undo.wrap(item)
            item.translate = paste
            item.translate_old = None
            item.flag = FLAG_VALIDATED

        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.tableview.refresh()

        undo.commit()

    def close_package(self):
        package = app_state.current_package
        if self.check_modified(package is None):
            app_state.packages_storage.close()

    def replace(self):
        if app_state.packages_storage.enabled:
            self.replace_dialog.exec()

    def options(self):
        dlg = OptionsDialog(self)
        dlg.exec()
        self.save_config()
        self.update_horizon_stats()
        if not dlg.building:  # a janela precisa continuar viva até os dicionários terminarem
            dlg.deleteLater()

    def colorbar_toggle(self):
        config.set_value('view', 'colorbar', self.action_colorbar.isChecked())
        self.colorbar.setVisible(config.value('view', 'colorbar') and app_state.packages_storage.enabled)

    def group_change(self):
        self.action_group_original.setChecked(config.value('group', 'original'))
        self.action_group_highbit.setChecked(config.value('group', 'highbit'))
        self.action_group_lowbit.setChecked(config.value('group', 'lowbit'))

        for item in app_state.packages_storage.model.items:
            rid = item[RECORD_MAIN_RESOURCE_ORIGINAL]
            if not config.value('group', 'original'):
                rid = rid.convert_group(highbit=config.value('group', 'highbit'))
            item[RECORD_MAIN_GROUP] = rid.group
            item[RECORD_MAIN_RESOURCE] = rid

        self.tableview.refresh()

    def group_original(self):
        config.set_value('group', 'original', True)
        config.set_value('group', 'highbit', False)
        config.set_value('group', 'lowbit', False)
        self.group_change()

    def group_highbit(self):
        config.set_value('group', 'original', False)
        config.set_value('group', 'highbit', True)
        config.set_value('group', 'lowbit', False)
        self.group_change()

    def group_lowbit(self):
        config.set_value('group', 'original', False)
        config.set_value('group', 'highbit', False)
        config.set_value('group', 'lowbit', True)
        self.group_change()

    def num_change(self):
        numeration = config.value('view', 'numeration')
        self.action_num_standart.setChecked(numeration == NUMERATION_STANDART)
        self.action_num_source.setChecked(numeration == NUMERATION_SOURCE)
        self.action_num_xml_dp.setChecked(numeration == NUMERATION_XML_DP)
        self.tableview.refresh()

    def num_standart(self):
        config.set_value('view', 'numeration', NUMERATION_STANDART)
        self.num_change()

    def num_source(self):
        config.set_value('view', 'numeration', NUMERATION_SOURCE)
        self.num_change()

    def num_xml(self):
        config.set_value('view', 'numeration', NUMERATION_XML)
        self.num_change()

    def num_xml_dp(self):
        config.set_value('view', 'numeration', NUMERATION_XML_DP)
        self.num_change()

    @staticmethod
    def undo_restore():
        undo.restore()

    @staticmethod
    def about_qt():
        QApplication.instance().aboutQt()

    def generate_item_context_menu(self, position):
        index = self.sender().indexAt(position)
        if not index.isValid():
            return

        position.setY(position.y() + 22)

        context_menu = QMenu()

        edit_action = context_menu.addAction(QIcon(':/images/edit.png'), interface.text('MainWindow', 'Edit String'))
        edit_action.setShortcut('Enter')

        context_menu.addSeparator()

        validate_2_action = context_menu.addAction(QIcon(':/images/validate_2.png'),
                                                   interface.text('MainWindow', 'Validate as [translated]'))
        validate_2_action.setShortcut('F1')

        validate_1_action = context_menu.addAction(QIcon(':/images/validate_1.png'),
                                                   interface.text('MainWindow', 'Validate as [work in progress]'))
        validate_1_action.setShortcut('F2')

        validate_0_action = context_menu.addAction(QIcon(':/images/validate_0.png'),
                                                   interface.text('MainWindow', 'Cancel translation'))
        validate_0_action.setShortcut('F4')

        context_menu.addSeparator()

        copy_action = context_menu.addAction(QIcon(':/images/copy.png'), interface.text('MainWindow', 'Copy'))
        copy_action.setShortcut('Ctrl+C')

        paste_action = context_menu.addAction(QIcon(':/images/paste.png'), interface.text('MainWindow', 'Paste'))
        paste_action.setShortcut('Ctrl+V')

        context_menu.addSeparator()

        translate_action = context_menu.addAction(QIcon(':/images/api.png'), interface.text('MainWindow', 'Translate'))
        translate_action.setShortcut('Ctrl+T')

        action = context_menu.exec(self.sender().mapToGlobal(position))
        if action is None:
            return

        if action == edit_action:
            self.edit_string()

        if action == copy_action:
            self.copy()

        if action == paste_action:
            self.paste()

        if action == translate_action:
            self.translate()

        if action == validate_2_action:
            self.validate_2()

        if action == validate_1_action:
            self.validate_1()

        if action == validate_0_action:
            self.validate_0()

    @Slot(str)
    def __message(self, text: str):
        QMessageBox.information(self, self.windowTitle(), text)

    @Slot(str, int)
    def __initiate_progress(self, message: str, value: int):
        if value > 0:
            self.progress_bar.setMaximum(value)
            self.progress_bar.setValue(0)
        else:
            self.progress_bar.setMaximum(0)
            self.progress_bar.setValue(-1)
        self.progress_label.setText(message)
        self.percent_label.setText(self.progress_bar.text())
        self.progress_widget.setVisible(True)
        QApplication.processEvents()

    @Slot()
    def __increment_progress(self):
        maximum = self.progress_bar.maximum()
        value = self.progress_bar.value() + 1
        if maximum and value <= maximum:
            self.progress_bar.setValue(value)
            self.percent_label.setText(self.progress_bar.text())
            QApplication.processEvents()

    @Slot()
    def __finished_progress(self):
        self.progress_bar.setValue(0)
        self.percent_label.setText(self.progress_bar.text())
        self.progress_widget.setVisible(False)

    @Slot()
    def __undo_updated(self):
        self.action_undo.setEnabled(undo.available)
        btn = self.shell.nav_button('undo')
        if btn is not None:
            btn.setEnabled(undo.available)

    @Slot()
    def __undo_restored(self):
        self.action_undo.setEnabled(undo.available)
        btn = self.shell.nav_button('undo')
        if btn is not None:
            btn.setEnabled(undo.available)
        self.colorbar.resfesh()
        self.update_horizon_stats()
        self.tableview.refresh()

    @Slot(list)
    def __packages_loaded(self, keys: list):
        self.toolbar.cb_files.blockSignals(True)
        self.toolbar.cb_files.addItems(keys)
        if len(keys) == 1:
            self.toolbar.cb_files.setCurrentIndex(self.toolbar.cb_files.count() - 1)
        self.toolbar.cb_files.blockSignals(False)

        self.update_current_file()
        self.build_instances_list()
        self.update_current_instance()

        self.filter_timer.start()

        self.set_state_menu()

    @Slot(str)
    def __packages_closed(self, key: str):
        self.toolbar.cb_files.blockSignals(True)
        self.toolbar.cb_files.removeItem(self.toolbar.cb_files.findText(key))
        self.toolbar.cb_files.setCurrentIndex(0)
        self.toolbar.cb_files.blockSignals(False)

        self.update_current_file()
        self.build_instances_list()
        self.update_current_instance()

        self.filter_timer.start()

        self.set_state_menu()

    @Slot()
    def __packages_cleared(self):
        self.toolbar.cb_files.blockSignals(True)
        self.toolbar.cb_files.clear()
        self.toolbar.cb_files.addItem(interface.text('ToolBar', '-- All files --'))
        self.toolbar.cb_files.setCurrentIndex(0)
        self.toolbar.cb_files.blockSignals(False)

        self.toolbar.cb_instances.blockSignals(True)
        self.toolbar.cb_instances.clear()
        self.toolbar.cb_instances.addItem(interface.text('ToolBar', '-- All instances --'))
        self.toolbar.cb_instances.setCurrentIndex(0)
        self.toolbar.cb_instances.blockSignals(False)

        self.update_current_file()
        self.update_current_instance()

        self.filter_timer.start()

        self.set_state_menu()
