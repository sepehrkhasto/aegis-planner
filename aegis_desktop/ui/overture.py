# SPDX-License-Identifier: GPL-3.0-or-later
"""«Overture»: the opening shown when the app starts. Phase 08 made it nothing but the brand background: the grid and a ring
of colour that runs through it (two rings, about a second and a half), then it melts into the sign-in room, which has the very
same grid (same cells) and brings the mark and the wordmark in itself. No film, no mark drawing, no captions.

The colour is the nine semantic hues turning once around the centre; the first hue differs on every launch. Skippable at any
moment (a quiet button, Enter, Space, Esc). With «reduce motion» only the still grid is shown, with the «ورود» button.
It never touches the vault.
"""
from __future__ import annotations

import math
import random

from PyQt6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import (QBrush, QColor, QCursor, QFont, QFontMetricsF, QGuiApplication, QKeyEvent, QLinearGradient, QPainter,
                         QPainterPath, QPen, QRadialGradient)
from PyQt6.QtWidgets import QPushButton, QWidget

from . import sfx, theme
from .brand import apex_path, display_font
from .grid_glow import GridGlow
from .semantic import HUES, _oklch
from .themes_data import _mix

SHOTS = (("rings", 0.0, 1.6),)
CUTS: tuple = ()                                            # one continuous take: nothing is hidden behind a cut
T_CTA = 1.6
T_TOTAL = 2.0

SKIP_CSS = """QPushButton{background:rgba(255,255,255,0.10);color:rgba(255,255,255,0.86);border:1px solid rgba(255,255,255,0.26);
border-radius:16px;padding:6px 18px;font-weight:600;font-size:12px;}
QPushButton:hover{background:rgba(255,255,255,0.20);border-color:rgba(255,255,255,0.7);color:#ffffff;}
QPushButton:pressed{background:rgba(255,255,255,0.30);}"""

LEAVE_S = 0.35
CELL = 26                                                   # the film's grid (a touch larger than the app's 22 px)
SLOGAN = "برنامه‌ات، فقط مال خودت"


