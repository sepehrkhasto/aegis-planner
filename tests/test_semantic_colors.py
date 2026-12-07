# SPDX-License-Identifier: GPL-3.0-or-later
"""Semantic colour (ui/semantic.py): equal lightness, readable on every theme, stable per item, vault format unchanged."""
from __future__ import annotations

from PyQt6.QtGui import QColor

from aegis_desktop.ui import semantic
from aegis_desktop.ui.themes_data import THEMES


def _lin(v: float) -> float:
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def _lum(c: QColor) -> float:
    return 0.2126 * _lin(c.redF()) + 0.7152 * _lin(c.greenF()) + 0.0722 * _lin(c.blueF())


def _ratio(a: QColor, b: QColor) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _pal(t: dict) -> dict:
    return t["pal"] if "pal" in t else t


def test_every_hue_is_readable_on_every_theme():
    for name, t in THEMES.items():
        pal = _pal(t)
        for n in range(1, semantic.SLOTS + 1):
            c = semantic.slot_color(n, pal)
            assert _ratio(c, QColor(pal["bg"])) >= 3.0, (name, n)
            assert _ratio(c, QColor(pal["panel"])) >= 3.0, (name, n)


def test_hues_share_one_lightness_and_are_distinct():
    pal = _pal(THEMES["noir"])
    cols = [semantic.slot_color(n, pal) for n in range(1, semantic.SLOTS + 1)]
    lums = [_lum(c) for c in cols]
    assert max(lums) / min(lums) < 2.2                      # no hue jumps out as brighter than its neighbours
    assert len({c.name() for c in cols}) == semantic.SLOTS


def test_slot_keys_are_forgiving():
    assert [semantic.slot_of(k) for k in (None, "", "c0", "x", "c", "c10", "c-1", "c1", "c9")] == [0, 0, 0, 0, 0, 0, 0, 1, 9]
    assert semantic.swatch_hex("c0") is None and semantic.swatch_hex("c3")


def test_item_colour_is_stable_and_stored_slot_wins():
    pal = _pal(THEMES["noir"])
    assert semantic.color_for("h_abc", pal).name() == semantic.color_for("h_abc", pal).name()
    assert semantic.color_for("h_abc", pal, "c4").name() == semantic.slot_color(4, pal).name()


def test_new_items_take_the_least_used_slot():
    items: list[dict] = []
    seen = []
    for _ in range(semantic.SLOTS * 2):
        k = semantic.next_slot(items)
        seen.append(k)
        items.append({"color": k})
    assert len(set(seen[:semantic.SLOTS])) == semantic.SLOTS          # nine in a row, nine different colours
    assert seen[semantic.SLOTS:] == seen[:semantic.SLOTS]             # then the cycle repeats
    assert semantic.next_slot([{"color": "c1"}, {"color": "junk"}, "not a dict"]) == "c2"
