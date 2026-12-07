# SPDX-License-Identifier: GPL-3.0-or-later
"""tools/memcheck.py is run on the owner's Windows machine: it (and what it imports) must load without Unix-only modules."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_memcheck_imports_without_unix_only_modules():
    code = ("import os, sys; sys.modules['resource'] = None; os.environ['QT_QPA_PLATFORM'] = 'offscreen'\n"
            f"sys.path[:0] = [{str(ROOT)!r}, {str(ROOT / 'tools')!r}]\n"
            "import bench, memcheck\n"
            "assert bench.cur_mb() >= 0 and callable(memcheck.main) and bench.PW\n")
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
