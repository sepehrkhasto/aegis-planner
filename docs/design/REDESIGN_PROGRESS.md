# Redesign progress

Running log of the visual redesign. Each phase ends with: what was researched, changed, removed, decided, which
references influenced it, which tests ran, and what remains.

## Design skills

| Skill | Source | Installed as | How it was used | Limits for this project |
|---|---|---|---|---|
| frontend-design | `npx skills add anthropics/skills --skill frontend-design` | `.claude/skills/frontend-design` | Two-pass plan → review against generic defaults (DESIGN_SYSTEM.md §2); «spend boldness in one place» → the large Persian date | Written for web pages; principles apply as-is |
| design-taste-frontend | `npx skills add https://github.com/Leonxlnx/taste-skill --skill design-taste-frontend` | `.claude/skills/design-taste-frontend` | «One system» checklist (one card style, one radius scale, two boxes deep at most); hover only on what is clickable; no violet accent | A website builder (hero, photos, browser gate). Its scripts and gate do not apply to a Qt app and were not run |
| ui-ux-pro-max | Claude Code plugin `nextlevelbuilder/ui-ux-pro-max-skill` | `.claude/skills/ui-ux-pro-max` (copied from the plugin repo — the `/plugin` commands only exist inside the Claude Code CLI) | `--design-system` and `--stack pyside6-qss` searches; contrast, focus and motion-timing rules | The database proposed a generic teal/orange SaaS palette and Plus Jakarta Sans — rejected (Persian-first, brand exists). Its Qt guidance assumes `qfluentwidgets`, which Aegis does not use |
| shadcn | `npx skills add shadcn/ui` | `.claude/skills/shadcn` | Semantic colour roles (`muted-foreground`, `ring` …) mapped onto Aegis palette roles; composition rules (items inside groups, titles on dialogs) | React/Tailwind only; used as a reference, no components installed. The second skill it installs (`migrate-radix-to-base`) was removed as irrelevant |
| premium-design | written for this project | `.claude/skills/premium-design` | Quality bar for every phase | — |

Large skill folders are restored with `npx skills install` from `skills-lock.json` (ui-ux-pro-max is copied by hand,
see above) and are not committed; only `premium-design` is versioned.

---

## Phase 00 — Project understanding ✅
- Deliverable: `PROJECT_AUDIT.md`.
- Ran the app headless and captured every page in Noir, Porcelain and Ivory with `tools/design_shots.py` (new).
- Baseline tests: **969 passed, 2 skipped**.

## Research ✅ (first round)
- Deliverables: `REFERENCE_RESEARCH.md`, `FEATURE_REFERENCE_MATRIX.md`.
- Studied the screenshots of Timety, Grit, Streak and Butterfly from their repositories; Linear, Things 3, Sunsama,
  Structured from official pages. Others are scheduled for the phase that redesigns the matching feature.

## Phase 01 — Visual audit ✅
- Deliverable: `DESIGN_AUDIT.md` (15 findings, prioritised list).
- Main findings: the four-tile KPI row on every page; colour without a system beyond the accent; an effects collage;
  Noir surfaces too close together.

## Phase 02 — Visual identity and design system ✅ (foundation)
- Deliverable: `DESIGN_SYSTEM.md`. Three directions explored (Quiet Vault, Daftar, Firuzeh); Quiet Vault chosen.
- Changed:
  - Noir surface ladder lifted into even steps (`#0a0a0c → #101013 → #16161a → #18181c`).
  - New colour roles `hover` and `faint`, derived for all 16 themes (`themes_data._complete`).
  - New tokens: `TYPE["display"]` (30 pt), `READ_MAX` (920 px reading column).
- Removed:
  - Film grain, floor shadow and gilt cut edge from everyday cards (kept for ritual objects and hero cards with a
    crest). Everyday cards keep one lit hairline.
  - Grain on the sidebar.
  - Pointer light on cards that only hold content (`card(lively=False)` by default; habit and goal cards, which are
    interactive, keep it).

## Phase 03 — Main experience: Today ✅ (first screen)
- References: Streak (one ring for the day), Things 3 (one column, sections), Timety (section headers with counts),
  Sunsama (one task to focus on now).
- Changed:
  - One reading column (max 920 px), centred.
  - Header: weekday + year small, **the date set large** (`Display`), greeting below; beside it a progress ring with
    «left for today» and three quiet figures (overdue, open, done today) separated by hairlines.
  - The day's list sits on the page as sections («عقب‌افتاده» only when something is overdue, then «امروز»), with
    a count, instead of two side-by-side cards. The overdue section is exactly as tall as its rows.
  - Task rows: medium weight titles (not bold), a hairline between rows, `hover` surface on hover; high priority is a
    small danger dot after the title instead of a red bar beside the check.
  - The «now» band keeps its role; its progress bar moved to the header ring (no duplication).
  - Subtitle no longer repeats the count shown in the ring.
- Removed: the four boxed KPI tiles with icon tiles and 14-day sparklines; the half-empty overdue card.
- Kept: every behaviour (quick add, flying tick into «done today», odometer roll, celebration, empty state, the now
  band). `DayStat` keeps the `KpiTile` API so motion and tests still target it.
- Screens: `shots/phase03_today_noir_before.png` → `shots/phase03_today_noir_after.png`; Porcelain pair; 1100×720.

### Tests
- Full suite after Phases 02–03: **969 passed, 2 skipped** (same as the baseline).
- Two tests pinned the old design and were updated, each with its reason in the test:
  `test_gui.py::test_brand_themes_and_theme_dots` (Noir `bg` value → now also asserts the surface ladder only climbs);
  `test_native_frame_charts.py::test_today_tiles_get_sparks_from_vault` → `test_today_figures_are_quiet_and_count_the_vault`
  (Today figures carry no sparklines; the ring carries progress).
- Visual check: every page rendered after the change in Noir, Porcelain and Ivory at 1440×900 and 1100×720; no
  regressions seen on the other pages (calendar day list inherits the calmer rows).

