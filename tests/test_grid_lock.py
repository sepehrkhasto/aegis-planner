# SPDX-License-Identifier: GPL-3.0-or-later
"""random-colour grid, GridBackdrop behind pages, the glass lock, grouped sidebar."""
from tests.test_gui import win  # noqa: F401  (fixture)
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget

from aegis_desktop.ui import grid_glow
from aegis_desktop.ui.cinema import LockGlyph


def test_lit_cells_get_a_random_colour_each_time(qtbot):
    host = grid_glow.GridSurface(cell=20)
    qtbot.addWidget(host)
    host.resize(400, 300)
    host.show()
    g = host.grid
    g._pointer(host.mapToGlobal(host.rect().center()))
    assert g.cells and set(g.tint) >= set(g.cells)
    hues = {round(h) for h, _, _ in g.tint.values()}
    assert len(hues) > 1                                                     # not one colour for the whole stroke
    g._decay(grid_glow.FADE_S * 2)
    assert not g.cells and not g.tint                                         # the colour goes with the light


def test_backdrop_ignores_mouse_and_follows_parent(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    parent.resize(300, 200)
    bd = grid_glow.GridBackdrop(parent)
    parent.show()
    assert bd.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    parent.resize(500, 320)
    assert bd.size() == parent.size()
    assert not bd.grab().isNull()


def test_lock_is_a_glass_tile_that_still_closes(qtbot):
    lk = LockGlyph()
    qtbot.addWidget(lk)
    lk.show()
    assert lk.width() >= 56
    for k in (0.0, 0.5, 1.0):
        lk.level = k
        assert not lk.grab().isNull()


def test_sidebar_is_grouped_and_bin_sits_with_settings(win):
    from tests.test_gui import setup_vault
    setup_vault(win)
    texts = [win._grp_lb.text()] + [g.text() for g in win._grp_extra]
    assert texts == ["روزانه", "دانش و رشد", "مرور"]
    lay = win.side.layout()
    order = [lay.itemAt(i).widget() for i in range(lay.count()) if lay.itemAt(i).widget() is not None]
    assert order.index(win.nav_btns["trash"]) == order.index(win.nav_btns["settings"]) - 1


def test_pages_get_the_brand_grid_behind_them(win):
    from tests.test_gui import setup_vault
    setup_vault(win)
    page = win.pages["reports"]
    assert page.findChild(grid_glow.GridBackdrop) is not None
    assert win.pages["notes"].findChild(grid_glow.GridBackdrop) is None
