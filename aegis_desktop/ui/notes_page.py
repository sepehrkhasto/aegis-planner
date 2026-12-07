# SPDX-License-Identifier: GPL-3.0-or-later
"""The notes page: a gallery of every note, and a full-width editor that opens when you pick one.

Gallery   a header with search and a grid / list switch, folder chips, then cards that preview the text and show a small
          picture of the first sketch or flowchart (``notes_board.NotesBoard``).
Editor    one page that holds, top to bottom, the first paragraph block (``self.body``, the editor every shortcut and test
          talks to) followed by any number of further blocks: more text, hand-drawn sketches and flowcharts
          (``note_blocks``). Everything is saved with the note, inside the encrypted vault: the first text in
          ``note["body"]`` as before, the rest in ``note["blocks"]``.

``self.cur`` is the open note (or None). The gallery stays the home view: locking, deleting the open note and Esc all return
to it."""
from __future__ import annotations

import datetime as dt

from PyQt6.QtCore import QEvent, QRectF, QSize, QStringListModel, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QFontMetricsF, QKeySequence, QPainter, QPen, QShortcut
from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QCompleter, QFrame, QLineEdit, QMenu, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from ..core import jalali, logic
from ..core.jalali import fa
from ..core.store import uid
from . import dialogs, flip, icons
from .anim import MOTION
from .empty import EmptyOverlay
from .fx_widgets import Combo, GlowSearch, PinButton, _fpal
from .note_blocks import BlockFrame
from .notes_board import (DEFAULT_VARIANT, NotesBoard, PaperFrame, VariantPicker, checklist_stats, variant_colors, variant_of)
from .notes_side import NotesSidebar, VRule
from .notes_ui import FlatIconButton, FormatBar, Pill, Segmented
from .pages import Page, _neg
from .premium import NoteEditor, style_menu
from .theme import PALETTES
from .theme import rr as _rad
from .system import BAR_H, ChipToggle, page_head, toolbar
from .tokens import PAGE
from .widgets import button, label

MAX_TAIL_BLOCKS = 120


class GrowEditor(NoteEditor):
    """A note editor that is exactly as tall as its text (the page scrolls, not the editor), never shorter than ``min_h``."""

    def __init__(self, parent=None, min_h: int = 56):
        super().__init__(parent)
        self.min_h = min_h
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.document().documentLayout().documentSizeChanged.connect(lambda _s: self._grow())

    def set_min_h(self, h: int) -> None:
        self.min_h = max(40, int(h))
        self._grow()

    def _grow(self) -> None:
        doc = self.document()
        h = int(doc.documentLayout().documentSize().height() + 8)           # rich layout: the size is already in pixels
        if self.height() != max(self.min_h, h) or self.minimumHeight() != max(self.min_h, h):
            self.setFixedHeight(max(self.min_h, h))

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        self._grow()

    def wheelEvent(self, e) -> None:  # noqa: N802
        e.ignore()                                              # the page scrolls

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(400, self.min_h)


class Popover(QFrame):
    """A rounded popup card that owns ``content`` for good (it is shown and hidden, never deleted)."""

    def __init__(self, content: QWidget, owner: QWidget):
        super().__init__(owner, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._owner = owner
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.addWidget(content)
        self.content = content

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self._owner)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setBrush(QColor(pal["panel"]))
        p.setPen(QPen(QColor(pal["line"]), 1))
        p.drawRoundedRect(r, _rad(12), _rad(12))
        p.end()

    def show_under(self, anchor: QWidget) -> None:
        self.content.show()
        self.adjustSize()
        g = anchor.mapToGlobal(anchor.rect().bottomRight())
        x = g.x() - self.width() + 1                    # right-aligned under the button (the page is RTL)
        scr = anchor.screen().availableGeometry() if anchor.screen() else None
        if scr is not None:
            x = max(scr.left() + 6, min(x, scr.right() - self.width() - 6))
        self.move(x, g.y() + 6)
        self.show()


class FolderEdit(QLineEdit):
    """Free-text folder name with the existing folders offered as completions (combo-like API: setEditText / currentText /
    addItems / clear / editTextChanged)."""
    editTextChanged = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._model = QStringListModel(self)
        comp = QCompleter(self._model, self)
        comp.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        comp.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self.setCompleter(comp)
        self.textChanged.connect(self.editTextChanged)

    def setEditText(self, t: str) -> None:  # noqa: N802
        self.setText(t)

    def currentText(self) -> str:  # noqa: N802
        return self.text()

    def addItems(self, items) -> None:  # noqa: N802
        self._model.setStringList([str(i) for i in items])

    def clear(self) -> None:
        self._model.setStringList([])


class _TextBlock(QWidget):
    """More writing between two drawings."""

    def __init__(self, text: str = "", block_id: str = "", parent=None):
        super().__init__(parent)
        self.kind = "text"
        self.block_id = block_id or uid("b")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.editor = GrowEditor(min_h=48)
        self.editor.setPlaceholderText("ادامه‌ی یادداشت…")
        self.editor.setPlainText(text)
        lay.addWidget(self.editor, 1)
        self.btn_del = FlatIconButton("close", "حذف این بخش", 26, danger=True)
        lay.addWidget(self.btn_del, 0, Qt.AlignmentFlag.AlignTop)

    def data(self) -> dict:
        return {"t": "text", "id": self.block_id, "text": self.editor.toPlainText()}


