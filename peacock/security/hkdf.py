"""HKDF-SHA256 (RFC 5869), pure Python.

Experimental: validated against RFC 5869 Appendix A vectors; see
SECURITY.md.
"""

from __future__ import annotations

import hashlib
import hmac


def hkdf_extract(salt: bytes | None, ikm: bytes) -> bytes:
    """Extract a pseudorandom key from *ikm* (and optional *salt*)."""

    if salt is None:
        salt = b"\x00" * hashlib.sha256().digest_size
    return hmac.new(salt, ikm, hashlib.sha256).digest()


def hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    """Expand *prk* into *length* bytes of output keying material."""

    if length < 0 or length > 255 * hashlib.sha256().digest_size:
        raise ValueError("invalid HKDF output length")
    # RFC 5869 section 2.3 requires a PRK of at least HashLen octets.
    if len(prk) < hashlib.sha256().digest_size:
        raise ValueError("HKDF-Expand PRK must be at least 32 bytes")
    if not info:
        info = b""
    okm = b""
    previous = b""
    counter = 0
    while len(okm) < length:
        counter += 1
        previous = hmac.new(prk, previous + info + bytes([counter]), hashlib.sha256).digest()
        okm += previous
    return okm[:length]


def hkdf(ikm: bytes, salt: bytes | None, info: bytes, length: int) -> bytes:
    """RFC 5869 HKDF-Extract then HKDF-Expand with SHA-256."""

    return hkdf_expand(hkdf_extract(salt, ikm), info, length)
