# -*- coding: utf-8 -*-
"""
Traduz os textos que vêm do próprio Qt (botões Sim / Não / Cancelar das caixas de mensagem, menus de
copiar/colar...), que não estão nos XML da interface (issue #18 do projeto original).
Usa os arquivos qtbase_<idioma>.qm que acompanham o PySide6.
"""

import os
from PySide6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QTranslator

_installed = []


def _search_paths():
    paths = [QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)]
    try:
        import PySide6
        paths.append(os.path.join(os.path.dirname(PySide6.__file__), 'Qt', 'translations'))
    except Exception:
        pass
    return [p for p in paths if p and os.path.isdir(p)]


def apply(language_code: str) -> bool:
    """Instala (ou troca) as traduções do Qt para o idioma da interface, ex.: 'pt_BR'. True se achou alguma."""
    app = QCoreApplication.instance()
    if app is None:
        return False

    for translator in _installed:
        app.removeTranslator(translator)
    _installed.clear()

    locale = QLocale(language_code or 'en_US')
    for directory in _search_paths():
        for name in ('qtbase', 'qt'):
            translator = QTranslator(app)
            if translator.load(locale, name, '_', directory):
                app.installTranslator(translator)
                _installed.append(translator)
        if _installed:
            break
    return bool(_installed)
