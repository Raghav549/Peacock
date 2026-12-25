#!/usr/bin/env python3
"""Independent cross-check generator for the native `.बीज` container tests.

NOT part of the native toolchain and never executed by tests/native/run.sh:
the native test reads only the checked-in binary fixtures next to this file.
This script documents how those fixtures were produced so that anyone can
regenerate and compare them.

  * v1/v2 fixtures come from the legacy Python writer
    (peacock/runtime/artifact.py), proving byte-for-byte backward
    compatibility of the Sanskrit implementation (bootstrap/portable/बीजकोश.सूत्र).
  * v3 fixtures come from the separate implementation of the v3 specification
    below, written against hashlib/hmac and the legacy Python ChaCha20-Poly1305
    and Ed25519 code, i.e. it shares no code with the Sanskrit library.

The Ed25519 seed is the published RFC 8032 section 7.1 TEST 1 secret key; it
is a public test vector, not a private key.

Usage: python3 tests/fixtures/beej/reference.py [OUT-DIR]
"""
from __future__ import annotations

import hashlib
import hmac
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from peacock.runtime import artifact  # noqa: E402
from peacock.security import chacha20, ed25519  # noqa: E402

SEED = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
PASSPHRASE = "मयूरः नृत्यति".encode("utf-8")
IMAGE = {"नाम": "परीक्षा", "संस्करणम्": 1, "आदेशाः": [["स्थापय", "क", 42], ["मुद्रय", "क"]]}
SOURCE = "प्रकरण परीक्षा\nकार्य मुख्य() -> एकक {\n    मुद्रय(\"नमस्ते\");\n}\n".encode("utf-8")
SALT = bytes(range(16))
FILE_ID = bytes(range(0xA0, 0xB0))
MAGIC = b"PEACOCK\x1a"


def hkdf_extract(salt: bytes, ikm: bytes) -> bytes:
    return hmac.new(salt, ikm, hashlib.sha256).digest()


def hkdf_expand(prk: bytes, info: bytes, length: int) -> bytes:
    out, block, counter = b"", b"", 1
    while len(out) < length:
        block = hmac.new(prk, block + info + bytes([counter]), hashlib.sha256).digest()
        out += block
        counter += 1
    return out[:length]


def beej3(records, kind, name, sequence, passphrase, iterations, seed, salt, file_id) -> bytes:
    name_bytes = name.encode("utf-8")
    flags = (1 if passphrase is not None else 0) | (2 if seed is not None else 0)
    total = sum(len(r) for r in records)
    out = MAGIC + struct.pack("<HHI", 3, flags, 94 + len(name_bytes))
    out += bytes([1, kind, 0, 0]) + struct.pack("<I", iterations if passphrase is not None else 0)
    out += salt + file_id + struct.pack("<QQIH", sequence, total, len(records), len(name_bytes)) + name_bytes
    key = b""
    if passphrase is not None:
        master = hashlib.pbkdf2_hmac("sha256", passphrase, salt, iterations, 32)
        prk = hkdf_extract(file_id, master)
        key = hkdf_expand(prk, b"peacock-beej-v3 record encryption", 32)
        commit = hkdf_expand(prk, b"peacock-beej-v3 key commitment", 32)
        out += hmac.new(commit, out, hashlib.sha256).digest()
    else:
        out += bytes(32)
    binding = hashlib.sha256(out).digest()
    for index, record in enumerate(records):
        if passphrase is not None:
            nonce = bytes(4) + struct.pack("<Q", index)
            aad = binding + struct.pack("<QQI", index, len(records), len(record))
            ciphertext, tag = chacha20.aead_encrypt(key, nonce, record, aad)
            body = ciphertext + tag
        else:
            body = record
        out += struct.pack("<I", len(body)) + body
    digest = hashlib.sha256(out).digest()
    out += digest
    if seed is not None:
        out += b"PKSIG3" + ed25519.public_key(seed)
        out += ed25519.sign(b"peacock-beej-v3 signature\x00" + digest, seed)
    return out


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    out.mkdir(parents=True, exist_ok=True)
    payload = artifact._canonical(IMAGE)
    files = {
        "payload.json": payload,
        "source.txt": SOURCE,
        "v1.beej": artifact.emit_artifact(IMAGE),
        "v2-signed.beej": artifact.emit_artifact(IMAGE, seed=SEED),
        "v2-encrypted.beej": artifact.emit_artifact(IMAGE, passphrase=PASSPHRASE),
        "v2-encrypted-signed.beej": artifact.emit_artifact(IMAGE, seed=SEED, passphrase=PASSPHRASE),
        "v3-plain.beej": beej3([payload[i : i + 32] for i in range(0, len(payload), 32)], 0,
                               "परीक्षा.बीज", 1, None, 0, None, SALT, FILE_ID),
        "v3-signed.beej": beej3([payload[i : i + 32] for i in range(0, len(payload), 32)], 0,
                                "परीक्षा.बीज", 2, None, 0, SEED, SALT, FILE_ID),
        "v3-encrypted.beej": beej3(SOURCE.splitlines(keepends=True), 1,
                                   "परीक्षा.सूत्र", 3, PASSPHRASE, 1000, None, SALT, FILE_ID),
        "v3-encrypted-signed.beej": beej3(SOURCE.splitlines(keepends=True), 1,
                                          "परीक्षा.सूत्र", 4, PASSPHRASE, 1000, SEED, SALT, FILE_ID),
    }
    for name, data in files.items():
        (out / name).write_bytes(data)
        print(f"{hashlib.sha256(data).hexdigest()}  {name}  {len(data)}")


if __name__ == "__main__":
    main()
