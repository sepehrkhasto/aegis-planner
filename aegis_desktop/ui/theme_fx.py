# SPDX-License-Identifier: GPL-3.0-or-later
"""The theme switch: the new theme opens as a circle from where it was chosen, and the edge of that circle is a band of
brand-grid cells, each lit in the hue of its direction (the same light as the opening ring and the vault doors).

A picture of the old look stays outside the circle; inside it the real, already restyled window shows through, so the
overlay never has to draw the new theme itself. About 0.7 s; with Reduce motion there is no animation at all.
"""
from __future__ import annotations

import math

from PyQt6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
from PyQt6.QtWidgets import QWidget

from .semantic import _oklch

MS = 720            # the whole reveal
CELL = 26           # = grid_glow / GridBackdrop cell: the band lines up with the brand grid
BAND = 46.0         # width of the lit band (px)


def _ease(t: float) -> float:
    """InOutCubic: a gentle start at the click, fast across the window, a soft landing at the far corner."""
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


class ThemeReveal(QWidget):
    def __init__(self, host: QWidget, old: QPixmap, origin: QPointF, dark: bool, ms: int = MS):
        super().__init__(host)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setGeometry(host.rect())
        self.old, self.c, self.dark, self.k = old, QPointF(origin), dark, 0.0
        w, h = max(1, host.width()), max(1, host.height())
        self.rmax = max(math.hypot(self.c.x() - x, self.c.y() - y) for x in (0, w) for y in (0, h)) + BAND * 1.5
        self.an = QVariantAnimation(self)
        self.an.setStartValue(0.0)
        self.an.setEndValue(1.0)
        self.an.setDuration(ms)
        self.an.setEasingCurve(QEasingCurve.Type.Linear)          # eased by hand: radius and light follow different curves
        self.an.valueChanged.connect(self._tick)
        self.an.finished.connect(self._end)

    def radius(self) -> float:
        return self.rmax * _ease(self.k)

    def _tick(self, v) -> None:
        self.k = float(v)
        self.update()

    def _end(self) -> None:
        self.hide()
        self.old = None                                        # a full-window picture: free it now, not at deferred delete
        self.deleteLater()

    def paintEvent(self, _e) -> None:  # noqa: N802
        if self.old is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self.radius()
        # 1. the old look, everywhere outside the circle
        outside = QPainterPath()
        outside.addRect(QRectF(self.rect()))
        hole = QPainterPath()
        hole.addEllipse(self.c, r, r)
        p.save()
        p.setClipPath(outside.subtracted(hole))
        p.drawPixmap(0, 0, self.old)
        p.restore()
        # 2. the band of lit grid cells riding the edge
        light = 1.0 - max(0.0, (self.k - 0.72) / 0.28)            # the band fades out as it leaves the window
        if light <= 0.01 or r <= 1:
            return
        L, C = (0.74, 0.19) if self.dark else (0.66, 0.18)
        turn = self.k * 140.0
        p.setPen(Qt.PenStyle.NoPen)
        reach = BAND * 2.2
        x0 = max(0, int((self.c.x() - r - reach) // CELL))
        x1 = min(self.width() // CELL + 1, int((self.c.x() + r + reach) // CELL) + 1)
        y0 = max(0, int((self.c.y() - r - reach) // CELL))
        y1 = min(self.height() // CELL + 1, int((self.c.y() + r + reach) // CELL) + 1)
        inner = max(0.0, r - reach)
        for gy in range(y0, y1):
            py = gy * CELL + CELL / 2
            for gx in range(x0, x1):
                px = gx * CELL + CELL / 2
                d = math.hypot(px - self.c.x(), py - self.c.y())
                if d < inner or d > r + reach:
                    continue
                u = (d - r) / BAND
                a = math.exp(-u * u) if u > 0 else math.exp(-(u * u) / 2.6)      # crisp ahead of the edge, a short tail behind
                a *= 0.62 * light
                if a < 0.02:
                    continue
                # the wheel runs 2.4x round the edge, so even a reveal from a corner (a quarter turn) shows most hues;
                # each cell keeps a small tint of its own, like the live grid's random colours
                jitter = ((gx * 73856093 ^ gy * 19349663) % 41) - 20
                hue = math.degrees(math.atan2(py - self.c.y(), px - self.c.x())) * 2.4 + turn + jitter
                col = _oklch(L, C, hue % 360)
                col.setAlphaF(min(1.0, a))
                p.setBrush(col)
                p.drawRect(QRectF(gx * CELL + 1, gy * CELL + 1, CELL - 1, CELL - 1))
        # 3. a hairline of light exactly on the edge
        rim = QColor(255, 255, 255) if self.dark else QColor(20, 20, 28)
        rim.setAlphaF(0.22 * light)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(rim, 1.2))
        p.drawEllipse(self.c, r, r)


def reveal(host: QWidget, old: QPixmap, origin: QPointF, dark: bool, ms: int = MS) -> ThemeReveal:
    """Start a reveal on ``host`` (any running one is replaced: ``old`` should be grabbed with it still on screen)."""
    prev = getattr(host, "_theme_reveal", None)
    if prev is not None:
        try:
            prev.an.stop()
            prev.hide()
            prev.old = None
            prev.deleteLater()
        except RuntimeError:
            pass
    x = host._theme_reveal = ThemeReveal(host, old, origin, dark, ms)
    x.show()
    x.raise_()
    x.an.start()
    return x