def clamp(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def seg(t: float, a: float, b: float) -> float:
    return clamp((t - a) / (b - a))


def ease_out(x: float) -> float:
    return 1 - (1 - x) ** 3


def ease_in(x: float) -> float:
    return x * x * x


def ease_io(x: float) -> float:
    return x * x * (3 - 2 * x)


def ease_back(x: float) -> float:
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def shot_at(t: float) -> tuple[str, float, float]:
    for name, a, b in SHOTS:
        if a <= t < b:
            return name, a, b
    return ("end", T_CTA, T_TOTAL + 999.0)


def paint_wave(p: QPainter, W: int, H: int, c: QPointF, dt: float, life: float, speed_k: float, amp: float, band: float, base: float,
               quality: int, hue) -> None:
    """A ring of colour that runs outward through the brand grid: every cell on the front takes the hue of its direction (a
    slow turn of the whole wheel), then cools back to the line colour behind the front. ``hue(deg)`` returns a QColor.
    Shared by the opening film and the vault doors (the same light, the same cells)."""
    if dt <= 0 or dt > life + 0.3:
        return
    r = dt * W * speed_k
    fade = 1.0 - ease_io(seg(dt, life * 0.45, life))
    if fade <= 0.01:
        return
    cell = CELL
    step = 2 if quality == 0 else 1
    p.save()
    p.setPen(Qt.PenStyle.NoPen)
    y0 = max(0, int((c.y() - r - band * 2.5) // cell))
    y1 = int((c.y() + r + band * 2.5) // cell) + 1
    x0 = max(0, int((c.x() - r - band * 2.5) // cell))
    x1 = int((c.x() + r + band * 2.5) // cell) + 1
    for cy in range(y0, min(y1, H // cell + 1), step):
        py = cy * cell + cell / 2
        for cx in range(x0, min(x1, W // cell + 1), step):
            px = cx * cell + cell / 2
            d = math.hypot(px - c.x(), py - c.y())
            u = (d - r) / band
            if u > 2.2:
                continue
            k = math.exp(-(u * u)) if u > 0 else math.exp(-(u * u) / 3.2)        # sharp at the front, a long cool tail
            a = 0.56 * amp * k * fade
            if a < 0.012:
                continue
            col = hue(base + math.degrees(math.atan2(py - c.y(), px - c.x())) + dt * 70)
            col.setAlphaF(min(1.0, a))
            p.setBrush(col)
            p.drawRect(QRectF(cx * cell + 1, cy * cell + 1, cell - 1, cell - 1))
    p.restore()


class Overture(QWidget):
    entered = pyqtSignal()

    def __init__(self, parent=None, speed: float = 1.0, seed: int | None = None):
        super().__init__(parent)
        self.speed = speed
        self.seed = random.randrange(1 << 30) if seed is None else seed          # the colour ring starts at another hue each launch
        self.sound = False                                                        # set from the «overture_sound» preference
        self.quality = 2                                                          # 2 full · 1 no glow · 0 bare (wave on every 2nd cell)
        self._ema = 0.016
        self._slow = 0
        self._last = 0.0
        self._mx = self._my = 0.0
        self._pal: dict | None = None
        self._pal_key = ""
        self._leaving = False
        self._leave_clock = QElapsedTimer()
        self.t = 0.0
        self._fixed: float | None = None
        self._clock = QElapsedTimer()
        self._base = 0.0
        self._timer = QTimer(self, interval=16)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)
        self._hue_cache: dict[int, QColor] = {}
        self.grid = GridGlow(self, cell=CELL, active=lambda: not self._leaving)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAutoFillBackground(False)
        from .widgets import button
        self.skip_btn = QPushButton("رد کردن  ·  Esc", self)
        self.skip_btn.setStyleSheet(SKIP_CSS)
        self.skip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.skip_btn.setMinimumHeight(34)
        self.skip_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.skip_btn.clicked.connect(self._enter)
        self.go_btn = button("ورود به برنامه", "Primary", self._enter)
        self.go_btn.setParent(self)
        self.go_btn.setMinimumHeight(46)
        self.go_btn.setMinimumWidth(220)
        self.go_btn.hide()
        self._done = False

    @property
    def pal(self) -> dict:
        key = theme.THEME[0]
        if self._pal is None or key != self._pal_key:
            self._pal, self._pal_key = self._film_pal(key), key
            self._hue_cache = {}
        return self._pal

    @staticmethod
    def _film_pal(key: str) -> dict:
        """The film is always a night scene wearing the active theme's colours: a dark theme is used as it is, a day theme
        is turned into a dark base tinted with its accent."""
        t = theme.THEMES.get(key) or theme.THEMES[theme.SIGNATURE]
        pal = dict(t["pal"])
        if t["mode"] == "light":
            a = pal["accent"]
            bg = _mix("#050506", a, 0.09)
            pal.update(bg=bg, panel=_mix(bg, a, 0.10), panel2=_mix(bg, a, 0.18), line=_mix(bg, a, 0.28), edge=_mix(bg, a, 0.34),
                       soft=_mix(bg, a, 0.22), text="#f4f4f6", muted=_mix("#f4f4f6", bg, 0.42), accent=_mix(a, "#ffffff", 0.30),
                       accent2=_mix(pal["accent2"], "#ffffff", 0.40), hi=_mix(a, "#ffffff", 0.58), ink="#0a0a0c",
                       acc_text=_mix(a, "#ffffff", 0.55), danger="#ef6b73", warn="#e5a94a", ok="#5fcf9c")
        return pal

    # ------------------------------------------------------------ clock ---
    def start(self) -> None:
        from . import anim
        self._done = False
        if not anim.MOTION[0]:
            self.set_time(T_CTA + 3.0)
            return
        self._fixed = None
        self._base = 0.0
        self._leaving = False
        self._clock.start()
        self._timer.setInterval(self._frame_ms())
        self._timer.start()
        self.setFocus()
        if self.sound:
            sfx.play_film()

    def _frame_ms(self) -> int:
        scr = self.screen() or QGuiApplication.primaryScreen()
        rate = scr.refreshRate() if scr else 60.0
        rate = rate if 20.0 <= rate <= 400.0 else 60.0
        return max(8, int(1000.0 / min(rate, 120.0)))

    def stop(self) -> None:
        self._timer.stop()
        sfx.stop_film()

    def set_time(self, t: float) -> None:
        """Freeze the film at ``t`` seconds (reduce-motion shows the last frame; tests render single frames)."""
        self._timer.stop()
        self._fixed = t
        self.t = t
        self._sync_buttons()
        self.update()

    def _tick(self) -> None:
        now = self._clock.elapsed() / 1000.0
        dt = now - self._last
        self._last = now
        if 0 < dt < 0.5:                                                           # slow machine: drop effects, never frames
            self._ema += (dt - self._ema) * 0.1
            budget = self._timer.interval() / 1000.0
            self._slow = self._slow + 1 if self._ema > max(0.026, budget * 1.7) else 0
            if self._slow > 30 and self.quality > 0:
                self.quality -= 1
                self._slow, self._ema = 0, 0.016
        if self._fixed is None:
            self.t = self._base + now * self.speed
            pos = self.mapFromGlobal(QCursor.pos())
            tx = (pos.x() / max(1, self.width()) - 0.5) * 2 if self.rect().contains(pos) else 0.0
            ty = (pos.y() / max(1, self.height()) - 0.5) * 2 if self.rect().contains(pos) else 0.0
            self._mx += (max(-1.0, min(1.0, tx)) - self._mx) * 0.06
            self._my += (max(-1.0, min(1.0, ty)) - self._my) * 0.06
        if self._leaving and self._leave_clock.elapsed() / 1000.0 >= LEAVE_S:
            self._timer.stop()
            self._leaving = False
            self.entered.emit()
            return
        if self._fixed is None and not self._leaving and self.t >= T_CTA:       # nothing to wait for: melt into the sign-in room
            self._enter()
        self._sync_buttons()
        self.update()

    def _enter(self) -> None:
        if self._done:
            return
        self._done = True
        sfx.stop_film()
        if self._fixed is None and self._timer.isActive():                       # animated: flood of light, then hand over
            self._leaving = True
            self._leave_clock.start()
            return
        self._timer.stop()
        self.entered.emit()

    def _sync_buttons(self) -> None:
        show = self.t >= T_CTA and not self._leaving and self._fixed is not None
        if show != self.go_btn.isVisible():
            self.go_btn.setVisible(show)
            if show:
                self.go_btn.setFocus()
        self.skip_btn.setVisible(self.t < T_CTA and not self._leaving)

    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        if self._fixed is None and not self._timer.isActive() and not self._done:
            self._clock.start()
            self._timer.start()

    def hideEvent(self, e) -> None:  # noqa: N802
        self._timer.stop()
        sfx.stop_film()
        super().hideEvent(e)

    def keyPressEvent(self, e: QKeyEvent) -> None:  # noqa: N802
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space, Qt.Key.Key_Escape):
            self._enter()
            return
        super().keyPressEvent(e)

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        self.skip_btn.adjustSize()
        self.skip_btn.move(24, 22)
        self.go_btn.adjustSize()
        self.go_btn.move(int((self.width() - self.go_btn.width()) / 2), int(self.height() * 0.74))

    # --------------------------------------------------------- geometry ---
    @property
    def _f(self) -> float:
        return max(0.35, min(2.2, min(self.width() / 1280.0, self.height() / 800.0)))

    def _centre(self) -> QPointF:
        return QPointF(self.width() / 2, self.height() * 0.40)

    def _parallax(self) -> tuple[float, float]:
        """The mark and the lockup lean a few pixels toward the pointer; the grid stays still."""
        f = self._f
        return self._mx * -7 * f, self._my * -4 * f

    def C(self, name: str, a: float = 1.0) -> QColor:
        c = QColor(self.pal[name])
        c.setAlphaF(clamp(a))
        return c

    def _hue(self, deg: float, light: float = 0.74, chroma: float = 0.15) -> QColor:
        k = int(deg) % 360
        c = self._hue_cache.get(k)
        if c is None:
            c = self._hue_cache[k] = QColor(_oklch(light, chroma, float(k)))
        return QColor(c)

    # --------------------------------------------------------- painting ---
    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        t = self.t
        p.fillRect(self.rect(), self.C("bg"))
        self._paint_glow(p, t)
        p.save()
        p.setOpacity(ease_out(seg(t, 0.0, 0.9)))
        self.grid.paint(p, QRectF(self.rect()), self.pal)                     # lines + the cells the pointer is lighting
        p.restore()
        self._paint_wave(p, t, 0.10, 0.55, 1.0)                              # the ring of colour
        self._paint_wave(p, t, 0.55, 0.50, 0.65)                             # a softer second one behind it
        if self._leaving:
            self._paint_leave(p)

    def _paint_glow(self, p: QPainter, t: float) -> None:
        """One soft pool of the theme's accent behind the mark: the only static light in the frame."""
        if self.quality < 1:
            return
        c = self._centre()
        a = 0.10 * ease_out(seg(t, 0.1, 0.9))
        if a <= 0.004:
            return
        r = max(self.width(), self.height()) * 0.55
        g = QRadialGradient(c, r)
        c0, c1 = self.C("accent", a), self.C("accent", 0.0)
        g.setColorAt(0, c0)
        g.setColorAt(1, c1)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(c, r, r)

    def _paint_wave(self, p: QPainter, t: float, t0: float, speed_k: float, amp: float) -> None:
        dt = t - t0
        life = 1.0 if amp >= 1.0 else 0.9
        paint_wave(p, self.width(), self.height(), self._centre(), dt, life, speed_k, amp, 50.0 * self._f * (1.0 if amp >= 1.0 else 0.8),
                   self.seed % 360, self.quality, self._hue)

    def _paint_leave(self, p: QPainter) -> None:
        """«ورود»: the mark's light floods the frame and the film dissolves into the sign-in background."""
        k = clamp(self._leave_clock.elapsed() / 1000.0 / LEAVE_S)
        c = self._centre()
        r = max(self.width(), self.height()) * (0.12 + 1.2 * ease_in(k))
        g = QRadialGradient(c, r)
        g.setColorAt(0, self.C("hi", 0.55 * k))
        g.setColorAt(1, self.C("hi", 0.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(c, r, r)
        p.fillRect(self.rect(), self.C("bg", clamp((k - 0.4) / 0.6)))
