# -*- coding: utf-8 -*-
"""Testes da S4TR.Library (Horizon SaaS preto/branco), SplashScreen, TS4-Transcrypt e Updater."""
import importlib
import json
import os
import subprocess
import sys

import pytest

from utils import apikeys_crypto, paths, updater


def fresh_config():
    import singletons.config as cfg
    importlib.reload(cfg)
    return cfg


# ---------------------------------------------------------------- Updater
def test_updater_version_parsing_and_ordering():
    v = updater.parse_version
    assert v('1.4') < v('1.4-port.1') < v('1.4-port.2') < v('v1.4-port.10') < v('1.4.1') < v('v1.5.0')
    assert v('invalid') is None


def test_updater_selects_platform_assets():
    rel = updater.ReleaseInfo(
        tag_name='v1.4-port.9',
        title='Release 1.4-port.9',
        body='Notes',
        html_url='https://example.com',
        prerelease=False,
        parsed_version=updater.parse_version('v1.4-port.9'),
        assets=[
            updater.ReleaseAsset('TheSims4Translator-windows-x64.zip', 'https://ex/win.zip', 100),
            updater.ReleaseAsset('The_Sims_4_Translator-x86_64.AppImage', 'https://ex/app.AppImage', 200),
            updater.ReleaseAsset('ts4transcrypt-linux-x86_64.tar.gz', 'https://ex/tr.tar.gz', 50),
        ],
    )
    assert updater.select_platform_asset(rel, platform_name='linux', appimage='/tmp/x.AppImage').name.endswith('.AppImage')
    assert updater.select_platform_asset(rel, platform_name='win32', appimage='').name == 'TheSims4Translator-windows-x64.zip'

    rel_linux_zip = updater.ReleaseInfo(
        tag_name='v1.4-port.9',
        title='Release 1.4-port.9',
        body='Notes',
        html_url='https://example.com',
        prerelease=False,
        parsed_version=updater.parse_version('v1.4-port.9'),
        assets=[
            updater.ReleaseAsset('The_Sims_4_Translator-x86_64.AppImage', 'https://ex/app.AppImage', 200),
            updater.ReleaseAsset('TheSims4Translator-linux-x64.zip', 'https://ex/linux.zip', 150),
        ],
    )
    assert updater.select_platform_asset(
        rel_linux_zip, platform_name='linux', appimage='', prefer_linux_zip=True
    ).name == 'TheSims4Translator-linux-x64.zip'


def test_build_scripts_metadata_and_posix_zip(tmp_path):
    import stat
    import zipfile
    from tools import build_appimage, build_common, build_zips

    upd = build_appimage.update_information_string('user/repo')
    assert upd == 'gh-releases-zsync|user|repo|latest|The_Sims_4_Translator-*x86_64.AppImage.zsync'

    args_all = build_zips.parse_args([])
    assert not args_all.linux and not args_all.windows
    assert build_zips.parse_args(['--linux']).linux is True
    assert build_zips.parse_args(['--windows']).windows is True

    src = tmp_path / 'pkg'
    src.mkdir()
    exe = src / 'TheSims4Translator'
    exe.write_bytes(b'#!/bin/sh\necho ok\n')
    os.chmod(exe, 0o755)
    out_zip = str(tmp_path / 'out.zip')
    build_common.make_posix_zip(str(src), out_zip, base_name='TheSims4Translator')
    with zipfile.ZipFile(out_zip, 'r') as zf:
        info = zf.getinfo('TheSims4Translator/TheSims4Translator')
        mode = stat.S_IMODE(info.external_attr >> 16)
        assert mode == 0o755


def test_updater_check_handles_latest_and_draft_fallback(monkeypatch):
    class FakeResp:
        def __init__(self, status, data):
            self.status_code = status
            self._data = data

        def json(self):
            return self._data

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f'HTTP {self.status_code}')

    def fake_get(url, headers=None, timeout=20):
        if url.endswith('/releases/latest'):
            return FakeResp(404, {})
        return FakeResp(200, [
            {'tag_name': 'v9.9.9', 'draft': True, 'assets': []},
            {
                'tag_name': 'v9.0.0',
                'name': 'v9.0.0',
                'body': 'Horizon update',
                'html_url': 'https://github.com/test/repo/releases/tag/v9.0.0',
                'prerelease': False,
                'draft': False,
                'assets': [
                    {'name': 'The_Sims_4_Translator-x86_64.AppImage', 'browser_download_url': 'https://dl/a', 'size': 123},
                ],
            },
        ])

    monkeypatch.setattr(updater.requests, 'get', fake_get)
    res = updater.check_for_updates(repo='test/repo')
    assert res.has_release and res.is_update_available
    assert res.release.tag_name == 'v9.0.0'
    assert res.release.assets[0].size == 123


