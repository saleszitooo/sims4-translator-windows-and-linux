# -*- coding: utf-8 -*-

import os
import locale
import xml.etree.ElementTree as ElementTree
from xml.dom import minidom
from typing import Union

from utils.constants import *
from utils import paths
from utils.systheme import system_prefers_dark


def is_dark_theme() -> bool:
    """Tema escuro? Usa o Qt (>= 6.5) quando já existe um QApplication; senão, o ambiente."""
    try:
        from PySide6.QtGui import QGuiApplication
        from PySide6.QtCore import Qt
        if QGuiApplication.instance() is not None:
            scheme = QGuiApplication.styleHints().colorScheme()
            if scheme == Qt.ColorScheme.Dark:
                return True
            if scheme == Qt.ColorScheme.Light:
                return False
    except Exception:
        pass
    return system_prefers_dark()


def default_interface_language() -> str:
    """pt_BR se o sistema estiver em português do Brasil, senão en_US."""
    lang = (os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or '')
    if not lang:
        try:
            lang = locale.getlocale()[0] or ''
        except ValueError:
            lang = ''
    lang = lang.lower()
    if lang.startswith('pt_br') or lang.startswith('pt-br') or lang.startswith('pt'):
        return 'pt_BR'
    return 'en_US'


class ConfigManager:

    DEFAULTS = {
        'interface': {
            'language': default_interface_language(),
            'theme': ''
        },
        'dictionaries': {
            'gamepath': '',
            'dictpath': '',
            'strong': True
        },
        'save': {
            'backup': True,
            'experemental': False
        },
        'group': {
            'original': True,
            'highbit': False,
            'lowbit': False
        },
        'template': {
            'conflict': '1_{name}_{lang_d}',
            'non_conflict': 'z_{name}_{lang_d}'
        },
        'translation': {
            'source': 'ENG_US',
            'destination': 'POR_BR' if default_interface_language() == 'pt_BR' else 'RUS_RU'
        },
        'api': {
            'engine': '',
            'deepl_key': '',
            'gemini_key': '',
            'gemini_model': '',
            'openai_key': '',
            'openai_url': '',
            'openai_model': '',
            'claude_key': '',
            'claude_model': ''
        },
        'view': {
            'id': True,
            'instance': False,
            'group': False,
            'source': True,
            'comment': False,
            'colorbar': True,
            'numeration': NUMERATION_STANDART
        },
        'temporary': {
            'directory': paths.documents_dir()
        }
    }

    def __init__(self) -> None:
        self.__config_file = paths.config_file()
        self.__config = {k: dict(v) for k, v in self.DEFAULTS.items()}
        self.__load()

    def __load(self) -> None:
        try:
            self.__update_defaults_from_file()
        except (ElementTree.ParseError, FileNotFoundError):
            try:
                self.save()
            except OSError:
                pass

    def save(self) -> None:
        root = ElementTree.Element('config')
        for section, options in self.__config.items():
            section_element = ElementTree.SubElement(root, section)
            for option, value in options.items():
                option_element = ElementTree.SubElement(section_element, option)
                option_element.text = self.__convert_to_str(value)

        rough = ElementTree.tostring(root, encoding='utf-8').decode('utf-8')
        reparsed = minidom.parseString(rough)
        prettyxml = reparsed.toprettyxml(indent='  ', encoding='utf-8')

        os.makedirs(os.path.dirname(self.__config_file), exist_ok=True)
        tmp = self.__config_file + '.tmp'
        with open(tmp, 'wb') as fp:
            fp.write(prettyxml)
        os.replace(tmp, self.__config_file)

    def value(self, section: str, option: str) -> Union[str, int, bool, None]:
        return self.__config.get(section, {}).get(option)

    def set_value(self, section: str, option: str, value: Union[str, int, bool]) -> None:
        if section not in self.__config:
            self.__config[section] = {}
        self.__config[section][option] = value

    def __update_defaults_from_file(self) -> None:
        tree = ElementTree.parse(self.__config_file)
        root = tree.getroot()
        for section in root:
            section_name = section.tag
            for option in section:
                option_name = option.tag
                option_value = self.__convert_value(option.text)
                if section_name not in self.__config:
                    self.__config[section_name] = {}
                self.__config[section_name][option_name] = option_value

    @staticmethod
    def __convert_value(value: str) -> Union[str, int, bool, None]:
        if value is None:
            return ''
        if value.lower() in ['true', 'false']:
            return value.lower() == 'true'
        try:
            return int(value)
        except ValueError:
            return value
    
    @staticmethod
    def __convert_to_str(value: Union[str, int, bool]) -> str:
        if isinstance(value, bool):
            return 'true' if value else 'false'
        return str(value)

    @property
    def theme_name(self):
        name = self.value('interface', 'theme')
        if name:
            return name
        name = 'dark' if is_dark_theme() else 'light'
        self.set_value('interface', 'theme', name)
        return name

    def is_dark_theme(self):
        return self.theme_name == 'dark'


config = ConfigManager()
