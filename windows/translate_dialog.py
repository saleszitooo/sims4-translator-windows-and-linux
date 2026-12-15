# -*- coding: utf-8 -*-

import html
from PySide6.QtCore import Qt, QObject, QThreadPool, QRunnable, QTimer, Signal, Slot
from PySide6.QtWidgets import QDialog
from typing import Union, List

from windows.ui.translate_dialog import Ui_TranslateDialog

from storages.records import MainRecord

import themes.light as light
import themes.dark as dark

from singletons.config import config
from singletons.interface import interface
from singletons.signals import progress_signals, color_signals
from singletons.state import app_state
from singletons.translator import translator, STATUS_CANCELLED, STATUS_TOO_LONG
from singletons.undo import undo
from utils.functions import text_to_stbl, text_to_edit
from utils.constants import *


def split_by_char_limit(items: List[MainRecord], char_limit: int = 256) -> list:
    result = []
    current_chunk = []
    current_length = 0

    for item in items:
        text_length = len(item.source)
        if current_chunk and current_length + text_length > char_limit:
            result.append(current_chunk)
            current_chunk = [item]
            current_length = text_length
        else:
            current_chunk.append(item)
            current_length += text_length

    if current_chunk:
        result.append(current_chunk)

    return result


def apply_translation(item: MainRecord, text: str) -> bool:
    """Grava a tradução; se alguma variável mudou, deixa como parcial para revisão. True = tudo certo."""
    ok = translator.variables_ok(text_to_edit(item.source), text)
    undo.wrap(item)
    item.translate = text_to_stbl(text)
    item.flag = FLAG_VALIDATED if ok else FLAG_PROGRESS
    return ok


def variables_warning() -> str:
    return interface.text('Errors', 'Some variables or tags were changed by the translator. '
                                    'These lines were marked as partial.')


class TranslateSignals(QObject):
    finished = Signal()
    warning = Signal(str)
    error = Signal(str)


class BatchTranslateWorker(QRunnable):

    def __init__(self, chunk: Union[MainRecord, List[MainRecord]], engine: str):
        super().__init__()

        self.chunk = chunk
        self.engine = engine

        self.signals = TranslateSignals()

    def run(self):
        # Toda execução TEM que terminar emitindo "finished": o diálogo conta os trabalhos
        # concluídos; se um deles morresse por exceção, o botão ficava preso em "Parar" (issues #3, #6, #32).
        try:
            if not translator.is_cancelled():
                self._run()
        except Exception as e:
            self.signals.error.emit(str(e))
        finally:
            self.signals.finished.emit()

    def _run(self):
        chunk = self.chunk
        is_fast = not isinstance(chunk, MainRecord)

        if is_fast:
            text_strings = []

            for item in chunk:
                text_string = text_to_edit(item.source)
                hex_replacement_n = r"\x0a"
                hex_replacement_r = r"\x0d"
                text_string = text_string.replace("\n", hex_replacement_n)
                text_string = text_string.replace("\r", hex_replacement_r)
                text_strings.append(text_string)

            combined_text = '\n'.join(text_strings)

        else:
            combined_text = text_to_edit(chunk.source)

        response = translator.translate(self.engine, combined_text, patient=True)

        if response.status_code == STATUS_CANCELLED:
            return

        if response.status_code == STATUS_TOO_LONG and not is_fast:
            self.signals.warning.emit(response.text)  # só esta string; o lote continua
            return

        if response.status_code not in (200, STATUS_TOO_LONG):
            self.signals.error.emit(response.text)
            return

        if not is_fast:
            if chunk and not apply_translation(chunk, response.text):  # vazio = pacote já fechado
                self.signals.warning.emit(variables_warning())
            return

        translated_texts = response.text.split('\n') if response.status_code == 200 else []

        if len(translated_texts) == len(chunk):
            changed = False
            for item, translated_text in zip(chunk, translated_texts):
                if not item:
                    continue
                translated_text = translated_text.replace('\\x0a', '\n').replace('\\x0d', '\r')
                changed |= not apply_translation(item, translated_text)
            if changed:
                self.signals.warning.emit(variables_warning())
            return

        # O serviço devolveu um número diferente de linhas: em vez de perder o lote inteiro,
        # traduz as strings uma a uma (mais lento, mas completo).
        failed = 0
        changed = False
        for item in chunk:
            if translator.is_cancelled() or not item:
                return
            single = translator.translate(self.engine, text_to_edit(item.source), patient=True)
            if single.status_code == STATUS_CANCELLED:
                return
            if single.status_code == 200:
                if item:
                    changed |= not apply_translation(item, single.text)
            elif single.status_code in (401, 403, 456):
                self.signals.error.emit(single.text)
                return
            else:
                failed += 1
        if changed:
            self.signals.warning.emit(variables_warning())
        if failed:
            self.signals.warning.emit(interface.text('TranslateDialog', 'Some lines could not be translated.'))


