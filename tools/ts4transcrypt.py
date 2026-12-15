#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Descriptografa e mostra as chaves de API salvas pelo The Sims 4 Translator
(arquivo <usuario>_Apikeys_Crypted.TS4CRYPT, veja utils/apikeys_crypto.py).

Só funciona rodando como o MESMO usuário do sistema e no MESMO computador onde o arquivo foi
criado — é assim que ele fica protegido de uma cópia acidental (pasta de configurações, um
backup, um .zip de suporte).

Uso:
    python3 tools/ts4transcrypt.py                       (abre o arquivo do usuário atual)
    python3 tools/ts4transcrypt.py -<arquivo.TS4CRYPT>
    python3 tools/ts4transcrypt.py --<arquivo.TS4CRYPT>
    python3 tools/ts4transcrypt.py <arquivo.TS4CRYPT>
    python3 tools/ts4transcrypt.py --json [arquivo.TS4CRYPT]

Ou pelos atalhos já prontos (mesmo argumento, sem precisar do "python3"):
    Windows:  Ts4transcrypt.bat -<arquivo.TS4CRYPT>
    Linux:    ./ts4transcrypt.sh --<arquivo.TS4CRYPT>

Se só o NOME do arquivo for passado (sem pasta), ele é procurado na pasta de configurações
padrão do programa (a mesma do config.xml).
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils import apikeys_crypto, paths  # noqa: E402

FIELD_LABELS = [
    ('engine', 'Tradutor de IA selecionado'),
    ('gemini_key', 'Gemini (Google AI) — chave de API'),
    ('gemini_model', 'Gemini — modelo'),
    ('openai_key', 'OpenAI/compatível — chave de API'),
    ('openai_url', 'OpenAI/compatível — URL'),
    ('openai_model', 'OpenAI/compatível — modelo'),
    ('claude_key', 'Claude (Anthropic) — chave de API'),
    ('claude_model', 'Claude — modelo'),
]

SENSITIVE_KEYS = {'gemini_key', 'openai_key', 'claude_key'}


def resolve_path(raw: str) -> str:
    """Aceita -arquivo, --arquivo, caminho completo, ou só o nome (procura na pasta padrão)."""
    candidate = raw.lstrip('-')
    if os.path.isfile(candidate):
        return candidate
    default_path = os.path.join(paths.config_dir(), candidate)
    if os.path.isfile(default_path):
        return default_path
    return candidate  # deixa o erro de "arquivo não encontrado" aparecer com o caminho tentado


def find_default_files() -> list:
    """Lista arquivos .TS4CRYPT presentes na pasta de configuração do usuário."""
    cfg_dir = paths.config_dir()
    default_file = paths.apikeys_file()
    found = []
    if os.path.isfile(default_file):
        found.append(default_file)
    if os.path.isdir(cfg_dir):
        for path in sorted(glob.glob(os.path.join(glob.escape(cfg_dir), '*.TS4CRYPT'))):
            if path not in found:
                found.append(path)
    return found


def inspect_ts4crypt_file(path: str) -> dict:
    """Lê e descriptografa um arquivo .TS4CRYPT; devolve o dicionário de chaves."""
    with open(path, 'rb') as fp:
        blob = fp.read()
    return apikeys_crypto.decrypt_dict(blob)


def mask_secret(value: str) -> str:
    """Mascara uma chave mantendo apenas os 4 primeiros e 4 últimos caracteres."""
    if not value:
        return '(vazio)'
    if len(value) <= 10:
        return '*' * len(value)
    return value[:4] + '…' + value[-4:]


def print_usage() -> None:
    print(__doc__.strip())


def main(argv: list) -> int:
    as_json = False
    masked = False
    target = None

    for arg in argv:
        if arg in ('-h', '--help', '-help'):
            print_usage()
            return 0
        if arg == '--json':
            as_json = True
        elif arg == '--masked':
            masked = True
        elif target is None:
            target = arg

    if target is None:
        candidates = find_default_files()
        if not candidates:
            print_usage()
            print('\nNenhum arquivo .TS4CRYPT encontrado em:', paths.config_dir())
            return 1
        path = candidates[0]
    else:
        path = resolve_path(target)

    try:
        data = inspect_ts4crypt_file(path)
    except OSError as exc:
        print('Não consegui abrir o arquivo: %s (%s)' % (path, exc))
        return 1
    except apikeys_crypto.ApiKeysDecryptError as exc:
        print('Não foi possível revelar as chaves: %s' % exc)
        print('Rode este programa no mesmo computador e com o mesmo usuário que gerou o arquivo.')
        return 1

    if as_json:
        payload = {
            k: (mask_secret(data.get(k) or '') if (masked and k in SENSITIVE_KEYS and data.get(k)) else (data.get(k) or ''))
            for k, _ in FIELD_LABELS
        }
        print(json.dumps({'file': path, 'keys': payload}, ensure_ascii=False, indent=2))
        return 0

    print('=' * 60)
    print('CHAVES DE API — mantenha isto em segredo, não tire print nem compartilhe')
    print('Arquivo:', path)
    print('=' * 60)
    for key, label in FIELD_LABELS:
        raw_val = data.get(key) or ''
        if masked and key in SENSITIVE_KEYS and raw_val:
            value = mask_secret(raw_val)
        else:
            value = raw_val or '(vazio)'
        print('%-38s %s' % (label + ':', value))
    print('=' * 60)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
