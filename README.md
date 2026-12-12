<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/hero-dark.svg">
  <img src="docs/readme/hero-light.svg" width="100%" alt="Aegis Planner for Windows. Your days are private; the planner should be too. The Today screen of the app, in Persian, with the day's timeline, habits and tasks.">
</picture>

<br>
<br>

**An offline, encrypted planner for Windows, built for Persian.**<br>Tasks, calendar, notes, habits and goals live in one encrypted file on your own computer.<br>No account, no server, no telemetry.

<br>

[**Download**](https://github.com/sepehrkhasto/aegis-planner/releases/latest) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Build from source](docs/BUILD.md) · [فارسی](README.fa.md)

<br>

[![Release](https://img.shields.io/github/v/release/sepehrkhasto/aegis-planner?label=release&color=3A58C3&labelColor=111217)](https://github.com/sepehrkhasto/aegis-planner/releases/latest)
[![Tests](https://github.com/sepehrkhasto/aegis-planner/actions/workflows/tests.yml/badge.svg)](https://github.com/sepehrkhasto/aegis-planner/actions/workflows/tests.yml)
[![License: GPL-3.0-or-later](https://img.shields.io/badge/license-GPL--3.0--or--later-62646E?labelColor=111217)](LICENSE)

</div>

## Overview

Aegis Planner keeps your whole planner (tasks, a Jalali calendar, notes, kanban, habits, goals, a focus timer and reports) in a single file, `vault.aegis`, encrypted with AES-256-GCM under a key derived from your master password with Argon2id. Without that password the file is noise to anyone, the app included. Nothing is sent anywhere unless you turn on a daily version check.

It is built for Persian from the first pixel: a right-to-left layout, a real Jalali calendar with Saturday-first weeks, Persian digits, and a quick-add field that understands «فردا ساعت ۱۰ جلسه». Five themes, a command palette and keyboard-first flows make it a daily tool rather than a vault you visit.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/table-glance-dark.webp">
  <img src="docs/readme/table-glance-light.webp" width="100%" alt="At a glance: Cryptography, Storage, Interface, Delivery. The same table is below as text.">
</picture>

<details>
<summary>Text version</summary>

| Layer | What it uses |
| --- | --- |
| **Cryptography** | Argon2id (RFC 9106: 64 MiB, 3 passes, 4 lanes), AES-256-GCM, a random 256-bit data key |
| **Storage** | One vault file written atomically, plus automatic encrypted backups you can verify and restore |
| **Interface** | Python and PyQt6, Inter and Vazirmatn, right-to-left throughout |
| **Delivery** | Installers built by GitHub Actions from tagged source, with published SHA-256 checksums |

</details>

## Screens

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/screens-dark.webp">
  <img src="docs/readme/screens-light.webp" width="100%" alt="Six screens of Aegis Planner in Persian: tasks grouped by due date, the Jalali month calendar, a note open in the three-pane editor, habits with streak rings, goals on a roadmap, and the kanban board.">
</picture>

<details>
<summary><b>Everything the app does</b></summary>
<br>

- **Tasks.** Categories, priorities, tags, subtasks, start and end times, multi-day ranges, daily and weekly repeats, links to goals, undo (<kbd>Ctrl</kbd> <kbd>Z</kbd>), and a trash that keeps items for 30 days.
- **Calendar.** Jalali month, week, day, agenda and year views; draw, move and resize tasks with the mouse; a mini month; print to PDF.
- **Notes.** A three-pane workspace with folders, tags and pinning, and a rich editor: every paragraph keeps its own direction, with checklists, highlights, a slash menu and a writing mode. Markdown and PDF export.
- **Kanban** with a work-in-progress limit, **Habits** with streaks and heat maps, **Goals** with milestones and a roadmap, **Focus** with a full-screen Pomodoro room, and **Reports** with charts for every part of the week and a PDF that holds no task text.
- **Quick add** from anywhere in Windows (<kbd>Ctrl</kbd> <kbd>Alt</kbd> <kbd>Space</kbd>, optional) and a command palette (<kbd>Ctrl</kbd> <kbd>K</kbd>).
- **Reminders**, auto-lock, and automatic encrypted backups you can browse, verify and restore.
- **Import and export.** The encrypted `.aegis` vault, Markdown notes and iCalendar (`.ics`).
- **Five themes**: Noir, Midnight, Porcelain, Ivory and Navy Snow. Reduced motion is respected everywhere.

</details>

## Security

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/vault-dark.svg">
  <img src="docs/readme/vault-light.svg" width="100%" alt="How the vault is built. In memory, the master password and the optional recovery key each derive a key-encryption key with Argon2id; either one unwraps a random 256-bit data key, which encrypts the vault with AES-256-GCM. On disk, vault.aegis holds the KDF parameters and salts, both wrapped copies of the data key and the ciphertext; backups are encrypted copies.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/table-security-dark.webp">
  <img src="docs/readme/table-security-light.webp" width="100%" alt="How the vault is protected: Key derivation, Encryption, Recovery key, Password change, Older vaults, Storage, Hostile files, Network. The same table is below as text.">
</picture>

<details>
<summary>Text version</summary>

| Aspect | How it works |
| --- | --- |
| **Key derivation** | Argon2id, RFC 9106 (64 MiB of memory, 3 passes, 4 lanes) with a random 16-byte salt. Memory-hard, so a GPU or ASIC gains little over a laptop |
| **Encryption** | AES-256-GCM, authenticated. A random 256-bit data key encrypts the vault; the password only wraps that key |
| **Recovery key** | Optional, in the form `AEGIS-XXXXX-…`, shown once. It wraps the same data key on its own |
| **Password change** | Makes a new data key and re-encrypts the vault and every backup, so the old password stops working |
| **Older vaults** | Vaults from 2.x (PBKDF2-SHA256, 600,000 iterations) open as before and move to Argon2id on first unlock: same data key, new envelope, backups included |
| **Storage** | Atomic writes (temporary file, fsync, rename), so a crash or power cut never leaves a half-written vault |
| **Hostile files** | KDF parameters outside safe bounds (for Argon2id, 19 MiB to 1 GiB of memory) are refused before any work is done, so a crafted file cannot freeze the app or exhaust memory |
| **Network** | None by default. An optional daily check reads the latest version number from the public GitHub API and sends nothing about you or your vault; only the update module may open a connection, and a test enforces it |

</details>

> [!CAUTION]
> The master password and the keys never touch the disk. If you lose both the password and the recovery key, nobody can recover the data, including the author.

The threat model, its limits and how to report a vulnerability are in [SECURITY.md](SECURITY.md).

## Install

1. Open the [latest release](https://github.com/sepehrkhasto/aegis-planner/releases/latest).
2. Download `AegisPlanner-Setup-<version>.exe` and `SHA256SUMS.txt`.
3. Verify the hash (below), then run the installer. Uninstalling never deletes your data unless you ask it to.

Your data lives in `%APPDATA%\AegisPlanner\` (`vault.aegis`, `backups\`, `prefs.json`, `aegis.log`). To keep it somewhere else, such as a USB drive, start the app with `AegisPlanner.exe --data-dir "E:\AegisData"`.

<details>
<summary><b>Windows SmartScreen says “Windows protected your PC”</b></summary>
<br>

The installer is not code-signed. A signing certificate costs money every year, so this free project ships unsigned files, and SmartScreen warns about any new unsigned program that few people have downloaded. On a clean Windows 11 install, Smart App Control can block unsigned programs without a “Run anyway” button; it can be turned off in Windows Security → App & browser control.

The warning means “unknown publisher”, not “malicious”, and you do not have to take anyone's word for it:

- **Check the SHA-256 hash.** Every release lists the hash of each file in `SHA256SUMS.txt` and in its notes. In PowerShell:

  ```powershell
  Get-FileHash .\AegisPlanner-Setup-3.2.0.exe -Algorithm SHA256
  ```

  The printed hash must match the release page exactly. If it differs, do not run the file.
- **See how it was built.** Release files come from a public GitHub Actions workflow, [`release.yml`](.github/workflows/release.yml), straight from the tagged source, and the build log is public.
- **Build it yourself** from source (below).

To continue past SmartScreen: **More info → Run anyway**.

</details>

## Versions

| Channel | Version | Notes |
| --- | --- | --- |
| **Latest** | [**v3.2.0**](https://github.com/sepehrkhasto/aegis-planner/releases/tag/v3.2.0) | The redesign: five themes, rich notes, Argon2id |
| **Previous** | [v2.11.10](https://github.com/sepehrkhasto/aegis-planner/releases/tag/v2.11.10) | The classic look, PBKDF2 |
| **All** | [Every release](https://github.com/sepehrkhasto/aegis-planner/releases) | Each with its installer, a portable zip and SHA-256 sums |

> [!IMPORTANT]
> **Upgrading from 2.x is one way.** Version 3.2 opens an existing vault with the same password and then upgrades its key envelope to Argon2id; after that, 2.11.x cannot open it. Before upgrading, the app pins a backup that older versions can still open (Settings → Backups, «پیش از ارتقای رمزنگاری»). A later password change re-keys that backup too.

## Run from source

Requires Python 3.10 or newer (CI and releases use 3.12).

```bash
git clone https://github.com/sepehrkhasto/aegis-planner.git
cd aegis-planner
python -m venv .venv
.venv\Scripts\activate             # Linux and macOS: source .venv/bin/activate
pip install -r requirements.txt
python run_aegis.py
```

Build the installer with `build_windows.bat`, or follow [docs/BUILD.md](docs/BUILD.md) for the full guide, tests and code signing.

## Tests

```bash
pip install -r requirements-dev.txt
set QT_QPA_PLATFORM=offscreen      # PowerShell: $env:QT_QPA_PLATFORM="offscreen"
python -m pytest tests -q
```

More than a thousand tests cover the cryptography and the vault format (including the Argon2id upgrade of old vaults), corrupted and hostile files, the Jalali calendar, recurrence, every page and dialog across themes and window sizes, and keyboard flows. `tools/` adds a randomized GUI stress test (`chaos_gui.py`), a memory-leak check and a benchmark.

## Design notes

- **Two packages, one direction.** `aegis_desktop/core` (crypto, the vault store, the Jalali calendar, recurrence) has no Qt dependency, and a test enforces it; `aegis_desktop/ui` builds on top. The security-critical code can be read and tested without the interface.
- **The file is the trust boundary.** The vault is treated as untrusted input on every open. KDF parameters are bounds-checked before any derivation runs, and every envelope since 3.2 names its KDF; one without a name is read as the legacy PBKDF2 format, never guessed from its contents.
- **Migrations keep the data key.** Moving a vault from PBKDF2 to Argon2id re-wraps the existing data key rather than re-encrypting the data. With atomic writes, the file on disk is always either the old envelope or the new one, and a pinned backup keeps the old format readable.
- **Verifiable releases.** Installers and portable zips are built by the GitHub Actions workflow from the tagged source, and every file's SHA-256 is published with the release.

## Contributing

Bug reports, translations and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md).

## License

Aegis Planner is free software under the [GNU General Public License v3.0 or later](LICENSE). It uses PyQt6 (GPL v3) and bundles fonts under the SIL Open Font License; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

<br>

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/footer-dark.svg">
  <img src="docs/readme/footer-light.svg" width="480" alt="Aegis Planner, designed and built by Sepehr Khastoo.">
</picture>
</div>
