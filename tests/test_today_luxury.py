# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 03.3 - the Today page's luxury pass: hero panel, habit chips, vertical day timeline."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import datetime as dt

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from test_gui import win, setup_vault, PW  # noqa: F401
from aegis_desktop.core import logic, jalali
from aegis_desktop.ui import today_kit


def _timed(title, a, b=None, done=False):
    t = logic.new_task(title, due=jalali.today_jalali())
    t["timeFrom"], t["timeTo"], t["done"] = a, b, done
    return t


def _open_today(win, tasks, habits=()):
    setup_vault(win)
    v = win.store.vault
    v["tasks"][:] = tasks
    v["habits"][:] = list(habits)
    win.resize(1280, 800)
    win.show()
    win.changed()
    win.show_page("today")
    QApplication.processEvents()
    pg = win.pages["today"]
    pg.refresh()
    return pg


def test_timeline_lanes_put_overlaps_side_by_side(qapp):
    tl = today_kit.DayTimeline()
    tl.set_tasks([_timed("a", "09:00", "10:00"), _timed("b", "09:30", "10:30"), _timed("c", "11:00", "11:30")],
                 dt.datetime(2026, 1, 1, 9, 45))
    rows = {r["t"]["title"]: r for r in tl.canvas.items}
    assert rows["a"]["n"] == rows["b"]["n"] == 2 and rows["a"]["lane"] != rows["b"]["lane"]
    assert rows["c"]["n"] == 1 and rows["c"]["lane"] == 0
    assert not tl.canvas.grab().isNull()


def test_timeline_ignores_untimed_and_reports_count(qapp):
    tl = today_kit.DayTimeline()
    n = tl.set_tasks([_timed("x", "08:00"), logic.new_task("untimed")], dt.datetime(2026, 1, 1, 12, 0))
    assert n == 1 and tl.canvas.items[0]["b"] - tl.canvas.items[0]["a"] == 45        # no end time: a 45-minute block
    assert tl.set_tasks([logic.new_task("untimed")]) == 0


def test_timeline_block_click_opens_the_task(win, qtbot):
    pg = _open_today(win, [_timed("جلسه", "09:00", "10:00")])
    tl = pg.timeline
    assert tl.isVisibleTo(pg)
    tl.canvas.update(); tl.canvas.grab()                              # paint once so hit rects exist
    got = []
    tl.picked.connect(got.append)
    rect, tid = tl.canvas._hits[0]
    QTest.mouseClick(tl.canvas, Qt.MouseButton.LeftButton, pos=rect.center().toPoint())
    assert got == [tid]


def test_timeline_hidden_without_timed_tasks_and_on_narrow_pages(win):
    pg = _open_today(win, [logic.new_task("بدون ساعت", due=jalali.today_jalali())])
    assert not pg.timeline.isVisibleTo(pg)
    pg = _open_today(win, [_timed("الف", "09:00", "10:00")])
    assert pg.timeline.isVisibleTo(pg)
    win.resize(900, 700); QApplication.processEvents()
    assert pg.width() < pg.TIMELINE_MIN and not pg.timeline.isVisibleTo(pg)


def test_habit_chips_show_and_toggle_today(win):
    h = logic.new_habit("مطالعه")
    pg = _open_today(win, [logic.new_task("x", due=jalali.today_jalali())], [h])
    chips = pg.habit_row.findChildren(today_kit.HabitChip)
    assert len(chips) == 1 and not chips[0].done and pg.habit_row.isVisibleTo(pg)
    chips[0].click()
    assert dt.date.today().isoformat() in h["log"]
    chips = pg.habit_row.findChildren(today_kit.HabitChip)
    assert chips and chips[0].done
    chips[0].click()
    assert dt.date.today().isoformat() not in h["log"]


def test_habit_row_hidden_without_habits_and_folds_extras(win):
    pg = _open_today(win, [])
    assert not pg.habit_row.isVisibleTo(pg)
    hs = [logic.new_habit(f"عادت‌ی شماره {i} با نام بلند") for i in range(12)]
    pg = _open_today(win, [], hs)
    shown = len(pg.habit_row.findChildren(today_kit.HabitChip))
    assert 1 <= shown < 12


def test_glow_panel_paints_in_both_directions_and_every_theme(win, qapp):
    for rtl in (True, False):
        p = today_kit.GlowPanel(glow=True)
        p.setLayoutDirection(Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight)
        p.resize(420, 120)
        assert not p.grab().isNull()
    setup_vault(win)
    from aegis_desktop.ui.theme import PALETTES
    for theme in list(PALETTES)[:4]:
        win.theme = theme
        pg = win.pages["today"]
        assert not pg.hero.grab().isNull()


def test_today_keeps_its_contract(win):
    pg = _open_today(win, [_timed("الف", "09:00", "10:00")])
    for name in ("day_lb", "date_lb", "sub_lb", "tiles", "band", "quick", "overdue", "today", "today_empty", "_card_over", "_card_today", "hero"):
        assert hasattr(pg, name), name
    assert pg.hero.glow and not pg.band.glow                          # scarcity rule: the hero glows, the now band does not
