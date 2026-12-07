# SPDX-License-Identifier: GPL-3.0-or-later
"""Zero-knowledge primitives, byte-compatible with the Aegis web app (crypto.js).

Key hierarchy:
    master password --Argon2id (64 MiB, t=3, p=4)--> KEK  (never stored)
    random 256-bit DEK, wrapped by KEK with AES-256-GCM (stored)
    vault JSON --AES-256-GCM(DEK)--> ciphertext (stored)

Since 3.2 new key envelopes use Argon2id (RFC 9106, memory-hard: a GPU or ASIC gains little over a laptop).
Envelopes made by earlier versions say ``PBKDF2-SHA256`` and still open; the store re-wraps them with Argon2id
on the first successful unlock. Only the small key envelope changes: the data key and the ciphertext stay the same.

All binary values are base64 strings and AES-GCM output is ``ciphertext||tag`` exactly like WebCrypto. A
``securevault1`` bundle whose envelope is PBKDF2 still opens in the Aegis web app (crypto.js); an Argon2id one
needs an app that knows Argon2id.
"""
from __future__ import annotations

import base64
import json
import os
import re
import unicodedata
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

try:                                                       # cryptography >= 44
    from cryptography.hazmat.primitives.kdf.argon2 import Argon2id as _Argon2id
except ImportError:                                        # pragma: no cover - old wheel: keep PBKDF2 for new vaults too
    _Argon2id = None

PBKDF2_NAME = "PBKDF2-SHA256"
ARGON2_NAME = "Argon2id"
KDF_ITERATIONS = 600_000          # PBKDF2 floor: never lower this to make unlock "faster"
MIN_ACCEPTED_ITERATIONS = 100_000  # refuse PBKDF2 bundles weaker than this
MAX_ACCEPTED_ITERATIONS = 5_000_000  # refuse absurd values from an untrusted file (would freeze the app: DoS)
PIN_ITERATIONS = 150_000

# Argon2id: RFC 9106 second recommended option (64 MiB, 3 passes, 4 lanes); about 0.15 s on a laptop, ~0.5 s on a slow one.
ARGON2_MEMORY_KIB = 64 * 1024
ARGON2_TIME = 3
ARGON2_LANES = 4
ARGON2_MIN_MEMORY_KIB = 19 * 1024           # OWASP floor; anything weaker in a file is refused
ARGON2_MAX_MEMORY_KIB = 1024 * 1024         # 1 GiB: a hostile file must not exhaust memory
ARGON2_TIME_RANGE = (1, 10)
ARGON2_LANES_RANGE = (1, 16)
ARGON2_FIELDS = ("memory", "lanes")         # extra envelope fields an Argon2id envelope carries ("iterations" = passes)

HAS_ARGON2 = _Argon2id is not None
KDF_NAME = ARGON2_NAME if HAS_ARGON2 else PBKDF2_NAME     # what new envelopes use


class WrongPassword(Exception):
    """AES-GCM authentication failed: wrong password / key, or corrupt data."""


def b64e(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def b64d(text: str) -> bytes:
    return base64.b64decode(text)


def _derive(secret: bytes, salt: bytes, iterations: int) -> bytes:
    """PBKDF2-SHA256 (legacy envelopes, PIN)."""
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=iterations)
    return kdf.derive(secret)


def _argon2(secret: bytes, salt: bytes, memory: int, passes: int, lanes: int) -> bytes:
    if _Argon2id is None:
        raise ValueError("Argon2id is not available in this build")
    try:
        return _Argon2id(salt=salt, length=32, iterations=passes, lanes=lanes, memory_cost=memory).derive(secret)
    except MemoryError as exc:                     # a machine that cannot spare the memory: a clear refusal, not a crash
        raise ValueError("not enough memory for the key derivation") from exc


