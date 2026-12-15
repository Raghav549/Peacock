"""Local Ed25519 keyfile manager: 0600 files, no network, no daemons.

A keyfile is a small JSON document:

    {"type": "peacock-ed25519-v1", "keyid": "<16 hex>",
     "public": "<64 hex>", "private": "<64 hex>"}

``private`` is the 32-byte RFC 8032 seed. Files are created with mode
0600 on POSIX systems. Experimental: see SECURITY.md.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
from pathlib import Path

from . import ed25519

KEYFILE_TYPE = "peacock-ed25519-v1"


class KeyError_(ValueError):
    """Keyfile missing, malformed or unsafe."""


def keyid_for(public: bytes) -> str:
    """Stable short identifier for a public key (first 8 bytes of SHA-256)."""

    return hashlib.sha256(public).hexdigest()[:16]


def generate_keyfile(path: str | Path) -> dict:
    """Create a new Ed25519 keyfile at *path* with mode 0600."""

    path = Path(path)
    if path.exists():
        raise KeyError_(f"refusing to overwrite existing keyfile {path}")
    seed = os.urandom(32)
    public = ed25519.public_key(seed)
    document = {
        "type": KEYFILE_TYPE,
        "keyid": keyid_for(public),
        "public": public.hex(),
        "private": seed.hex(),
    }
    payload = json.dumps(document, sort_keys=True, separators=(",", ":")) + "\n"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    mode = 0o600 if sys.platform != "win32" else 0o600
    fd = os.open(path, flags, mode)
    try:
        os.write(fd, payload.encode("utf-8"))
    finally:
        os.close(fd)
    if sys.platform != "win32":
        os.chmod(path, 0o600)
    return document


def load_keyfile(path: str | Path, *, require_private: bool = False) -> dict:
    """Load and validate a keyfile; returns decoded key material."""

    path = Path(path)
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise KeyError_(f"cannot read keyfile {path}: {exc}") from exc
    try:
        document = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise KeyError_(f"keyfile {path} is not valid JSON: {exc}") from exc
    if not isinstance(document, dict) or document.get("type") != KEYFILE_TYPE:
        raise KeyError_(f"keyfile {path} is not a {KEYFILE_TYPE} document")
    try:
        public = bytes.fromhex(document["public"])
        seed = bytes.fromhex(document.get("private", ""))
        keyid = document["keyid"]
    except (KeyError, ValueError) as exc:
        raise KeyError_(f"keyfile {path} is malformed: {exc}") from exc
    if len(public) != 32:
        raise KeyError_(f"keyfile {path} public key must be 32 bytes")
    if require_private and len(seed) != 32:
        raise KeyError_(f"keyfile {path} private seed must be 32 bytes")
    if len(seed) == 32 and ed25519.public_key(seed) != public:
        raise KeyError_(f"keyfile {path} public/private key mismatch")
    expected = keyid_for(public)
    if keyid != expected:
        raise KeyError_(f"keyfile {path} keyid mismatch (expected {expected})")
    if sys.platform != "win32":
        permissions = stat.S_IMODE(path.stat().st_mode)
        if permissions & 0o077:
            raise KeyError_(
                f"keyfile {path} is readable by others (mode {oct(permissions)}); "
                "run chmod 600 on it"
            )
    return {
        "keyid": keyid,
        "public": public,
        "private": seed if len(seed) == 32 else None,
        "path": str(path),
    }
