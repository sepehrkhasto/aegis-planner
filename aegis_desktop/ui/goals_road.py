# SPDX-License-Identifier: GPL-3.0-or-later
"""Goals as a roadmap (docs/design/REDESIGN_PROGRESS.md, Phase 04.4b; pattern studied in Linear's roadmap).

One row per goal on a Jalali month axis: a bar from the day the goal was created to its deadline, the progress filled
from the start, a diamond per milestone, a line for «today». Milestones carry no date in the vault (``{text, done}``),
so their diamonds are spread evenly along the bar as *steps*, not as dates - nothing in the data format changes.
Earlier is at the start edge: on the right in RTL, as in the calendar."""
from __future__ import annotations

import datetime as dt
import math

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QToolTip, QWidget

from ..core import jalali, logic
from ..core.jalali import fa
from .fx_widgets import _fpal
from .premium import alpha
from .semantic import goal_color
from .theme import AL_R, rr

HEAD = 60
ROW = 58
LABEL_W = 212
BAR_H = 20


def _day(iso: str | None) -> dt.date | None:
    try:
        return dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).astimezone().date()
    except (TypeError, ValueError):
        return None


class RoadmapView(QWidget):
    """The painted roadmap. ``set_goals`` takes the vault's goals and a ``{id: progress%}`` map; ``opened`` carries the goal clicked."""
    opened = pyqtSignal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.goals: list[dict] = []
        self.prog: dict = {}
        self.today = dt.date.today()
        self.d0 = self.today - dt.timedelta(days=30)
        self.d1 = self.today + dt.timedelta(days=90)
        self._hover = -1
        self._sel = -1
        self._rects: list[QRectF] = []
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setAccessibleName("نقشه‌ی راه هدف‌ها")

    # ------------------------------------------------------------------------------------------ data ---
    def set_goals(self, goals: list[dict], prog: dict, today: dt.date | None = None) -> None:
        self.goals, self.prog = list(goals), dict(prog)
        self.today = today or dt.date.today()
        starts = [d for d in (_day(g.get("createdAt")) for g in goals) if d] + [self.today - dt.timedelta(days=21)]
        ends = [d for d in (jalali.due_to_date(g.get("deadline")) for g in goals) if d] + [self.today + dt.timedelta(days=45)]
        d0, d1 = min(starts) - dt.timedelta(days=7), max(ends) + dt.timedelta(days=10)
        if (d1 - d0).days < 120:
            d1 = d0 + dt.timedelta(days=120)
        self.d0, self.d1 = d0, d1
        self._sel = min(self._sel, len(goals) - 1)
        self.setMinimumHeight(self.sizeHint().height())
        self.updateGeometry()
        self.update()

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(640, HEAD + ROW * max(1, len(self.goals)) + 14)

    # ------------------------------------------------------------------------------------- geometry ---
    def _axis(self) -> tuple[float, float]:
        """The x-range of the time axis (the label column takes the start edge)."""
        W = float(self.width())
        return (14.0, W - LABEL_W - 8.0) if self.isRightToLeft() else (LABEL_W + 8.0, W - 14.0)

    def x_of(self, d: dt.date) -> float:
        a, b = self._axis()
        f = (d - self.d0).days / max(1, (self.d1 - self.d0).days)
        f = max(-0.2, min(1.2, f))
        return b - f * (b - a) if self.isRightToLeft() else a + f * (b - a)

    def _months(self) -> list[tuple[dt.date, int, int]]:
        """(first day, jalali year, month) of every Jalali month that starts inside the range."""
        out, d = [], self.d0
        while d <= self.d1:
            jy, jm, jd = jalali.to_jalali(d.year, d.month, d.day)
            if jd == 1 or not out:
                out.append((d, jy, jm))
            d += dt.timedelta(days=1)
        return out

    def _row_rect(self, i: int) -> QRectF:
        return QRectF(4, HEAD + i * ROW + 3, self.width() - 8, ROW - 6)

    def _bar_span(self, g: dict) -> tuple[dt.date, dt.date, bool]:
        s = _day(g.get("createdAt")) or self.today
        e = jalali.due_to_date(g.get("deadline"))
        open_end = e is None
        if e is None:
            e = max(self.today + dt.timedelta(days=30), s + dt.timedelta(days=60))
            e = min(e, self.d1)
        if e <= s:
            e = s + dt.timedelta(days=7)
        return s, e, open_end

    # --------------------------------------------------------------------------------------- paint ---
    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rtl = self.isRightToLeft()
        W, H = float(self.width()), float(self.height())
        a, b = self._axis()
        f = QFont(self.font())
        small = QFont(f)
        small.setPointSizeF(max(7.5, f.pointSizeF() - 1.5))
        # month axis -----------------------------------------------------------------------------
        months = self._months()
        span = max(1, (self.d1 - self.d0).days)
        per_month = (b - a) / span * 30.4
        step = max(1, math.ceil(62 / max(per_month, 1)))
        p.setFont(small)
        for i, (d, jy, jm) in enumerate(months):
            x = self.x_of(d)
            if a - 1 <= x <= b + 1:
                p.setPen(QPen(alpha(pal["line"], 0.45), 1))
                p.drawLine(QPointF(x, HEAD - 6), QPointF(x, H - 6))
            if i % step == 0:
                nxt = self.x_of(months[i + 1][0]) if i + 1 < len(months) else (a if rtl else b)
                x0, x1 = sorted((x, nxt))
                p.setPen(QColor(pal["muted"] if jm != 1 else pal["text"]))
                room = max(10.0, x1 - x0 - 10)
                txt = jalali.MONTHS_FA[jm - 1]
                if (jm == 1 or i == 0) and p.fontMetrics().horizontalAdvance(txt + f" {fa(jy)}") <= room:     # the year only where it fits
                    txt += f" {fa(jy)}"
                p.drawText(QRectF(x0 + 6, 6, room + 4, 22), AL_R | Qt.AlignmentFlag.AlignVCenter,
                           p.fontMetrics().elidedText(txt, Qt.TextElideMode.ElideRight, int(room)))
        p.setPen(QPen(alpha(pal["line"], 0.9), 1))
        p.drawLine(QPointF(8, HEAD - 6), QPointF(W - 8, HEAD - 6))
        # rows -----------------------------------------------------------------------------------
        self._rects = []
        for i, g in enumerate(self.goals):
            rr_ = self._row_rect(i)
            self._rects.append(rr_)
            if i == self._hover or i == self._sel:
                p.setPen(QPen(alpha(pal["accent"], 0.55), 1.2) if (i == self._sel and self.hasFocus()) else Qt.PenStyle.NoPen)
                p.setBrush(alpha(pal["hover"], 0.9 if i == self._hover else 0.6))
                p.drawRoundedRect(rr_, rr(12), rr(12))
            self._paint_label(p, pal, g, rr_, f, small, i)
            self._paint_bar(p, pal, g, rr_, small)
        # today ----------------------------------------------------------------------------------
        if self.d0 <= self.today <= self.d1:
            x = self.x_of(self.today)
            p.setPen(QPen(alpha(pal["accent"], 0.85), 1.4))
            p.drawLine(QPointF(x, HEAD - 14), QPointF(x, H - 6))
            tag = QRectF(x - 26, HEAD - 30, 52, 18)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["accent"]))
            p.drawRoundedRect(tag, 9, 9)
            p.setPen(QColor(pal["ink"]))
            p.setFont(small)
            p.drawText(tag, Qt.AlignmentFlag.AlignCenter, "امروز")

    def _paint_label(self, p, pal, g, row: QRectF, f: QFont, small: QFont, i: int) -> None:
        rtl = self.isRightToLeft()
        col_x = row.right() - LABEL_W if rtl else row.left()
        box = QRectF(col_x + (8 if not rtl else 0), row.top() + 6, LABEL_W - 8, row.height() - 12)
        done = self.prog.get(g["id"]) == 100
        fb = QFont(f)
        fb.setBold(True)
        p.setFont(fb)
        p.setPen(QColor(pal["muted"] if done else pal["text"]))
        p.drawText(QRectF(box.left(), box.top(), box.width() - 10, 22), AL_R | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(g.get("title", ""), Qt.TextElideMode.ElideRight, int(box.width() - 12)))
        p.setFont(small)
        left = logic.goal_days_left(g, self.today)
        pct = self.prog.get(g["id"])
        horizon = dict(logic.GOAL_HORIZONS).get(g.get("horizon"), "")
        if done:
            sub, tone = f"{horizon}  ·  تکمیل شد", pal["ok"]
        elif left is None:
            sub, tone = f"{horizon}  ·  بدون سررسید", pal["faint"]
        elif left < 0:
            sub, tone = f"{horizon}  ·  {fa(-left)} روز گذشته", pal["danger"]
        else:
            sub, tone = f"{horizon}  ·  {fa(left)} روز مانده", pal["muted"]
        p.setPen(QColor(tone))
        p.drawText(QRectF(box.left(), box.top() + 22, box.width() - 10, 18), AL_R | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(sub, Qt.TextElideMode.ElideRight, int(box.width() - 12)))

    def _paint_bar(self, p, pal, g, row: QRectF, small: QFont) -> None:
        rtl = self.isRightToLeft()
        s, e, open_end = self._bar_span(g)
        xs, xe = self.x_of(s), self.x_of(e)
        x0, x1 = sorted((xs, xe))
        a, b = self._axis()
        x0, x1 = max(x0, a - 6), min(x1, b + 6)
        if x1 - x0 < 14:
            x1 = x0 + 14
        pct = self.prog.get(g["id"])
        done = pct == 100
        late = (not done) and e < self.today and not open_end
        col = QColor(goal_color(g["id"], pal, g.get("color")))
        if done:
            col = QColor(pal["ok"])
        elif late:
            col = QColor(pal["danger"])
        cy = row.center().y()
        bar = QRectF(x0, cy - BAR_H / 2, x1 - x0, BAR_H)
        path = QPainterPath()
        path.addRoundedRect(bar, BAR_H / 2, BAR_H / 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.fillPath(path, alpha(col, 0.16))
        if open_end:                                                      # no deadline: the track fades out instead of ending
            fade = QLinearGradient(QPointF(bar.right(), 0) if not rtl else QPointF(bar.left(), 0),
                                   QPointF(bar.left(), 0) if not rtl else QPointF(bar.right(), 0))
            fade.setColorAt(0.0, alpha(col, 0.0))
            fade.setColorAt(0.5, alpha(col, 0.16))
            fade.setColorAt(1.0, alpha(col, 0.16))
            p.fillPath(path, fade)
        frac = max(0.0, min(1.0, (pct or 0) / 100))
        if frac > 0:
            fw = max(BAR_H, bar.width() * frac)
            fill = QRectF(bar.right() - fw, bar.top(), fw, bar.height()) if rtl else QRectF(bar.left(), bar.top(), fw, bar.height())
            fp = QPainterPath()
            fp.addRoundedRect(fill, BAR_H / 2, BAR_H / 2)
            p.fillPath(fp, alpha(col, 0.92))
        p.setPen(QPen(alpha(col, 0.5), 1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        # milestone diamonds: steps spread evenly along the bar
        ms = g.get("ms") or []
        n = len(ms)
        for k, m in enumerate(ms):
            t = (k + 1) / (n + 1)
            x = bar.right() - bar.width() * t if rtl else bar.left() + bar.width() * t
            self._diamond(p, pal, QPointF(x, cy), 5.4, col, bool(m.get("done")))
        # figure beyond the bar's end
        p.setFont(small)
        p.setPen(QColor(pal["ok"] if done else pal["muted"]))
        txt = "✓" if done else (fa(pct) + "٪" if pct is not None else "—")
        tr = QRectF(bar.left() - 44, row.top(), 38, row.height()) if rtl else QRectF(bar.right() + 6, row.top(), 38, row.height())
        if tr.left() < 0 or tr.right() > self.width():
            tr = QRectF(bar.right() - 44, row.top() , 38, row.height()) if not rtl else QRectF(bar.left() + 6, row.top(), 38, row.height())
        p.drawText(tr, (Qt.AlignmentFlag.AlignRight if rtl else Qt.AlignmentFlag.AlignLeft) | Qt.AlignmentFlag.AlignVCenter, txt)

    @staticmethod
    def _diamond(p, pal, c: QPointF, r: float, col: QColor, done: bool) -> None:
        path = QPainterPath()
        path.moveTo(c.x(), c.y() - r)
        path.lineTo(c.x() + r, c.y())
        path.lineTo(c.x(), c.y() + r)
        path.lineTo(c.x() - r, c.y())
        path.closeSubpath()
        p.setPen(QPen(QColor(pal["panel"]), 2.6))                         # a ring in the page colour separates it from the bar
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.setPen(QPen(col.lighter(125) if done else alpha(col, 1.0), 1.3))
        p.setBrush(col.lighter(125) if done else QColor(pal["panel"]))
        p.drawPath(path)

    # ------------------------------------------------------------------------------------ interaction ---
    def _at(self, pos) -> int:
        for i, r in enumerate(self._rects):
            if r.contains(pos):
                return i
        return -1

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        i = self._at(e.position())
        if i != self._hover:
            self._hover = i
            self.setCursor(Qt.CursorShape.PointingHandCursor if i >= 0 else Qt.CursorShape.ArrowCursor)
            self.update()
        if i >= 0:
            QToolTip.showText(e.globalPosition().toPoint(), self.tip(i), self)
        else:
            QToolTip.hideText()

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._hover = -1
        self.update()
        super().leaveEvent(e)

    def mousePressEvent(self, e) -> None:  # noqa: N802
        i = self._at(e.position())
        if i >= 0 and e.button() == Qt.MouseButton.LeftButton:
            self._sel = i
            self.update()
            self.opened.emit(self.goals[i])
            return
        super().mousePressEvent(e)

    def keyPressEvent(self, e) -> None:  # noqa: N802
        k = e.key()
        if not self.goals:
            return super().keyPressEvent(e)
        if k in (Qt.Key.Key_Down, Qt.Key.Key_Up):
            self._sel = max(0, min(len(self.goals) - 1, (self._sel if self._sel >= 0 else -1) + (1 if k == Qt.Key.Key_Down else -1)))
            self.update()
        elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space) and self._sel >= 0:
            self.opened.emit(self.goals[self._sel])
        else:
            super().keyPressEvent(e)

    def tip(self, i: int) -> str:
        g = self.goals[i]
        pct = self.prog.get(g["id"])
        ms = g.get("ms") or []
        done = sum(1 for m in ms if m.get("done"))
        left = logic.goal_days_left(g, self.today)
        lines = [g.get("title", "")]
        lines.append(f"پیشرفت: {fa(pct)}٪" if pct is not None else "پیشرفت: —")
        if ms:
            lines.append(f"مراحل: {fa(done)} از {fa(len(ms))}")
        lines.append("بدون سررسید" if left is None else (f"{fa(-left)} روز از سررسید گذشته" if left < 0 else f"{fa(left)} روز تا سررسید"))
        return "\n".join(lines)
