# -*- coding: utf-8 -*-
"""Isola HOME/XDG antes de qualquer import do programa (o config é criado na importação)."""
import os
import sys
import tempfile

_sandbox = tempfile.mkdtemp(prefix='s4tr_test_')
os.environ['HOME'] = _sandbox
os.environ['XDG_CONFIG_HOME'] = os.path.join(_sandbox, 'cfg')
os.environ['XDG_DATA_HOME'] = os.path.join(_sandbox, 'data')
# equivalentes no Windows
os.environ['USERPROFILE'] = _sandbox
os.environ['APPDATA'] = os.path.join(_sandbox, 'appdata')
os.environ['LOCALAPPDATA'] = os.path.join(_sandbox, 'localappdata')
os.environ['LANG'] = 'pt_BR.UTF-8'
os.environ.pop('LC_ALL', None)
os.environ.pop('LC_MESSAGES', None)
os.environ.pop('SIMS4_TRANSLATOR_HOME', None)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
