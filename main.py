# -*- coding: utf-8 -*-

import os
import sys

from PySide6.QtWidgets import QApplication, QStyleFactory
from PySide6.QtGui import QFontDatabase, QIcon

from utils import paths, qt_i18n
from singletons.config import config
from utils.constants import APP_VERSION, PORT_VERSION

from windows.main_window import MainWindow

from singletons.state import app_state

from storages.packages import PackagesStorage
from storages.dictionaries import DictionariesStorage

from themes.stylesheet import stylesheet

import resources.resource_rc  # noqa: F401  (registra :/images, :/fonts, :/theme.qss ...)


APP_NAME = 'The Sims 4 Translator'
DESKTOP_ID = 'sims4-translator'


def apply_style(app: QApplication) -> None:
    """
    O visual foi desenhado em cima do estilo "windows" do Qt (ele existe em todas as plataformas,
    inclusive Linux). Se faltar, usa Fusion. Dá para forçar outro com SIMS4_TRANSLATOR_STYLE.
    """
    wanted = os.environ.get('SIMS4_TRANSLATOR_STYLE', 'windows')
    keys = {k.lower(): k for k in QStyleFactory.keys()}
    for name in (wanted, 'windows', 'fusion'):
        if name.lower() in keys:
            app.setStyle(keys[name.lower()])
            return


def window_icon() -> QIcon:
    png = os.path.join(paths.app_dir(), 'resources', 'images', 'logo.png')
    if os.path.exists(png):
        return QIcon(png)
    return QIcon(':/logo.ico')


HELP = '''The Sims 4 Translator (porte para Linux) {version}

Uso: sims4-translator [arquivo.package|.stbl|.xml ...]

  -h, --help      mostra esta ajuda
  -V, --version   mostra a versão

Variáveis de ambiente:
  SIMS4_TRANSLATOR_STYLE   estilo do Qt (padrão: windows; alternativa: fusion)
  SIMS4_TRANSLATOR_HOME    pasta com prefs/ e resources/ (para instalações personalizadas)

Configuração: {config}
Dicionários:  {dicts}
'''


def cli(argv) -> bool:
    if any(a in ('-V', '--version') for a in argv):
        print(f'{APP_NAME} {APP_VERSION} (porte Linux {PORT_VERSION})')
        return True
    if any(a in ('-h', '--help') for a in argv):
        print(HELP.format(version=PORT_VERSION, config=paths.config_file(), dicts=paths.default_dictionary_dir()))
        return True
    return False


def main():
    if cli(sys.argv[1:]):
        return

    app = QApplication(sys.argv)
    app.setApplicationName(DESKTOP_ID)
    app.setApplicationDisplayName(APP_NAME)
    app.setDesktopFileName(DESKTOP_ID)  # Wayland/GNOME/KDE: associa a janela ao .desktop (ícone na barra)
    app.setWindowIcon(window_icon())

    apply_style(app)
    qt_i18n.apply(config.value('interface', 'language'))

    packages_storage = PackagesStorage()
    dictionaries_storage = DictionariesStorage()

    app_state.set_packages_storage(packages_storage)
    app_state.set_dictionaries_storage(dictionaries_storage)

    QFontDatabase.addApplicationFont(':/fonts/roboto.ttf')
    QFontDatabase.addApplicationFont(':/fonts/jetbrainsmono.ttf')
    QFontDatabase.addApplicationFont(':/fonts/jetbrainsmono-semibold.ttf')

    app.setStyleSheet(stylesheet())

    window = MainWindow()
    window.show()

    # abrir arquivos passados na linha de comando:  sims4-translator mod.package
    files = [os.path.abspath(a) for a in sys.argv[1:]
             if not a.startswith('-') and a.lower().endswith(('.package', '.stbl', '.xml'))]
    if files:
        window.load(files if len(files) > 1 else files[0])

    exit_status = app.exec()

    app.setStyleSheet('')

    sys.exit(exit_status)


if __name__ == '__main__':
    main()
