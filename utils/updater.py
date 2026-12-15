# -*- coding: utf-8 -*-
"""
Verificador e aplicador de atualizações automáticas via GitHub Releases
para Linux (AppImage / portátil) e Windows (.zip / .exe), no padrão do Updater do S2MO.
"""

from dataclasses import dataclass, field
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from typing import Callable, List, Optional, Tuple

import requests

from singletons.config import config
from utils.constants import GITHUB_REPO, PORT_VERSION


@dataclass(frozen=True)
class ReleaseAsset:
    name: str
    url: str
    size: int = 0


@dataclass(frozen=True)
class ReleaseInfo:
    tag_name: str
    title: str
    body: str
    html_url: str
    prerelease: bool
    parsed_version: Optional[Tuple[int, int, int, int]]
    assets: List[ReleaseAsset] = field(default_factory=list)


@dataclass(frozen=True)
class UpdateCheckResult:
    has_release: bool
    is_update_available: bool
    release: Optional[ReleaseInfo] = None
    error_message: Optional[str] = None


def parse_version(raw: Optional[str]) -> Optional[Tuple[int, int, int, int]]:
    """
    Normaliza versões como '1.4-port.2', 'v1.4-port.10', '1.5.0', 'v2.0'.
    Retorna tupla comparável (major, minor, patch, port).
    """
    if not raw:
        return None
    m = re.search(r'(\d+)\.(\d+)(?:\.(\d+))?(?:[-_. ]*port[-_. ]*(\d+))?', raw, re.IGNORECASE)
    if not m:
        return None
    maj = int(m.group(1))
    min_ = int(m.group(2))
    pat = int(m.group(3)) if m.group(3) else 0
    port = int(m.group(4)) if m.group(4) else 0
    return (maj, min_, pat, port)


def configured_repo() -> str:
    env_repo = (os.environ.get('SIMS4_TRANSLATOR_UPDATE_REPO') or '').strip()
    if env_repo and '/' in env_repo:
        return env_repo
    cfg_repo = (config.value('updates', 'repo') or '').strip()
    if cfg_repo and '/' in cfg_repo:
        return cfg_repo
    return GITHUB_REPO


def releases_page_url(repo: Optional[str] = None) -> str:
    r = repo or configured_repo()
    return f'https://github.com/{r}/releases'


def current_appimage_path() -> Optional[str]:
    p = os.environ.get('APPIMAGE', '').strip()
    return p if p and os.path.isfile(p) else None


def is_source_run() -> bool:
    """True quando executado direto do código-fonte (sem AppImage nem PyInstaller)."""
    if current_appimage_path() is not None:
        return False
    return not getattr(sys, 'frozen', False)


def _headers() -> dict:
    return {
        'User-Agent': f'Sims4Translator/{PORT_VERSION}',
        'Accept': 'application/vnd.github+json',
    }


def _parse_release(data: dict, fallback_url: str) -> Optional[ReleaseInfo]:
    if not isinstance(data, dict):
        return None
    tag = str(data.get('tag_name') or '')
    name = str(data.get('name') or '')
    body = str(data.get('body') or '')
    html_url = str(data.get('html_url') or fallback_url)
    pre = bool(data.get('prerelease'))

    assets: List[ReleaseAsset] = []
    for a in data.get('assets') or []:
        if not isinstance(a, dict):
            continue
        aname = str(a.get('name') or '')
        aurl = str(a.get('browser_download_url') or '')
        try:
            asize = int(a.get('size') or 0)
        except (TypeError, ValueError):
            asize = 0
        if aname and aurl:
            assets.append(ReleaseAsset(aname, aurl, asize))

    ver = parse_version(tag) or parse_version(name)
    return ReleaseInfo(
        tag_name=tag,
        title=name.strip() or tag,
        body=body,
        html_url=html_url,
        prerelease=pre,
        parsed_version=ver,
        assets=assets,
    )


def check_for_updates(repo: Optional[str] = None, timeout: int = 20) -> UpdateCheckResult:
    """Consulta o GitHub Releases e compara com PORT_VERSION."""
    target_repo = repo or configured_repo()
    page_url = releases_page_url(target_repo)
    latest_url = f'https://api.github.com/repos/{target_repo}/releases/latest'
    list_url = f'https://api.github.com/repos/{target_repo}/releases?per_page=10'

    try:
        rel: Optional[ReleaseInfo] = None
        resp = requests.get(latest_url, headers=_headers(), timeout=timeout)
        if resp.status_code == 200:
            rel = _parse_release(resp.json(), page_url)
        elif resp.status_code != 404:
            resp.raise_for_status()

        if rel is None:
            resp2 = requests.get(list_url, headers=_headers(), timeout=timeout)
            if resp2.status_code == 404:
                return UpdateCheckResult(False, False, None)
            resp2.raise_for_status()
            items = resp2.json()
            if isinstance(items, list):
                for entry in items:
                    if isinstance(entry, dict) and not entry.get('draft'):
                        rel = _parse_release(entry, page_url)
                        if rel is not None:
                            break

        if rel is None:
            return UpdateCheckResult(False, False, None)

        cur_ver = parse_version(PORT_VERSION) or (0, 0, 0, 0)
        if rel.parsed_version is not None:
            newer = rel.parsed_version > cur_ver
        else:
            newer = rel.tag_name.lstrip('vV') != PORT_VERSION

        return UpdateCheckResult(True, newer, rel)
    except Exception as exc:
        return UpdateCheckResult(False, False, None, str(exc))


