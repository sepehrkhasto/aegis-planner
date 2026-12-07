# SPDX-License-Identifier: GPL-3.0-or-later
"""The theme switch reveal: a circle of the new theme opening from where it was chosen, edged with lit grid cells."""
import os

from PyQt6 import sip
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QColor, QPixmap
from PyQt6.QtWidgets import QApplication, QWidget

from aegis_desktop.ui import anim, theme_fx
from tests.test_gui import setup_vault, win  # noqa: F401


def _host(qtbot, w=640, h=400):
    host = QWidget(); qtbot.addWidget(host); host.resize(w, h); host.show()
    pm = QPixmap(w, h); pm.fill(QColor("#101014"))
    return host, pm


def test_reveal_grows_paints_and_cleans_up(qtbot):
    host, pm = _host(qtbot)
    fx = theme_fx.reveal(host, pm, QPointF(600, 380), dark=False, ms=120)
    assert fx.isVisible() and fx.geometry() == host.rect()
    radii = []
    for k in (0.0, 0.2, 0.5, 0.8, 1.0):
        fx.k = k
        radii.append(fx.radius())
        assert not fx.grab().isNull()                                   # paints at every stage
    assert radii == sorted(radii) and radii[0] == 0
    assert radii[-1] >= ((600 ** 2 + 380 ** 2) ** 0.5)                   # reaches the far corner
    qtbot.waitUntil(lambda: sip.isdeleted(fx) or (fx.old is None and not fx.isVisible()), timeout=2000)


def test_a_second_switch_replaces_the_running_reveal(qtbot):
    host, pm = _host(qtbot)
    a = theme_fx.reveal(host, pm, QPointF(10, 10), dark=True, ms=5000)
    b = theme_fx.reveal(host, pm, QPointF(300, 200), dark=False, ms=5000)
    assert host._theme_reveal is b and (sip.isdeleted(a) or (a.old is None and not a.isVisible()))
    b.an.stop()


def test_theme_switch_uses_the_reveal(win, qtbot, monkeypatch):  # noqa: F811
    setup_vault(win)
    monkeypatch.setattr(type(win), "_theme_fx_ok", lambda self, shell: True)
    win.set_pref("palette", "aegis-light")
    fx = getattr(win.shell, "_theme_reveal", None)
    assert fx is not None and fx.isVisible() and fx.dark is False
    assert win.shell.rect().contains(fx.c.toPoint())
    if os.environ.get("AEGIS_FX_FRAMES"):                                 # look at it: AEGIS_FX_FRAMES=/tmp/fx pytest -k reveal
        out = os.environ["AEGIS_FX_FRAMES"]; os.makedirs(out, exist_ok=True)
        fx.an.stop()
        for i, k in enumerate([j / 20 for j in range(1, 20)]):
            fx.k = k; fx.show()
            win.shell.grab().save(os.path.join(out, f"frame{i}.png"))
        fx._end()
    qtbot.waitUntil(lambda: sip.isdeleted(fx) or not fx.isVisible(), timeout=3000)
    win.set_pref("palette", "noir")
    assert win.shell._theme_reveal.dark is True


def test_reduce_motion_means_no_reveal(win, monkeypatch):  # noqa: F811
    setup_vault(win)
    old = anim.MOTION[0]
    try:
        anim.MOTION[0] = False
        assert not win._theme_fx_ok(win.shell)
    finally:
        anim.MOTION[0] = old


def test_reveal_opens_from_the_theme_dots_when_the_pointer_is_away(win, monkeypatch):  # noqa: F811
    setup_vault(win)
    from PyQt6.QtGui import QCursor
    from PyQt6.QtCore import QPoint
    monkeypatch.setattr(QCursor, "pos", staticmethod(lambda: QPoint(-5000, -5000)))
    o = win._theme_origin(win.shell)
    assert win.shell.rect().contains(o.toPoint())
    if win.theme_dots.isVisible():
        assert abs(o.x() - win.theme_dots.mapTo(win.shell, win.theme_dots.rect().center()).x()) < 1