## Phase 03.2 + 04.0 — shell and semantic colour ✅ (2026-12-06)
**Shell (03.2).** The rule under every page heading was a 90 px bright dash that faded into the line; on the neutral
themes it looked like a stray mark. It is now one plain hairline (`line` colour) that fades out toward the far end.
The open item in the sidebar lost its frame and glow: a surface step plus a 2.5 px mark on the start edge. The status
bar lost its panel fill and top border, its text uses the new `faint` role and the lock line is shorter
(«رمزنگاری‌شده · فقط روی این دستگاه»). Open: the title letter-shuffle on page change (`ScrambleLabel`) stays until
Phase 05 decides which effects survive.

**Semantic colour (04.0).** New `ui/semantic.py`: nine hues generated in OKLCH at one lightness and low chroma
(dark ground L .755 / C .10; light ground L .585 / C .125), so no hue shouts and every one clears 3:1 against `bg`
and `panel` in all 16 themes (pinned by `tests/test_semantic_colors.py`). The task colour picker now shows
«none» + these nine (before, the first swatch was red but meant «no colour» — selecting it did nothing). Habits and
goals get the least-used slot when created and keep it; the vault keeps the same `c0..c9` keys, so no migration.
Priority stays a mark (the red dot), not a colour.

**References added.** Joplin (notes: folders + tags, portability, search in body) and Butterfly (canvas tools that float
over the document) — see REFERENCE_RESEARCH.md; they feed Phase 04.7 (Notes) and 04.8 (boards).

## Phase M — memory ✅ (2026-12-06)
**Finding: there is no unbounded leak in the app; the «465 MB → 1.8 GB» was a measurement artefact.**
1. `tools/bench.py` printed `ru_maxrss`, the *peak* ever reached; a short spike raises it for good. It now also prints the
   current memory (`cur_mb`).
2. The harness switched pages with `processEvents()` only. That never delivers `deleteLater()` (no event loop is
   running), so every page-switch picture (`flip._XFade`, one full-window pixmap, ~3 MB at 1280×800, up to ~18 MB at
   150 % scaling) and its child widgets piled up — ~44 pending widgets and ~3 MB per switch, exactly the slope seen.
   With the deferred deletes delivered (what the real event loop does) the widget count stays at 1094–1096 and memory
   is flat. Bisect: motion off → no growth; crossfade stubbed → no growth; deferred deletes flushed → no growth.
3. Real-loop check, `tools/memcheck.py` (1000 tasks + 200 notes, 300 switches, 4 theme changes): 151 → 159 MB, widgets
   +0, PASS.

