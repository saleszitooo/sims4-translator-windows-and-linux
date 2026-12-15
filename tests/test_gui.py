# -*- coding: utf-8 -*-
"""Fluxos da janela com o Qt de verdade (pulados se o PySide6 não estiver instalado)."""
import os

import pytest

pytest.importorskip('PySide6.QtWidgets')
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from packer.dbpf import DbpfPackage  # noqa: E402
from packer.resource import ResourceID  # noqa: E402
from packer.stbl import Stbl  # noqa: E402
from singletons.config import config  # noqa: E402
from singletons.state import app_state  # noqa: E402
from singletons import translator as tr  # noqa: E402
from tools.make_sample import make_sample  # noqa: E402
from utils.constants import *  # noqa: E402


@pytest.fixture(scope='module')
def window():
    app = QApplication.instance() or QApplication([])
    from storages.packages import PackagesStorage
    from storages.dictionaries import DictionariesStorage
    from windows.main_window import MainWindow
    import resources.resource_rc  # noqa: F401

    app_state.set_packages_storage(PackagesStorage())
    app_state.set_dictionaries_storage(DictionariesStorage())
    config.set_value('translation', 'source', 'ENG_US')
    config.set_value('translation', 'destination', 'POR_BR')
    config.set_value('interface', 'theme', 'light')

    window = MainWindow()
    window.show()
    yield window
    app.processEvents()


def wait_until(condition, seconds=10):
    import time
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        QApplication.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return False


def test_open_batch_translate_and_finalize(window, tmp_path, monkeypatch):
    path = str(tmp_path / 'mod.package')
    make_sample(path)
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.No)
    window.load(path)
    items = app_state.packages_storage.items()
    assert len(items) == 2

    monkeypatch.setattr(tr, 'MIN_INTERVAL', {})
    monkeypatch.setattr(tr.translator, 'translate',
                        lambda engine, text, patient=False: tr.Response(200, 'PT ' + text))
    dialog = window.translate_dialog
    dialog.rb_all.setChecked(True)
    dialog.rb_slow.setChecked(True)
    dialog.translate()
    assert wait_until(lambda: all(i.flag == FLAG_VALIDATED for i in items))
    assert items[0].translate == 'PT Hello {0.SimFirstName}!'

    config.set_value('save', 'backup', True)
    app_state.packages_storage.current_package.finalize()
    assert os.path.exists(path + '.backup')
    with DbpfPackage.read(path) as package:
        tables = {rid.language: Stbl(rid, package[rid].content).strings for rid in package.search_stbl()}
    assert tables['POR_BR'][1] == 'PT Hello {0.SimFirstName}!'
    assert tables['ENG_US'][1] == 'Hello {0.SimFirstName}!'


def test_replace_and_change_group(window, tmp_path, monkeypatch):
    path = str(tmp_path / 'outro.package')
    make_sample(path)
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.No)
    window.load(path)

    dialog = window.replace_dialog
    dialog.rb_all_strings.setChecked(True)
    dialog.cb_search.setEditText('{0.')
    dialog.cb_replace.setEditText('{1.')
    dialog.replace_click()
    item = app_state.packages_storage.items()[0]
    assert item.translate == 'Hello {1.SimFirstName}!'
    window.undo_restore()
    assert item.translate == 'Hello {0.SimFirstName}!'

    window.group_lowbit()
    assert item.group == 0
    window.group_original()
    assert item.group == 0x80000000
    app_state.packages_storage.close(everything=True)


def test_selected_package_does_not_touch_the_others(window, tmp_path, monkeypatch):
    old, new = str(tmp_path / 'mod_antigo.package'), str(tmp_path / 'mod_novo.package')
    make_sample(old)
    make_sample(new)  # mesma instância nos dois
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.No)
    window.load([old, new])
    storage = app_state.packages_storage

    window.toolbar.cb_files.setCurrentIndex(1)
    window.change_file()
    window.validate_2_all()

    selected = app_state.current_package
    assert selected
    assert {i.flag for i in storage.model.items if i.package == selected} == {FLAG_VALIDATED}
    assert FLAG_VALIDATED not in {i.flag for i in storage.model.items if i.package != selected}
    storage.close(everything=True)


def test_finalize_does_not_leak_another_open_package(window, tmp_path, monkeypatch):
    """Finalizar o pacote selecionado nao pode gravar strings de outro pacote aberto
    ao mesmo tempo, mesmo quando as duas tem a mesma instancia (versao antiga + nova do mod)."""
    old, new = str(tmp_path / 'mod_antigo.package'), str(tmp_path / 'mod_novo.package')
    make_sample(old)
    make_sample(new)
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.No)
    window.load([old, new])
    storage = app_state.packages_storage

    window.toolbar.cb_files.setCurrentIndex(1)
    window.change_file()
    antigo_key = app_state.current_package
    for item in storage.items():
        item.translate = 'ANTIGO ' + item.source

    window.toolbar.cb_files.setCurrentIndex(2)
    window.change_file()
    assert app_state.current_package != antigo_key
    for item in storage.items():
        item.translate = 'NOVO ' + item.source

    window.toolbar.cb_files.setCurrentIndex(1)
    window.change_file()
    assert app_state.current_package == antigo_key

    out = tmp_path / 'finalizado.package'
    monkeypatch.setattr('windows.main_window.save_package', lambda n='': str(out))
    window.finalize_as()
    assert out.exists()

    rid = ResourceID(group=0x80000000, instance=0x1234, type=0x220557DA).convert_instance()
    with DbpfPackage.read(str(out)) as dbfile:
        texts = Stbl(rid, dbfile[rid].content).strings.values()
    assert any(t.startswith('ANTIGO') for t in texts), texts
    assert not any(t.startswith('NOVO') for t in texts), texts

    storage.close(everything=True)