def params_ok(d: dict) -> bool:
    """Are the KDF parameters of an envelope (from a file we did not write) supported and sane?"""
    try:
        kdf, it = d.get("kdf"), d.get("iterations")
        if isinstance(it, bool) or not isinstance(it, int):
            return False
        if kdf == PBKDF2_NAME:
            return MIN_ACCEPTED_ITERATIONS <= it <= MAX_ACCEPTED_ITERATIONS
        if kdf == ARGON2_NAME:
            mem, lanes = d.get("memory"), d.get("lanes")
            if any(isinstance(v, bool) or not isinstance(v, int) for v in (mem, lanes)):
                return False
            return (HAS_ARGON2 and ARGON2_MIN_MEMORY_KIB <= mem <= ARGON2_MAX_MEMORY_KIB
                    and ARGON2_TIME_RANGE[0] <= it <= ARGON2_TIME_RANGE[1]
                    and ARGON2_LANES_RANGE[0] <= lanes <= ARGON2_LANES_RANGE[1] and mem >= 8 * lanes
                    and mem * it >= 2 * ARGON2_MIN_MEMORY_KIB)            # OWASP: 19 MiB needs 2 passes, 46 MiB one
    except (AttributeError, TypeError):
        return False
    return False


def describe(d: dict) -> str:
    """Human-readable KDF line for an envelope (certificate, trust page)."""
    if d.get("kdf") == ARGON2_NAME:
        return f"Argon2id · {int(d.get('memory') or 0) // 1024} MiB · t={d.get('iterations')} · p={d.get('lanes')}"
    return f"PBKDF2-SHA256 · {int(d.get('iterations') or KDF_ITERATIONS):,}"


def _kek_for(secret: bytes, salt: bytes, d: dict) -> bytes:
    if d.get("kdf") == ARGON2_NAME:
        return _argon2(secret, salt, int(d["memory"]), int(d["iterations"]), int(d["lanes"]))
    return _derive(secret, salt, int(d["iterations"]))


def _new_params() -> dict:
    if HAS_ARGON2:
        return {"kdf": ARGON2_NAME, "iterations": ARGON2_TIME, "memory": ARGON2_MEMORY_KIB, "lanes": ARGON2_LANES}
    return {"kdf": PBKDF2_NAME, "iterations": KDF_ITERATIONS}


def _encrypt(key: bytes, plaintext: bytes) -> tuple[str, str]:
    iv = os.urandom(12)
    ct = AESGCM(key).encrypt(iv, plaintext, None)
    return b64e(iv), b64e(ct)


def _decrypt(key: bytes, iv_b64: str, ct_b64: str) -> bytes:
    try:
        return AESGCM(key).decrypt(b64d(iv_b64), b64d(ct_b64), None)
    except (InvalidTag, ValueError) as exc:
        raise WrongPassword() from exc


@dataclass
class KeyMeta:
    """Public (non-secret) key-wrapping parameters stored next to the vault."""
    kdf: str
    iterations: int
    salt: str
    wrappedKey: str
    wrappedKeyIv: str
    memory: int = 0                 # Argon2id only: memory cost in KiB
    lanes: int = 0                  # Argon2id only: parallelism

    def to_dict(self) -> dict:
        d = {
            "kdf": self.kdf, "iterations": self.iterations, "salt": self.salt,
            "wrappedKey": self.wrappedKey, "wrappedKeyIv": self.wrappedKeyIv,
        }
        if self.kdf == ARGON2_NAME:
            d["memory"], d["lanes"] = self.memory, self.lanes
        return d

    @staticmethod
    def from_dict(d: dict) -> "KeyMeta":
        return KeyMeta(d["kdf"], int(d["iterations"]), d["salt"], d["wrappedKey"], d["wrappedKeyIv"],
                       int(d.get("memory") or 0), int(d.get("lanes") or 0))

    @property
    def legacy(self) -> bool:
        """An envelope an older version made (PBKDF2) that should be re-wrapped with Argon2id."""
        return HAS_ARGON2 and self.kdf != ARGON2_NAME


def _wrap(dek: bytes, password: str) -> KeyMeta:
    salt = os.urandom(16)
    p = _new_params()
    kek = _kek_for(password.encode("utf-8"), salt, p)
    iv, ct = _encrypt(kek, dek)
    return KeyMeta(p["kdf"], p["iterations"], b64e(salt), ct, iv, p.get("memory", 0), p.get("lanes", 0))


