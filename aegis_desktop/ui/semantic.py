# SPDX-License-Identifier: GPL-3.0-or-later
"""Semantic colour: the few hues an item may wear (a task tag, a habit, a goal).

Design rules (docs/design/DESIGN_SYSTEM.md, "colour carries meaning"):

* nine hues, generated in OKLCH so they share one perceived lightness and one low chroma: no hue shouts over another and
  none turns into a neon sticker (the old swatches ranged from #facc15 to #6a7c9f);
* lightness follows the ground: a touch lighter on dark themes, a touch deeper on light ones, so every hue clears 3:1
  against the page in all themes (pinned by tests);
* the key stored in the vault stays ``"c0".."c9"`` (``c0`` = no colour), so the file format does not change;
* a habit or goal gets a colour when it is *created* (the least used one) and keeps it, instead of a hash of its random
  id, which painted the same habit differently in every vault.
"""
from __future__ import annotations

import math
import zlib

from PyQt6.QtGui import QColor

# hue angles (degrees, OKLCH): rose, orange, amber, lime, emerald, teal, sky, indigo, violet
HUES: tuple[float, ...] = (15.0, 55.0, 85.0, 127.0, 160.0, 197.0, 237.0, 268.0, 305.0)
SLOTS = len(HUES)                                   # slots c1..c9 (c0 means "none")

GROUND = {"dark": True}                             # set by the main window whenever the theme changes (see set_ground)

_DARK = (0.755, 0.100)                              # (lightness, chroma) on a dark ground
_LIGHT = (0.585, 0.125)                             # ... and on a light one


def _oklch(lightness: float, chroma: float, hue_deg: float) -> QColor:
    """OKLCH -> sRGB (Björn Ottosson's matrices), clipped to gamut."""
    h = math.radians(hue_deg)
    a, b = chroma * math.cos(h), chroma * math.sin(h)
    l_ = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    rgb = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)

    def enc(c: float) -> float:
        c = max(0.0, min(1.0, c))
        return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055

    return QColor.fromRgbF(*(enc(c) for c in rgb))


def _is_dark(pal: dict) -> bool:
    return QColor(pal["bg"]).lightness() < 128


def slot_color(slot: int, pal: dict) -> QColor:
    """The colour of slot 1..9 on the given theme (slot 0 -> the quiet muted tone)."""
    if not 1 <= slot <= SLOTS:
        return QColor(pal["muted"])
    lightness, chroma = _DARK if _is_dark(pal) else _LIGHT
    return _oklch(lightness, chroma, HUES[slot - 1])


def slot_of(key: str | None) -> int:
    """``"c3"`` -> 3; anything else (None, "", "c0", junk, out of range) -> 0."""
    try:
        n = int((key or "")[1:]) if (key or "")[:1] == "c" else 0
    except ValueError:
        return 0
    return n if 1 <= n <= SLOTS else 0


def set_ground(pal: dict) -> None:
    """Remember whether the active theme is dark, for callers that paint without a palette in hand."""
    GROUND["dark"] = _is_dark(pal)


def swatch_hex(key: str | None, dark: bool | None = None) -> str | None:
    """Hex for ``key`` on the active (or given) ground; ``None`` for "no colour"."""
    n = slot_of(key)
    if not n:
        return None
    lightness, chroma = _DARK if (GROUND["dark"] if dark is None else dark) else _LIGHT
    return _oklch(lightness, chroma, HUES[n - 1]).name()


def color_for(key: str, pal: dict, explicit: str | None = None) -> QColor:
    """Colour of an item: its stored slot if it has one, else a stable pick derived from ``key``."""
    n = slot_of(explicit) or (zlib.crc32((key or "").encode()) % SLOTS + 1)
    return slot_color(n, pal)


ALARM = 1                                           # the rose slot: it reads as «late / danger» next to a goal's state colours
NO_ALARM = {ALARM: 9}                               # a goal that holds the rose slot is shown in violet instead


def goal_color(key: str, pal: dict, explicit: str | None = None) -> QColor:
    """A goal's own hue, never the rose that looks like the overdue colour (Phase 06)."""
    n = slot_of(explicit) or (zlib.crc32((key or "").encode()) % SLOTS + 1)
    return slot_color(NO_ALARM.get(n, n), pal)


def next_slot(items, skip: tuple[int, ...] = ()) -> str:
    """The least-used slot among ``items`` (ties -> the lowest), as a vault key. Called when a habit/goal is created."""
    used = [0] * (SLOTS + 1)
    for it in items or ():
        if isinstance(it, dict):
            used[slot_of(it.get("color"))] += 1
    best = min((n for n in range(1, SLOTS + 1) if n not in skip), key=lambda n: (used[n], n))
    return f"c{best}"