def select_platform_asset(
    release: ReleaseInfo,
    platform_name: Optional[str] = None,
    appimage: Optional[str] = None,
    prefer_linux_zip: Optional[bool] = None,
) -> Optional[ReleaseAsset]:
    """Escolhe o artefato compatível do release para AppImage, Linux .zip ou Windows .zip."""
    plat = platform_name or sys.platform
    has_appimage = bool(appimage) if appimage is not None else (current_appimage_path() is not None)
    if prefer_linux_zip is None:
        prefer_linux_zip = bool(
            platform_name is None
            and appimage is None
            and not has_appimage
            and getattr(sys, 'frozen', False)
            and plat.startswith('linux')
        )

    if has_appimage:
        for a in release.assets:
            low = a.name.lower()
            if low.endswith('.appimage') and ('x86_64' in low or 'amd64' in low):
                return a
        for a in release.assets:
            if a.name.lower().endswith('.appimage'):
                return a
        return None

    if plat == 'win32':
        for a in release.assets:
            low = a.name.lower()
            if low.endswith('.zip') and 'win' in low:
                return a
        return None

    if plat.startswith('linux'):
        if prefer_linux_zip:
            for a in release.assets:
                low = a.name.lower()
                if low.endswith('.zip') and 'linux' in low:
                    return a
        for a in release.assets:
            low = a.name.lower()
            if low.endswith('.appimage'):
                return a
        for a in release.assets:
            low = a.name.lower()
            if low.endswith('.zip') and 'linux' in low:
                return a
    return None


