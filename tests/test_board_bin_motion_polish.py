# SPDX-License-Identifier: GPL-3.0-or-later
"""Phases 04.8 (kanban), 04.9 (settings + trash), 05 (motion language), 06 (final polish) and the interactive grid."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import datetime as dt

import pytest
from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
from PyQt6.QtGui import QCursor, QMouseEvent
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QWidget

from test_gui import win, setup_vault, PW  # noqa: F401
from aegis_desktop.core import logic, jalali
from aegis_desktop.ui import grid_glow, semantic, theme, tokens
from aegis_desktop.ui.anim import MOTION


# ------------------------------------------------------------------------------------------- 04.8 kanban ---
def _board(win):
    setup_vault(win)
    win.resize(1280, 800); win.show(); win.changed(); win.show_page("kanban")
    QApplication.processEvents()
    return win.pages["kanban"]


def test_kanban_quick_add_lands_in_its_lane_and_stays_open(win):
    kp = _board(win)
    assert "done" not in kp.adds                                         # nothing is added straight to «done»
    kp._open_add("doing")
    ed = kp.adds["doing"]
    assert ed.isVisible()
    ed.setText("کارت سریع"); kp._quick_add("doing")
    x = next(t for t in win.store.vault["tasks"] if t["title"] == "کارت سریع")
    assert logic.kanban_status(x) == "doing" and ed.isVisible() and ed.text() == ""
    QTest.keyClick(ed, Qt.Key.Key_Escape)
    assert not ed.isVisible()
    ids = [kp.lists["doing"].item(i).data(0x100) for i in range(kp.lists["doing"].count())]
    assert x["id"] in ids


def test_kanban_work_limit_is_a_preference_and_warms_the_lane(win):
    kp = _board(win)
    n = len([t for t in win.store.vault["tasks"] if logic.kanban_status(t) == "todo" and not t.get("archived") and not logic.is_event(t)])
    assert n >= 2
    kp.set_wip("todo", 1)
    assert win.prefs["kanban_wip"]["todo"] == 1 and kp.lanes["todo"].over and kp.wip_lb["todo"].isVisibleTo(kp)
    kp.set_wip("todo", 0)
    assert not kp.lanes["todo"].over and not kp.wip_lb["todo"].isVisibleTo(kp)
    assert "todo" not in [k for k, v in (win.prefs["kanban_wip"]).items() if v]   # the vault is untouched: a view preference only


def test_kanban_landing_line_marks_the_sorted_position(win):
    kp = _board(win)
    todo = kp.lists["todo"]
    late = logic.new_task("خیلی بعد", due=jalali.date_to_due(dt.date.today() + dt.timedelta(days=400)))
    win.store.vault["tasks"].append(late)
    early = logic.new_task("دیروز", due=jalali.date_to_due(dt.date.today() - dt.timedelta(days=1)))
    win.store.vault["tasks"].append(early)
    logic.set_status(early, "doing"); logic.set_status(late, "doing")
    win.changed()
    assert kp._slot_of(late["id"], "todo") == todo.count()              # the latest date goes to the end
    assert kp._slot_of(early["id"], "todo") <= 1
    todo.drop_row = 0
    todo.set_target(True); QTest.qWait(260)
    assert todo._insert_y() is not None and not todo.viewport().grab().isNull()
    todo.set_target(False)
    assert todo.drop_row is None


def test_kanban_empty_lane_shows_the_grid(win):
    kp = _board(win)
    for t in win.store.vault["tasks"]:
        if logic.kanban_status(t) == "doing":
            logic.set_status(t, "todo")
    win.changed()
    lw = kp.lists["doing"]
    assert lw.count() == 0 and lw._grid.active()
    assert not lw.viewport().grab().isNull()


# --------------------------------------------------------------------------------- 04.9 settings + trash ---
def test_trash_rows_actions_in_header_and_double_click_restores(win):
    setup_vault(win)
    v = win.store.vault
    t = logic.new_task("برگرد")
    win.store.trash_put("task", t)
    win.changed(); win.show(); win.show_page("trash")
    tp = win.pages["trash"]; tp.refresh()
    assert tp.list.count() == 1 and tp.b_restore.isVisibleTo(tp) and tp.hb.isVisibleTo(tp)
    assert tp.b_restore.parentWidget() is tp.b_empty.parentWidget()           # all three actions share the header row
    it = tp.list.item(0)
    tp.list.setCurrentItem(it)
    tp.list.itemDoubleClicked.emit(it)
    assert any(x["id"] == t["id"] for x in v["tasks"]) and tp.list.count() == 0
    assert not tp.b_restore.isVisibleTo(tp)


def test_settings_nav_has_no_box(win):
    setup_vault(win)
    win.show_page("settings")
    nav = win.pages["settings"].nav
    img = nav.grab().toImage()
    corner = img.pixelColor(2, img.height() - 3)
    assert corner == img.pixelColor(img.width() // 2, img.height() - 3)        # no border or panel fill around the list


# --------------------------------------------------------------------------------------- 05 motion ---
def test_durations_snap_to_three_tiers_and_rituals_keep_their_time():
    assert {tokens.snap_ms(m) for m in (90, 140, 160, 180)} == {tokens.MS_MICRO}
    assert {tokens.snap_ms(m) for m in (200, 240, 260)} == {tokens.MS_PANEL}
    assert {tokens.snap_ms(m) for m in (300, 420, 520)} == {tokens.MS_LARGE}
    assert tokens.snap_ms(2400) == 2400 and tokens.snap_ms(0) == 0
    assert (tokens.MS_MICRO, tokens.MS_PANEL, tokens.MS_LARGE) == (140, 220, 300)


def test_one_easing_family_in_the_ui_code():
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / "aegis_desktop" / "ui"
    bad = [p.name for p in root.glob("*.py") if any(k in p.read_text(encoding="utf-8") for k in
                                                     ("Type.OutBack", "Type.InOutQuad", "Type.InOutSine", "Type.OutElastic", "Type.OutBounce"))]
    assert bad == []


def test_helper_animations_land_at_once_under_reduce_motion(qtbot):
    from aegis_desktop.ui.fx_widgets import _Anim
    w = QWidget(); qtbot.addWidget(w)
    a = _Anim(w, 0.0, 250)
    assert a.a.duration() == tokens.MS_PANEL
    old = MOTION[0]
    try:
        MOTION[0] = False
        a.to(1.0)
        assert a.value == 1.0
    finally:
        MOTION[0] = old


def test_day_seal_takes_about_a_second(win):
    from aegis_desktop.ui import moments
    setup_vault(win)
    win.show(); win.show_page("today"); win.resize(1180, 760); QTest.qWait(300)
    page = win.pages["today"]
    moments.seal_day(page)
    ov = [w for w in page.children() if isinstance(w, moments._Seal)][0]
    assert ov.an.duration() == tokens.MS_SEAL == 1000


# ---------------------------------------------------------------------------------------- 06 polish ---
def test_five_themes_and_every_retired_key_has_a_home():
    assert theme.THEME_ORDER == ["noir", "midnight", "aegis-light", "ivory", "navy-snow"]
    assert [theme.THEMES[k]["mode"] for k in theme.THEME_ORDER] == ["dark"] * 2 + ["light"] * 3
    for old, new in theme.RETIRED.items():
        assert new in theme.THEMES and theme.resolve(old) == new
    assert theme.resolve("nonsense") == theme.DEFAULT_THEME


def test_set_pref_stores_the_successor_of_a_retired_theme(win):
    setup_vault(win)
    win.set_pref("palette", "coffee")
    assert win.prefs["palette"] == "noir"
    win.set_pref("palette", "sage-forest")                          # 3.2: the green theme is gone, its users land on Noir
    assert win.prefs["palette"] == "noir"
    win.set_pref("palette", "aqua")
    assert win.prefs["palette"] == "navy-snow" and win.theme == "light"
    win.set_pref("palette", "noir")


def test_goals_never_wear_the_alarm_hue():
    for pal in (theme.THEMES["noir"]["pal"], theme.THEMES["aegis-light"]["pal"]):
        rose = semantic.slot_color(semantic.ALARM, pal)
        assert semantic.goal_color("g", pal, "c1") != rose
        assert semantic.goal_color("g", pal, "c4") == semantic.slot_color(4, pal)
    assert semantic.next_slot([], skip=(1,)) == "c2"


def test_habit_week_strip_goes_compact_on_narrow_rows(qtbot):
    from aegis_desktop.ui.premium import WeekStrip
    from PyQt6.QtGui import QColor
    s = WeekStrip({dt.date.today().isoformat(): {"d": 1}}, QColor("#7aa2f7")); qtbot.addWidget(s); s.show()
    wide = s.grab().toImage()
    s.set_compact(True)
    assert (s.width(), s.height()) == (196, 34) and s.grab().toImage() != wide
    s.set_compact(False)
    assert (s.width(), s.height()) == (280, 60)


def test_tasks_bulk_bar_floats(win):
    setup_vault(win)
    assert win.pages["tasks"].bulk.objectName() == "FloatBar"
    assert "FloatBar" in win.app.styleSheet() or "FloatBar" in win.styleSheet()


@pytest.mark.parametrize("size", [(1100, 700), (1440, 900), (1920, 1080)])
def test_every_page_fits_supported_window_sizes(win, size):
    setup_vault(win)
    win.resize(*size); win.show()
    for key in ("today", "tasks", "calendar", "kanban", "notes", "habits", "goals", "focus", "reports", "trash", "settings"):
        win.show_page(key); QApplication.processEvents()
        pg = win.pages[key]
        assert pg.minimumSizeHint().width() <= pg.width() + 1, (key, pg.minimumSizeHint().width(), pg.width())
        assert not pg.grab().isNull()


def test_reading_columns_let_the_room_light_through(win):
    setup_vault(win)
    win.show_page("trash")
    col = [w for w in win.pages["trash"].findChildren(QWidget) if w.objectName() == "PageColumn"]
    assert col and "PageColumn" in (win.app.styleSheet() + win.styleSheet())


# ---------------------------------------------------------------------------------- interactive grid ---
def _move(w, pos):
    QCursor.setPos(w.mapToGlobal(pos))
    ev = QMouseEvent(QEvent.Type.MouseMove, QPointF(pos), QPointF(w.mapToGlobal(pos)), Qt.MouseButton.NoButton,
                     Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    QApplication.sendEvent(w, ev)


def test_grid_lights_under_the_pointer_and_fades(qtbot, monkeypatch):
    host = grid_glow.GridSurface(cell=20); qtbot.addWidget(host)
    host.resize(400, 300); host.show(); QTest.qWait(20)
    g = host.grid
    monkeypatch.setattr(grid_glow, "QCursor", type("C", (), {"pos": staticmethod(lambda: host.mapToGlobal(QPoint(105, 105)))}))
    old = MOTION[0]
    try:
        MOTION[0] = True
        _move(host, QPoint(105, 105))
        assert g.cells.get((5, 5)) == 1.0 and g.cells.get((6, 5), 0) > 0      # the cell and a softer ring around it
        lit = host.grab().toImage()
        g.cells.clear(); host.update()
        assert host.grab().toImage() != lit
        g.cells[(5, 5)] = 1.0
        assert g._decay(grid_glow.FADE_S * 2) is False and not g.cells             # fully faded after the fade time
        MOTION[0] = False
        _move(host, QPoint(150, 150))
        assert not g.cells                                                         # Reduce motion: the grid stays, no light
    finally:
        MOTION[0] = old


def test_grid_is_inactive_when_the_list_has_content(win):
    setup_vault(win)
    win.show(); win.show_page("today"); QApplication.processEvents()
    hero = win.pages["today"].hero
    assert hero.grid is not None and hero.grid.mask == "corner" and not win.pages["today"].band.grid


# ------------------------------------------------------------------- notes: ticked Persian checklist lines ---
def test_note_direction_rule():
    from aegis_desktop.ui.premium import note_direction
    R, L, A = Qt.LayoutDirection.RightToLeft, Qt.LayoutDirection.LeftToRight, Qt.LayoutDirection.LayoutDirectionAuto
    assert note_direction("- [ ] شیر\nیادداشت") == A                     # nothing flips: paragraphs choose their own way
    assert note_direction("- [x] خرید نان\n- [ ] شیر") == R             # a ticked Persian item: the note stays right-to-left
    assert note_direction("- [x] buy bread\n- [ ] milk") == A
    assert note_direction("- [x] خرید\nplain english line\nanother one\nthird") == L      # majority decides a mixed note


def test_ticked_persian_items_line_up_with_unticked_ones(qtbot):
    from aegis_desktop.ui.premium import NoteEditor
    from PyQt6.QtGui import QTextCursor
    e = NoteEditor(); qtbot.addWidget(e)
    e.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    e.resize(520, 300); e.show()
    e.setPlainText("- [x] خرید نان\n- [ ] شیر و پنیر")
    QTest.qWait(30)
    doc = e.document()
    assert all(doc.findBlockByNumber(i).blockFormat().layoutDirection() == Qt.LayoutDirection.RightToLeft for i in (0, 1))   # Phase 17: per paragraph

    def start_x(block_no):
        c = QTextCursor(doc.findBlockByNumber(block_no))
        return e.cursorRect(c).x()
    assert abs(start_x(0) - start_x(1)) <= 2                            # both items start at the same (right) edge
    e.setPlainText("نوشته‌ی ساده\nsimple line")
    assert doc.defaultTextOption().textDirection() == Qt.LayoutDirection.LayoutDirectionAuto
