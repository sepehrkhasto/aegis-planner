# SPDX-License-Identifier: GPL-3.0-or-later
"""3.2: Argon2id key derivation, and the silent upgrade of vaults made with PBKDF2."""
import json
import os

import pytest

from aegis_desktop.core import crypto, logic
from aegis_desktop.core.crypto import KeyMeta, WrongPassword
from aegis_desktop.core.store import VaultError, VaultStore

PW = "correct horse battery 42"


def _legacy_envelope(dek: bytes, password: str) -> dict:
    """Exactly what 3.1 and earlier wrote: PBKDF2-SHA256, 600 000 rounds, no memory/lanes."""
    salt = os.urandom(16)
    iv, ct = crypto._encrypt(crypto._derive(password.encode("utf-8"), salt, 600_000), dek)
    return {"kdf": "PBKDF2-SHA256", "iterations": 600_000, "salt": crypto.b64e(salt), "wrappedKey": ct, "wrappedKeyIv": iv}


def _legacy_recovery(dek: bytes, key: str) -> dict:
    salt = os.urandom(16)
    iv, ct = crypto._encrypt(crypto._derive(crypto._from_base32(key), salt, 600_000), dek)
    return {"salt": crypto.b64e(salt), "wrappedKey": ct, "wrappedKeyIv": iv}


def _make_legacy_vault(tmp_path, password=PW, recovery=None):
    """A vault on disk as an older version left it (with one task and one backup)."""
    s = VaultStore(tmp_path)
    s.create(password)
    s.vault["tasks"].append(logic.new_task("از نسخهٔ قدیم"))
    s.save()
    dek = bytes(s._dek)
    raw = json.loads(s.path.read_text(encoding="utf-8"))
    for k in crypto.ARGON2_FIELDS:
        raw.pop(k, None)
    raw.update(_legacy_envelope(dek, password))
    if recovery:
        raw["recovery"] = _legacy_recovery(dek, recovery)
    s.path.write_text(json.dumps(raw), encoding="utf-8")
    s.lock()
    s._raw = None
    s.snapshot("manual")                                   # a backup that still has the PBKDF2 envelope
    return raw


def test_new_vault_uses_argon2id(tmp_path):
    s = VaultStore(tmp_path); s.create(PW)
    raw = json.loads(s.path.read_text(encoding="utf-8"))
    assert raw["kdf"] == "Argon2id" and raw["memory"] == 64 * 1024 and raw["iterations"] == 3 and raw["lanes"] == 4
    s.lock(); s._raw = None
    s.unlock(PW); assert s.is_unlocked
    s.lock()
    with pytest.raises(WrongPassword):
        s.unlock("wrong wrong wrong")


def test_legacy_vault_opens_and_is_upgraded_once(tmp_path):
    old = _make_legacy_vault(tmp_path)
    s = VaultStore(tmp_path)
    s.unlock(PW)
    assert [t["title"] for t in s.vault["tasks"]] == ["از نسخهٔ قدیم"]
    raw = json.loads(s.path.read_text(encoding="utf-8"))
    assert raw["kdf"] == "Argon2id" and raw["memory"] == 64 * 1024 and raw["salt"] != old["salt"]
    assert crypto.unlock(PW, KeyMeta.from_dict(raw)) == bytes(s._dek)          # same data key, new envelope
    for b in s.list_backups():                                                 # backups got the same envelope
        if "-before-kdf-upgrade" in b.stem:
            continue                                                            # ... except the pinned copy for older versions
        bb = json.loads(b.read_text(encoding="utf-8"))
        assert bb["kdf"] == "Argon2id" and bb["wrappedKey"] == raw["wrappedKey"]
    s.lock(); s._raw = None
    s2 = VaultStore(tmp_path); s2.unlock(PW)
    assert s2.vault["tasks"][0]["title"] == "از نسخهٔ قدیم"


