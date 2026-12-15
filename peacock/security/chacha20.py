"""ChaCha20 and ChaCha20-Poly1305 AEAD (RFC 8439), pure Python.

Experimental: validated against RFC 8439 test vectors, but not reviewed
by an independent cryptographer. See SECURITY.md before relying on it.
"""

from __future__ import annotations

import hmac
import struct

_MASK32 = 0xFFFFFFFF
_BLOCK = 64


def _rotl(value: int, bits: int) -> int:
    return ((value << bits) | (value >> (32 - bits))) & _MASK32


def _quarter_round(state: list[int], a: int, b: int, c: int, d: int) -> None:
    state[a] = (state[a] + state[b]) & _MASK32
    state[d] ^= state[a]
    state[d] = _rotl(state[d], 16)
    state[c] = (state[c] + state[d]) & _MASK32
    state[b] ^= state[c]
    state[b] = _rotl(state[b], 12)
    state[a] = (state[a] + state[b]) & _MASK32
    state[d] ^= state[a]
    state[d] = _rotl(state[d], 8)
    state[c] = (state[c] + state[d]) & _MASK32
    state[b] ^= state[c]
    state[b] = _rotl(state[b], 7)


def chacha20_block(key: bytes, counter: int, nonce: bytes) -> bytes:
    """Return the 64-byte ChaCha20 block for *key* (32), *nonce* (12), counter."""

    if len(key) != 32:
        raise ValueError("ChaCha20 key must be 32 bytes")
    if len(nonce) != 12:
        raise ValueError("ChaCha20 nonce must be 12 bytes")
    state = list(struct.unpack("<4I", b"expand 32-byte k"))
    state += list(struct.unpack("<8I", key))
    state.append(counter & _MASK32)
    state += list(struct.unpack("<3I", nonce))
    working = state[:]
    for _ in range(10):
        _quarter_round(working, 0, 4, 8, 12)
        _quarter_round(working, 1, 5, 9, 13)
        _quarter_round(working, 2, 6, 10, 14)
        _quarter_round(working, 3, 7, 11, 15)
        _quarter_round(working, 0, 5, 10, 15)
        _quarter_round(working, 1, 6, 11, 12)
        _quarter_round(working, 2, 7, 8, 13)
        _quarter_round(working, 3, 4, 9, 14)
    return struct.pack(
        "<16I", *[((working[i] + state[i]) & _MASK32) for i in range(16)]
    )


def chacha20_xor(key: bytes, counter: int, nonce: bytes, data: bytes) -> bytes:
    """XOR *data* with the ChaCha20 keystream starting at *counter*."""

    out = bytearray(len(data))
    for index, start in enumerate(range(0, len(data), _BLOCK)):
        block = chacha20_block(key, (counter + index) & _MASK32, nonce)
        chunk = data[start : start + _BLOCK]
        for i, byte in enumerate(chunk):
            out[start + i] = byte ^ block[i]
    return bytes(out)


def poly1305_mac(key: bytes, message: bytes) -> bytes:
    """Poly1305 one-time authenticator (RFC 8439 §2.5)."""

    if len(key) != 32:
        raise ValueError("Poly1305 key must be 32 bytes")
    r = int.from_bytes(key[:16], "little") & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(key[16:], "little")
    p = (1 << 130) - 5
    accumulator = 0
    for start in range(0, len(message), 16):
        block = message[start : start + 16]
        n = int.from_bytes(block + b"\x01", "little")
        accumulator = ((accumulator + n) * r) % p
    accumulator = (accumulator + s) & ((1 << 128) - 1)
    return accumulator.to_bytes(16, "little")


def _pad16(data: bytes) -> bytes:
    remainder = len(data) % 16
    return data if remainder == 0 else data + b"\x00" * (16 - remainder)


def aead_encrypt(key: bytes, nonce: bytes, plaintext: bytes, aad: bytes) -> tuple[bytes, bytes]:
    """ChaCha20-Poly1305 AEAD encryption; returns (ciphertext, tag)."""

    if len(nonce) != 12:
        raise ValueError("AEAD nonce must be 12 bytes")
    poly_key = chacha20_block(key, 0, nonce)[:32]
    ciphertext = chacha20_xor(key, 1, nonce, plaintext)
    mac_data = (
        _pad16(aad)
        + _pad16(ciphertext)
        + struct.pack("<Q", len(aad))
        + struct.pack("<Q", len(ciphertext))
    )
    tag = poly1305_mac(poly_key, mac_data)
    return ciphertext, tag


def aead_decrypt(key: bytes, nonce: bytes, aad: bytes, ciphertext: bytes, tag: bytes) -> bytes:
    """Verify and decrypt; raises ValueError on authentication failure."""

    if len(tag) != 16:
        raise ValueError("authentication tag must be 16 bytes")
    poly_key = chacha20_block(key, 0, nonce)[:32]
    mac_data = (
        _pad16(aad)
        + _pad16(ciphertext)
        + struct.pack("<Q", len(aad))
        + struct.pack("<Q", len(ciphertext))
    )
    expected = poly1305_mac(poly_key, mac_data)
    if not hmac.compare_digest(expected, tag):
        raise ValueError("ChaCha20-Poly1305 authentication failed")
    return chacha20_xor(key, 1, nonce, ciphertext)
