# SPDX-License-Identifier: GPL-3.0-or-later
"""The main application pages. Each page reads/writes ``ctx.store.vault`` and
calls ``ctx.changed()`` after a mutation (marks dirty, schedules autosave and
refreshes the other pages)."""
from __future__ import annotations

import datetime as dt
import math
import time

from PyQt6.QtCore import QEasingCurve, QPointF, QRectF, QSize, Qt, QTimer, QVariantAnimation, pyqtSignal
from PyQt6.QtCore import QEvent, QPoint
from PyQt6.QtWidgets import QApplication, QStyle, QStyledItemDelegate
from PyQt6.QtGui import QColor, QFont, QPen
from PyQt6.QtGui import QPainter, QPixmap
from .fx_widgets import Combo, IconToolButton, _fpal, GlowSearch, color_hex
from PyQt6.QtWidgets import (QAbstractItemView, QFrame, QGridLayout, QHBoxLayout, QHeaderView,
                             QLabel, QLineEdit, QListWidget, QListWidgetItem, QScrollArea,
                             QVBoxLayout, QWidget)

from ..core import jalali, logic
from ..core.jalali import fa
from .voice import VOICE
from . import dialogs, flip, micro, moments
from .motion_widgets import HoldButton, JellyRadio
from .empty import EmptyOverlay
from .premium import (accent_for, pmenu, TaskRowDelegate, EmptyList, FocusDial, GoalCard, EmptyArt, HabitCard, HabitHeatmap, KpiTile, RoundButton,
                      DayStat)
from .calendar_view import CalendarPage  # noqa: F401  (re-exported)
from .paginator import Paginator
from .task_table import (COL_ACT, COL_CAT, COL_CHECK, COL_DUE, COL_PRIO, COL_STATUS, COL_TAGS, COL_TITLE, HoverTable, TaskCellDelegate)
from . import icons
from .anim import MOTION
from .tokens import PAGE, READ_MAX, TABLE_MAX
from .premium import alpha
from .semantic import goal_color
from .system import BAR_H, ChipCombo, ChipToggle, ChoiceTabs, ColHead, page_head, toolbar
from .theme import AL_R, PALETTES
from .theme import rr as _rad
from .widgets import button, card, label, one_accent
from .tokens import MS_LARGE, MS_MICRO, MS_PANEL  # noqa: F401  (motion language, Phase 05)

UR = Qt.ItemDataRole.UserRole


class Page(QWidget):
    title = ""

    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx

    @property
    def v(self) -> dict:
        return self.ctx.store.vault

    def refresh(self) -> None:  # override
        pass

    def one_accent(self) -> None:
        one_accent(self)

    def showEvent(self, e) -> None:  # noqa: N802
        self._flip_shown = time.monotonic()               # list motion waits until the page's own entrance is over
        super().showEvent(e)
        QTimer.singleShot(60, self.one_accent)             # children only count as visible once the page is shown

    def header(self, text, *right: QWidget, sub=None):
        """The page's opening block: title, optional subtitle, actions and the engraved rule (see ``system.page_head``)."""
        return page_head(text, sub, *right)


def _tipped(b, tip: str):
    b.setToolTip(tip)
    return b


def _wrap(lw: QListWidget) -> None:
    lw.setWordWrap(True)
    lw.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    lw.setTextElideMode(Qt.TextElideMode.ElideNone)


def _task_line(x: dict) -> str:
    s = x.get("title", "")
    if x.get("timeFrom"):
        s = f"{fa(x['timeFrom'])}  {s}"
    return s


def _color(theme: str, key: str) -> QColor:
    return QColor(PALETTES[theme][key])