def test_upgrade_failure_never_blocks_unlock(tmp_path, monkeypatch):
    _make_legacy_vault(tmp_path)
    s = VaultStore(tmp_path)
    monkeypatch.setattr(VaultStore, "save", lambda self: (_ for _ in ()).throw(OSError("disk full")))
    s.unlock(PW)
    assert s.is_unlocked and s._load_raw()["kdf"] == "PBKDF2-SHA256"           # still on its old, valid envelope
    assert json.loads(s.path.read_text(encoding="utf-8"))["kdf"] == "PBKDF2-SHA256"
    monkeypatch.undo()
    s.lock(); s._raw = None
    s.unlock(PW)                                                                # tried again next time
    assert json.loads(s.path.read_text(encoding="utf-8"))["kdf"] == "Argon2id"


def test_keyboard_variant_survives_the_upgrade(tmp_path):
    arabic = "رمز عبور بسيار قوي ۴۲"                                            # Arabic yeh, as the Arabic layout types it
    persian = arabic.translate(str.maketrans({"ي": "ی"}))
    _make_legacy_vault(tmp_path, password=arabic)
    s = VaultStore(tmp_path); s.unlock(persian)                                 # typed on the Persian layout
    assert s._load_raw()["kdf"] == "Argon2id"
    for typed in (persian, arabic):
        s.lock(); s._raw = None
        s.unlock(typed); assert s.is_unlocked


def test_legacy_recovery_key_still_works_and_new_one_is_argon2(tmp_path):
    key = crypto.new_recovery_key()
    _make_legacy_vault(tmp_path, recovery=key)
    s = VaultStore(tmp_path)
    s.unlock_with_recovery(key, "a brand new password 77")
    assert s.is_unlocked
    raw = json.loads(s.path.read_text(encoding="utf-8"))
    assert raw["kdf"] == "Argon2id" and raw["recovery"]["kdf"] == "Argon2id"
    s.lock(); s._raw = None
    s.unlock("a brand new password 77")
    s.lock(); s._raw = None
    s.unlock_with_recovery(key, "and another one 88")                          # the same key keeps working
    assert s.is_unlocked


def test_recovery_envelope_with_hostile_params_is_refused():
    dek = os.urandom(32)
    key = crypto.new_recovery_key()
    rec = crypto.wrap_with_recovery(dek, key)
    assert crypto.unwrap_with_recovery(key, rec) == dek
    with pytest.raises(WrongPassword):
        crypto.unwrap_with_recovery(key, {**rec, "memory": 64 * 1024 * 1024})   # 64 GiB: never allocated


@pytest.mark.parametrize("bad", [
    {"memory": 1024},                       # weaker than the floor
    {"memory": 4 * 1024 * 1024},            # 4 GiB: would exhaust memory
    {"iterations": 0}, {"iterations": 50},
    {"lanes": 0}, {"lanes": 64},
    {"memory": True}, {"lanes": "4"},
    {"kdf": "scrypt"},
])
def test_hostile_argon2_bundles_are_rejected(tmp_path, bad):
    s = VaultStore(tmp_path / "a"); s.create(PW)
    out = s.export_bundle(tmp_path / "b.aegis")
    b = json.loads(out.read_text(encoding="utf-8"))
    out.write_text(json.dumps({**b, **bad}), encoding="utf-8")
    with pytest.raises(VaultError):
        VaultStore.read_bundle(out)


def test_export_import_keeps_the_argon2_envelope(tmp_path):
    a = VaultStore(tmp_path / "a"); a.create(PW)
    a.vault["tasks"].append(logic.new_task("صادر شده")); a.save()
    out = a.export_bundle(tmp_path / "x.aegis")
    b = VaultStore.read_bundle(out)
    assert b["kdf"] == "Argon2id" and b["memory"] == 64 * 1024 and b["lanes"] == 4
    c = VaultStore(tmp_path / "c"); c.import_replace(b, PW)
    assert c.vault["tasks"][0]["title"] == "صادر شده"
    raw = json.loads(c.path.read_text(encoding="utf-8"))
    assert raw["kdf"] == "Argon2id" and raw["memory"] == 64 * 1024


