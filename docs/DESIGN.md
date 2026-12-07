# Design notes

Version 3.2.0. The visual language lives in `aegis_desktop/ui/`. The full specification is
[`docs/design/DESIGN_SYSTEM.md`](design/DESIGN_SYSTEM.md); the history of the redesign is
[`docs/design/REDESIGN_PROGRESS.md`](design/REDESIGN_PROGRESS.md). This page is the short version.

## Brand guide

- **Mark**: the apex — two strokes meeting at a peak and one still point — on a quiet rounded tile (dark on dark themes,
  light on day themes). `brand.apex_path`, `brand.paint_mark`. App icon, tray, installer art come from it
  (`tools/make_brand_assets.py`).
- **Wordmark**: «AEGIS» in Inter Medium with open tracking (Inter is bundled, OFL). No gilt, no metal, no serif.
- **Colour**: one accent per theme; nine semantic OKLCH hues (equal lightness) for categories, goals and the opening.
  Colour is loud only in the opening film and the grid under the pointer.

## Rules

1. Surface ladder: bg → panel → hover → panel2 (+ `field`, `focus`). Colours come from theme roles, never from widgets.
2. Spacing in 4/8 px steps; radii 10 (controls) / 16–20 (cards) / 24 (floating).
3. Motion: `MS_MICRO` 140, `MS_PANEL` 220, `MS_LARGE` 300 ms, one easing family; instant under Reduce motion.
4. Scarcity: glow and the live grid only on open surfaces (sign-in, Today, focus room, empty states).
5. Glass is faked on purpose (layered opaque surfaces, no real blur): cheap and the same on every machine.
6. RTL first: physical margins decide the outside edge, painted text uses `AL_R`.

## Tools

- `tools/design_shots.py` — every page in the chosen themes and sizes from a throw-away vault.
- `tools/memcheck.py`, `tools/bench.py` — memory and speed.
- `tools/windows_qa.py` — renders every page at 100/125/150/200 % scaling on real Windows (`qa_windows.bat`).

## GitHub artwork

The README artwork in `docs/brand/` is generated from this brand by `python tools/readme_art.py` (hero, feature cards, security flow, headers, showcase, social preview). Regenerate it after a brand change; never edit the SVGs by hand.
