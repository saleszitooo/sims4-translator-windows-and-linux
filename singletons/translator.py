# -*- coding: utf-8 -*-
"""
Motores de tradução automática: Google, MyMemory e IA (Gemini, OpenAI/compatíveis, Claude).

Principais cuidados (vieram das issues do projeto original):
- erro 429 / limite de requisições  -> intervalo mínimo entre chamadas + novas tentativas com espera
  (respeita o cabeçalho Retry-After) e pedido de cancelamento que interrompe a espera;
- "travou": toda chamada de rede tem tempo limite e nenhuma exceção escapa daqui;
- ProxyError por variável de proxy quebrada: tenta de novo ignorando o proxy do ambiente;
- chinês no Google: códigos zh-CN / zh-TW;
- variáveis ({0.SimFirstName}, <b> ...) viram marcadores antes de ir para os tradutores comuns.
"""

import re
import time
import html
import threading
import requests
from collections import namedtuple
from typing import List, Optional

from singletons.config import config
from singletons.interface import interface
from singletons.languages import languages
from utils import placeholders


Response = namedtuple('Response', 'status_code text')

TIMEOUT = 30
USER_AGENT = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'

ENGINE_GOOGLE = 'Google'
ENGINE_MYMEMORY = 'MyMemory'
ENGINE_GEMINI = 'Gemini'
ENGINE_OPENAI = 'OpenAI / compatible'
ENGINE_CLAUDE = 'Claude'

DEFAULT_MODELS = {
    ENGINE_GEMINI: 'gemini-flash-latest',
    ENGINE_OPENAI: 'gpt-4o-mini',
    ENGINE_CLAUDE: 'claude-haiku-5-5',
}
DEFAULT_OPENAI_URL = 'https://api.openai.com/v1'

# intervalo mínimo (s) entre duas chamadas do mesmo motor
MIN_INTERVAL = {ENGINE_GOOGLE: 0.8, ENGINE_MYMEMORY: 0.5, ENGINE_GEMINI: 0.5, ENGINE_OPENAI: 0.3, ENGINE_CLAUDE: 0.3}
RETRY_STATUS = (429, 500, 502, 503, 504)
STATUS_CANCELLED = 499
STATUS_TOO_LONG = 413
MYMEMORY_LIMIT = 500
INTERACTIVE_MAX_WAIT = 3.0  # tradução de uma string: não congelar a janela esperando

LANGUAGE_NAMES = {
    'ENG_US': 'English', 'CHS_CN': 'Simplified Chinese', 'CHT_CN': 'Traditional Chinese', 'CZE_CZ': 'Czech',
    'DAN_DK': 'Danish', 'DUT_NL': 'Dutch', 'FIN_FI': 'Finnish', 'FRE_FR': 'French', 'GER_DE': 'German',
    'ITA_IT': 'Italian', 'JPN_JP': 'Japanese', 'KOR_KR': 'Korean', 'NOR_NO': 'Norwegian',
    'POL_PL': 'Polish', 'POR_PT': 'European Portuguese', 'POR_BR': 'Brazilian Portuguese', 'RUS_RU': 'Russian',
    'SPA_ES': 'Spanish', 'SWE_SE': 'Swedish', 'THA_TH': 'Thai', 'UKR_UA': 'Ukrainian',
}

_cancel = threading.Event()
_locks = {}
_last_call = {}
_guard = threading.Lock()


def cancel() -> None:
    """Interrompe esperas e impede novas chamadas (usado pelo botão 'Parar')."""
    _cancel.set()


def reset_cancel() -> None:
    _cancel.clear()


def is_cancelled() -> bool:
    return _cancel.is_set()


def _send(method: str, url: str, **kwargs) -> requests.Response:
    """Uma requisição HTTP. Se o proxy do ambiente estiver quebrado, repete sem proxy."""
    kwargs.setdefault('timeout', TIMEOUT)
    session = requests.Session()
    try:
        try:
            return session.request(method, url, **kwargs)
        except (requests.exceptions.ProxyError, FileNotFoundError):
            session.trust_env = False  # ignora HTTP(S)_PROXY / ALL_PROXY / .netrc do ambiente
            return session.request(method, url, proxies={'http': None, 'https': None}, **kwargs)
    finally:
        session.close()


def _wait(seconds: float) -> bool:
    """Espera 'seconds'; devolve True se foi cancelado durante a espera."""
    return _cancel.wait(seconds)


