# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 04.4b - goals as a roadmap: bars on a Jalali month axis, milestone steps, today line, open by click or keyboard."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import datetime as dt

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from test_gui import win, setup_vault, PW  # noqa: F401
from aegis_desktop.core import logic, jalali
from aegis_desktop.ui.goals_road import RoadmapView, HEAD, ROW

TODAY = dt.date.today()


def _goal(title, created_ago, left, ms=(0, 0)):
    g = logic.new_goal(title, ms=[{"text": f"م{i}", "done": i < ms[0]} for i in range(ms[1])])
    g["createdAt"] = (dt.datetime.now() - dt.timedelta(days=created_ago)).astimezone().isoformat()
    g["deadline"] = jalali.date_to_due(TODAY + dt.timedelta(days=left)) if left is not None else None
    return g


def _road(qtbot, goals, prog=None, rtl=True):
    r = RoadmapView()
    qtbot.addWidget(r)
    r.setLayoutDirection(Qt.LayoutDirection.RightToLeft if rtl else Qt.LayoutDirection.LeftToRight)
    r.resize(900, 500)
    r.set_goals(goals, prog or {g["id"]: 0 for g in goals})
    r.show()
    return r


def test_axis_runs_from_the_start_edge_and_covers_every_goal(qtbot):
    gs = [_goal("a", 60, 30), _goal("b", 10, 200)]
    for rtl in (True, False):
        r = _road(qtbot, gs, rtl=rtl)
        assert r.d0 < TODAY - dt.timedelta(days=60) and r.d1 > TODAY + dt.timedelta(days=200)
        early, late = r.x_of(TODAY - dt.timedelta(days=30)), r.x_of(TODAY + dt.timedelta(days=30))
        assert (early > late) if rtl else (early < late)           # earlier = start edge: right in RTL, left in LTR
        assert not r.grab().isNull()


def test_rows_open_the_goal_by_click_and_keyboard(qtbot):
    gs = [_goal("اول", 20, 40, (1, 2)), _goal("دوم", 5, None)]
    r = _road(qtbot, gs)
    got = []
    r.opened.connect(got.append)
    r.grab()
    QTest.mouseClick(r, Qt.MouseButton.LeftButton, pos=r._rects[1].center().toPoint())
    assert got == [gs[1]]
    r.setFocus()
    QTest.keyClick(r, Qt.Key.Key_Up)
    QTest.keyClick(r, Qt.Key.Key_Return)
    assert got[-1] is gs[0]
    QTest.keyClick(r, Qt.Key.Key_Down)
    QTest.keyClick(r, Qt.Key.Key_Down)                                 # never walks past the last goal
    assert r._sel == 1


def test_tooltip_states_progress_steps_and_days(qtbot):
    g = _goal("هدف", 10, -5, (1, 3))
    r = _road(qtbot, [g], {g["id"]: 33})
    t = r.tip(0)
    assert "۳۳٪" in t and "۱ از ۳" in t and "گذشته" in t
    g2 = _goal("بی‌سررسید", 3, None)
    r.set_goals([g2], {g2["id"]: None})
    assert "بدون سررسید" in r.tip(0) and "—" in r.tip(0)


def test_height_follows_the_number_of_goals_and_empty_is_safe(qtbot):
    r = _road(qtbot, [])
    assert r.sizeHint().height() == HEAD + ROW + 14 and not r.grab().isNull()
    r.set_goals([_goal(f"g{i}", 5, 20) for i in range(7)], {})
    assert r.sizeHint().height() == HEAD + 7 * ROW + 14 and not r.grab().isNull()


def test_page_defaults_to_roadmap_lists_still_built_and_empty_state_wins(win, qtbot):
    setup_vault(win)
    v = win.store.vault
    v["goals"][:] = [_goal("یک", 30, 60, (1, 2)), _goal("دو", 5, None)]
    win.resize(1280, 800); win.show(); win.changed(); win.show_page("goals")
    QApplication.processEvents()
    gp = win.pages["goals"]
    gp.refresh()
    assert gp.view_sw.cur == "road" and gp.views.currentWidget() is gp.road_scroll
    from aegis_desktop.ui.premium import GoalCard
    assert sum(isinstance(gp.box.itemAt(i).widget(), GoalCard) for i in range(gp.box.count())) == 2                           # the list stays complete behind the switch
    gp.view_sw.set_current("list", True)
    assert gp.views.currentWidget() is gp.scroll
    gp.view_sw.set_current("road", True)
    v["goals"].clear(); win.changed(); gp.refresh()
    assert gp.views.currentWidget() is gp.scroll                         # no goals: the empty state, not an empty axis


def test_clicking_a_bar_opens_the_editor(win, qtbot, monkeypatch):
    setup_vault(win)
    g = _goal("باز شود", 10, 30)
    win.store.vault["goals"][:] = [g]
    win.resize(1280, 800); win.show(); win.changed(); win.show_page("goals")
    gp = win.pages["goals"]; gp.refresh(); gp.road.grab()
    seen = []
    monkeypatch.setattr(win, "edit_goal", lambda x: seen.append(x))
    QTest.mouseClick(gp.road, Qt.MouseButton.LeftButton, pos=gp.road._rects[0].center().toPoint())
    assert seen == [g]
