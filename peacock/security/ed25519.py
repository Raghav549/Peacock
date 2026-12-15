"""Ed25519 signatures (RFC 8032), pure Python reference implementation.

Adapted from the public-domain reference at ed25519.cr.yp.to (affine
coordinates, intentionally simple and slow). Validated against RFC 8032
§7.1 test vectors. Experimental: see SECURITY.md — not reviewed by an
independent cryptographer.
"""

from __future__ import annotations

import hashlib

_BITS = 256
_Q = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, _Q - 2, _Q)) % _Q
_I = pow(2, (_Q - 1) // 4, _Q)


def _sha512(data: bytes) -> bytes:
    return hashlib.sha512(data).digest()


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, _Q - 2, _Q)
    x = pow(xx, (_Q + 3) // 8, _Q)
    if (x * x - xx) % _Q != 0:
        x = (x * _I) % _Q
    if x % 2 != 0:
        x = _Q - x
    return x


_BY = (4 * pow(5, _Q - 2, _Q)) % _Q
_BX = _xrecover(_BY)
_B = (_BX % _Q, _BY)


def _edwards_add(p: tuple[int, int], q: tuple[int, int]) -> tuple[int, int]:
    x1, y1 = p
    x2, y2 = q
    x3 = (x1 * y2 + x2 * y1) * pow(1 + _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    y3 = (y1 * y2 + x1 * x2) * pow(1 - _D * x1 * x2 * y1 * y2, _Q - 2, _Q)
    return (x3 % _Q, y3 % _Q)


def _scalarmult(p: tuple[int, int], e: int) -> tuple[int, int]:
    if e == 0:
        return (0, 1)
    q = _scalarmult(p, e // 2)
    q = _edwards_add(q, q)
    if e & 1:
        q = _edwards_add(q, p)
    return q


def _encodepoint(p: tuple[int, int]) -> bytes:
    x, y = p
    bits = [(y >> i) & 1 for i in range(_BITS - 1)] + [x & 1]
    return bytes(
        sum(bits[i * 8 + j] << j for j in range(8)) for i in range(_BITS // 8)
    )


def _clamp(h: bytes) -> int:
    a = 2 ** (_BITS - 2) + sum(
        2**i * ((h[i // 8] >> (i % 8)) & 1) for i in range(3, _BITS - 2)
    )
    return a


def public_key(seed: bytes) -> bytes:
    """Derive the 32-byte public key from a 32-byte secret seed."""

    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    h = _sha512(seed)
    return _encodepoint(_scalarmult(_B, _clamp(h)))


def sign(message: bytes, seed: bytes, public: bytes | None = None) -> bytes:
    """Return the 64-byte Ed25519 signature of *message*."""

    if len(seed) != 32:
        raise ValueError("Ed25519 seed must be 32 bytes")
    pk = public if public is not None else public_key(seed)
    h = _sha512(seed)
    a = _clamp(h)
    r = int.from_bytes(_sha512(h[32:64] + message), "little") % _L
    r_point = _encodepoint(_scalarmult(_B, r))
    k = int.from_bytes(_sha512(r_point + pk + message), "little") % _L
    s = (r + k * a) % _L
    return r_point + s.to_bytes(32, "little")


def _decodepoint(data: bytes) -> tuple[int, int]:
    if len(data) != 32:
        raise ValueError("point must be 32 bytes")
    y = sum(2**i * ((data[i // 8] >> (i % 8)) & 1) for i in range(_BITS - 1))
    x = _xrecover(y)
    if (x & 1) != ((data[(_BITS - 1) // 8] >> ((_BITS - 1) % 8)) & 1):
        x = _Q - x
    p = (x, y)
    # On-curve check: -x^2 + y^2 - 1 - d*x^2*y^2 == 0
    if (-x * x + y * y - 1 - _D * x * x * y * y) % _Q != 0:
        raise ValueError("point is not on the curve")
    return p


def verify(signature: bytes, message: bytes, public: bytes) -> bool:
    """Validate a 64-byte signature against *message* and *public* key."""

    if len(signature) != 64 or len(public) != 32:
        return False
    try:
        a_point = _decodepoint(public)
        r_point = _decodepoint(signature[:32])
    except ValueError:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= _L:
        return False  # malleability guard (RFC 8032 §5.1.7)
    k = int.from_bytes(_sha512(signature[:32] + public + message), "little") % _L
    left = _scalarmult(_B, s)
    right = _edwards_add(r_point, _scalarmult(a_point, k))
    return left == right
