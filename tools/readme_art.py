# SPDX-License-Identifier: GPL-3.0-or-later
"""The README artwork, generated from the app's own brand: the apex mark, Inter / Vazirmatn, the nine OKLCH hues
and the colour grid. Every word is turned into a vector path through Qt (Persian shaping included), so the art looks
the same on every machine and needs no web font.

    python tools/readme_art.py [OUT_DIR]          (default: docs/brand)

Writes: hero-dark.svg, hero-light.svg (animated: the grid ripples, the ring turns), features-en.svg, features-fa.svg,
security-en.svg, security-fa.svg, divider.svg, and social-preview.png (1280x640, for the repository settings).
Run with QT_QPA_PLATFORM=offscreen on a headless machine.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PyQt6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import (QColor, QFont, QFontDatabase, QFontMetricsF, QGuiApplication, QImage, QPainter,  # noqa: E402
                         QPainterPath)

HUES = (15.0, 55.0, 85.0, 127.0, 160.0, 197.0, 237.0, 268.0, 305.0)   # = ui.semantic.HUES
FONTS = ROOT / "aegis_desktop" / "assets" / "fonts"


# ------------------------------------------------------------------------------------------------ helpers ---
def oklch(l: float, c: float, h: float) -> str:
    from aegis_desktop.ui.semantic import _oklch
    return _oklch(l, c, h).name()


def _load_fonts() -> None:
    for f in ("Inter-Regular", "Inter-Medium", "Inter-SemiBold", "Inter-Bold", "Vazirmatn-400", "Vazirmatn-500",
              "Vazirmatn-600", "Vazirmatn-700"):
        QFontDatabase.addApplicationFont(str(FONTS / f"{f}.ttf"))


def font(fa: bool, px: float, weight: int = 400, spacing: float = 0.0) -> QFont:
    f = QFont("Vazirmatn" if fa else "Inter")
    f.setPixelSize(int(px)) if float(px).is_integer() else f.setPointSizeF(px * 0.75)
    f.setWeight(QFont.Weight(weight))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if spacing:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    f.setKerning(True)
    return f


def _n(v: float) -> str:
    t = f"{v:.1f}".rstrip("0").rstrip(".")
    if t in ("-0", ""):
        t = "0"
    return t.replace("0.", ".", 1) if t.startswith("0.") else t.replace("-0.", "-.", 1)


def path_d(p: QPainterPath) -> str:
    """Relative path commands, one decimal: a word costs a fraction of what absolute coordinates cost."""
    out = []
    cx = cy = 0.0
    i, n = 0, p.elementCount()
    while i < n:
        e = p.elementAt(i)
        x, y = round(e.x, 1), round(e.y, 1)
        if e.type == QPainterPath.ElementType.MoveToElement:
            out.append(f"m{_n(x - cx)} {_n(y - cy)}")
            cx, cy = x, y
        elif e.type == QPainterPath.ElementType.LineToElement:
            out.append(f"l{_n(x - cx)} {_n(y - cy)}")
            cx, cy = x, y
        elif e.type == QPainterPath.ElementType.CurveToElement:
            a, b = p.elementAt(i + 1), p.elementAt(i + 2)
            ax, ay, bx, by = round(a.x, 1), round(a.y, 1), round(b.x, 1), round(b.y, 1)
            out.append(f"c{_n(x - cx)} {_n(y - cy)} {_n(ax - cx)} {_n(ay - cy)} {_n(bx - cx)} {_n(by - cy)}")
            cx, cy = bx, by
            i += 2
        i += 1
    return "".join(out).replace(" -", "-")


def text(s: str, x: float, y: float, f: QFont, fill: str, anchor: str = "start", extra: str = "") -> str:
    """``s`` as one <path>; ``y`` is the baseline, ``anchor`` start/middle/end measured on the advance width."""
    w = QFontMetricsF(f).horizontalAdvance(s)
    if f.letterSpacing():
        w -= f.letterSpacing()                                   # the last letter's tracking is not part of the word
    dx = {"start": 0.0, "middle": -w / 2, "end": -w}[anchor]
    p = QPainterPath()
    if f.family() == "Vazirmatn":
        s = "\u202b" + s + "\u202c"                            # a Persian line is a right-to-left paragraph (Qt lays out LTR)
    p.addText(QPointF(x + dx, y), f, s)
    return f'<path d="{path_d(p)}" fill="{fill}"{extra}/>'


def width(s: str, f: QFont) -> float:
    return QFontMetricsF(f).horizontalAdvance(s)


def wrap(s: str, f: QFont, maxw: float) -> list[str]:
    words, lines, cur = s.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if width(t, f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


_EXTRA = {   # glyphs the app does not need, drawn in the same 24px stroke style
    "key": '<g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
           '<circle cx="8" cy="15" r="4"/><path d="m10.9 12.1 8.6-8.6M16.5 6.5l2.5 2.5M14 9l2 2"/></g>',
}


def icon(name: str, x: float, y: float, size: float, color: str, stroke: float = 1.8) -> str:
    from aegis_desktop.ui.icons import ICONS
    body = {**ICONS, **_EXTRA}[name].replace('stroke-width="1.8"', f'stroke-width="{stroke}"')
    k = size / 24
    return f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.3f})" style="color:{color}" color="{color}">{body}</g>'


def apex(cx: float, cy: float, s: float, ink: str) -> str:
    """The Aegis apex: two strokes meeting at a peak and the still point under it (= ui.brand.paint_apex)."""
    w = max(1.4, s * 0.09)
    r = max(0.9, s * 0.065)
    return (f'<path d="M{cx - s * .30:.1f} {cy + s * .34:.1f}L{cx:.1f} {cy - s * .34:.1f}L{cx + s * .30:.1f} {cy + s * .34:.1f}" '
            f'fill="none" stroke="{ink}" stroke-width="{w:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<circle cx="{cx:.1f}" cy="{cy + s * .12:.1f}" r="{r:.2f}" fill="{ink}"/>')


def grid_lines(x0: float, y0: float, w: float, h: float, cell: int, color: str, opacity: float) -> str:
    d = []
    x = x0 + cell
    while x < x0 + w - 0.5:
        d.append(f"M{x:.0f} {y0:.0f}V{y0 + h:.0f}")
        x += cell
    y = y0 + cell
    while y < y0 + h - 0.5:
        d.append(f"M{x0:.0f} {y:.0f}H{x0 + w:.0f}")
        y += cell
    return f'<path d="{"".join(d)}" stroke="{color}" stroke-opacity="{opacity}" stroke-width="1" fill="none"/>'


def in_round_rect(x: float, y: float, W: float, H: float, R: float, pad: float = 0) -> bool:
    cx = min(max(x, R + pad), W - R - pad)
    cy = min(max(y, R + pad), H - R - pad)
    return (x - cx) ** 2 + (y - cy) ** 2 <= (R - pad) ** 2 or (pad <= x <= W - pad and R <= y <= H - R) \
        or (R <= x <= W - R and pad <= y <= H - pad)


def svg(W: int, H: int, body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{title}"><title>{title}</title>{body}</svg>\n')


# ------------------------------------------------------------------------------------------------ hero ---
def hero(dark: bool) -> str:
    W, H, R, CELL = 1280, 560, 28, 32
    rnd = random.Random(7)
    bg = "#07070a" if dark else "#f6f6f8"
    ink = "#f1f2f6" if dark else "#111217"
    sub = "#8c8e99" if dark else "#62646e"
    body_c = "#b9bbc5" if dark else "#3d3f48"
    L, C = (0.72, 0.19) if dark else (0.70, 0.17)
    c = (W / 2, 232)
    out = [f'<defs>'
           f'<radialGradient id="glow" cx="50%" cy="38%" r="62%"><stop offset="0" stop-color="{oklch(.55, .16, 280) if dark else oklch(.88, .07, 280)}" stop-opacity="{.30 if dark else .55}"/>'
           f'<stop offset="1" stop-color="{bg}" stop-opacity="0"/></radialGradient>'
           f'<radialGradient id="hush" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="{bg}" stop-opacity="{.92 if dark else .9}"/>'
           f'<stop offset=".65" stop-color="{bg}" stop-opacity="{.55 if dark else .5}"/><stop offset="1" stop-color="{bg}" stop-opacity="0"/></radialGradient>'
           f'<radialGradient id="edge" cx="50%" cy="45%" r="75%"><stop offset=".55" stop-color="{bg}" stop-opacity="0"/>'
           f'<stop offset="1" stop-color="{bg}" stop-opacity=".95"/></radialGradient>'
           f'<linearGradient id="word" x1="0" y1="0" x2="1" y2="0">'
           f'<stop offset="0" stop-color="{ink}"/><stop offset=".45" stop-color="{ink}"/>'
           f'<stop offset=".5" stop-color="{oklch(.86, .12, 237) if dark else oklch(.55, .17, 268)}"/>'
           f'<stop offset=".55" stop-color="{ink}"/><stop offset="1" stop-color="{ink}"/>'
           f'<animateTransform attributeName="gradientTransform" type="translate" values="-1 0;1 0;1 0" keyTimes="0;.45;1" dur="7s" repeatCount="indefinite"/>'
           f'</linearGradient>'
           f'<linearGradient id="tile" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{"#1c1d23" if dark else "#ffffff"}"/>'
           f'<stop offset="1" stop-color="{"#0b0b0e" if dark else "#e8eaef"}"/></linearGradient>'
           f'</defs>',
           f'<rect width="{W}" height="{H}" rx="{R}" fill="{bg}"/>',
           f'<rect width="{W}" height="{H}" rx="{R}" fill="url(#glow)"/>',
           grid_lines(0, 0, W, H, CELL, "#ffffff" if dark else "#000000", .055 if dark else .06)]
    # the colour ring: every cell on the ring takes the hue of its direction, and ripples outward (like the opening)
    cells = []
    for gy in range(H // CELL + 1):
        for gx in range(W // CELL + 1):
            px, py = gx * CELL + CELL / 2, gy * CELL + CELL / 2
            if not in_round_rect(px, py, W, H, R, 6):
                continue
            d = math.hypot(px - c[0], (py - c[1]) * 1.25)
            a = 0.0
            for r0, band, amp in ((318, 40, .58), (540, 64, .30)):
                u = (d - r0) / band
                a = max(a, amp * math.exp(-u * u))
            hue = (math.degrees(math.atan2(py - c[1], px - c[0])) + 200) % 360
            if a < 0.08:
                if rnd.random() < 0.035:                                   # a few random cells, like the live grid
                    a, hue = 0.12 + rnd.random() * 0.2, rnd.random() * 360
                else:
                    continue
            col = oklch(L + rnd.uniform(-.04, .04), C + rnd.uniform(-.03, .02), hue)
            a = min(.72, a * (1.0 if dark else .85))
            delay = (d / 520) * 2.2
            lo = a * 0.22
            cells.append(f'<rect x="{gx * CELL + 1}" y="{gy * CELL + 1}" width="{CELL - 1}" height="{CELL - 1}" fill="{col}" opacity="{a:.2f}">'
                         f'<animate attributeName="opacity" values="{a:.2f};{lo:.2f};{a:.2f}" dur="4.4s" begin="{delay:.2f}s" repeatCount="indefinite"/></rect>')
    out.append(f'<g>{"".join(cells)}</g>')
    out.append(f'<rect width="{W}" height="{H}" rx="{R}" fill="url(#edge)"/>')
    out.append(f'<ellipse cx="{W / 2}" cy="300" rx="420" ry="210" fill="url(#hush)"/>')
    # the mark in its glass tile, with a slowly turning ring of the nine hues
    tx, ty, ts = W / 2, 132, 86
    ring = []
    rr = ts * 0.78
    for i, h in enumerate(HUES):
        a0, a1 = math.radians(i * 40 + 3), math.radians((i + 1) * 40 - 3)
        x0, y0 = tx + rr * math.cos(a0), ty + rr * math.sin(a0)
        x1, y1 = tx + rr * math.cos(a1), ty + rr * math.sin(a1)
        ring.append(f'<path d="M{x0:.1f} {y0:.1f}A{rr} {rr} 0 0 1 {x1:.1f} {y1:.1f}" stroke="{oklch(L, C, h)}" stroke-width="2.4" '
                    f'stroke-linecap="round" fill="none"/>')
    out.append(f'<g opacity="{.9 if dark else .85}">{"".join(ring)}<animateTransform attributeName="transform" type="rotate" '
               f'from="0 {tx} {ty}" to="360 {tx} {ty}" dur="36s" repeatCount="indefinite"/></g>')
    out.append(f'<rect x="{tx - ts / 2}" y="{ty - ts / 2}" width="{ts}" height="{ts}" rx="{ts * .26:.1f}" fill="url(#tile)" '
               f'stroke="{"#ffffff" if dark else "#000000"}" stroke-opacity="{.16 if dark else .08}"/>')
    out.append(f'<path d="M{tx - ts / 2 + 18} {ty - ts / 2 + .8}H{tx + ts / 2 - 18}" stroke="#ffffff" stroke-opacity="{.35 if dark else .9}" stroke-width="1"/>')
    out.append(apex(tx, ty, ts * 0.56, "#e9ebf1" if dark else "#1c1d22"))
    # wordmark and lines
    out.append(text("AEGIS", W / 2, 292, font(False, 96, 600, 22), "url(#word)", "middle"))
    out.append(text("PLANNER", W / 2, 330, font(False, 17, 500, 9), sub, "middle"))
    out.append(text("Your plans, encrypted. Offline, Persian-first, on your own computer.", W / 2, 386, font(False, 21, 400), body_c, "middle"))
    out.append(text("برنامه‌ریز شخصی رمزنگاری‌شده، آفلاین و فارسی", W / 2, 424, font(True, 20, 500), sub, "middle"))
    # chips
    chips = (("AES-256-GCM", 160), ("Argon2id", 268), ("Offline", 127), ("Jalali", 55), ("RTL", 197), ("GPL-3.0", 305))
    f = font(False, 14, 500, 0.4)
    ws = [width(t, f) + 40 for t, _ in chips]
    gap = 10
    x = W / 2 - (sum(ws) + gap * (len(ws) - 1)) / 2
    y = 466
    for (t, h), w in zip(chips, ws):
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="32" rx="16" fill="{"#ffffff" if dark else "#000000"}" '
                   f'fill-opacity="{.04 if dark else .035}" stroke="{"#ffffff" if dark else "#000000"}" stroke-opacity="{.10 if dark else .09}"/>')
        out.append(f'<circle cx="{x + 17:.1f}" cy="{y + 16}" r="3.6" fill="{oklch(L, C, h)}"/>')
        out.append(text(t, x + 28, y + 21, f, body_c))
        x += w + gap
    return svg(W, H, "".join(out), "Aegis Planner")


# ------------------------------------------------------------------------------------------------ features ---
FEATURES = (
    ("today", 237, "Your day at a glance", "A calm hero, habit chips and a live timeline of everything due today.",
     "روزت در یک نگاه", "خلاصهٔ آرام روز، عادت‌ها و خط زمانی زندهٔ کارهای امروز."),
    ("tasks", 160, "Tasks in plain Persian", 'Type "فردا ساعت ۱۰ جلسه" and it becomes a task. Subtasks, repeats, undo.',
     "تسک به زبان خودت", "بنویس «فردا ساعت ۱۰ جلسه» و تسک ساخته می‌شود. زیرکار، تکرار و برگرداندن."),
    ("calendar", 55, "A true Jalali calendar", "Month, week, day, agenda and year. Saturday-first weeks, drag to plan.",
     "تقویم شمسی واقعی", "ماه، هفته، روز، برنامه و سال. شروع هفته از شنبه، با کشیدن برنامه بریز."),
    ("kanban", 197, "Kanban that flows", "Smooth drag and drop between lanes, with a work-in-progress limit.",
     "کانبان روان", "کشیدن و رها کردن نرم بین ستون‌ها، با سقف کار در حال انجام."),
    ("notes", 305, "A rich note editor", "Each paragraph keeps its own direction. Checklists, highlights, slash menu.",
     "ویرایشگر غنی یادداشت", "هر پاراگراف جهت خودش را دارد. چک‌لیست، هایلایت و منوی اسلش."),
    ("goals", 15, "Habits and goals", "Streaks, heat-maps, milestones and a roadmap view of where you are heading.",
     "عادت‌ها و اهداف", "زنجیرهٔ روزها، نقشهٔ گرما، مرحله‌ها و نقشهٔ راه اهداف."),
    ("focus", 127, "A quiet focus room", "A Pomodoro timer in a full-screen room that keeps everything else away.",
     "اتاق تمرکز", "تایمر پومودورو در یک اتاق تمام‌صفحه و آرام، دور از هر حواس‌پرتی."),
    ("reports", 268, "Reports in depth", "Charts for every part of your week, and a PDF that never holds task text.",
     "گزارش‌های کامل", "نمودار برای همهٔ بخش‌های هفته، و گزارش PDF بدون متن تسک‌ها."),
)


def features(fa: bool) -> str:
    cols, cw, ch, gap, pad = 4, 290, 214, 16, 24
    W = pad * 2 + cols * cw + (cols - 1) * gap
    H = pad * 2 + 2 * ch + gap
    out = [f'<rect width="{W}" height="{H}" rx="26" fill="#08080b"/>', grid_lines(0, 0, W, H, 32, "#ffffff", .04)]
    tf, bf = font(fa, 19 if fa else 18, 700 if fa else 600), font(fa, 14 if fa else 14, 400)
    for i, (ic, hue, t_en, b_en, t_fa, b_fa) in enumerate(FEATURES):
        col, row = i % cols, i // cols
        if fa:
            col = cols - 1 - col
        x, y = pad + col * (cw + gap), pad + row * (ch + gap)
        accent = oklch(.74, .17, hue)
        out.append(f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="20" fill="#0f1014" stroke="#ffffff" stroke-opacity=".07"/>')
        # a corner of the brand grid in this card's hue
        cx0 = x + 14 if fa else x + cw - 14 - 4 * 13
        for gy in range(4):
            for gx in range(4):
                k = (gx if not fa else 3 - gx) + (3 - gy)
                op = max(0.0, 0.5 - k * 0.09) * (0.6 + 0.4 * ((gx * 7 + gy * 3 + i) % 3) / 2)
                if op > 0.04:
                    out.append(f'<rect x="{cx0 + gx * 13}" y="{y + 14 + gy * 13}" width="11" height="11" rx="2" fill="{accent}" opacity="{op:.2f}"/>')
        ix = x + cw - 18 - 46 if fa else x + 18
        out.append(f'<rect x="{ix}" y="{y + 20}" width="46" height="46" rx="14" fill="{accent}" fill-opacity=".13" stroke="{accent}" stroke-opacity=".35"/>')
        out.append(icon(ic, ix + 11, y + 31, 24, accent))
        title, body = (t_fa, b_fa) if fa else (t_en, b_en)
        tx = x + cw - 20 if fa else x + 20
        anchor = "end" if fa else "start"
        out.append(text(title, tx, y + 104, tf, "#f1f2f6", anchor))
        for j, line in enumerate(wrap(body, bf, cw - 40)[:4]):
            out.append(text(line, tx, y + 134 + j * (25 if fa else 22), bf, "#9a9ca7", anchor))
    return svg(W, H, "".join(out), "ویژگی‌ها" if fa else "Features")


# ------------------------------------------------------------------------------------------------ security ---
def security(fa: bool) -> str:
    W, H = 1280, 420
    nodes_en = (("lock", 305, "Master password", "never stored"), ("shield", 268, "Argon2id", "64 MiB · t=3 · p=4"),
                ("key", 237, "Key-encryption key", "only in memory"), ("database", 197, "Data key", "random 256-bit"),
                ("lock", 160, "AES-256-GCM", "authenticated"), ("backup", 85, "vault.aegis", "one encrypted file"))
    nodes_fa = (("lock", 305, "رمز اصلی", "هرگز ذخیره نمی‌شود"), ("shield", 268, "Argon2id", "۶۴ مگابایت · ۳ دور"),
                ("key", 237, "کلید رمزگذاری کلید", "فقط در حافظه"), ("database", 197, "کلید داده", "تصادفی ۲۵۶ بیتی"),
                ("lock", 160, "AES-256-GCM", "با اصالت‌سنجی"), ("backup", 85, "vault.aegis", "یک فایل رمزنگاری‌شده"))
    nodes = nodes_fa if fa else nodes_en
    n, bw, bh = 6, 172, 112
    gap = (W - 2 * 40 - n * bw) / (n - 1)
    y = 92
    xs = [40 + i * (bw + gap) for i in range(n)]
    if fa:
        xs = xs[::-1]
    out = [f'<defs><linearGradient id="flow" x1="0" x2="1"><stop offset="0" stop-color="{oklch(.72, .17, 305)}"/>'
           f'<stop offset="1" stop-color="{oklch(.78, .15, 85)}"/></linearGradient></defs>',
           f'<rect width="{W}" height="{H}" rx="26" fill="#08080b"/>', grid_lines(0, 0, W, H, 32, "#ffffff", .04)]
    tf = font(fa, 18 if fa else 17, 700 if fa else 600)
    hf = font(fa, 15 if fa else 14, 500)
    sf = font(fa, 13, 400)
    out.append(text("رمزنگاری زیرو‑نالج، قدم به قدم" if fa else "Zero-knowledge, step by step",
                    W - 40 if fa else 40, 56, font(fa, 22 if fa else 21, 700 if fa else 600), "#f1f2f6", "end" if fa else "start"))
    out.append(text("آنچه روی دیسک می‌ماند فقط متن رمزنگاری‌شده است" if fa else "What reaches the disk is ciphertext only",
                    40 if fa else W - 40, 56, sf, "#7d7f8a", "start" if fa else "end"))
    for i, (ic, hue, t, s) in enumerate(nodes):
        x = xs[i]
        acc = oklch(.74, .17, hue)
        hot = ic == "shield"
        out.append(f'<rect x="{x:.1f}" y="{y}" width="{bw}" height="{bh}" rx="18" fill="{acc if hot else "#0f1014"}" '
                   f'fill-opacity="{.10 if hot else 1}" stroke="{acc if hot else "#ffffff"}" stroke-opacity="{.55 if hot else .08}"/>')
        out.append(f'<rect x="{x + bw / 2 - 18:.1f}" y="{y + 14}" width="36" height="36" rx="11" fill="{acc}" fill-opacity=".14"/>')
        out.append(icon(ic, x + bw / 2 - 10, y + 22, 20, acc))
        out.append(text(t, x + bw / 2, y + 76, hf if fa else hf, "#eef0f4", "middle"))
        out.append(text(s, x + bw / 2, y + 97, sf, "#8a8c97", "middle"))
    # connectors with travelling light
    for i in range(n - 1):
        a, b = xs[i], xs[i + 1]
        x0 = a + bw if not fa else a
        x1 = b if not fa else b + bw
        ym = y + bh / 2
        pid = f"c{i}"
        out.append(f'<path id="{pid}" d="M{x0 + 6:.1f} {ym}H{x1 - 6:.1f}" stroke="#ffffff" stroke-opacity=".18" stroke-width="1.4" stroke-dasharray="3 5"/>')
        tip = x1 - 6
        dirn = -1 if fa else 1
        out.append(f'<path d="M{tip - 6 * dirn:.1f} {ym - 4}L{tip:.1f} {ym}L{tip - 6 * dirn:.1f} {ym + 4}" stroke="#ffffff" stroke-opacity=".35" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
        col = oklch(.80, .15, nodes[i + 1][1])
        out.append(f'<circle r="3.2" fill="{col}"><animateMotion dur="2.4s" begin="{i * 0.4:.1f}s" repeatCount="indefinite"><mpath href="#{pid}"/></animateMotion>'
                   f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.15;.85;1" dur="2.4s" begin="{i * 0.4:.1f}s" repeatCount="indefinite"/></circle>')
    # the recovery branch: a second envelope around the same data key
    dek_x = xs[3] + bw / 2
    ry = 248
    rx_box = xs[2] if not fa else xs[2]
    out.append(f'<rect x="{rx_box:.1f}" y="{ry}" width="{bw}" height="74" rx="16" fill="#0f1014" stroke="{oklch(.76, .15, 55)}" stroke-opacity=".45"/>')
    out.append(text("کلید بازیابی" if fa else "Recovery key", rx_box + bw / 2, ry + 32, hf, "#eef0f4", "middle"))
    out.append(text("اختیاری · Argon2id" if fa else "optional · Argon2id", rx_box + bw / 2, ry + 54, sf, "#8a8c97", "middle"))
    sx = rx_box + bw if not fa else rx_box
    out.append(f'<path id="rec" d="M{sx:.1f} {ry + 37}H{dek_x:.1f}V{y + bh + 6}" stroke="{oklch(.76, .15, 55)}" stroke-opacity=".55" stroke-width="1.4" '
               f'stroke-dasharray="3 5" fill="none"/>')
    out.append(f'<path d="M{dek_x - 4:.1f} {y + bh + 12}L{dek_x:.1f} {y + bh + 6}L{dek_x + 4:.1f} {y + bh + 12}" stroke="{oklch(.76, .15, 55)}" stroke-width="1.4" fill="none" stroke-linecap="round"/>')
    out.append(f'<circle r="3" fill="{oklch(.80, .15, 55)}"><animateMotion dur="3s" repeatCount="indefinite"><mpath href="#rec"/></animateMotion></circle>')
    # footnote band
    fy = 346
    out.append(f'<rect x="40" y="{fy}" width="{W - 80}" height="50" rx="14" fill="#ffffff" fill-opacity=".03" stroke="#ffffff" stroke-opacity=".06"/>')
    note = ("ولت‌هایی که با PBKDF2 ساخته شده‌اند در اولین باز شدن بی‌صدا به Argon2id ارتقا می‌یابند: همان کلید داده، پوشش تازه."
            if fa else "Vaults made before 3.2 (PBKDF2-SHA256, 600k rounds) move to Argon2id on their first unlock: same data key, new envelope.")
    out.append(f'<circle cx="{W - 62 if fa else 62}" cy="{fy + 25}" r="4" fill="{oklch(.78, .15, 160)}"/>')
    out.append(text(note, W - 76 if fa else 76, fy + 30, font(fa, 14, 400), "#a9abb5", "end" if fa else "start"))
    return svg(W, H, "".join(out), "مدل امنیتی" if fa else "Security model")


# ------------------------------------------------------------------------------------------------ slim header ---
def slim(title: str, subtitle: str, hue: float, glyph: str) -> str:
    """A short page header for SECURITY / CONTRIBUTING / CHANGELOG: the mark, a title, and a wave of lit cells."""
    W, H, R, CELL = 1280, 200, 24, 32
    rnd = random.Random(int(hue))
    out = [f'<defs><linearGradient id="fade" x1="0" x2="1"><stop offset=".25" stop-color="#07070a" stop-opacity="1"/>'
           f'<stop offset=".62" stop-color="#07070a" stop-opacity="0"/></linearGradient>'
           f'<linearGradient id="tile" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1c1d23"/><stop offset="1" stop-color="#0b0b0e"/></linearGradient></defs>',
           f'<rect width="{W}" height="{H}" rx="{R}" fill="#07070a"/>', grid_lines(0, 0, W, H, CELL, "#ffffff", .05)]
    cells = []
    for gy in range(H // CELL + 1):
        for gx in range(W // CELL + 1):
            px, py = gx * CELL + CELL / 2, gy * CELL + CELL / 2
            if not in_round_rect(px, py, W, H, R, 6):
                continue
            k = (px - 560) / 720
            wave = 0.5 + 0.5 * math.sin(gx * 0.45 + gy * 0.9)
            a = max(0.0, k) * (0.25 + 0.45 * wave) * (0.6 + 0.4 * rnd.random())
            if a < 0.06:
                continue
            h = hue + (px - 900) * 0.12 + rnd.uniform(-14, 14)
            cells.append(f'<rect x="{gx * CELL + 1}" y="{gy * CELL + 1}" width="{CELL - 1}" height="{CELL - 1}" fill="{oklch(.72, .18, h)}" opacity="{min(.7, a):.2f}">'
                         f'<animate attributeName="opacity" values="{min(.7, a):.2f};{a * .3:.2f};{min(.7, a):.2f}" dur="5s" begin="{gx * .08:.2f}s" repeatCount="indefinite"/></rect>')
    out.append("".join(cells))
    out.append(f'<rect width="{W}" height="{H}" rx="{R}" fill="url(#fade)"/>')
    out.append(f'<rect x="48" y="{H / 2 - 36}" width="72" height="72" rx="19" fill="url(#tile)" stroke="#ffffff" stroke-opacity=".15"/>')
    out.append(apex(84, H / 2, 40, "#e9ebf1"))
    out.append(f'<rect x="140" y="{H / 2 - 28}" width="36" height="36" rx="11" fill="{oklch(.74, .17, hue)}" fill-opacity=".14"/>')
    out.append(icon(glyph, 148, H / 2 - 20, 20, oklch(.74, .17, hue)))
    out.append(text(title, 192, H / 2 - 2, font(False, 34, 600, 0.5), "#f1f2f6"))
    out.append(text(subtitle, 142, H / 2 + 38, font(False, 16, 400), "#9a9ca7"))
    return svg(W, H, "".join(out), title)


# ------------------------------------------------------------------------------------------------ divider ---
def divider() -> str:
    W, H = 1280, 10
    stops = "".join(f'<stop offset="{i / 8:.3f}" stop-color="{oklch(.74, .17, h)}"/>' for i, h in enumerate(HUES))
    return svg(W, H, f'<defs><linearGradient id="g" x1="0" x2="1">{stops}</linearGradient>'
                     f'<linearGradient id="f" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                     f'<stop offset=".2" stop-color="#fff" stop-opacity="1"/><stop offset=".8" stop-color="#fff" stop-opacity="1"/>'
                     f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                     f'<mask id="m"><rect width="{W}" height="{H}" fill="url(#f)"/></mask></defs>'
                     f'<g mask="url(#m)"><rect y="4" width="{W}" height="2" rx="1" fill="url(#g)" opacity=".85"/></g>', "")


# ------------------------------------------------------------------------------------------------ raster ---
def social_preview(out: Path) -> None:
    from PyQt6.QtSvg import QSvgRenderer
    from PyQt6.QtCore import QByteArray
    src = hero(True)
    r = QSvgRenderer(QByteArray(src.encode()))
    img = QImage(1280, 640, QImage.Format.Format_ARGB32)
    img.fill(QColor("#07070a"))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r.render(p, QRectF(0, 40, 1280, 560))
    p.end()
    img.save(str(out))


def showcase(shot: Path, out: Path) -> None:
    """The app window floating on the brand grid, lit by the nine hues (2x for crisp README display)."""
    k = 2
    W, H = 1280 * k, 760 * k
    img = QImage(W, H, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    bgp = QPainterPath()
    bgp.addRoundedRect(QRectF(0, 0, W, H), 28 * k, 28 * k)
    p.setClipPath(bgp)
    p.fillRect(img.rect(), QColor("#07070a"))
    from PyQt6.QtGui import QRadialGradient
    for h, cx, cy in ((268, .30, .35), (197, .72, .30), (305, .55, .85), (55, .85, .80)):
        g = QRadialGradient(QPointF(W * cx, H * cy), W * .42)
        col = QColor(oklch(.55, .17, h))
        col.setAlphaF(.32)
        g.setColorAt(0, col)
        col2 = QColor(col)
        col2.setAlphaF(0)
        g.setColorAt(1, col2)
        p.fillRect(img.rect(), g)
    cell = 32 * k
    rnd = random.Random(3)
    for gy in range(H // cell + 1):
        for gx in range(W // cell + 1):
            if rnd.random() < 0.07:
                c = QColor(oklch(.72, .19, rnd.random() * 360))
                c.setAlphaF(.10 + rnd.random() * .22)
                p.fillRect(QRectF(gx * cell + k, gy * cell + k, cell - k, cell - k), c)
    pen = QColor(255, 255, 255, 14)
    p.setPen(pen)
    for x in range(0, W, cell):
        p.drawLine(x, 0, x, H)
    for y in range(0, H, cell):
        p.drawLine(0, y, W, y)
    shot_img = QImage(str(shot))
    sw = int(W * 0.80)
    sh = int(shot_img.height() * sw / shot_img.width())
    sx, sy = (W - sw) // 2, int(54 * k)
    for i in range(24, 0, -1):                                          # a soft shadow
        a = int(5 + (24 - i) * 0.6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, a))
        p.drawRoundedRect(QRectF(sx - i * k, sy - i * k + 14 * k, sw + 2 * i * k, sh + 2 * i * k), (16 + i) * k, (16 + i) * k)
    win = QPainterPath()
    win.addRoundedRect(QRectF(sx, sy, sw, sh), 14 * k, 14 * k)
    p.save()
    p.setClipPath(win)
    p.drawImage(QRectF(sx, sy, sw, sh), shot_img)
    p.restore()
    p.setPen(QColor(255, 255, 255, 40))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(sx, sy, sw, sh), 14 * k, 14 * k)
    p.end()
    img.save(str(out))


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "brand"
    out.mkdir(parents=True, exist_ok=True)
    app = QGuiApplication(sys.argv[:1])  # noqa: F841
    _load_fonts()
    files = {"hero-dark.svg": hero(True), "hero-light.svg": hero(False), "features-en.svg": features(False),
             "features-fa.svg": features(True), "security-en.svg": security(False), "security-fa.svg": security(True),
             "divider.svg": divider(),
             "head-security.svg": slim("Security", "Threat model, cryptography and how to report a vulnerability", 160, "shield"),
             "head-contributing.svg": slim("Contributing", "Bugs, translations and pull requests: how to help Aegis Planner", 237, "plus"),
             "head-changelog.svg": slim("Changelog", "Every release of Aegis Planner, newest first", 305, "notes")}
    for name, s in files.items():
        (out / name).write_text(s, encoding="utf-8")
        print(f"{name}: {len(s) // 1024} KB")
    social_preview(out / "social-preview.png")
    shot = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    if shot and shot.is_file():
        showcase(shot, out / "showcase.png")
        print("showcase.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
