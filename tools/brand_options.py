"""Brand options board (Phase 05.5): three marks, three wordmarks, three seals - dark (Noir) and light (Porcelain)."""
import os, sys, math
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QColor, QFont, QFontDatabase, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                         QRadialGradient)
app = QGuiApplication([])
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "aegis_desktop", "assets", "fonts") + os.sep
for f in ("Inter-Regular.ttf", "Inter-Medium.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf", "Vazirmatn-400.ttf", "Vazirmatn-500.ttf", "Vazirmatn-600.ttf", "Vazirmatn-700.ttf"):
    QFontDatabase.addApplicationFont(A + f)
from aegis_desktop.ui.themes_data import THEMES
NOIR, PORC = THEMES["noir"]["pal"], THEMES["aegis-light"]["pal"]

def F(fam, px, w=QFont.Weight.Normal, track=0.0):
    f = QFont(fam); f.setPixelSize(int(px)); f.setWeight(w)
    if track: f.setLetterSpacing(QFont.SpacingType.PercentageSpacing, 100 + track)
    return f

# ---------------------------------------------------------------------------------------------- marks ---
def shield_path(c: QPointF, s: float) -> QPainterPath:
    """A calm shield: flat top with rounded shoulders, straight sides, one soft point."""
    w, h = s * 0.78, s * 0.92
    x0, y0 = c.x() - w / 2, c.y() - h / 2
    r = w * 0.16
    p = QPainterPath()
    p.moveTo(x0 + r, y0)
    p.lineTo(x0 + w - r, y0)
    p.quadTo(x0 + w, y0, x0 + w, y0 + r)
    p.lineTo(x0 + w, y0 + h * 0.46)
    p.cubicTo(x0 + w, y0 + h * 0.78, x0 + w * 0.70, y0 + h * 0.92, c.x(), y0 + h)
    p.cubicTo(x0 + w * 0.30, y0 + h * 0.92, x0, y0 + h * 0.78, x0, y0 + h * 0.46)
    p.lineTo(x0, y0 + r)
    p.quadTo(x0, y0, x0 + r, y0)
    p.closeSubpath()
    return p

