# Phase 00 — Project audit

Aegis Planner 2.11.10 · audited 2026-12-06 · method: full source read of the UI layer, a run of the real app on the
Qt offscreen platform (`tools/design_shots.py`), screenshots of every page in three themes at 1440×900.

## 1. What the product is

A Persian-first, offline, encrypted personal planner for the desktop. One person, one vault file, no account, no
network. Tasks, a Jalali calendar (month / week / day / agenda / year), a Kanban board, notes (with sketch and
flowchart blocks), habits, goals with milestones, a Pomodoro focus timer, reports, trash and settings.

## 2. Technology stack and its constraints

| Layer | What it is | What it means for the redesign |
|---|---|---|
| UI toolkit | **PyQt6** (Fusion style + one application QSS + `QPainter` custom widgets) | No HTML/CSS runtime. shadcn/ui, Tailwind and GSAP are *design references only*; their ideas become tokens and painted widgets. |
| Styling | `ui/theme.py` builds one QSS string from a palette dict; `ui/tokens.py` holds type, spacing, radius, durations | A token layer already exists. Improvements land here first and spread to every page. |
| Colour | `ui/themes_data.py`: 3 hand-written brand themes + 13 generated ones (`_make` enforces contrast) | Any new colour role must be derived for all 16 themes, not only the brand ones. |
| Custom painting | ~25 modules paint their own widgets (`premium.py`, `charts.py`, `fx_widgets.py`, `brand.py`, `anim.py` …) | Most visual weight lives in Python painting code, not in QSS. Palette keys are read at paint time, so token changes propagate. |
| Fonts | Vazirmatn (5 static cuts) for Persian, Inter for Latin, Cormorant Garamond for the Latin display wordmark | Good foundation. Mixed-script lines already render each run in its own face. |
| RTL | `app.setLayoutDirection(RightToLeft)`; painted text uses `theme.AL_R / AL_L` absolute alignment | Mature. Every redesigned widget must keep the absolute-alignment rule. |
| Data | `core/store.py` (AES-256 vault, backups), `core/logic.py` (domain) | Out of scope. No visual change may touch vault format, crypto or persistence. |
| Packaging | PyInstaller + Inno Setup (Windows) | New assets must be listed in `packaging/aegis.spec` if added. |

Size: ~31 000 lines of Python in `aegis_desktop/ui` (77 modules), ~2 800 in `core`. 35 test files, 688 tests
(pytest + pytest-qt), several of which assert design rules (accent scarcity, contrast per theme, token use, empty
states, reduced motion).

## 3. Screens

| Key | Page | Built in | Main parts |
|---|---|---|---|
| auth | Welcome / unlock | `auth.py`, `cinema.py`, `landing.py`, `overture.py` | 20 s cinematic overture, particle wordmark, glass card |
| today | Today | `pages.TodayPage`, `today_band.py` | quick add, 4 KPI tiles, «now» band, overdue + today lists |
| tasks | Tasks | `pages.TasksPage`, `task_table.py` | search, segmented filter, 4 chip combos, grouped table |
| calendar | Calendar | `calendar_view.py`, `calendar_kit.py` | mini month + day agenda, month/week/day/agenda/year |
| kanban | Kanban | `pages.KanbanPage` | 3 columns of task cards |
| notes | Notes | `notes_page.py`, `notes_board.py`, `note_blocks.py` | sticky-note gallery grouped by folder, full editor |
| habits | Habits | `pages.HabitsPage`, `premium.py` | 4 KPI tiles, 52-week heatmap, habit cards |
| goals | Goals | `pages.GoalsPage`, `premium.py` | 4 KPI tiles, horizon tabs, goal cards with milestones |
| focus | Focus | `pages.FocusPage`, `focusmode.py` | dial, play/skip/reset, 2 KPI tiles, full-screen focus mode |
| reports | Reports | `pages.ReportsPage`, `charts.py`, `report_widgets.py` | 4 KPI tiles, area chart, donut, radar, bars, PDF export |
| trash | Trash | `pages.TrashPage` | deleted items list |
| settings | Settings | `settings_page.py`, `settings_widgets.py`, `help_view.py` | side menu + sections |

## 4. Existing design system (what is already good)

- A real token layer (`tokens.py`): type scale, weights, 4-pt spacing ladder, radii, durations.
- Contrast is *enforced in code* for every generated theme, and tested.
- An "accent is scarce" rule enforced by a test — a rare and valuable discipline.
- Accessible names for every button (`a11y.py`), a High Contrast theme, full keyboard operation, a "Reduce motion"
  switch honoured by every animation.
- Correct RTL handling of painted text; Jalali dates and Persian digits everywhere.

## 5. Decoration and motion inventory

The app has accumulated many independent visual effects, several of them ported from unrelated sources
(Uiverse.io, iOS, shadcn demos):

film grain on dark surfaces · lit top edge + floor shadow on every card (`paint_depth`) · gilt glint band
(`GlintPass`, `HoverLight`) · ambient light that follows the clock (`ambient.py`) · pointer parallax (`parallax.py`) ·
a travelling arc on focused fields (`focusfx.py`) · a light that flies from a ticked row to a tile (`flight.py`) ·
scramble text on the wordmark · breathing halo + padlock (`cinema.py`) · particle wordmark + 20-second overture ·
border glow cards (`landing.py`) · hold-to-delete wave, ringing bell, jelly radio, rubber segment
(`motion_widgets.py`) · nine Uiverse ports (`fx_widgets.py`) · iOS-style toasts with coloured app tiles ·
vault doors + day seal rituals (`moments.py`) · skeleton shimmer.

Each one is individually careful (timings, reduced-motion fallbacks). Together they form an effects collage with no
single motion language. This is the central finding carried into the design audit.

## 6. Constraints carried into every phase

1. PyQt6 only; no new runtime dependency for visuals.
2. Palette keys are the contract between `themes_data.py` and ~25 painting modules: add keys, never rename.
3. Tests that pin design rules (accent scarcity, contrast, reduced motion, token usage) are part of the design system;
   change a rule only with its test and a written reason.
4. Persian first: every screen is judged in RTL with Persian copy and Persian digits.
5. Verification is a screenshot of the running app, in a dark and a light theme, at 1440×900 and a small window.

## 7. Tooling added in this phase

- `tools/design_shots.py` — renders every page in chosen themes and window sizes from a throwaway demo vault.
- Design skills, in `.claude/skills/` (see `docs/design/REDESIGN_PROGRESS.md` for what each contributes and where it
  does not fit a Qt desktop app).
