# SPDX-License-Identifier: GPL-3.0-or-later
"""Design review screenshots: every page, in the chosen themes and window sizes, from a throwaway demo vault.

    python tools/design_shots.py OUT_DIR [--themes noir,aegis-light,ivory] [--sizes 1440x900,1100x720]

Runs on any Qt platform (QT_QPA_PLATFORM=offscreen works on a headless machine). Used for before/after comparisons in
docs/design/. Nothing touches a real vault: a temporary data folder is created and deleted.
"""
from __future__ import annotations

import datetime as dt
import shutil
import os
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _settle(app, secs: float = 0.7) -> None:
    end = time.perf_counter() + secs
    while time.perf_counter() < end:
        app.processEvents()
        time.sleep(0.02)


def _trail(grid, x0, y0, x1, y1, n=26):
    """Light a pointer trail on a GridGlow: newest cells full, older ones fading (as it looks mid-move)."""
    c = grid.cell
    for i in range(n):
        t = i / (n - 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t - 60 * (4 * t * (1 - t))
        cx, cy = int(x // c), int(y // c)
        e = 0.15 + 0.85 * t
        for dx, dy, k in ((0, 0, 1.0), (1, 0, .32), (-1, 0, .32), (0, 1, .32), (0, -1, .32)):
            key = (cx + dx, cy + dy)
            grid.cells[key] = max(grid.cells.get(key, 0.0), e * k)


def seed(v: dict) -> None:
    """A believable week: work, study and personal tasks; some done, one overdue; habits, goals, notes, an event."""
    from aegis_desktop.core import jalali, logic
    today = dt.date.today()

    def due(off: int) -> dict:
        return jalali.date_to_due(today + dt.timedelta(days=off))

    rows = [
        ("بازبینی طرح معماری سیستم", "work", "high", 0, "09:00", "10:30", False),
        ("پاسخ به ایمیل‌های مشتریان", "work", "normal", 0, "11:00", "11:30", False),
        ("تمرین فصل ۴ ساختمان داده", "study", "normal", 0, "", "", False),
        ("خرید هدیه‌ی تولد مامان", "personal", "low", 0, "", "", True),
        ("نوشتن گزارش هفتگی", "work", "high", -2, "", "", False),
        ("جلسه با تیم طراحی", "work", "high", 1, "14:00", "15:00", False),
        ("مرور فصل سوم کتاب شبکه", "study", "normal", 2, "", "", False),
        ("تمدید بیمه‌ی ماشین", "personal", "normal", 3, "", "", False),
        ("Review PR #42", "work", "low", 4, "10:00", "", False),
        ("ورزش صبحگاهی", "personal", "normal", -1, "07:00", "", True),
        ("آماده‌کردن ارائه‌ی دانشگاه", "study", "high", 6, "", "", False),
    ]
    for title, cat, pr, off, t0, t1, done in rows:
        t = logic.new_task(title, cat=cat, pr=pr, due=due(off), timeFrom=t0, timeTo=t1, tags=["پروژه"] if cat == "work" else [])
        if done:
            t["done"] = True
            t["doneAt"] = (dt.datetime.now() - dt.timedelta(days=max(0, -off))).astimezone().isoformat()
        v["tasks"].append(t)
    deep = os.environ.get("SHOTS_HISTORY") == "1"            # SHOTS_HISTORY=1: three months of history (year grid visible)
    for name, days in (("مطالعه ۳۰ دقیقه", (0, 1, 2, 4, 5, 6, 8, 9, 10, 12) + (tuple(k for k in range(14, 100) if k % 3 != 0) if deep else ())),
                       ("نوشیدن آب کافی", (0, 1, 3, 4, 7) + (tuple(k for k in range(9, 100) if k % 2 == 0) if deep else ())),
                       ("مدیتیشن", (1, 2, 3) + (tuple(range(20, 70, 5)) if deep else ()))):
        h = logic.new_habit(name)
        for k in days:
            h["log"][(today - dt.timedelta(days=k)).isoformat()] = {"d": 1}
        v["habits"].append(h)
    v["goals"].append(logic.new_goal("انتشار نسخه‌ی اول اپ", ms=[{"text": "طراحی", "done": True}, {"text": "پیاده‌سازی", "done": True},
                                                                  {"text": "تست", "done": False}, {"text": "انتشار", "done": False}]))
    v["goals"].append(logic.new_goal("گرفتن مدرک LPIC-1", ms=[{"text": "آزمون ۱۰۱", "done": False}, {"text": "آزمون ۱۰۲", "done": False}]))
    if os.environ.get("SHOTS_GOALS") == "1":                 # SHOTS_GOALS=1: goals spread over a year (roadmap): running, late, finished, open-ended
        from aegis_desktop.core import jalali as _j
        def _g(title, c0, c1, ms, horizon="year", t_done=0):
            g = logic.new_goal(title, horizon=horizon, ms=[{"text": f"گام {i + 1}", "done": i < ms[0]} for i in range(ms[1])])
            g["createdAt"] = (dt.datetime.now() - dt.timedelta(days=c0)).astimezone().isoformat()
            g["deadline"] = _j.date_to_due(today + dt.timedelta(days=c1)) if c1 is not None else None
            return g
        v["goals"] = [_g("انتشار نسخه‌ی اول اپ", 70, 40, (2, 4), "month"), _g("گرفتن مدرک LPIC-1", 40, 150, (0, 3)),
                      _g("آماده‌سازی پروژه‌ی دانشگاه", 120, -12, (3, 5), "month"), _g("یادگیری DRF", 150, 200, (4, 6), "long"),
                      _g("دوره‌ی شبکه Network+", 10, None, (0, 0), "long"), _g("مرور ساختمان داده", 95, -30, (3, 3), "month")]
    if os.environ.get("SHOTS_TRASH") == "1":                 # SHOTS_TRASH=1: a bin with a few entries of every kind
        now = dt.datetime.now().astimezone()
        v.setdefault("trash", [])
        for kind, item, days in (("task", logic.new_task("پیش‌نویس گزارش قدیمی"), 2), ("note", logic.new_note("ایده‌ی کنار گذاشته"), 9),
                                 ("habit", logic.new_habit("بیدار شدن ساعت ۵"), 24), ("goal", logic.new_goal("یادگیری گیتار"), 27)):
            v["trash"].append({"kind": kind, "item": item, "at": (now - dt.timedelta(days=days)).isoformat()})
    n = logic.new_note("ایده‌های طراحی", "فاصله‌ها یکدست، یک رنگ تأکیدی، حرکت آرام.\n\n• صفحه‌ی امروز\n• تقویم\n• عادت‌ها")
    v["notes"].append(n)
    if os.environ.get("SHOTS_NOTES") in ("1", "2", "3"):     # SHOTS_NOTES=1 (2 = seed only, 3 = seed + open-note shot only): a notebook that looks lived in (folders, tags, checklists)
        rich = [("برنامه‌ی هفته", "کارهای مهم این هفته را اینجا نگه می‌دارم.\n\n- [x] مرور طراحی صفحه‌ی امروز\n- [x] تست پشتیبان‌گیری\n- [ ] نوشتن گزارش پیشرفت\n- [ ] جلسه با تیم\n- [ ] مرتب‌کردن یادداشت‌ها", "کار", ["هفتگی", "مهم"], 0),
                ("جلسه‌ی طراحی", "# خلاصه\nرنگ فقط برای معنا. کارت‌ها ساده‌تر و فاصله‌ها یکدست.\n\n==تصمیم== : نمای سه‌ستونه برای یادداشت‌ها.", "کار", ["جلسه"], 1),
                ("کتاب‌های خواندنی", "• سرگذشت یک ایده\n• ذهن مینیمال\n• طراحی برای انسان", "شخصی", ["کتاب"], 3),
                ("ایده‌ی اپ جدید", "یک برنامه‌ی کوچک برای ثبت لحظه‌ها؛ فقط روی همین دستگاه، رمزنگاری‌شده.", "ایده‌ها", ["ایده", "مهم"], 6),
                ("لیست خرید", "- [ ] نان\n- [ ] میوه\n- [x] شیر\n- [ ] چای", "شخصی", [], 12),
                ("مسیر یادگیری", "LPIC-1 : ۱۰۱ و ۱۰۲\nبعد Network+ و بعد CCNA.", "ایده‌ها", ["یادگیری"], 40)]
        for i, (t, body, folder, tags, ago) in enumerate(rich):
            x = logic.new_note(t, body, folder)
            if tags:
                x["tags"] = tags
            x["updatedAt"] = (dt.datetime.now() - dt.timedelta(days=ago, hours=i)).astimezone().isoformat()
            x["variant"] = ("brand", "green", "blue", "violet", "orange", "teal")[i % 6]
            v["notes"].append(x)


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    out = Path(args[0])
    themes = ["noir", "aegis-light"]
    sizes = [(1440, 900)]
    pages = None
    for i, a in enumerate(args):
        if a == "--themes":
            themes = args[i + 1].split(",")
        if a == "--sizes":
            sizes = [tuple(int(x) for x in s.split("x")) for s in args[i + 1].split(",")]
        if a == "--pages":
            pages = args[i + 1].split(",")
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication
    app = QApplication(sys.argv[:1])
    app.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    from aegis_desktop.core.store import VaultStore
    from aegis_desktop.ui import dialogs, theme
    from aegis_desktop.ui.main_window import MainWindow
    theme.load_font(app)
    dialogs.info = lambda *a, **k: None
    d = Path(tempfile.mkdtemp(prefix="aegis-shots-"))
    try:
        w = MainWindow(VaultStore(d / "data"), app, d / "data" / "prefs.json")
        out.mkdir(parents=True, exist_ok=True)
        w.resize(*sizes[0])
        w.show()
        _settle(app, 0.8)
        for th in themes:
            w.set_pref("palette", th)
            _settle(app, 0.4)
            w.grab().save(str(out / f"{th}_{sizes[0][0]}_auth.png"))
            if os.environ.get("SHOTS_GRID_LIT") == "1":            # the interactive grid with a pointer trail (the cells are set directly)
                from aegis_desktop.ui.grid_glow import GridSurface
                gs = w.auth.findChild(GridSurface)
                if gs is not None:
                    _trail(gs.grid, gs.width() * 0.16, gs.height() * 0.70, gs.width() * 0.30, gs.height() * 0.30)
                    gs.update()
                    _settle(app, 0.05)
                    w.grab().save(str(out / f"{th}_{sizes[0][0]}_auth_lit.png"))
                    gs.grid.cells.clear()
        w.auth.s1.edit.setText("design review password 2026")
        w.auth.s2.edit.setText("design review password 2026")
        w.auth._create()
        _settle(app, 3.5)                                   # the vault-opening ritual has to finish first
        v = w.store.vault
        v["tasks"] = []                                     # replace the welcome checklist with a realistic week
        seed(v)
        w.refresh_all()
        for (W, H) in sizes:
            w.resize(W, H)
            for th in themes:
                w.set_pref("palette", th)
                _settle(app, 0.3)
                for key in (pages or list(w.pages)):
                    w.show_page(key)
                    if key == "goals" and os.environ.get("SHOTS_GOALS_VIEW"):         # SHOTS_GOALS_VIEW=list|road
                        w.pages["goals"].view_sw.set_current(os.environ["SHOTS_GOALS_VIEW"], True)
                    _settle(app, 1.4)
                    w.grab().save(str(out / f"{th}_{W}_{key}.png"))
                    print("saved", th, W, key, flush=True)
                    if key == "notes" and os.environ.get("SHOTS_NOTES") in ("1", "3"):          # the same page with a note open
                        np_ = w.pages["notes"]
                        np_.select_id(next(n["id"] for n in v["notes"] if n.get("title") == "برنامه‌ی هفته"))
                        _settle(app, 1.0)
                        w.grab().save(str(out / f"{th}_{W}_notes_open.png"))
                        print("saved", th, W, "notes open", flush=True)
                        if os.environ.get("SHOTS_NOTES") == "3":
                            continue
                        np_.mode_sw.set_current("grid")
                        np_._set_mode("grid", persist=False)
                        _settle(app, 1.0)
                        w.grab().save(str(out / f"{th}_{W}_notes_grid.png"))
                        print("saved", th, W, "notes grid", flush=True)
                        np_.mode_sw.set_current("list")
                        np_._set_mode("list", persist=False)
                        np_._back()
                    if key == "calendar" and os.environ.get("SHOTS_CAL_VIEWS"):          # month / week / day / agenda / year
                        for vi in os.environ["SHOTS_CAL_VIEWS"].split(","):
                            w.pages["calendar"]._go_view(int(vi))
                            _settle(app, 1.2)
                            w.grab().save(str(out / f"{th}_{W}_calendar_v{vi}.png"))
                            print("saved", th, W, "calendar view", vi, flush=True)
                        w.pages["calendar"]._go_view(0)
        w.store.dirty = False
        w.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
