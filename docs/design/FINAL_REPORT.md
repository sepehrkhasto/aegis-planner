# Aegis Planner 3.2.0 — final report of the redesign

Written against the Master Directive (section 16). Test numbers below are from real runs; nothing is estimated.

## Files created (code)

`aegis_desktop/ui/`: `semantic.py` (nine OKLCH hues), `grid_glow.py` (interactive grid), `today_kit.py` (GlowPanel, HabitChip,
DayTimeline, GoalDots), `goals_road.py` (roadmap), `notes_side.py` (notes panes).
`tools/`: `design_shots.py`, `brand_options.py`, `memcheck.py`. Also `memcheck_windows.bat`.
Tests: `test_today_luxury`, `test_goals_roadmap`, `test_board_bin_motion_polish`, `test_glass_editors_feedback`,
`test_brand_forms`, `test_notes_panes`, `test_semantic_colors`, `test_tools_portable`, `test_opening_phase07`.
Docs: `docs/design/` (DESIGN_SYSTEM, REDESIGN_PROGRESS, REFERENCE_RESEARCH, FEATURE_REFERENCE_MATRIX, PROJECT_AUDIT,
DESIGN_AUDIT, FINAL_REPORT, shots/), project skill `.claude/skills/aegis-premium-design/SKILL.md`.

## Files modified

About 60 modules under `aegis_desktop/ui/` (every page, dialog and shared widget; the full list is `git status`), the brand
assets (icon.png/.ico, logo, installer bitmaps), installer/version resources, README/CHANGELOG, `docs/DESIGN.md`, and 19 tests
updated for intentional changes (16 → 6 themes, shorter film, new brand).
Two business-logic files were touched, minimally: `core/logic.py` (note tags: `parse_tags`, `note_tags`, tags in the markdown
export) and `core/store.py` (the schema type map now lists `tags` for notes). No change to encryption, key derivation, vault
format version, backups or Jalali code.

## Pages redesigned (all of them)

Sign-in / welcome / unlock · Today · Tasks (+ full-page editor) · Calendar (month, week, day, agenda, year, mini) · Kanban ·
Notes (three panes, tags) · Habits · Goals (list + roadmap) · Focus (page + full-screen room) · Reports · Trash · Settings
(all sections) · every dialog (task, goal, habit, security, confirm, backup, import) · command palette, quick add, toasts,
tooltips, tour, what's new · opening film, vault doors, day seal, certificate.

## Components created or rebuilt

Design tokens (`tokens.py`, theme roles incl. `focus`, `field`, `field_hi`), six themes with migration, floating glass
`SideDock`/`SideFrame`, `GridGlow`/`GridSurface`, `GlowPanel`, `HabitChip`, `DayTimeline`, `RoadmapView`, kanban lanes/cards
with drop states, `TrashDelegate` ledger, `AuthLockup`, form language (inputs, combo, spin, date, time, checks, buttons,
tooltips), `Overture` (background only, 1.6 s), vault `_Doors`, toasts, empty states with grid, floating save bar, bulk bar.

## Functional behaviour preserved

AES-256-GCM vault, key derivation, backup/restore, recovery key, auto-lock, trash/undo, import/export, Jalali dates and
Saturday-first weeks, recurrence, reminders, shortcuts, command palette, Quick Add, RTL. All covered by the existing suite,
which passes unchanged except where a test asserted the old look.

## Tests executed (actual results)

- Full suite, last complete run before the final edits: 1058 passed, 2 skipped (Phase 07).
- Full suite for 3.2.0: see the line at the bottom of this file.
- `tools/memcheck.py` (3.2.0): PASS, +15 MB over 300 page switches, widget count 1150 → 1150.
- `tools/bench.py` (3.2.0): 20 000 tasks open in 322 ms with Argon2id; search typing max 20 ms per key; 400 page switches + 4 theme
  switches: no growth.
- `tools/chaos_gui.py` (3.2.0): 6 seeds x 2000 random actions (clicks, drags, typing, theme changes, lock/unlock, resizes): 0 errors,
  0 Qt warnings, after fixing the one crash its first round found (Kanban lane menu).
- Static analysis (ruff F/E9/B/PLE) and `pip-audit` on both requirement files: no defects, no known vulnerabilities.
- PyInstaller build (Linux): all modules and the Argon2id binding bundled; the frozen 3.2.0 binary starts.
- Screens rendered with `tools/design_shots.py`: 12 pages x 6 themes at 1280x800 (before Sage Forest was retired); Noir and
  Porcelain at 1100x700 and 1920x1080.

## Version 3.2.0 in one paragraph

Argon2id (RFC 9106: 64 MiB, t=3, p=4) for every new key envelope; older PBKDF2 vaults open and are re-wrapped on first unlock,
with one pinned PBKDF2 backup kept for older versions. Five themes (Sage Forest retired; a saved choice opens as Noir). Theme
switch reveal (a circle edged with lit grid cells). «What's new» spans every version since the one last seen. New GitHub page
generated from the brand (`tools/readme_art.py`), release notes per version, a «Versions» table linking 2.11.10.

## Remaining limitations

- Glass is simulated with layered surfaces; there is no real background blur.
- Everything was rendered and tested headless (offscreen Qt). 125/150 % Windows scaling, real GPU timing, the sound of the
  opening and the installer were not exercised here; `qa_windows.bat` and `memcheck_windows.bat` exist for that.
- Goal milestones on the roadmap are undated steps. A note with a ticked Persian checklist line takes one text direction.
- At 1920 px wide the reading-column pages keep their max width, so they leave open space by design.
- The installer is still unsigned (SmartScreen warning).

**Full suite for 3.2.0: 1125 passed, 2 skipped (7 min 4 s), run after the last code change.**