def test_legacy_bundle_imports_then_upgrades_on_unlock(tmp_path):
    _make_legacy_vault(tmp_path / "old")
    raw = json.loads(VaultStore(tmp_path / "old").path.read_text(encoding="utf-8"))
    p = tmp_path / "legacy.aegis"; p.write_text(json.dumps(raw), encoding="utf-8")
    b = VaultStore.read_bundle(p)
    assert b["kdf"] == "PBKDF2-SHA256"
    n = VaultStore(tmp_path / "new"); n.import_replace(b, PW)
    assert n._load_raw()["kdf"] == "PBKDF2-SHA256" and "memory" not in n._load_raw()
    n.lock(); n._raw = None
    n.unlock(PW)
    assert n._load_raw()["kdf"] == "Argon2id"


def test_change_password_from_argon2_drops_nothing_stale(tmp_path):
    s = VaultStore(tmp_path); s.create(PW)
    s.change_password("second password 999")
    raw = json.loads(s.path.read_text(encoding="utf-8"))
    assert raw["kdf"] == "Argon2id" and set(crypto.ARGON2_FIELDS) <= set(raw)
    s.lock(); s._raw = None
    s.unlock("second password 999")


def test_describe_and_certificate_line():
    assert crypto.describe({"kdf": "Argon2id", "memory": 65536, "iterations": 3, "lanes": 4}) == "Argon2id · 64 MiB · t=3 · p=4"
    assert crypto.describe({"kdf": "PBKDF2-SHA256", "iterations": 600000}) == "PBKDF2-SHA256 · 600,000"


def test_a_pinned_pbkdf2_backup_is_kept_for_older_versions(tmp_path):
    _make_legacy_vault(tmp_path)
    s = VaultStore(tmp_path); s.unlock(PW)
    pinned = [b for b in s.list_backups() if "-before-kdf-upgrade" in b.stem]
    assert len(pinned) == 1 and pinned[0].stem.endswith("-keep")
    b = json.loads(pinned[0].read_text(encoding="utf-8"))
    assert b["kdf"] == "PBKDF2-SHA256" and "memory" not in b                   # what 3.1 and earlier can open
    dek = crypto.unlock(PW, KeyMeta.from_dict(b))
    assert crypto.decrypt_vault(dek, b["ciphertextIv"], b["ciphertext"])["tasks"][0]["title"] == "از نسخهٔ قدیم"
    assert s.backup_meta(pinned[0])["label"].startswith("پیش از ارتقای رمزنگاری")
    others = [x for x in s.list_backups() if x != pinned[0]]
    assert others and all(json.loads(x.read_text(encoding="utf-8"))["kdf"] == "Argon2id" for x in others)
    s.lock(); s._raw = None; s.unlock(PW)                                       # no second copy on the next unlock
    assert len([b for b in s.list_backups() if "-before-kdf-upgrade" in b.stem]) == 1


def test_a_password_change_rekeys_the_pinned_backup_too(tmp_path):
    _make_legacy_vault(tmp_path)
    s = VaultStore(tmp_path); s.unlock(PW)
    s.change_password("brand new password 55")
    pinned = [b for b in s.list_backups() if "-before-kdf-upgrade" in b.stem][0]
    b = json.loads(pinned.read_text(encoding="utf-8"))
    assert b["kdf"] == "Argon2id"
    with pytest.raises(WrongPassword):
        crypto.unlock(PW, KeyMeta.from_dict(b))                                 # the old password opens nothing any more


def test_postponed_upgrade_does_not_pile_up_pinned_copies(tmp_path, monkeypatch):
    _make_legacy_vault(tmp_path)
    s = VaultStore(tmp_path)
    monkeypatch.setattr(VaultStore, "save", lambda self: (_ for _ in ()).throw(OSError("disk full")))
    s.unlock(PW); s.lock(); s._raw = None
    s.unlock(PW); s.lock(); s._raw = None
    monkeypatch.undo()
    s.unlock(PW)
    assert len([b for b in s.list_backups() if "-before-kdf-upgrade" in b.stem]) == 1


def test_out_of_memory_during_derivation_is_a_clean_refusal(tmp_path, monkeypatch):
    s = VaultStore(tmp_path); s.create(PW); s.lock(); s._raw = None

    class Boom:
        def __init__(self, **_k): pass
        def derive(self, _s): raise MemoryError("no memory")
    monkeypatch.setattr(crypto, "_Argon2id", Boom)
    with pytest.raises(VaultError):
        s.unlock(PW)
