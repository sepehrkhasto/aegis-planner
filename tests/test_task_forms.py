# SPDX-License-Identifier: GPL-3.0-or-later
"""low-data cover on the trend chart, the what's-new card, the «trust» demonstration in Settings."""
from PyQt6.QtWidgets import QApplication

from aegis_desktop.ui import trust, whatsnew
from tests.test_gui import setup_vault, win  # noqa: F401  (fixture)


def test_trust_demo_never_shows_the_text_and_changes_every_time(qtbot):
    d = trust.TrustDemo()
    qtbot.addWidget(d)
    d.resize(700, 300)
    d.show()
    d.edit.setText("رمز من 12345")
    shown = d.out.text()
    assert "12345" not in shown and "رمز" not in shown
    n1 = d.last[0]
    d.edit.setText("رمز من 12345 ")
    assert d.last[0] != n1                                                # a fresh nonce every time
    nonce, ct, tag = trust.seal(d._key, "x")
    assert len(nonce) == 12 and len(tag) == 16 and len(ct) == 1
    d.edit.setText("")
    assert "nonce" not in d.out.text()


def test_trust_demo_stacks_when_narrow_and_leaves_the_vault_alone(qtbot, tmp_path):
    from aegis_desktop.core.store import VaultStore
    st = VaultStore(tmp_path)
    d = trust.TrustDemo(st)
    qtbot.addWidget(d)
    d.resize(400, 400)
    d.show()
    assert d.row.direction().name == "TopToBottom" and not d.arrow.isVisible()
    d.resize(800, 300)
    assert d.row.direction().name == "LeftToRight" and d.arrow.isVisible()
    assert not st.path.exists()                                          # the demo wrote nothing


def test_settings_has_the_trust_section(win):
    setup_vault(win)
    win.show_page("settings")
    st = win.pages["settings"]
    keys = [k for k, _t, _i in st.nav.items]
    assert keys[:2] == ["security", "trust"]
    st._goto(keys.index("trust"))
    QApplication.processEvents()
    assert st.trust_demo.isVisibleTo(st) and not st.grab().isNull()


def test_whatsnew_has_a_hero_and_kind_cards(win):
    setup_vault(win)
    d = whatsnew.WhatsNew(win)
    d.show()
    QApplication.processEvents()
    assert d.hero.height() == d.hero.H and d.rows
    assert [c[0] for c in d.hero.counts] == [k for k, _n in whatsnew.KINDS if any(e.kind == k for e in d.entries)]
    assert not d.grab().isNull()
    d.close()


def test_trend_chart_is_covered_when_there_is_too_little_data(win):
    setup_vault(win)
    win.show_page("reports")
    rp = win.pages["reports"]
    rp.refresh()
    rp.area_note.show_for(1, 2)
    assert rp.area_note.isVisibleTo(rp) and "۱" in rp.area_note.text()
    rp.area_note.show_for(5, 20)
    assert not rp.area_note.isVisibleTo(rp)


def test_whatsnew_after_a_long_jump_shows_every_version_in_between(win):
    setup_vault(win)
    win.prefs["seen_version"] = "2.11.10"
    d = whatsnew.WhatsNew(win)
    titles = [e.title for e in d.entries]
    for v in ("3.2.0", "3.1.0", "3.0.0"):
        assert all(e.title in titles for e in whatsnew.entries_for(v))
    assert titles.index(whatsnew.entries_for("3.2.0")[0].title) < titles.index(whatsnew.entries_for("3.0.0")[0].title)
    from aegis_desktop.core.jalali import fa
    assert d.oldest == "3.0.0" and fa("3.0.0") in d.sub.text()
    assert not any(e.title in titles for e in whatsnew.entries_for("2.11.10"))
    assert len(d.rows) == len(d.entries)
    d.close()
    win.prefs["seen_version"] = whatsnew.__version__
    same = whatsnew.WhatsNew(win)
    assert same.oldest is None and same.entries == whatsnew.entries_for(whatsnew.__version__)
    same.close()


def test_kanban_wip_menu_opens_with_unchecked_items(win, monkeypatch):
    """Found by tools/chaos_gui.py: the lane menu had items with no icon (""), and building it raised KeyError."""
    from PyQt6.QtWidgets import QMenu
    setup_vault(win)
    win.show_page("kanban")
    opened = []
    monkeypatch.setattr(QMenu, "exec", lambda self, *a, **k: opened.append([x.text() for x in self.actions()]))
    kp = win.pages["kanban"]
    k = next(c for c in kp.heads if c != "done")
    kp._wip_menu(k)
    assert opened and len(opened[0]) == len(kp.WIP_CHOICES)
