# SPDX-License-Identifier: GPL-3.0-or-later
"""The notes page as a three-pane notes app: folders and tags | the list | the editor."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import datetime as dt

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from test_gui import win, setup_vault, PW  # noqa: F401
from aegis_desktop.core import logic


def _seed(win):
    v = win.store.vault
    v["notes"] = []
    for title, body, folder, tags, ago in (("برنامه‌ی هفته", "- [ ] یک\n- [x] دو", "کار", ["مهم", "هفتگی"], 0),
                                           ("کتاب‌ها", "سرگذشت یک ایده", "شخصی", ["کتاب"], 3),
                                           ("ایده", "یک برنامه‌ی کوچک", "کار", ["مهم"], 40)):
        n = logic.new_note(title, body, folder)
        n["tags"] = list(tags)
        n["updatedAt"] = (dt.datetime.now() - dt.timedelta(days=ago)).astimezone().isoformat()
        v["notes"].append(n)
    win.changed()
    win.show_page("notes")
    QApplication.processEvents()
    return win.pages["notes"]


def test_parse_tags_and_counts():
    assert logic.parse_tags("کار، #ایده  طرح; کار #") == ["کار", "ایده", "طرح"]
    assert logic.parse_tags("") == [] and len(logic.parse_tags(" ".join(f"t{i}" for i in range(40)))) == 12
    v = {"notes": [{"tags": ["a", "b"]}, {"tags": ["a"]}, {}, {"tags": [5, ""]}]}
    assert logic.note_tags(v) == [("a", 2), ("b", 1)]


def test_store_keeps_tags_a_list_of_text(win):
    setup_vault(win)
    n = logic.new_note("t", "b")
    n["tags"] = "not a list"
    m = logic.new_note("u", "b")
    m["tags"] = ["ok", 7, None, ["x"]]
    win.store.vault["notes"] += [n, m]
    win.store._sanitize() if hasattr(win.store, "_sanitize") else None
    win.store.save(); win.lock(); win.auth.u1.edit.setText(PW); win.auth._unlock()
    got = {x["title"]: x for x in win.store.vault["notes"]}
    assert got["t"]["tags"] == [] and all(isinstance(t, str) for t in got["u"]["tags"])


def test_three_panes_and_scopes(win):
    setup_vault(win)
    p = _seed(win)
    p.resize(1180, 700)
    p.show(); QApplication.processEvents()
    assert p.side.isVisible() and p.listpane.isVisible() and p.views.isVisible()
    assert p.views.currentIndex() == 0                                    # nothing open yet: the right pane invites
    assert p.board.count() == 3
    assert p.side.items[("all", "")].count == 3 and p.side.items[("folder", "کار")].count == 2
    assert p.side.items[("tag", "مهم")].count == 2
    p._pick_scope("folder", "کار")
    assert p.board.count() == 2 and p.scope_lb.text() == "کار"
    p._pick_scope("tag", "کتاب")
    assert p.board.count() == 1 and p.scope_lb.text() == "#کتاب"
    p._pick_scope("all", "")
    p.q.setText("هفتگی")                                                  # the search reads tags too
    p._fill_list()
    assert p.board.count() == 1
    p.q.setText("")
    p._fill_list()
    assert p.board.count() == 3


def test_new_note_inherits_the_scope(win):
    setup_vault(win)
    p = _seed(win)
    p._pick_scope("folder", "شخصی")
    p._new()
    assert p.cur["folder"] == "شخصی" and p.views.currentIndex() == 1
    p._pick_scope("tag", "مهم")
    p._new()
    assert p.cur["tags"] == ["مهم"]
    assert p.tags_in.text() == "#مهم"


def test_tags_are_edited_on_the_note(win):
    setup_vault(win)
    p = _seed(win)
    p.select_id(win.store.vault["notes"][1]["id"])
    p.tags_in.setText("#کتاب  #داستان، شخصی")
    p.tags_in.textEdited.emit(p.tags_in.text())
    p.flush()
    assert p.cur["tags"] == ["کتاب", "داستان", "شخصی"]
    assert ("tag", "داستان") in p.side.items                              # the sidebar follows
    p.tags_in.setText("")
    p.tags_in.textEdited.emit("")
    p.flush()
    assert "tags" not in p.cur


def test_opening_a_note_does_not_touch_it(win):
    setup_vault(win)
    p = _seed(win)
    n = win.store.vault["notes"][2]
    before = n["updatedAt"]
    p.select_id(n["id"])
    QApplication.processEvents(); QTest.qWait(80)
    assert n["updatedAt"] == before                                       # reading is not editing
    assert p.crumb.text() == "کار  ›  ایده"


def test_list_groups_by_recency_and_gallery_takes_the_editor_place(win):
    setup_vault(win)
    p = _seed(win)
    heads = [t for _k, t, _i in p.board.canvas._sections()]
    assert heads == ["امروز", "هفته‌ی اخیر", "قدیمی‌تر"]
    p.mode_sw.set_current("grid"); p._set_mode("grid", persist=False)
    assert not p.views.isVisible() and p.board.canvas.mode == "grid"
    p.select_id(win.store.vault["notes"][0]["id"])                        # picking a card goes back to the panes
    assert p.board.canvas.mode == "list" and p.views.currentIndex() == 1


def test_narrow_page_folds_the_sidebar(win):
    setup_vault(win)
    p = _seed(win)
    win.resize(1500, 800); QApplication.processEvents()
    assert p.width() >= p.SIDE_MIN_PAGE and p.side.isVisible() and not p.scope_btn.isVisible()
    win.resize(980, 700); QApplication.processEvents()
    assert not p.side.isVisible() and p.scope_btn.isVisible() and p.new_btn.isVisible()                # «new» lives in the page header


def test_close_note_and_duplicate(win):
    setup_vault(win)
    p = _seed(win)
    src = win.store.vault["notes"][0]
    p.select_id(src["id"])
    p._duplicate()
    assert len(win.store.vault["notes"]) == 4 and p.cur["id"] != src["id"] and p.cur["title"].endswith("(رونوشت)")
    assert p.cur["tags"] == src["tags"] and p.cur is not src
    p._back()
    assert p.cur is None and p.views.currentIndex() == 0 and p.board.canvas.cur is None


def test_checklist_boxes_toggle_with_a_click(win):
    setup_vault(win)
    p = _seed(win)
    p.show(); p.resize(1180, 700)
    p.select_id(win.store.vault["notes"][0]["id"])
    QApplication.processEvents()
    ed = p.body
    ed.grab()                                                             # a paint records where the boxes are
    boxes = ed._check_geo()
    assert [d for _r, _b, d in boxes] == [False, True]
    r, _blk, _d = boxes[0]
    QTest.mouseClick(ed.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(r.center().x()), int(r.center().y())))
    assert ed.toPlainText().split("\n")[0] == "- [x] یک"
    ed.grab()
    r2, _b2, _d2 = ed._check_geo()[1]
    QTest.mouseClick(ed.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(r2.center().x()), int(r2.center().y())))
    assert ed.toPlainText().split("\n")[1] == "- [ ] دو"                  # and back
    assert ed.toPlainText().startswith("- [x] یک")


def test_notes_panes_render(win):
    setup_vault(win)
    p = _seed(win)
    p.show(); p.resize(1180, 700)
    p.select_id(win.store.vault["notes"][0]["id"])
    for w in (p.side, p.listpane, p.paper, p.board.viewport()):
        assert not w.grab().isNull()
