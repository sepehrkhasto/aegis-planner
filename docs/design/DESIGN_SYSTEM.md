# Phase 02 — Visual identity and design system

The rules every screen follows. Source of truth in code: `ui/tokens.py` (sizes, durations), `ui/themes_data.py`
(colour roles per theme), `ui/theme.py` (stylesheet). A value that is not a token is a bug.

## 1. Brief, in one line

Aegis is a private, offline planner for one person, in Persian. It should feel like a quiet, well-made instrument you
open many times a day — trustworthy like a vault, light enough to live in.

## 2. Directions explored

| | A · Quiet Vault (chosen) | B · Daftar (ledger) | C · Firuzeh (tonal) |
|---|---|---|---|
| Idea | Evolve Noir: an even surface ladder, content on the page, colour only for meaning | A Persian ledger: warm paper, ruled rows, ink-blue lapis accent | Material-You-like tonal containers, saturated turquoise, big rounded pills |
| Surfaces | 4 even steps, hairlines, no grain | Paper + ruled hairlines | Tinted containers per object |
| Type | Vazirmatn; the Persian date set large as the page's one typographic moment | Vazirmatn + a display serif for numerals | Vazirmatn heavy weights |
| Fit with brand | Keeps the monogram, Noir/Porcelain/Ivory and the accent rule | Light-first; weakens the dark vault identity | Breaks the «accent is scarce» rule; consumer-playful |
| Risk | Near-black with one accent is a common look → identity must come from typography and structure, not colour | Warm cream + serif is the most common generated look today | Busy at desktop density; colour fatigue |

**Why A.** The audit found that Aegis' problems are excess and inconsistency, not a wrong identity. A keeps
everything people already recognise and spends the redesign on structure. From B it borrows the ledger rhythm (rows
separated by hairlines, sections with counts) and the date as a typographic moment. From C it borrows tonal hues for
categories and habits — at equal, low chroma so they never compete with the accent.

**Plan reviewed against the generic default.** First draft: «near-black, one platinum accent, cards». That is the
default dark-dashboard look, so two parts were revised: (1) cards are no longer the unit of layout — sections and
rows are; (2) the one memorable element is the Persian date set large at the top of Today, not a colour or effect.

## 3. Colour

### Roles (every theme defines all of them)

| Role | Use | Never |
|---|---|---|
| `bg` | window background | text |
| `panel` | the sheet that holds content (lists, cards) | page background |
| `panel2` | raised controls, tracks, selected chips | large areas |
| `hover` *(new)* | row hover, pressed ghost buttons — one step above `panel` | resting state |
| `soft` | selected / open item | hover |
| `line` | hairlines between rows, card borders | emphasis |
| `edge` | control borders that must be seen (inputs at rest) | decoration |
| `text` | primary text | — |
| `muted` | secondary text, captions (≥ 4.5:1) | primary content |
| `faint` *(new)* | tertiary marks: separators «·», empty-state glyphs, disabled-looking hints (≥ 3:1) | anything someone must read |
| `accent` / `ink` | the primary action, focus, the open page — at most one accent object per view | statistics, decoration |
| `acc_text` | accent used as text | body text |
| `danger` / `warn` / `ok` | overdue, at-risk, done | brand colour, decoration |
| `focus` *(06.4)* | keyboard focus: input/button borders and the focus halo | decoration |

**Themes:** five — dark: Noir (default), Midnight · light: Porcelain, Ivory, Navy Snow (Sage Forest retired in 3.2, saved choice -> Noir). The ten
retired keys move to the closest survivor (`themes_data.RETIRED`, applied when prefs load, in `set_pref` and in auto theme).
**Goal hues** never use the rose slot (it reads as «late»): `semantic.goal_color` shows it as violet, new goals skip it.

### Noir surface ladder (signature theme)

Before: `#060607 → #0c0c0e → #131316` (three ~2 % steps). After, even steps that read without grain:

| `bg` | `panel` | `hover` | `panel2` | `line` | `edge` |
|---|---|---|---|---|---|
| `#0a0a0c` | `#101013` | `#16161a` | `#18181c` | `#24252a` | `#30313a` |

`hover` and `faint` are derived for every theme (`themes_data._complete`), so the 13 generated themes get them too.

### Semantic hues (Phase 04)
Categories (work, study, personal, other) and habits use four hues at one lightness and low chroma per mode, so no
category is louder than another and none is louder than the accent. Priority becomes a small glyph, not a red bar.

## 4. Typography

Vazirmatn for Persian, Inter for Latin runs, both with real static weights (`tokens.WEIGHT`). Cormorant Garamond
only for the wordmark and rituals. Scale (`tokens.TYPE`):