**Changes.** `flip._XFade` and `flip._Melt` drop their picture the moment the fade ends instead of waiting for the delete
(defence in depth: memory no longer depends on when the delete runs); `tools/bench.py` delivers deferred deletes and
reports current + peak; new `tools/memcheck.py` (Windows / macOS / Linux, real event loop, current working set,
PASS/FAIL) with `memcheck_windows.bat`; two regression tests in `tests/test_qa_gui.py` (memory flat over 150 switches;
the fade releases its picture). **Confirmed on the real Windows machine (real `windows` Qt platform, 300 switches):** warm-up 194 MB → end 197 MB (+3 MB, highest sample 202), widgets 1102 → 1101, PASS. (The first Windows run failed on `import resource`, a Unix-only module in `bench.py`: now guarded, with a test that imports the tool with that module blocked. The Windows memory call also got explicit `argtypes`, since its pseudo-handle overflows ctypes' default int.)

## Phase 4.1 — Tasks ✅ (2026-12-06)
**Before.** A seven-column table where every cell shouted: a pill for every priority (including «normal» and «low»), a
status pill that repeated what the section header and the red date already said, three round buttons at rest, an
accent wash and bar on hover, and rows spread over the whole window (title far right, dates far left at 1440+).
**Now.** Meta recedes, the title leads:
- priority is a mark: only *high* is drawn (red dot + word); normal/low say nothing. Status is drawn only for
  «doing»; «late» is not repeated (section header + red date carry it). The status column hides itself when no visible
  task is «doing». Data in the model is unchanged, so filters, sorting, tests and the kanban are untouched.
- category, due and tags are muted; due is red when overdue, full text colour only for today.
- one hairline between rows; hover = the surface ladder's `hover` step (no accent wash or bar); row buttons appear on
  hover/selection and are flat discs (no shadow, no border at rest); sticky group header sits on the page colour.
- the list is capped at `TABLE_MAX = 1120` and centred, so title and meta stay within one glance on wide windows.
Also fixed: the centring spacers took 1 % of the width each (so Today lost ~20 px at 1300); spacers now stretch 0.
Shots: `shots/phase041_tasks_*`. Reference notes: Linear (density, no pills), Things 3 (calm rows), Todoist (priority as a
flag, not a label). Next in this page family: bulk bar and filter row (kept as is for now — see open issues).

## Phase 4.2 — Habits ✅ (2026-12-06)
**Before.** Four boxed KPI tiles, a 52-week grid that was 90 % empty squares for anyone with a few days of data, and
a ~140 px card per habit holding a ring, three coloured pills, a week strip, a 30-day segmented bar with its own legend,
and two bevelled 3D buttons.
**Now.**
- the four figures are `DayStat` (ring for today, three plain figures), same language as Today; reading column (`READ_MAX`).
  The subtitle now says something new: which habits are still open today.
- one habit = one flat row (`CardFrame(flat=True)`: no surface, a hairline underneath): ring (logs today, arc = weekly goal),
  name, one muted line («۳ روز رگه · ۶/۷ این هفته»), the week strip, a quiet ⋯ and a chevron for the year grid. The 30-day
  bar is gone (the ring is the weekly goal); the only badge left is «رکورد شخصی» when a record is just set.
- the all-habits grid is on the page (no card), appears only after two weeks of history, and then spans the data
  (≥ 12 weeks, ≤ 52) instead of padding a year of empty squares. Per-habit colour comes from the 04.0 semantic set.
- `IconToolButton` is flat everywhere (it was a bevelled 3D tile): a tile under the pointer, deeper while pressed; new
  `ghost` variant paints nothing at rest (row menus). The sidebar's lock / sign-out and the timer buttons follow.
Tests updated for the new rule (habit rows carry no month bar), two added (`test_habits_page_is_calm`, `test_icon_buttons_are_flat`).
`tools/design_shots.py` gained `SHOTS_HISTORY=1` (three months of habit history). Shots: `shots/phase042_*`.
References: Streak (one ring, week strip in the row), Grit (streak in row, scoped heatmap), Timety (quiet stats).

### Phase 4.3 · Calendar (done)
Before/after: `shots/phase043_*` (month, week, day, agenda, year; Noir + Porcelain; 1280 × 800 and 1000 × 680).
- **Grids sit on the page.** Month and week/day grids paint on `bg` (the panel slab, the Friday slab, the workload heat
  wash and the outer rounded frame are gone). Cell lines are hairlines, verticals at half strength. The picked day takes
  one surface-ladder step (`panel`), not a 1.4 px outline; the hovered day takes `hover`.
- **A task is a dot and a title.** `_chip` (month cells, all-day strip) has no wash at rest; a colour wash appears only
  on hover or on the dragged copy. Times show in the month only when a cell is ≥150 px wide, so titles stop being cut
  to three letters. Timed blocks in week/day keep the 3 px colour bar and the tick circle, with a lighter wash (0.20 → 0.13).
- **Side column is a rail**, not a card: a hairline on the edge facing the grid (`_Rail`), mini month, the day's list, one
  quiet secondary button (it was a full Primary slab). The day list uses `DayRowDelegate` — the Today-page row without the
  hover actions, which reserved ~100 px and cut every title to a stub (open issue 2 below, resolved).
- **Agenda** is flat rows: colour dot, a fixed time column, the title; day headers with a hairline. No more boxed cards.
- **Year view**: twelve months on the page, not twelve cards.
- **Print** is an icon button (`IconToolButton`, ghost) with the shortcut in the tooltip; test updated.
- Tests: `test_calendar_is_calm` added; `test_calendar_page_has_the_print_button…` updated. `tools/design_shots.py` gained
  `SHOTS_CAL_VIEWS=1,2,3,4` (week, day, agenda, year shots).
References: Fantastical (list beside the grid, dots), Apple Calendar (titles in month grid).

### Phase 4.4 · Goals (done)
Before/after: `shots/phase044_*` (Noir + Porcelain, 1280 × 800 and 1000 × 680).
- **Page** uses the reading column like Habits; the four boxed KPI tiles became `DayStat` figures (the average is the one ring).
- **GoalCard is a flat row**: compact `GoalRing` (54 px, thin stroke, percentage inside, closing glow kept), title, one muted line
  (horizon · deadline · days left · steps · tasks), steps as plain checks under the title. A badge appears only for done /
  overdue / due within 7 days / has tasks that slipped past their date (it was five chips on every card; the slipped-tasks badge replaces what the removed segmented bar showed as «late»). Ring turns green when done, red when overdue; otherwise the
  goal's own semantic hue.
- Removed from the card: the segmented progress bar + legend. `SegmentedProgress` and `distinct_color` are now unused by the
  app (kept with their tests) — delete or reuse in Phase 06 (candidate: Reports).
- Tests: `test_goal_cards_carry_segmented_bar…` replaced by `test_goal_rows_are_flat_with_a_ring_and_no_bar`; `test_goals_page_is_calm` and `test_goal_row_warns_about_slipped_tasks…` added. Owner asked why the bar went: it was my call; «doing» is no longer shown, «late» is a badge.
References: Linear, Things 3, Streak.

### Phase 4.5 · Reports (done)
Before/after: `shots/phase045_*` (Noir + Porcelain 1280 × 800; a full-height capture of the new page: `phase045_reports_full_noir_after.png`).
- Twelve boxed chart cards became sections on the page: a hairline, the title, one muted line, the chart. Report column
  centred at TABLE_MAX; the four KPI tiles became `DayStat` figures.
- Two charts removed because they repeated another one: the radar of weekdays (the weekday comparison bars show the same
  data, better) and the priority donut (the small-multiples table has the pie, the notes line has the count). `logic`
  functions are untouched.
- Rearranged: trend + categories · weekdays + notes · weekly flow + score · category rings + goal rings + activity calendar · trends.
- Test: `test_reports_page_is_calm`. The week-seal button stays until the Brand phase (05.5) decides the ritual.
References: Sunsama / Routine, Linear Insights, Timety.

### Phase 4.6 · Focus (done)
Before/after: `shots/phase046_*` (Noir + Porcelain 1280 × 800; 1000 × 680 after).
- The card around the timer is gone; the column is transparent so the page's ambient shows through.
- `FocusDial`: twelve hour marks (lit as time passes) replace the 60-tick bezel; the pool of light and the glow under the arc
  are removed; the ring is 6 px smaller so the marks never touch the button row on short windows. Kept: arc, tabular numerals,
  session diamonds, breathing ring, last-ten-seconds beat, finish ring (their tests are unchanged).
- Skip / reset are ghost `IconToolButton`s; the two `KpiTile`s became `DayStat` figures (sessions with a ring toward four).
- Test: `test_focus_page_is_calm`.
References: Structured, Motion.

### Phase 4.7 · Notes — a real notes app (done)
Before/after: `shots/phase047_*` (Noir + Porcelain; 1280 × 800 and 1000 × 680; open note and gallery).
References (patterns only, nothing copied): Super Notes (three panes: scopes | list | editor, footer bar, «…» menu), Apple Notes
(recency groups, gallery view), Joplin (folders + tags, Markdown), Craft / Notion (the page you write on, checkboxes as objects).
- **Layout.** The gallery-then-editor stack is now three panes: a sidebar (all notes, pinned, folders, tags — each with its
  count), a list pane (316 px) and the editor on its own sheet. Below 940 px of page width the sidebar folds into a folder
  button in the list header, and the sidebar's «new note» button is replaced by a «+» in the same header.
- **List.** Compact rows: colour mark for the open note, bold title, one muted line, then date · folder · checklist progress
  · sketch / flowchart marks. Grouped by recency (pinned, today, yesterday, last week, last month, older); sections collapse.
  Hover and the open note use the `hover` / `panel` surfaces; a hairline separates resting rows.
- **Gallery.** The old card view stays as a second view: the list pane grows into the card grid (grouped by folder) and the
  editor steps aside; picking a card goes back to the panes.
- **Editor.** A sheet (lit hairline, the note's colour as a faint tint) with a top bar — breadcrumb «folder › title» and the
  actions (pin, colour, details, export, «…», close) —, the title, a stamp line (edited · words · reading time), folder and tag
  fields, the format bar, the page, and a footer with the save state and the hold-to-delete. «…» adds **duplicate note**,
  **copy as Markdown** and move to trash.
- **Tags (new, optional).** `note["tags"]` — a list of short strings, parsed from `#کار، ایده` style text; the store coerces
  it to a list; search covers it; the sidebar lists tags by use; Markdown export prints them as `#tag`. Old vaults need no
  migration (the field is simply absent).
- **Checklists are objects now.** `- [ ]` / `- [x]` lines draw a real box (accent tick when done), ticked text is muted and
  struck through, and a click on the box toggles it. The stored text is unchanged (still standard Markdown).
- **Kept:** vault format, autosave, blocks (text / sketch / flowchart), colour variants, pin, PDF / PNG / Markdown export,
  every attribute the older tests use (`cur`, `body`, `board`, `list`, `q`, `title_in`, `folder_in`, `pin`, `variant`, `views`).
- Removed: the folder chips row and the group toggle (the sidebar and the recency groups replace them); the «back to all notes»
  pill (closing a note is the × or Esc).
- Known limitation: the `x` of `- [x]` is a left-to-right letter, so with Qt's automatic paragraph direction a ticked Persian
  line starts on the other side of the box than an unticked one (text stays flush right; only the box side differs). QPlainTextEdit
  ignores per-block direction, so the fix needs a custom block layout — scheduled for Phase 06.
- Tests: `tests/test_notes_panes.py` (11): tag parsing and counts, store coercion, three panes and scopes, new note inherits the
  scope, tag editing, opening does not touch `updatedAt`, recency groups and gallery, narrow page, close + duplicate, checkbox click.

### Phase 4.7.1 · Notes — quieter, more premium (done)
Owner references: Folio (soft panes, calm reading page), a Bear-style list (words/tags meta line), Apple Notes (recency headers),
a typography popover. Shots: same `phase047_*_after` files (they show 4.7.1).
- The editor page is a surface, not a card: faint edge, no lit top line; reading column 760 px with wider side padding.
- Title block: a small dated stamp above, a larger title; folder and tags are frameless inline fields (underline only on focus,
  «＋ پوشه», «＋ برچسب» placeholders); the format bar is a soft borderless strip (28 px buttons).
- Top bar icons 30 px; the hold-to-delete footer is gone (delete lives in «…» with a confirmation); the add-block pill row
  appears only once a note has blocks (the format bar already offers them).
- List rows: 80 px, the open note on the `hover` surface with a small colour dot, no frame; first tag (+N) joins the meta line.
- Sidebar: folders are colour dots (stable semantic colour per folder), selection without frame.
- Tests unchanged in intent; full suite re-run.

## Open issues found while working
1. ~~Habit and goal colours are random~~ — fixed in 04.0: new habits/goals store a slot (`c1..c9`, least used first);
   older ones without a slot fall back to a stable `crc32` of their id (so seeded demo data can still differ between
   vaults — only items created from now on are guaranteed consistent).
2. ~~The calendar's day list shares `TaskRowDelegate`~~ — in 4.3 it got `DayRowDelegate` (same rows, no hover actions).
3. The «now» band is still a bordered card in a page that otherwise has no boxes — intended (it is the one object),
   but revisit its padding and button sizes in Phase 06.
4. Tasks: the filter row still has six controls (search, status tabs, three chips, group toggle) and the bulk bar is a bordered card — revisit in Phase 06 together with the other toolbars.
5. Habits: the week strip (280×60) is the heaviest element left in a row — try a 7-dot strip without day letters on narrow windows in Phase 06. (Goal cards: done in 4.4.)

## Owner directive as a project skill (2026-12-06)

The owner's «Master Directive» was turned into `.claude/skills/aegis-premium-design/SKILL.md` (golden rules, visual rules,
component standards, PyQt6 constraints, quality gates, workflow, anti-patterns) and is the standing brief for every remaining
phase. It does not replace the decisions above (Quiet Vault, scarcity rule, 6 themes); the skill records how they fit together.
Added to the workflow: a mandatory self-critique loop (screenshot → three weakest points → fix → re-shoot) after every major step.

## Phase 03.3 · Today, luxury pass (2026-12-06)

**Decision — the scarcity rule.** Quiet Vault stays the rule for every page; Today alone may be richer, with at most
three "light" objects: the hero (soft accent bloom in the start corner, lit top edge), the day timeline (raised panel,
no bloom) and the now band (same raised panel, no bloom). Colour still only means something (overdue red, a task's own
colour on the timeline); the list below stays flat on the page.

What changed (`ui/today_kit.py`, `ui/pages.py`, `ui/today_band.py`):
- **Hero**: `GlowPanel` holds the weekday, the big Jalali date, the greeting + one-sentence day status and the four figures
  (the ring keeps being the single progress ring — a second big ring would repeat it).
- **Habit chips** under the hero: each habit of today is a pill with a tick ring; one click toggles today's check
  (`logic.habit_toggle`). What does not fit folds into «+N»; the row disappears when there are no habits.
- **Day timeline**: timed tasks as blocks on an hour grid, overlaps side by side in lanes, a line for *now*, click a block to
  open the task. It scrolls to the next unfinished block. Shown only when there is at least one timed task and the page is
  ≥ 840 px wide; the column then widens from the reading width to the table width.
- **Now band** moved onto the same panel (no bloom).
- Light themes use a much weaker bloom (accent is near-black there, a stronger one looked dirty).

Gotchas: an alpha `QBrush` over a custom-painted chip rendered far too dark inside the page (mid-grey fill on light) — chip
fills are now opaque blends of `panel` and `accent`; removed layout children must be hidden + re-parented at once or the
old pills stay painted until the next event loop.

Evidence: `shots/phase033_today_{noir,aegis-light}_{1280,1000}_{before,after}.png`; tests `tests/test_today_luxury.py` (8).

## Phase 04.4b · Goals roadmap (2026-12-06)

`ui/goals_road.py` (`RoadmapView`, one painted widget) + a view switch on `GoalsPage` (roadmap is the default, the card list
stays complete behind the switch; with no goals the list's empty state shows instead of a bare axis).
- Axis: Jalali months, earlier at the start edge (right in RTL, as in the calendar); label density adapts to the width
  (names only where they fit, the year only on the first month).
- Bar: goal's creation day → deadline; progress filled from the start; a deadline-less goal fades out instead of ending;
  late = danger colour, finished = ok colour, otherwise the goal's own hue (`accent_for`, same as the cards).
- Milestones carry no dates in the vault, so diamonds are **steps spread evenly along the bar**, filled when done — no schema change.
- «Today» line + pill, hover row, row tooltip (progress, steps, days), click or Up/Down + Enter opens the goal editor.
- Evidence: `shots/phase044b_goals_*` (before = the list view with the same seed; `SHOTS_GOALS=1`, `SHOTS_GOALS_VIEW=list|road`),
  `tests/test_goals_roadmap.py` (7).
- Known limits: a goal whose hue slot is red looks like the danger colour (Phase 06: keep red out of the goal slots); no drag-to-resize
  of bars (dates are edited in the goal editor).

## Phases 04.8 · 04.9 · 05 · 06 in one pass (2026-12-06, owner: «all of it, at once, faster»)

**04.8 Kanban** (`pages.py`: `KanbanCardDelegate`, `KanbanList`, `KanbanLane`, `KanbanPage`)
- Lanes are one quiet surface each (hover tone, hairline) — the old card + framed list (a box in a box) is gone.
- Cards: one style (panel, hairline, edge on hover), title + one meta line; the task colour as a dot, high priority as a small
  danger dot, overdue date in danger. The white stripe on every card is gone.
- Carrying a card: the target lane gets a solid accent hairline and a **landing line** at the row the card will really take
  (lanes are sorted by date, so the line shows the true position, not a fake insertion point).
- «+» in the head of «to do» and «doing»: an inline line edit, Enter adds and stays open, Esc closes.
- «⋮» (or right-click on the head): optional work-in-progress limit 3 / 5 / 8 — a view preference (`prefs.kanban_wip`), not
  vault data; over the limit the count label turns amber and the lane edge warms.
- An empty lane shows the interactive grid and «drop here» while a card is carried.

**04.9 Settings + Trash**
- Settings: the section list sits on the page (no panel/border box); selection = the raised surface + the start-edge bar.
- Trash: reading column, ledger rows (icon, name, «kind · deleted …», days left at the far end — amber in the last 7 days),
  restore / hold-to-delete / empty in the header, double-click restores. Empty bin = empty state on the grid.

**05 Motion** — see DESIGN_SYSTEM §7.

**06 Final polish**
- Themes 16 → 6 with automatic migration (prefs load, `set_pref`, auto day/night theme).
- Tasks: the bulk bar is a floating bar (`#FloatBar`, raised surface, rounder); the «group» toggle's on-state is the raised
  surface instead of a bright accent outline (it looked like a second primary button).
- Goals never wear the rose hue; `SegmentedProgress`, `distinct_color` and the stripe imports removed (tests updated).
- Debts closed: (1) **ticked Persian checklist lines** — the «x» of `- [x]` is a Latin letter, so Qt laid the line out
  left-to-right; `note_direction()` now gives the whole note its content's direction when such a line exists (markers ignored,
  majority of lines), otherwise paragraphs keep choosing their own; (2) habit week strip goes compact (7 dots, no letters,
  196×34) on rows narrower than 720 px; (3) «now» band padding 22/16 on both sides; (4) dead code removed.
- Reading columns (`#PageColumn`) are see-through — they used to paint a flat rectangle over the room light, which showed as
  a lighter band beside the column on Today, Goals, Trash and Tasks.
- Window sizes 1100×700, 1440×900, 1920×1080 (test: no page asks for more width than it has) and 125 % / 150 % scaling
  (shots `phase06_scale*`).
- Interactive grid (owner request, GitHub-like): see DESIGN_SYSTEM §7.

Evidence: `shots/phase048_*`, `phase049_*`, `phase06_*`; tests `tests/test_board_bin_motion_polish.py` (27).

## Phases 06.1–06.5 · skill-alignment pass (2026-12-06)

The whole app was audited against `.claude/skills/aegis-premium-design/SKILL.md` with real screenshots (pages, editors,
command palette, quick add, menus, toasts, confirm dialog, every settings section, all five calendar views, reports).
Aligned already: Today, Tasks, Kanban, Notes, Habits, Goals, Focus, Trash, sign-in, menus, status bar. Fixed here:

- **06.1 Floating glass sidebar** (`nav.SideFrame`, new `nav.SideDock`): the bar sits 8–10 px off the window edges with a
  20 px radius; a translucent surface (80 → 70 % panel) over two faint pools of light painted by the dock (a cheap stand-in
  for backdrop blur), a lit top edge fading into a hairline, a sheen in the start corner, a layered soft shadow. The active
  page pill is a veil of the text colour with a lit hairline + the start-edge bar, so it reads on glass in every theme.
  `#Sidebar` paints nothing in QSS any more; the room light (`AmbientLight`) now covers the whole shell.
- **06.2 Editors** (task, goal, habit): the title is the page title (frameless, h1, one hairline that takes the accent on
  focus); sections sit on the page with a quiet heading and a hairline between them (`PageEditorMixin.section`) — no
  more stacked bordered cards; Save / Cancel live in a floating save bar. The habit editor shows the weekly goal as seven
  dots (`today_kit.GoalDots`).
- **06.3 Settings**: no decorative icon tile in front of every section; the backup banner is a neutral panel — the state
  colour only in its small mark and a slim start-edge bar (it was an amber wash over the whole card).
- **06.4 Feedback**: a `focus` colour role in every theme (between the edge and the accent) drives input / button focus
  and the focus halo — no bright white frame on Noir (palette, quick add, dialogs); toasts wear theme roles (`toast.tone`)
  instead of fixed iOS-like tiles; destructive buttons are tinted (danger 10 % fill, 38 % edge).
- **06.5 Calendar + Reports**: «now» in the week/day grid is the accent (red stays «late», as on Today and Goals); chart
  curves are monotone cubic (`charts.monotone_path`) — no S-shelves or dips below zero; the category donut gives each
  category one stable semantic hue.

Evidence: `shots/phase061_*` … `phase065_*`; tests `tests/test_glass_editors_feedback.py` (14).

## Phases 05.5 + 06.6 + 06.7 · brand, forms, security dialogs, page-by-page re-audit (2026-12-07)

- **05.5 Brand** (owner chose the apex mark): `brand.apex_path` / `paint_apex` / `paint_mark` - two strokes meeting at a peak
  and one still point, on a quiet rounded tile (dark on dark themes, light on day themes); no metal, no gilt. App icon,
  .ico, logo and tray are regenerated from it (`tools/make_brand_assets.py`). Wordmark: «AEGIS» in Inter Medium with open
  tracking (Inter is bundled, OFL) - the brand face replaces Cormorant Garamond everywhere (`brand.display_font`). Day seal:
  a thin double ring in the accent + one check (option I). Empty-state art lost the old shield: a rounded tile in the mark's
  shape. Options board: `tools/brand_options.py`, `shots/phase055_brand_options_*`.
- **06.6 Forms**: one form language - roles `field` / `field_hi` in every theme; inputs, text areas, dropdowns, spin boxes,
  time edits are filled wells with no border at rest, a hairline on hover, the `focus` role + one step lighter fill on
  focus, radius 10; custom fields (date, time, Combo) paint the same well; buttons are wells too (no outline); check boxes
  and radios sit on the well with the `edge` role; tooltips are small floating surfaces; lists inside editors are wells
  (`#FieldList`).
- **06.7 Security dialogs** (new password, recovery key, recovery unlock, import, confirm) inherit the form language and
  the tinted destructive button.
- **Re-audit** of all twelve pages with the skill: the one inconsistency left was the old shield in every empty state (fixed).
- Tests: `tests/test_brand_forms.py` (8). Full suite: 1052 passed, 2 skipped.

## Phase 07 · the opening, rebuilt (2026-12-07)

Storyboard chosen from the owner's brief (very short, minimal, colourful, uses the brand's interactive grid): **«Light → Mark →
Lockup»**, one continuous take of about 3.4 s (was 20 s, four shots, a padlock, a product demo).

