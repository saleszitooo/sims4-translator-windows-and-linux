# -*- coding: utf-8 -*-
import pytest
import requests

from singletons.config import config  # objeto original (outros testes recarregam o módulo)
import singletons.translator as tr
from singletons.translator import translator


class FakeResp:
    def __init__(self, status=200, data=None, headers=None, text=''):
        self.status_code = status
        self._data = data
        self.headers = headers or {}
        self.text = text or (str(data) if data is not None else '')

    def json(self):
        if self._data is None:
            raise ValueError('no json')
        return self._data


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    """Sem esperas reais; guarda os tempos de espera pedidos."""
    waits = []
    monkeypatch.setattr(tr, '_wait', lambda s: waits.append(s) or tr._cancel.is_set())
    monkeypatch.setattr(tr, 'MIN_INTERVAL', {})
    tr.reset_cancel()
    c = config
    c.set_value('translation', 'source', 'ENG_US')
    c.set_value('translation', 'destination', 'POR_BR')
    for k in ('gemini_key', 'gemini_model', 'openai_key', 'openai_url', 'openai_model',
              'claude_key', 'claude_model'):
        c.set_value('api', k, '')
    yield waits
    tr.reset_cancel()


def script(monkeypatch, *responses):
    calls = []
    queue = list(responses)

    def fake_send(method, url, **kw):
        calls.append((method, url, kw))
        r = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(r, Exception):
            raise r
        return r

    monkeypatch.setattr(tr, '_send', fake_send)
    return calls


# ---------------------------------------------------------------- Google
def test_google_json_endpoint(monkeypatch):
    calls = script(monkeypatch, FakeResp(200, [[['Olá, ', 'Hello, ', None], ['mundo', 'world', None]], None, 'en']))
    r = translator.translate('Google', 'Hello, world')
    assert (r.status_code, r.text) == (200, 'Olá, mundo')
    method, url, kw = calls[0]
    assert url.startswith('https://') and kw['params']['tl'] == 'pt'


def test_google_chinese_codes(monkeypatch):
    for locale, code in (('CHS_CN', 'zh-CN'), ('CHT_CN', 'zh-TW')):
        config.set_value('translation', 'destination', locale)
        calls = script(monkeypatch, FakeResp(200, [[['你好', 'Hello', None]]]))
        assert translator.translate('Google', 'Hello').text == '你好'
        assert calls[0][2]['params']['tl'] == code


def test_429_is_retried_with_backoff_and_retry_after(monkeypatch, fast):
    calls = script(monkeypatch, FakeResp(429, headers={'Retry-After': '7'}), FakeResp(429),
                   FakeResp(200, [[['ok', 'x', None]]]))
    r = translator.translate('Google', 'x', patient=True)
    assert r.text == 'ok' and len(calls) == 3
    assert fast[0] == 7.0 and fast[1] >= 7.0  # respeita Retry-After e dobra a espera


def test_429_gives_up_with_clear_message(monkeypatch):
    script(monkeypatch, FakeResp(429, {'error': {'message': 'quota'}}))
    r = translator.translate('Google', 'x')  # interativo: 1 nova tentativa só
    assert r.status_code == 429 and '429' in r.text and 'quota' in r.text


def test_interactive_does_not_wait_long(monkeypatch, fast):
    script(monkeypatch, FakeResp(503))
    translator.translate('Google', 'x')
    assert sum(fast) <= 2.0


def test_network_error_and_proxy_error_are_reported(monkeypatch):
    script(monkeypatch, requests.exceptions.ProxyError('Unable to connect to proxy'))
    r = translator.translate('Google', 'x')
    assert r.status_code == 503 and 'proxy' in r.text.lower()


def test_broken_proxy_falls_back_to_direct_connection(monkeypatch):
    seen = []

    class S:
        trust_env = True

        def request(self, method, url, **kw):
            seen.append((self.trust_env, kw.get('proxies')))
            if self.trust_env:
                raise requests.exceptions.ProxyError(FileNotFoundError('socket'))
            return FakeResp(200, {'ok': 1})

        def close(self):
            pass

    monkeypatch.setattr(tr.requests, 'Session', S)
    assert tr._send('GET', 'https://example.com').status_code == 200
    assert seen == [(True, None), (False, {'http': None, 'https': None})]


def test_cancel_stops_waiting(monkeypatch):
    script(monkeypatch, FakeResp(429))
    tr.cancel()
    r = translator.translate('Google', 'x', patient=True)
    assert r.status_code == tr.STATUS_CANCELLED




# ---------------------------------------------------------------- IA
def test_engine_list_follows_configured_keys():
    assert translator.engines == ['Google', 'MyMemory']
    config.set_value('api', 'gemini_key', 'k')
    config.set_value('api', 'claude_key', 'k')
    config.set_value('api', 'openai_url', 'http://localhost:11434/v1')  # Ollama: sem chave
    assert translator.engines == ['Google', 'MyMemory', 'Gemini', 'OpenAI / compatible', 'Claude']
    config.set_value('api', 'openai_url', 'https://api.openai.com/v1')
    assert 'OpenAI / compatible' not in translator.engines  # URL padrão sem chave não conta


