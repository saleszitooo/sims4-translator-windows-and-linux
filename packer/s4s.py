# -*- coding: utf-8 -*-
"""
JSON do Sims 4 Studio: {"Locale": "...", "Entries": [{"Key": "0x...", "Value": "..."}]}.
(O formato ".binary" do Sims 4 Studio é um STBL comum.) Sem dependência de Qt.
"""

import json


def parse_json(content: str):
    """Lista de (sid, original, valor). Levanta ValueError se não for um JSON do Sims 4 Studio."""
    data = json.loads(content.lstrip('﻿'))  # ValueError em JSON inválido
    entries = data.get('Entries') if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise ValueError('not a Sims 4 Studio JSON')

    result = []
    for entry in entries:
        try:
            sid = int(entry['Key'], 16)
            value = entry['Value'] or ''
            original = entry.get('Original') or value
        except (KeyError, TypeError, AttributeError) as e:
            raise ValueError(f'invalid entry: {entry!r}') from e
        result.append((sid, str(original), str(value)))
    return result


def dump_json(locale: str, entries) -> bytes:
    """entries: sequência de (sid, valor)."""
    data = {'Locale': locale,
            'Entries': [{'Key': '0x{:08X}'.format(sid), 'Value': value} for sid, value in entries]}
    return json.dumps(data, indent=2, ensure_ascii=False).encode('utf-8')