class SelectionBar(QFrame):
    """Phase 12: the formatting tools float above the selected text instead of sitting in a fixed bar. A small glass card with
    the same six actions; it appears when text is selected in the note and goes when the selection does."""

    def __init__(self, page: "NotesPage"):
        super().__init__(page)
        self.setObjectName("SelBar")
        self.setWindowFlags(Qt.WindowType.SubWindow)
        self.page = page
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(2)
        self.btns: dict[str, FlatIconButton] = {}
        for key, icon, tip, fn in (("bold", "bold", "پررنگ", lambda: page._wrap("**", "**")),
                                   ("italic", "italic", "مورب", lambda: page._wrap("*", "*")),
                                   ("underline", "underline", "زیرخط", lambda: page._wrap("__", "__")),
                                   ("mark", "highlight", "هایلایت", lambda: page._wrap("==", "==")),
                                   ("heading", "heading", "عنوان", lambda: page._prefix("# ")),
                                   ("list", "checklist", "چک‌لیست", lambda: page._prefix("- [ ] "))):
            b = FlatIconButton(icon, tip, 28)
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)                  # clicking must not steal the selection
            b.clicked.connect(lambda _=False, f=fn: (f(), self.hide()))
            lay.addWidget(b)
            self.btns[key] = b
        self.hide()

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        f = QColor(pal["panel2"])
        f.setAlphaF(0.96)
        p.setBrush(f)
        p.setPen(QPen(QColor(pal["line"]), 1))
        p.drawRoundedRect(r, 12, 12)

    def follow(self, ed: QWidget) -> None:
        """Show above the selection in ``ed`` (or hide when there is none)."""
        c = ed.textCursor()
        if not c.hasSelection() or not ed.isEnabled() or not ed.hasFocus():
            self.hide()
            return
        r = ed.cursorRect(c)
        top = ed.viewport().mapTo(self.page, r.topLeft())
        self.adjustSize()
        x = max(8, min(self.page.width() - self.width() - 8, top.x() - self.width() // 2))
        self.move(x, max(8, top.y() - self.height() - 8))
        self.show()
        self.raise_()


class NotesPage(Page):
    title = "یادداشت‌ها"
    LIST_W = 316
    SIDE_MIN_PAGE = 940                                      # narrower than this the folder sidebar folds into a menu

    def __init__(self, ctx):
        super().__init__(ctx)
        self.cur: dict | None = None
        self._loading = False
        self._tail: list[QWidget] = []                       # the blocks after the first text, in order
        self._removed: list[tuple[int, QWidget]] = []
        self._pops: dict[int, QWidget] = {}
        self.scope: tuple[str, str] = ("all", "")            # what the list shows: all / pinned / folder / tag
        self._side_sig: tuple = ()
        page = QVBoxLayout(self)
        page.setContentsMargins(PAGE[0], 14, PAGE[2], PAGE[3])         # Phase 12: no big page title - the text is the page
        page.setSpacing(8)
        self.count_lb = label("", "Muted")
        self.count_lb.hide()                                              # the list head already counts
        self.new_btn = button("+", "Primary", self._new)                  # the one filled control of the page
        self.new_btn.setToolTip("یادداشت جدید  (Ctrl+N)")
        self.new_btn.setFixedSize(34, 34)
        self.new_btn.setStyleSheet("padding:0;font-size:20px;font-weight:500;")
        root = QHBoxLayout()
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        page.addLayout(root, 1)
        self.side = NotesSidebar()
        root.addWidget(self.side)
        self.side_rule = VRule()
        root.addWidget(self.side_rule)
        self.panes = QHBoxLayout()
        self.panes.setContentsMargins(0, 0, 0, 0)
        self.panes.setSpacing(0)
        self.listpane = self._build_list()
        self.panes.addWidget(self.listpane)
        self.list_rule = VRule()
        self.panes.addWidget(self.list_rule)
        self.views = QStackedWidget()                        # 0: nothing open, 1: the editor
        self.views.addWidget(self._build_placeholder())
        self.views.addWidget(self._build_editor())
        self.panes.addWidget(self.views, 1)
        root.addLayout(self.panes, 1)
        self._q_timer = QTimer(self, singleShot=True, interval=120)
        self._q_timer.timeout.connect(self._fill_list)
        self.q.textChanged.connect(lambda _=0: self._q_timer.start())
        self.side.picked.connect(self._pick_scope)
        self.mode_sw.changed.connect(self._set_mode)
        self.board.selected.connect(self.select_id)
        self.board.color_changed.connect(self._set_color_for)
        self.board.pin_toggled.connect(self._toggle_pin_for)
        self.board.delete_req.connect(lambda i: (self.select_id(i), self._delete()))
        self.title_in.textEdited.connect(self._edited)
        self.body.textChanged.connect(self._edited)
        self.pin.toggled.connect(self._edited)
        self.folder_in.editTextChanged.connect(self._edited)
        self.tags_in.textEdited.connect(self._edited)
        self.variant.changed.connect(self._variant_changed)
        self._save_timer = QTimer(self, singleShot=True, interval=500)
        self._save_timer.timeout.connect(self._do_commit)
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self.flush)
        esc = QShortcut(QKeySequence(Qt.Key.Key_Escape), self, activated=self._esc)
        esc.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.writing = False
        QShortcut(QKeySequence("Ctrl+."), self, activated=lambda: self.set_writing(not self.writing))
        self.selbar = SelectionBar(self)
        self.body.selectionChanged.connect(lambda: self.selbar.follow(self.body))
        self.body.installEventFilter(self)
        self._set_enabled(False)
        self._set_mode("list", persist=False)

    def set_writing(self, on: bool) -> None:
        """Writing mode: the folders and the list fade out, only the text stays (Ctrl+.)."""
        self.writing = bool(on) and self.views.currentIndex() == 1
        self._layout_panes()

    def _layout_panes(self) -> None:
        wide = self.width() >= self.SIDE_MIN_PAGE and not self.writing
        grid = self.mode_sw.cur == "grid"
        self.side.setVisible(wide)
        self.side_rule.setVisible(wide)
        self.scope_btn.setVisible(not wide and not self.writing)
        self.listpane.setVisible(not self.writing)
        self.list_rule.setVisible(not self.writing and not grid)

    def _discard_if_empty(self) -> None:
        """A note left with no title, no text, no blocks, no folder and no tags is dropped instead of piling up as «بدون عنوان»."""
        n = self.cur
        if not n or self._loading or self._tail:
            return
        if self.title_in.text().strip() or self.body.toPlainText().strip() or self.folder_in.currentText().strip() \
                or self.tags_in.text().strip():
            return
        try:
            self.v["notes"].remove(n)
        except ValueError:
            return
        self.cur = None
        self.ctx.changed()

    # ------------------------------------------------------------------ build ---
    def _build_list(self) -> QWidget:
        w = QWidget()
        w.setFixedWidth(self.LIST_W)
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        head = QHBoxLayout()
        head.setSpacing(8)
        col = QVBoxLayout()
        col.setSpacing(1)
        self.scope_lb = label("همه‌ی یادداشت‌ها", "H2")
        self.scope_count = label("", "Muted")
        col.addWidget(self.scope_lb)
        col.addWidget(self.scope_count)
        head.addLayout(col, 1)
        head.addWidget(self.new_btn)
        self.scope_btn = FlatIconButton("folder", "پوشه‌ها و برچسب‌ها", 34)       # stands in for the sidebar on a narrow page
        self.scope_btn.clicked.connect(self._scope_menu)
        self.scope_btn.hide()
        head.addWidget(self.scope_btn)
        self.mode_sw = Segmented([("list", "rows", "نمای فهرست"), ("grid", "grid", "نمای گالری")])
        head.addWidget(self.mode_sw)
        lay.addLayout(head)
        self.q = GlowSearch("جست‌وجو در عنوان، متن و برچسب‌ها…")
        self.q.setFixedHeight(BAR_H)
        self.q.setMinimumWidth(120)
        lay.addWidget(self.q)
        self.board = NotesBoard()
        self.list = self.board                                  # .count() kept for API/tests
        self.empty = EmptyOverlay(self.board.viewport(), "notes")
        lay.addWidget(self.board, 1)
        return w

    def _build_placeholder(self) -> QWidget:
        w = QWidget()
        w.setObjectName("NotePlaceholder")
        w.setStyleSheet("#NotePlaceholder { background: transparent; }")
        self.empty_editor = EmptyOverlay(w, "notes")
        paper = PaperFrame(w)
        paper.set_look(QColor(0, 0, 0, 0), 8, None, None)
        return paper

    def _build_editor(self) -> QWidget:
        sheet = QWidget()
        sheet.setObjectName("NoteSheet")
        sheet.setStyleSheet("#NoteSheet, #NoteCol { background: transparent; }")       # the paper behind shows through
        outer = QVBoxLayout(sheet)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        # --- top bar: where the note lives (breadcrumb) on one side, its actions on the other -------------------------
        bar = QHBoxLayout()
        bar.setContentsMargins(26, 12, 14, 0)
        bar.setSpacing(2)
        self.crumb = label("", "Muted")
        bar.addWidget(self.crumb, 1)
        self.pin = PinButton(28)
        self.pin.setToolTip("سنجاق")
        bar.addWidget(self.pin)
        self.variant = VariantPicker()
        self.btn_color = FlatIconButton("palette", "رنگ یادداشت", 30)
        self.btn_color.clicked.connect(lambda: self._popup(self.btn_color, self.variant))
        bar.addWidget(self.btn_color)
        self.stats = label("", "Muted")
        self.stats.setWordWrap(True)
        self.stats.setMinimumWidth(240)
        self.stats.setContentsMargins(14, 10, 14, 10)
        self.btn_info = FlatIconButton("info", "آمار و جزئیات", 30)
        self.btn_info.clicked.connect(lambda: self._popup(self.btn_info, self.stats))
        bar.addWidget(self.btn_info)
        self.btn_export = FlatIconButton("export", "خروجی گرفتن از این یادداشت", 30)
        self.btn_export.clicked.connect(self._export_menu)
        bar.addWidget(self.btn_export)
        self.btn_more = FlatIconButton("dots", "بیشتر", 30)
        self.btn_more.clicked.connect(self._more_menu)
        bar.addWidget(self.btn_more)
        self.btn_write = FlatIconButton("pen", "حالت نوشتن  (Ctrl+.)", 30)
        self.btn_write.clicked.connect(lambda: self.set_writing(not self.writing))
        bar.addWidget(self.btn_write)
        self.back_btn = FlatIconButton("close", "بستن یادداشت  (Esc)", 30)
        self.back_btn.clicked.connect(self._back)
        bar.addWidget(self.back_btn)
        outer.addLayout(bar)
        # --- the writing column, centred and capped so lines stay readable on a wide window ------------------------
        mid = QHBoxLayout()
        mid.setContentsMargins(0, 0, 0, 0)
        mid.addStretch(1)
        colw = QWidget()
        colw.setObjectName("NoteCol")
        colw.setMaximumWidth(720)
        mid.addWidget(colw, 100)
        mid.addStretch(1)
        outer.addLayout(mid, 1)
        lay = QVBoxLayout(colw)
        lay.setContentsMargins(34, 14, 34, 0)
        lay.setSpacing(6)
        self.stamp = label("", "Muted")                            # a small dated line above the title
        self.stamp.setContentsMargins(4, 0, 4, 0)
        lay.addWidget(self.stamp)
        self.title_in = QLineEdit()
        self.title_in.setPlaceholderText("عنوان")
        f = self.title_in.font()
        f.setPointSizeF(f.pointSizeF() + 12)
        f.setBold(True)
        f.setLetterSpacing(f.SpacingType.PercentageSpacing, 98)
        self.title_in.setFont(f)
        self.title_in.setFrame(False)
        self.title_in.setStyleSheet("QLineEdit{background:transparent;border:none;padding:2px 2px 6px 2px;}")
        lay.addWidget(self.title_in)
        meta = QHBoxLayout()
        meta.setSpacing(6)
        meta.setContentsMargins(0, 0, 0, 6)
        quiet = "QLineEdit{background:transparent;border:none;border-bottom:1px solid transparent;padding:3px 4px;border-radius:0;}"\
                "QLineEdit:focus{border-bottom:1px solid %s;}"
        self.folder_in = FolderEdit()
        self.folder_in.setPlaceholderText("＋ پوشه")
        self.folder_in.setFixedWidth(130)
        meta.addWidget(self.folder_in)
        self.tags_in = QLineEdit()
        self.tags_in.setPlaceholderText("＋ برچسب  (#کار  #ایده)")
        meta.addWidget(self.tags_in, 1)
        self._quiet_qss = quiet
        for w_ in (self.folder_in, self.tags_in):
            w_.setStyleSheet(quiet % "palette(mid)")
        lay.addLayout(meta)
        self.dock = FormatBar(size=28)
        for key, icon, tip, fn in (("bold", "bold", "پررنگ (**)", lambda: self._wrap("**", "**")),
                                   ("italic", "italic", "مورب (*)", lambda: self._wrap("*", "*")),
                                   ("underline", "underline", "زیرخط (__)", lambda: self._wrap("__", "__")),
                                   ("mark", "highlight", "هایلایت (==)", lambda: self._wrap("==", "==")),
                                   ("heading", "heading", "عنوان (#)", lambda: self._prefix("# ")),
                                   ("list", "checklist", "چک‌لیست (- [ ])", lambda: self._prefix("- [ ] "))):
            self.dock.add_tool(key, icon, tip)
            self.dock.button(key).clicked.connect(fn)
        self.dock.add_sep()
        for key, icon, tip, kind in (("text", "text", "بخش نوشتاری تازه", "text"), ("ink", "pen", "طراحی دستی — با قلم نوری یا ماوس", "ink"),
                                     ("flow", "flow", "فلوچارت", "flow")):
            self.dock.add_tool(key, icon, tip)
            self.dock.button(key).clicked.connect(lambda _=False, k=kind: self.add_block(k))
        self.dock.add_stretch()
        self.dock.add_tool("save", "save", "ذخیره  Ctrl+S")
        self.dock.button("save").clicked.connect(self.flush)
        lay.addWidget(self.dock)
        self.dock.hide()                                          # Phase 12: formatting floats above the selection, «/» inserts blocks
        self.body = GrowEditor(min_h=180)
        bf = self.body.font()
        bf.setPointSizeF(bf.pointSizeF() + 1.5)                    # 16-17 px reading size
        self.body.setFont(bf)
        self.body.setPlaceholderText("متن یادداشت…  (برای چک‌لیست: - [ ])")
        self.column = QWidget()
        self.column.setObjectName("PageColumn")
        self.col_lay = QVBoxLayout(self.column)
        self.col_lay.setContentsMargins(4, 14, 4, 22)
        self.col_lay.setSpacing(14)
        self.col_lay.addWidget(self.body)
        self.add_row = QHBoxLayout()
        self.add_row.setSpacing(8)
        self.add_row.addStretch(1)
        for kind, text, icon in (("text", "＋ متن", ""), ("ink", "طراحی دستی", "pen"), ("flow", "فلوچارت", "flow")):
            pill = Pill(text, icon_name=icon)
            pill.setCheckable(False)
            pill.clicked.connect(lambda _=False, k=kind: self.add_block(k))
            self.add_row.addWidget(pill)
        self.add_row.addStretch(1)
        self.add_host = QWidget()
        self.add_host.setLayout(self.add_row)
        self.col_lay.addWidget(self.add_host)
        self.col_lay.addStretch(1)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setProperty("edges", True)
        self.scroll.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        self.scroll.viewport().setStyleSheet("background:transparent;")
        self.column.setStyleSheet("background:transparent;")
        self.scroll.setWidget(self.column)
        self.scroll.viewport().installEventFilter(self)
        lay.addWidget(self.scroll, 1)
        # --- footer: how long it is, whether it is saved, and the quiet hold-to-delete -----------------------------
        foot = QHBoxLayout()
        foot.setContentsMargins(34, 4, 20, 10)
        foot.setSpacing(10)
        self.saved_lb = label("", "Muted")
        foot.addWidget(self.saved_lb, 1)
        outer.addLayout(foot)
        self.paper = PaperFrame(sheet)
        self.body.cursorPositionChanged.connect(lambda: self._follow_caret(self.body))
        return self.paper

    def _popup(self, anchor: QWidget, content: QWidget) -> None:
        """Show ``content`` in a small card under ``anchor``. The card is created once and kept, so the content widget is
        never destroyed with a menu (a QWidgetAction deletes its widget when the menu goes)."""
        pop = self._pops.get(id(content))
        if pop is None:
            pop = self._pops[id(content)] = Popover(content, self)
        pop.show_under(anchor)

    # ------------------------------------------------------------------ state ---
    def _set_enabled(self, on: bool) -> None:
        for w in (self.title_in, self.body, self.folder_in, self.tags_in, self.pin, self.variant, self.btn_color, self.btn_info,
                  self.btn_export, self.btn_more, self.add_host):
            w.setEnabled(on)
        for b in self._tail:
            b.setEnabled(on)
        self.dock.set_enabled_all(on)
        self.body.setPlaceholderText("متن یادداشت…  (برای چک‌لیست: - [ ])" if on else "")

    def unbind(self) -> None:
        """No note is open: the editor must not look (or act) like it is."""
        self.cur = None
        self._save_timer.stop()
        self._loading = True
        try:
            self.title_in.clear()
            self.body.clear()
            self.folder_in.setEditText("")
            self.tags_in.clear()
            self.pin.setChecked(False)
            self._clear_tail()
            self.crumb.setText("")
            self.stamp.setText("")
            self.saved_lb.setText("")
        finally:
            self._loading = False
        self._set_enabled(False)
        self.board.set_current(None)
        self._show_gallery(animate=False)

    def _clear_tail(self) -> None:
        for b in self._tail:
            self.col_lay.removeWidget(b)
            b.hide()
            b.deleteLater()
        self._tail = []
        self._removed.clear()

    def _tint(self) -> None:
        name = variant_of(self.cur) if self.cur else DEFAULT_VARIANT
        pal = PALETTES[self.ctx.theme]
        acc, light, dtint = variant_colors(name, pal)
        dark = self.ctx.theme == "dark"
        col = QColor_(dtint if dark else acc)
        if not self.cur:
            fill, edge = QColor_(pal["panel"]), QColor_(pal["line"])
        else:
            pb = QColor_(pal["panel"])
            if dark:
                fill = QColor_(int(pb.red() * .94 + col.red() * .06), int(pb.green() * .94 + col.green() * .06),
                               int(pb.blue() * .94 + col.blue() * .06))
            else:
                fill = QColor_(light).lighter(106)
            ln = QColor_(pal["line"])
            edge = QColor_((col.red() + ln.red() * 2) // 3, (col.green() + ln.green() * 2) // 3, (col.blue() + ln.blue() * 2) // 3)
        self.body.setStyleSheet("QTextEdit{background:transparent;border:none;padding:0 2px;}")
        self.body.set_paper(None, None, 0)
        for b in self._tail:
            if isinstance(b, _TextBlock):
                b.editor.setStyleSheet("QTextEdit{background:transparent;border:none;padding:0 2px;}")
                b.editor.set_paper(None, None, 0)
        if name == DEFAULT_VARIANT:
            fill = edge = None                                    # the default note sits straight on the room, no page behind it
        self.paper.set_look(QColor_(0, 0, 0, 40), _rad(8), fill, edge)
        for w_ in (self.folder_in, self.tags_in):
            w_.setStyleSheet(self._quiet_qss % alpha_hex(pal["accent"]))
        self.variant.set_value(name)
        self.variant.theme = self.ctx.theme
        self.variant.update()
        self.column.update()
        for b in self._tail:
            b.update()
            for c in b.findChildren(QWidget):
                c.update()

    def _show_editor(self, animate: bool = True) -> None:
        if self.mode_sw.cur == "grid":                           # picking a card leaves the gallery for the three panes
            self.mode_sw.set_current("list")
            self._set_mode("list")
        if self.views.currentIndex() == 1:
            return
        pm = self.views.grab() if animate and MOTION[0] and self.isVisible() else None
        self.views.setCurrentIndex(1)
        if pm is not None:
            flip.crossfade(self.views, pm, 170)
        QTimer.singleShot(0, self._resize_body)

    def _show_gallery(self, animate: bool = True) -> None:
        """No note is open: the right pane shows its invitation (the name is kept from the days of the full-page gallery)."""
        if self.views.currentIndex() == 0:
            return
        pm = self.views.grab() if animate and MOTION[0] and self.isVisible() else None
        self.views.setCurrentIndex(0)
        if pm is not None:
            flip.crossfade(self.views, pm, 170)

    def _back(self) -> None:
        """Close the open note (saving it first); the list stays where it was."""
        self._commit()
        self._discard_if_empty()
        self.unbind()
        self.writing = False
        self._layout_panes()
        self._fill_list()

    def _esc(self) -> None:
        if self.q.text():
            self.q.setText("")
        elif self.views.currentIndex() == 1:
            self._back()

    # ------------------------------------------------------------------ list ---
    def _set_mode(self, mode: str, persist: bool = True) -> None:
        """"list": folders | list | editor.  "grid": the list pane grows into a card gallery and the editor steps aside."""
        grid = mode == "grid"
        self.board.set_mode(mode)
        self.views.setVisible(not grid)
        self.list_rule.setVisible(not grid)
        self.panes.setStretchFactor(self.listpane, 1 if grid else 0)
        if grid:
            self.listpane.setMinimumWidth(self.LIST_W)
            self.listpane.setMaximumWidth(16777215)
        else:
            self.listpane.setFixedWidth(self.LIST_W)
        if persist:
            try:
                self.ctx.set_pref("notes_view", mode)
            except AttributeError:
                pass

    def _pick_scope(self, kind: str, key: str) -> None:
        self.scope = (kind, key)
        self.side.mark(self.scope)
        self._fill_list()

    def _scope_menu(self) -> None:
        pal = PALETTES[self.ctx.theme]
        m = style_menu(QMenu(self))
        m.aboutToHide.connect(m.deleteLater)
        for (kind, key), it in self.side.items.items():
            a = m.addAction(icons.icon(it.icon_name, pal["muted"], 16), f"{it.text()}   {fa(it.count or 0)}",
                            lambda k=kind, v=key: self._pick_scope(k, v))
            a.setCheckable(True)
            a.setChecked((kind, key) == self.scope)
        m.exec(self.scope_btn.mapToGlobal(self.scope_btn.rect().bottomLeft()))

    def _sync_side(self) -> None:
        notes = self.v["notes"]
        folders = [(f, sum(1 for n in notes if n.get("folder") == f)) for f in logic.note_folders(self.v)]
        tags = logic.note_tags(self.v)
        pinned = sum(1 for n in notes if n.get("pinned"))
        sig = (len(notes), pinned, tuple(folders), tuple(tags))
        if sig != self._side_sig:
            self._side_sig = sig
            self.side.cur = self.scope
            self.side.set_data(len(notes), pinned, folders, tags)
            self.scope = self.side.cur

    def _scope_title(self) -> str:
        kind, key = self.scope
        return {"all": "همه‌ی یادداشت‌ها", "pinned": "سنجاق‌شده", "folder": key, "tag": "#" + key}.get(kind, "یادداشت‌ها")

    def _in_scope(self, n: dict) -> bool:
        kind, key = self.scope
        if kind == "pinned":
            return bool(n.get("pinned"))
        if kind == "folder":
            return n.get("folder") == key
        if kind == "tag":
            return key in (n.get("tags") or ())
        return True

    def _fill_list(self, keep: str | None = None) -> None:
        if not self.ctx.store.is_unlocked:
            return
        self._sync_side()
        cur_id = keep or (self.cur["id"] if self.cur else None)
        q = logic.fold(self.q.text().strip())
        scoped = [n for n in self.v["notes"] if self._in_scope(n)]
        notes = [n for n in scoped
                 if not q or q in logic.fold(n.get("title", "") + " " + logic.note_full_text(n) + " " + " ".join(n.get("tags") or []))]
        notes.sort(key=lambda n: (not n.get("pinned"), _neg(n.get("updatedAt") or n.get("createdAt") or "")))
        self.board.set_notes(notes, cur_id, self.ctx.theme, True)
        self.scope_lb.setText(self._scope_title())
        total = len(scoped)
        self.scope_count.setText((f"{fa(len(notes))} از {fa(total)} یادداشت" if q else f"{fa(total)} یادداشت") if total else "—")
        allv, pinned = self.v["notes"], sum(1 for n in self.v["notes"] if n.get("pinned"))
        self.count_lb.setText((f"{fa(len(allv))} یادداشت" + (f"  ·  {fa(pinned)} سنجاق‌شده" if pinned else "")) if allv else "هنوز چیزی ننوشته‌ای")
        if notes:
            self.empty.show_for(False)
        elif q or self.scope != ("all", ""):
            self.empty.show_for(True, "یادداشتی پیدا نشد", "جست‌وجو یا پوشه را عوض کن.", "نمایش همه",
                                lambda: (self.q.setText(""), self._pick_scope("all", "")))
        else:
            self.empty.show_for(True, "هنوز یادداشتی نداری", "هر فکر، فهرست، طرح یا فلوچارتی را اینجا بنویس.",
                                "＋ یادداشت جدید", self._new)
        self._sync_placeholder()

    def _sync_placeholder(self) -> None:
        has = bool(self.v["notes"])
        if has:
            self.empty_editor.show_for(True, "یک یادداشت را باز کن", "از فهرست انتخاب کن، یا یکی تازه بنویس.", "＋ یادداشت جدید", self._new)
        else:
            self.empty_editor.show_for(False)

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        self._layout_panes()

    # ------------------------------------------------------------------ note ---
    def _new(self) -> None:
        self._commit()
        self._discard_if_empty()
        kind, key = self.scope
        n = logic.new_note("", "", key if kind == "folder" else "")
        if kind == "tag":
            n["tags"] = [key]
        if kind == "pinned":
            n["pinned"] = True
        self.v["notes"].append(n)
        self.ctx.changed()
        self.select_id(n["id"])
        self.title_in.setFocus()

    def select_id(self, nid: str, show: bool = True) -> None:
        if self.cur and self.cur["id"] == nid:
            if show:
                self._show_editor()
            return
        self._commit()
        self._discard_if_empty()
        n = next((x for x in self.v["notes"] if x["id"] == nid), None)
        if not n:
            return
        self.cur = n
        self._loading = True
        self._set_enabled(True)
        self.title_in.setText(n.get("title", ""))
        self.body.setPlainText(logic.note_text(n))
        self.pin.setChecked(bool(n.get("pinned")))
        self.folder_in.setEditText(n.get("folder", ""))
        self.tags_in.setText(" ".join("#" + t for t in n.get("tags") or ()))
        self._load_tail(n)
        self._loading = False
        self._stamp()
        self._tint()
        self._update_stats()
        self.board.set_current(nid)
        self.saved_lb.setText("")
        self._crumb()
        if show:
            self._show_editor()
        self._resize_body()

    def _load_tail(self, n: dict) -> None:
        self._clear_tail()
        for b in (n.get("blocks") or [])[:MAX_TAIL_BLOCKS]:
            if not isinstance(b, dict):
                continue
            w = self._make_block(b.get("t"), b)
            if w is not None:
                self._tail.append(w)
        self._relayout_tail()

    def _make_block(self, kind: str, data: dict | None = None) -> QWidget | None:
        data = data or {}
        if kind == "text":
            w = _TextBlock(str(data.get("text") or ""), data.get("id", ""))
            w.editor.textChanged.connect(self._edited)
            w.editor.cursorPositionChanged.connect(lambda ed=w.editor: self._follow_caret(ed))
            w.btn_del.clicked.connect(lambda _=False, b=w: self._remove_block(b))
            return w
        if kind in ("ink", "flow"):
            w = BlockFrame(kind, {**data, "id": data.get("id") or uid("b")})
            w.changed.connect(self._edited)
            w.delete_req.connect(self._remove_block)
            w.move_req.connect(self._move_block)
            return w
        return None

    def _relayout_tail(self) -> None:
        """(Re)seat the tail blocks in order, between the body and the add-row."""
        for b in self._tail:
            self.col_lay.removeWidget(b)
        for i, b in enumerate(self._tail):
            self.col_lay.insertWidget(1 + i, b)
            b.setEnabled(self.cur is not None)
            b.show()
        self.add_host.setVisible(bool(self._tail))               # the format bar already offers the blocks; this row is for adding more
        self._resize_body()

    def add_block(self, kind: str) -> None:
        if not self.cur or len(self._tail) >= MAX_TAIL_BLOCKS:
            return
        w = self._make_block(kind)
        if w is None:
            return
        pos = len(self._tail)                                   # after the focused block, else at the end
        fw = self.focusWidget()
        for i, b in enumerate(self._tail):
            if fw is not None and (b is fw or b.isAncestorOf(fw)):
                pos = i + 1
                break
        self._tail.insert(pos, w)
        if kind != "text" and pos == len(self._tail) - 1:         # something to type into after a drawing
            self._tail.append(self._make_block("text"))
        self._relayout_tail()
        self._tint()
        self._edited()
        if kind == "text":
            w.editor.setFocus()
        QTimer.singleShot(30, lambda: self.scroll.ensureWidgetVisible(w, 20, 60))

    def _remove_block(self, w: QWidget) -> None:
        if w not in self._tail:
            return
        idx = self._tail.index(w)
        self._tail.remove(w)
        self.col_lay.removeWidget(w)
        w.hide()
        self._removed.append((idx, w))
        del self._removed[:-6]
        self._relayout_tail()
        self._edited()
        t = getattr(self.ctx, "toasts", None)
        if t is not None:
            t.push("بخش حذف شد", "info", "", 7000, action=("برگردان", lambda b=w: self._restore_block(b)))

    def _restore_block(self, w: QWidget) -> None:
        for i, (idx, b) in enumerate(self._removed):
            if b is w:
                del self._removed[i]
                self._tail.insert(min(idx, len(self._tail)), w)
                self._relayout_tail()
                self._edited()
                return

    def _move_block(self, w: QWidget, d: int) -> None:
        if w not in self._tail:
            return
        i = self._tail.index(w)
        j = max(0, min(len(self._tail) - 1, i + d))
        if i != j:
            self._tail[i], self._tail[j] = self._tail[j], self._tail[i]
            self._relayout_tail()
            self._edited()

    # ------------------------------------------------------------------ layout ---
    def eventFilter(self, obj, ev) -> bool:  # noqa: N802
        if obj is self.body and ev.type() == QEvent.Type.KeyPress and ev.text() == "/" and not ev.modifiers():
            c = self.body.textCursor()
            before = c.block().text()[:c.positionInBlock()]
            if not before.strip():                                  # «/» at the start of a line opens the insert menu
                QTimer.singleShot(0, self._slash_menu)
        if obj is self.scroll.viewport() and ev.type() == QEvent.Type.Resize:
            QTimer.singleShot(0, self._resize_body)
        return super().eventFilter(obj, ev)

    def _slash_menu(self) -> None:
        m = QMenu(self)
        style_menu(m)
        for text, fn in (("عنوان", lambda: self._prefix("# ")), ("چک‌لیست", lambda: self._prefix("- [ ] ")),
                         ("بخش متن تازه", lambda: self.add_block("text")), ("طراحی دستی", lambda: self.add_block("ink")),
                         ("فلوچارت", lambda: self.add_block("flow"))):
            m.addAction(text, fn)
        r = self.body.cursorRect()
        m.exec(self.body.viewport().mapToGlobal(r.bottomLeft()))
        self.body.setFocus()

    def _resize_body(self) -> None:
        """With nothing after it the first paragraph fills the page; with blocks it is just as tall as its text."""
        vh = self.scroll.viewport().height()
        if self._tail:
            self.body.set_min_h(120)
        else:
            self.body.set_min_h(max(180, vh - 40 - 26 - 22 - 14))

    def _follow_caret(self, ed: QWidget) -> None:
        if self._loading or not ed.hasFocus():
            return
        r = ed.cursorRect()
        pt = ed.mapTo(self.column, r.bottomLeft())
        self.scroll.ensureVisible(pt.x(), pt.y(), 20, 56)

    # ------------------------------------------------------------------ text ---
    def _all_text(self) -> str:
        parts = [self.body.toPlainText()]
        parts += [b.editor.toPlainText() for b in self._tail if isinstance(b, _TextBlock)]
        return "\n".join(parts)

    @staticmethod
    def _ago(iso: str | None) -> str:
        try:
            d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()
            s = (dt.datetime.now().astimezone() - d).total_seconds()
        except Exception:  # noqa: BLE001
            return ""
        if s < 60:
            return "همین الان"
        if s < 3600:
            return f"{fa(int(s // 60))} دقیقه پیش"
        if s < 86400:
            return f"{fa(int(s // 3600))} ساعت پیش"
        return NotesPage._fmt(iso)

    def _stamp(self) -> None:
        """Under the title: how long ago it was edited, word count and an honest reading time."""
        if not self.cur:
            self.stamp.setText("")
            return
        words = len(self._all_text().split())
        mins = max(1, -(-words // 180))
        self.stamp.setText(f"آخرین ویرایش {self._ago(self.cur.get('updatedAt'))}  ·  {fa(words)} کلمه  ·  حدود {fa(mins)} دقیقه مطالعه")

    def _update_stats(self) -> None:
        self._stamp()
        if not self.cur:
            self.stats.setText("")
            return
        txt = self._all_text()
        d, t = checklist_stats(txt)
        words = len(txt.split())
        s = f"کلمات: {fa(words)}   نویسه‌ها: {fa(len(txt))}"
        if t:
            s += f"\nچک‌لیست: {fa(d)} از {fa(t)} انجام شده"
        inks = sum(1 for b in self._tail if isinstance(b, BlockFrame) and b.kind == "ink")
        flows = sum(1 for b in self._tail if isinstance(b, BlockFrame) and b.kind == "flow")
        if inks or flows:
            s += f"\nطراحی دستی: {fa(inks)}   فلوچارت: {fa(flows)}"
        s += f"\nساخته‌شده: {self._fmt(self.cur.get('createdAt'))}\nویرایش: {self._fmt(self.cur.get('updatedAt'))}"
        self.stats.setText(s)

    @staticmethod
    def _fmt(iso: str | None) -> str:
        try:
            d = dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone()
            j = jalali.to_jalali(d.year, d.month, d.day)
            return f"{fa(j[2])} {jalali.MONTHS_FA[j[1] - 1]} {fa(j[0])} — {fa(d.strftime('%H:%M'))}"
        except Exception:  # noqa: BLE001
            return ""

    def _edited(self, *_a) -> None:
        if self._loading or not self.cur:
            return
        self.saved_lb.setText("در حال ذخیره…")
        self._save_timer.start()
        self._update_stats()
        self._crumb()

    def _variant_changed(self, name: str) -> None:
        if self._loading or not self.cur:
            return
        self.cur["color"] = name
        self._tint()
        self._save_timer.start()

    def _set_color_for(self, nid: str, name: str) -> None:
        n = next((x for x in self.v["notes"] if x["id"] == nid), None)
        if not n:
            return
        n["color"] = name
        n["updatedAt"] = logic.now_iso()
        self.ctx.store.dirty = True
        self.ctx.schedule_save()
        if self.cur and self.cur["id"] == nid:
            self._tint()
        self._fill_list(keep=nid)

    def _toggle_pin_for(self, nid: str) -> None:
        n = next((x for x in self.v["notes"] if x["id"] == nid), None)
        if not n:
            return
        self._commit()
        n["pinned"] = not n.get("pinned")
        self.ctx.store.dirty = True
        self.ctx.schedule_save()
        if self.cur and self.cur["id"] == nid:
            self._loading = True
            self.pin.setChecked(n["pinned"])
            self._loading = False
        self._fill_list(keep=nid)

    def _commit(self) -> None:
        """Write any pending edit now (no-op when nothing is pending)."""
        if self._save_timer.isActive():
            self._save_timer.stop()
            self._do_commit()

    def _focus_editor(self) -> GrowEditor:
        fw = self.focusWidget()
        for b in self._tail:
            if isinstance(b, _TextBlock) and (fw is b.editor):
                return b.editor
        return self.body

    def _wrap(self, a: str, b: str) -> None:
        ed = self._focus_editor()
        c = ed.textCursor()
        sel = c.selectedText()
        c.insertText(f"{a}{sel}{b}")
        if not sel:
            c.movePosition(c.MoveOperation.Left, c.MoveMode.MoveAnchor, len(b))
            ed.setTextCursor(c)
        ed.setFocus()

    def _prefix(self, p: str) -> None:
        ed = self._focus_editor()
        c = ed.textCursor()
        c.movePosition(c.MoveOperation.StartOfLine)
        c.insertText(p)
        ed.setFocus()

    def _collect_blocks(self) -> list[dict]:
        out = [b.data() for b in self._tail]
        while out and out[-1]["t"] == "text" and not out[-1]["text"].strip():     # the spare line after the last drawing
            out.pop()
        return out

    def _do_commit(self) -> None:
        if not self.cur:
            return
        n = self.cur
        n["title"] = self.title_in.text().strip()
        n["pinned"] = self.pin.isChecked()
        n["folder"] = self.folder_in.currentText().strip()
        tags = logic.parse_tags(self.tags_in.text())
        if tags:
            n["tags"] = tags
        else:
            n.pop("tags", None)
        logic.set_note_body(n, self.body.toPlainText())
        blocks = self._collect_blocks()
        if blocks:
            n["blocks"] = blocks
        else:
            n.pop("blocks", None)
        self.ctx.store.dirty = True
        self.ctx.schedule_save()
        self._fill_list(keep=n["id"])
        self._update_stats()
        self._crumb()
        self.saved_lb.setText("ذخیره شد ✓")

    def flush(self) -> None:
        self._commit()

    def _delete(self, confirm: bool = True) -> None:
        if not self.cur:
            return
        if not confirm or dialogs.ask(self, "حذف یادداشت", "یادداشت به سطل زباله منتقل شود؟", True, "حذف"):
            self._commit()                      # the trash copy must carry the last keystrokes (hold-to-delete skips the dialog)
            n = self.cur
            self.ctx.store.trash_put("note", n)
            self.v["notes"] = [x for x in self.v["notes"] if x["id"] != n["id"]]
            self.unbind()
            self.ctx.changed("یادداشت به سطل زباله رفت")

    def _export_one(self) -> None:
        if self.cur:
            self.flush()
            self.ctx.export_notes_md([self.cur], self.cur.get("title") or "note")

    def _export_menu(self) -> None:
        if not self.cur:
            return
        self.flush()
        pal = PALETTES[self.ctx.theme]
        m = style_menu(QMenu(self))
        m.aboutToHide.connect(m.deleteLater)
        m.addAction(icons.icon("export", pal["muted"], 16), "ذخیره به‌صورت PDF…", lambda: self._export("pdf"))
        m.addAction(icons.icon("image", pal["muted"], 16), "ذخیره به‌صورت تصویر (PNG)…", lambda: self._export("png"))
        m.addAction(icons.icon("notes", pal["muted"], 16), "ذخیره به‌صورت Markdown (با تصاویر)…", lambda: self._export("md"))
        m.exec(self.btn_export.mapToGlobal(self.btn_export.rect().bottomLeft()))

    def _export(self, kind: str, path: str | None = None) -> str | None:
        from . import note_export
        if not self.cur:
            return None
        self.flush()
        return note_export.export_note(self, self.cur, kind, path)

    def refresh(self) -> None:
        if not self.ctx.store.is_unlocked:
            return
        self._commit()
        self._side_sig = ()
        self.folder_in.addItems(logic.note_folders(self.v))
        mode = self.ctx.prefs.get("notes_view", "list") if hasattr(self.ctx, "prefs") else "list"
        mode = mode if mode in ("list", "grid") else "list"
        self.mode_sw.set_current(mode)
        self._set_mode(mode, persist=False)
        if self.cur is not None:
            live = next((x for x in self.v["notes"] if x["id"] == self.cur["id"]), None)
            if live is not self.cur:                     # deleted, or the vault was swapped (restore / import): rebind
                self.cur = None
                if live is None:
                    self._set_enabled(False)
                    self.title_in.clear()
                    self.body.clear()
                    self._clear_tail()
                    self._show_gallery(animate=False)
                else:
                    self.select_id(live["id"], show=self.views.currentIndex() == 1)
        self._fill_list()
        self._tint()

    # ------------------------------------------------------------------ more ---
    def _crumb(self) -> None:
        """«folder › title» above the note, so the page always says where the note lives."""
        if not self.cur:
            self.crumb.setText("")
            return
        title = self.title_in.text().strip() or "بدون عنوان"
        folder = self.folder_in.currentText().strip()
        self.crumb.setText((f"{folder}  ›  " if folder else "") + title)

    def _more_menu(self) -> None:
        if not self.cur:
            return
        pal = PALETTES[self.ctx.theme]
        m = style_menu(QMenu(self))
        m.aboutToHide.connect(m.deleteLater)
        m.addAction(icons.icon("notes", pal["muted"], 16), "رونوشت از این یادداشت", self._duplicate)
        m.addAction(icons.icon("export", pal["muted"], 16), "کپی به‌صورت Markdown",
                    lambda: QApplication.clipboard().setText(logic.notes_to_markdown([self._flushed()])))
        m.addSeparator()
        m.addAction(icons.icon("trash", pal["danger"], 16), "انتقال به سطل زباله", self._delete)
        m.exec(self.btn_more.mapToGlobal(self.btn_more.rect().bottomLeft()))

    def _flushed(self) -> dict:
        self.flush()
        return self.cur

    def _duplicate(self) -> None:
        if not self.cur:
            return
        self.flush()
        import copy
        src = self.cur
        n = copy.deepcopy(src)
        n["id"] = uid("n")
        n["title"] = (src.get("title") or "بدون عنوان") + " (رونوشت)"
        n["pinned"] = False
        n["createdAt"] = n["updatedAt"] = logic.now_iso()
        for b in n.get("blocks") or ():
            if isinstance(b, dict):
                b["id"] = uid("b")
        self.v["notes"].append(n)
        self.ctx.changed("رونوشت ساخته شد")
        self.select_id(n["id"])


def alpha_hex(c: str) -> str:
    return c


class QColor_:                                   # (tiny alias so the tint code above reads like the rest of the notes code)
    def __new__(cls, *a):
        from PyQt6.QtGui import QColor
        return QColor(*a)