def _throttle(engine: str) -> bool:
    """Garante o intervalo mínimo entre chamadas. True = cancelado."""
    with _guard:
        lock = _locks.setdefault(engine, threading.Lock())
    with lock:
        wait = _last_call.get(engine, 0) + MIN_INTERVAL.get(engine, 0) - time.monotonic()
        if wait > 0 and _wait(wait):
            return True
        _last_call[engine] = time.monotonic()
    return _cancel.is_set()


def _retry_after(resp: requests.Response, fallback: float) -> float:
    value = resp.headers.get('Retry-After', '')
    try:
        return min(max(float(value), 0.5), 90.0)
    except ValueError:
        return fallback


def _error_message(resp: requests.Response) -> str:
    """Extrai a mensagem de erro útil do corpo (Google, OpenAI e Anthropic usam formatos parecidos)."""
    try:
        data = resp.json()
        if isinstance(data, dict):
            err = data.get('error', data)
            if isinstance(err, dict):
                return str(err.get('message') or err.get('detail') or '')[:300]
            if isinstance(err, str):
                return err[:300]
            return str(data.get('message') or '')[:300]
    except ValueError:
        pass
    return (resp.text or '')[:200].strip()


def call_with_retry(engine: str, method: str, url: str, retries: int, **kwargs) -> requests.Response:
    """
    Chama a API e repete em 429/5xx com espera crescente (2, 4, 8, 16, 32 s ou o Retry-After).
    Levanta _Failed com um Response pronto quando desiste.
    """
    delay = 2.0
    attempt = 0
    interactive = retries <= 1
    while True:
        if _throttle(engine):
            raise _Failed(Response(STATUS_CANCELLED, 'Cancelled'))
        try:
            resp = _send(method, url, **kwargs)
        except requests.RequestException as e:
            if attempt >= retries:
                raise _Failed(Response(503, str(e)))
            resp = None
        except OSError as e:
            raise _Failed(Response(503, str(e)))

        if resp is not None:
            if resp.status_code not in RETRY_STATUS:
                return resp
            if attempt >= retries:
                raise _Failed(_final_error(resp))
            delay = _retry_after(resp, delay)

        attempt += 1
        if interactive:
            delay = min(delay, INTERACTIVE_MAX_WAIT)
        if _wait(delay):
            raise _Failed(Response(STATUS_CANCELLED, 'Cancelled'))
        delay = min(delay * 2, 60.0)


def _final_error(resp: requests.Response) -> Response:
    if resp.status_code == 429:
        text = interface.text('Errors', 'Too many requests (429). Wait a few minutes or choose another translator.')
    else:
        text = interface.text('Errors', 'Translation failed with error code: {}').format(resp.status_code)
    detail = _error_message(resp)
    return Response(resp.status_code, f'{text} {detail}'.strip() if detail else text)


class _Failed(Exception):
    def __init__(self, response: Response):
        super().__init__(response.text)
        self.response = response


def google_code(code: str) -> str:
    return {'zh-cn': 'zh-CN', 'zh-tw': 'zh-TW'}.get((code or '').lower(), code)


def language_name(locale: Optional[str]) -> str:
    return LANGUAGE_NAMES.get((locale or '').upper(), locale or '')


def build_ai_prompt(source: str, dest: str, lines: int = 1) -> str:
    prompt = (
        f'You are a professional game localizer translating text strings of the video game The Sims 4 '
        f'from {language_name(source)} into {language_name(dest)}.\n'
        'Rules:\n'
        '- Output ONLY the translation, with no explanations, notes, quotes or code fences.\n'
        '- Keep every placeholder and tag exactly as written and in place: anything in curly braces such as '
        '{0.SimFirstName}, {M0.he}{F0.she}, {0.Number}, {S0.Rule}, XML/HTML tags such as <b>, </b>, <font ...>, '
        'escape sequences such as \\n, \\x0a, \\x0d and symbols or icons. Do not translate or reorder the text inside braces.\n'
        '- In gender/plural choices like {M0.he}{F0.she} translate the words inside each option, keeping the structure.\n'
        '- Use natural, friendly wording that fits a life-simulation game. Keep proper nouns (names of packs, '
        'worlds, careers, skills) consistent.\n'
    )
    if lines > 1:
        prompt += (f'- The input has exactly {lines} lines. Return exactly {lines} lines, in the same order, '
                   'one translated line per input line. Never merge, split or drop lines.\n')
    return prompt