| Token | pt | Weight | Use |
|---|---|---|---|
| `display` *(new)* | 30 | 600 | Today's date — the one typographic moment |
| `h1` | 20 | 600 | page title |
| `h2` | 12.75 | 600 | section / card title |
| `body` | 10.5 | 400 | text, controls |
| `small` | 10 | 400 | secondary lines |
| `caption` | 8.5 | 500 | section counts, captions |
| `stat` | 20 | 600 | figures |

Persian digits everywhere; tabular figures (`tnum`) for anything that changes or aligns.

## 5. Space, radius, elevation

- Spacing: 4-pt ladder (`tokens.SPACE`). Page margins `tokens.PAGE`.
- **Reading column** *(new)*: list-first pages (Today now; Tasks next) centre their content in a column of at most
  `tokens.READ_MAX` = 920 px; data pages (Calendar, Kanban, Reports) use the full width.
- Radius by object size, not by component: controls 8 · cards and sheets 12 · popovers 12 · pills full. Scaled by the
  user's roundness preference through `theme.rr`.
- Elevation: dark themes get *one* lit hairline at the top edge of a card. Grain, floor shadow and the gilt cut edge
  are reserved for ritual objects (certificate, week seal, welcome card) — they mark rare moments, so they must stay
  rare.

## 6. Layout rules

1. A page opens with its title and what matters *now*, not with a row of four statistic tiles.
2. Sections and hairline-separated rows before boxes. A card is used when the content is one object (a habit, a goal,
   the «now» band) — not to frame a list.
3. One accent object per view (enforced by `test_the_accent_is_scarce_on_every_page`).
4. Static surfaces do not react to the pointer. Hover belongs to things you can click.

## 7. Motion (Phase 05 — done)

| Token (`ui/tokens.py`) | ms | Use |
|---|---|---|
| `MS_MICRO` | 140 | hover, press, toggles, a lane lighting up as a drop target |
| `MS_PANEL` | 220 | panels, popovers, list moves, page content |
| `MS_LARGE` | 300 | larger transitions, number roll-ups (was 900) |
| `MS_SEAL` | 1000 | the day seal (was 2600) |

- **One easing family:** OutCubic to enter / settle, InOutCubic to move between two states, Linear only for continuous loops.
  OutBack (overshoot), InOutQuad and InOutSine are gone from `ui/` — a test pins it. The switch no longer springs past its end.
- Every literal duration under 600 ms was snapped to a tier (`snap_ms`); rituals (vault doors, overture) keep their own time
  and are rebuilt in Phase 07.
- **Reduce motion:** the shared helper `_Anim.to()` lands at once; the custom animations already checked `MOTION[0]`;
  the interactive grid stays, its lighting is off.
- Removed: the page-title letter shuffle (decoration, not a state change). The brand wordmark keeps its moment.

### Interactive grid (Phases 05–06, owner request)

A faint square grid that dissolves toward its edges; the cells under the pointer light up in the nine semantic hues
(slightly more saturated than the item colours) and fade in 0.75 s. `ui/grid_glow.py`: one app-wide event filter, one
clock that runs only while a cell is lit, one cached pixmap for the lines. **Only on open surfaces:** the sign-in room,
every empty state (lists, tables, overlays, the goals/habits empty page, an empty kanban lane), the Today hero (from its lit
corner) and the focus room. Never behind dense content, never on cards that hold text.

## 7b. The opening (Phase 07)

Phase 08 simplified it to the brand background alone, about 1.6 s: the grid and two rings of the nine semantic hues running
through it, then it melts into the sign-in room (same grid; the mark and wordmark live there). No film, no mark drawing. Colour is allowed to be loud
only here and in the grid under the pointer; everything held afterwards is neutral. Vault doors: 0.65 - 0.7 s, a single
nine-hue seam. Tour: one halo; progress in the nine hues. Focus room: live grid, quiet apex. No letterbox, grain, camera
motion or 3D anywhere. Reduce motion: final frame only.

## 8. Iconography

The existing 24 px stroke set (`ui/icons.py`), one stroke weight, `muted` at rest, `text` on hover, `acc_text` only
for the open page. No emoji as icons, no filled/outlined mix.

## 9. States

Every interactive element has rest, hover (`hover`), pressed (`panel2`), focus (accent ring), selected (`soft`),
disabled (`muted` text). Empty states: one glyph in `faint`, one line, one action.

## 10. Implementation map (this phase)

| Change | File |
|---|---|
| Noir ladder, `hover` / `faint` roles for all themes | `ui/themes_data.py` |
| `display` type size, `READ_MAX` | `ui/tokens.py` |
| Everyday cards: lit hairline only; ritual cards keep grain + depth; static cards no longer react to hover | `ui/brand.py`, `ui/widgets.py`, `ui/nav.py` |
| Today redesign (Phase 03) | `ui/pages.py`, `ui/today_band.py`, `ui/premium.py` (`DayStat`) |