def create_key_material(password: str, iterations: int | None = None) -> tuple[KeyMeta, bytes]:
    """New vault: returns (meta, dek). ``iterations`` forces a legacy PBKDF2 envelope (tests, compatibility)."""
    dek = os.urandom(32)
    if iterations is not None:
        salt = os.urandom(16)
        iv, ct = _encrypt(_derive(password.encode("utf-8"), salt, iterations), dek)
        return KeyMeta(PBKDF2_NAME, iterations, b64e(salt), ct, iv), dek
    return _wrap(dek, password), dek


_TO_FA = str.maketrans({"\u064A": "\u06CC", "\u0649": "\u06CC", "\u0643": "\u06A9"})   # Arabic yeh/kaf -> Persian
_TO_AR = str.maketrans({"\u06CC": "\u064A", "\u06A9": "\u0643"})                       # Persian yeh/kaf -> Arabic


def password_variants(password: str) -> list[str]:
    """The typed password first, then the same text as other keyboards produce it: Unicode NFC, and Persian vs
    Arabic yeh / kaf (Windows' Arabic and Persian layouts emit different code points for the same key). Exact
    first, so an unaffected password costs nothing extra; a wrong password costs one derivation per variant."""
    out = []
    nfc = unicodedata.normalize("NFC", password)
    for v in (password, nfc, nfc.translate(_TO_FA), nfc.translate(_TO_AR)):
        if v not in out:
            out.append(v)
    return out


def unlock_ex(password: str, meta: KeyMeta) -> tuple[bytes, str]:
    """Return (DEK, the exact password variant that opened it). Raises WrongPassword."""
    d = meta.to_dict()
    if meta.kdf not in (PBKDF2_NAME, ARGON2_NAME):
        raise ValueError("unsupported KDF")
    if not params_ok(d):
        raise ValueError("KDF parameters out of range; refusing to open")
    salt = b64d(meta.salt)
    for pw in password_variants(password):
        kek = _kek_for(pw.encode("utf-8"), salt, d)
        try:
            return _decrypt(kek, meta.wrappedKeyIv, meta.wrappedKey), pw
        except WrongPassword:
            continue
    raise WrongPassword()


def unlock(password: str, meta: KeyMeta) -> bytes:
    """Return the DEK. Raises WrongPassword. Tries the keyboard variants of the password (see password_variants)."""
    return unlock_ex(password, meta)[0]


def rotate(new_password: str) -> tuple[KeyMeta, bytes]:
    """Change master password AND data key: a brand-new random DEK wrapped by the new password. Everything that was
    encrypted with the old DEK must be re-encrypted by the caller."""
    return create_key_material(new_password)


def rewrap(dek: bytes, new_password: str) -> KeyMeta:
    """Only the DEK is re-wrapped (new password, or a legacy envelope upgraded to Argon2id); the vault stays valid."""
    return _wrap(dek, new_password)


def serialize_vault(obj: dict) -> bytes:
    """The plaintext that gets encrypted. Cheap enough to run on the UI thread; sealing it is the slower half."""
    text = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    try:
        return text.encode("utf-8")
    except UnicodeEncodeError:                                   # a lone surrogate (an emoji cut in half) must never make every save fail
        return text.encode("utf-16", "surrogatepass").decode("utf-16", "replace").encode("utf-8")


def seal_vault(dek: bytes, data: bytes) -> tuple[str, str]:
    """Returns (ciphertext_b64, iv_b64) for already-serialised vault bytes."""
    iv, ct = _encrypt(dek, data)
    return ct, iv


def encrypt_vault(dek: bytes, obj: dict) -> tuple[str, str]:
    """Returns (ciphertext_b64, iv_b64)."""
    return seal_vault(dek, serialize_vault(obj))


def decrypt_vault(dek: bytes, iv_b64: str, ct_b64: str) -> dict:
    return json.loads(_decrypt(dek, iv_b64, ct_b64).decode("utf-8"))


