# -*- coding: utf-8 -*-
import os
import sys

import pytest

from utils import paths, gamepath, systheme

linux_only = pytest.mark.skipif(sys.platform == 'win32', reason='comportamento específico do Linux')


@linux_only
def test_xdg_dirs(monkeypatch, tmp_path):
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path / 'c'))
    monkeypatch.setenv('XDG_DATA_HOME', str(tmp_path / 'd'))
    assert paths.config_file() == str(tmp_path / 'c' / 'sims4-translator' / 'config.xml')
    assert paths.default_dictionary_dir() == str(tmp_path / 'd' / 'sims4-translator' / 'dictionary')


@linux_only
def test_relative_xdg_is_ignored(monkeypatch, tmp_path):
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', 'relativo')  # inválido pela especificação XDG
    assert paths.config_dir() == str(tmp_path / '.config' / 'sims4-translator')


def test_portable_mode(monkeypatch, tmp_path):
    monkeypatch.setenv('SIMS4_TRANSLATOR_HOME', str(tmp_path))
    assert not paths.is_portable()
    (tmp_path / 'portable').write_text('')
    assert paths.is_portable()
    assert paths.config_file() == str(tmp_path / 'prefs' / 'config.xml')
    assert paths.default_dictionary_dir() == str(tmp_path / 'dictionary')


def test_bundled_prefs_exist():
    for name in ('languages.xml', 'dlc.ini'):
        assert os.path.exists(paths.bundled_prefs(name)), name
    assert os.path.exists(paths.bundled_prefs('interface', 'portuguese.xml'))


@linux_only
def test_resolve_ci(tmp_path):
    (tmp_path / 'Data' / 'Client').mkdir(parents=True)
    target = tmp_path / 'Data' / 'Client' / 'Strings_ENG_US.package'
    target.write_text('x')
    wrong = str(tmp_path / 'data' / 'CLIENT' / 'strings_eng_us.PACKAGE')
    assert not os.path.exists(wrong)
    assert paths.resolve_ci(wrong) == str(target)
    missing = str(tmp_path / 'nada' / 'x')
    assert paths.resolve_ci(missing) == missing


@linux_only
def test_documents_dir_from_user_dirs(monkeypatch, tmp_path):
    docs = tmp_path / 'Meus Docs'
    docs.mkdir()
    cfg = tmp_path / 'cfgx'
    cfg.mkdir()
    (cfg / 'user-dirs.dirs').write_text('XDG_DOCUMENTS_DIR="$HOME/Meus Docs"\n')
    monkeypatch.setenv('HOME', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(cfg))
    assert paths.documents_dir() == str(docs)


@linux_only
def test_find_game_in_steam_library(monkeypatch, tmp_path):
    steam = tmp_path / '.local' / 'share' / 'Steam'
    (steam / 'steamapps').mkdir(parents=True)
    other = tmp_path / 'HD2' / 'SteamLibrary'
    game = other / 'steamapps' / 'common' / 'The Sims 4'
    (game / 'Data' / 'Client').mkdir(parents=True)
    (steam / 'steamapps' / 'libraryfolders.vdf').write_text(
        '"libraryfolders"\n{\n  "1"\n  {\n    "path"\t\t"%s"\n  }\n}\n' % other)
    monkeypatch.setenv('HOME', str(tmp_path))
    assert gamepath.find_game_paths() == [str(game)]


@linux_only
def test_find_mods_in_proton_prefix(monkeypatch, tmp_path):
    steam = tmp_path / '.local' / 'share' / 'Steam'
    mods = (steam / 'steamapps' / 'compatdata' / gamepath.STEAM_APPID / 'pfx' / 'drive_c' / 'users' /
            'steamuser' / 'Documents' / 'Electronic Arts' / 'The Sims 4' / 'Mods')
    mods.mkdir(parents=True)
    monkeypatch.setenv('HOME', str(tmp_path))
    assert str(mods) in gamepath.find_mods_dirs()


@linux_only
def test_theme_from_gtk_env(monkeypatch):
    monkeypatch.setenv('GTK_THEME', 'Adwaita:dark')
    assert systheme.system_prefers_dark() is True
    monkeypatch.setenv('GTK_THEME', 'Adwaita')
    assert systheme.system_prefers_dark() is False


@linux_only
def test_theme_kde(monkeypatch, tmp_path):
    monkeypatch.delenv('GTK_THEME', raising=False)
    monkeypatch.setenv('PATH', '')  # sem gsettings
    (tmp_path / 'kdeglobals').write_text('[General]\nColorScheme=BreezeDark\n')
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    assert systheme.system_prefers_dark() is True


def test_windows_dirs(monkeypatch, tmp_path):
    monkeypatch.setattr(paths, 'IS_WINDOWS', True)
    monkeypatch.setenv('APPDATA', str(tmp_path))
    assert paths.config_file() == str(tmp_path / 'sims4-translator' / 'config.xml')
    assert paths.default_dictionary_dir() == str(tmp_path / 'sims4-translator' / 'dictionary')


def test_windows_exe_reuses_data_of_the_original_program(monkeypatch, tmp_path):
    (tmp_path / 'dictionary').mkdir()
    monkeypatch.setattr(paths, 'IS_WINDOWS', True)
    monkeypatch.setattr(sys, 'frozen', True, raising=False)
    monkeypatch.setattr(sys, 'executable', str(tmp_path / 'TheSims4Translator.exe'))
    assert paths.default_dictionary_dir() == str(tmp_path / 'dictionary')


def test_windows_game_and_mods(monkeypatch, tmp_path):
    game = tmp_path / 'Jogos' / 'The Sims 4'
    (game / 'Data' / 'Client').mkdir(parents=True)
    mods = tmp_path / 'Docs' / 'Electronic Arts' / 'Os Sims 4' / 'Mods'
    mods.mkdir(parents=True)
    monkeypatch.setattr(paths, 'IS_WINDOWS', True)
    monkeypatch.setattr(gamepath.winutil, 'game_install_dirs', lambda: [str(game)])
    monkeypatch.setattr(gamepath.winutil, 'steam_root', lambda: None)
    monkeypatch.setattr(gamepath.winutil, 'documents_dir', lambda: str(tmp_path / 'Docs'))
    for variable in ('ProgramFiles', 'ProgramFiles(x86)'):
        monkeypatch.setenv(variable, str(tmp_path / 'vazio'))
    assert gamepath.find_game_paths() == [str(game)]
    assert gamepath.find_mods_dirs() == [str(mods)]
