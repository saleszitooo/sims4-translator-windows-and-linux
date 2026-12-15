# -*- coding: utf-8 -*-

import operator
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QMessageBox

from .ui.export_dialog import Ui_ExportDialog

from singletons.interface import interface
from singletons.signals import progress_signals
from singletons.state import app_state
from utils import exporters
from utils.functions import opendir, save_xml, save_stbl, save_json, save_binary
from utils.constants import *


class ExportDialog(QDialog, Ui_ExportDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)

        self.__export = -1

        self.cb_current_instance.clicked.connect(self.current_instance_click)
        self.cb_separate_instances.clicked.connect(self.separate_instances_click)
        self.cb_separate_packages.clicked.connect(self.separate_packages_click)

        self.btn_export.clicked.connect(self.export_click)
        self.btn_cancel.clicked.connect(self.cancel_click)

        self.retranslate()

    def retranslate(self):
        self.setWindowTitle(interface.text('ExportDialog', 'Export translate'))
        self.gb_rec.setTitle(interface.text('ExportDialog', 'Exported records'))
        self.rb_all.setText(interface.text('ExportDialog', 'Everything'))
        self.rb_translated.setText(interface.text('ExportDialog', 'Everything but untranslated strings'))
        self.rb_selection.setText(interface.text('ExportDialog', 'Selection only'))
        self.cb_current_instance.setText(interface.text('ExportDialog', 'Only selected instance'))
        self.cb_separate_instances.setText(interface.text('ExportDialog', 'Each instance as a separate file'))
        self.cb_separate_packages.setText(interface.text('ExportDialog', 'Each package as a separate file'))
        self.btn_export.setText(interface.text('ExportDialog', 'Export'))
        self.btn_cancel.setText(interface.text('ExportDialog', 'Cancel'))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        self.__export = -1
        super().closeEvent(event)

    def current_instance_click(self):
        if self.cb_current_instance.isChecked():
            self.cb_separate_instances.setChecked(False)
            self.cb_separate_instances.setEnabled(False)
            self.cb_separate_packages.setChecked(False)
            self.cb_separate_packages.setEnabled(False)
        else:
            self.cb_separate_instances.setEnabled(True)
            self.cb_separate_packages.setEnabled(True)

    def separate_instances_click(self):
        if self.cb_separate_instances.isChecked():
            self.cb_current_instance.setChecked(False)
            self.cb_current_instance.setEnabled(False)
            self.cb_separate_packages.setChecked(False)
            self.cb_separate_packages.setEnabled(False)
        else:
            self.cb_current_instance.setEnabled(True)
            self.cb_separate_packages.setEnabled(True)

    def separate_packages_click(self):
        if self.cb_separate_packages.isChecked():
            self.cb_current_instance.setChecked(False)
            self.cb_current_instance.setEnabled(False)
            self.cb_separate_instances.setChecked(False)
            self.cb_separate_instances.setEnabled(False)
        else:
            self.cb_current_instance.setEnabled(True)
            self.cb_separate_instances.setEnabled(True)

    def stbl(self):
        self.__exec(EXPORT_STBL)

    def xml(self):
        self.__exec(EXPORT_XML)

    def xml_dp(self):
        self.__exec(EXPORT_XML_DP)

    def json_s4s(self):
        self.__exec(EXPORT_JSON_S4S)

    def binary_s4s(self):
        self.__exec(EXPORT_BINARY_S4S)

    def __exec(self, export: int):
        self.__export = export

        self.cb_current_instance.setVisible(False)
        self.cb_separate_instances.setVisible(False)
        self.cb_separate_packages.setVisible(False)

        package = app_state.packages_storage.current_package
        instance = app_state.packages_storage.current_instance

        if package is not None and instance > 0 and len(package.instances) > 1:
            self.cb_current_instance.setVisible(True)

        if self.__export != EXPORT_STBL:
            if not package or len(package.instances) > 1:
                self.cb_separate_instances.setVisible(True)

            if not package:
                self.cb_separate_packages.setVisible(True)

        self.setMinimumHeight(0)
        self.adjustSize()
        self.setMinimumSize(self.size())

        self.exec()

    def export(self):
        kind = self.__export
        storage = app_state.packages_storage
        package = storage.current_package
        instance = storage.current_instance

        current_instance = self.cb_current_instance.isVisible() and self.cb_current_instance.isChecked()
        separate_instances = self.cb_separate_instances.isVisible() and self.cb_separate_instances.isChecked()
        separate_packages = self.cb_separate_packages.isVisible() and self.cb_separate_packages.isChecked()

        if self.rb_selection.isChecked():
            items = app_state.tableview.selected_items()
        else:
            items = storage.model.items
            if package:
                items = [i for i in items if i.package == package.key]
                if instance > 0 and (current_instance or len(package.instances) == 1):
                    items = [i for i in items if i.instance == instance]
            if not self.rb_all.isChecked():
                items = [i for i in items if i.flag != FLAG_UNVALIDATED]

        items = sorted(items, key=operator.itemgetter(RECORD_MAIN_INDEX))

        if not items:
            QMessageBox.information(self, self.windowTitle(), interface.text('Messages', 'Nothing to export.'))
            return

        filename = None
        directory = None

        if exporters.needs_directory(kind, items, separate_instances or separate_packages):
            directory = opendir()
        else:
            # o nome do arquivo leva a instância no idioma de destino (o jogo e o S4S leem daí)
            one_table = len({exporters.target_rid(i) for i in items}) == 1
            if one_table and (current_instance or kind in exporters.SINGLE_TABLE or not package
                              or len(package.instances) == 1):
                name = exporters.target_rid(items[0]).filename
            elif package:
                name = package.name
            else:
                name = 'translate_merged'
            ask = {EXPORT_STBL: save_stbl, EXPORT_JSON_S4S: save_json,
                   EXPORT_BINARY_S4S: save_binary}.get(kind, save_xml)
            filename = ask(name)

        if not (filename or directory):
            return

        progress_signals.initiate.emit(interface.text('System', 'Exporting translate...'), 0)
        try:
            exporters.export(kind, items, filename=filename, directory=directory,
                             package_name=(lambda key: storage.find(key).name) if separate_packages else None)
        finally:
            progress_signals.finished.emit()

    def export_click(self):
        self.export()
        self.close()

    def cancel_click(self):
        self.close()
