# -*- coding: utf-8 -*-
"""
Criptografia do arquivo de chaves de API (``<usuario>_Apikeys_Crypted.TS4CRYPT``).

A chave de criptografia é derivada do usuário do sistema operacional e do nome da máquina
(sem senha nenhuma pra digitar) — por isso o programa consegue ler o arquivo sozinho, sem
pedir nada, mas só nesse mesmo usuário e nesse mesmo computador onde ele foi criado. Pra ver
o conteúdo (ex.: recuperar uma chave esquecida, ou auditar o que está salvo), existe o
``tools/ts4transcrypt.py`` — mas ele também só descriptografa rodando como esse mesmo usuário
nesse mesmo computador; não é possível abrir o arquivo em outra máquina ou outra conta.

Isso protege as chaves de exposição por acidente (copiar a pasta de configurações, mandar o
config.xml pro suporte, um backup, um "print" dos arquivos) — não é um cofre: quem já tem
acesso à própria conta do usuário nesse computador consegue descriptografar, assim como o
próprio programa consegue.
"""

import base64
import getpass
import json
import os
import platform

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

MAGIC = b'TS4CRPT1'
SALT_SIZE = 16
ITERATIONS = 390_000


class ApiKeysDecryptError(Exception):
    """Arquivo .TS4CRYPT corrompido, de outro usuário/computador, ou não reconhecido."""


def _fingerprint() -> bytes:
    """Identifica o usuário+máquina atuais; nunca sai do processo, não é salvo em lugar nenhum."""
    parts = [getpass.getuser() or '', platform.node() or '', 'sims4-translator-apikeys-v1']
    return '|'.join(parts).encode('utf-8')


def _derive_key(salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITERATIONS)
    return base64.urlsafe_b64encode(kdf.derive(_fingerprint()))


def encrypt_dict(data: dict) -> bytes:
    """Serializa ``data`` (as chaves de API) e devolve o conteúdo completo do arquivo .TS4CRYPT."""
    salt = os.urandom(SALT_SIZE)
    key = _derive_key(salt)
    token = Fernet(key).encrypt(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    return MAGIC + salt + token


def decrypt_dict(blob: bytes) -> dict:
    """Reverte :func:`encrypt_dict`. Levanta :class:`ApiKeysDecryptError` se não der certo."""
    if not blob.startswith(MAGIC):
        raise ApiKeysDecryptError('arquivo não é um .TS4CRYPT reconhecido')
    salt = blob[len(MAGIC):len(MAGIC) + SALT_SIZE]
    token = blob[len(MAGIC) + SALT_SIZE:]
    if len(salt) != SALT_SIZE or not token:
        raise ApiKeysDecryptError('arquivo .TS4CRYPT incompleto ou corrompido')
    key = _derive_key(salt)
    try:
        raw = Fernet(key).decrypt(token)
    except InvalidToken as exc:
        raise ApiKeysDecryptError(
            'não foi possível descriptografar: usuário/computador diferentes do que criou o '
            'arquivo, ou o arquivo está corrompido'
        ) from exc
    try:
        return json.loads(raw.decode('utf-8'))
    except (ValueError, UnicodeDecodeError) as exc:
        raise ApiKeysDecryptError('conteúdo descriptografado não é válido') from exc