| Beat | Time | What happens |
|---|---|---|
| light | 0 - 1.3 s | the brand grid fades in; a ring of colour runs outward through it cell by cell in the nine semantic hues (first hue differs per launch, seeded) and cools behind the front |
| mark | 1.3 - 2.4 s | the app tile settles; the apex draws itself in one stroke (accent pair gradient); its point lands (small echo wave, one thin ring leaves) |
| lockup | 2.4 - 3.4 s | «AEGIS» (Inter) rises letter by letter, a hairline in the nine hues grows under it, then the line «برنامه‌ات، فقط مال خودت» |
| held | 3.4 s - | the grid stays alive under the pointer (the same `GridGlow` as sign-in / Today / focus room); the «ورود» button waits |

- **Removed**: letterbox, grain, camera dolly/roll, bokeh, rays, 3D emblem, the five demo panels, the padlock shot, hard cuts.
  `ui/overture.py` went from 1140 to ~330 lines. Public API unchanged (`Overture`, `entered`, `start/stop/set_time`, `skip_btn`,
  `go_btn`, `seed`, `quality`).
- **First launch vs later**: pref `overture_seen`; the first launch plays the film at 1x with sound, every later launch at 2x (about 1.7 s) and silent.
- **Skip and motion**: skip button (and Enter / Space / Esc) at any moment; Reduce motion shows only the final frame
  (grid on, colour off); a slow machine drops the glow, then halves the wave's cells.
