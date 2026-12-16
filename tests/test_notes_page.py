# SPDX-License-Identifier: GPL-3.0-or-later
"""the notes page - no big title, flat page, first-line titles, empty notes dropped, writing mode, floating bar."""
from PyQt6.QtWidgets import QApplication

from aegis_desktop.core import logic
from aegis_desktop.ui.notes_board import PaperFrame, display_title
from tests.test_gui import setup_vault, win  # noqa: F401  (fixture)


def _page(win):
    setup_vault(win)
    win.show_page("notes")
    QApplication.processEvents()
    return win.pages["notes"]


def test_display_title_comes_from_the_first_line():
    n = logic.new_note("", "## **سلام** دنیا\nدومی")
    assert display_title(n) == "سلام دنیا"
    assert display_title(logic.new_note("", "- [x] خرید")) == "خرید"
    assert display_title(logic.new_note("", "")) == "بدون عنوان"
    assert display_title(logic.new_note("عنوان", "متن")) == "عنوان"


def test_empty_note_is_dropped_when_left(win):
    p = _page(win)
    before = len(win.store.vault["notes"])
    p._new()
    assert len(win.store.vault["notes"]) == before + 1
    p._back()
    assert len(win.store.vault["notes"]) == before                       # nothing written: nothing kept
    p._new()
    p.title_in.setText("چیزی")
    p._edited()
    p._back()
    assert len(win.store.vault["notes"]) == before + 1                   # a note with content stays


def test_page_is_flat_and_header_is_gone(win):
    p = _page(win)
    p._new()
    assert isinstance(p.paper, PaperFrame) and p.paper.fill is None      # default colour: no page behind the text
    assert p.new_btn.width() == 34 and p.new_btn.isVisibleTo(p)
    assert p.dock.isHidden()


def test_writing_mode_hides_folders_and_list(win):
    p = _page(win)
    win.resize(1500, 800)
    QApplication.processEvents()
    p._new()
    p.title_in.setText("x")
    p._edited()
    p.set_writing(True)
    assert not p.listpane.isVisibleTo(p) and not p.side.isVisibleTo(p)
    p.set_writing(False)
    assert p.listpane.isVisibleTo(p) and p.side.isVisibleTo(p)
    p._back()
    p.set_writing(True)
    assert not p.writing                                                  # nothing open: nothing to write


def test_floating_bar_follows_the_selection(win):
    p = _page(win)
    p._new()
    p.body.setPlainText("سلام")
    p.body.setFocus()
    p.body.selectAll()
    p.selbar.follow(p.body)
    assert p.selbar.btns["bold"] is not None
    p.selbar.btns["bold"].click()
    assert p.body.toPlainText() == "**سلام**"
