# -*- coding: utf-8 -*-
import os

from singletons.config import config  # objeto original (outros testes recarregam o módulo)
from singletons.expansions import expansions, Expansion


def test_expansions_find_game_case_insensitively(tmp_path):
    game = tmp_path / 'The Sims 4'
    (game / 'data' / 'client').mkdir(parents=True)  # minúsculas, como em algumas cópias no Linux
    (game / 'data' / 'client' / 'strings_eng_us.package').write_text('x')
    (game / 'data' / 'client' / 'Strings_POR_BR.package').write_text('x')
    config.set_value('dictionaries', 'gamepath', str(game))
    config.set_value('translation', 'source', 'ENG_US')
    config.set_value('translation', 'destination', 'POR_BR')
    base = expansions.items[0]
    assert base.exists and base.exists_strings


def test_dlc_ini_has_portuguese_names():
    packs = expansions._parse_expansion_packs()
    assert len(packs) > 100
    assert sum('name_pt_br' in v for v in packs.values()) > 60


def test_new_dlc_folders_are_discovered(tmp_path):
    game = tmp_path / 'Sims4'
    (game / 'Data' / 'Client').mkdir(parents=True)
    (game / 'EP99').mkdir()      # lançamento hipotético que ainda não está no dlc.ini
    (game / 'Outros').mkdir()    # não é pacote
    config.set_value('dictionaries', 'gamepath', str(game))
    folders = [e.folder for e in expansions.items if isinstance(e, Expansion)]
    assert 'EP99' in folders and 'Outros' not in folders
    assert folders.index('EP01') < folders.index('EP15') < folders.index('EP99')


def test_recent_packs_are_listed():
    packs = expansions._parse_expansion_packs()
    for code in ('EP16', 'EP21', 'SP82'):
        assert code in packs and packs[code]['name_pt_br']
