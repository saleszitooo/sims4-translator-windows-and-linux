# -*- coding: utf-8 -*-
import importlib
import os

from utils import paths


def fresh_config():
    import singletons.config as cfg
    importlib.reload(cfg)
    return cfg


def test_defaults_follow_system_language():
    cfg = fresh_config()
    assert cfg.default_interface_language() == 'pt_BR'
    assert cfg.config.value('interface', 'language') == 'pt_BR'
    assert cfg.config.value('translation', 'destination') == 'POR_BR'


def test_save_and_reload(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    cfg = fresh_config()
    cfg.config.set_value('dictionaries', 'gamepath', '/jogos/The Sims 4')
    cfg.config.set_value('save', 'backup', False)
    cfg.config.save()
    assert os.path.exists(paths.config_file())
    assert not os.path.exists(paths.config_file() + '.tmp')

    again = fresh_config()
    assert again.config.value('dictionaries', 'gamepath') == '/jogos/The Sims 4'
    assert again.config.value('save', 'backup') is False


def test_instances_do_not_share_defaults(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    cfg = fresh_config()
    a = cfg.ConfigManager()
    b = cfg.ConfigManager()
    a.set_value('view', 'id', False)
    assert b.value('view', 'id') is True
    assert cfg.ConfigManager.DEFAULTS['view']['id'] is True


def test_corrupt_config_is_recovered(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    d = tmp_path / 'sims4-translator'
    d.mkdir()
    (d / 'config.xml').write_text('<config><oops')
    cfg = fresh_config()
    assert cfg.config.value('translation', 'source') == 'ENG_US'


def test_windows_apis_stay_isolated():
    """winreg/windll só em utils/winutil.py, que não faz nada fora do Windows."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for folder, _, files in os.walk(root):
        if any(x in folder for x in ('tests', '.git', '__pycache__', 'venv', 'build', 'dist')):
            continue
        for name in files:
            if name.endswith('.py') and name not in ('resource_rc.py', 'winutil.py'):
                with open(os.path.join(folder, name), encoding='utf-8') as fp:
                    text = fp.read()
                assert 'windll' not in text and 'winreg' not in text and 'pyperclip' not in text, name


def test_text_settings_are_never_turned_into_numbers(tmp_path, monkeypatch):
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    monkeypatch.setenv('APPDATA', str(tmp_path))
    cfg = fresh_config()
    cfg.config.set_value('api', 'claude_key', '123456')
    cfg.config.save()
    assert fresh_config().config.value('api', 'claude_key') == '123456'
