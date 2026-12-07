# SPDX-License-Identifier: GPL-3.0-or-later
"""The sign-in scene: a breathing golden-white halo behind the Aegis mark and a padlock that closes as you type.

* ``GlowMark``  - BrandMark with a slow "breathing" radial glow (only animates while visible, static when motion is off).
* ``LockGlyph`` - a small padlock: shackle open when the field is empty, easing shut as the password grows; a gentle
                  glow appears once it is closed (long enough). ``set_level(0..1)`` drives it.
"""
from __future__ import annotations

import math

from PyQt6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QRadialGradient
from PyQt6.QtWidgets import QVBoxLayout, QWidget

from .anim import MOTION
from .fx_widgets import _fpal
from .parallax import Follower
from .premium import BrandMark, mix
from .theme import rr
from .tokens import MS_LARGE, MS_MICRO, MS_PANEL  # noqa: F401  (motion language, Phase 05)


class GlowMark(QWidget):
    PAD = 46

    def __init__(self, size: int = 64, parent=None):
        super().__init__(parent)
        self.size_ = size
        self.setFixedSize(size + 2 * self.PAD, size + 2 * self.PAD)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.mark = BrandMark(size)
        lay.addWidget(self.mark, 0, Qt.AlignmentFlag.AlignCenter)
        self.follow = Follower(self)                          # the mark and its halo sit at different depths
        self._lay = lay
        self.t = 0.5
        self.boost = 0.0                                       # extra flash (e.g. on success), 0..1
        self.an = QVariantAnimation(self)
        self.an.setStartValue(0.0)
        self.an.setEndValue(1.0)
        self.an.setDuration(3200)
        self.an.setLoopCount(-1)
        self.an.valueChanged.connect(self._tick)
        self._flash = QVariantAnimation(self)
        self._flash.setStartValue(1.0)
        self._flash.setEndValue(0.0)
        self._flash.setDuration(900)
        self._flash.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._flash.valueChanged.connect(self._fl)

    def _tick(self, v) -> None:
        self.t = 0.5 - 0.5 * math.cos(float(v) * 2 * math.pi)
        if self.follow.step():
            dx, dy = int(round(self.follow.x * 6)), int(round(self.follow.y * 5))
            self._lay.setContentsMargins(max(0, dx) * 2, max(0, dy) * 2, max(0, -dx) * 2, max(0, -dy) * 2)   # the mark itself moves
        self.update()

    def _fl(self, v) -> None:
        self.boost = float(v)
        self.update()

    def flash(self) -> None:
        """A one-off bright pulse (successful unlock)."""
        if MOTION[0]:
            self._flash.stop()
            self._flash.start()

    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        if MOTION[0]:
            self.an.start()

    def hideEvent(self, e) -> None:  # noqa: N802
        self.an.stop()
        super().hideEvent(e)

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        c = QPointF(self.width() / 2 - self.follow.x * 9, self.height() / 2 - self.follow.y * 7)      # the halo drifts the other way
        base = QColor(pal["accent"])
        a = 0.26 + 0.20 * self.t + 0.5 * self.boost
        rad = self.size_ * (0.95 + 0.20 * self.t + 0.5 * self.boost)
        g = QRadialGradient(c, rad)
        for pos, k in ((0.0, a), (0.45, a * 0.42), (1.0, 0.0)):
            col = QColor(base)
            col.setAlphaF(max(0.0, min(1.0, k)))
            g.setColorAt(pos, col)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(c, rad, rad)


class LockGlyph(QWidget):
    """The sign-in lock (Phase 09): a small glass tile with a hairline shackle that closes with ``level`` (0 = open, 1 = shut),
    a keyhole that lights in the brand colour as it closes, and a soft ring of colour once it is shut."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(64, 64)
        self.level, self._goal = 0.0, 0.0
        self.an = QVariantAnimation(self)
        self.an.setDuration(MS_PANEL)
        self.an.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.an.valueChanged.connect(self._set)

    def _set(self, v) -> None:
        self.level = float(v)
        self.update()

    def set_level(self, k: float) -> None:
        k = max(0.0, min(1.0, k))
        if abs(k - self._goal) < 1e-3:
            return
        self._goal = k
        if not MOTION[0] or not self.isVisible():
            self.level = k
            self.update()
            return
        self.an.stop()
        self.an.setStartValue(self.level)
        self.an.setEndValue(k)
        self.an.start()

    def paintEvent(self, _e) -> None:  # noqa: N802
        from PyQt6.QtGui import QLinearGradient, QRadialGradient
        pal = _fpal(self)
        k = self.level
        w, h = self.width(), self.height()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        acc = QColor(pal["accent"])
        tone = mix(QColor(pal["muted"]), acc, k)
        if k > 0.02:                                                   # the halo that comes with a shut lock
            g = QRadialGradient(QPointF(w / 2, h / 2), w * 0.62)
            c0 = QColor(acc); c0.setAlphaF(0.30 * k)
            g.setColorAt(0.0, c0)
            g.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(g)
            p.drawRect(QRectF(0, 0, w, h))
        tile = QRectF(10, 12, w - 20, h - 20)                          # the glass tile
        edge = mix(QColor(pal["line"]), acc, 0.15 + 0.5 * k)
        fill = QLinearGradient(tile.topLeft(), tile.bottomLeft())
        top = QColor(pal["panel2"]); top.setAlphaF(0.95)
        bot = QColor(pal["panel"]); bot.setAlphaF(0.85)
        fill.setColorAt(0.0, mix(top, QColor(pal["hi"]), 0.10))
        fill.setColorAt(1.0, bot)
        p.setPen(QPen(edge, 1.0))
        p.setBrush(fill)
        p.drawRoundedRect(tile, rr(12), rr(12))
        hl = QColor(255, 255, 255, 46 if QColor(pal["bg"]).lightness() < 128 else 130)     # the 1 px light on the glass edge
        p.setPen(QPen(hl, 1.0))
        p.drawLine(QPointF(tile.left() + 10, tile.top() + 1), QPointF(tile.right() - 10, tile.top() + 1))
        # the shackle: one hairline arc; its right leg lifts and the arc swings aside while it is open
        lift = (1.0 - k) * 7.0
        sw = tile.width() * 0.46
        lx, rx = w / 2 - sw / 2, w / 2 + sw / 2
        arc_top = 2.5 - (1.0 - k) * 1.0
        path = QPainterPath()
        path.moveTo(lx, tile.top() + 1)
        path.lineTo(lx, arc_top + sw / 2)
        path.arcTo(QRectF(lx, arc_top - lift * 0.15, sw, sw), 180, -180)
        path.lineTo(rx, tile.top() + 1 - lift)
        pen = QPen(tone, 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        c = tile.center() + QPointF(0, 1)                              # the keyhole
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(tone)
        p.drawEllipse(c - QPointF(0, 2.5), 3.4, 3.4)
        p.drawRoundedRect(QRectF(c.x() - 1.3, c.y() - 1.5, 2.6, 7.5), 1.2, 1.2)
