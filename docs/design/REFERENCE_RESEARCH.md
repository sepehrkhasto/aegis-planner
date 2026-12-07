# Reference research

Living document. Every entry records what was actually seen, where, and what Aegis takes or rejects. Nothing here is
copied: no assets, logos, illustrations, exact compositions or brand colours are reproduced. Screenshots of the four
open-source references were read from their own repositories (paths below); commercial apps were studied from their
official pages, changelogs and design write-ups.

Status legend: ✅ studied from primary material · ◐ partially studied · ○ planned for the phase that redesigns the
matching feature.

---

## Open-source references (from the repositories)

### Timety — `github.com/Benji377/Timety` ✅
Seen: `docs/images/getting-started-home.png`, `tasks-list.png`, `habits-list.png`, `focus-timer.png`,
`calendar-month.png`, `stats-overview.png`, `goals-list.png` (Android, Material 3, warm light theme).

| Feature | What is notable | Learn | Adapt for Aegis | Avoid |
|---|---|---|---|---|
| Home / tasks | Lists split into collapsible sections (Pinned, Overdue, To Do, Done), each header a small coloured dot + name + count | Sections carry structure, so rows do not need boxes | Today and Tasks: section headers with a count, one column | Their thick saturated outline per row |
| Habits | Habits grouped by time of day (Morning, Evening, Household), each group shows «done/total» | Grouping by *when*, not by *what* | Later phase: optional time-of-day groups for habits | Purple FAB + many accent hues |
| Calendar | Month grid with an extra weekly column showing hours planned per week as a tiny bar | A per-week summary column turns a grid into an overview | Calendar month view: weekly load column (Phase 04) | — |
| Insights | «Today» three small counters, then «This week» as *rows* (Time, Tasks, Habits, Goals) each with a mini sparkline and a chevron | Stats as a list of rows reads calmer than a wall of cards | Reports: summary rows with sparklines instead of 4 KPI cards | Very thin 1 px charts with no labels |
| Focus | Ring timer, session dots below, one big play button | Session dots show progress through a cycle at a glance | Keep Aegis' dial; add the cycle dots (already present) | Saturated green ring |

### Grit — `github.com/shub39/Grit` ✅
Seen: `fastlane/metadata/android/en-US/images/phoneScreenshots/1–6.png` (Material You, Jetpack Compose).

| Feature | What is notable | Learn | Adapt for Aegis | Avoid |
|---|---|---|---|---|
| Habits list | Each habit is one tonal row: check, name, time, a flame with the streak number, a stats button | The streak lives *in* the row as a small glyph + number, not as three chips | Habit row: one streak glyph + figure, drop the chip trio | Full-saturation tonal containers for every row |
| Analytics | Consistency ring with ranked list beside it; heatmap scoped to two months with month labels and arrows to page | A heatmap scoped to the period that has data, with navigation, is readable; 52 empty weeks is not | Habits heatmap: show the last ~12 weeks with month labels and paging | Brown/peach palette, emoji-like badges |
| Single habit | Ring «75% consistency», three facts in tiles (started on, best streak, current streak), weekly progress grid of rounded day cells | Day cells as rounded pills inside a calendar grid | Habit detail (later): rounded day cells | Large decorative shapes behind numbers |
| Weekly comparison | Range chips (2M/4M/8M/1Y) above a bar chart | Range chips are the right control for chart periods | Reports: range chips instead of a combo box | Badge medallions on bars |

### Streak — `github.com/InlitX/streak` ✅
Seen: `fastlane/metadata/android/en-US/images/phoneScreenshots/1–8.png` (dark, OLED black option).

| Feature | What is notable | Learn | Adapt for Aegis | Avoid |
|---|---|---|---|---|
| Today | «Sunday, 4 Oct — 6 of 7 completed» with a small percent ring at the side; then the list | The day's state is one sentence plus one ring, not four tiles | **Today header: date + one ring + a short line of figures** (implemented in Phase 03) | — |
| Habit rows | Each row has a compact strip of the last 7 days as small squares inside the row | A week strip inside the row replaces a separate weekday-circle row | Habit card: merge the weekday circles into a compact strip | Neon purple accent (violet is excluded by our brief) |
| Styles | «Classic or Minimal»: the same data as cards and colour, or as thin lines | A density / minimal switch is a real user need | Later: «compact» density preference | — |
| Statistics | Totals as two big numbers (completions, best streak), a year grid, ranked bars per habit | Two numbers that matter beat four that don't | Reports and Habits: fewer, larger figures | Gradient-heavy hero cards |

