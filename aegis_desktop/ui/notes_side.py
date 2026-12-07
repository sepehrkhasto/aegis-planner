# SPDX-License-Identifier: GPL-3.0-or-later
"""The left-hand navigation of the notes page: All notes, Pinned, then folders and tags, each with its count.

Painted rows (no per-row layouts): the open scope sits on the panel surface with a small accent mark, hover uses the hover
surface, everything reads the live palette so a theme switch needs no restyling."""
from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QFont, QPainter, QPen
from PyQt6.QtWidgets import QAbstractButton, QFrame, QScrollArea, QVBoxLayout, QWidget

from ..core.jalali import fa
from . import icons
from .fx_widgets import _fpal
from .premium import alpha
from .theme import AL_R
from .theme import rr

ROW_H = 36


class SideItem(QAbstractButton):
    """One scope: icon, name and a count. ``kind``/``key`` say what it selects (all, pinned, folder, tag)."""

    def __init__(self, kind: str, key: str, text: str, icon: str, count: int | None = None, parent=None):
        super().__init__(parent)
        self.kind, self.key, self.icon_name, self.count = kind, key, icon, count
        self.setText(text)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setFixedHeight(ROW_H)
        self.setAccessibleName(text)
        self._hover = False

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(180, ROW_H)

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
        r = QRectF(self.rect()).adjusted(0.5, 1, -0.5, -1)
        on = self.isChecked()
        if on or self._hover:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(alpha(pal["hover"], 1.0 if on else 0.5))
            p.drawRoundedRect(r, rr(10), rr(10))
        if self.hasFocus():
            p.setPen(QPen(alpha(pal["accent2"], 0.8), 1.4))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r, rr(10), rr(10))
        col = pal["text"] if on else pal["muted"]
        x = r.right() - 14
        if self.kind == "folder":                                      # a folder is a coloured dot, like a notebook
            from .semantic import color_for
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color_for("folder:" + self.key, pal))
            p.drawEllipse(QPointF(x - 8, r.center().y()), 4.2, 4.2)
        else:
            p.drawPixmap(int(x - 16), int(r.center().y() - 8), icons.pixmap(self.icon_name, pal["text"] if on else col, 16))
        f = QFont(self.font())
        f.setBold(on)
        p.setFont(f)
        p.setPen(alpha(col, 1.0))
        left = r.left() + 12
        if self.count is not None:
            cs = fa(self.count)
            cw = p.fontMetrics().horizontalAdvance(cs)
            p.setPen(alpha(pal["faint"] if not on else pal["muted"], 1.0))
            p.drawText(QRectF(left, r.top(), cw + 4, r.height()), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, cs)
            left += cw + 12
        p.setPen(alpha(col, 1.0))
        tr = QRectF(left, r.top(), x - 24 - left, r.height())
        p.drawText(tr, AL_R | Qt.AlignmentFlag.AlignVCenter, p.fontMetrics().elidedText(self.text(), Qt.TextElideMode.ElideRight, int(tr.width())))


class _Label(QWidget):
    """A quiet section label ("پوشه‌ها")."""

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self._t = text
        self.setFixedHeight(30)

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        f = QFont(self.font())
        f.setBold(True)
        f.setPointSizeF(max(8.0, f.pointSizeF() - 1.0))
        p.setFont(f)
        p.setPen(alpha(pal["faint"], 1.0))
        p.drawText(QRectF(0, 8, self.width() - 14, self.height() - 8), AL_R | Qt.AlignmentFlag.AlignVCenter, self._t)


class NotesSidebar(QWidget):
    """Scopes of the notes list. ``picked(kind, key)``: kind is "all", "pinned", "folder" or "tag"."""
    picked = pyqtSignal(str, str)
    WIDTH = 216

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(self.WIDTH)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.scroll.viewport().setStyleSheet("background:transparent;")
        self.host = QWidget()
        self.host.setStyleSheet("background:transparent;")
        self.lay = QVBoxLayout(self.host)
        self.lay.setContentsMargins(0, 0, 4, 0)
        self.lay.setSpacing(1)
        self.scroll.setWidget(self.host)
        outer.addWidget(self.scroll, 1)
        self.items: dict[tuple[str, str], SideItem] = {}
        self.cur: tuple[str, str] = ("all", "")

    def set_data(self, total: int, pinned: int, folders: list[tuple[str, int]], tags: list[tuple[str, int]]) -> None:
        while self.lay.count():
            it = self.lay.takeAt(0)
            if it.widget():
                it.widget().hide()
                it.widget().deleteLater()
        self.items = {}
        self._add(SideItem("all", "", "همه‌ی یادداشت‌ها", "notes", total))
        self._add(SideItem("pinned", "", "سنجاق‌شده", "pin", pinned))
        if folders:
            self.lay.addWidget(_Label("پوشه‌ها"))
            for name, cnt in folders:
                self._add(SideItem("folder", name, name, "folder", cnt))
        if tags:
            self.lay.addWidget(_Label("برچسب‌ها"))
            for name, cnt in tags[:24]:
                self._add(SideItem("tag", name, name, "tag", cnt))
        self.lay.addStretch(1)
        if self.cur not in self.items:                                 # the folder or tag is gone: back to everything
            self.cur = ("all", "")
        self.mark(self.cur)

    def _add(self, it: SideItem) -> None:
        it.clicked.connect(lambda _=False, i=it: self._click(i))
        self.items[(it.kind, it.key)] = it
        self.lay.addWidget(it)

    def _click(self, it: SideItem) -> None:
        self.mark((it.kind, it.key))
        self.picked.emit(it.kind, it.key)

    def mark(self, scope: tuple[str, str]) -> None:
        self.cur = scope
        for k, it in self.items.items():
            it.setChecked(k == scope)


class VRule(QWidget):
    """A 1 px vertical hairline between panes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(17)                                        # 8 px of air on each side of the line
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setPen(QPen(alpha(pal["line"], 0.9), 1))
        x = self.width() // 2
        p.drawLine(x, 4, x, self.height() - 4)
