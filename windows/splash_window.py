# -*- coding: utf-8 -*-
"""
Splash screen animada com fundo 100% transparente no estilo S2MO (SKlauncher 4.0),
adaptada para o Sims 4 Translator (ícone, nome e pílula de versão).
"""

import math
import os
import threading
import time
from typing import Callable, Optional

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsBlurEffect,
    QGraphicsPixmapItem,
    QGraphicsScene,
    QWidget,
)

from utils import paths
from utils.constants import PORT_VERSION


def _bezier_coord(t: float, p1: float, p2: float) -> float:
    u = 1.0 - t
    return 3.0 * u * u * t * p1 + 3.0 * u * t * t * p2 + t * t * t


def _bezier_slope(t: float, p1: float, p2: float) -> float:
    u = 1.0 - t
    return 3.0 * u * u * p1 + 6.0 * u * t * (p2 - p1) + 3.0 * t * t * (1.0 - p2)


def cubic_bezier(x: float, x1: float = 0.22, y1: float = 1.0, x2: float = 0.36, y2: float = 1.0) -> float:
    """Resolve a curva cubic-bezier exatamente como na SplashWindow do S2MO."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0

    lo, hi, t = 0.0, 1.0, x
    for _ in range(8):
        xt = _bezier_coord(t, x1, x2) - x
        if abs(xt) < 1e-6:
            break
        dxdt = _bezier_slope(t, x1, x2)
        if abs(dxdt) < 1e-6:
            break
        nxt = t - xt / dxdt
        t = nxt if 0.0 <= nxt <= 1.0 else (lo + hi) * 0.5

    if abs(_bezier_coord(t, x1, x2) - x) > 1e-4:
        lo, hi = 0.0, 1.0
        for _ in range(16):
            t = (lo + hi) * 0.5
            if _bezier_coord(t, x1, x2) < x:
                lo = t
            else:
                hi = t

    return _bezier_coord(t, y1, y2)


def _clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def load_splash_pixmap() -> QPixmap:
    """Carrega o ícone do Sims 4 Translator em alta resolução."""
    candidates = [
        os.path.join(paths.app_dir(), 'resources', 'images', 'logo.png'),
        os.path.join(paths.app_dir(), 'packaging', 'sims4-translator-256.png'),
    ]
    for path in candidates:
        if os.path.exists(path):
            pm = QPixmap(path)
            if not pm.isNull():
                return pm
    return QPixmap(':/logo.ico')


def _render_blurred_shadow(pixmap: QPixmap, blur_radius: float = 12.0, pad: int = 28, alpha: int = 125) -> QPixmap:
    """Gera sombra difusa em coordenadas lógicas 1x alinhadas ao pixmap original."""
    if pixmap.isNull():
        return QPixmap()

    dpr = max(1.0, pixmap.devicePixelRatio())
    logical_w = int(math.ceil(pixmap.width() / dpr))
    logical_h = int(math.ceil(pixmap.height() / dpr))

    base_1x = QPixmap(logical_w, logical_h)
    base_1x.fill(Qt.transparent)
    bp = QPainter(base_1x)
    bp.setRenderHint(QPainter.SmoothPixmapTransform, True)
    bp.drawPixmap(0, 0, logical_w, logical_h, pixmap)
    bp.setCompositionMode(QPainter.CompositionMode_SourceIn)
    bp.fillRect(base_1x.rect(), QColor(6, 10, 22, alpha))
    bp.end()

    total_w = logical_w + pad * 2
    total_h = logical_h + pad * 2

    scene = QGraphicsScene()
    item = QGraphicsPixmapItem(base_1x)
    blur = QGraphicsBlurEffect()
    blur.setBlurRadius(blur_radius)
    item.setGraphicsEffect(blur)
    item.setPos(pad, pad)
    scene.addItem(item)
    scene.setSceneRect(0, 0, total_w, total_h)

    out = QImage(total_w, total_h, QImage.Format_ARGB32_Premultiplied)
    out.fill(0)
    sp = QPainter(out)
    sp.setRenderHint(QPainter.Antialiasing, True)
    scene.render(sp, QRectF(0, 0, total_w, total_h), QRectF(0, 0, total_w, total_h))
    sp.end()
    return QPixmap.fromImage(out)


class SplashWindow(QWidget):
    """Splash screen transparente animada idêntica à do S2MO para o Sims 4 Translator."""

    WINDOW_W = 680.0
    WINDOW_H = 260.0
    ICON_SIZE = 104.0
    GAP = 22.0
    SHADOW_PAD = 28.0

    # Linha do tempo exata do S2MO (segundos)
    T_ENTRY_END = 0.45
    T_SLIDE_START = 0.65
    T_SLIDE_END = 1.30
    T_HOLD_MIN_END = 2.50
    T_EXIT_DURATION = 0.55

    APP_TITLE = 'Sims 4 Translator'

    def __init__(
        self,
        init_fn: Optional[Callable[[], None]] = None,
        on_completed: Optional[Callable[[], None]] = None,
        version_text: Optional[str] = None,
        on_fade_start: Optional[Callable[[], None]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self._init_fn = init_fn
        self._on_completed = on_completed
        self._on_fade_start = on_fade_start
        self._fade_started = False
        self._version_text = version_text or f'v{PORT_VERSION}'

        self.setWindowTitle(self.APP_TITLE)
        self.setFixedSize(int(self.WINDOW_W), int(self.WINDOW_H))
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)

        self._t = 0.0
        self._start_mono: Optional[float] = None
        self._exit_start_sec: Optional[float] = None
        self._init_done = init_fn is None
        self._finished = False
        self._preview_mode = False

        self._icon_scale = 0.85
        self._icon_opacity = 0.0
        self._icon_dx = 0.0
        self._text_visible = False
        self._text_clip_x = 0.0
        self._text_dx = 0.0
        self._text_opacity = 0.0
        self._root_opacity = 1.0
        self._root_scale = 1.0

        self._title_font = QFont('Roboto')
        self._title_font.setPixelSize(31)
        self._title_font.setWeight(QFont.Bold)
        self._title_font.setLetterSpacing(QFont.AbsoluteSpacing, -0.3)

        self._pill_font = QFont('Roboto')
        self._pill_font.setPixelSize(12)
        self._pill_font.setWeight(QFont.DemiBold)
        self._pill_font.setLetterSpacing(QFont.AbsoluteSpacing, 0.4)

        fm_title = QFontMetricsF(self._title_font)
        fm_pill = QFontMetricsF(self._pill_font)
        self._title_rect_h = math.ceil(fm_title.height())
        self._title_w = math.ceil(fm_title.horizontalAdvance(self.APP_TITLE))
        self._pill_text_w = math.ceil(fm_pill.horizontalAdvance(self._version_text))
        self._pill_w = self._pill_text_w + 22.0
        self._pill_h = max(22.0, math.ceil(fm_pill.height()) + 6.0)
        self._pill_gap = 8.0

        self._text_w = float(max(self._title_w, self._pill_w)) + 8.0
        self._text_h = float(self._title_rect_h + self._pill_gap + self._pill_h)

        total_w = self.ICON_SIZE + self.GAP + self._text_w
        self._icon_start_left = (self.WINDOW_W - self.ICON_SIZE) / 2.0
        self._icon_end_left = (self.WINDOW_W - total_w) / 2.0
        self._slide_dx = self._icon_end_left - self._icon_start_left
        self._mask_left = self._icon_end_left + self.ICON_SIZE + self.GAP

        dpr = 2.0
        raw_pm = load_splash_pixmap()
        if not raw_pm.isNull():
            target_px = int(self.ICON_SIZE * dpr)
            self._icon_pm = raw_pm.scaled(target_px, target_px, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._icon_pm.setDevicePixelRatio(dpr)
            self._icon_shadow = _render_blurred_shadow(
                self._icon_pm, blur_radius=12.0, pad=int(self.SHADOW_PAD), alpha=125
            )
        else:
            self._icon_pm = QPixmap()
            self._icon_shadow = QPixmap()

        self._text_pm = self._build_text_pixmap(dpr=dpr)

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._on_tick)

        self.apply_frame(0.0)

    def _build_text_pixmap(self, dpr: float = 2.0) -> QPixmap:
        pad = int(self.SHADOW_PAD)
        w = int(math.ceil(self._text_w)) + pad * 2
        h = int(math.ceil(self._text_h)) + pad * 2

        fg = QPixmap(int(w * dpr), int(h * dpr))
        fg.setDevicePixelRatio(dpr)
        fg.fill(Qt.transparent)
        p = QPainter(fg)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.TextAntialiasing, True)

        # Sombra dura sutil + texto branco principal
        p.setFont(self._title_font)
        p.setPen(QColor(8, 12, 24, 180))
        p.drawText(QRectF(pad, pad + 1.5, self._text_w, self._title_rect_h), Qt.AlignLeft | Qt.AlignVCenter, self.APP_TITLE)

        p.setPen(QColor(255, 255, 255))
        p.drawText(QRectF(pad, pad, self._text_w, self._title_rect_h), Qt.AlignLeft | Qt.AlignVCenter, self.APP_TITLE)

        # Pílula de versão igual à do S2MO
        pill_y = pad + self._title_rect_h + self._pill_gap
        pill_rect = QRectF(pad + 1.0, pill_y, self._pill_w, self._pill_h)
        p.setBrush(QColor(10, 14, 26, 155))
        p.setPen(QPen(QColor(255, 255, 255, 75), 1.0))
        p.drawRoundedRect(pill_rect, self._pill_h / 2.0, self._pill_h / 2.0)

        p.setFont(self._pill_font)
        p.setPen(QColor(238, 244, 255))
        p.drawText(pill_rect, Qt.AlignCenter, self._version_text)
        p.end()

        glow = _render_blurred_shadow(fg, blur_radius=7.0, pad=0, alpha=215)

        combined = QPixmap(fg.size())
        combined.setDevicePixelRatio(dpr)
        combined.fill(Qt.transparent)
        cp = QPainter(combined)
        cp.setRenderHint(QPainter.Antialiasing, True)
        cp.setRenderHint(QPainter.SmoothPixmapTransform, True)
        if not glow.isNull():
            cp.drawPixmap(QRectF(0, 2.0, w, h), glow, QRectF(0, 0, glow.width(), glow.height()))
        cp.drawPixmap(0, 0, fg)
        cp.end()
        return combined

    def center_on_screen(self) -> None:
        screen = self.screen() or QApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.x() + int((geo.width() - self.WINDOW_W) / 2.0)
        y = geo.y() + int((geo.height() - self.WINDOW_H) / 2.0)
        self.move(x, y)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.center_on_screen()
        if not self._preview_mode and self._start_mono is None:
            self._start_mono = time.monotonic()
            if self._init_fn is not None and not self._init_done:
                def runner():
                    try:
                        self._init_fn()
                    finally:
                        self._init_done = True
                threading.Thread(target=runner, daemon=True).start()
            self._timer.start()

    def set_preview_time(self, t: float, exit_start: Optional[float] = 2.50) -> None:
        self._preview_mode = True
        self._timer.stop()
        self.apply_frame(t, exit_start)
        self.update()

    def _on_tick(self) -> None:
        if self._finished or self._start_mono is None:
            return
        t = time.monotonic() - self._start_mono

        if self._exit_start_sec is None and t >= self.T_HOLD_MIN_END and self._init_done:
            self._exit_start_sec = t
            if not self._fade_started:
                self._fade_started = True
                if self._on_fade_start is not None:
                    self._on_fade_start()
                    self.raise_()

        if self._exit_start_sec is not None and t >= self._exit_start_sec + self.T_EXIT_DURATION:
            self.apply_frame(self._exit_start_sec + self.T_EXIT_DURATION)
            self._finished = True
            self._timer.stop()
            self.update()
            if self._on_completed is not None:
                self._on_completed()
            self.close()
            return

        self.apply_frame(t)
        self.update()

    def apply_frame(self, t: float, exit_start_override: Optional[float] = None) -> None:
        """Atualiza transformações, opacidade e máscara para o instante t (segundos)."""
        self._t = t
        exit_start = exit_start_override if exit_start_override is not None else self._exit_start_sec

        if t <= self.T_ENTRY_END:
            u = _clamp(t / self.T_ENTRY_END)
            ease = cubic_bezier(u, 0.22, 1.0, 0.36, 1.0)
            self._icon_scale = 0.85 + 0.15 * ease
            self._icon_opacity = ease
            self._icon_dx = 0.0
            self._text_visible = False
            self._root_opacity = 1.0
            self._root_scale = 1.0
            return

        self._icon_scale = 1.0
        self._icon_opacity = 1.0

        if t < self.T_SLIDE_START:
            self._icon_dx = 0.0
            self._text_visible = False
            self._root_opacity = 1.0
            self._root_scale = 1.0
            return

        if t <= self.T_SLIDE_END:
            u = _clamp((t - self.T_SLIDE_START) / (self.T_SLIDE_END - self.T_SLIDE_START))
            p = cubic_bezier(u, 0.22, 1.0, 0.36, 1.0)
            self._icon_dx = self._slide_dx * p
            icon_right = self._icon_start_left + self._icon_dx + self.ICON_SIZE
            self._text_visible = True
            self._text_clip_x = max(0.0, (icon_right + self.GAP * p) - self._mask_left)
            self._text_dx = -self._text_w * (1.0 - p)
            self._text_opacity = _clamp(p / 0.45)
            self._root_opacity = 1.0
            self._root_scale = 1.0
            return

        self._icon_dx = self._slide_dx
        self._text_visible = True
        self._text_clip_x = 0.0
        self._text_dx = 0.0
        self._text_opacity = 1.0

        if exit_start is None or t <= exit_start:
            self._root_opacity = 1.0
            self._root_scale = 1.0
            return

        eu = _clamp((t - exit_start) / self.T_EXIT_DURATION)
        ep = cubic_bezier(eu, 0.22, 1.0, 0.36, 1.0)
        self._root_opacity = 1.0 - ep
        self._root_scale = 1.0 - 0.03 * ep

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        painter.setOpacity(self._root_opacity)
        cx, cy = self.WINDOW_W / 2.0, self.WINDOW_H / 2.0
        painter.translate(cx, cy)
        painter.scale(self._root_scale, self._root_scale)
        painter.translate(-cx, -cy)

        # Texto mascarado
        if self._text_visible and self._text_opacity > 0.0 and not self._text_pm.isNull():
            painter.save()
            mask_top = (self.WINDOW_H - self._text_h) / 2.0 - self.SHADOW_PAD
            mask_w = self._text_w + self.SHADOW_PAD * 2.0
            mask_h = self._text_h + self.SHADOW_PAD * 2.0
            clip_rect = QRectF(
                self._mask_left + self._text_clip_x,
                mask_top,
                max(0.0, mask_w - self._text_clip_x),
                mask_h,
            )
            path = QPainterPath()
            path.addRect(clip_rect)
            painter.setClipPath(path)
            painter.setOpacity(self._root_opacity * self._text_opacity)
            painter.drawPixmap(
                int(round(self._mask_left - self.SHADOW_PAD + self._text_dx)),
                int(round(mask_top)),
                self._text_pm,
            )
            painter.restore()

        # Ícone
        if self._icon_opacity > 0.0 and not self._icon_pm.isNull():
            painter.save()
            ix = self._icon_start_left + self._icon_dx
            iy = (self.WINDOW_H - self.ICON_SIZE) / 2.0
            icx = ix + self.ICON_SIZE / 2.0
            icy = iy + self.ICON_SIZE / 2.0
            painter.translate(icx, icy)
            painter.scale(self._icon_scale, self._icon_scale)
            painter.translate(-self.ICON_SIZE / 2.0, -self.ICON_SIZE / 2.0)
            painter.setOpacity(self._root_opacity * self._icon_opacity)
            if not self._icon_shadow.isNull():
                painter.drawPixmap(
                    QRectF(
                        -self.SHADOW_PAD,
                        -self.SHADOW_PAD + 3.0,
                        self._icon_shadow.width(),
                        self._icon_shadow.height(),
                    ),
                    self._icon_shadow,
                    QRectF(0, 0, self._icon_shadow.width(), self._icon_shadow.height()),
                )
            painter.drawPixmap(0, 0, self._icon_pm)
            painter.restore()

        painter.end()
