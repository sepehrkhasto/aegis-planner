# SPDX-License-Identifier: GPL-3.0-or-later
"""Memory check that runs the same on Windows, macOS and Linux, with a REAL event loop.

    python tools/memcheck.py [switches]        (default 300 page switches)

Builds a throw-away vault (1000 tasks, 200 notes), opens the window, switches pages with a short real wait between
switches (so ``deleteLater()`` runs exactly as it does for a user) and changes the theme a few times. Prints the CURRENT
memory and the widget count every 50 switches and ends with PASS / FAIL:

    PASS  = after the warm-up the memory grew by less than LIMIT_MB and the widget count stayed flat.

Run it on the real machine (``memcheck_windows.bat``) and send ``qa_output\\memcheck.txt`` back. It never touches your
own vault: everything lives in a temporary folder.
"""
from __future__ import annotations

import gc
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

LIMIT_MB = 80.0          # growth allowed after warm-up (allocator noise, glyph / icon caches)
LIMIT_WIDGETS = 12


def current_mb() -> float:
    """Resident memory of this process right now, in MB (never the peak)."""
    if sys.platform.startswith("win"):
        import ctypes
        from ctypes import wintypes

        class PMC(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                        ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                        ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                        ("PeakPagefileUsage", ctypes.c_size_t)]

        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.GetCurrentProcess.argtypes = []
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]   # the pseudo-handle is -1:
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL                                              # without argtypes it overflows
        if not psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
            return 0.0
        return pmc.WorkingSetSize / 1048576
    try:
        with open("/proc/self/statm") as fh:
            return int(fh.read().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1048576
    except OSError:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return peak / (1048576 if sys.platform == "darwin" else 1024)


def main() -> int:
    switches = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    had_platform = "QT_QPA_PLATFORM" in os.environ
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from bench import PW, vault                  # (bench forces the offscreen platform when none is set)
    if not had_platform and (sys.platform.startswith(("win", "darwin")) or os.environ.get("DISPLAY")):
        os.environ.pop("QT_QPA_PLATFORM", None)  # a machine with a screen: run in a real window, so the native backing
                                                 # store and the real renderer are part of the measurement
    from aegis_desktop.core.store import VaultStore
    from aegis_desktop.ui import moments, theme
    from aegis_desktop.ui.main_window import MainWindow

    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    theme.load_font(app)
    tmp = Path(tempfile.mkdtemp())
    w = MainWindow(VaultStore(tmp / "ui"), app, tmp / "ui" / "prefs.json")
    w.resize(1280, 800)
    w.show()
    QTest.qWait(300)
    w.auth.s1.edit.setText(PW)
    w.auth.s2.edit.setText(PW)
    w.auth._create()
    QTest.qWait(300)
    for o in w.shell.findChildren(moments._Doors):
        o.hide()
        o.deleteLater()
    w.store.vault = vault(1000, 200)
    w.store.dirty = False
    w.refresh_all()
    keys = list(w.pages)
    lines = [f"platform {sys.platform}, Qt platform {app.platformName()}, pages {len(keys)}"]

    def log(msg: str) -> None:
        print(msg, flush=True)
        lines.append(msg)

    log(f"{sys.version.split()[0]}  switches={switches}")
    for k in keys * 2:                                           # warm-up: build every page, fill the icon / glyph caches
        w.show_page(k)
        QTest.qWait(60)
    QTest.qWait(500)
    gc.collect()
    base, wbase = current_mb(), len(app.allWidgets())
    log(f"warm-up done: {base:.0f} MB, {wbase} widgets")
    log(f"{'switch':>7} {'MB':>7} {'widgets':>8}")
    t0 = time.perf_counter()
    worst = base
    themes = ("aegis-light", "noir", "ivory", "noir")
    for i in range(switches):
        w.show_page(keys[i % len(keys)])
        QTest.qWait(30)
        if i % 75 == 74:
            w.set_pref("palette", themes[(i // 75) % len(themes)])
            QTest.qWait(400)
        if i % 50 == 49:
            cur = current_mb()
            worst = max(worst, cur)
            log(f"{i + 1:>7} {cur:>7.0f} {len(app.allWidgets()):>8}")
    QTest.qWait(1500)
    gc.collect()
    end, wend = current_mb(), len(app.allWidgets())
    grew, wgrew = end - base, wend - wbase
    ok = grew < LIMIT_MB and wgrew <= LIMIT_WIDGETS
    log(f"\nend: {end:.0f} MB ({grew:+.0f} MB vs warm-up, highest sample {worst:.0f}), widgets {wend} ({wgrew:+d}), "
        f"{time.perf_counter() - t0:.0f} s")
    log("PASS" if ok else f"FAIL (limits: +{LIMIT_MB:.0f} MB, +{LIMIT_WIDGETS} widgets)")
    out = Path("qa_output")
    out.mkdir(exist_ok=True)
    (out / "memcheck.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    w.store.dirty = False
    w.close()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
