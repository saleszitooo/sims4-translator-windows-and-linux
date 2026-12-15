# -*- coding: utf-8 -*-

import os
import locale
import xml.etree.ElementTree as ElementTree
from xml.dom import minidom
from typing import Union

from utils.constants import *
from utils import apikeys_crypto, paths, winutil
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


INTERFACE_BY_PREFIX = {
    'pt': 'pt_BR', 'es': 'es_ES', 'fr': 'fr_FR', 'de': 'de_DE', 'it': 'it_IT', 'pl': 'pl_PL',
    'ru': 'ru_RU', 'uk': 'uk_UA', 'da': 'da_DK', 'id': 'id_ID', 'zh': 'zh_TW',
}


def default_interface_language() -> str:
    """Idioma da interface que combina com o idioma do sistema (senão en_US)."""
    lang = (os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or '')
    if not lang and paths.IS_WINDOWS:
        lang = winutil.ui_language() or ''
    if not lang:
        try:
            lang = locale.getlocale()[0] or ''
        except ValueError:
            lang = ''
    return INTERFACE_BY_PREFIX.get(lang[:2].lower(), 'en_US') if lang[2:3] in ('', '_', '-', '.') else 'en_US'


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
            'gemini_key': '',
            'gemini_model': '',
            'openai_key': '',
            'openai_url': '',
            'openai_model': '',
            'claude_key': '',
            'claude_model': ''
        },
        'updates': {
            'auto_check': True,
            'repo': GITHUB_REPO,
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

    API_SECTION = 'api'

    def __init__(self) -> None:
        self.__config_file = paths.config_file()
        self.__apikeys_file = paths.apikeys_file()
        self.__config = {k: dict(v) for k, v in self.DEFAULTS.items()}
        self.__api_store_broken = False
        self.__api_store_error = ''
        self.__load()

    @property
    def api_store_broken(self) -> bool:
        return self.__api_store_broken

    @property
    def api_store_error(self) -> str:
        return self.__api_store_error

    def reset_api_store(self) -> None:
        """Desbloqueia a gravação do arquivo .TS4CRYPT após confirmação explícita do usuário."""
        self.__api_store_broken = False
        self.__api_store_error = ''
        self.__save_apikeys()

    def reload_apikeys(self) -> None:
        self.__api_store_broken = False
        self.__api_store_error = ''
        self.__load_apikeys()

    def __load(self) -> None:
        need_xml = False
        try:
            self.__update_defaults_from_file()
        except (ElementTree.ParseError, FileNotFoundError):
            need_xml = True
        self.__load_apikeys()
        if need_xml:
            try:
                self._save_xml()
            except OSError:
                pass

    def __load_apikeys(self) -> None:
        """As chaves de API nunca ficam em texto puro no config.xml: vivem só no .TS4CRYPT."""
        legacy_values = dict(self.__config.get(self.API_SECTION, {}))
        try:
            with open(self.__apikeys_file, 'rb') as fp:
                blob = fp.read()
        except OSError:
            blob = None

        if blob is not None:
            try:
                decrypted = apikeys_crypto.decrypt_dict(blob)
            except apikeys_crypto.ApiKeysDecryptError as exc:
                # não mexe no arquivo nem apaga nada: só não carrega as chaves nessa sessão
                self.__api_store_broken = True
                self.__api_store_error = str(exc)
                return
            self.__config[self.API_SECTION] = {**self.DEFAULTS[self.API_SECTION], **decrypted}
        elif any(legacy_values.values()):
            # instalação antiga com chaves em texto puro no config.xml: migra pro arquivo criptografado
            try:
                self.__save_apikeys()
            except OSError:
                return
        else:
            return
        self.__strip_api_from_xml()

    def __save_apikeys(self) -> None:
        os.makedirs(os.path.dirname(self.__apikeys_file), exist_ok=True)
        blob = apikeys_crypto.encrypt_dict(self.__config.get(self.API_SECTION, {}))
        tmp = self.__apikeys_file + '.tmp'
        with open(tmp, 'wb') as fp:
            fp.write(blob)
        os.replace(tmp, self.__apikeys_file)

    def __strip_api_from_xml(self) -> None:
        """Remove uma seção <api> em texto puro que tenha sobrado no config.xml (migração)."""
        try:
            tree = ElementTree.parse(self.__config_file)
        except (ElementTree.ParseError, FileNotFoundError, OSError):
            return
        root = tree.getroot()
        section = root.find(self.API_SECTION)
        if section is None:
            return
        root.remove(section)
        rough = ElementTree.tostring(root, encoding='utf-8').decode('utf-8')
        reparsed = minidom.parseString(rough)
        prettyxml = reparsed.toprettyxml(indent='  ', encoding='utf-8')
        tmp = self.__config_file + '.tmp'
        with open(tmp, 'wb') as fp:
            fp.write(prettyxml)
        os.replace(tmp, self.__config_file)

    def _save_xml(self) -> None:
        root = ElementTree.Element('config')
        for section, options in self.__config.items():
            if section == self.API_SECTION:
                continue  # chaves de API: só no arquivo criptografado, nunca em texto puro aqui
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

    def save(self) -> None:
        self._save_xml()

        if not self.__api_store_broken:
            self.__save_apikeys()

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
                # textos (chaves de API, caminhos, nomes de modelo) nunca viram número ou booleano
                if isinstance(self.DEFAULTS.get(section_name, {}).get(option_name), str):
                    option_value = option.text or ''
                else:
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
        name = (self.value('interface', 'theme') or '').lower()
        if name in ('light', 'dark'):
            return name
        name = 'dark' if is_dark_theme() else 'light'
        self.set_value('interface', 'theme', name)
        return name

    def is_dark_theme(self):
        return self.theme_name == 'dark'


config = ConfigManager()
