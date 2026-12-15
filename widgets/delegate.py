# -*- coding: utf-8 -*-

from PySide6.QtCore import QRect
from PySide6.QtWidgets import QStyledItemDelegate, QProxyStyle, QStyleOptionHeader, QStyle
from PySide6.QtGui import QColor, QIcon

from S4TR.Library.theme import S4Theme
from singletons.state import app_state
from utils.constants import *


class MainDelegatePaint(QStyledItemDelegate):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.model = app_state.packages_storage.model
        self.proxy = app_state.packages_storage.proxy

    def _row_colors(self):
        p = S4Theme.P
        colors = {
            FLAG_UNVALIDATED: (QColor(p.row_unvalidated), QColor(p.row_unvalidated_odd)),
            FLAG_PROGRESS: (QColor(p.row_progress), QColor(p.row_progress_odd)),
            FLAG_VALIDATED: (QColor(p.row_validated), QColor(p.row_validated_odd)),
            FLAG_REPLACED: (QColor(p.row_replaced), QColor(p.row_replaced_odd)),
            FLAG_TRANSLATED: (QColor(p.row_translated), QColor(p.row_translated_odd)),
        }
        diff = (QColor(p.row_different), QColor(p.row_different_odd))
        return colors, diff

    def paint(self, painter, option, index):
        try:
            row = self.proxy.mapToSource(index).row()
            column = index.column()

            if 0 <= row < len(self.model.filtered):
                item = self.model.filtered[row]
                colors, diff = self._row_colors()
                remainder = index.row() % 2
                if (column == COLUMN_MAIN_SOURCE and item.source_old or
                        column == COLUMN_MAIN_TRANSLATE and item.translate_old):
                    color = diff[remainder]
                else:
                    color = colors[item.flag][remainder]

                painter.fillRect(option.rect, color)

        except IndexError:
            pass

        super().paint(painter, option, index)


class DictionaryDelegatePaint(QStyledItemDelegate):

    def __init__(self, parent=None):
        super().__init__(parent)

    def paint(self, painter, option, index):
        p = S4Theme.P
        colors = (QColor(p.row_translated), QColor(p.row_translated_odd))
        painter.fillRect(option.rect, colors[index.row() % 2])
        super().paint(painter, option, index)


class HeaderProxy(QProxyStyle):

    def __init__(self, parent=None):
        super().__init__()
        if parent is not None:
            self.setParent(parent)

    def drawControl(self, element, option, painter, widget=None):
        if element == QStyle.CE_HeaderLabel:
            p = S4Theme.P
            theme_name = 'dark' if p.dark else 'light'
            sort_option = option.sortIndicator
            rect = option.rect

            text_width = option.fontMetrics.horizontalAdvance(option.text)
            text_height = option.fontMetrics.height()
            text_rect = QRect(
                int(rect.left() + (rect.width() - text_width) / 2),
                int(rect.top() + 1 + (rect.height() - text_height) / 2),
                int(text_width),
                int(text_height),
            )
            painter.setPen(QColor(p.muted))
            painter.drawText(text_rect, option.text)

            sort_icon = None
            if sort_option == QStyleOptionHeader.SortDown:
                sort_icon = QIcon(f':/images/{theme_name}/arrow_down.png').pixmap(10, 6)
            elif sort_option == QStyleOptionHeader.SortUp:
                sort_icon = QIcon(f':/images/{theme_name}/arrow_up.png').pixmap(10, 6)

            if sort_icon:
                sort_rect = QRect(
                    int(rect.left() + (rect.width() - sort_icon.width()) / 2),
                    rect.top(),
                    sort_icon.width(),
                    sort_icon.height(),
                )
                painter.drawPixmap(sort_rect, sort_icon)

        else:
            super().drawControl(element, option, painter, widget)