### Butterfly — `github.com/LinwoodDev/Butterfly` ✅
Seen: `docs/src/assets/img/homepage/Desktop-dark.png`, `Desktop-light.png`, `Desktop2-dark.png`,
`Template-dark.png` (Flutter desktop, note canvas).

| Feature | What is notable | Learn | Adapt for Aegis | Avoid |
|---|---|---|---|---|
| Workspace | The canvas takes the whole window; chrome is one thin bar of grouped icon tools | Content first, chrome as small as it can be | Notes editor: thin toolbar, full-width page | — |
| Accent | One amber accent, used only for the «add» action and the active tool | Accent marks *the* action and *the* state, nothing else | Confirms Aegis' «accent is scarce» rule | — |
| Contextual controls | A floating capsule at the bottom (zoom value + slider) appears where it is used | Contextual controls float near the work instead of living in a header | Notes sketch block: floating capsule for pen width / zoom | — |
| Panels | Template picker: a grid of preview tiles, a right detail panel, one primary button | Preview + detail + one action is a clear dialog anatomy | Import / templates dialogs | Grey-on-grey low-contrast labels |

---

## Commercial references

### Linear ✅ (official write-ups)
- Sources: «How we redesigned the Linear UI (part II)» (linear.app/now/how-we-redesigned-the-linear-ui),
  «A calmer interface for a product in motion» (linear.app/now/behind-the-latest-design-refresh, March 2026).
- Notable: themes are generated in the LCH colour space from three inputs — base colour, accent and contrast — so
  surfaces at different elevations (background, panels, dialogs) stay perceptually even and a high-contrast theme
  falls out of the contrast input. The 2024 redesign aimed at less visual noise, tighter alignment and clearer
  navigation hierarchy; the 2026 refresh made header bars consistent and kept density while lowering noise.
- Learn: surfaces are a *ladder* computed from few inputs, not a hand-picked list; alignment and sidebar rhythm are
  felt more than seen.
- Adapt: Aegis already generates 13 themes from four swatches (`themes_data._make`); Phase 02 adds a derived
  surface ladder (`hover`, `faint`) to every theme and lifts Noir's surfaces into even steps.
- Avoid: copying Linear's indigo, its exact header layout or its typography choice.

### Things 3 ✅ (Cultured Code feature page, MacStories review)
- Notable: Today gathers calendar events at the top and to-dos below so the whole day reads as one list; a
  «This Evening» section splits the day without a second screen; start dates (when a task shows in Today) are
  separate from deadlines; extra fields stay tucked away until needed.
- Learn: one column, sections instead of boxes, calm density; progressive disclosure in editors.
- Adapt: Today becomes a single reading column with sections (Overdue, Today); Aegis' editors already use
  «more options» disclosure (`more.py`) — keep and extend.
- Avoid: Things' blue, its checkbox shape, its iconography.

### Sunsama ✅ (feature pages, help centre)
- Notable: a guided daily-planning ritual and an end-of-day shutdown; only *today* is shown so the backlog does not
  overwhelm; a capacity warning when planned time exceeds the day.
- Learn: Today is a ritual surface, not a dashboard.
- Adapt: keep Aegis' «now» band (the one task to focus on) as the hero of Today; capacity hint is a later idea.
- Avoid: kanban-of-days layout (Aegis has its own Kanban page).

### Structured ✅ (App Store listing)
- Notable: tasks, events and routines laid out on one vertical timeline with colour and icon per block.
- Learn: a day is time-shaped.
- Adapt: Calendar «day» view (Phase 04) — timed tasks as blocks on a vertical timeline with a now-line.
- Avoid: one saturated colour per task.

### Joplin (Android) ✅ (F-Droid listing, read 2026-12-06; user-suggested for Notes)
- Notable: notebooks (nestable) + tags as two independent ways to organise; full-text search across all notes; plain Markdown
  as the storage format; attachments inline; import from other apps; end-to-end encrypted sync; themes and plugins.
