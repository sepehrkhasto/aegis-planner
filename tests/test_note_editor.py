# SPDX-License-Identifier: GPL-3.0-or-later
"""the note editor is a rich-text widget that still saves plain text."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextBlockFormat
from PyQt6.QtWidgets import QTextEdit

from aegis_desktop.ui.premium import NoteEditor


def _blocks(e):
    b = e.document().begin()
    while b.isValid():
        yield b
        b = b.next()


def test_editor_is_rich_but_plain_text_round_trips(qtbot):
    e = NoteEditor(); qtbot.addWidget(e)
    assert isinstance(e, QTextEdit) and not e.acceptRichText()
    src = "سلام دنیا\nlpic one : english\n- [x] خرید نان\n\n==مهم== و **پررنگ**"
    e.setPlainText(src)
    assert e.toPlainText() == src


def test_line_height_is_190_and_each_paragraph_has_its_own_direction(qtbot):
    e = NoteEditor(); qtbot.addWidget(e)
    e.setPlainText("سلام\nlpic one : english\nبازم فارسی\n- [x] خرید\n- [ ] english task")
    got = [(b.blockFormat().layoutDirection(), b.blockFormat().lineHeight()) for b in _blocks(e)]
    R, L = Qt.LayoutDirection.RightToLeft, Qt.LayoutDirection.LeftToRight
    assert [d for d, _ in got] == [R, L, R, R, L]
    assert all(h == 190 for _, h in got)
    assert all(b.blockFormat().lineHeightType() == QTextBlockFormat.LineHeightTypes.ProportionalHeight.value for b in _blocks(e))


def test_typing_reformats_and_does_not_loop(qtbot):
    e = NoteEditor(); qtbot.addWidget(e); e.show()
    n = []; e.textChanged.connect(lambda: n.append(1))
    e.setPlainText("abc")
    e.textCursor().insertText(" def")
    qtbot.wait(150)
    assert len(n) < 8
    assert next(iter(_blocks(e))).blockFormat().layoutDirection() == Qt.LayoutDirection.LeftToRight
    e.selectAll(); e.insertPlainText("حالا فارسی")
    qtbot.waitUntil(lambda: next(iter(_blocks(e))).blockFormat().layoutDirection() == Qt.LayoutDirection.RightToLeft, timeout=2000)


def test_pasted_rich_text_stays_plain(qtbot):
    from PyQt6.QtCore import QMimeData
    e = NoteEditor(); qtbot.addWidget(e)
    m = QMimeData(); m.setHtml("<b style='color:red'>bold</b>"); m.setText("bold")
    e.insertFromMimeData(m)
    assert e.toPlainText() == "bold" and "<b" not in e.toPlainText()
