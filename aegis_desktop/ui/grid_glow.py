# SPDX-License-Identifier: GPL-3.0-or-later
"""The interactive grid: a faint square grid that dissolves toward its edges; the cells under the pointer light up in the
whole colour wheel (a new random colour each time a cell goes on) and fade out again (pattern studied on GitHub's product pages - adapted, nothing copied).

Rules (docs/design/REDESIGN_PROGRESS.md, Phase 06 · interactive grid):
* only on *open* surfaces - the sign-in screen, empty states, the Today hero, the focus room - never behind dense content;
* static it must still look finished: the grid alone, faded by a radial mask (no colour without the pointer);
* one application-wide event filter and one shared clock; the clock runs only while some cell is still lit;
* Reduce motion: the grid stays, the lighting is off.

Use: ``self.grid = GridGlow(host)`` and call ``self.grid.paint(painter, rect)`` from the host's paint event (under the content).
"""
from __future__ import annotations

import random
import time
import weakref

from PyQt6.QtCore import QEvent, QObject, QPointF, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QCursor, QPainter, QPixmap, QRadialGradient
from PyQt6.QtWidgets import QApplication, QWidget

from .anim import MOTION
from .fx_widgets import _fpal
from .semantic import _oklch

FADE_S = 0.75                                    # seconds a lit cell takes to go dark again


def _dark(pal: dict) -> bool:
    return QColor(pal["bg"]).lightness() < 128


class _Hub(QObject):
    """One event filter for the whole app (pointer moves) and one clock for every grid (fading)."""

    def __init__(self):
        super().__init__()
        self.grids: "weakref.WeakSet[GridGlow]" = weakref.WeakSet()
        self.clock = QTimer(self)
        self.clock.setInterval(33)
        self.clock.timeout.connect(self._tick)
        self._last = time.monotonic()
        QApplication.instance().installEventFilter(self)

    def eventFilter(self, obj, e) -> bool:  # noqa: N802
        if e.type() == QEvent.Type.MouseMove and MOTION[0] and self.grids:
            pos = QCursor.pos()
            lit = False
            for g in list(self.grids):
                lit = g._pointer(pos) or lit
            if lit and not self.clock.isActive():
                self._last = time.monotonic()
                self.clock.start()
        return False

    def _tick(self) -> None:
        now = time.monotonic()
        dt_ = now - self._last
        self._last = now
        busy = False
        for g in list(self.grids):
            busy = g._decay(dt_) or busy
        if not busy:
            self.clock.stop()


_HUB: list[_Hub] = []


def _hub() -> _Hub:
    if not _HUB:
        _HUB.append(_Hub())
    return _HUB[0]


