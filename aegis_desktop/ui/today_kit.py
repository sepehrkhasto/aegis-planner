# SPDX-License-Identifier: GPL-3.0-or-later
"""Pieces of the Today page's «luxury» pass (docs/design/REDESIGN_PROGRESS.md, Phase 03.3).

Richness is spent on very few objects: the hero panel (a soft accent glow in one corner and a lit edge), the «now»
band (the same panel, glow off) and the day timeline. Everything else on the page stays flat, so colour and light keep
meaning "this is the thing to look at"."""
from __future__ import annotations

import datetime as dt

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PyQt6.QtWidgets import QAbstractButton, QFrame, QScrollArea, QSizePolicy, QWidget

from ..core import logic
from ..core.jalali import fa
from . import icons
from .fx_widgets import _fpal
from .premium import alpha
from .semantic import color_for
from .theme import AL_R, rr


def _dark(pal: dict) -> bool:
    c = QColor(pal["bg"])
    return (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) < 128


def _mix(a, b, t: float) -> QColor:
    """Opaque blend of two colours (``t`` of ``b`` over ``a``)."""
    qa, qb = QColor(a), QColor(b)
    return QColor(*(round(x * (1 - t) + y * t) for x, y in zip((qa.red(), qa.green(), qa.blue()), (qb.red(), qb.green(), qb.blue()))))