def test_gemini_request_and_response(monkeypatch):
    config.set_value('api', 'gemini_key', 'KEY')
    config.set_value('api', 'gemini_model', 'gemini-test')
    calls = script(monkeypatch, FakeResp(200, {'candidates': [{'content': {'parts': [{'text': 'Olá {0.SimFirstName}'}]}}]}))
    r = translator.translate('Gemini', 'Hello {0.SimFirstName}')
    assert (r.status_code, r.text) == (200, 'Olá {0.SimFirstName}')
    method, url, kw = calls[0]
    assert url.endswith('/models/gemini-test:generateContent')
    assert kw['headers']['x-goog-api-key'] == 'KEY'
    assert 'Brazilian Portuguese' in kw['json']['systemInstruction']['parts'][0]['text']
    assert kw['json']['contents'][0]['parts'][0]['text'] == 'Hello {0.SimFirstName}'


def test_openai_compatible_request_and_response(monkeypatch):
    config.set_value('api', 'openai_url', 'http://localhost:11434/v1/')
    config.set_value('api', 'openai_model', 'llama3')
    calls = script(monkeypatch, FakeResp(200, {'choices': [{'message': {'content': '```\nOlá\n```'}}]}))
    r = translator.translate('OpenAI / compatible', 'Hello')
    assert r.text == 'Olá'  # remove cerca de código
    method, url, kw = calls[0]
    assert url == 'http://localhost:11434/v1/chat/completions'
    assert 'Authorization' not in kw['headers'] and kw['json']['model'] == 'llama3'
    assert kw['json']['messages'][0]['role'] == 'system'


def test_claude_request_and_response(monkeypatch):
    config.set_value('api', 'claude_key', 'sk-ant')
    calls = script(monkeypatch, FakeResp(200, {'content': [{'type': 'text', 'text': 'Olá'}]}))
    assert translator.translate('Claude', 'Hello').text == 'Olá'
    method, url, kw = calls[0]
    assert url == 'https://api.anthropic.com/v1/messages'
    assert kw['headers']['x-api-key'] == 'sk-ant' and 'anthropic-version' in kw['headers']
    assert kw['json']['model'] == tr.DEFAULT_MODELS['Claude'] and 'system' in kw['json']


def test_ai_errors(monkeypatch):
    config.set_value('api', 'gemini_key', 'bad')
    script(monkeypatch, FakeResp(403, {'error': {'message': 'no'}}))
    assert translator.translate('Gemini', 'x').status_code == 403
    script(monkeypatch, FakeResp(200, {'unexpected': True}))
    assert translator.translate('Gemini', 'x').status_code == 502
    script(monkeypatch, FakeResp(400, {'error': {'message': 'API key not valid'}}))
    r = translator.translate('Gemini', 'x')
    assert r.status_code == 400 and 'API key not valid' in r.text


def test_prompt_demands_same_number_of_lines_and_placeholders():
    p = tr.build_ai_prompt('ENG_US', 'POR_BR', lines=3)
    assert 'exactly 3 lines' in p and '{0.SimFirstName}' in p and '\\x0a' in p
    assert 'Return exactly' not in tr.build_ai_prompt('ENG_US', 'POR_BR', lines=1)


def test_multiline_prompt_line_count_is_computed(monkeypatch):
    config.set_value('api', 'gemini_key', 'k')
    calls = script(monkeypatch, FakeResp(200, {'candidates': [{'content': {'parts': [{'text': 'a\nb'}]}}]}))
    translator.translate('Gemini', 'one\ntwo')
    assert 'exactly 2 lines' in calls[0][2]['json']['systemInstruction']['parts'][0]['text']


# ---------------------------------------------------------------- regressões da revisão
def test_translator_object_exposes_cancel_controls():
    """A tradução em lote chama estes métodos no objeto; sem eles o botão Traduzir quebrava."""
    translator.cancel()
    assert translator.is_cancelled()
    translator.reset_cancel()
    assert not translator.is_cancelled()


def test_google_never_sees_the_game_variables(monkeypatch):
    sent = '(0), (1)he(2)she (3)x(4)'
    calls = script(monkeypatch, FakeResp(200, [[[sent, 'x', None]]]))
    source = '{0.SimFirstName}, {M0.he}he{F0.she}she <b>x</b>'
    r = translator.translate('Google', source)
    assert calls[0][2]['params']['q'] == sent
    assert r.text == source


def test_literal_newlines_are_sent_as_real_newlines(monkeypatch):
    calls = script(monkeypatch, FakeResp(200, [[['a\nb', 'x', None]]]))
    translator.translate('Google', 'one\\ntwo')
    assert calls[0][2]['params']['q'] == 'one\ntwo'


def test_google_200_without_translation_is_not_a_success(monkeypatch):
    script(monkeypatch, FakeResp(200, [None], text='<html>nothing here</html>'))
    assert translator.translate('Google', 'x').status_code == 502


def test_mymemory(monkeypatch):
    calls = script(monkeypatch, FakeResp(200, {'responseStatus': 200,
                                               'responseData': {'translatedText': 'Ol&#225; (0)'}}))
    r = translator.translate('MyMemory', 'Hello {0.SimFirstName}')
    assert (r.status_code, r.text) == (200, 'Olá {0.SimFirstName}')
    assert calls[0][2]['params'] == {'langpair': 'en|pt-BR', 'q': 'Hello (0)'}


def test_mymemory_quota_warning_is_not_a_translation(monkeypatch):
    script(monkeypatch, FakeResp(200, {'responseStatus': 200, 'responseData': {
        'translatedText': 'MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS FOR TODAY'}}))
    assert translator.translate('MyMemory', 'x').status_code == 429


def test_mymemory_length_limit(monkeypatch):
    calls = script(monkeypatch, FakeResp(200, {}))
    assert translator.translate('MyMemory', 'a' * 501).status_code == tr.STATUS_TOO_LONG
    assert not calls
