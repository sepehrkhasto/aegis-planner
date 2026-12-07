# Feature ↔ reference matrix

A reference influences a feature only where there is a real design connection. ● strong influence · ○ secondary ·
blank = not relevant. Updated as each feature is redesigned.

| Aegis feature | Timety | Grit | Streak | Butterfly | Linear | Things 3 | Sunsama | Structured | Status |
|---|---|---|---|---|---|---|---|---|---|
| App shell, sidebar, surfaces | | | | ○ | ● | ○ | | | **Phase 03.2: done** (quiet capsule, plain page rule, faint status bar) |
| Today | ● sections | | ● one-ring summary | | ○ | ● single column | ● ritual, one focus | ○ | **Phase 03: redesigned** |
| Tasks | ● sections + counts | ○ | | | ● density, no pills | ● row calm | | | **Phase 4.1: done** (+ Todoist: priority as a flag) |
| Calendar | ● weekly load column | | | | | ○ events on top | | ● day timeline | Phase 04 |
| Kanban | | | | | ● | | ○ | | Phase 04 |
| Notes | | | | ● thin chrome, floating tools | | | | | Phase 04.7 (+ Joplin: folders + tags, plain-text portability, search in body) |
| Habits | ○ time-of-day groups (later) | ● streak in row, scoped heatmap | ● week strip in row | | | | | ○ | **Phase 4.2: done** |
| Goals | ○ progress line + days left | ○ | | | | | | | Phase 04 |
| Focus | ● cycle dots | | ○ | | | | ○ focus mode | | Phase 04 |
| Reports | ● stats as rows + sparklines | ● range chips | ● two big figures | | | | | | Phase 04 |
| Settings | ○ grouped forms | | | ○ panel anatomy | ● | | | | Phase 04 |

## Ideas waiting for their phase
- Calendar month: a weekly load column (Timety) — Phase 04, Calendar.
- Calendar day: vertical timeline with now-line (Structured) — Phase 04, Calendar.
- Habits: heatmap scoped to ~12 weeks with month labels and paging (Grit); streak glyph inside the row (Grit);
  7-day strip inside the row replacing the weekday-circle row (Streak) — Phase 04, Habits.
- Reports: summary rows with sparklines (Timety); range chips (Grit) — Phase 04, Reports.
- Notes: floating contextual capsule for sketch tools (Butterfly) — Phase 04, Notes.

- Calendar (Phase 4.3, done): list beside the grid with a mini month (Fantastical); a task as colour dot + title in the month
  grid (Fantastical / Apple Calendar); day view with now-line kept (Structured). Weekly load column (Timety) not built — deferred.
- Goals (Phase 4.4, done): one ring per goal (Streak), checklist under the title (Things 3), one-line row with a badge only when needed (Linear).
- Reports (Phase 4.5, done): sections on the page with hairlines, one comparison sentence (Sunsama / Routine); duplicates removed (Linear Insights).
- Focus (Phase 4.6, done): the timer as the single object (Structured); hour marks + one arc; quiet figures.

## Additions from Phase 4.7 and the owner's references (2026-12-06)

| Feature | Reference | Decision | Note |
|---|---|---|---|
| Notes: three panes (scopes · list · editor) | Super Notes, Apple Notes | Adapted | Sidebar folds into a menu below 940 px |
| Notes: tags | Joplin | Adopted (optional field) | `note["tags"]`, no vault migration |
| Notes: clickable checklist boxes | Craft, Apple Notes | Adopted | Stored text stays `- [ ]` / `- [x]` |
| Notes: recency groups | Apple Notes | Adopted | Folders stay in the sidebar and in the gallery |
| Goals: roadmap timeline | Linear | Adopted (04.4b) | Bars + milestone steps + today line; list view kept; no drag-resize |
| Today: hero glow panel | Owner's dark dashboard reference | Adapted (03.3) | Scarcity rule: ≤ 3 light objects, only on Today |
| Today: daily-habit chips | Owner's dashboard reference, Streak | Adapted (03.3) | One click toggles today's check; folds into «+N» |
| Today: vertical day timeline | Structured, Sunsama, Motion | Adapted (03.3) | Lanes for overlaps, *now* line; hidden < 840 px or with no timed tasks |
| Kanban: landing line at the true sorted position | Linear, Butterfly | Adapted (04.8) | Lanes stay date-sorted; the line shows where the card goes |
| Kanban: inline quick add per lane | Trello, Linear | Adopted (04.8) | Enter adds and keeps the field open |
| Kanban: work-in-progress limit | Butterfly, classic kanban | Adopted, optional (04.8) | View preference, amber when exceeded |
| Trash: ledger rows + days-left warning | Things 3, Apple Notes «Recently deleted» | Adapted (04.9) | Amber in the last week |
| Interactive grid background | GitHub product pages | Adapted (06) | Only on open surfaces; semantic hues; off under Reduce motion |
| Five themes (Sage Forest retired in 3.2) | Owner decision | Done (06, 3.2) | Retired keys migrate automatically |
| Floating glass sidebar | Owner directive, macOS sidebars | Adapted (06.1) | Translucent panel over painted light pools; no real blur |
| Editors as pages with sections | Linear, Things 3 | Adapted (06.2) | Floating save bar; no boxes |
| Monotone chart curves | Common charting practice | Adopted (06.5) | No overshoot |
