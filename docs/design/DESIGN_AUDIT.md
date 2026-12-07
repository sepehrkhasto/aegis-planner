# Phase 01 — Visual audit and design critique

Judged from screenshots of the running app (`tools/design_shots.py`, 1440×900, themes Noir, Porcelain, Ivory, demo
vault with a realistic week). A curated set is in `docs/design/shots/`; the full set is regenerated with
`python tools/design_shots.py OUT --themes noir,aegis-light,ivory`.

## Verdict in one paragraph

Aegis is far better engineered than most personal apps: tokens, enforced contrast, RTL done right, a strong
monogram. What holds it back is not a lack of polish but an *excess* of it in the wrong places. Every page opens with
the same row of four boxed KPI tiles; every card carries grain, a floor shadow and a gilt edge; colour leaks in from
whichever widget was built last (amber habits, green heatmap, teal-and-grey charts, red bars); and some twenty motion
effects from unrelated sources each ask for attention. The result reads as a collection of beautiful components rather
than one product. The redesign should *remove* more than it adds.

## Findings by severity

### P0 — identity and structure (affect every screen)

1. **The SaaS-card kit is the layout of every page.** Today, Habits, Goals, Focus and Reports all open with the same
   row of four identical rounded tiles (icon tile, caption, big number, optional sparkline). It is the most generic
   pattern in dashboards and it hides what each page is for. Several tiles show near-meaningless data (a 14-day
   sparkline that is flat with one spike at the edge; «۰» pomodoros).
2. **Colour has no system beyond the accent.** The accent rule is excellent, but everything else is ad hoc:
   habits pick «distinct» colours from the palette (`premium.distinct_color`) and land on amber; the habit heatmap is
   green; reports mix teal, grey and a pale blue; priority is a saturated red bar *and* a red pill; the «normal»
   priority pill is a bright white capsule that out-shouts the task title.
3. **Effects collage.** Film grain, lit edges, floor shadows, gilt glints, hover light, ambient tint, parallax,
   travelling focus arcs, flying ticks, odometer rolls, jelly/rubber/bell widgets, particle wordmark, scramble text.
   Each is restrained alone; together there is no motion language. Brief: «animations without purpose» and
   «excessive glowing effects» are to be rejected.
4. **Noir surfaces are too close together.** bg `#060607` → panel `#0c0c0e` → panel2 `#131316`: three steps of about
   2 % lightness, separated mainly by borders and grain. On long use the window reads as a black hole with outlines.

### P1 — per-screen hierarchy

5. **Today** splits its lists into two equal cards. With one overdue task the right card is 85 % empty; the today
   list is squeezed into half the width. Four KPI tiles, a «now» band and a quick-add field all compete above the
   fold before the first task is visible. Priority shows as a red bar beside the check *and* is repeated in tasks.
6. **Habits** shows a 52-week heatmap where only the last two columns have data: a wall of empty squares. Each habit
   card carries a ring, three chips, a weekday-circle row, a three-segment bar and a legend — five encodings of
   roughly the same fact.
7. **Reports** draws a radar chart for weekdays (hard to read, rarely right), a donut that is one solid ring when
   there is one category, and a line chart with a spike at the left edge (time window larger than the data).
8. **Tasks** table: column headers float far from their columns; priority pills are louder than titles; the row
   actions (⋮) are a column of grey dots down the far edge.
9. **Goals**: progress bar is an amber gradient with a hatched stripe — a second accent.
10. **Focus**: the dial card is a large dark panel with the timer floating in it; the two KPI tiles under it repeat
    the pattern from P0.1.

### P2 — details

11. Mixed card radii (tiles 12, cards 12+, chips 10, buttons 8, the theme capsule fully round) with no rule saying
    which object gets which radius.
12. Page title (`h1` 20 pt) and card title (`h2` 12.75 pt) are close in weight; section labels inside cards look like
    a third title level.
13. The sidebar brand mixes a Latin serif wordmark (Cormorant Garamond) with Persian UI text; the serif appears
    nowhere else in daily use.
14. Status bar repeats «AES-256 · only on this device» on every screen; it is reassuring once, noise afterwards.
15. Empty overdue card on Today hides itself, but the layout then jumps (two columns → one).

## What is already right (keep)

- The monogram and the Noir / Porcelain / Ivory trio as signature themes.
- Vazirmatn with real static weights; Persian digits; correct RTL alignment.
- One accent reserved for primary action, focus and the open page (and its test).
- The «now» band on Today: one task worth doing now, with Done and Start Focus. This is the Sunsama idea and it is
  the best single element of the app.
- Reduce-motion switch; accessible names; high-contrast theme.

## Prioritised improvement list

| # | Change | Phase | Status |
|---|---|---|---|
| 1 | Surface ladder: lift Noir into even steps; add `hover` and `faint` roles to every theme | 02 | done |
| 2 | Calm cards: no grain, no floor shadow, no gilt cut edge on everyday cards; keep them for rituals (certificate, overture) | 02 | done |
| 3 | Today: one reading column, header with date + day ring + figures, «now» band, one list sheet with sections | 03 | done |
| 4 | Remove the four-tile row from Habits, Goals, Focus, Reports; give each page its own summary | 04 | next |
| 5 | Semantic colour roles: category hues at equal lightness, priority as a small glyph, not a red bar + pill | 04 | next |
| 6 | Habits: scoped heatmap with paging, streak glyph in row, 7-day strip, fewer encodings | 04 | next |
| 7 | Reports: rows with sparklines, range chips, drop the radar chart | 04 | next |
| 8 | Motion language: one easing family, three durations, keep only motion that answers an action; retire decorative effects behind one switch | 05 | planned |
| 9 | Radius rule by object size; title levels; sidebar wordmark | 06 | planned |