- Learn: a notes app earns trust by being *plain and portable* — the note is text first, structure second.
- Adapt (Phase 04.7, Notes): keep Aegis' folders + add tag chips as a second, lighter axis; search that highlights inside
  the body; one-click «export as Markdown» per note and per folder (the exporter exists in `note_export.py` — surface it).
- Avoid: the dense two-pane list-plus-editor chrome; Aegis stays single-column with the note as the page.
- Limit: the F-Droid page lists features only; the interface itself was not seen.

### Butterfly ✅ (project site, read 2026-12-06; user-suggested for the whiteboard / board surface)
- Notable: an infinite canvas where notes, drawing and diagrams share one space; every placed element can be moved,
  resized, recoloured and re-ordered; tools beyond pen/eraser (shapes, ruler, grid, stamps, laser pointer); templates that
  save backgrounds, tools and layers; documented open file format; local by default.
- Learn: the canvas is the document; chrome should step back and tools should float over it.
- Adapt (Phase 04.7/04.8): the sticky-note board (`notes_board.py`) gets a quiet floating tool strip, grid/dot background
  options and element re-ordering; the format stays inside the encrypted vault (no new file format).
- Avoid: stylus/handwriting features and any collaboration session — Aegis is a single-device vault.
- Limit: the page describes capabilities, not toolbar layout; panel anatomy was not seen.

### Planned for later phases ○
Todoist (task rows, priority flags), TickTick (habit + Pomodoro integration), Fantastical (month / week density,
natural-language add), Apple Calendar (week view grid), Notion / Craft (note editor typography, blocks), Raycast
(command palette), Superhuman (keyboard-first feedback), Akiflow / Motion / Routine (time blocking). Each will be
studied when its matching Aegis feature is redesigned and recorded here.

## Limitations of this round
- Research used official pages, write-ups and the repositories' own screenshots. Commercial apps were not run.
- Open-source app code was not executed; only screenshots and READMEs were read.


## Phase 4.3 · Calendar — Fantastical, Apple Calendar (web research, 2026-12-06)
Sources read: Macworld / MacStories / TidBITS reviews of Fantastical, App Store notes, user threads about the month view.
- **Fantastical** is built around a list of the coming days that stays visible beside whichever grid is open; a mini
  month on top of that list marks days that hold events with small coloured dots, and picking a day in the grid or in the
  list moves the highlight in the other. Reviewers praise the clear structure and the sparing use of colour; the
  common complaint is a month grid that shows only dots and never titles.
- **Apple Calendar** shows event titles in the Mac month grid; the phone version shows one grey dot per day and a list
  under the grid — users read the list as the real content and the grid as the map.