def download_file(
    url: str,
    dest_path: str,
    expected_size: int = 0,
    on_progress: Optional[Callable[[int], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
    timeout: int = 60,
) -> None:
    with requests.get(url, headers={'User-Agent': f'Sims4Translator/{PORT_VERSION}'}, stream=True, timeout=timeout) as resp:
        resp.raise_for_status()
        try:
            total = int(resp.headers.get('Content-Length') or expected_size or 0)
        except ValueError:
            total = expected_size or 0

        downloaded = 0
        last_pct = -1
        with open(dest_path, 'wb') as fp:
            for chunk in resp.iter_content(chunk_size=65536):
                if is_cancelled and is_cancelled():
                    raise InterruptedError('Cancelled')
                if not chunk:
                    continue
                fp.write(chunk)
                downloaded += len(chunk)
                if total > 0 and on_progress is not None:
                    pct = max(0, min(100, int(downloaded * 100 / total)))
                    if pct != last_pct:
                        last_pct = pct
                        on_progress(pct)


def download_and_apply(
    asset: ReleaseAsset,
    shutdown_app: Callable[[], None],
    on_progress: Optional[Callable[[int], None]] = None,
    on_status: Optional[Callable[[str], None]] = None,
    is_cancelled: Optional[Callable[[], bool]] = None,
) -> bool:
    appimage = current_appimage_path()
    if appimage:
        return _apply_appimage(appimage, asset, shutdown_app, on_progress, on_status, is_cancelled)
    if sys.platform == 'win32' and getattr(sys, 'frozen', False):
        return _apply_windows_zip(asset, shutdown_app, on_progress, on_status, is_cancelled)
    if sys.platform.startswith('linux') and getattr(sys, 'frozen', False) and asset.name.lower().endswith('.zip'):
        return _apply_linux_zip(asset, shutdown_app, on_progress, on_status, is_cancelled)
    return False


def _apply_appimage(
    appimage_path: str,
    asset: ReleaseAsset,
    shutdown_app: Callable[[], None],
    on_progress: Optional[Callable[[int], None]],
    on_status: Optional[Callable[[str], None]],
    is_cancelled: Optional[Callable[[], bool]],
) -> bool:
    target_dir = os.path.dirname(appimage_path)
    tmp_path = os.path.join(target_dir, os.path.basename(appimage_path) + '.update.tmp')
    try:
        download_file(asset.url, tmp_path, asset.size, on_progress, is_cancelled)
        if not os.path.isfile(tmp_path) or os.path.getsize(tmp_path) < 1_000_000:
            raise ValueError('Invalid AppImage download.')
        with open(tmp_path, 'rb') as fp:
            if fp.read(4) != b'\x7fELF':
                raise ValueError('Downloaded file is not a valid AppImage binary.')
        os.chmod(tmp_path, 0o755)
        if on_status:
            on_status('applying')
        os.replace(tmp_path, appimage_path)

        env = dict(os.environ)
        for var in ('APPIMAGE', 'APPDIR', 'ARGV0', 'OWD'):
            env.pop(var, None)
        subprocess.Popen([appimage_path], cwd=target_dir, env=env, start_new_session=True)
        shutdown_app()
        return True
    except Exception:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        raise


def _apply_windows_zip(
    asset: ReleaseAsset,
    shutdown_app: Callable[[], None],
    on_progress: Optional[Callable[[int], None]],
    on_status: Optional[Callable[[str], None]],
    is_cancelled: Optional[Callable[[], bool]],
) -> bool:
    temp_root = tempfile.mkdtemp(prefix='s4tr-upd-')
    zip_path = os.path.join(temp_root, 'update.zip')
    extract_dir = os.path.join(temp_root, 'extract')

    download_file(asset.url, zip_path, asset.size, on_progress, is_cancelled)
    if on_status:
        on_status('applying')
    with zipfile.ZipFile(zip_path, 'r') as zf:
        zf.extractall(extract_dir)

    exe_found = None
    for root, _, files in os.walk(extract_dir):
        for fn in files:
            if fn.lower() == 'thesims4translator.exe':
                exe_found = os.path.join(root, fn)
                break
        if exe_found:
            break
    if not exe_found:
        raise ValueError('TheSims4Translator.exe not found inside update archive.')

    src_bin = os.path.dirname(exe_found)
    target_bin = os.path.dirname(os.path.abspath(sys.executable)).rstrip('\\/')
    exe_target = os.path.join(target_bin, os.path.basename(exe_found))
    pid = os.getpid()

    script_path = os.path.join(temp_root, 'apply.cmd')
    cmd = (
        '@echo off\r\n'
        'setlocal\r\n'
        f'powershell -NoProfile -Command "Wait-Process -Id {pid} -ErrorAction SilentlyContinue" >nul 2>&1\r\n'
        'timeout /t 1 /nobreak >nul\r\n'
        f'robocopy "{src_bin}" "{target_bin}" /E /IS /IT /NFL /NDL /NJH /NJS /NC /NS >nul\r\n'
        f'start "" "{exe_target}"\r\n'
        f'rd /s /q "{temp_root}" >nul 2>&1\r\n'
    )
    with open(script_path, 'w', encoding='utf-8') as fp:
        fp.write(cmd)

    creationflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    subprocess.Popen(['cmd.exe', '/c', script_path], cwd=temp_root, creationflags=creationflags)
    shutdown_app()
    return True


def _apply_linux_zip(
    asset: ReleaseAsset,
    shutdown_app: Callable[[], None],
    on_progress: Optional[Callable[[int], None]],
    on_status: Optional[Callable[[str], None]],
    is_cancelled: Optional[Callable[[], bool]],
) -> bool:
    temp_root = tempfile.mkdtemp(prefix='s4tr-upd-')
    zip_path = os.path.join(temp_root, 'update.zip')
    extract_dir = os.path.join(temp_root, 'extract')

    download_file(asset.url, zip_path, asset.size, on_progress, is_cancelled)
    if on_status:
        on_status('applying')
    with zipfile.ZipFile(zip_path, 'r') as zf:
        zf.extractall(extract_dir)

    exe_found = None
    for root, _, files in os.walk(extract_dir):
        for fn in files:
            if fn == 'TheSims4Translator':
                cand = os.path.join(root, fn)
                if os.path.isfile(cand):
                    exe_found = cand
                    break
        if exe_found:
            break
    if not exe_found:
        raise ValueError('TheSims4Translator binary not found inside Linux update archive.')

    src_bin = os.path.dirname(exe_found)
    target_bin = os.path.dirname(os.path.abspath(sys.executable))
    exe_target = os.path.join(target_bin, os.path.basename(exe_found))
    pid = os.getpid()

    apply_sh = (
        'pid="$1"; src="$2"; dst="$3"; exe="$4"; tmp="$5"\n'
        'i=0\n'
        'while kill -0 "$pid" 2>/dev/null && [ "$i" -lt 60 ]; do\n'
        '    sleep 0.25\n'
        '    i=$((i + 1))\n'
        'done\n'
        'cp -a "$src"/. "$dst"/\n'
        'chmod +x "$exe" 2>/dev/null || true\n'
        '[ -f "$dst/Ts4Transcrypt" ] && chmod +x "$dst/Ts4Transcrypt" 2>/dev/null || true\n'
        '[ -f "$dst/ts4transcrypt.sh" ] && chmod +x "$dst/ts4transcrypt.sh" 2>/dev/null || true\n'
        'rm -rf "$tmp"\n'
        'nohup "$exe" >/dev/null 2>&1 &\n'
    )
    subprocess.Popen(
        ['/bin/sh', '-c', apply_sh, 's4tr-updater', str(pid), src_bin, target_bin, exe_target, temp_root],
        cwd=target_bin,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    shutdown_app()
    return True
