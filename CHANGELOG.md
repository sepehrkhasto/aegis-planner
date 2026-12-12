<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/head-changelog-dark.svg">
  <img src="docs/readme/head-changelog-light.svg" width="100%" alt="Changelog, Aegis Planner for Windows">
</picture>

# Changelog

All notable changes. Versions follow `MAJOR.MINOR.PATCH`.

## 3.2.0

The security release; the vault format stays compatible.

- Key derivation is now **Argon2id** (RFC 9106: 64 MiB, 3 passes, 4 lanes), memory-hard, so guessing a password on a GPU or ASIC stays expensive. Requires `cryptography>=44`.
- Vaults made with PBKDF2-SHA256 still open and are re-wrapped with Argon2id on their first successful unlock: same data key, same data, a new key envelope; backups that share the data key get the same envelope. A failed upgrade never blocks unlocking and is retried next time.
- Before that upgrade the app pins one backup with the old envelope («پیش از ارتقای رمزنگاری»), so 2.x can still open a copy; a later password change re-keys it too.
- New recovery-key envelopes name their KDF (Argon2id); older ones still work.
- Imported files are checked against Argon2id limits too (19 MiB to 1 GiB memory, 1 to 10 passes, 1 to 16 lanes), so a hostile file cannot exhaust memory.
- Vault certificate, trust section, help and privacy texts show the real KDF.
- The green Sage Forest theme was removed; a saved choice of it opens as Noir.
- Theme switch animation: the new theme opens as a circle from where it was chosen (pointer, theme dots, or the window centre), its edge a band of lit brand-grid cells in the hues of the wheel; about 0.7 s, off with Reduce motion.
- «What's new» shows every version since the one you last saw (2.11.10 straight to 3.2.0 also shows 3.0 and 3.1).
- Fixed: the Kanban lane menu (WIP limit) could crash when opened (found by `tools/chaos_gui.py`).
- Release notes per version (`docs/release-notes/`), used by the release workflow; a «Versions» table in the READMEs links every older release.
- New GitHub page: generated brand artwork (`tools/readme_art.py`), English and Persian READMEs, fresh screenshots.

## 3.1.0

The polish release; vault format, encryption and persistence are unchanged.

- Rich note editor: 1.9 line height, every paragraph takes its own direction and alignment (an English line inside a Persian note runs left-to-right and sits on the left, the «lpic one :» problem). Notes are still stored as plain text, so every older note opens unchanged.
- Colourful pointer-lit grid (random colours) behind the pages, on the sign-in screen and in empty states.
- New sign-in screen: glass card, modern lock tile. Opening is only the colour-ring background.
- «What's new» page redesigned; Settings gets a «trust» section that shows what you type next to what is stored (encrypted).
- Sidebar groups, notes writing mode, slash menu and selection bar; Reports unchanged (all charts kept).

## 3.0.0

The design release. The whole interface was rebuilt on one design system; vault format, encryption, backups and Jalali logic are unchanged.

- New design language: floating glass sidebar, surface ladder, ambient light, one radius and spacing scale, one motion language (140/220/300 ms, one easing family), Reduce motion respected everywhere.
- Five themes (Noir, Midnight; Porcelain, Ivory, Navy Snow). Retired theme keys migrate automatically.
- New brand: the apex mark, «AEGIS» in Inter, nine semantic OKLCH hues stored per item.
- Today: hero, habit chips, day timeline. Goals: roadmap view. Kanban: drop lanes, WIP limit. Notes: three panes. Trash: ledger. Reports, calendar, settings, forms and dialogs on the same system.
- Interactive grid surface (cells light up under the pointer) on sign-in, Today, focus room and empty states.
- Opening: no film any more, only the colour-ring brand background for about 1.6 s; sign-in screen on the same brand; shorter vault doors that open on the same colour ring over the brand grid; tour and focus mode restyled.

## 2.11.10

- Goals and habits open in a full page, like tasks (`Ctrl+Enter` saves; unsaved changes are confirmed).
- New time picker (hour/minute grid, 5‑minute step, mouse wheel and keyboard) replaces the old time boxes.
- Optional update check (Settings → About), **off by default**; once a day it asks the public GitHub API for the latest version tag. No vault data is sent.
- Released as free software under GPL‑3.0‑or‑later; added README (English and Persian), SECURITY, CONTRIBUTING, build guide and CI workflows.
- Code audit fixes: out‑of‑range years in quick add, “12:30 شب”, recurring task with an invalid stored date, duplicate IDs when migrating legacy notes, damaged‑backup handling on restore, pinned‑backup name collision, malformed certificate dates, export to a read‑only location.

## 2.5.0

- Task editor as a full page; Help section with searchable FAQ; calendar date picker; “next task” band on Today; appearance settings regrouped with live preview.

## 2.4.0

- Chip filters and status tabs; reworked task/habit/goal sheets; visual polish.

## 2.0 – 2.3

- Data‑key rotation on password change, recurring‑task horizon, background saving for large vaults, calendar printing, cinematic opening, sixteen themes, sunset‑aware automatic theme.

## 1.x

- Initial Windows release: encrypted vault, Jalali calendar, tasks, kanban, notes, habits, goals, focus timer, reports, backups, tour and “What's new”.
