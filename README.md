# Aegis Planner

An offline, encrypted planner for Windows, with a Persian interface and a Jalali calendar. Tasks, notes, habits and goals are stored in one encrypted file on your own computer. There is no account and no server.

![The Today screen](docs/screenshot.png)

## Features

- **Tasks:** categories, priorities, tags, subtasks, time ranges, daily and weekly repeats, links to goals, undo, and a trash that keeps deleted items for 30 days.
- **Calendar:** Jalali month, week, day, agenda and year views, with drag-and-drop editing and printing.
- **Notes:** folders, tags, pinning and a rich editor in which every paragraph keeps its own text direction. Notes can be exported as Markdown or PDF.
- **Kanban board** with a work-in-progress limit, **habits** with streaks, **goals** with milestones, a **focus timer** and **reports**.
- **Quick add:** a field that parses Persian dates and times (for example «فردا ساعت ۱۰ جلسه»), a global hotkey (Ctrl+Alt+Space, optional) and a command palette (Ctrl+K).
- **Backups and transfer:** automatic encrypted backups that can be verified and restored; import and export of the vault file, Markdown notes and iCalendar (`.ics`).
- Five themes, a right-to-left layout throughout, and reduced motion support.

## How the vault is protected

All data is in one file, `vault.aegis`.

- **Key derivation:** Argon2id with 64 MiB of memory, 3 passes and 4 lanes (RFC 9106), and a random salt.
- **Encryption:** AES-256-GCM. A random 256-bit data key encrypts the vault; the master password, and optionally a recovery key, only wrap that key.
- **Password change:** generates a new data key and re-encrypts the vault and its backups.
- **Writes:** atomic (temporary file, `fsync`, rename), so a crash does not leave a half-written vault.
- **Untrusted files:** key-derivation parameters in a vault or backup are bounds-checked before any key is derived.
- **Network:** none by default. An optional daily update check requests the latest release number from the GitHub API. A test checks that no other module opens a connection.
- **Older vaults:** vaults created before 3.2 use PBKDF2-SHA256. They still open, and are converted to Argon2id on the first unlock. The conversion is one-way, so version 2.x cannot open the vault afterwards; the app keeps one backup in the old format before converting.

If you lose both the master password and the recovery key, the data cannot be recovered. The threat model and its limits are in [SECURITY.md](SECURITY.md).

## Installation

1. Download `AegisPlanner-Setup-<version>.exe` and `SHA256SUMS.txt` from the [latest release](https://github.com/sepehrkhasto/aegis-planner/releases/latest).
2. Compare the file's hash with `SHA256SUMS.txt`:

   ```powershell
   Get-FileHash .\AegisPlanner-Setup-<version>.exe -Algorithm SHA256
   ```

3. Run the installer.

The installer is not code-signed, so Windows SmartScreen may show "Windows protected your PC". Release files are built from the tagged source by the workflow in `.github/workflows/release.yml`, which is why the hash check is the way to verify them.

Data is stored in `%APPDATA%\AegisPlanner\`. To use another folder, start the app with `AegisPlanner.exe --data-dir "E:\AegisData"`.

## Running from source

Requires Python 3.10 or newer; CI uses 3.12.

```bash
git clone https://github.com/sepehrkhasto/aegis-planner.git
cd aegis-planner
python -m venv .venv
.venv\Scripts\activate             # Linux and macOS: source .venv/bin/activate
pip install -r requirements.txt
python run_aegis.py
```

Building the installer is described in [docs/BUILD.md](docs/BUILD.md).

## Tests

```bash
pip install -r requirements-dev.txt
set QT_QPA_PLATFORM=offscreen      # PowerShell: $env:QT_QPA_PLATFORM="offscreen"
python -m pytest tests -q
```

The suite has 1,122 test cases. It covers the vault format and cryptography, the Argon2id conversion, key rotation, corrupted and hostile vault files, the Jalali calendar, recurrence, and the GUI pages. Every GUI test creates a real vault, so a full run takes several minutes. The scripts in `tools/` add a randomized GUI stress test, a memory-leak check and a benchmark.

## Project layout

```text
aegis_desktop/
  core/      cryptography, vault storage, domain logic, Jalali calendar, quick-add parser
  ui/        PyQt6 interface
  assets/    fonts and icons
tests/
tools/       QA and maintenance scripts
packaging/   PyInstaller spec and Inno Setup installer
```

`core` does not import Qt; a test enforces this, so the security-critical code can be read and tested without the interface. The vault file is treated as untrusted input every time it is opened.

## Development

The `core` package was written by the author. The user interface was built with AI assistance, from the author's requirements and designs.

## Contributing

Bug reports and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Version history is in [CHANGELOG.md](CHANGELOG.md).

## License

GNU General Public License v3.0 or later, see [LICENSE](LICENSE). The application uses PyQt6 (GPL v3) and bundles fonts under the SIL Open Font License; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
