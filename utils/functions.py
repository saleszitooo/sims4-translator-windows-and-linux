# -*- coding: utf-8 -*-

import os
import re
import hashlib
from PySide6.QtWidgets import QFileDialog

from singletons.config import config
from singletons.interface import interface
from utils import paths, gamepath
from utils.constants import SUPPORTED_EXTENSIONS
from utils.text import text_to_edit, text_to_stbl, compare, prettify  # noqa: F401 (reexportados)


def static_vars(**kwargs):
    def decorate(func):
        for k in kwargs:
            setattr(func, k, kwargs[k])
        return func
    return decorate


@static_vars(directory=None)
def opendir(f=None):
    if opendir.directory is None:
        start = f if f else (gamepath.find_game_paths() or [os.path.expanduser('~')])[0]
        opendir.directory = start if os.path.isdir(start) else os.path.expanduser('~')
    dialog = QFileDialog(directory=opendir.directory)
    dialog.setFileMode(QFileDialog.FileMode.Directory)
    if dialog.exec():
        directory = dialog.selectedFiles()[0]
        opendir.directory = directory
        return directory
    return None


@static_vars(directory=None)
def openfile(f, many=False):
    if openfile.directory is None:
        directory = config.value('temporary', 'directory')
        if not directory or not os.path.isdir(directory):
            directory = (gamepath.find_mods_dirs() or [paths.documents_dir()])[0]
        openfile.directory = directory
    dialog = QFileDialog(filter=f, directory=openfile.directory)
    dialog.setFileMode(QFileDialog.ExistingFiles if many else QFileDialog.ExistingFile)
    if dialog.exec():
        files = dialog.selectedFiles()
        openfile.directory = os.path.dirname(files[0])
        config.set_value('temporary', 'directory', openfile.directory)
        return files if many else files[0]
    return None


def savefile(f, suffix, filename='') -> str:
    dialog = QFileDialog(directory=filename)
    dialog.setDefaultSuffix(suffix)
    dialog.setAcceptMode(QFileDialog.AcceptSave)
    dialog.setNameFilters([f])
    return dialog.selectedFiles()[0] if dialog.exec() else None


def open_supported(many=False):
    formats = [
        interface.text('System', 'All files') + ' (' + ' '.join('*' + e for e in SUPPORTED_EXTENSIONS) + ')',
        interface.text('System', 'Packages') + ' (*.package)',
        interface.text('System', 'STBL files') + ' (*.stbl)',
        interface.text('System', 'XML files') + ' (*.xml)',
        interface.text('System', 'JSON files') + ' (*.json)',
        interface.text('System', 'Binary files') + ' (*.binary)',
    ]
    return openfile(';;'.join(formats), many=many)


def open_xml():
    formats = [
        interface.text('System', 'XML files') + ' (*.xml)',
    ]
    return openfile(';;'.join(formats))


def save_xml(filename: str = '') -> str:
    return savefile(interface.text('System', 'XML files') + ' (*.xml)', 'xml', filename)


def save_stbl(filename: str = '') -> str:
    return savefile(interface.text('System', 'STBL files') + ' (*.stbl)', 'STBL', filename)


def save_package(filename: str = '') -> str:
    return savefile(interface.text('System', 'Packages') + ' (*.package)', 'package', filename)


def save_json(filename: str = '') -> str:
    return savefile(interface.text('System', 'JSON files') + ' (*.json)', 'json', filename)


def save_binary(filename: str = '') -> str:
    return savefile(interface.text('System', 'Binary files') + ' (*.binary)', 'binary', filename)


def text_to_table(text):
    if text:
        text = text.replace("\r", '')
        text = re.sub(r'(\\n)+', '  ', text)
        text = re.sub(r'\n+', '  ', text)
        return text
    return ''


def md5(string):
    hash_object = hashlib.md5(string.encode('utf-8'))
    return hash_object.hexdigest()


def _hash(value, init, prime, mask):
    if isinstance(value, str):
        value = value.lower().encode()
    h = init
    for byte in value:
        h = (h * prime) & mask
        h = h ^ byte
    return h


def fnv32(value):
    return _hash(value, 0x811c9dc5, 0x1000193, (1 << 32) - 1)


def fnv64(value):
    return _hash(value, 0xCBF29CE484222325, 0x100000001b3, (1 << 64) - 1)


def parsexml(content):
    return ''.join((re.sub(r'<(\w+)', r'<\1 DUMMY_LINE="' + str(i + 1) + '"', line) for i, line in enumerate(content)))