# ---- recovery key (Crockford base32, same alphabet/format as the web app) ----
_B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def _to_base32(data: bytes) -> str:
    bits = val = 0
    out = []
    for byte in data:
        val = (val << 8) | byte
        bits += 8
        while bits >= 5:
            out.append(_B32[(val >> (bits - 5)) & 31])
            bits -= 5
        val &= (1 << bits) - 1
    if bits > 0:
        out.append(_B32[(val << (5 - bits)) & 31])
    return "".join(out)


def _from_base32(text: str) -> bytes:
    clean = re.sub(r"[^0-9A-Z]", "", text.upper())
    clean = clean.replace("O", "0").replace("I", "1").replace("L", "1").replace("U", "V")
    bits = val = 0
    out = bytearray()
    for ch in clean:
        idx = _B32.find(ch)
        if idx < 0:
            continue
        val = (val << 5) | idx
        bits += 5
        if bits >= 8:
            out.append((val >> (bits - 8)) & 255)
            bits -= 8
            val &= (1 << bits) - 1
    return bytes(out)


def new_recovery_key() -> str:
    s = _to_base32(os.urandom(20))
    return "AEGIS-" + "-".join(re.findall(r".{1,5}", s))


def wrap_with_recovery(dek: bytes, recovery_key: str) -> dict:
    """The recovery envelope. Since 3.2 it names its KDF; one without ``kdf`` is a legacy PBKDF2 (600k) envelope."""
    salt = os.urandom(16)
    p = _new_params()
    kek = _kek_for(_from_base32(recovery_key), salt, p)
    iv, ct = _encrypt(kek, dek)
    rec = {"salt": b64e(salt), "wrappedKey": ct, "wrappedKeyIv": iv}
    if p["kdf"] == ARGON2_NAME:
        rec.update(p)
    return rec


def _recovery_params(rec: dict) -> dict:
    if "kdf" not in rec:
        return {"kdf": PBKDF2_NAME, "iterations": KDF_ITERATIONS}
    p = {k: rec.get(k) for k in ("kdf", "iterations", *ARGON2_FIELDS)}
    if not params_ok(p):
        raise WrongPassword()
    return p


def _recovery_candidates(recovery_key: str) -> list[str]:
    text = recovery_key.strip()
    out = [text]
    if not re.sub(r"[^A-Za-z0-9]", "", text).upper().startswith("AEGIS"):
        out.append("AEGIS-" + text)
    return out


def unwrap_with_recovery_ex(recovery_key: str, rec: dict) -> tuple[bytes, str]:
    """Like unwrap_with_recovery, also returning the exact key text that worked (typed with or without "AEGIS-")."""
    try:
        salt, iv, wk = b64d(rec["salt"]), rec["wrappedKeyIv"], rec["wrappedKey"]
        p = _recovery_params(rec)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise WrongPassword() from exc
    for cand in _recovery_candidates(recovery_key):
        kek = _kek_for(_from_base32(cand), salt, p)
        try:
            return _decrypt(kek, iv, wk), cand
        except WrongPassword:
            continue
    raise WrongPassword()


def unwrap_with_recovery(recovery_key: str, rec: dict) -> bytes:
    return unwrap_with_recovery_ex(recovery_key, rec)[0]


# ---- password strength (minimal, offline) ----
def password_problems(pw: str) -> list[str]:
    """Return human-readable (Persian) problems; empty list means acceptable."""
    probs = []
    if len(pw) < 10:
        probs.append("رمز باید حداقل ۱۰ کاراکتر باشد.")
    classes = sum(bool(re.search(p, pw)) for p in (r"[a-z]", r"[A-Z]", r"\d", r"[^A-Za-z0-9]"))
    if classes < 2 and len(pw) < 16:
        probs.append("ترکیبی از حروف، عدد یا نماد استفاده کن (یا رمزی بلندتر از ۱۶ کاراکتر).")
    return probs


def wipe(buf) -> None:
    """Best-effort: overwrite a key held in a bytearray. (Immutable ``bytes`` copies made by libraries cannot be
    reached from Python; this shortens how long the live key sits in our own memory, it is not a guarantee.)"""
    if isinstance(buf, bytearray):
        for i in range(len(buf)):
            buf[i] = 0