class GridGlow:
    """Grid + pointer light for one host widget (the widget whose paint event calls :meth:`paint`).

    ``active`` - optional callable; while it returns False the grid neither tracks nor paints (e.g. a list with items).
    ``mask``   - "radial" (fades from the centre) or "corner" (strongest at the start-top corner, for the hero)."""

    def __init__(self, host: QWidget, cell: int = 22, active=None, mask: str = "radial", strength: float = 1.0):
        self.host = host
        self.cell = cell
        self.active = active or (lambda: True)
        self.mask = mask
        self.strength = strength
        self.cells: dict[tuple[int, int], float] = {}
        self.tint: dict[tuple[int, int], tuple[float, float, float]] = {}      # (hue, lightness, chroma) of a lit cell: random each time
        self._prev: QPointF | None = None
        self._cache: tuple | None = None
        self._pm: QPixmap | None = None
        _hub().grids.add(self)

    # ---------------------------------------------------------------------------------------- tracking ---
    def _pointer(self, gpos) -> bool:
        h = self.host
        try:
            if not h.isVisible() or not self.active():
                self._prev = None
                return False
        except RuntimeError:                      # the host was deleted
            return False
        p = QPointF(h.mapFromGlobal(gpos))
        if not QRectF(h.rect()).contains(p):
            self._prev = None
            return False
        a = self._prev or p
        self._prev = p
        steps = max(1, int(max(abs(p.x() - a.x()), abs(p.y() - a.y())) / (self.cell * 0.5)))
        dirty = QRect()
        for i in range(steps + 1):                # light the whole path, not only where the event landed
            q = a + (p - a) * (i / steps)
            cx, cy = int(q.x() // self.cell), int(q.y() // self.cell)
            for dx, dy, e in ((0, 0, 1.0), (1, 0, .32), (-1, 0, .32), (0, 1, .32), (0, -1, .32)):
                k = (cx + dx, cy + dy)
                if self.cells.get(k, 0.0) < e:
                    if k not in self.cells:                       # a cell that goes on gets a new random colour from the whole wheel
                        self.tint[k] = (random.random() * 360.0, random.uniform(-0.03, 0.05), random.uniform(-0.02, 0.07))
                    self.cells[k] = e
                    dirty = dirty.united(self._cell_rect(k))
        if not dirty.isNull():
            h.update(dirty.adjusted(-1, -1, 1, 1))
        return True

    def _decay(self, dt_: float) -> bool:
        if not self.cells:
            return False
        step = dt_ / FADE_S
        dirty = QRect()
        for k in list(self.cells):
            v = self.cells[k] - step
            dirty = dirty.united(self._cell_rect(k))
            if v <= 0.0:
                del self.cells[k]
                self.tint.pop(k, None)
            else:
                self.cells[k] = v
        try:
            if not dirty.isNull():
                self.host.update(dirty.adjusted(-1, -1, 1, 1))
        except RuntimeError:
            self.cells.clear()
            self.tint.clear()
            return False
        return bool(self.cells)

    def _cell_rect(self, k: tuple[int, int]) -> QRect:
        c = self.cell
        return QRect(k[0] * c, k[1] * c, c + 1, c + 1)

    # ------------------------------------------------------------------------------------------- paint ---
    def _mask_at(self, x: float, y: float, w: float, h: float) -> float:
        if self.mask == "corner":
            cx = w * (0.92 if self.host.isRightToLeft() else 0.08)
            d = (((x - cx) / (w * 0.75)) ** 2 + ((y + h * 0.2) / (h * 1.6)) ** 2) ** 0.5
        else:
            d = (((x - w / 2) / (w * 0.55)) ** 2 + ((y - h / 2) / (h * 0.62)) ** 2) ** 0.5
        return max(0.0, min(1.0, 1.0 - d)) ** 0.8

    def _lines(self, w: int, h: int, pal: dict) -> QPixmap:
        key = (w, h, pal["bg"], pal["line"], self.mask, self.host.isRightToLeft(), self.cell)
        if self._cache == key and self._pm is not None:
            return self._pm
        dpr = self.host.devicePixelRatioF() or 1.0
        pm = QPixmap(int(w * dpr), int(h * dpr))
        pm.setDevicePixelRatio(dpr)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        line = QColor(pal["line"] if _dark(pal) else pal["edge"])
        line.setAlphaF(min(1.0, (0.85 if _dark(pal) else 0.95) * self.strength))
        p.setPen(line)
        c = self.cell
        for x in range(0, w + 1, c):
            p.drawLine(x, 0, x, h)
        for y in range(0, h + 1, c):
            p.drawLine(0, y, w, y)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)   # dissolve toward the edges
        if self.mask == "corner":
            cx = w * (0.92 if self.host.isRightToLeft() else 0.08)
            g = QRadialGradient(QPointF(cx, -h * 0.2), max(w, h) * 0.85)
        else:
            g = QRadialGradient(QPointF(w / 2, h / 2), max(w * 0.55, h * 0.62))
        g.setColorAt(0.0, QColor(0, 0, 0, 255))
        g.setColorAt(0.55, QColor(0, 0, 0, 140))
        g.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(0, 0, w, h), g)
        p.end()
        self._cache, self._pm = key, pm
        return pm

    def paint(self, p: QPainter, rect: QRectF | None = None, pal: dict | None = None) -> None:
        if not self.active():
            return
        pal = pal or _fpal(self.host)
        r = QRectF(rect) if rect is not None else QRectF(self.host.rect())
        w, h = int(r.width()), int(r.height())
        if w < 8 or h < 8:
            return
        p.save()
        p.drawPixmap(int(r.left()), int(r.top()), self._lines(w, h, pal))
        if self.cells:
            dark = _dark(pal)
            peak = (0.72 if dark else 0.55) * self.strength
            c = self.cell
            p.setPen(Qt.PenStyle.NoPen)
            for (cx, cy), e in self.cells.items():
                x, y = cx * c, cy * c
                m = self._mask_at(x + c / 2, y + c / 2, w, h)
                a = peak * e * (0.55 + 0.45 * m)
                if a < 0.01:
                    continue
                hue, dl, dc = self.tint.get((cx, cy)) or (((cx * 47 + cy * 83) % 360), 0.0, 0.0)
                col = QColor(_oklch(0.74 + dl, 0.19 + dc, hue) if dark else _oklch(0.70 + dl, 0.17 + dc, hue))   # vivid, random, never muddy
                col.setAlphaF(min(1.0, a))
                p.setBrush(col)
                p.drawRect(QRectF(r.left() + x + 1, r.top() + y + 1, c - 1, c - 1))
        p.restore()


class GridSurface(QWidget):
    """A plain container that paints the page colour and the interactive grid under its children."""

    def __init__(self, parent=None, cell: int = 22, mask: str = "radial", strength: float = 1.0):
        super().__init__(parent)
        self.grid = GridGlow(self, cell=cell, mask=mask, strength=strength)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        self.grid.paint(p)


class GridBackdrop(QWidget):
    """The brand grid behind a whole page: a see-through child that sits under the page's content, ignores the mouse and
    follows its parent's size. The pointer lights its cells in random colours; with content on top it stays faint
    (``strength``), and it is simply absent while the parent is a dense surface that paints over it."""

    def __init__(self, parent: QWidget, cell: int = 26, strength: float = 0.55):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setObjectName("GridBackdrop")
        self.grid = GridGlow(self, cell=cell, strength=strength)
        parent.installEventFilter(self)
        self.setGeometry(parent.rect())
        self.lower()

    def eventFilter(self, obj, e) -> bool:  # noqa: N802
        if obj is self.parent() and e.type() in (QEvent.Type.Resize, QEvent.Type.Show):
            self.setGeometry(obj.rect())
            self.lower()
        return False

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        self.grid.paint(p)