- **Sound**: one 4.6 s pre-mixed buffer (`sfx.build_film`): low pad, rising whoosh with the ring, a soft hit, a tick when
  the point lands, a three-note bloom with the wordmark. Still off when «overture_sound» is off.
- **Vault doors** (`moments._Doors`): shorter (unlock 1.1 s → 0.7 s, creation ritual 2.4 → 1.7 s, lock 1.0 → 0.65 s); the
  triple-width glowing seam became one hairline in the nine hues; the glint is gone; the seal ring is thinner.
- **Tour** (`ui/tour.py`): one halo + lit edge around the spotlight (was three); the progress line wears the nine hues.
- **Focus room** (`ui/focusmode.py`): the live grid under the timer, a 2 px ring, the apex small and quiet above it.
- Evidence: `shots/phase07_before_*` (old film at 2, 5, 10, 16, 19.5 s) and `shots/phase07_after_*` (new, noir + Porcelain).
- Tests: `tests/test_overture.py` rewritten for the new film, `tests/test_opening_phase07.py` (5).

## Phase 08 · final review and version 3.0.0 (2026-12-07)

- **Version**: the redesign ships as **3.0.0** (`__init__`, installer, version resource, README hash lines, «تازه‌ها» card with
  six notes, CHANGELOG).
- **Page-by-page audit** against the directive: 12 pages x 6 themes at 1280x800, plus 1100x700 and 1920x1080 in Noir and
  Porcelain. One real inconsistency left: the **sign-in / welcome room** still spoke the old language (particle wordmark,
  gilt corner ticks, diamond tagline, card grain). Now: `auth.AuthLockup` (apex tile, «AEGIS» in Inter, nine-hue hairline,
  Persian descriptor; rises letter by letter, brightens on success, still under Reduce motion), the card is a plain glow
  card. `shots/phase08_auth_before_* / after_*`.
