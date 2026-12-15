# -*- coding: utf-8 -*-

from PySide6.QtWidgets import QLineEdit, QProxyStyle, QStyle
from PySide6.QtGui import QIcon, QPixmap

from S4TR.Library.theme import S4Theme


class CustomProxyStyle(QProxyStyle):
    def __init__(self, parent=None):
        super().__init__()
        if parent is not None:
            self.setParent(parent)

    def standardIcon(self, standardIcon, option=None, widget=None):
        if standardIcon == QStyle.SP_LineEditClearButton:
            theme_name = 'dark' if S4Theme.P.dark else 'light'
            return QIcon(QPixmap(f':/images/{theme_name}/backspace.png'))
        return super().standardIcon(standardIcon, option, widget)


class QCleaningLineEdit(QLineEdit):

    def __init__(self, parent=None):
        super().__init__(parent)

        self._proxy_style = CustomProxyStyle(self)
        self.setStyle(self._proxy_style)