# ============================================================== TODAY ======
class TodayPage(Page):
    """Today, as one reading column (docs/design/DESIGN_SYSTEM.md, Phase 03): the date set large with one ring and three
    quiet figures beside it, the quick-add line, the «now» band, then ONE sheet that holds the day's list - an
    «overdue» section only when there is something overdue, then «today». No row of boxed tiles, no half-empty card."""
    title = "امروز"

    def __init__(self, ctx):
        super().__init__(ctx)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(*PAGE)
        outer.setSpacing(0)
        column = QWidget()
        column.setObjectName("PageColumn")             # see-through: the room's light runs under the reading column
        column.setMaximumWidth(READ_MAX)
        outer.addStretch(0)                                       # spacers only take what the capped column cannot use
        outer.addWidget(column, 1)
        outer.addStretch(0)
        lay = QVBoxLayout(column)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        from .today_kit import DayTimeline, GlowPanel
        self.hero = GlowPanel(glow=True, radius=20)                # the page's first glow object (scarcity rule, Phase 03.3)
        hl = QVBoxLayout(self.hero)
        hl.setContentsMargins(26, 20, 26, 18)
        hl.setSpacing(10)
        head = QHBoxLayout()                                     # RTL: the date is at the start (right), figures at the end
        head.setSpacing(18)
        names = QVBoxLayout()
        names.setSpacing(0)
        self.day_lb = label("", "Muted")
        self.date_lb = label("", "Display")
        self.sub_lb = label("", "Muted")
        for w in (self.day_lb, self.date_lb, self.sub_lb):
            names.addWidget(w)
        head.addLayout(names)
        head.addStretch(1)
        self.tiles = {"today": DayStat("accent", ring=True), "overdue": DayStat("danger"),
                      "open": DayStat("muted"), "done": DayStat("success")}
        for i, key in enumerate(("today", "overdue", "open", "done")):
            if i:
                sep = QFrame()
                sep.setObjectName("Hair")
                sep.setFixedSize(1, 30)
                head.addWidget(sep, 0, Qt.AlignmentFlag.AlignVCenter)
            head.addWidget(self.tiles[key], 0, Qt.AlignmentFlag.AlignBottom)
        hl.addLayout(head)
        for w in self.hero.findChildren(QWidget):                 # the panel paints; its labels must not repaint the page colour
            if isinstance(w, QLabel):
                w.setStyleSheet("background: transparent;")
        lay.addWidget(self.hero)
        from .system import EngravedRule
        lay.addWidget(EngravedRule())                             # the page-header rule every page opens with

        self.habit_row = QWidget()                               # today's habits as tick chips; hidden when there are none
        self.habit_row.setStyleSheet("background: transparent;")
        self._habit_lay = QHBoxLayout(self.habit_row)
        self._habit_lay.setContentsMargins(2, 0, 2, 0)
        self._habit_lay.setSpacing(8)
        lay.addWidget(self.habit_row)

        add_row = QHBoxLayout()
        add_row.setSpacing(8)
        self.quick = QLineEdit()
        self.quick.setPlaceholderText("چه کاری برای امروز داری؟  (Enter برای افزودن)")
        self.quick.setMinimumHeight(38)
        self.quick.returnPressed.connect(self._quick_add)
        add_row.addWidget(self.quick, 1)
        more = button("تسک با جزئیات…", slot=lambda: ctx.new_task(jalali.today_jalali()))
        more.setMinimumHeight(38)
        add_row.addWidget(more)
        lay.addLayout(add_row)

        from .today_band import NowBand
        self.band = NowBand(ctx)
        lay.addWidget(self.band)

        sheet = QWidget()                                        # the day's list sits on the page: sections, not a box
        sheet.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        sl = QVBoxLayout(sheet)
        sl.setContentsMargins(4, 6, 4, 0)
        sl.setSpacing(4)
        self._card_today = sheet
        self._card_over = QWidget()                              # the overdue section: shown only when something is overdue
        for w in (sheet, self._card_over):
            w.setStyleSheet("background: transparent;")
        ol = QVBoxLayout(self._card_over)
        ol.setContentsMargins(0, 0, 0, 8)
        ol.setSpacing(2)
        self.h_over = ColHead("عقب‌افتاده", "danger")
        ol.addWidget(self.h_over)
        self.overdue = EmptyList("check", "هیچ کار عقب‌افتاده‌ای نیست", "عالی! همه‌چیز سر موعد است.")
        ol.addWidget(self.overdue)
        sl.addWidget(self._card_over)
        self.h_today = ColHead("امروز", "muted")
        sl.addWidget(self.h_today)
        self.today = EmptyList("calendar", "امروز چیزی برنامه‌ریزی نشده", "از نوار بالا یک کار سریع اضافه کن.")
        sl.addWidget(self.today, 1)
        self.today_empty = EmptyOverlay(self.today.viewport(), "calendar")
        self.today.overlay = self.today_empty
        self._was_all_done = None
        body = QHBoxLayout()
        body.setSpacing(18)
        body.addWidget(sheet, 1)
        self.timeline = DayTimeline()
        self.timeline.picked.connect(lambda tid: ctx.edit_task_id(tid))
        body.addWidget(self.timeline, 0)
        self.timeline.hide()
        self._column = column
        lay.addLayout(body, 1)
        for lw in (self.overdue, self.today):
            _wrap(lw)
            lw.setItemDelegate(TaskRowDelegate(lw))
            lw.setFrameShape(QFrame.Shape.NoFrame)
            lw.setStyleSheet("QListWidget { background: transparent; border: none; }")
            lw.setMouseTracking(True)
            lw.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
            lw.itemChanged.connect(self._toggled)
            lw.itemDoubleClicked.connect(lambda it: ctx.edit_task_id(it.data(UR)))
        self.overdue.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._busy = False

    def _fit_overdue(self) -> None:
        """The overdue section is as tall as its rows (up to four, then it scrolls): the sheet never reserves empty space."""
        lw = self.overdue
        n = lw.count()
        h = sum(lw.sizeHintForRow(i) for i in range(min(n, 4))) + 4 if n else 0
        lw.setFixedHeight(max(0, h))
        lw.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded if n > 4 else Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def _quick_add(self) -> None:
        t = self.quick.text().strip()
        if not t:
            return
        self.v["tasks"].append(logic.new_task(t, due=jalali.today_jalali()))
        self.quick.clear()
        self.ctx.changed()

    def _toggled(self, it: QListWidgetItem) -> None:
        if self._busy:
            return
        x = next((t for t in self.v["tasks"] if t["id"] == it.data(UR)), None)
        if x:
            logic.set_done(self.v, x, it.checkState() == Qt.CheckState.Checked)
            self.ctx.changed()

    def _fill(self, lw: QListWidget, tasks: list[dict]) -> None:
        lw.clear()
        today = dt.date.today()
        for x in tasks:
            it = QListWidgetItem(x.get("title", ""))
            it.setFlags(it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            it.setCheckState(Qt.CheckState.Checked if x.get("done") else Qt.CheckState.Unchecked)
            it.setData(UR, x["id"])
            parts = []
            if x.get("timeFrom"):
                parts.append(fa(x["timeFrom"]) + (f"–{fa(x['timeTo'])}" if x.get("timeTo") else ""))
            d = logic.task_date(x)
            if d and d < today:
                parts.append(jalali.label(x.get("due")))
            parts.append(logic.CAT_LABEL.get(x.get("cat"), ""))
            it.setData(UR + 1, "  ·  ".join(t for t in parts if t))
            it.setData(UR + 2, x.get("pr"))
            it.setData(UR + 3, bool(d and d < today))
            it.setData(UR + 6, color_hex(x.get("color")))
            lw.addItem(it)

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        self._busy = True
        today = dt.date.today()
        j = jalali.today_jalali()
        self.day_lb.setText(f"{jalali.WEEKDAYS_FA[jalali.weekday_index(today)]}  ·  {fa(j['jy'])}")
        self.date_lb.setText(f"{fa(j['jd'])} {jalali.MONTHS_FA[j['jm'] - 1]}")
        self.date_lb.setAccessibleName(f"{jalali.WEEKDAYS_FA[jalali.weekday_index(today)]}، {fa(j['jd'])} {jalali.MONTHS_FA[j['jm'] - 1]} {fa(j['jy'])}")
        tasks = self.v["tasks"]
        over = [x for x in tasks if logic.is_overdue(x, today) and not logic.is_event(x)]
        todays = [x for x in logic.tasks_on(self.v, today)]
        moving = flip.gate(self, ())
        b1, b2 = (flip.capture(self.overdue), flip.capture(self.today)) if moving else (None, None)
        self._fill(self.overdue, sorted(over, key=lambda x: logic.task_date(x)))
        self._fill(self.today, todays)
        flip.play(self.overdue, b1)
        flip.play(self.today, b2)
        self._fit_overdue()
        self.h_over.set("عقب‌افتاده", len(over))
        self.h_today.set("امروز", len(todays))
        self.today_empty.show_for(not todays, "امروز چیزی برنامه‌ریزی نشده", "یک کار برای امروز اضافه کن.",
                                  "＋ تسک برای امروز", lambda: self.ctx.new_task(jalali.today_jalali()))
        done_today = sum(1 for x in tasks if x.get("done") and x.get("doneAt") and
                         self._is_today(x["doneAt"]))
        left = sum(1 for x in todays if not x.get("done"))
        n_today = len(todays)
        self.tiles["today"].set(fa(left), "مانده برای امروز", ((n_today - left) / n_today) if n_today else 0.0)
        self.tiles["overdue"].set(fa(len(over)), "عقب‌افتاده")
        self.tiles["open"].set(fa(sum(1 for x in tasks if not x.get("done") and not x.get("archived"))), "تسک باز")
        self.tiles["done"].set(fa(done_today), "انجام‌شده امروز")
        all_done = bool(todays) and not left
        if all_done and self._was_all_done is False and moving:      # the moment the last open task gets ticked
            moments.celebrate(self._card_today)
            moments.seal_day(self)
        self._was_all_done = all_done
        self._fill_habits(today)
        self._sync_timeline(todays)
        self._card_over.setVisible(bool(over))                       # nothing overdue: the empty card gives its room to today
        self.band.set_state(self.v, n_today - left, n_today)
        hour = dt.datetime.now().hour
        hi = "صبح بخیر" if 5 <= hour < 12 else "ظهر بخیر" if 12 <= hour < 16 else "عصر بخیر" if 16 <= hour < 20 else "شب بخیر"
        nxt = self._next_timed(todays)
        body = (VOICE["day_done"] if todays and not left else             # the count lives in the ring beside the date
                ("" if left else "امروز چیزی برنامه‌ریزی نشده."))
        parts = [hi, body, f"کار بعدی: «{nxt['title'][:28]}» ساعت {fa(nxt['timeFrom'])}" if nxt else ""]
        self.sub_lb.setText("  ·  ".join(x for x in parts if x))
        self.sub_lb.setToolTip(self.sub_lb.text())
        self._busy = False

    TIMELINE_MIN = 840                                           # below this page width the timeline gives its room back

    def _fill_habits(self, today: dt.date) -> None:
        from .today_kit import HabitChip
        lay = self._habit_lay
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        habits = self.v.get("habits") or []
        key = today.isoformat()
        room = max(300, self._column.width()) - 4
        used, shown = 0, 0
        for h in habits:
            c = HabitChip(h["id"], h.get("name", ""), key in (h.get("log") or {}))
            w = c.sizeHint().width() + lay.spacing()
            if shown and used + w > room - 44:                   # the rest folds into «+N» instead of running off the page
                c.deleteLater()
                break
            c.clicked.connect(lambda _=False, hh=h: self._tick_habit(hh))
            lay.addWidget(c)
            used += w
            shown += 1
        if len(habits) > shown:
            lay.addWidget(label(f"+{fa(len(habits) - shown)}", "Muted"))
        lay.addStretch(1)
        self.habit_row.setVisible(bool(habits))

    def _tick_habit(self, h: dict) -> None:
        logic.habit_toggle(h, dt.date.today())
        self.ctx.changed()

    def _sync_timeline(self, todays: list[dict] | None = None) -> None:
        """Timed tasks of today as a vertical day column beside the list - only when there are some and the page is wide."""
        if todays is None:
            todays = list(logic.tasks_on(self.v, dt.date.today()))
        n = self.timeline.set_tasks(todays)
        wide = self.width() >= self.TIMELINE_MIN
        self.timeline.setVisible(bool(n) and wide)
        self._column.setMaximumWidth(TABLE_MAX if (n and wide) else READ_MAX)
        if n and wide:
            self.timeline.scroll_to_now()

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        if self.ctx.store.is_unlocked and hasattr(self, "timeline"):
            if abs(self._column.width() - getattr(self, "_habit_w", 0)) > 40:
                self._habit_w = self._column.width()
                self._fill_habits(dt.date.today())
            wide = self.width() >= self.TIMELINE_MIN
            if wide != (self.timeline.isVisibleTo(self) or False) and self.timeline.canvas.items:
                self._sync_timeline()

    @staticmethod
    def _next_timed(todays: list[dict]) -> dict | None:
        """The next not-yet-done task of today that has a start time in the future."""
        now = dt.datetime.now().strftime("%H:%M")
        c = [x for x in todays if not x.get("done") and x.get("timeFrom") and str(x["timeFrom"]) >= now]
        return min(c, key=lambda x: str(x["timeFrom"])) if c else None

    @staticmethod
    def _is_today(iso: str) -> bool:
        try:
            return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone().date() == dt.date.today()
        except ValueError:
            return False


# ============================================================== TASKS ======
class TasksPage(Page):
    title = "تسک‌ها"

    def __init__(self, ctx):
        super().__init__(ctx)
        outer = QHBoxLayout(self)                                 # a very wide window keeps the list in one glance (TABLE_MAX)
        outer.setContentsMargins(*PAGE)
        outer.setSpacing(0)
        column = QWidget()
        column.setObjectName("PageColumn")             # see-through: the room's light runs under the reading column
        column.setMaximumWidth(TABLE_MAX)
        outer.addStretch(0)                                       # spacers only take what the capped column cannot use
        outer.addWidget(column, 1)
        outer.addStretch(0)
        lay = QVBoxLayout(column)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        self.sub = label("", "Muted")
        lay.addLayout(self.header("تسک‌ها", _tipped(button("＋ تسک جدید", "Primary", lambda: ctx.new_task(None)), "تسک جدید  Ctrl+N"), sub=self.sub))
        self.q = GlowSearch()
        self.q.setFixedHeight(BAR_H)
        self.q.setMinimumWidth(170)
        self.status = ChoiceTabs()
        for k, t in (("open", "باز"), ("done", "انجام‌شده"), ("all", "همه")):
            self.status.addItem(t, k)
        self.cat = ChipCombo("دسته")
        self.cat.addItem("همه‌ی دسته‌ها", "all")
        for k, t in logic.CATEGORIES:
            self.cat.addItem(t, k)
        self.pr = ChipCombo("اولویت")
        self.pr.addItem("همه‌ی اولویت‌ها", "all")
        for k, t in logic.PRIORITIES:
            self.pr.addItem(t, k)
        self.tag = ChipCombo("برچسب")
        self.group = ChipToggle("گروه‌بندی")                      # today / this week / later sections
        self.group.setChecked(bool(ctx.prefs.get("group_tasks", True)))
        self.group.setToolTip("گروه‌بندی بر اساس موعد")
        self.group.toggled.connect(lambda on: (ctx.set_pref("group_tasks", bool(on)), self.refresh()))
        lay.addLayout(toolbar(self.q, self.status, self.cat, self.pr, self.tag, self.group, stretch_first=True))
        self.table = HoverTable(0, 8, "tasks", "تسکی پیدا نشد", "فیلترها را تغییر بده یا یک تسک تازه بساز.")
        self.empty = EmptyOverlay(self.table.viewport(), "tasks")
        self.table.overlay = self.empty                                # the table then skips its own painted empty state
        self.table.setHorizontalHeaderLabels(["", "عنوان", "دسته", "اولویت", "وضعیت", "موعد", "برچسب", ""])
        self.table.verticalHeader().setVisible(False)
        self.table.setItemDelegate(TaskCellDelegate(self.table))
        self.table.actionRequested.connect(self._row_action)
        self.table.resized.connect(self._fit_columns)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        hh = self.table.horizontalHeader()
        hh.setDefaultAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeading)
        hh.setHighlightSections(False)
        hh.setFixedHeight(38)
        self.apply_density(False)
        self.table.setShowGrid(False)
        self.table.setMouseTracking(True)
        self.table.setFrameShape(QFrame.Shape.NoFrame)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for i, wpx in ((COL_CHECK, 52), (COL_CAT, 112), (COL_PRIO, 100), (COL_STATUS, 124), (COL_DUE, 130),
                       (COL_TAGS, 150), (COL_ACT, 128)):                          # roomy fixed columns → no huge dead gap
            hh.setSectionResizeMode(i, QHeaderView.ResizeMode.Fixed)
            self.table.setColumnWidth(i, wpx)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu)
        self.table.doubleClicked.connect(self._dbl)
        self.table.previewRequested.connect(self._peek)
        self.table.model().checkToggled.connect(self._check)
        self.table.model().titleEdited.connect(lambda tid, t: QTimer.singleShot(0, lambda: self._rename(tid, t)))
        self.bulk = QFrame()
        self.bulk.setObjectName("FloatBar")                    # a floating action bar (Phase 06), not another bordered card
        bl = QHBoxLayout(self.bulk)
        bl.setContentsMargins(14, 8, 10, 8)
        self.bulk_lb = label("", "")
        bl.addWidget(self.bulk_lb)
        bl.addStretch(1)
        bl.addWidget(button("انجام شد", "Primary", lambda: self._bulk_done()))
        bl.addWidget(button("سطل زباله", "Danger", lambda: self._delete_selected()))
        bl.addWidget(button("لغو انتخاب", "Link", lambda: self.table.clearSelection()))
        self.bulk.hide()
        lay.addWidget(self.bulk)
        lay.addWidget(self.table, 1)
        self.table.selectionModel().selectionChanged.connect(lambda *_: self._sync_bulk())
        self.count = self.sub                                   # the count lives in the header now
        for w in (self.status, self.cat, self.pr, self.tag):
            w.currentIndexChanged.connect(lambda _=0: self.refresh())
        self._q_timer = QTimer(self, singleShot=True, interval=140)      # type freely: one refresh after a pause
        self._q_timer.timeout.connect(self.refresh)
        self.q.textChanged.connect(lambda _=0: self._q_timer.start())
        self.table.deleteRequested.connect(self._delete_selected)     # Enter/Delete only while the table has focus
        self._busy = False

    def apply_density(self, refresh: bool = True) -> None:
        """Comfortable (46 px) or compact (36 px) rows - for people with a lot of tasks."""
        TaskCellDelegate.ROW_H = 36 if self.ctx.prefs.get("density") == "compact" else 46
        self.table.verticalHeader().setDefaultSectionSize(TaskCellDelegate.ROW_H)
        if refresh:
            self.refresh()

    def _peek(self, row: int) -> None:
        from .peek import TaskPeek
        tid = self.table.task_id(row)
        x = next((t for t in self.v["tasks"] if t["id"] == tid), None)
        if x is None:
            return
        old = getattr(self, "_peek_w", None)
        if old is not None:
            try:
                old.close()
            except RuntimeError:
                pass
        rect = self.table.visualRect(self.table.model().index(row, COL_TITLE))
        w = self._peek_w = TaskPeek(self, x)
        anchor = self.table.viewport().mapToGlobal(rect.center())
        w.show_at(QPoint(anchor.x() - w.width() // 2, anchor.y() + 18))

    def _dbl(self, idx) -> None:
        """Double-click on the title renames in place; anywhere else opens the full editor."""
        if idx.column() == COL_TITLE:
            self.table.edit_title(idx.row())
        else:
            self.ctx.edit_task_id(self.table.task_id(idx.row()))

    def _rename(self, tid: str, text: str) -> None:
        text = " ".join(text.split())
        x = next((t for t in self.v["tasks"] if t["id"] == tid), None)
        if not x or not text or text == x.get("title"):
            return                                                  # empty / unchanged: keep the old title
        rec = self.ctx.snapshot([tid])
        x["title"] = text[:300]
        self.ctx.changed("عنوان عوض شد", undo=rec)

    def _ids(self) -> list[str]:
        return [self.table.task_id(r) for r in self.table.selected_rows()]

    def _sync_bulk(self) -> None:
        """A slim action bar appears once two or more rows are selected."""
        n = len(self.table.selected_rows())
        self.bulk_lb.setText(f"{fa(n)} تسک انتخاب شده")
        was = self.bulk.isVisible()
        self.bulk.setVisible(n >= 2)
        if n >= 2 and not was:
            micro.reveal(self.bulk)
        self.one_accent()

    def _bulk_done(self) -> None:
        ids = set(self._ids())
        rec = self.ctx.snapshot(ids)
        for x in [t for t in self.v["tasks"] if t["id"] in ids]:
            logic.set_done(self.v, x, True)
        self.ctx.changed(f"{fa(len(ids))} تسک انجام شد", undo=rec)

    def _clear_filters(self) -> None:
        for w in (self.status, self.cat, self.pr, self.tag):
            w.blockSignals(True)
            w.setCurrentIndex(0)
            w.blockSignals(False)
        self.q.setText("")
        self.refresh()

    def _sync_empty(self, rows) -> None:
        """Nothing to show: say why and offer the one action that fixes it."""
        if rows:
            self.empty.show_for(False)
            return
        narrowed = bool(self.q.text().strip()) or any(w.currentIndex() > 0 for w in (self.cat, self.pr, self.tag))
        status = self.status.currentData()
        if not self.v["tasks"]:
            self.empty.show_for(True, "هنوز تسکی نداری", "اولین تسکت را بساز — با Ctrl+N هم از هر جا می‌شود.",
                                "＋ اولین تسک را بساز", lambda: self.ctx.new_task(None))
        elif narrowed:
            self.empty.show_for(True, "چیزی با این فیلترها پیدا نشد", "جستجو یا فیلترها را عوض کن.",
                                "پاک کردن فیلترها", self._clear_filters)
        elif status == "open":                                     # tasks exist, none open: that is good news, say so
            self.empty.show_for(True, "همه‌ی کارها انجام شده", "چیزی باز نمانده. تسک تازه‌ای بساز یا انجام‌شده‌ها را مرور کن.",
                                "＋ تسک جدید", lambda: self.ctx.new_task(None))
        else:                                                      # "done" but nothing finished yet
            self.empty.show_for(True, "هنوز چیزی انجام نشده", "تسکی که تیک بزنی اینجا جمع می‌شود.",
                                "نشان‌دادن تسک‌های باز", self._clear_filters)

    def _fit_columns(self) -> None:
        """Narrow windows drop the least important columns first so the title always keeps room to breathe."""
        w = self.table.viewport().width() or self.width() - 48
        self.table.setColumnHidden(COL_TAGS, w < 1010)
        self.table.setColumnHidden(COL_CAT, w < 800)

    def _row_action(self, row: int, kind: str) -> None:
        tid = self.table.task_id(row)
        if tid is None:
            return
        if kind == "edit":
            self.ctx.edit_task_id(tid)
        elif kind == "delete":
            x = next((t for t in self.v["tasks"] if t["id"] == tid), None)
            if x:
                rec = self.ctx.snapshot([tid])
                logic.remove_task(self.ctx.store, x)
                self.ctx.changed("۱ تسک به سطل زباله رفت", undo=rec)
        else:
            rect = self.table.visualRect(self.table.model().index(row, COL_ACT))
            self._open_menu([tid], self.table.viewport().mapToGlobal(rect.bottomRight()))

    def _check(self, tid: str, on: bool) -> None:
        x = next((t for t in self.v["tasks"] if t["id"] == tid), None)
        if x:
            logic.set_done(self.v, x, on)
            self.ctx.changed()

    def _delete_selected(self) -> None:
        ids = self._ids()
        if not ids:
            return
        rec = self.ctx.snapshot(ids)
        for x in [t for t in self.v["tasks"] if t["id"] in ids]:
            logic.remove_task(self.ctx.store, x)
        self.ctx.changed(f"{fa(len(ids))} تسک به سطل زباله رفت", undo=rec)

    def _menu(self, pos) -> None:
        ids = self._ids()
        if not ids:
            return
        self._open_menu(ids, self.table.viewport().mapToGlobal(pos))

    def _open_menu(self, ids: list[str], global_pos) -> None:
        def trash() -> None:
            rec = self.ctx.snapshot(ids)
            for x in [t for t in self.v["tasks"] if t["id"] in ids]:
                logic.remove_task(self.ctx.store, x)
            self.ctx.changed(f"{fa(len(ids))} تسک به سطل زباله رفت", undo=rec)

        n = len(ids)
        m = pmenu(self, PALETTES[self.ctx.theme], [
            ("edit", "ویرایش", lambda: self.ctx.edit_task_id(ids[0]), False),
            None,
            ("calendar", "موعد: امروز", lambda: self._set_due(ids, 0), False),
            ("calendar", "موعد: فردا", lambda: self._set_due(ids, 1), False),
            ("calendar", "موعد: هفتهٔ بعد", lambda: self._set_due(ids, 7), False),
            ("calendar", "بدون موعد", lambda: self._set_due(ids, None), False),
            None,
            ("flag", "اولویت: زیاد", lambda: self._set_pr(ids, "high"), False),
            ("flag", "اولویت: معمولی", lambda: self._set_pr(ids, "normal"), False),
            ("flag", "اولویت: کم", lambda: self._set_pr(ids, "low"), False),
            None,
            ("kanban", "انتقال به «در حال انجام»", lambda: self._set_status(ids, "doing"), False),
            ("link", "کپی عنوان" if n == 1 else f"کپی عنوان {fa(n)} تسک", lambda: self._copy_titles(ids), False),
            None,
            ("trash", "انتقال به سطل زباله", trash, True)])
        m.exec(global_pos)

    def _set_due(self, ids, offset) -> None:
        rec = self.ctx.snapshot(ids)
        due = jalali.date_to_due(dt.date.today() + dt.timedelta(days=offset)) if offset is not None else None
        for x in self.v["tasks"]:
            if x["id"] in ids:
                x["due"] = dict(due) if due else None
                if not due:
                    x["dueEnd"] = None
                    x["timeFrom"] = x["timeTo"] = ""
                elif x.get("dueEnd") and jalali.due_to_date(x["dueEnd"]) and jalali.due_to_date(x["dueEnd"]) < jalali.due_to_date(due):
                    x["dueEnd"] = None                                   # a range can't end before its new start
        self.ctx.changed("موعد عوض شد", undo=rec)

    def _set_pr(self, ids, pr: str) -> None:
        rec = self.ctx.snapshot(ids)
        for x in self.v["tasks"]:
            if x["id"] in ids:
                x["pr"] = pr
        self.ctx.changed("اولویت عوض شد", undo=rec)

    def _copy_titles(self, ids) -> None:
        by = {t["id"]: t.get("title", "") for t in self.v["tasks"]}
        QApplication.clipboard().setText("\n".join(by[i] for i in ids if i in by))
        self.ctx.status_lb.setText("کپی شد")

    def _set_status(self, ids, st) -> None:
        rec = self.ctx.snapshot(ids)
        for x in self.v["tasks"]:
            if x["id"] in ids:
                logic.set_status(x, st)
        self.ctx.changed("وضعیت تسک عوض شد", undo=rec)

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        self._busy = True
        self.table.reset_hover()
        cur_tag = self.tag.currentData()
        self.tag.blockSignals(True)
        self.tag.clear()
        self.tag.addItem("همه‌ی برچسب‌ها", "")
        for t in logic.all_tags(self.v):
            self.tag.addItem("#" + t, t)
        self.tag.setCurrentIndex(max(0, self.tag.findData(cur_tag)))
        self.tag.blockSignals(False)
        self.tag.updateGeometry()
        rows = logic.filter_tasks(self.v, status=self.status.currentData(), cat=self.cat.currentData(),
                                  pr=self.pr.currentData(), q=self.q.text(), tag=self.tag.currentData() or "")
        # model/view: a reset is O(1); cells are derived lazily for the rows actually painted
        colors = {k: _color(self.ctx.theme, k) for k in ("muted", "danger", "text")}
        sig = (self.status.currentData(), self.cat.currentData(), self.pr.currentData(), self.q.text(), self.tag.currentData())
        before = flip.capture(self.table) if flip.gate(self, sig) else None
        self.table.model().set_rows(rows, colors, self.table.font(), grouped=self.group.isChecked(),
                                    open_only=self.status.currentData() == "open")
        flip.play(self.table, before)
        from .task_table import task_status
        self.table.setColumnHidden(COL_STATUS, not any(task_status(x) == "doing" for x in rows))     # a column that is empty says nothing
        self._sync_empty(rows)
        late = sum(1 for x in rows if logic.is_overdue(x))
        self.count.setText(f"{fa(len(rows))} مورد" + (f"  ·  {fa(late)} عقب‌افتاده" if late else ""))
        self._busy = False


# ============================================================ CALENDAR =====
# ============================================================= KANBAN ======
class KanbanCardDelegate(QStyledItemDelegate):
    """Paints each kanban item as one card of the board (Phase 04.8): a raised surface with a hairline, the title, and one
    quiet meta line (due date · category). Colour only for meaning: the task's own colour as a dot, a high priority as a
    small danger dot, an overdue date in the danger colour. No stripes, no chips.
    Roles: DisplayRole=title, UR+1=due text, UR+2=priority, UR+3=overdue?, UR+4=category label, UR+6=colour hex."""
    H = 70

    def sizeHint(self, opt, idx):  # noqa: N802, D401
        return QSize(120, self.H)

    def paint(self, p, opt, idx):  # noqa: D401
        pal = _fpal(opt.widget) if opt.widget is not None else PALETTES["dark"]
        p.save()
        p.setRenderHint(p.RenderHint.Antialiasing)
        r = QRectF(opt.rect).adjusted(2, 2, -2, -2)
        sel = bool(opt.state & QStyle.StateFlag.State_Selected)
        hov = bool(opt.state & QStyle.StateFlag.State_MouseOver)
        rad = min(_rad(11), 14)
        if KanbanList.dragging is not None and KanbanList.dragging == idx.data(UR):
            # the card in your hand has left its slot: only a dashed outline of where it was remains
            p.setPen(QPen(QColor(pal["faint"]), 1.2, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(r, rad, rad)
            p.restore()
            return
        p.setPen(QPen(QColor(pal["accent"] if sel else pal["edge"] if hov else pal["line"]), 1.2 if sel else 1))
        p.setBrush(QColor(pal["panel2"] if (hov or sel) else pal["panel"]))
        p.drawRoundedRect(r, rad, rad)
        rtl = opt.direction == Qt.LayoutDirection.RightToLeft if opt.widget is None else opt.widget.isRightToLeft()
        inner = r.adjusted(14, 11, -14, -10)
        x_dot = inner.right() - 4 if rtl else inner.left() + 4
        hexc = idx.data(UR + 6)
        title_r = QRectF(inner)
        if hexc:                                                   # the task's own colour: a dot before the title
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(hexc))
            p.drawEllipse(QPointF(x_dot, inner.top() + 10), 3.6, 3.6)
            title_r = inner.adjusted(0, 0, -14, 0) if rtl else inner.adjusted(14, 0, 0, 0)
        f = QFont(opt.font)
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        p.setPen(QColor(pal["text"]))
        fm = p.fontMetrics()
        title = fm.elidedText(idx.data(Qt.ItemDataRole.DisplayRole) or "", Qt.TextElideMode.ElideRight, int(title_r.width()))
        p.drawText(QRectF(title_r.left(), title_r.top(), title_r.width(), 20), AL_R | Qt.AlignmentFlag.AlignVCenter, title)
        f2 = QFont(opt.font)
        f2.setPointSizeF(max(8.0, f2.pointSizeF() - 1.5))
        p.setFont(f2)
        y = inner.bottom() - 18
        parts: list[tuple[str, str]] = []
        due, over = idx.data(UR + 1), bool(idx.data(UR + 3))
        if due:
            parts.append((due, pal["danger"] if over else pal["muted"]))
        cat = idx.data(UR + 4)
        if cat:
            parts.append((cat, pal["faint"]))
        x = inner.right()
        fm2 = p.fontMetrics()
        if idx.data(UR + 2) == "high":                             # high priority: one small danger dot leads the line
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["danger"]))
            cx = (x - 3) if rtl else (inner.left() + 3)
            p.drawEllipse(QPointF(cx, y + 9), 3, 3)
            if rtl:
                x -= 12
        left = inner.left() + (12 if (not rtl and idx.data(UR + 2) == "high") else 0)
        text = "  ·  ".join(t for t, _c in parts)
        if rtl:
            for i, (t, c) in enumerate(parts):
                seg = t if i == 0 else "  ·  " + t
                w = fm2.horizontalAdvance(seg)
                p.setPen(QColor(c if i == 0 or True else pal["muted"]))
                p.drawText(QRectF(x - w, y, w + 1, 18), AL_R | Qt.AlignmentFlag.AlignVCenter, seg)
                x -= w
        elif text:
            p.setPen(QColor(parts[0][1]))
            p.drawText(QRectF(left, y, inner.right() - left, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       fm2.elidedText(text, Qt.TextElideMode.ElideRight, int(inner.right() - left)))
        p.restore()


class KanbanList(QListWidget):
    dropped = pyqtSignal(str, str)   # task id, column
    dragging: str | None = None      # id of the card being carried (its slot draws as a dashed ghost)

    def __init__(self, col: str):
        super().__init__()
        self.col = col
        self._ovk = 0.0                                   # how strongly this column is lit as a drop target
        self._ov = QVariantAnimation(self)
        self._ov.setDuration(MS_MICRO)
        self._ov.setEasingCurve(QEasingCurve(QEasingCurve.Type.OutCubic))
        self._ov.valueChanged.connect(self._ov_step)
        self.drop_row: int | None = None                  # where the carried card will land (its sort position)
        self.slot_of = None                               # set by the page: task id -> row it would take in this column
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setSpacing(3)
        self.setMouseTracking(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setStyleSheet("QListWidget{background:transparent;border:none;}")
        self.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        self.setItemDelegate(KanbanCardDelegate(self))
        _wrap(self)
        from .grid_glow import GridGlow
        self._grid = GridGlow(self.viewport(), cell=20, active=lambda: self.count() == 0, strength=0.8)

    def startDrag(self, actions):  # noqa: N802
        """The card you carry is lifted: tilted a few degrees with a deep soft shadow underneath."""
        from PyQt6.QtCore import QPoint
        from PyQt6.QtGui import QCursor, QDrag, QPainter as _P
        it = self.currentItem()
        if it is None:
            return super().startDrag(actions)
        rect = self.visualItemRect(it)
        card = self.viewport().grab(rect)
        dpr, pad = card.devicePixelRatio(), 18
        out = QPixmap(int((rect.width() + 2 * pad) * dpr), int((rect.height() + 2 * pad) * dpr))
        out.setDevicePixelRatio(dpr)
        out.fill(Qt.GlobalColor.transparent)
        q = _P(out)
        q.setRenderHint(_P.RenderHint.Antialiasing)
        q.translate(pad + rect.width() / 2, pad + rect.height() / 2)
        q.rotate(-2.0)
        q.translate(-rect.width() / 2, -rect.height() / 2)
        q.setPen(Qt.PenStyle.NoPen)
        for grow, dy, a in ((0, 6, 54), (4, 10, 30), (9, 15, 16)):
            q.setBrush(QColor(0, 0, 0, a))
            q.drawRoundedRect(QRectF(-grow, dy - grow, rect.width() + 2 * grow, rect.height() + 2 * grow), 12 + grow, 12 + grow)
        q.setOpacity(0.97)
        q.drawPixmap(0, 0, card)
        q.end()
        drag = QDrag(self)
        drag.setMimeData(self.mimeData(self.selectedItems()))
        drag.setPixmap(out)
        hot = self.viewport().mapFromGlobal(QCursor.pos()) - rect.topLeft()
        drag.setHotSpot(QPoint(hot.x() + pad, hot.y() + pad))
        KanbanList.dragging = it.data(UR)
        self.viewport().update()
        try:
            drag.exec(Qt.DropAction.MoveAction)
        finally:
            KanbanList.dragging = None
            self.viewport().update()
            self.set_target(False)

    # ---- the column under the card lights up as a drop target, and a line shows where the card will land
    def _ov_step(self, v) -> None:
        self._ovk = float(v)
        self.viewport().update()

    def set_target(self, on: bool) -> None:
        goal = 1.0 if on else 0.0
        if not on:
            self.drop_row = None
        if goal == self._ovk or (self._ov.state() == QVariantAnimation.State.Running and self._ov.endValue() == goal):
            self.viewport().update()
            return
        if not MOTION[0]:
            self._ovk = goal
            self.viewport().update()
            return
        self._ov.stop()
        self._ov.setStartValue(self._ovk)
        self._ov.setEndValue(goal)
        self._ov.start()

    def _insert_y(self) -> float | None:
        if self.drop_row is None:
            return None
        n = self.count()
        if n == 0:
            return 8.0
        if self.drop_row >= n:
            return self.visualItemRect(self.item(n - 1)).bottom() + 3.0
        return self.visualItemRect(self.item(self.drop_row)).top() - 1.0

    def paintEvent(self, e):  # noqa: N802
        pal = _fpal(self)
        if self.count() == 0:
            p = QPainter(self.viewport())
            self._grid.paint(p, pal=pal)
            p.setPen(QColor(pal["faint"]))
            p.drawText(QRectF(self.viewport().rect()).adjusted(0, 0, 0, -40), Qt.AlignmentFlag.AlignCenter,
                       "کارتی اینجا نیست" if self._ovk < 0.5 else "اینجا رها کن")
            p.end()
        super().paintEvent(e)
        if self._ovk > 0.01:
            p = QPainter(self.viewport())
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            r = QRectF(self.viewport().rect()).adjusted(1, 1, -1, -1)
            p.setBrush(alpha(pal["accent"], 0.035 * self._ovk))
            p.setPen(QPen(alpha(pal["accent"], 0.45 * self._ovk), 1.2))
            p.drawRoundedRect(r, min(_rad(12), 14), min(_rad(12), 14))
            y = self._insert_y()
            if y is not None:                                   # the landing line, with a dot at the start edge
                a = alpha(pal["accent"], 0.95 * self._ovk)
                p.setPen(QPen(a, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawLine(QPointF(r.left() + 10, y), QPointF(r.right() - 10, y))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(a)
                p.drawEllipse(QPointF(r.right() - 10 if self.isRightToLeft() else r.left() + 10, y), 4, 4)

    def dragEnterEvent(self, e):  # noqa: N802
        if isinstance(e.source(), KanbanList):
            e.acceptProposedAction()
            if e.source() is not self and self.slot_of and KanbanList.dragging:
                self.drop_row = self.slot_of(KanbanList.dragging, self.col)
            self.set_target(e.source() is not self)

    def dragLeaveEvent(self, e):  # noqa: N802
        self.set_target(False)
        super().dragLeaveEvent(e)

    def dragMoveEvent(self, e):  # noqa: N802
        e.acceptProposedAction()

    def dropEvent(self, e):  # noqa: N802
        self.set_target(False)
        src = e.source()
        if isinstance(src, KanbanList) and src.currentItem():
            self.dropped.emit(src.currentItem().data(UR), self.col)
        e.setDropAction(Qt.DropAction.IgnoreAction)   # the page rebuilds the columns itself
        e.accept()


class KanbanLane(QWidget):
    """One column of the board: a quiet lane (no box inside a box) with its head, an inline quick-add line and the cards."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.over = False                                 # more cards than the column's work limit

    def paintEvent(self, _e):  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(QPen(alpha(pal["warn"], 0.55) if self.over else alpha(pal["line"], 0.7), 1))
        p.setBrush(alpha(pal["hover"], 0.55))
        p.drawRoundedRect(r, _rad(16), _rad(16))


class KanbanPage(Page):
    """The board (Phase 04.8, ideas studied in Butterfly and Linear): three lanes on the page, cards as the only raised
    objects, a «+» in each open lane's head for an inline quick add, an optional work-in-progress limit per lane (its count
    turns amber and the lane's edge warms when the lane is over it), and a landing line while a card is carried."""
    title = "کانبان"
    WIP_CHOICES = (0, 3, 5, 8)

    def __init__(self, ctx):
        super().__init__(ctx)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*PAGE)
        lay.setSpacing(12)
        lay.addLayout(self.header("تخته‌ی کانبان", _tipped(button("＋ تسک جدید", "Primary", lambda: ctx.new_task(None)), "تسک جدید  Ctrl+N"),
                                  sub=label("کارت را بکش و در ستون دیگر رها کن؛ یا روی آن راست‌کلیک کن.", "Muted")))
        cols = QHBoxLayout()
        cols.setSpacing(14)
        self.lists: dict[str, KanbanList] = {}
        self.heads: dict[str, ColHead] = {}
        self.lanes: dict[str, KanbanLane] = {}
        self.adds: dict[str, QLineEdit] = {}
        self.wip_lb: dict[str, QLabel] = {}
        for k, name in logic.KANBAN_COLS:
            lane = KanbanLane()
            l = QVBoxLayout(lane)
            l.setContentsMargins(10, 10, 10, 10)
            l.setSpacing(6)
            hr = QHBoxLayout()
            hr.setSpacing(4)
            h = ColHead(name, {"todo": "muted", "doing": "accent", "done": "ok"}.get(k, "muted"))
            h.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            h.customContextMenuRequested.connect(lambda pos, k=k: self._wip_menu(k))
            hr.addWidget(h, 1)
            wl = label("", "Muted")
            wl.setStyleSheet("background: transparent;")
            wl.hide()
            hr.addWidget(wl)
            if k != "done":
                more = IconToolButton("dots", "حد کار در جریان", size=28, variant="ghost")
                more.clicked.connect(lambda _=False, k=k: self._wip_menu(k))
                add = IconToolButton("plus", f"افزودن کارت به «{name}»", size=28, variant="ghost")
                add.clicked.connect(lambda _=False, k=k: self._open_add(k))
                hr.addWidget(more)
                hr.addWidget(add)
            l.addLayout(hr)
            if k != "done":
                ed = QLineEdit()
                ed.setPlaceholderText("عنوان کارت…  (Enter افزودن · Esc بستن)")
                ed.setMinimumHeight(36)
                ed.returnPressed.connect(lambda k=k: self._quick_add(k))
                ed.installEventFilter(self)
                ed.hide()
                l.addWidget(ed)
                self.adds[k] = ed
            lw = KanbanList(k)
            lw.slot_of = self._slot_of
            lw.dropped.connect(self._drop)
            lw.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            lw.customContextMenuRequested.connect(lambda pos, lw=lw: self._menu(lw, pos))
            lw.itemDoubleClicked.connect(lambda it: ctx.edit_task_id(it.data(UR)))
            l.addWidget(lw, 1)
            cols.addWidget(lane, 1)
            self.lists[k], self.heads[k], self.lanes[k], self.wip_lb[k] = lw, h, lane, wl
        lay.addLayout(cols, 1)

    # ---- quick add, inline in the lane
    def _open_add(self, k: str) -> None:
        ed = self.adds[k]
        ed.setVisible(not ed.isVisible() or bool(ed.text()))
        if ed.isVisible():
            ed.setFocus()

    def _quick_add(self, k: str) -> None:
        ed = self.adds[k]
        t = ed.text().strip()
        if not t:
            ed.hide()
            return
        x = logic.new_task(t)
        if k != "todo":
            logic.set_status(x, k)
        self.v["tasks"].append(x)
        ed.clear()                                                # stays open: several cards in a row
        self.ctx.changed()

    def eventFilter(self, o, e):  # noqa: N802
        from PyQt6.QtCore import QEvent
        if e.type() == QEvent.Type.KeyPress and e.key() == Qt.Key.Key_Escape and isinstance(o, QLineEdit):
            o.clear()
            o.hide()
            return True
        return super().eventFilter(o, e)

    # ---- work-in-progress limit (a view preference, not vault data)
    def wip(self, k: str) -> int:
        try:
            return int((self.ctx.prefs.get("kanban_wip") or {}).get(k, 0))
        except (TypeError, ValueError, AttributeError):
            return 0

    def set_wip(self, k: str, n: int) -> None:
        cur = dict(self.ctx.prefs.get("kanban_wip") or {})
        cur[k] = int(n)
        self.ctx.set_pref("kanban_wip", cur)
        self.refresh()

    def _wip_menu(self, k: str) -> None:
        if k == "done":
            return
        now = self.wip(k)
        ents = [("check" if n == now else "", "بدون حد" if n == 0 else f"حداکثر {fa(n)} کارت", lambda n=n: self.set_wip(k, n), False)
                for n in self.WIP_CHOICES]
        m = pmenu(self, PALETTES[self.ctx.theme], ents)
        h = self.heads[k]
        m.exec(h.mapToGlobal(h.rect().bottomLeft()))

    # ---- moving cards
    def _slot_of(self, tid: str, col: str) -> int:
        """The row the task would take in ``col`` (the board keeps each lane sorted by date)."""
        x = next((t for t in self.v["tasks"] if t["id"] == tid), None)
        lw = self.lists[col]
        if x is None:
            return lw.count()
        key = self._key(x)
        ids = [lw.item(i).data(UR) for i in range(lw.count())]
        by = {t["id"]: t for t in self.v["tasks"]}
        for i, other in enumerate(ids):
            o = by.get(other)
            if o is not None and self._key(o) > key:
                return i
        return len(ids)

    @staticmethod
    def _key(x: dict):
        return (logic.task_date(x) or dt.date.max, x.get("title", ""))

    def _drop(self, tid: str, col: str) -> None:
        x = next((t for t in self.v["tasks"] if t["id"] == tid), None)
        if x and logic.kanban_status(x) != col:
            if col == "done":
                logic.set_done(self.v, x, True)          # same as ticking it: a recurring task gets its next occurrence
            else:
                logic.set_status(x, col)
            self.ctx.changed()

    def _menu(self, lw: KanbanList, pos) -> None:
        it = lw.itemAt(pos)
        if not it:
            return
        ents = [("kanban", f"انتقال به «{name}»", lambda k=k, i=it.data(UR): self._drop(i, k), False)
                for k, name in logic.KANBAN_COLS if k != lw.col]
        ents += [None, ("edit", "ویرایش", lambda: self.ctx.edit_task_id(it.data(UR)), False)]
        m = pmenu(self, PALETTES[self.ctx.theme], ents)
        m.exec(lw.viewport().mapToGlobal(pos))

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        moving = flip.gate(self, ())
        before = {k: flip.capture(lw) for k, lw in self.lists.items()} if moving else {}
        self._fill()
        for k, lw in self.lists.items():
            flip.play(lw, before.get(k), spring=True)

    def _fill(self) -> None:
        by = {k: [] for k, _ in logic.KANBAN_COLS}
        for x in self.v["tasks"]:
            if not x.get("archived") and not logic.is_event(x):
                by[logic.kanban_status(x)].append(x)
        for k, name in logic.KANBAN_COLS:
            lw = self.lists[k]
            lw.clear()
            items = sorted(by[k], key=self._key)
            if k == "done":
                items = items[-60:]
            today = dt.date.today()
            for x in items:
                due = jalali.label(x.get("due"))
                d = logic.task_date(x)
                it = QListWidgetItem(x.get("title", ""))
                it.setData(UR, x["id"])
                it.setData(UR + 1, due + (f"  {fa(x['timeFrom'])}" if due and x.get("timeFrom") else ""))
                it.setData(UR + 2, x.get("pr"))
                it.setData(UR + 3, bool(d and d < today and k != "done"))
                it.setData(UR + 4, logic.CAT_LABEL.get(x.get("cat"), ""))
                it.setData(UR + 6, color_hex(x.get("color")))
                lw.addItem(it)
            n = len(by[k])
            self.heads[k].set(name, n)
            lim = self.wip(k) if k != "done" else 0
            over = bool(lim) and n > lim
            wl = self.wip_lb[k]
            wl.setVisible(bool(lim))
            wl.setText(f"حد {fa(lim)}" if lim else "")
            wl.setStyleSheet(f"background: transparent; color: {_fpal(self)['warn']};" if over else "background: transparent;")
            self.lanes[k].over = over
            self.lanes[k].update()


# ============================================================== NOTES ======
def _neg(s: str) -> str:
    return "".join(chr(0x10FFFF - ord(c)) for c in s)


def _empty_state(page, icon: str, title: str, sub: str, btn: str, slot) -> QWidget:
    from .grid_glow import GridSurface
    w = GridSurface()
    w.setMinimumHeight(360)
    l = QVBoxLayout(w)
    l.setContentsMargins(0, 48, 0, 48)
    l.setSpacing(10)
    l.addWidget(EmptyArt(icon), 0, Qt.AlignmentFlag.AlignHCenter)
    t = label(title, "H2")
    t.setAlignment(Qt.AlignmentFlag.AlignCenter)
    l.addWidget(t)
    m = label(sub, "Muted", True)
    m.setAlignment(Qt.AlignmentFlag.AlignCenter)
    l.addWidget(m)
    l.addSpacing(6)
    cta = button(btn, "Primary", slot)
    cta.setProperty("cta", True)
    l.addWidget(cta, 0, Qt.AlignmentFlag.AlignHCenter)
    return w


def _page_head(title: str, sub, *right: QWidget):
    return page_head(title, sub, *right)


def _scroll_area() -> tuple[QScrollArea, QVBoxLayout]:
    sc = QScrollArea()
    sc.setProperty("edges", True)
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.Shape.NoFrame)
    sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    inner = QWidget()
    for w in (inner, sc.viewport()):                    # see-through, like the reading column (Phase 06)
        w.setObjectName("PageColumn")
    sc.setObjectName("PageScroll")
    box = QVBoxLayout(inner)
    box.setContentsMargins(0, 0, 6, 0)
    box.setSpacing(12)
    box.addStretch(1)
    sc.setWidget(inner)
    return sc, box


def _clear(box: QVBoxLayout) -> None:
    while box.count() > 1:
        w = box.takeAt(0).widget()
        if w:
            w.hide()
            w.deleteLater()


class HabitsPage(Page):
    """Habits as a list on the page (reading column): figures instead of boxed tiles, one calm row per habit, and a year
    grid only once there is history to show."""
    title = "عادت‌ها"

    def __init__(self, ctx):
        super().__init__(ctx)
        self._open: set[str] = set()
        self._prev: dict[str, tuple] = {}
        outer = QHBoxLayout(self)
        outer.setContentsMargins(*PAGE)
        outer.setSpacing(0)
        column = QWidget()
        column.setObjectName("PageColumn")             # see-through: the room's light runs under the reading column
        column.setMaximumWidth(READ_MAX)
        outer.addStretch(0)
        outer.addWidget(column, 1)
        outer.addStretch(0)
        lay = QVBoxLayout(column)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        self.sub = label("", "Muted")
        lay.addLayout(_page_head("عادت‌ها", self.sub, button("＋ عادت جدید", "Primary", self._new)))
        kr = QHBoxLayout()
        kr.setSpacing(18)
        self.k_today = DayStat("accent", ring=True)
        self.k_streak = DayStat("muted")
        self.k_rate = DayStat("muted")
        self.k_total = DayStat("muted")
        for i, k in enumerate((self.k_today, self.k_streak, self.k_rate, self.k_total)):
            if i:
                sep = QFrame()
                sep.setObjectName("Hair")
                sep.setFixedSize(1, 30)
                kr.addWidget(sep, 0, Qt.AlignmentFlag.AlignVCenter)
            kr.addWidget(k, 0, Qt.AlignmentFlag.AlignBottom)
        kr.addStretch(1)
        lay.addLayout(kr)
        self.scroll, self.box = _scroll_area()
        lay.addWidget(self.scroll, 1)

    def _new(self) -> None:
        self.ctx.edit_habit(None)

    def _edit(self, h) -> None:
        self.ctx.edit_habit(h)

    def _delete(self, h) -> None:
        if dialogs.ask(self, "حذف عادت", f"«{h['name']}» به سطل زباله برود؟", True, "حذف"):
            self.ctx.store.trash_put("habit", h)
            self.v["habits"] = [x for x in self.v["habits"] if x["id"] != h["id"]]
            self.ctx.changed()

    def _tick(self, h, day: dt.date) -> None:
        logic.habit_toggle(h, day)
        self.ctx.changed()

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        for i in range(self.box.count() - 1):
            w = self.box.itemAt(i).widget()
            if isinstance(w, HabitCard):
                self._prev[w.hid] = w.ring.state
        _clear(self.box)
        habits = self.v["habits"]
        today = dt.date.today()
        tk = logic.iso_day(today)
        stats = [logic.habit_stats(h) for h in habits]
        done_n = sum(1 for h in habits if tk in (h.get("log") or {}))
        n = len(habits)
        left = [h["name"] for h in habits if tk not in (h.get("log") or {})]
        self.sub.setText("عادت‌های کوچک، نتیجه‌های بزرگ." if not n else "همه‌ی عادت‌های امروز انجام شد." if not left else
                         "مانده برای امروز: " + "، ".join(left[:2]) + (f" و {fa(len(left) - 2)} مورد دیگر" if len(left) > 2 else ""))
        self.k_today.set(f"{fa(done_n)}/{fa(n)}", "انجام‌شده‌ی امروز", done_n / n if n else 0)
        best = max(stats, key=lambda s: s["streak"], default=None)
        if best and best["streak"]:
            self.k_streak.set(f"{fa(best['streak'])} {'روز' if best['daily'] else 'هفته'}", "بلندترین رگه‌ی فعال")
        else:
            self.k_streak.set("—", "بلندترین رگه‌ی فعال")
        goal_sum = sum(s["goal"] for s in stats)
        rate = sum(min(s["week"], s["goal"]) for s in stats) / goal_sum if goal_sum else 0
        self.k_rate.set(fa(round(rate * 100)) + "٪", "تحقق هدف این هفته", rate)
        self.k_total.set(fa(sum(len(h.get("log") or {}) for h in habits)), "مجموع ثبت‌ها")
        if not habits:
            self.box.insertWidget(0, _empty_state(self, "habits", "هنوز عادتی نداری",
                                                  "با یک عادت کوچک شروع کن؛ هر روز فقط یک تیک.", "＋ اولین عادت", self._new))
            return
        hm = HabitHeatmap(habits)                              # on the page, not in a card; absent until there is history
        hm.setVisible(hm.has_history)
        self.box.insertWidget(0, hm)
        for i, h in enumerate(habits):
            self.box.insertWidget(i + 1, HabitCard(self, h, self._prev.get(h["id"]), h["id"] in self._open))


# =============================================================== GOALS =====
class GoalsPage(Page):
    """Goals as a list on the page (reading column): four figures instead of boxed tiles, one calm row per goal."""
    title = "هدف‌ها"

    def __init__(self, ctx):
        super().__init__(ctx)
        self._prev: dict[str, float] = {}
        self._exp: set[str] = set()
        outer = QHBoxLayout(self)
        outer.setContentsMargins(*PAGE)
        outer.setSpacing(0)
        column = QWidget()
        column.setObjectName("PageColumn")             # see-through: the room's light runs under the reading column
        column.setMaximumWidth(READ_MAX)
        outer.addStretch(0)
        outer.addWidget(column, 1)
        outer.addStretch(0)
        lay = QVBoxLayout(column)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        self.sub = label("", "Muted")
        from .notes_ui import Segmented
        self.view_sw = Segmented([("road", "calendar", "نقشه‌ی راه"), ("list", "rows", "فهرست")])
        self.view_sw.changed.connect(lambda _k: self._sync_view())
        lay.addLayout(_page_head("هدف‌ها و نقشه‌ی راه", self.sub, self.view_sw, button("＋ هدف جدید", "Primary", self._new)))
        kr = QHBoxLayout()
        kr.setSpacing(18)
        self.k_avg = DayStat("accent", ring=True)
        self.k_active = DayStat("muted")
        self.k_soon = DayStat("muted")
        self.k_done = DayStat("muted")
        for i, k in enumerate((self.k_avg, self.k_active, self.k_soon, self.k_done)):
            if i:
                sep = QFrame()
                sep.setObjectName("Hair")
                sep.setFixedSize(1, 30)
                kr.addWidget(sep, 0, Qt.AlignmentFlag.AlignVCenter)
            kr.addWidget(k, 0, Qt.AlignmentFlag.AlignBottom)
        kr.addStretch(1)
        lay.addLayout(kr)
        from .system import ChoiceTabs
        self.filter = ChoiceTabs()
        for k, t in [("all", "همه")] + list(logic.GOAL_HORIZONS):
            self.filter.addItem(t, k)
        self.filter.currentIndexChanged.connect(lambda _=0: self.refresh())
        fr = QHBoxLayout()
        fr.addWidget(self.filter)
        fr.addStretch(1)
        lay.addLayout(fr)
        self.scroll, self.box = _scroll_area()
        from .goals_road import RoadmapView
        from PyQt6.QtWidgets import QStackedWidget
        self.road = RoadmapView()
        self.road.opened.connect(self._edit)
        self.road_scroll = QScrollArea()
        self.road_scroll.setProperty("edges", True)
        self.road_scroll.setWidgetResizable(True)
        self.road_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.road_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.road_scroll.setWidget(self.road)
        self.road_scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.road_scroll.viewport().setStyleSheet("background:transparent;")
        self.road.setStyleSheet("background:transparent;")
        self.views = QStackedWidget()
        self.views.addWidget(self.road_scroll)
        self.views.addWidget(self.scroll)
        lay.addWidget(self.views, 1)
        self._has_goals = False

    def _sync_view(self) -> None:
        """The roadmap is the default view; with no goals the list shows its empty state instead (a bare axis says nothing)."""
        road = self.view_sw.cur == "road" and self._has_goals
        self.views.setCurrentWidget(self.road_scroll if road else self.scroll)

    def _new(self) -> None:
        self.ctx.edit_goal(None)

    def _edit(self, g) -> None:
        self.ctx.edit_goal(g)

    def _delete(self, g) -> None:
        if dialogs.ask(self, "حذف هدف", f"«{g['title']}» به سطل زباله برود؟ (تسک‌های وابسته حذف نمی‌شوند)", True, "حذف"):
            self.ctx.store.trash_put("goal", g)
            self.v["goals"] = [x for x in self.v["goals"] if x["id"] != g["id"]]
            self.ctx.changed()

    def _ms(self, m, on) -> None:
        m["done"] = bool(on)
        self.ctx.changed()

    def _expand(self, gid: str) -> None:
        self._exp ^= {gid}
        self.refresh()

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        for i in range(self.box.count() - 1):
            w = self.box.itemAt(i).widget()
            if isinstance(w, GoalCard):
                self._prev[w.gid] = w.ring.value
        _clear(self.box)
        self.filter.theme = self.ctx.theme
        allg = self.v["goals"]
        self.by_goal: dict[str, list] = {}
        for t in self.v["tasks"]:
            if t.get("goalId"):
                self.by_goal.setdefault(t["goalId"], []).append(t)
        prog = logic.goal_progress_map(self.v)
        act = [g for g in allg if prog[g["id"]] != 100]
        vals = [p for p in prog.values() if p is not None]
        soon = [g for g in act if (logic.goal_days_left(g) is not None and 0 <= logic.goal_days_left(g) <= 14)]
        self.sub.setText(f"{fa(len(act))} هدف در جریان" if allg else "هدف بزرگ را به قدم‌های کوچک بشکن.")
        self.k_active.set(fa(len(act)), "هدف در جریان")
        avg = round(sum(vals) / len(vals)) if vals else 0
        self.k_avg.set(fa(avg) + "٪", "میانگین پیشرفت", avg / 100 if vals else 0)
        self.k_soon.set(fa(len(soon)), "سررسید تا ۱۴ روز آینده")
        self.k_done.set(fa(len(allg) - len(act)), "هدف تکمیل‌شده")
        flt = self.filter.value()
        goals = [g for g in allg if flt == "all" or g.get("horizon") == flt]
        goals.sort(key=lambda g: (prog[g["id"]] == 100, logic.jalali.due_to_date(g.get("deadline")) or dt.date.max))
        self._has_goals = bool(goals)
        self.road.set_goals(goals, prog)
        self._sync_view()
        if not goals:
            self.box.insertWidget(0, _empty_state(self, "goals", "هدفی ثبت نشده" if not allg else "هدفی در این بازه نیست",
                                                  "یک هدف بزرگ را به چند مرحله‌ی کوچک بشکن و پیشرفتش را ببین.",
                                                  "＋ هدف جدید", self._new))
            return
        for i, g in enumerate(goals):
            self.box.insertWidget(i, GoalCard(self, g, self._prev.get(g["id"]), g["id"] in self._exp))


# ============================================================== FOCUS ======
class FocusPage(Page):
    title = "تمرکز"

    def __init__(self, ctx):
        super().__init__(ctx)
        self.mode, self.running = "work", False
        self.left = self._dur("work")
        self._deadline = 0.0          # monotonic end time of the running phase (immune to timer drift and sleep)
        self._pending = 0             # sessions finished while the vault was locked; logged on the next unlock
        self.theme = ctx.theme
        lay = QVBoxLayout(self)
        lay.setContentsMargins(*PAGE)
        lay.setSpacing(14)
        self.sub = label("", "Muted")
        lay.addLayout(_page_head("تمرکز", self.sub))
        mid = QHBoxLayout()
        mid.addStretch(1)
        from .grid_glow import GridGlow
        self.grid = GridGlow(self, cell=24, strength=0.7)                 # the focus room: the timer on the interactive grid
        f = QWidget()                                                     # the timer sits on the page, not in a card
        f.setObjectName("FocusColumn")
        f.setStyleSheet("QWidget#FocusColumn { background: transparent; }")
        l = QVBoxLayout(f)
        l.setContentsMargins(0, 8, 0, 0)
        l.setSpacing(16)
        f.setMaximumWidth(520)
        f.setMinimumWidth(400)
        self.seg = JellyRadio(["زمان کار", "استراحت"], ["work", "break"])
        self.seg.theme = ctx.theme
        self.seg.changed.connect(self._seg_changed)
        l.addWidget(self.seg, 0, Qt.AlignmentFlag.AlignHCenter)
        self.dial = FocusDial()
        l.addWidget(self.dial, 1)
        row = QHBoxLayout()
        row.setSpacing(18)
        row.addStretch(1)
        self.b_skip = IconToolButton("skip", "رد شدن", size=46, variant="ghost")
        self.b_skip.clicked.connect(self._skip)
        self.b_reset = IconToolButton("reset", "بازنشانی", size=46, variant="ghost")
        self.b_reset.clicked.connect(self._reset)
        self.start = RoundButton("play", 72)
        self.start.clicked.connect(self._toggle)
        row.addWidget(self.b_reset)
        row.addWidget(self.start)
        row.addWidget(self.b_skip)
        row.addStretch(1)
        l.addLayout(row)
        l.addWidget(_tipped(button("حالت تمرکز کامل", "Link", lambda: ctx.enter_focus_mode()), "کل صفحه را کم‌نور می‌کند  Ctrl+Shift+F"),
                    0, Qt.AlignmentFlag.AlignHCenter)
        stats = QHBoxLayout()
        stats.setSpacing(18)
        self.k_sessions = DayStat("accent", ring=True)
        self.k_minutes = DayStat("muted")
        stats.addStretch(1)
        stats.addWidget(self.k_sessions, 0, Qt.AlignmentFlag.AlignBottom)
        sep = QFrame()
        sep.setObjectName("Hair")
        sep.setFixedSize(1, 30)
        stats.addWidget(sep, 0, Qt.AlignmentFlag.AlignVCenter)
        stats.addWidget(self.k_minutes, 0, Qt.AlignmentFlag.AlignBottom)
        stats.addStretch(1)
        l.addLayout(stats)
        mid.addWidget(f, 3)
        mid.addStretch(1)
        lay.addLayout(mid, 1)
        self.timer = QTimer(self, interval=250)
        self.timer.timeout.connect(self._tick)
        self._paint()


    def paintEvent(self, _e):  # noqa: N802
        p = QPainter(self)
        self.grid.paint(p)

    def _dur(self, mode: str) -> int:
        s = (self.v.get("settings") if self.ctx.store.vault else {}) or {}
        default = 25 if mode == "work" else 5
        try:
            mins = int(s.get("pomoWork" if mode == "work" else "pomoBreak", default))
        except (TypeError, ValueError):
            mins = default
        return max(1, min(180, mins)) * 60

    def _sessions(self) -> int:
        log = (self.v.get("settings", {}).get("pomoLog") or {}) if self.ctx.store.vault else {}
        return int(log.get(logic.iso_day(dt.date.today()), 0))

    def _seg_changed(self, _i: int) -> None:
        m = self.seg.value()
        if m != self.mode:
            self.mode = m
            self._reset()

    def _toggle(self) -> None:
        self.running = not self.running
        if self.running:
            self._deadline = time.monotonic() + self.left
            self.timer.start()
        else:
            self.left = max(0, math.ceil(self._deadline - time.monotonic()))     # freeze what is left
            self.timer.stop()
        self._paint()

    def _reset(self) -> None:
        self.timer.stop()
        self.running = False
        self.left = self._dur(self.mode)
        self._paint()

    def _skip(self) -> None:
        self._switch()

    def _switch(self) -> None:
        self.mode = "break" if self.mode == "work" else "work"
        self.seg.set_value(self.mode)
        self._reset()

    def _tick(self) -> None:
        left = math.ceil(self._deadline - time.monotonic())
        if left > 0:
            if left != self.left:          # the timer runs at 4 Hz; only repaint when the displayed second changes
                self.left = left
                self._paint()
            return
        finished_work = self.mode == "work"
        self.dial.finish()
        if finished_work:
            if self.ctx.store.is_unlocked:
                logic.pomo_add(self.v)
                self.ctx.changed()
            else:                          # auto-lock can fire mid-session: never touch a vault that is closed
                self._pending += 1
        self.ctx.notify("پایان زمان " + ("کار — استراحت کن " if finished_work else "استراحت — برگرد سر کار "), beep=True,
                        kind="focus", title="تمرکز")
        self._switch()

    def apply_pending(self) -> None:
        """Log sessions that finished while the app was locked (called right after unlock)."""
        n, self._pending = self._pending, 0
        if n and self.ctx.store.is_unlocked:
            for _ in range(n):
                logic.pomo_add(self.v)
            self.ctx.store.dirty = True
            self.ctx.schedule_save()

    def _paint(self) -> None:
        m, s = divmod(max(self.left, 0), 60)
        total = max(1, self._dur(self.mode))
        n = self._sessions()
        self.dial.set_state(f"{m:02d}:{s:02d}", (total - self.left) / total, self.mode, self.running, n,
                            ("در حال تمرکز…" if self.running else "آماده‌ای؟") if self.mode == "work"
                            else ("استراحت کن…" if self.running else "استراحت کوتاه"), self.left)
        self.start.icon = "pause" if self.running else "play"
        self.start.update()
        self.theme = self.ctx.theme
        self.seg.theme = self.ctx.theme

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        if not self.running:
            self.left = self._dur(self.mode)   # pick up changed durations while idle
        n = self._sessions()
        w = self._dur("work") // 60
        self.sub.setText("هر ۴ جلسه یک استراحت بلندتر بگیر." if not n else f"امروز {fa(n)} جلسه‌ی تمرکز داشتی.")
        self.k_sessions.set(fa(n), "جلسه‌ی تمرکز امروز", min(1.0, n / 4))
        self.k_minutes.set(fa(n * w), "دقیقه تمرکز امروز")
        self._paint()


# ============================================================= REPORTS =====


class LowDataCover(QLabel):
    """Phase 14: with too little data a trend line only draws a cliff, so the chart is covered by one honest sentence."""

    def __init__(self, chart: QWidget):
        super().__init__(chart)
        self.chart = chart
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setObjectName("LowData")
        self.setAutoFillBackground(False)
        chart.installEventFilter(self)
        self.hide()

    def eventFilter(self, obj, ev) -> bool:  # noqa: N802
        if obj is self.chart and ev.type() == QEvent.Type.Resize:
            self.setGeometry(self.chart.rect().adjusted(24, 24, -24, -24))
        return False

    def show_for(self, days_with_data: int, total: int, need: int = 3) -> None:
        if days_with_data >= need:
            self.hide()
            return
        self.setGeometry(self.chart.rect().adjusted(24, 24, -24, -24))
        self.setText(f"برای رسم روند، دست‌کم {fa(need)} روز فعالیت لازم است.\n"
                     f"تا الان {fa(total)} تسک در {fa(days_with_data)} روز انجام شده؛ با ادامه‌دادن، اینجا روند تو را می‌کشد.")
        self.show()
        self.raise_()


class ReportsPage(Page):
    title = "گزارش‌ها"
    skeleton = True            # many charts computed at once: show placeholders while they are built

    def __init__(self, ctx):
        super().__init__(ctx)
        from PyQt6.QtWidgets import QScrollArea
        from . import charts
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        sc = QScrollArea()
        sc.setProperty("edges", True)
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(sc)
        body = QWidget()
        sc.setWidget(body)
        wrap = QHBoxLayout(body)                                        # the report is a column on the page, TABLE_MAX wide
        wrap.setContentsMargins(*PAGE)
        wrap.setSpacing(0)
        column = QWidget()
        column.setObjectName("PageColumn")             # see-through: the room's light runs under the reading column
        column.setMaximumWidth(TABLE_MAX)
        wrap.addStretch(0)
        wrap.addWidget(column, 1)
        wrap.addStretch(0)
        lay = QVBoxLayout(column)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(18)
        self.days = Combo()
        for d in (7, 30, 90):
            self.days.addItem(f"{fa(d)} روز اخیر", d)
        self.days.setCurrentIndex(1)
        self.days.currentIndexChanged.connect(lambda _=0: self.refresh())
        self.seal = button("مهر هفته", slot=lambda: ctx.show_week_seal())
        self.seal.setToolTip("خلاصهٔ ۷ روز اخیر روی یک کارت قابل ذخیره و ارسال")
        self.pdf = button("خروجی PDF", slot=lambda: ctx.export_report_pdf(self.days.currentData()))
        self.pdf.setToolTip("گزارش خلاصهٔ این بازه روی سربرگ Aegis؛ فقط عدد و نام دسته، بدون متن تسک‌ها")
        self.summary = label("", "Muted", True)             # one plain sentence: how this period compares with the last
        lay.addLayout(self.header("گزارش‌ها و تحلیل", self.seal, self.pdf, self.days, sub=self.summary))
        row = QHBoxLayout()
        row.setSpacing(18)
        self.tiles = {}
        for i, (k, cap, tone) in enumerate((("total_done", "انجام‌شده", "muted"), ("open", "باز", "muted"),
                                            ("overdue", "عقب‌افتاده", "danger"), ("pomodoros", "پومودورو", "muted"))):
            t = DayStat(tone)
            t.caption = cap
            if i:
                sep = QFrame()
                sep.setObjectName("Hair")
                sep.setFixedSize(1, 30)
                row.addWidget(sep, 0, Qt.AlignmentFlag.AlignVCenter)
            row.addWidget(t, 0, Qt.AlignmentFlag.AlignBottom)
            self.tiles[k] = t
        row.addStretch(1)
        lay.addLayout(row)

        def panel(title, sub, widget, minh=230):
            """A section on the page: a hairline, the title, one muted line, the chart. No card."""
            f = QWidget()
            l = QVBoxLayout(f)
            l.setContentsMargins(0, 0, 0, 0)
            l.setSpacing(6)
            rule = QFrame()
            rule.setObjectName("Hair")
            rule.setFixedHeight(1)
            l.addWidget(rule)
            l.addSpacing(8)
            l.addWidget(label(title, "H2"))
            l.addWidget(label(sub, "Muted", True))
            widget.setMinimumHeight(minh)
            l.addWidget(widget, 1)
            return f

        self.area = charts.AreaChart(ctx.theme)
        self.area_note = LowDataCover(self.area)
        self.bars = charts.GroupedBars(ctx.theme)
        self.cat_donut = charts.Donut(ctx.theme)
        self.radial = charts.RadialBars(ctx.theme)
        g = QGridLayout()
        g.setHorizontalSpacing(28)
        g.setVerticalSpacing(26)
        g.addWidget(panel("روند انجام تسک‌ها", "انجام‌شده در هر روز بازه‌ی انتخابی؛ خط‌چین = ایجادشده", self.area), 0, 0, 1, 2)
        g.addWidget(panel("سهم دسته‌ها", "تسک‌های انجام‌شده به تفکیک دسته", self.cat_donut, 260), 0, 2)
        from .report_widgets import ActivityCalendar, ProgressRingCard, SparkTable
        self.hbars = charts.HorizontalBars(ctx.theme)
        self.insights = label("", "", True)
        self.insights.setTextFormat(Qt.TextFormat.RichText)
        ins = QWidget()
        il = QVBoxLayout(ins)
        il.setContentsMargins(0, 0, 0, 0)
        il.addWidget(self.insights)
        il.addStretch(1)
        g.addWidget(panel("روزهای هفته", "تسک‌های انجام‌شده در هر روز هفته؛ دوره‌ی جاری در برابر دوره‌ی قبلی هم‌طول", self.hbars, 300), 1, 0, 1, 2)
        g.addWidget(panel("نکته‌ها", "برداشت کوتاه از همین بازه", ins, 300), 1, 2)
        g.addWidget(panel("جریان هفتگی", "ایجادشده در برابر انجام‌شده در ۸ هفته‌ی اخیر", self.bars), 2, 0, 1, 2)
        g.addWidget(panel("امتیاز عملکرد", "تکمیل، وقت‌شناسی، پایبندی به عادت‌ها و پیشرفت هدف‌ها", self.radial, 280), 2, 2)
        self.ring_cat = ProgressRingCard(ctx.theme)
        self.ring_goal = ProgressRingCard(ctx.theme)
        self.activity = ActivityCalendar(lambda a, b: logic.activity_days(self.v, a, b) if self.v else {}, ctx.theme)
        g.addWidget(panel("تکمیل به تفکیک دسته", "درصد تسک‌های سررسیدشده‌ی بازه که انجام شده‌اند؛ روی هر دسته بزن", self.ring_cat, 330), 3, 0)
        g.addWidget(panel("پیشرفت هدف‌ها", "هدف‌های در جریان؛ ردیف را بزن تا حلقه روی همان هدف برود", self.ring_goal, 330), 3, 1)
        g.addWidget(panel("تقویم فعالیت", "روزهای انجام تسک یا تیک عادت (پررنگ‌تر = فعالیت بیشتر)", self.activity, 330), 3, 2)
        self.spark = SparkTable(ctx.theme)
        g.addWidget(panel("روندها در یک نگاه", "نمودارهای کوچک دوره‌ی انتخابی؛ نشانگر را روی هر کدام ببر", self.spark, 300), 4, 0, 1, 3)
        for c in range(3):
            g.setColumnStretch(c, 1)
        lay.addLayout(g)
        lay.addStretch(1)
        self.charts = (self.area, self.bars, self.cat_donut, self.radial, self.hbars)

    @staticmethod
    def _delta(cur: int, prev: int):
        if prev == 0 and cur == 0:
            return None
        pct = 100 if prev == 0 else round((cur - prev) / prev * 100)
        if pct == 0:
            return ("بدون تغییر نسبت به دوره‌ی قبل", "muted")
        return (f"{fa(abs(pct))}٪ {'رشد' if pct > 0 else 'کاهش'} نسبت به دوره‌ی قبل", "success" if pct > 0 else "danger")

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        from .charts import CHART
        days = self.days.currentData()
        r = logic.report_summary(self.v, days)
        prev = logic.report_summary(self.v, days, dt.date.today() - dt.timedelta(days=days))
        th = self.ctx.theme
        cur, old = r["total_done"], prev["total_done"]
        if not cur and not old:
            msg = "هنوز تسکی در این بازه انجام نشده."
        elif not old:
            msg = f"در این بازه {fa(cur)} تسک انجام دادی؛ بازه‌ی قبلی چیزی ثبت نشده بود."
        elif cur == old:
            msg = f"به اندازه‌ی بازه‌ی قبل تسک انجام دادی ({fa(cur)})."
        else:
            pct = round(abs(cur - old) / old * 100)
            msg = f"این بازه {fa(pct)}٪ {'بیشتر' if cur > old else 'کمتر'} از بازه‌ی قبل تسک انجام دادی ({fa(cur)} در برابر {fa(old)})."
        self.summary.setText(msg)
        for k, t in self.tiles.items():
            t.set(fa(r[k]), t.caption, None, self._delta(r[k], prev[k]) if k == "total_done" else None)
        for c in self.charts:
            c.set_theme(th)
        from ..core import jalali as _j
        ser = []
        for iso, n in r["series"]:
            d = dt.date.fromisoformat(iso)
            j = _j.date_to_due(d)
            ser.append((f"{fa(j['jd'])} {_j.MONTHS_FA[j['jm'] - 1]}", n))
        dm = logic.daily_metrics(self.v, days)
        self.area.set_data(ser, th, second=dm["created"])
        self.area_note.show_for(sum(1 for _i, n in r["series"] if n), sum(n for _i, n in r["series"]))
        self.bars.set_data([(fa(l.split()[0]) + " " + l.split()[1], a, b) for l, a, b in logic.weekly_flow(self.v, 8)], th)
        cats = sorted(r["by_cat"].items(), key=lambda kv: -kv[1])
        from .semantic import slot_color
        cat_slot = {"study": 7, "work": 8, "sport": 5, "personal": 9, "exam": 2, "other": 0}      # one stable hue per category
        self.cat_donut.set_data([(logic.CAT_LABEL.get(k, k), n, slot_color(cat_slot.get(k, 0), PALETTES[th]).name(), False)
                                 for k, n in cats],
                                (fa(r["total_done"]), "انجام‌شده"), th)
        sc = logic.scores(self.v, days)
        self.radial.set_data([("تکمیل", sc["completion"], CHART[0]), ("وقت‌شناسی", sc["punctual"], CHART[1]),
                              ("عادت‌ها", sc["habit"], CHART[2]), ("هدف‌ها", sc["goal"], CHART[3])], th)
        wd = logic.weekday_done(self.v, days)
        cp = logic.category_progress(self.v, days)
        done_all, total_all = sum(d for _c, d, _t in cp), sum(t for _c, _d, t in cp)
        self.ring_cat.set_data([(logic.CAT_LABEL.get(c, c), d / t * 100, CHART[i % len(CHART)]) for i, (c, d, t) in enumerate(cp)],
                               done_all / total_all * 100 if total_all else 0, "تکمیل‌شده", th)
        gp = logic.goal_progress_map(self.v)
        goals = [(g["title"] or "بدون عنوان", gp[g["id"]], goal_color(g["id"], PALETTES[th], g.get("color"))) for g in self.v["goals"] if gp.get(g["id"]) is not None]
        goals.sort(key=lambda t: -t[1])
        self.ring_goal.set_data(goals[:6], sum(v for _l, v, _c in goals) / len(goals) if goals else 0, "میانگین پیشرفت", th,
                                "هنوز هدفی با مرحله یا تسک پیوندی نداری")
        self.activity.set_theme(th)
        self.activity.reload()
        cur, prv = logic.weekday_compare(self.v, days)
        self.hbars.set_data([(_j.WEEKDAYS_FA[i], cur[i], prv[i]) for i in range(7)], th)
        names = [n for n, _v in ser]
        net = [d - c for d, c in zip(dm["done"], dm["created"])]
        tot_net = sum(net)
        sign = "\u200e+" if tot_net > 0 else ("\u200e−" if tot_net < 0 else "")
        po = logic.priority_open(self.v)
        self.spark.set_data([
            dict(label="تسک‌های انجام‌شده", kind="area", values=dm["done"], total_text=fa(sum(dm["done"])), color="accent", names=names),
            dict(label="انجام − ایجاد", kind="bars", values=net, total_text=sign + fa(abs(tot_net)), color="accent2",
                 neg=True, names=names),
            dict(label="تیک عادت‌ها", kind="line", values=dm["habits"], total_text=fa(sum(dm["habits"])), color="ok", names=names),
            dict(label="پومودورو", kind="bars", values=dm["pomo"], total_text=fa(sum(dm["pomo"])), color="warn", names=names),
            dict(label="اولویت تسک‌های باز", kind="pie", values=[po["high"], po["normal"], po["low"]], total_text=fa(sum(po.values())),
                 names=["زیاد", "معمولی", "کم"], slices=[PALETTES[th]["danger"], PALETTES[th]["accent"], PALETTES[th]["muted"]]),
        ], th)
        tips = []
        if sum(wd):
            tips.append(f"پرکارترین روز: <b>{_j.WEEKDAYS_FA[wd.index(max(wd))]}</b> ({fa(max(wd))} تسک)")
        tips.append(f"میانگین: <b>{fa(round(r['total_done'] / days, 1)).replace('.', '٫')}</b> تسک در روز")
        if r["overdue"]:
            tips.append(f"<b>{fa(r['overdue'])}</b> تسک عقب‌افتاده منتظر رسیدگی است")
        if sc["punctual"]:
            tips.append(f"وقت‌شناسی: <b>{fa(sc['punctual'])}٪</b> تسک‌ها تا موعد انجام شده‌اند")
        if po["high"]:
            tips.append(f"<b>{fa(po['high'])}</b> تسک باز با اولویت زیاد داری")
        self.insights.setText("<br><br>".join("• " + t for t in tips) or "هنوز داده‌ی کافی نیست.")


# =============================================================== TRASH =====
class TrashDelegate(QStyledItemDelegate):
    """A trash entry as a ledger row (Phase 04.9): kind icon, name, «kind · deleted when · days left»; hairline between
    resting rows, the hover / selected surface instead of a box per row. The days left turn amber in the last week."""
    H = 58
    ICON = {"task": "tasks", "note": "notes", "habit": "habits", "goal": "goals"}

    def sizeHint(self, opt, idx):  # noqa: N802, D401
        return QSize(120, self.H)

    def paint(self, p, opt, idx):  # noqa: D401
        from .backup_ui import rel_time
        pal = _fpal(opt.widget)
        p.save()
        p.setRenderHint(p.RenderHint.Antialiasing)
        sel = bool(opt.state & QStyle.StateFlag.State_Selected)
        hov = bool(opt.state & QStyle.StateFlag.State_MouseOver)
        box = QRectF(opt.rect).adjusted(2, 1, -2, -1)
        if sel or hov:
            p.setPen(QPen(alpha(pal["accent"], 0.35), 1) if sel else Qt.PenStyle.NoPen)
            p.setBrush(QColor(pal["panel2"] if sel else pal["hover"]))
            p.drawRoundedRect(box, _rad(10), _rad(10))
        else:
            p.setPen(QPen(alpha(pal["line"], 0.6), 1))
            p.drawLine(QPointF(box.left() + 12, box.bottom()), QPointF(box.right() - 12, box.bottom()))
        rtl = opt.widget.isRightToLeft() if opt.widget is not None else True
        ix = box.right() - 16 - 18 if rtl else box.left() + 16
        p.drawPixmap(int(ix), int(box.center().y() - 9), icons.pixmap(self.ICON.get(idx.data(UR + 1), "trash"), pal["muted"], 18))
        tx = QRectF(box.left() + 16, box.top() + 8, box.width() - 16 - 16 - 18 - 14, 22) if rtl else \
            QRectF(ix + 18 + 14, box.top() + 8, box.right() - 16 - (ix + 32), 22)
        f = QFont(opt.font)
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        p.setPen(QColor(pal["text"]))
        p.drawText(tx, AL_R | Qt.AlignmentFlag.AlignVCenter,
                   p.fontMetrics().elidedText(idx.data(Qt.ItemDataRole.DisplayRole) or "", Qt.TextElideMode.ElideRight, int(tx.width())))
        f2 = QFont(opt.font)
        f2.setPointSizeF(max(8.0, f2.pointSizeF() - 1.5))
        p.setFont(f2)
        sub = idx.data(UR + 2) or ""
        left = None
        try:
            when = dt.datetime.fromisoformat((idx.data(UR + 3) or "").replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
            left = max(0, 30 - (dt.datetime.now() - when).days)
            sub += f"  ·  حذف‌شده {rel_time(when)}"
        except ValueError:
            pass
        fm = p.fontMetrics()
        p.setPen(QColor(pal["muted"]))
        p.drawText(QRectF(tx.left(), tx.bottom() + 1, tx.width(), 18), AL_R | Qt.AlignmentFlag.AlignVCenter,
                   fm.elidedText(sub, Qt.TextElideMode.ElideRight, int(tx.width() - 120)))
        if left is not None:                                   # days left sit at the far end, amber in the last week
            t = f"{fa(left)} روز تا پاک‌شدن"
            p.setPen(QColor(pal["warn"] if left <= 7 else pal["faint"]))
            w = fm.horizontalAdvance(t)
            p.drawText(QRectF(tx.left(), tx.top(), w + 2, 22) if rtl else QRectF(tx.right() - w - 2, tx.top(), w + 2, 22),
                       Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignHCenter, t)
        p.restore()


class TrashPage(Page):
    title = "سطل زباله"
    KINDS = {"task": "تسک", "note": "یادداشت", "habit": "عادت", "goal": "هدف"}
    PAGE = 8                                                 # rows per page (newest first)

    def __init__(self, ctx):
        super().__init__(ctx)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(*PAGE)
        outer.setSpacing(0)
        column = QWidget()
        column.setObjectName("PageColumn")             # see-through: the room's light runs under the reading column
        column.setMaximumWidth(READ_MAX)
        outer.addStretch(0)
        outer.addWidget(column, 1)
        outer.addStretch(0)
        lay = QVBoxLayout(column)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)
        self.b_empty = button("خالی‌کردن", "Danger", self._empty)
        self.b_restore = button("بازگردانی", "Primary", self._restore)
        hb = self.hb = HoldButton("نگه‌دار تا حذف شود", "حذف شد")
        hb.held.connect(lambda: self._purge(False))
        lay.addLayout(self.header("سطل زباله", self.b_restore, self.hb, self.b_empty,
                                  sub=label("موارد حذف‌شده تا ۳۰ روز نگه‌داری می‌شوند و بعد برای همیشه پاک می‌شوند.", "Muted")))
        self.list = EmptyList("trash", "سطل زباله خالی است", "چیزی که حذف کنی تا ۳۰ روز اینجا می‌ماند و می‌شود برش گرداند.")
        self.list.setItemDelegate(TrashDelegate(self.list))
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setStyleSheet("QListWidget{background:transparent;border:none;}")
        self.list.setSpacing(1)
        self.list.setMouseTracking(True)
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        lay.addWidget(self.list, 1)
        self._page = 1
        self.pager = Paginator()
        self.pager.pageChanged.connect(self._goto)
        lay.addWidget(self.pager)
        self.list.itemDoubleClicked.connect(lambda _it: self._restore())

    def _entry(self):
        it = self.list.currentItem()
        return self.v["trash"][it.data(UR)] if it else None

    def _restore(self) -> None:
        e = self._entry()
        if e:
            if logic.restore_from_trash(self.v, e):
                self.ctx.changed("بازگردانی شد")
            else:
                self.ctx.notify("این مورد قابل بازگردانی نیست.", kind="alert", title="سطل زباله")

    def _purge(self, confirm: bool = True) -> None:
        e = self._entry()
        if e and (not confirm or dialogs.ask(self, "حذف همیشگی", "این مورد برای همیشه حذف شود؟", True, "حذف همیشگی")):
            self.v["trash"] = [t for t in self.v["trash"] if t is not e]
            self.ctx.changed()

    def _empty(self) -> None:
        if self.v["trash"] and dialogs.ask(self, "خالی‌کردن", "همه‌ی موارد سطل زباله برای همیشه حذف شوند؟", True, "خالی کن"):
            self.v["trash"] = []
            self.ctx.changed()

    def _goto(self, page: int) -> None:
        self._page = page
        self._fill()

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        self._fill()

    def _fill(self) -> None:
        cur = self.list.currentItem().data(UR) if self.list.currentItem() else None
        tr = self.v["trash"]
        order = list(range(len(tr) - 1, -1, -1))              # newest first
        self.pager.set_state(self._page, len(order), self.PAGE)
        self._page = self.pager.page
        self.list.clear()
        for i in order[(self._page - 1) * self.PAGE: self._page * self.PAGE]:
            t = tr[i]
            item = t.get("item") or {}
            name = item.get("title") or item.get("name") or "بدون عنوان"
            it = QListWidgetItem(name)
            it.setData(UR, i)
            it.setData(UR + 1, t.get("kind"))
            it.setData(UR + 2, self.KINDS.get(t.get("kind"), t.get("kind") or ""))
            it.setData(UR + 3, t.get("at"))
            self.list.addItem(it)
            if i == cur:
                self.list.setCurrentItem(it)
        if self.list.count() and not self.list.currentItem():
            self.list.setCurrentRow(0)
        has = self.list.count() > 0
        for w in (self.b_restore, self.hb):
            w.setEnabled(has)
        for w in (self.b_restore, self.hb, self.b_empty):        # an empty bin offers no actions - just its message
            w.setVisible(has)


from .notes_page import NotesPage  # noqa: E402,F401  (re-exported; imported last to avoid a cycle)