class TranslateDialog(QDialog, Ui_TranslateDialog):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)

        self.cb_api.currentTextChanged.connect(self.change_api)

        self.btn_translate.clicked.connect(self.translate_click)
        self.btn_cancel.clicked.connect(self.cancel_click)

        self.__pool = QThreadPool()

        self.__progress = 0
        self.__translating = False
        self.__error = False
        self.__log = []
        self.__start_selection = False

        self.retranslate()

    def retranslate(self):
        self.setWindowTitle(interface.text('TranslateDialog', 'Batch translate'))
        self.rb_all.setText(interface.text('ImportDialog', 'Everything'))
        self.rb_validated.setText(interface.text('ImportDialog', 'Everything but already validated strings'))
        self.rb_validated_partial.setText(interface.text('ImportDialog',
                                                         'Everything but already validated and partial strings'))
        self.rb_partial.setText(interface.text('ImportDialog', 'Partial strings'))
        self.rb_selection.setText(interface.text('ImportDialog', 'Selection only'))
        self.btn_cancel.setText(interface.text('TranslateDialog', 'Cancel'))
        self.btn_translate.setText(interface.text('TranslateDialog', 'Translate'))
        self.rb_slow.setText(interface.text('TranslateDialog', 'Line-by-line translation'))
        self.rb_fast.setText(interface.text('TranslateDialog', 'Multiline translation'))
        self.lbl_slow.setText(interface.text('TranslateDialog', 'Slow but more accurate translation.'))
        self.lbl_fast.setText(interface.text('TranslateDialog', 'A faster, but perhaps less accurate translation. It is recommended to use it together with an AI translator, because when using Google, some strings may not be translated.'))
        self.log_box.setTitle(interface.text('TranslateDialog', 'Log'))

    def showEvent(self, event):
        super().showEvent(event)
        engine = config.value('api', 'engine')
        self.cb_api.clear()
        self.cb_api.addItems(translator.engines)
        engine_index = self.cb_api.findText(engine)
        self.cb_api.setCurrentIndex(engine_index if engine_index >= 0 else 0)

        if self.__start_selection:
            self.__start_selection = False
            if not self.__translating:
                self.rb_selection.setChecked(True)
                QTimer.singleShot(0, self.translate)

    def translate_selection(self):
        """Abre a janela já traduzindo as linhas selecionadas (Ctrl+T com várias linhas)."""
        self.__start_selection = True
        self.exec()

    def closeEvent(self, event):
        self.stop_translate()  # fechar a janela não deixa a tradução rodando escondida
        super().closeEvent(event)
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def change_api(self):
        config.set_value('api', 'engine', self.cb_api.currentText())

    def translate(self):
        progress_signals.initiate.emit(interface.text('System', 'Translating...'), 0)

        if self.rb_selection.isChecked():
            items = app_state.tableview.selected_items()
        else:
            items = app_state.packages_storage.items()
            if self.rb_validated.isChecked():
                items = [i for i in items if i.flag in (FLAG_UNVALIDATED, FLAG_PROGRESS, FLAG_REPLACED)]
            elif self.rb_validated_partial.isChecked():
                items = [i for i in items if i.flag == FLAG_UNVALIDATED]
            elif self.rb_partial.isChecked():
                items = [i for i in items if i.flag in (FLAG_PROGRESS, FLAG_REPLACED)]

        if not items:
            progress_signals.finished.emit()
            return

        self.btn_translate.setText(interface.text('TranslateDialog', 'Stop translate'))

        if self.rb_fast.isChecked():
            chunk_items = split_by_char_limit(items, translator.chunk_limit(self.cb_api.currentText()))
        else:
            chunk_items = items

        self.__progress = len(chunk_items)
        self.__translating = True
        self.__error = False
        self.__log = []

        self.edt_log.clear()

        engine = self.cb_api.currentText()

        translator.reset_cancel()
        # poucas requisições em paralelo: muitas ao mesmo tempo é o que causa o erro 429
        self.__pool.setMaxThreadCount(translator.recommended_threads(engine))

        progress_signals.initiate.emit(interface.text('System', 'Translating...'), self.__progress)

        for chunk in chunk_items:
            worker = BatchTranslateWorker(chunk, engine)
            worker.setAutoDelete(True)
            worker.signals.warning.connect(self.__warning_translate_chunk)
            worker.signals.error.connect(self.__error_translate_chunk)
            worker.signals.finished.connect(self.__finished_translate_chunk)
            self.__pool.start(worker)

    def stop_translate(self):
        # Não bloqueia a janela: pede o cancelamento e cada trabalho pendente termina na hora
        # (sempre emitindo "finished"), então o contador chega a zero e a interface se libera sozinha.
        if not self.__translating:
            return
        translator.cancel()
        progress_signals.initiate.emit(interface.text('System',
                                                      'Stopping translate, waiting for the finish of the threads...'),
                                       max(self.__progress, 1))

    @Slot()
    def __finished_translate_chunk(self):
        self.__progress -= 1
        if self.__progress <= 0:
            undo.commit()
            self.__progress = 0
            self.__translating = False
            translator.reset_cancel()  # senão a tradução de uma string ficaria "cancelada"
            self.btn_translate.setText(interface.text('TranslateDialog', 'Translate'))
            color_signals.update.emit()
            progress_signals.finished.emit()

        app_state.tableview.refresh()
        progress_signals.increment.emit()

    @Slot(str)
    def __error_translate_chunk(self, text: str):
        if not self.__error:
            self.__error = True
            color = dark.TEXT_ERROR if config.is_dark_theme() else light.TEXT_ERROR
            self.__log.append(f'<span style="color: {color};">{html.escape(text)}</span>')
            self.print_log()
            self.stop_translate()

    @Slot(str)
    def __warning_translate_chunk(self, text: str):
        text = html.escape(text)
        if text not in self.__log:
            self.__log.append(text)
        self.print_log()

    def print_log(self):
        self.edt_log.setText('<br>'.join(self.__log))
        self.edt_log.verticalScrollBar().setValue(self.edt_log.verticalScrollBar().maximum())

    def translate_click(self):
        if not self.__translating:
            self.translate()
        else:
            self.stop_translate()

    def cancel_click(self):
        self.close()
