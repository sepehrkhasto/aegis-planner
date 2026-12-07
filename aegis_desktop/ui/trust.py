# SPDX-License-Identifier: GPL-3.0-or-later
"""«اعتماد»: a small live demonstration of what is written and what is stored (Settings, Phase 16).

On the right (reading side) the person types a line; on the left the same line as it would be on disk: the nonce, the
AES-256-GCM ciphertext and the authentication tag, as hex. The demo key is random, made in memory for this widget and
dropped with it - the real vault, its key and its data are never read. A new nonce is used for every keystroke, exactly like
the real thing, so the same sentence never looks the same twice."""
from __future__ import annotations

import os

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QBoxLayout, QLabel, QLineEdit, QSizePolicy, QVBoxLayout, QWidget

from ..core import crypto
from ..core.jalali import fa
from .fx_widgets import _fpal
from .widgets import label

SAMPLE = "جلسهٔ فردا با تیم طراحی، ساعت ۱۰"


def seal(key: bytes, text: str) -> tuple[bytes, bytes, bytes]:
    """(nonce, ciphertext, tag) of ``text`` under ``key`` with a fresh nonce (AES-256-GCM, as the vault does)."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    nonce = os.urandom(12)
    blob = AESGCM(key).encrypt(nonce, text.encode("utf-8"), None)
    return nonce, blob[:-16], blob[-16:]


def _hex(b: bytes, group: int = 2) -> str:
    h = b.hex()
    return " ".join(h[i:i + group * 2] for i in range(0, len(h), group * 2))


class _Arrow(QWidget):
    """The line between the two panes with the cipher's name on it."""

    def __init__(self):
        super().__init__()
        self.setFixedWidth(104)
        self.setMinimumHeight(110)

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cy = self.height() / 2
        rtl = self.isRightToLeft()
        x0, x1 = (self.width() - 6, 6) if rtl else (6, self.width() - 6)
        line = QColor(pal["line"])
        p.setPen(QPen(line, 1.2))
        p.drawLine(QPointF(x0, cy), QPointF(x1, cy))
        d = 6 if x1 > x0 else -6
        p.drawLine(QPointF(x1, cy), QPointF(x1 - d, cy - 5))
        p.drawLine(QPointF(x1, cy), QPointF(x1 - d, cy + 5))
        f = QFont(self.font())
        f.setPointSizeF(max(7.5, f.pointSizeF() - 1.5))
        f.setBold(True)
        p.setFont(f)
        txt = "AES-256-GCM"
        w = p.fontMetrics().horizontalAdvance(txt) + 16
        r = QRectF(self.width() / 2 - w / 2, cy - 12, w, 24)
        fill = QColor(pal["panel2"])
        p.setBrush(fill)
        p.setPen(QPen(QColor(pal["accent"]), 1))
        p.drawRoundedRect(r, 12, 12)
        p.setPen(QColor(pal["acc_text"]))
        p.drawText(r, Qt.AlignmentFlag.AlignCenter, txt)


class _Pane(QWidget):
    """One side of the demonstration: a small caption over a quiet surface."""

    def __init__(self, caption: str, accent: bool = False):
        super().__init__()
        self.accent = accent
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(6)
        self.cap = label(caption, "Muted")
        lay.addWidget(self.cap)
        self.body = lay

    def paintEvent(self, _e) -> None:  # noqa: N802
        pal = _fpal(self)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setBrush(QColor(pal["panel2"]))
        p.setPen(QPen(QColor(pal["line"]), 1))
        p.drawRoundedRect(r, 12, 12)