def mark_shield(p, c, s, ink):
    """1 · Monoline shield with a keyline: the vault, drawn with one line."""
    pen = QPen(ink, max(1.6, s * 0.06), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(shield_path(c, s))
    p.drawLine(QPointF(c.x(), c.y() - s * 0.20), QPointF(c.x(), c.y() + s * 0.16))
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(ink)
    p.drawEllipse(QPointF(c.x(), c.y() - s * 0.20), s * 0.055, s * 0.055)

def mark_apex(p, c, s, ink):
    """2 · Apex: two strokes meet at a peak (an A without its bar, a shield's point turned up); the bar becomes one still point."""
    pen = QPen(ink, max(1.8, s * 0.09), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
    top = QPointF(c.x(), c.y() - s * 0.34)
    p.drawPolyline([QPointF(c.x() - s * 0.30, c.y() + s * 0.34), top, QPointF(c.x() + s * 0.30, c.y() + s * 0.34)])
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(ink)
    p.drawEllipse(QPointF(c.x(), c.y() + s * 0.12), s * 0.065, s * 0.065)

def mark_dial(p, c, s, ink):
    """3 · Keyhole: one continuous outline - a round head on a tapered stem; the lock itself, nothing else."""
    pen = QPen(ink, max(1.6, s * 0.075), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
    r = s * 0.21
    hc = QPointF(c.x(), c.y() - s * 0.12)
    ang = math.degrees(math.asin(0.55))
    path = QPainterPath()
    start = QPointF(hc.x() - r * 0.55, hc.y() + r * math.cos(math.radians(ang)))
    path.moveTo(start)
    path.arcTo(QRectF(hc.x() - r, hc.y() - r, 2 * r, 2 * r), -90 - ang, -(360 - 2 * ang))
    path.lineTo(QPointF(c.x() + s * 0.17, c.y() + s * 0.36))
    path.lineTo(QPointF(c.x() - s * 0.17, c.y() + s * 0.36))
    path.closeSubpath()
    p.drawPath(path)

MARKS = [("۱ · سپر تک‌خط", mark_shield), ("۲ · قله", mark_apex), ("۳ · سوراخ کلید", mark_dial)]

def app_icon(p, rect, fn, dark=True):
    rad = rect.width() * 0.26
    path = QPainterPath(); path.addRoundedRect(rect, rad, rad)
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    g.setColorAt(0, QColor("#1a1b20") if dark else QColor("#ffffff")); g.setColorAt(1, QColor("#0b0b0e") if dark else QColor("#eceef1"))
    p.fillPath(path, g)
    p.setPen(QPen(QColor(255, 255, 255, 40) if dark else QColor(0, 0, 0, 22), 1)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawPath(path)
    fn(p, rect.center(), rect.width() * 0.56, QColor("#e6e8ee") if dark else QColor("#1f2025"))

# ------------------------------------------------------------------------------------------- wordmarks ---
def wm_lower(p, x, y, ink, accent, px=30):
    p.setFont(F("Inter", px, QFont.Weight.DemiBold, -3)); p.setPen(ink); p.drawText(QPointF(x, y), "aegis")

def wm_wide(p, x, y, ink, accent, px=24):
    p.setFont(F("Inter", px, QFont.Weight.Medium, 34)); p.setPen(ink); p.drawText(QPointF(x, y), "AEGIS")

def wm_term(p, x, y, ink, accent, px=28):
    f = F("Inter", px, QFont.Weight.Medium, -1); p.setFont(f)
    from PyQt6.QtGui import QFontMetricsF
    fm = QFontMetricsF(f)
    p.setPen(QColor(accent)); p.drawText(QPointF(x, y), "›")
    x2 = x + fm.horizontalAdvance("› ")
    p.setPen(ink); p.drawText(QPointF(x2, y), "aegis")
    cx = x2 + fm.horizontalAdvance("aegis") + px * 0.12
    p.fillRect(QRectF(cx, y - px * 0.74, px * 0.42, px * 0.86), QColor(accent))

WORDS = [("الف · aegis  (Inter SemiBold، فشرده)", wm_lower), ("ب · AEGIS  (Inter Medium، باز)", wm_wide), ("ج · › aegis▍  (حال‌وهوای ترمینال)", wm_term)]

# ---------------------------------------------------------------------------------------------- seals ---
def seal_ring(p, c, r, pal):
    acc = QColor(pal["accent"])
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(acc, 2.0)); p.drawEllipse(c, r, r)
    p.setPen(QPen(acc, 1.0)); p.drawEllipse(c, r - 6, r - 6)
    p.setPen(QPen(acc, 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline([QPointF(c.x() - r * .30, c.y() - r * .02), QPointF(c.x() - r * .08, c.y() + r * .22), QPointF(c.x() + r * .32, c.y() - r * .22)])
    p.setFont(F("Vazirmatn", r * .20, QFont.Weight.DemiBold)); p.setPen(QColor(pal["muted"]))
    p.drawText(QRectF(c.x() - r * 1.4, c.y() + r + 8, r * 2.8, r * .4), Qt.AlignmentFlag.AlignCenter, "۱۵ آذر · روز کامل شد")

def seal_mark(p, c, r, pal):
    acc = QColor(pal["accent"])
    path = shield_path(c, r * 2.0)
    p.setPen(Qt.PenStyle.NoPen); p.setBrush(acc); p.drawPath(path)
    ink = QColor(pal["ink"])
    p.setPen(QPen(ink, 3.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline([QPointF(c.x() - r * .32, c.y()), QPointF(c.x() - r * .08, c.y() + r * .25), QPointF(c.x() + r * .34, c.y() - r * .22)])
    p.setFont(F("Vazirmatn", r * .20, QFont.Weight.DemiBold)); p.setPen(QColor(pal["muted"]))
    p.drawText(QRectF(c.x() - r * 1.4, c.y() + r + 8, r * 2.8, r * .4), Qt.AlignmentFlag.AlignCenter, "۱۵ آذر · مهر شد")

def seal_week(p, c, r, pal):
    acc = QColor(pal["accent"])
    for i in range(7):
        a = math.radians(-90 + i * 360 / 7)
        q = QPointF(c.x() + math.cos(a) * r, c.y() + math.sin(a) * r)
        done = i <= 4
        p.setPen(Qt.PenStyle.NoPen if done else QPen(QColor(pal["muted"]), 1.4))
        p.setBrush(acc if done else Qt.BrushStyle.NoBrush)
        p.drawEllipse(q, 7 if i == 4 else 5.5, 7 if i == 4 else 5.5)
    p.setPen(QPen(acc, 3.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.drawPolyline([QPointF(c.x() - r * .30, c.y()), QPointF(c.x() - r * .08, c.y() + r * .22), QPointF(c.x() + r * .32, c.y() - r * .22)])
    p.setFont(F("Vazirmatn", r * .20, QFont.Weight.DemiBold)); p.setPen(QColor(pal["muted"]))
    p.drawText(QRectF(c.x() - r * 1.4, c.y() + r + 14, r * 2.8, r * .4), Qt.AlignmentFlag.AlignCenter, "پنجمین روز کامل این هفته")

SEALS = [("I · حلقه‌ی دوخطی", seal_ring), ("II · مهر نشان", seal_mark), ("III · حلقه‌ی هفته", seal_week)]

# ------------------------------------------------------------------------------------------------ board ---
def board(path, pal, dark):
    W, H = 1680, 1180
    img = QImage(W, H, QImage.Format.Format_ARGB32); img.fill(QColor(pal["bg"]))
    p = QPainter(img); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    ink, muted, line, acc = QColor(pal["text"]), QColor(pal["muted"]), QColor(pal["line"]), QColor(pal["accent"])
    p.setPen(ink); p.setFont(F("Vazirmatn", 30, QFont.Weight.DemiBold))
    p.drawText(QRectF(0, 26, W - 60, 44), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "گزینه‌های برند Aegis · " + ("تیره (Noir)" if dark else "روشن (Porcelain)"))
    p.setPen(muted); p.setFont(F("Vazirmatn", 17))
    p.drawText(QRectF(0, 70, W - 60, 30), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "یک نشان، یک نوشته و یک مهر انتخاب کن — می‌شود ترکیب کرد (مثلاً ۱ + ج + III)")
    colw = (W - 120) / 3
    def col_x(i):  # RTL: option 1 on the right
        return W - 60 - (i + 1) * colw
    # row 1: marks as app icons + small sizes
    y0 = 130
    p.setPen(muted); p.setFont(F("Vazirmatn", 18, QFont.Weight.DemiBold))
    p.drawText(QRectF(0, y0, W - 60, 28), Qt.AlignmentFlag.AlignRight, "نشان (لوگو) — آیکون برنامه در ۱۲۸، ۴۸ و ۱۶ پیکسل")
    for i, (name, fn) in enumerate(MARKS):
        x = col_x(i)
        card = QRectF(x + 10, y0 + 40, colw - 20, 300)
        p.setPen(QPen(line, 1)); p.setBrush(QColor(pal["panel"])); p.drawRoundedRect(card, 18, 18)
        app_icon(p, QRectF(card.center().x() - 64 - 40, card.top() + 40, 128, 128), fn, dark)
        app_icon(p, QRectF(card.center().x() + 60, card.top() + 60, 48, 48), fn, dark)
        app_icon(p, QRectF(card.center().x() + 76, card.top() + 128, 16, 16), fn, dark)
        p.setPen(ink); p.setFont(F("Vazirmatn", 20, QFont.Weight.DemiBold))
        p.drawText(QRectF(card.left(), card.top() + 200, card.width(), 34), Qt.AlignmentFlag.AlignCenter, name)
        p.setPen(muted); p.setFont(F("Vazirmatn", 15))
        desc = {0: "گاوصندوق، با یک خط", 1: "حرف A بدون خط میانی و یک نقطه‌ی ساکن", 2: "خود قفل؛ یک خط پیوسته"}[i]
        p.drawText(QRectF(card.left(), card.top() + 236, card.width(), 30), Qt.AlignmentFlag.AlignCenter, desc)
    # row 2: wordmarks, as sidebar lockups with mark 1/2/3
    y1 = y0 + 380
    p.setPen(muted); p.setFont(F("Vazirmatn", 18, QFont.Weight.DemiBold))
    p.drawText(QRectF(0, y1, W - 60, 28), Qt.AlignmentFlag.AlignRight, "نوشته‌ی Aegis — با فونت مینیمال Inter (همراه برنامه، مجوز آزاد)")
    for i, (name, fn) in enumerate(WORDS):
        x = col_x(i)
        card = QRectF(x + 10, y1 + 40, colw - 20, 230)
        p.setPen(QPen(line, 1)); p.setBrush(QColor(pal["panel"])); p.drawRoundedRect(card, 18, 18)
        MARKS[i][1](p, QPointF(card.left() + 74, card.top() + 74), 46, ink)
        fn(p, card.left() + 118, card.top() + 86, ink, acc)
        # sidebar-size lockup
        MARKS[i][1](p, QPointF(card.left() + 54, card.top() + 150), 24, ink)
        fn(p, card.left() + 78, card.top() + 158, ink, acc, px=17 if i != 1 else 14)
        p.setPen(muted); p.setFont(F("Vazirmatn", 15))
        p.drawText(QRectF(card.left(), card.top() + 186, card.width() - 20, 30), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, name)
    # row 3: seals
    y2 = y1 + 310
    p.setPen(muted); p.setFont(F("Vazirmatn", 18, QFont.Weight.DemiBold))
    p.drawText(QRectF(0, y2, W - 60, 28), Qt.AlignmentFlag.AlignRight, "مهر پایان روز — جای مهر طلایی فعلی، حدود یک ثانیه")
    for i, (name, fn) in enumerate(SEALS):
        x = col_x(i)
        card = QRectF(x + 10, y2 + 40, colw - 20, 260)
        p.setPen(QPen(line, 1)); p.setBrush(QColor(pal["panel"])); p.drawRoundedRect(card, 18, 18)
        fn(p, QPointF(card.center().x(), card.top() + 100), 58, pal)
        p.setPen(ink); p.setFont(F("Vazirmatn", 18, QFont.Weight.DemiBold))
        p.drawText(QRectF(card.left(), card.top() + 212, card.width(), 32), Qt.AlignmentFlag.AlignCenter, name)
    p.end()
    img.save(path)

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
board(os.path.join(OUT, "brand_options_noir.png"), NOIR, True)
board(os.path.join(OUT, "brand_options_porcelain.png"), PORC, False)
print("ok")
