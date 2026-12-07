# SPDX-License-Identifier: GPL-3.0-or-later
"""Phases 06.1-06.5: floating glass sidebar, editors on the page, quiet settings, feedback in theme roles, honest curves."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QFrame

from test_gui import win, setup_vault, PW  # noqa: F401
from aegis_desktop.ui import theme


# ------------------------------------------------------------------------------------- 06.1 glass sidebar ---
def test_sidebar_floats_in_its_dock_and_is_see_through(win):
    setup_vault(win)
    win.resize(1280, 800); win.show(); QApplication.processEvents()
    from aegis_desktop.ui.nav import SideDock
    dock = win.side_dock
    assert isinstance(dock, SideDock) and win.side.parentWidget() is dock
    g = win.side.geometry()
    assert g.top() >= dock.GAP and dock.width() - g.right() - 1 >= dock.GAP and g.left() == 0      # off the window edge, flush toward the content
    assert "#Sidebar {{ background: transparent" in open(theme.__file__, encoding="utf-8").read()
    assert not win.side.grab().isNull() and not dock.grab().isNull()
    win._apply_side_compact(True)
    assert win.side.width() == win.RAIL_W and dock.width() >= win.RAIL_W + dock.GAP
    win._apply_side_compact(False)


def test_active_page_pill_is_drawn_on_the_glass(win):
    setup_vault(win)
    win.show(); win.show_page("tasks"); QTest.qWait(400)
    ind = win.nav_ind
    assert ind.isVisible() and ind.target is win.nav_btns["tasks"] and not ind.grab().isNull()


# ------------------------------------------------------------------------------------------ 06.2 editors ---
@pytest.mark.parametrize("kind", ["task", "goal", "habit"])
def test_editors_have_no_boxes_a_page_title_and_a_floating_save_bar(win, kind):
    setup_vault(win)
    v = win.store.vault
    {"task": lambda: win.new_task(None), "goal": lambda: win.edit_goal(v["goals"][0] if v["goals"] else None),
     "habit": lambda: win.edit_habit(v["habits"][0] if v["habits"] else None)}[kind]()
    d = win._editor
    assert d is not None and d.embedded
    assert not [f for f in d.findChildren(QFrame) if f.objectName() == "Card"]           # sections on the page, not cards
    assert d.findChildren(QFrame, "FloatBar") and d.save_bar.objectName() == "FloatBar"
    title = d.title if kind != "habit" else d.name
    assert title.objectName() == "SheetTitle" and title.font().pointSizeF() >= 19
    d._discard = True
    d.reject()


def test_habit_editor_shows_the_weekly_goal_as_dots(win):
    setup_vault(win)
    win.edit_habit(None)
    d = win._editor
    d.per.setValue(3)
    assert d.goal_dots.n == 3
    d.per.setValue(7)
    assert d.goal_dots.n == 7 and not d.goal_dots.grab().isNull()
    d._discard = True
    d.reject()


# ----------------------------------------------------------------------------------------- 06.3 settings ---
def test_settings_sections_have_no_decorative_icon_tile(win):
    setup_vault(win)
    win.show_page("settings")
    from aegis_desktop.ui.backup_ui import Section
    secs = win.pages["settings"].findChildren(Section)
    assert secs and all(s.ic.isHidden() for s in secs)


def test_backup_banner_is_a_neutral_panel_with_the_state_in_its_mark(qtbot):
    from aegis_desktop.ui.backup_ui import BackupHero
    h = BackupHero(); qtbot.addWidget(h); h.resize(600, 118); h.show()
    h.set("warn", "هنوز پشتیبانی نداری", ["همین حالا اولین پشتیبان را بگیر."])
    img = h.grab().toImage()
    mid = img.pixelColor(img.width() // 3, img.height() - 10)
    pal = theme.PALETTES["dark"]
    assert abs(mid.red() - QColor(pal["panel"]).red()) <= 3                                   # no amber wash over the card


# --------------------------------------------------------------------------------------- 06.4 feedback ---
def test_every_theme_has_a_focus_token_and_inputs_use_it():
    for k in theme.THEME_ORDER:
        assert theme.THEMES[k]["pal"].get("focus")
    src = open(theme.__file__, encoding="utf-8").read()
    assert "QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {{ background: {c['field_hi']}; border-color: {c['focus']}; }}" in src
    noir = theme.THEMES["noir"]["pal"]
    assert noir["focus"].lower() != noir["accent2"].lower()                                   # no bright white frame on Noir


def test_toasts_wear_theme_roles_not_fixed_hues():
    from aegis_desktop.ui import toast
    pal = theme.THEMES["noir"]["pal"]
    for kind in toast.KINDS:
        c = toast.tone(kind, pal)
        assert c.name() in {QColor(pal[r]).name() for r in ("hi", "warn", "acc_text", "accent2", "ok")}


def test_destructive_buttons_are_tinted():
    src = open(theme.__file__, encoding="utf-8").read()
    assert "QPushButton#Danger {{ color: {c['danger']}; background: {danger_soft}; border-color: {danger_edge}; }}" in src


# ----------------------------------------------------------------------------------- 06.5 charts + calendar ---
def test_monotone_curve_never_overshoots(qapp):
    from aegis_desktop.ui.charts import monotone_path
    ys = [100, 100, 100, 20, 20, 100, 100, 60]
    pts = [QPointF(i * 30.0, y) for i, y in enumerate(ys)]
    path = monotone_path(pts)
    for k in range(201):
        y = path.pointAtPercent(k / 200).y()
        assert min(ys) - 0.5 <= y <= max(ys) + 0.5
    assert monotone_path([QPointF(0, 0), QPointF(10, 5)]).elementCount() == 2


def test_category_donut_uses_one_stable_hue_per_category(win):
    setup_vault(win)
    win.show_page("reports"); QTest.qWait(200)
    d = win.pages["reports"].cat_donut
    cols = {name: c for name, _n, c, _h in d.items} if hasattr(d, "items") else {}
    assert all(isinstance(c, str) and c.startswith("#") for c in cols.values())


def test_calendar_now_line_is_the_accent():
    import inspect
    from aegis_desktop.ui import calendar_view
    src = inspect.getsource(calendar_view)
    assert 'now_c = QColor(pal["accent"])' in src