class GlowPanel(QWidget):
    """A rounded surface with a lit edge. ``glow`` adds a soft accent bloom in the start corner (top right in RTL) and a faint
    one at the opposite foot; off, it is a quiet raised panel. Children are plain layouts on top; it paints nothing else."""

    def __init__(self, glow: bool = True, radius: int = 18, parent=None):
        super().__init__(parent)
        self.glow, self.radius = glow, radius
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.grid = None
        if glow:                                       # the glowing panel also carries the interactive grid, from its lit corner
            from .grid_glow import GridGlow
            self.grid = GridGlow(self, cell=20, mask="corner", strength=0.8)

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        dark = _dark(pal)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        rad = rr(self.radius)
        path = QPainterPath()
        path.addRoundedRect(r, rad, rad)
        base = QLinearGradient(r.topLeft(), r.bottomLeft())
        top = QColor(pal["panel"]).lighter(112 if dark else 100)
        base.setColorAt(0, top)
        base.setColorAt(1, QColor(pal["panel"]))
        p.fillPath(path, base)
        if self.glow:
            p.save()
            p.setClipPath(path)
            rtl = self.isRightToLeft()
            cx = r.right() - r.width() * 0.10 if rtl else r.left() + r.width() * 0.10
            g = QRadialGradient(QPointF(cx, r.top() - r.height() * 0.35), r.width() * 0.70)
            g.setColorAt(0, alpha(pal["accent2"], 0.34 if dark else 0.08))
            g.setColorAt(0.45, alpha(pal["accent"], 0.10 if dark else 0.03))
            g.setColorAt(1, alpha(pal["accent"], 0.0))
            p.fillRect(r, g)
            sheen = QLinearGradient(r.topLeft(), r.bottomRight())                  # one faint diagonal sheen across the surface
            sheen.setColorAt(0.0, QColor(255, 255, 255, 0))
            sheen.setColorAt(0.42, QColor(255, 255, 255, 9 if dark else 0))
            sheen.setColorAt(0.58, QColor(255, 255, 255, 0))
            p.fillRect(r, sheen)
            g2 = QRadialGradient(QPointF(r.left() + r.width() * 0.1 if rtl else r.right() - r.width() * 0.1, r.bottom() + r.height() * 0.2),
                                 r.width() * 0.45)
            g2.setColorAt(0, alpha(pal["accent2"], 0.10 if dark else 0.04))
            g2.setColorAt(1, alpha(pal["accent2"], 0.0))
            p.fillRect(r, g2)
            p.restore()
        edge = QLinearGradient(r.topLeft(), r.bottomLeft())                  # the lit edge: bright on top, a hairline below
        edge.setColorAt(0, QColor(255, 255, 255, 46 if dark else 160))
        edge.setColorAt(0.5, alpha(pal["line"], 0.9))
        edge.setColorAt(1, alpha(pal["line"], 0.6))
        p.setPen(QPen(edge, 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, rad, rad)


# ------------------------------------------------------------------------------------------ habits strip ---
class HabitChip(QAbstractButton):
    """One habit of today: a tick ring and its name. Click toggles today's check."""

    def __init__(self, hid: str, name: str, done: bool, parent=None):
        super().__init__(parent)
        self.hid, self.done = hid, done
        self.setText(name)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(34)
        self.setAccessibleName(f"{name} — {'انجام شد' if done else 'انجام نشده'}")
        self._hover = False

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) + 62, 34)

    def enterEvent(self, e) -> None:  # noqa: N802
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        edge = QColor(pal["accent"]) if self.done else QColor(pal["line"])
        edge.setAlphaF(0.55 if self.done else 0.9)
        if self.done:
            fill = _mix(pal["panel"], pal["accent"], 0.12)
        else:
            fill = _mix(pal["panel"], pal["hover"], 0.7) if self._hover else None
        p.setPen(QPen(edge, 1))
        p.setBrush(fill if fill is not None else Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r, r.height() / 2, r.height() / 2)
        d = 18.0
        cx = r.right() - 10 - d / 2 if self.isRightToLeft() else r.left() + 10 + d / 2
        c = QRectF(cx - d / 2, r.center().y() - d / 2, d, d)
        if self.done:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["accent"]))
            p.drawEllipse(c)
            p.setPen(QPen(QColor(pal["ink"]), 1.6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            p.drawPolyline([QPointF(c.left() + d * .28, c.top() + d * .52), QPointF(c.left() + d * .44, c.top() + d * .68),
                            QPointF(c.left() + d * .73, c.top() + d * .33)])
        else:
            p.setPen(QPen(alpha(pal["muted"], 0.8), 1.3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(c.adjusted(.6, .6, -.6, -.6))
        p.setPen(QColor(pal["muted"] if self.done else pal["text"]))
        tr = QRectF(r.left() + 12, r.top(), r.width() - 12 - 10 - d - 8, r.height())
        if self.isRightToLeft():
            tr = QRectF(r.left() + 12, r.top(), r.width() - 12 - 10 - d - 8, r.height())
        p.drawText(tr, AL_R | Qt.AlignmentFlag.AlignVCenter, p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, int(tr.width())))


# --------------------------------------------------------------------------------------------- timeline ---
def _mins(t) -> int | None:
    try:
        h, m = str(t).split(":")[:2]
        return int(h) * 60 + int(m)
    except (ValueError, TypeError):
        return None


class _TimelineCanvas(QWidget):
    HOUR = 46
    GUTTER = 46

    def __init__(self, owner: "DayTimeline"):
        super().__init__(owner)
        self.owner = owner
        self.items: list[dict] = []
        self.lo, self.hi = 8, 19
        self.now_min: int | None = None
        self._hits: list[tuple[QRectF, str]] = []
        self.setMouseTracking(True)

    def set_items(self, tasks: list[dict], now: dt.datetime | None) -> None:
        rows = []
        for x in tasks:
            a = _mins(x.get("timeFrom"))
            if a is None:
                continue
            b = _mins(x.get("timeTo"))
            if b is None or b <= a:
                b = a + 45
            rows.append({"t": x, "a": a, "b": min(b, 24 * 60)})
        rows.sort(key=lambda r: (r["a"], r["b"]))
        # lanes: tasks that overlap in time sit side by side instead of on top of each other
        cluster: list[dict] = []
        end = -1

        def flush() -> None:
            lanes: list[int] = []
            for r in cluster:
                for i, e in enumerate(lanes):
                    if r["a"] >= e:
                        lanes[i], r["lane"] = r["b"], i
                        break
                else:
                    r["lane"] = len(lanes)
                    lanes.append(r["b"])
            for r in cluster:
                r["n"] = max(1, len(lanes))

        for r in rows:
            if cluster and r["a"] >= end:
                flush()
                cluster = []
            cluster.append(r)
            end = max(end, r["b"]) if len(cluster) > 1 else r["b"]
        if cluster:
            flush()
        self.items = rows
        first = min((r["a"] for r in rows), default=8 * 60) // 60
        last = max((r["b"] for r in rows), default=18 * 60) // 60 + 1
        self.now_min = now.hour * 60 + now.minute if now else None
        self.lo = max(0, min(8, first - 1))
        self.hi = min(24, max(18, last + 1))
        self.setFixedHeight((self.hi - self.lo) * self.HOUR + 20)
        self.update()

    def y_of(self, minute: float) -> float:
        return 10 + (minute / 60 - self.lo) * self.HOUR

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rtl = self.isRightToLeft()
        W = self.width()
        f = QFont(self.font())
        f.setPointSizeF(max(7.5, f.pointSizeF() - 1.5))
        p.setFont(f)
        x0, x1 = (12.0, W - self.GUTTER) if rtl else (self.GUTTER, W - 12.0)
        for h in range(self.lo, self.hi + 1):
            y = self.y_of(h * 60)
            p.setPen(QPen(alpha(pal["line"], 0.5), 1))
            p.drawLine(QPointF(x0, y), QPointF(x1, y))
            p.setPen(QColor(pal["faint"]))
            lab = fa(f"{h:02d}:00")
            lr = QRectF(W - self.GUTTER + 4, y - 9, self.GUTTER - 10, 18) if rtl else QRectF(6, y - 9, self.GUTTER - 12, 18)
            p.drawText(lr, (Qt.AlignmentFlag.AlignRight if rtl else Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignVCenter, lab)
        self._hits = []
        span = x1 - x0
        for r in self.items:
            x = r["t"]
            n, lane = max(1, r.get("n", 1)), r.get("lane", 0)
            w = (span - 4) / n
            left = x0 + 2 + lane * w
            if rtl:
                left = x1 - 2 - (lane + 1) * w
            top, bot = self.y_of(r["a"]) + 2, self.y_of(r["b"]) - 2
            rect = QRectF(left, top, w - 4, max(22.0, bot - top))
            done = bool(x.get("done"))
            col = color_for(x["id"], pal, x.get("color")) if x.get("color") else QColor(pal["accent"])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alpha(col, 0.07 if done else 0.17))
            p.drawRoundedRect(rect, rr(8), rr(8))
            p.setBrush(alpha(col, 0.45 if done else 1.0))
            bar = QRectF(rect.right() - 3, rect.top() + 5, 3, rect.height() - 10) if rtl else QRectF(rect.left(), rect.top() + 5, 3, rect.height() - 10)
            p.drawRoundedRect(bar, 1.5, 1.5)
            fb = QFont(f)
            fb.setBold(True)
            fb.setStrikeOut(done)
            p.setFont(fb)
            p.setPen(QColor(pal["muted"] if done else pal["text"]))
            tr = rect.adjusted(8, 3, -10, -2)
            p.drawText(QRectF(tr.left(), tr.top(), tr.width(), 16), AL_R | Qt.AlignmentFlag.AlignVCenter,
                       p.fontMetrics().elidedText(x.get("title", ""), Qt.TextElideMode.ElideRight, int(tr.width())))
            if rect.height() >= 38:
                p.setFont(f)
                p.setPen(QColor(pal["faint"]))
                p.drawText(QRectF(tr.left(), tr.top() + 16, tr.width(), 14), AL_R | Qt.AlignmentFlag.AlignVCenter,
                           fa(f"{x['timeFrom']}–{x['timeTo']}" if x.get("timeTo") else x["timeFrom"]))
            self._hits.append((rect, x["id"]))
            p.setFont(f)
        if self.now_min is not None and self.lo * 60 <= self.now_min < self.hi * 60:     # the «now» line
            y = self.y_of(self.now_min)
            p.setPen(QPen(QColor(pal["accent"]), 1.4))
            p.drawLine(QPointF(x0, y), QPointF(x1, y))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["accent"]))
            p.drawEllipse(QPointF(x1 if rtl else x0, y), 3.5, 3.5)

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        over = any(r.contains(e.position()) for r, _i in self._hits)
        self.setCursor(Qt.CursorShape.PointingHandCursor if over else Qt.CursorShape.ArrowCursor)

    def mousePressEvent(self, e) -> None:  # noqa: N802
        for r, tid in self._hits:
            if r.contains(e.position()) and e.button() == Qt.MouseButton.LeftButton:
                self.owner.picked.emit(tid)
                return
        super().mousePressEvent(e)


class DayTimeline(GlowPanel):
    """The day as a vertical timeline: timed tasks as blocks on an hour grid, a line for «now». Click a block to open the task."""
    picked = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(glow=False, radius=18, parent=parent)
        from PyQt6.QtWidgets import QVBoxLayout
        from .widgets import label
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 12, 12)
        lay.setSpacing(6)
        self.title = label("برنامه‌ی امروز", "H2")
        self.sub = label("", "Muted")
        lay.addWidget(self.title)
        lay.addWidget(self.sub)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.scroll.viewport().setStyleSheet("background:transparent;")
        self.canvas = _TimelineCanvas(self)
        self.canvas.setStyleSheet("background:transparent;")
        self.scroll.setWidget(self.canvas)
        lay.addWidget(self.scroll, 1)
        self.setFixedWidth(300)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def set_tasks(self, todays: list[dict], now: dt.datetime | None = None) -> int:
        """Returns how many timed tasks it shows (the page hides the column at 0)."""
        timed = [x for x in todays if _mins(x.get("timeFrom")) is not None]
        self.canvas.set_items(timed, now or dt.datetime.now())
        left = sum(1 for x in timed if not x.get("done"))
        self.sub.setText(f"{fa(len(timed))} کار زمان‌دار  ·  {fa(left)} مانده" if timed else "")
        return len(timed)

    def scroll_to_now(self) -> None:
        """Brings the next thing into view: the earlier of «now» and the first block that is not done yet."""
        c = self.canvas
        pending = [r["a"] for r in c.items if not r["t"].get("done")]
        here = c.now_min if c.now_min is not None and c.lo * 60 <= c.now_min < c.hi * 60 else None
        cands = pending + ([here] if here is not None else [])
        m = min(cands) if cands else (c.items[0]["a"] if c.items else 8 * 60)
        self.scroll.verticalScrollBar().setValue(max(0, int(c.y_of(m) - 40)))


class GoalDots(QWidget):
    """Seven small dots, ``n`` of them lit: a weekly goal you can see (habit editor, Phase 06.2)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.n = 7
        self.setFixedSize(7 * 18 + 4, 22)
        self.setAccessibleName("هدف هفتگی")

    def set_n(self, n: int) -> None:
        self.n = max(1, min(7, int(n)))
        self.setAccessibleName(f"{fa(self.n)} روز از هفت روز")
        self.update()

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rtl = self.isRightToLeft()
        for i in range(7):
            x = (self.width() - 2 - i * 18 - 9) if rtl else (2 + i * 18 + 9)
            on = i < self.n
            p.setPen(Qt.PenStyle.NoPen if on else QPen(alpha(pal["muted"], 0.6), 1.2))
            p.setBrush(QColor(pal["accent"]) if on else Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(x, 11), 6 if on else 5.4, 6 if on else 5.4)
