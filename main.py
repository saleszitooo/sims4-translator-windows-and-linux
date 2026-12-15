# -*- coding: utf-8 -*-

import os
import sys
import traceback

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication, QMessageBox, QStyleFactory
from PySide6.QtGui import QFontDatabase, QIcon

from utils import paths, qt_i18n, winutil
from singletons.config import config
from singletons.expansions import expansions
from singletons.interface import interface
from singletons.signals import progress_signals, window_signals
from utils.constants import APP_NAME, APP_VERSION, PORT_VERSION, SUPPORTED_EXTENSIONS

from windows.main_window import MainWindow
from windows.splash_window import SplashWindow

from singletons.state import app_state

from storages.packages import PackagesStorage
from storages.dictionaries import DictionariesStorage

from themes.stylesheet import stylesheet

import resources.resource_rc  # noqa: F401  (registra :/images, :/fonts, :/theme.qss ...)


DESKTOP_ID = 'sims4-translator'


def apply_style(app: QApplication) -> None:
    """
    O visual foi desenhado em cima do estilo "windows" do Qt (ele existe em todas as plataformas). Se faltar, usa Fusion. Dá para forçar outro com SIMS4_TRANSLATOR_STYLE.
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


HELP = '''Sims 4 Translator {version}

Uso: sims4-translator [arquivo.package|.stbl|.xml|.json|.binary ...]

  -h, --help      mostra esta ajuda
  -V, --version   mostra a versão
  --no-splash     abre direto sem splash screen

Variáveis de ambiente:
  SIMS4_TRANSLATOR_STYLE   estilo do Qt (padrão: windows; alternativa: fusion)
  SIMS4_TRANSLATOR_HOME    pasta com prefs/ e resources/ (para instalações personalizadas)

Configuração: {config}
Dicionários:  {dicts}
'''


def cli(argv) -> bool:
    if any(a in ('-V', '--version') for a in argv):
        print(f'{APP_NAME} {APP_VERSION} (porte {PORT_VERSION})')
        return True
    if any(a in ('-h', '--help') for a in argv):
        print(HELP.format(version=PORT_VERSION, config=paths.config_file(), dicts=paths.default_dictionary_dir()))
        return True
    return False


def error_log_file() -> str:
    return os.path.join(paths.config_dir(), 'error.log')


def install_excepthook(app: QApplication) -> None:
    """
    Sem isto um erro (ex.: arquivo aberto pelo jogo no Windows) some em silêncio no .exe e a pessoa
    acha que salvou. Mostra a mensagem, grava o log e esconde a barra de progresso.
    """
    showing = []

    def hook(kind, value, tb):
        details = ''.join(traceback.format_exception(kind, value, tb))
        if sys.stderr:
            sys.stderr.write(details)
        try:
            paths.ensure_dir(paths.config_dir())
            with open(error_log_file(), 'a', encoding='utf-8') as fp:
                fp.write(details + '\n')
        except OSError:
            pass

        if QThread.currentThread() != app.thread() or showing:
            return
        showing.append(True)
        try:
            progress_signals.finished.emit()
            QMessageBox.critical(None, APP_NAME,
                                 interface.text('Messages', 'An unexpected error occurred:') + f'\n\n{value}')
        finally:
            showing.clear()

    sys.excepthook = hook


def smoke_test(app: QApplication, window: MainWindow, files: list) -> int:
    """Usado pelo build automático: abre a janela (e os arquivos), processa os eventos e sai."""
    errors = []
    sys.excepthook = lambda kind, value, tb: errors.append(''.join(traceback.format_exception(kind, value, tb)))
    window_signals.message.disconnect()  # uma caixa de mensagem ficaria esperando um clique
    window_signals.message.connect(errors.append)
    if files:
        window.load(files if len(files) > 1 else files[0])
    for _ in range(20):
        app.processEvents()
    if errors and sys.stderr:
        sys.stderr.write('\n'.join(errors))
    return 1 if errors or (files and not len(app_state.packages_storage)) else 0


def main():
    if cli(sys.argv[1:]):
        return

    winutil.set_app_id(DESKTOP_ID)
    app = QApplication(sys.argv)
    app.setApplicationName(DESKTOP_ID)
    app.setApplicationDisplayName(APP_NAME)
    app.setDesktopFileName(DESKTOP_ID)  # Wayland/GNOME/KDE: associa a janela ao .desktop (ícone na barra)
    app.setWindowIcon(window_icon())

    install_excepthook(app)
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

    # abrir arquivos passados na linha de comando:  sims4-translator mod.package
    files = [os.path.abspath(a) for a in sys.argv[1:]
             if not a.startswith('-') and a.lower().endswith(SUPPORTED_EXTENSIONS)]

    if '--smoke-test' in sys.argv:
        window.show()
        sys.exit(smoke_test(app, window, files))

    def prepare_main_window():
        if not window.isVisible():
            window.show()

    def show_main_window():
        if not window.isVisible():
            window.show()
        window.raise_()
        window.activateWindow()
        if files:
            window.load(files if len(files) > 1 else files[0])

    splash = None
    if '--no-splash' in sys.argv or os.environ.get('SIMS4_TRANSLATOR_NO_SPLASH') == '1':
        show_main_window()
    else:
        def preload():
            expansions._parse_expansion_packs()

        splash = SplashWindow(
            init_fn=preload,
            on_fade_start=prepare_main_window,
            on_completed=show_main_window,
        )
        splash.show()

    exit_status = app.exec()

    app.setStyleSheet('')

    sys.exit(exit_status)


if __name__ == '__main__':
    main()