# ---------------------------------------------------------------- TS4-Transcrypt melhorias
def test_ts4transcrypt_auto_discovers_default_and_supports_json_masked(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    cfg = fresh_config()
    cfg.config.set_value('api', 'gemini_key', 'AIzaSyTestSecret123456')
    cfg.config.set_value('api', 'engine', 'Gemini')
    cfg.config.save()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = subprocess.run(
        [sys.executable, os.path.join(root, 'tools', 'ts4transcrypt.py'), '--json', '--masked'],
        cwd=str(tmp_path), capture_output=True, text=True, check=True,
    )
    payload = json.loads(out.stdout)
    assert payload['keys']['engine'] == 'Gemini'
    assert payload['keys']['gemini_key'].startswith('AIza')
    assert 'TestSecret' not in payload['keys']['gemini_key']


def test_config_exposes_broken_api_store_and_allows_reset(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    os.makedirs(os.path.dirname(paths.apikeys_file()), exist_ok=True)
    with open(paths.apikeys_file(), 'wb') as fp:
        fp.write(b'corrupted-ts4crypt-data')

    cfg = fresh_config()
    assert cfg.config.api_store_broken is True
    assert cfg.config.api_store_error

    cfg.config.reset_api_store()
    assert cfg.config.api_store_broken is False
    cfg.config.set_value('api', 'claude_key', 'sk-ant-new')
    cfg.config.save()
    assert fresh_config().config.value('api', 'claude_key') == 'sk-ant-new'


# ---------------------------------------------------------------- GUI Horizon SaaS & Splash
def test_horizon_library_splash_and_dialogs(tmp_path):
    pytest.importorskip('PySide6.QtWidgets')
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

    from PySide6.QtWidgets import QApplication
    from S4TR.Library import Palette, S4Theme
    from singletons.state import app_state
    from storages.dictionaries import DictionariesStorage
    from storages.packages import PackagesStorage
    from tools.make_sample import make_sample
    from windows.main_window import MainWindow
    from windows.splash_window import SplashWindow, cubic_bezier
    from windows.transcrypt_dialog import TranscryptDialog
    from windows.updater_dialog import UpdaterDialog
    from windows.about_dialog import AboutDialog
    import resources.resource_rc  # noqa: F401

    app = QApplication.instance() or QApplication([])

    assert Palette.create('light').dark is False
    assert Palette.create('dark').dark is True
    assert Palette.create('light').layout == 'horizon'

    assert cubic_bezier(0.0) == 0.0
    assert cubic_bezier(1.0) == 1.0
    assert 0.5 < cubic_bezier(0.5) < 1.0

    splash = SplashWindow()
    for t in (0.0, 0.25, 0.55, 0.95, 1.80, 2.80):
        splash.set_preview_time(t, 2.50)
        splash.grab()
    splash.close()

    app_state.set_packages_storage(PackagesStorage())
    app_state.set_dictionaries_storage(DictionariesStorage())
    S4Theme.apply('light', app)

    win = MainWindow()
    sample = str(tmp_path / 'sample.package')
    make_sample(sample)
    win.load(sample)
    win.show()
    app.processEvents()

    assert win.shell.kpi_total.lbl_value.text() == '2'
    assert win.shell.kpi_unvalidated.lbl_value.text() == '2'

    # Troca ao vivo entre tema branco e preto
    win.toggle_theme()
    assert S4Theme.is_dark is True
    win.toggle_theme()
    assert S4Theme.is_dark is False

    # Diálogos novos abrem e renderizam sem erro
    tr_dlg = TranscryptDialog(win)
    tr_dlg.show()
    app.processEvents()
    tr_dlg.grab()
    tr_dlg.close()

    ab_dlg = AboutDialog(win)
    ab_dlg.show()
    app.processEvents()
    ab_dlg.grab()
    ab_dlg.close()

    upd_dlg = UpdaterDialog(win, initial_result=updater.UpdateCheckResult(True, False, None))
    upd_dlg.show()
    app.processEvents()
    upd_dlg.grab()
    upd_dlg.close()

    app_state.packages_storage.close(everything=True)
    win.close()
