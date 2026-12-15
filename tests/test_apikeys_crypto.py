# -*- coding: utf-8 -*-
import importlib
import os
import subprocess
import sys

import pytest

from utils import apikeys_crypto, paths

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fresh_config():
    import singletons.config as cfg
    importlib.reload(cfg)
    return cfg


def test_encrypt_decrypt_round_trip():
    data = {'claude_key': 'abc:fx', 'engine': 'Claude'}
    blob = apikeys_crypto.encrypt_dict(data)
    assert apikeys_crypto.decrypt_dict(blob) == data


def test_decrypt_rejects_garbage():
    with pytest.raises(apikeys_crypto.ApiKeysDecryptError):
        apikeys_crypto.decrypt_dict(b'not a ts4crypt file')


def test_decrypt_rejects_truncated_file():
    blob = apikeys_crypto.encrypt_dict({'claude_key': 'x'})
    with pytest.raises(apikeys_crypto.ApiKeysDecryptError):
        apikeys_crypto.decrypt_dict(blob[:-5])


def test_config_save_keeps_api_keys_out_of_xml_and_round_trips(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    cfg = fresh_config()
    cfg.config.set_value('api', 'gemini_key', 'abc:fx')
    cfg.config.set_value('api', 'claude_key', 'sk-ant-xxx')
    cfg.config.save()

    assert os.path.exists(paths.apikeys_file())
    with open(paths.config_file(), 'r', encoding='utf-8') as fp:
        xml_content = fp.read()
    assert 'abc:fx' not in xml_content
    assert 'sk-ant-xxx' not in xml_content
    assert '<api>' not in xml_content

    reloaded = fresh_config()
    assert reloaded.config.value('api', 'gemini_key') == 'abc:fx'
    assert reloaded.config.value('api', 'claude_key') == 'sk-ant-xxx'


def test_legacy_plaintext_api_keys_are_migrated_and_stripped(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    os.makedirs(os.path.dirname(paths.config_file()), exist_ok=True)
    with open(paths.config_file(), 'w', encoding='utf-8') as fp:
        fp.write('<?xml version="1.0" encoding="utf-8"?>\n'
                 '<config><api><gemini_key>legado:fx</gemini_key></api></config>')

    cfg = fresh_config()
    assert cfg.config.value('api', 'gemini_key') == 'legado:fx'
    assert os.path.exists(paths.apikeys_file())
    with open(paths.config_file(), 'r', encoding='utf-8') as fp:
        assert 'legado:fx' not in fp.read()


def test_ts4transcrypt_cli_reveals_keys(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    cfg = fresh_config()
    cfg.config.set_value('api', 'gemini_key', 'abc:fx')
    cfg.config.save()

    env = dict(os.environ)
    out = subprocess.run(
        [sys.executable, os.path.join(ROOT, 'tools', 'ts4transcrypt.py'), '--' + os.path.basename(paths.apikeys_file())],
        cwd=str(tmp_path), env=env, capture_output=True, text=True, check=True,
    )
    assert 'abc:fx' in out.stdout


def test_ts4transcrypt_cli_reports_wrong_file(tmp_path):
    bogus = tmp_path / 'nao_existe.TS4CRYPT'
    result = subprocess.run(
        [sys.executable, os.path.join(ROOT, 'tools', 'ts4transcrypt.py'), str(bogus)],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert 'não consegui abrir' in result.stdout.lower()
