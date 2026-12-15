# -*- coding: utf-8 -*-
import os
import xml.etree.ElementTree as ET

from utils import paths

IFACE = paths.bundled_prefs('interface')


def sources(path):
    root = ET.parse(path).getroot()
    return {(c.get('name'), s.find('source').text) for c in root.findall('context') for s in c.findall('string')}


def test_portuguese_covers_every_english_string():
    en = sources(os.path.join(IFACE, 'english.xml'))
    pt = sources(os.path.join(IFACE, 'portuguese.xml'))
    assert en == pt


def test_portuguese_has_translations_and_placeholders():
    root = ET.parse(os.path.join(IFACE, 'portuguese.xml')).getroot()
    assert root.get('language') == 'pt_BR'
    untranslated = 0
    for c in root.findall('context'):
        for s in c.findall('string'):
            src, tr = s.find('source').text, s.find('translation').text
            assert tr is not None
            assert src.count('{}') == tr.count('{}'), (src, tr)  # marcadores .format() preservados
            untranslated += tr == src
    assert untranslated < 25  # só termos iguais em PT (OK, Original, Interface, ...)


def test_interface_loads_user_translations(tmp_path, monkeypatch):
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('XDG_CONFIG_HOME', str(tmp_path))
    user = tmp_path / 'sims4-translator' / 'interface'
    user.mkdir(parents=True)
    (user / 'custom.xml').write_text(
        '<ts language="xx_XX" name="Custom" version="1.3" authors="eu"><context name="EditWindow"><string>'
        '<source>Cancel</source><translation>Nope</translation></string></context></ts>', encoding='utf-8')
    import importlib
    import singletons.config as cfg
    import singletons.interface as itf
    importlib.reload(cfg)
    importlib.reload(itf)
    codes = [l.code for l in itf.interface.languages]
    assert 'xx_XX' in codes and 'pt_BR' in codes and 'en_US' in codes
    cfg.config.set_value('interface', 'language', 'pt_BR')
    itf.interface.reload()
    assert itf.interface.text('EditWindow', 'Cancel') == 'Cancelar'
    assert itf.interface.text('EditWindow', 'inexistente') == 'inexistente'


def test_every_interface_file_is_valid_and_unique():
    codes = []
    for name in os.listdir(IFACE):
        root = ET.parse(os.path.join(IFACE, name)).getroot()
        codes.append(root.get('language'))
        for c in root.findall('context'):
            for s in c.findall('string'):
                source, translation = s.find('source').text, s.find('translation').text
                if translation:
                    assert source.count('{}') == translation.count('{}'), (name, source, translation)
    assert len(codes) == len(set(codes)) == 12