- Adapt: (1) the side column is a navigator + the day's list, not a card; (2) a task in the month grid is a colour
  dot and a title, never a filled block (colour = the task's tag or priority, nothing more); (3) the agenda is the
  list-first view: dot, time column, title; (4) the picked day takes one surface step, not an outline; (5) keep titles
  in the month grid (the gap users complain about) and drop times there when a cell is narrow.
- Not adopted: Fantastical's natural-language entry (Phase later), weather, DayTicker (different platform).


## Phase 4.4 · Goals — Linear (projects / initiatives), Things 3 (headings + checklists), Streak (single ring)
- Linear: a project is one line — name, a small progress mark, target date, nothing boxed; status only as a small icon.
- Things 3: a project's checklist sits under its title as plain checks; the project row itself carries a tiny pie.
- Streak / Grit (already used for Habits): one ring is the whole progress story.
- Adapt: (1) a goal = flat row, compact ring, title, one muted line of facts; (2) steps as plain checks under the title,
  not under the ring; (3) a badge only when something needs attention (done / overdue / due within a week) —
  the old row of five chips is replaced by that one badge; (4) the figures on top as page text, the average as the one ring.
- Dropped: the segmented four-colour bar and its legend (milestones / done / doing / late) — counts live in the facts line and slipped tasks get one badge.


## Phase 4.5 · Reports — Sunsama / Routine (weekly review), Linear Insights, Timety (quiet stats)
- Sunsama / Routine: a review is a few sentences and one or two figures, not a wall of charts; the week is told as a story.
- Linear Insights: one primary chart, small supporting ones, all on the page with a hairline between sections; no cards.
- Timety: quiet figures at the top, the chart is the content.
- Adapt: (1) figures as page text (`DayStat`); (2) one sentence under the title that compares the period with the last
  (already there); (3) sections separated by a hairline instead of twelve cards; (4) remove duplicates: the radar
  (weekday pattern = the weekday bars) and the priority donut (= the pie in the small-multiples table + the insights line);
  (5) report column limited to TABLE_MAX so charts do not stretch on wide windows.


## Phase 4.6 · Focus — Structured (timer), Motion, Forest-style session counts (patterns only)
- A timer page is one object: the time. Everything else (mode switch, three controls, today's figures) is secondary and quiet.
- Adapt: (1) no card around the timer; (2) one thin arc + twelve hour marks instead of a 60-tick bezel, a pool of light and
  a glowing arc; the breathing ring (while running), last-ten-seconds beat and the finish ring stay (they carry meaning);
  (3) skip / reset are ghost icon buttons, play is the one filled control; (4) today's sessions as a ring figure, minutes as a plain figure.


## Owner-supplied references (2026-12-06) — adapted in 03.3, 04.4b, 4.7
Three screenshots the owner sent. Patterns only; no assets, names or exact layouts are reused.
- **Luxury dark dashboard** (glass cards, soft glow, hero greeting, daily goals strip, daily timeline) → Phase **03.3 Today · luxury
  pass**. Take: a hero line that speaks to the day; a strip of today's goals as rings; two or three glow-edged objects instead of
  a grid of equal tiles; a vertical day timeline. Leave: gradients on every surface, decorative blurs, many accent colours.
  Tension with «Quiet Vault» is resolved by *scarcity*: the richness lives on Today only and on at most three objects.
- **Super Notes** (three panes, rich list rows, footer bar) → Phase **4.7** (done): scopes | list | editor, «…» menu, footer.
- **Linear roadmap** (project bars on a time axis, milestone diamonds) → Phase **04.4b Goals roadmap**.

## Phase 4.7 · Notes — Super Notes, Apple Notes, Joplin, Craft (2026-12-06)
- Three panes make notes a place rather than a page of cards: the list is always visible, so switching note costs one click.
- Rows carry just enough to tell notes apart: title, one line, date, where it lives; checklist progress when it has one.
- Recency groups (today / yesterday / week / month / older) read faster than folders; folders and tags live in the sidebar.
- Gallery is a *view*, not the home: kept for notes with sketches (thumbnails), reached from a two-segment switch.
- Checklists must look like checklists: a box you can click, done items muted and struck through.
- Joplin: folders + tags + Markdown stay the data model; nothing proprietary is added.

## Phase 3.3 · Today luxury pass — owner's dark dashboard, Structured, Sunsama, Streak (2026-12-06)

- Owner's dashboard reference: a greeting with one sentence, a goals strip, soft-lit cards. Taken: the hierarchy and the
  soft corner bloom; not taken: coloured gradients on every card, decorative charts.
- Structured / Sunsama / Motion: the day as a vertical hour grid with a *now* line; blocks coloured by the task's own colour.
- Streak: one ring is enough — the hero keeps the single progress ring.
- Rule that keeps it coherent: richness is a budget (three objects), spent only on Today.

## Phase 4.4b · Goals roadmap — Linear (roadmap view) (2026-12-06)

- Taken: one row per item on a time axis, a today line, progress inside the bar, milestone markers on the bar, hover row.
- Adapted: RTL time direction (earlier at the right), Jalali months, milestones as undated *steps* (the vault has no milestone dates).
- Not taken: drag to move/resize bars, dependency arrows, grouping lanes — out of scope for a single-user planner.

## Phases 4.8–06 · Butterfly / Linear (board), Things 3 (trash), GitHub (interactive grid) (2026-12-06)

- Butterfly / Linear boards: lanes as quiet areas, cards as the only raised objects, a clear drop target. Taken: one card
  style, landing line, quick add in the lane head, WIP limit. Not taken: swimlanes, card covers, per-card avatars.
- Things 3 / Apple Notes «recently deleted»: rows with how long they stay. Taken: days left, warning near the end.
- GitHub's product pages: a fine grid whose cells light up under the pointer in several hues. Taken: the behaviour.
  Adapted: Aegis' own nine OKLCH hues, a radial mask so the grid dissolves, a short fade, only on open surfaces,
  off under Reduce motion. Not taken: their colours, marks or illustrations.