class Translator:

    # ------------------------------------------------------------------ motores disponíveis
    @property
    def engines(self) -> List[str]:
        engines = [ENGINE_GOOGLE, ENGINE_MYMEMORY]
        if config.value('api', 'gemini_key'):
            engines.append(ENGINE_GEMINI)
        if config.value('api', 'openai_key') or self._custom_openai_url():
            engines.append(ENGINE_OPENAI)
        if config.value('api', 'claude_key'):
            engines.append(ENGINE_CLAUDE)
        return engines

    @property
    def available(self) -> bool:
        return len(self.engines) > 0

    @staticmethod
    def is_ai(engine: str) -> bool:
        return engine in (ENGINE_GEMINI, ENGINE_OPENAI, ENGINE_CLAUDE)

    @staticmethod
    def _custom_openai_url() -> str:
        url = (config.value('api', 'openai_url') or '').strip()
        return url if url and url.rstrip('/') != DEFAULT_OPENAI_URL else ''

    @staticmethod
    def recommended_threads(engine: str) -> int:
        """Quantas traduções em paralelo o motor suporta sem tomar 429."""
        return 1 if engine in (ENGINE_GOOGLE, ENGINE_MYMEMORY) else 2

    @staticmethod
    def chunk_limit(engine: str) -> int:
        """Tamanho máximo (caracteres) de um lote na tradução multilinha."""
        return 400 if engine == ENGINE_MYMEMORY else 1024

    # ------------------------------------------------------------------ cancelamento e conferência
    cancel = staticmethod(cancel)
    reset_cancel = staticmethod(reset_cancel)
    is_cancelled = staticmethod(is_cancelled)
    variables_ok = staticmethod(placeholders.variables_ok)

    # ------------------------------------------------------------------ API pública
    def translate(self, engine: str, text: str, patient: bool = False) -> Response:
        """
        patient=False: uso interativo (uma string) — poucas tentativas para não congelar a janela.
        patient=True : tradução em lote — mais tentativas, esperando o limite de requisições passar.
        """
        retries = 5 if patient else 1
        name = (engine or '').lower()

        # o jogo guarda a quebra de linha como "\n" literal; para o serviço vai a quebra de verdade
        text = text.replace('\\n', '\n')

        try:
            for ai in (ENGINE_GEMINI, ENGINE_OPENAI, ENGINE_CLAUDE):
                if name == ai.lower():  # a IA recebe o texto como está (o pedido manda preservar)
                    return self.__ai(ai, text, retries)

            if name == ENGINE_MYMEMORY.lower():
                backend = self.__mymemory
            else:
                backend = self.__google

            masked, items, base = placeholders.protect(text)
            response = backend(masked, retries)
            if response.status_code != 200:
                return response
            return Response(200, placeholders.restore(response.text, items, base, text))
        except _Failed as e:
            return e.response
        except Exception as e:  # nada deve escapar para a thread e deixar a janela esperando
            return Response(500, str(e))

    # ------------------------------------------------------------------ MyMemory
    @staticmethod
    def __mymemory(text: str, retries: int) -> Response:
        if len(text) > MYMEMORY_LIMIT:
            return Response(STATUS_TOO_LONG,
                            interface.text('Errors', 'A maximum of 500 characters is allowed.'))

        source, target = languages.source, languages.destination
        if not (source and source.google and target and target.google):
            return Response(404, interface.text('Errors', 'Language code not found!'))

        def code(language):
            return {'POR_BR': 'pt-BR'}.get(language.locale, google_code(language.google))

        resp = call_with_retry(ENGINE_MYMEMORY, 'GET', 'https://api.mymemory.translated.net/get', retries,
                               headers={'User-Agent': USER_AGENT},
                               params={'langpair': f'{code(source)}|{code(target)}', 'q': text})
        if resp.status_code != 200:
            return _final_error(resp)

        # o MyMemory responde HTTP 200 mesmo em erro; o aviso de cota viria no lugar da tradução
        try:
            data = resp.json()
            status = int(data.get('responseStatus') or 200)
            translated = (data.get('responseData') or {}).get('translatedText') or ''
        except (ValueError, TypeError, AttributeError):
            return Response(502, interface.text('Errors', 'Unexpected response from the translation service.'))

        if data.get('quotaFinished') or status == 429 or translated.startswith('MYMEMORY WARNING'):
            return Response(429, interface.text(
                'Errors', 'Too many requests (429). Wait a few minutes or choose another translator.'))
        if status != 200:
            return Response(status, str(data.get('responseDetails') or translated)[:300])
        if not translated:
            return Response(502, interface.text('Errors', 'Unexpected response from the translation service.'))
        return Response(200, html.unescape(translated))

    # ------------------------------------------------------------------ Google
    @staticmethod
    def __google(text: str, retries: int) -> Response:
        language = languages.destination

        if not (language and language.google):
            return Response(404, interface.text('Errors', 'Language code not found!'))

        target = google_code(language.google)
        headers = {'User-Agent': USER_AGENT}

        # 1) endpoint JSON (mais estável que raspar HTML)
        resp = call_with_retry(ENGINE_GOOGLE, 'GET', 'https://translate.googleapis.com/translate_a/single',
                               retries, headers=headers,
                               params={'client': 'gtx', 'sl': 'auto', 'tl': target, 'dt': 't', 'q': text})
        if resp.status_code == 200:
            try:
                data = resp.json()
                translated = ''.join(part[0] for part in data[0] if part and part[0])
                if translated:
                    return Response(200, translated)
            except (ValueError, IndexError, TypeError):
                pass
        elif resp.status_code not in (400, 403, 404):
            raise _Failed(_final_error(resp))

        # 2) fallback: versão mobile em HTML
        resp = call_with_retry(ENGINE_GOOGLE, 'GET', 'https://translate.google.com/m', retries, headers=headers,
                               params={'sl': 'auto', 'tl': target, 'q': text})
        if resp.status_code == 200:
            found = re.findall(r'(?s)class="(?:t0|result-container)">(.*?)<', resp.text)
            if found:
                return Response(200, html.unescape(found[0]))
            # HTTP 200 sem tradução: nunca devolver como sucesso (a mensagem viraria a "tradução")
            return Response(502, interface.text('Errors', 'Unexpected response from the translation service.'))
        return _final_error(resp)

    # ------------------------------------------------------------------ IA
    @staticmethod
    def _ai_model(engine: str) -> str:
        key = {ENGINE_GEMINI: 'gemini_model', ENGINE_OPENAI: 'openai_model', ENGINE_CLAUDE: 'claude_model'}[engine]
        return (config.value('api', key) or '').strip() or DEFAULT_MODELS[engine]

    def __ai(self, engine: str, text: str, retries: int) -> Response:
        lines = text.count('\n') + 1
        system = build_ai_prompt(config.value('translation', 'source'), config.value('translation', 'destination'),
                                 lines)
        model = self._ai_model(engine)

        if engine == ENGINE_GEMINI:
            key = config.value('api', 'gemini_key')
            url = f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
            kwargs = dict(headers={'x-goog-api-key': key, 'Content-Type': 'application/json'},
                          json={'systemInstruction': {'parts': [{'text': system}]},
                                'contents': [{'role': 'user', 'parts': [{'text': text}]}],
                                'generationConfig': {'temperature': 0.2}})
        elif engine == ENGINE_CLAUDE:
            url = 'https://api.anthropic.com/v1/messages'
            kwargs = dict(headers={'x-api-key': config.value('api', 'claude_key'),
                                   'anthropic-version': '2023-06-01', 'Content-Type': 'application/json'},
                          json={'model': model, 'max_tokens': 8192, 'system': system,
                                'messages': [{'role': 'user', 'content': text}]})
        else:  # OpenAI e servidores compatíveis (DeepSeek, Grok, Groq, OpenRouter, Ollama, LM Studio ...)
            base = (config.value('api', 'openai_url') or DEFAULT_OPENAI_URL).strip().rstrip('/')
            url = base + '/chat/completions'
            headers = {'Content-Type': 'application/json'}
            if config.value('api', 'openai_key'):
                headers['Authorization'] = 'Bearer ' + config.value('api', 'openai_key')
            kwargs = dict(headers=headers,
                          json={'model': model,
                                'messages': [{'role': 'system', 'content': system},
                                             {'role': 'user', 'content': text}]})

        resp = call_with_retry(engine, 'POST', url, retries, **kwargs)

        if resp.status_code in (401, 403):
            return Response(resp.status_code, interface.text('Errors', 'Invalid API key.'))
        if resp.status_code != 200:
            return _final_error(resp)

        try:
            return Response(200, self.parse_ai_response(engine, resp.json()))
        except (ValueError, KeyError, IndexError, TypeError):
            return Response(502, interface.text('Errors', 'Unexpected response from the translation service.'))

    @staticmethod
    def parse_ai_response(engine: str, data: dict) -> str:
        if engine == ENGINE_GEMINI:
            parts = data['candidates'][0]['content']['parts']
            result = ''.join(p.get('text', '') for p in parts)
        elif engine == ENGINE_CLAUDE:
            result = ''.join(b.get('text', '') for b in data['content'] if b.get('type') == 'text')
        else:
            result = data['choices'][0]['message']['content']
        result = result.strip()
        if result.startswith('```'):  # alguns modelos insistem em cercar a resposta
            result = re.sub(r'^```[a-zA-Z]*\n?|\n?```$', '', result).strip()
        if not result:
            raise ValueError('empty')
        return result


translator = Translator()