- **Certificate and day ritual**: no more grain, guilloche rosette or gilt corner ticks - a quiet plate with the mark, Inter
  wordmark and seal.
- **Docs**: `docs/DESIGN.md` rewritten for the new system (it still described the Cormorant/gilt brand); the test that guards it
  now checks the new brand.
- **Memory / speed**: `tools/memcheck.py` PASS (+13 MB over 300 page switches, widgets 1125 -> 1125); `tools/bench.py`:
  typing in a 20 000-task search max 20 ms per keystroke, 400 page switches leak nothing (439 -> 439 MB).
- **Vault opening after the password** (`moments._Doors`, opening): the doors now carry the brand grid and the colour ring of the opening film runs through it as they part (`overture.paint_wave`, shared); closing stays calm.
- Final report: `FINAL_REPORT.md`.

## Roadmap

Decisions taken with the owner (2026-12-06): the language and stack stay as they are (Python + PyQt6); themes go
from 16 to 6; rituals stay but shorter; the cinematic opening gets its own late phase and is rebuilt, not trimmed;
the memory growth found in `tools/bench.py` gets its own phase.

| Step | Scope | Status |
|---|---|---|
| 03.2 | App shell: sidebar capsule, one page-header rule, quieter status bar | ✅ done (page-title letter shuffle moves to Phase 05) |
| 04.0 | Semantic colour set: nine OKLCH hues at equal lightness, stored per item | ✅ done |
| M | **Memory**: investigated — no leak, a peak-RSS + undelivered-deleteLater artefact in the bench harness; harness fixed, pictures released early, regression tests + `tools/memcheck.py` | ✅ done; confirmed on Windows (+3 MB over 300 switches) |
| 04.1 | Tasks | ✅ done |
| 04.2 | Habits | ✅ done |
| 04.3 | Calendar | ✅ done |
| 04.4 | Goals | ✅ done |
| 04.5 | Reports | ✅ done |
| 04.6 | Focus | ✅ done |
| 04.7 | Notes — three panes, tags, real checkboxes | ✅ done |
| 04.7.1 | Notes polish (quieter, premium) | ✅ done |
| 03.3 | **Today · luxury pass** — hero glow panel, daily-habit chips, vertical day timeline, glow-less now band | ✅ done |
| 04.4b | **Goals · roadmap view** — bars on a Jalali month axis, milestone steps, today line; list view kept behind a switch | ✅ done |
| 04.8 | Kanban — lanes without nested boxes, one card style, landing line, inline quick add, optional WIP limit, grid in empty lanes | ✅ done |
| 04.9 | Settings and Trash — boxless settings list; trash as ledger rows in the reading column, actions in the header, double-click restores | ✅ done |
| 05 | Motion language — one cubic easing family, 140 / 220 / 300 ms, seal 1 s, title shuffle removed, helper animations instant under Reduce motion | ✅ done |
| 05.5 | **Brand: logo and the seal ritual.** Redesign the Aegis logo (shield mark + wordmark; one flat vector, readable at 16 px, works on dark and light, also for the app icon and the window / installer icons). The day / week «seal» (مهر پایان روز): either remove it or rebuild it as a modern, quiet moment (candidates: a small check-ring completion with a soft haptic-style pulse, an end-of-day summary card instead of a stamp). Research first, 2–3 options shown as pictures for the owner to choose, then built. Requested by the owner 2026-12-06 | planned (after 05, before 06) |
| 06 | Final polish — 6 themes with migration, floating bulk bar, quieter group toggle, goals without rose, dead code removed, sizes 1100–1920 and 125/150 % checked, all four debts closed, interactive grid | ✅ done |
| 06.1–06.5 | Skill-alignment pass: glass sidebar, editors, settings, feedback, calendar + reports | ✅ done |
| 08 | **Final review**, version 3.0.0, final report | ✅ done |
| 07 | **Opening experience, rebuilt**: overture, welcome card, unlock and the vault doors as one flow. Research first, then two or three storyboard concepts for the owner to choose from before anything is built. Constraints: full version on first run only, a short version (~1.5 s) on later launches, skippable with any key or click, never delays the password form, instant under Reduce motion | ✅ done (see the Phase 07 section; the full film plays on the first launch, later launches play it at double speed and silent). Idea from the owner (2026-12-06): a grid background whose cells light up under the pointer and fade out (seen on a GitHub app page) — include it in the storyboard concepts in two variants, single-colour silver and the nine semantic hues; shape only, none of the source's brand elements. Cheap to paint (cells near the pointer only, timer only while the pointer moves), static grid under Reduce motion |