class TrustDemo(QWidget):
    """Type on one side, see the stored bytes on the other."""

    def __init__(self, store=None):
        super().__init__()
        self.store = store
        self._key = os.urandom(32)                      # a throw-away key: this widget never touches the vault's own
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)
        row = self.row = QBoxLayout(QBoxLayout.Direction.LeftToRight)
        row.setSpacing(0)
        self.plain = _Pane("آنچه می‌نویسی")
        self.edit = QLineEdit(SAMPLE)
        self.edit.setPlaceholderText("هر چیزی بنویس…")
        self.edit.setAccessibleName("متن آزمایشی برای دیدن رمزنگاری")
        self.edit.setMaxLength(120)
        self.plain.body.addWidget(self.edit)
        self.plain.body.addWidget(label("فقط یک نمونه؛ به یادداشت‌ها و داده‌های واقعی‌ات دست نمی‌زند.", "Muted", True))
        self.plain.body.addStretch(1)
        row.addWidget(self.plain, 5)
        self.arrow = _Arrow()
        row.addWidget(self.arrow)
        self.stored = _Pane("آنچه روی دیسک می‌ماند", accent=True)
        self.out = QLabel()
        self.out.setTextFormat(Qt.TextFormat.RichText)
        self.out.setWordWrap(True)
        self.out.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        mono = QFont("Cascadia Mono")
        mono.setStyleHint(QFont.StyleHint.Monospace)
        mono.setPointSizeF(max(8.0, self.font().pointSizeF() - 1))
        self.out.setFont(mono)
        self.out.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.out.setAccessibleName("نمای رمزشدهٔ متن")
        self.stored.body.addWidget(self.out)
        self.stored.body.addStretch(1)
        row.addWidget(self.stored, 6)
        outer.addLayout(row)
        self.facts = QLabel()
        self.facts.setWordWrap(True)
        self.facts.setTextFormat(Qt.TextFormat.PlainText)
        self.facts.setProperty("class", "Muted")
        outer.addWidget(self.facts)
        self.edit.textChanged.connect(self._update)
        self._update()
        self.refresh_facts()

    NARROW = 560

    def resizeEvent(self, e) -> None:  # noqa: N802
        super().resizeEvent(e)
        narrow = self.width() < self.NARROW                 # a narrow settings pane stacks the two sides instead of squeezing them
        want = QBoxLayout.Direction.TopToBottom if narrow else QBoxLayout.Direction.LeftToRight
        if self.row.direction() != want:
            self.row.setDirection(want)
            self.row.setSpacing(8 if narrow else 0)
            self.arrow.setVisible(not narrow)

    def showEvent(self, e) -> None:  # noqa: N802
        super().showEvent(e)
        self.refresh_facts()

    def _update(self, *_a) -> None:
        pal = _fpal(self)
        text = self.edit.text()
        if not text:
            self.out.setText(f'<span style="color:{pal["muted"]}">—</span>')
            return
        nonce, ct, tag = seal(self._key, text)
        self.last = (nonce, ct, tag)
        self.out.setText(
            f'<span style="color:{pal["muted"]}">nonce&nbsp; {_hex(nonce)}</span><br>'
            f'<span style="color:{pal["acc_text"]}">{_hex(ct)}</span><br>'
            f'<span style="color:{pal["ok"]}">tag&nbsp;&nbsp;&nbsp; {_hex(tag)}</span>')

    def refresh_facts(self) -> None:
        disk = ""
        st = self.store
        try:
            if st is not None and st.path.is_file():
                kb = max(1, round(st.path.stat().st_size / 1024))
                disk = f"فایل ولت: {st.path.name} · {fa(kb)} کیلوبایت. "
        except OSError:
            pass
        kdf = "Argon2id، ۶۴ مگابایت حافظه، ۳ دور" if crypto.HAS_ARGON2 else f"{crypto.KDF_NAME}، {fa(f'{crypto.KDF_ITERATIONS:,}')} دور"
        try:
            if st is not None and st.path.is_file() and st._load_raw().get("kdf") != crypto.KDF_NAME:
                kdf += "؛ این ولت با اولین باز شدن به آن ارتقا می‌یابد"
        except Exception:                                  # noqa: BLE001 - a fact line must never break the page
            pass
        self.facts.setText(
            f"{disk}کلید از رمز تو با {kdf} ساخته می‌شود و هرگز ذخیره نمی‌شود. "
            "هر ذخیره یک nonce تازه دارد؛ اگر حتی یک بایت فایل تغییر کند، باز نمی‌شود. همه‌چیز فقط روی همین کامپیوتر است و هیچ اتصال اینترنتی لازم نیست.")
