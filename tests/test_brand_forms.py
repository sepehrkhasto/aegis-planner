# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 05.5 (brand: apex mark, Inter wordmark, ring seal) and 06.6 (one form language for every field)."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QImage, QPainter

from test_gui import win, setup_vault, PW  # noqa: F401
from aegis_desktop.ui import brand, theme


def _paint(fn, w=200, h=200, bg="#000000"):
    img = QImage(w, h, QImage.Format.Format_ARGB32)
    img.fill(QColor(bg))
    p = QPainter(img)
    fn(p)
    p.end()
    return img


def test_apex_mark_has_a_peak_a_still_point_and_no_crossbar(qapp):
    img = _paint(lambda p: brand.paint_apex(p, QPointF(100, 100), 120, QColor("#ffffff")))
    assert img.pixelColor(100, int(100 - 120 * 0.33)).lightness() > 200       # the peak
    assert img.pixelColor(100, int(100 + 120 * 0.12)).lightness() > 200       # the still point
    assert img.pixelColor(100, int(100 + 120 * 0.26)).lightness() < 40        # no bar under it - an open A


def test_app_mark_follows_the_theme_tile(qapp):
    for key, dark in (("noir", True), ("aegis-light", False)):
        pal = theme.THEMES[key]["pal"]
        img = brand.render_mark(128, pal).toImage()
        tile = img.pixelColor(64, 10)
        assert (tile.lightness() < 60) == dark


def test_seal_is_a_ring_not_gilt(qapp):
    pal = theme.THEMES["noir"]["pal"]
    img = _paint(lambda p: brand.paint_seal(p, QPointF(100, 100), 80, pal), bg=pal["bg"])
    ring = img.pixelColor(100, 100 - 79)
    acc = QColor(pal["accent"])
    assert abs(ring.red() - acc.red()) < 60 and ring.lightness() > 120


def test_brand_face_is_inter_and_the_sidebar_wordmark_reads_aegis(win):
    setup_vault(win)
    assert brand.load_display_font() == "Inter"
    assert win._brand_lb.text() in ("AEGIS", "") or win._brand_lb._full == "AEGIS"


def test_every_theme_has_the_form_surface_tokens():
    for k in theme.THEME_ORDER:
        pal = theme.THEMES[k]["pal"]
        assert pal.get("field") and pal.get("field_hi") and pal["field"] != pal["panel"]
    src = open(theme.__file__, encoding="utf-8").read()
    assert "background: {c['field']}; border: 1px solid transparent; border-radius: {r + 2}px; padding: 8px 10px;" in src


def test_custom_fields_paint_the_form_surface(win, qtbot):
    setup_vault(win)
    from aegis_desktop.ui.datepick import DateButton
    from aegis_desktop.ui.fx_widgets import Combo
    win.show()
    pal = theme.PALETTES[win.theme]
    for w in (DateButton(), Combo()):
        w.setParent(win.shell)
        w.resize(180, 38)
        w.show()
        img = w.grab().toImage()
        c = img.pixelColor(img.width() // 2, img.height() - 6)
        f = QColor(pal["field"])
        hi = QColor(pal["field_hi"])
        assert min(f.red(), hi.red()) - 3 <= c.red() <= max(f.red(), hi.red()) + 3          # the field well (rest or hover step)
        w.deleteLater()


def test_editor_lists_are_field_wells(win):
    setup_vault(win)
    win.new_task(None)
    d = win._editor
    assert d.subs.objectName() == "FieldList"
    d._discard = True
    d.reject()


def test_empty_art_no_longer_draws_the_old_shield(qapp):
    pal = theme.THEMES["noir"]["pal"]
    img = _paint(lambda p: brand.paint_empty_art(p, 100, 100, pal, "trash", 120), bg=pal["bg"])
    corner = img.pixelColor(int(100 - 120 * .4 + 4), int(100 - 120 * .42 + 20))     # inside the rounded tile, near its edge
    assert corner != QColor(pal["bg"])