## Phase 09 - grid engine, sign-in lock, grid everywhere, grouped sidebar (batch 1 of the second round)

Done together because they share one engine:
* **09 grid engine:** a lit cell now takes a random colour from the whole wheel (random hue, small random lightness and
  chroma jitter, so it stays vivid, never muddy); the colour goes when the light fades. `GridGlow.tint` holds it.
* **10 sign-in lock:** `LockGlyph` is a 64 px glass tile with a hairline shackle, a keyhole that takes the brand colour as it
  closes and a halo when shut. The sign-in card (`BorderGlow`) is glass: translucent panel and a 1 px top light, the grid runs
  faintly under it.
* **11 grid everywhere:** `GridBackdrop` (new, `ui/grid_glow.py`) - a see-through child under every page's content that
  ignores the mouse; installed on all pages except Today, Focus and Notes (they own their surface; Notes is Phase 12).
* **13 sidebar:** three groups (روزانه / دانش و رشد / مرور); the bin sits with settings in the footer. Tight and compact modes
  hide the labels as before.
Reports are kept whole (decision of the owner): the later data-page phase only adds the "too little data" rule.


## Phase 12 - the notes page (done alone: the heavy one)

* No page title any more; the new-note button (34 px, Primary) joins the list head. The count line stays inside the list head.
* The writing page is flat: no frame, no fill (a note with its own colour keeps a quiet tint); column 720 px; body +1.5 pt.
* Formatting floats: `SelectionBar` shows above selected text (bold, italic, underline, mark, heading, checklist). The fixed bar is
  hidden; the save button goes with it (the footer says «ذخیره شد»). «/» at the start of a line opens an insert menu
  (heading, checklist, text section, drawing, flowchart).
