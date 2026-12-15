# Contributing

Bug reports, ideas, translations and code are welcome.

## Before you start

- Search the existing [issues](https://github.com/sepehrkhasto/aegis-planner/issues) first.
- For a larger change, open an issue to discuss it before writing code.
- Security problems are reported privately; see [SECURITY.md](SECURITY.md).
- Never attach a real vault, password or recovery key.

## Development setup

```bash
git clone https://github.com/sepehrkhasto/aegis-planner.git
cd aegis-planner
python -m venv .venv
.venv\Scripts\activate            # Linux and macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python run_aegis.py
```

## Running the tests

```bash
set QT_QPA_PLATFORM=offscreen      # Linux and macOS: export QT_QPA_PLATFORM=offscreen
python -m pytest tests -q
```

Each GUI test creates a real vault with Argon2id (64 MiB), so the full suite takes several minutes. While developing, run a single file, for example `python -m pytest tests/test_updates.py -q`. Every behaviour change or bug fix needs a test.

## Code conventions

- Python 3.10 or newer, type hints on new public functions, `from __future__ import annotations`.
- Every source file starts with `# SPDX-License-Identifier: GPL-3.0-or-later`.
- Comments explain why, not what. Keep them short and in English.
- User-visible text is Persian and lives next to the widget that shows it. The layout is right-to-left, so paint text with the absolute alignments `theme.AL_R` and `theme.AL_L`.
- Use the tokens and helpers in `ui/tokens.py`, `ui/system.py` and `ui/theme.py` instead of hard-coding colours, sizes or fonts.
- `aegis_desktop/core/` must not import Qt, and nothing outside `core/updates.py` may make network requests. Tests enforce both.
- Never log or persist passwords, keys or vault content.
- Lint before pushing: `ruff check aegis_desktop` and `python -m pyflakes aegis_desktop`.

## Pull requests

1. Fork the repository and create a branch (`fix/calendar-drag`, `feat/...`).
2. Keep the change focused on one topic.
3. Add or update tests. For user-visible changes, add an entry to `CHANGELOG.md` and `ui/whatsnew.py`.
4. Make sure the full test suite passes.
5. Describe what changed and why, and link the issue.

By contributing you agree that your contribution is licensed under GPL-3.0-or-later.
