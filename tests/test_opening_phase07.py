# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 07: the opening language - short doors, the nine-hue seam, the live grid in the focus room, the tour's progress line."""
from __future__ import annotations

from aegis_desktop.ui import moments, sfx
from test_gui import setup_vault, win  # noqa: F401


def test_doors_are_short(win, qtbot, monkeypatch):
    runs = []
    monkeypatch.setattr(moments._Doors, "run", lambda self: runs.append((self.an.duration(), self.opening)))
    moments.unlock_bloom(win.shell)
    moments.vault_born(win.shell, "x")
    snap = win.shell.grab()
    moments.lock_close(win.root, snap)
    assert [d for d, _o in runs] == [700, 1700, 650]
    assert max(d for d, _o in runs) <= 1700


def test_doors_render_every_frame_without_glint(win):
    for opening in (True, False):
        d = moments._Doors(win.shell, 700, opening, None if opening else win.shell.grab())
        for k in (0.0, 0.2, 0.5, 0.8, 1.0):
            d.k = k
            assert not d.grab().isNull()
        d.deleteLater()


def test_soundtrack_is_the_short_film():
    assert sfx.FILM_SECONDS <= 5.0
    assert not hasattr(sfx, "FILM_CUTS") and not hasattr(sfx, "FILM_CLUNK")


def test_focus_room_has_the_live_grid(win, qtbot):
    setup_vault(win)
    win.enter_focus_mode()
    from aegis_desktop.ui.focusmode import FocusMode
    fm = win.findChild(FocusMode)
    assert fm is not None and fm.grid.host is fm
    assert not fm.grab().isNull()
    fm.leave()


def test_tour_progress_line_paints_in_nine_hues(win, qtbot):
    from aegis_desktop.ui.tour import _Bar
    b = _Bar()
    qtbot.addWidget(b)
    b.resize(300, 4)
    b.set(1.0)
    img = b.grab().toImage()
    left, right = img.pixelColor(10, 2), img.pixelColor(290, 2)
    assert left != right


def test_first_launch_full_then_double_speed_and_silent(win, qtbot, monkeypatch):
    win.prefs.pop("overture_seen", None)
    monkeypatch.setattr(sfx, "prepare_film", lambda: None)
    monkeypatch.setattr(sfx, "play_film", lambda: True)
    win.show_overture()
    assert win.overture.speed == 1.0 and win.overture.sound is True
    win.overture.stop()
    win.prefs["overture_seen"] = True
    win.show_overture()
    assert win.overture.speed == 2.0 and win.overture.sound is False
    win.overture.stop()


# ---------------------------------------------------------------------------------- Phase 08: sign-in room, 3.0.0 ---
def test_signin_room_uses_the_new_brand_not_the_particles(win):
    from aegis_desktop.ui.auth import AuthLockup
    a = win.auth
    assert isinstance(a.mark, AuthLockup) and a.hero is a.mark
    a.hero.replay()
    a.mark.flash()
    assert not a.grab().isNull()


def test_lockup_has_the_nine_hue_hairline_and_respects_reduce_motion(win, monkeypatch):
    from aegis_desktop.ui import anim
    from aegis_desktop.ui.auth import AuthLockup
    lk = AuthLockup()
    lk.resize(440, lk.H)
    monkeypatch.setattr(anim, "MOTION", [False])
    lk.show()
    lk.replay()
    assert lk.k == 1.0                                   # nothing animates under Reduce motion
    img = lk.grab().toImage()
    y = int(18 + 76 + 52 + 16 + 1)
    assert img.pixelColor(220 - 50, y) != img.pixelColor(220 + 50, y)


def test_card_has_no_gilt_corners_or_grain():
    import inspect
    from aegis_desktop.ui import landing
    src = inspect.getsource(landing.BorderGlow.paintEvent)
    assert "paint_crest" not in src and "paint_grain" not in src


def test_certificate_is_a_quiet_plate():
    import inspect
    from aegis_desktop.ui import certificate
    assert "_rosette(" not in inspect.getsource(certificate.paint_shell) and "paint_crest" not in inspect.getsource(certificate.paint_frame)


def test_version_three():
    from aegis_desktop import __version__
    from aegis_desktop.ui.whatsnew import CHANGES, notes_for
    assert __version__ == "3.1.0" and len(CHANGES["3.0.0"]) >= 5 and notes_for("3.1.0")


def test_vault_opening_doors_carry_the_grid_and_the_colour_ring(win):
    from aegis_desktop.ui import overture
    d = moments._Doors(win.shell, 700, True, hold=0.12)
    d.resize(1000, 640)
    d.k = 0.12
    a = d.grab().toImage()
    d.k = 0.35                                              # the ring is mid-way: colourful cells appear
    b = d.grab().toImage()
    def chroma(img):
        tot = 0
        for x in range(0, img.width(), 8):
            for y in range(0, img.height(), 8):
                c = img.pixelColor(x, y)
                tot += max(c.red(), c.green(), c.blue()) - min(c.red(), c.green(), c.blue())
        return tot
    assert chroma(b) > chroma(a) + 500
    assert hasattr(overture, "paint_wave") and d.grid.cell == 26
    d.deleteLater()


def test_closing_doors_stay_calm(win):
    d = moments._Doors(win.shell, 650, False, win.shell.grab())
    d.resize(800, 500)
    d.k = 0.3
    assert not d.grab().isNull()
    d.deleteLater()