* Lists show the first line of text when a note has no title (`display_title`), never two «بدون عنوان» in a row for notes that
  have text.
* A note left with no title, no text, no blocks, no folder and no tags is dropped when you leave it.
* Writing mode (`Ctrl+.` or the pen in the top bar): folders and list fade out; Esc/close brings them back.
Known and left: line height 1.9 and per-paragraph alignment need a rich-text editor (the notes editor is a plain-text
`QPlainTextEdit`, which ignores both); the direction of a paragraph is still chosen automatically as before.


## Phases 14-16 - data pages, what's new, trust (batch 2)

* **14:** the trend chart in Reports is covered by one honest sentence when fewer than three days have activity
  (`LowDataCover`); every other chart stays. Settings sections are capped at 820 px and centred. The Today page already has the
  list + day timeline in two columns (Phase 03.x), so it was left; the calendar controls were not reworked.
* **15:** the what's-new card has a hero (the brand grid, the version in large type, the nine-hue hairline, chips with the
  counts per kind) and one card per change with a coloured edge per kind and «نشانم بده»; cards rise in one by one
  (Reduce motion: still).
* **16:** a new Settings section «اعتماد» (`ui/trust.py`): type a line and see it as nonce + AES-256-GCM ciphertext + tag, with
  a throw-away key in memory; it never reads the vault. It stacks when the pane is narrow.

## Phase 17 · rich note editor (2026-12-07)
- `NoteEditor` is now a `QTextEdit` (plain text kept: `setAcceptRichText(False)`, `toPlainText()` is what is saved). Every paragraph gets
  line height 190 %, its own direction and an absolute alignment from its first strong character (neutral lines follow the line above).
- Tests: `tests/test_phase17_editor.py`; `test_board_bin_motion_polish` updated to per-paragraph directions.

## Phase 18 · final polish and version 3.1.0 (2026-12-07)
- Version 3.1.0 (code, installer, version resource, READMEs, publishing guide, What's-new card, changelog). Full suite: 1085 passed, 2 skipped.
- Not done on purpose: audit's gold accent; calendar single control bar (controls unchanged).

## Phase 19 · Argon2id and the GitHub page (version 3.2.0, 2026-12-07)
- **Argon2id** (RFC 9106: 64 MiB, t=3, p=4) for every new key envelope (vault, recovery key). PBKDF2 envelopes still open and are
  re-wrapped on the first successful unlock (same data key; backups that share it get the same envelope; a failed upgrade never blocks
  unlocking). `crypto.params_ok` bounds untrusted files (19 MiB to 1 GiB, t 1 to 10, p 1 to 16). `cryptography>=44`.
  Tests: `tests/test_argon2_kdf.py` (19 cases: upgrade, failure, keyboard variants, recovery, hostile params, export/import).
- **GitHub page**: `tools/readme_art.py` draws the artwork from the app's brand (hero dark/light with the animated colour grid and
  turning hue ring, feature cards EN/FA, security flow EN/FA, divider, slim headers, showcase, social preview); words are vector paths
  (Persian shaped by Qt). New README.md / README.fa.md, fresh screenshots (`docs/screenshots`). Tests: `tests/test_readme_brand.py`.
- **Theme switch** (`ui/theme_fx.py`): the new theme opens as a circle from the pointer / theme dots / window centre; outside it a
  picture of the old look, on its edge a band of lit 26 px grid cells (hue by direction x2.4 plus a per-cell tint), 720 ms InOutCubic,
  off with Reduce motion. Replaces the 220 ms melt. Tests: `tests/test_theme_fx.py`.

## Phase 20 · final review and release preparation (3.2.0, 2026-12-07)
- **Pre-upgrade backup**: before the Argon2id upgrade a pinned backup with the PBKDF2 envelope is kept for older versions
  (skipped by the upgrade's re-wrap, re-keyed by a password change). Out-of-memory in Argon2id is a clean refusal.
- **What's new** spans every version since `seen_version` (2.11.10 -> 3.2.0 shows 3.0, 3.1, 3.2).
- **Static analysis** (ruff F/E9/B/PLE): no defects; 34 dead imports/variables removed. **pip-audit**: no known vulnerabilities in
  requirements.txt or requirements-dev.txt.
- **PyInstaller** build on Linux: every new module and the Argon2id binding are in the package; the frozen 3.2.0 binary starts.
- **chaos_gui**: 6 seeds x 2000 random actions, 0 errors, 0 Qt warnings (the first round found the Kanban lane-menu crash, fixed + test).
- **memcheck**: PASS (+15 MB over 300 switches, widgets flat). **bench**: 20 000 tasks open in 322 ms (Argon2id included), search 20 ms
  max per key, no leaks over 400 switches.
- **Visual**: 12 pages x 6 themes at 1280x800, and Noir/Porcelain at 1100x700 and 1920x1080: consistent.
- **Release**: `docs/release-notes/3.2.0.md` (EN/FA, one-way upgrade warning, link to 2.11.10) feeds the release workflow; READMEs
  have a «Versions» table; `docs/PUBLISHING.fa.md` rewritten for this repository.
