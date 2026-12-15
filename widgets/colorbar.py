# -*- coding: utf-8 -*-

from PySide6.QtCore import QObject, QRectF, QRunnable, QThreadPool, Qt, Signal, Slot
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QFrame, QHBoxLayout

from S4TR.Library.theme import S4Theme
from singletons.signals import color_signals
from singletons.state import app_state
from utils.constants import *


class UpdateSignals(QObject):
    finished = Signal(int, int, int, int)


class UpdateWorker(QRunnable):

    def __init__(self, items):
        super().__init__()
        self.items = items
        self.signals = UpdateSignals()

    def run(self):
        translated_count = 0
        validated_count = 0
        progress_count = 0
        unvalidated_count = 0

        for item in self.items:
            try:
                flag = item.flag
            except IndexError:  # pacote fechado enquanto a barra era calculada
                continue
            if flag == FLAG_TRANSLATED:
                translated_count += 1
            elif flag == FLAG_VALIDATED:
                validated_count += 1
            elif flag in (FLAG_PROGRESS, FLAG_REPLACED):
                progress_count += 1
            elif flag == FLAG_UNVALIDATED:
                unvalidated_count += 1

        self.signals.finished.emit(translated_count, validated_count, progress_count, unvalidated_count)


class TranslatedWidget(QFrame):
    pass


class ValidatedWidget(QFrame):
    pass


class ProgressWidget(QFrame):
    pass


class UnvalidatedWidget(QFrame):
    pass


class QColorBar(QFrame):
    stats_changed = Signal(int, int, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setFixedHeight(10)

        self._counts = (0, 0, 0, 0)

        # Mantidos por compatibilidade com referências existentes
        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)
        self.translated = TranslatedWidget(self)
        self.validated = ValidatedWidget(self)
        self.progress = ProgressWidget(self)
        self.unvalidated = UnvalidatedWidget(self)
        for w in (self.translated, self.validated, self.progress, self.unvalidated):
            w.setVisible(False)
            self.layout.addWidget(w)

        color_signals.update.connect(self.__update)
        self.__pool = QThreadPool()

    @Slot()
    def __update(self):
        worker = UpdateWorker(app_state.packages_storage.items())
        worker.setAutoDelete(True)
        worker.signals.finished.connect(self.__finished)
        self.__pool.start(worker)

    def resfesh(self):
        self.__update()

    @Slot(int, int, int, int)
    def __finished(self, translated_count, validated_count, progress_count, unvalidated_count):
        self.update_colors(translated_count, validated_count, progress_count, unvalidated_count)
        self.stats_changed.emit(translated_count, validated_count, progress_count, unvalidated_count)

    def update_colors(self, translated_count, validated_count, progress_count, unvalidated_count):
        self._counts = (translated_count, validated_count, progress_count, unvalidated_count)
        self.update()

    def paintEvent(self, event):
        p = S4Theme.P
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        if rect.width() <= 1 or rect.height() <= 1:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        radius = rect.height() / 2.0
        clip = QPainterPath()
        clip.addRoundedRect(rect, radius, radius)
        painter.save()
        painter.setClipPath(clip)
        painter.fillRect(rect, QColor(p.input_bg))

        total = sum(self._counts)
        if total > 0:
            segments = (
                (self._counts[0], QColor(p.bar_translated)),
                (self._counts[1], QColor(p.bar_validated)),
                (self._counts[2], QColor(p.bar_progress)),
                (self._counts[3], QColor(p.bar_unvalidated)),
            )
            x = rect.left()
            remaining_w = rect.width()
            non_zero = [(c, col) for c, col in segments if c > 0]
            for idx, (count, color) in enumerate(non_zero):
                if idx == len(non_zero) - 1:
                    seg_w = remaining_w
                else:
                    seg_w = rect.width() * (count / total)
                    remaining_w -= seg_w
                painter.fillRect(QRectF(x, rect.top(), seg_w, rect.height()), color)
                x += seg_w

        painter.restore()
        painter.setPen(QPen(QColor(p.border_dark if not p.dark else p.border), 1.0))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(rect, radius, radius)
        painter.end()
