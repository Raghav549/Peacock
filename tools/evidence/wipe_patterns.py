#!/usr/bin/env python3
"""Write the byte patterns that tools/evidence/wipe_scan.sh searches memory for.

Evidence tooling only.  The patterns are the forms in which the secret of
tools/evidence/wipe_probe.सूत्र, and values derived from it, are held by
गूढलेख while it works.  A PEACOCK byte list stores one byte per 64-bit word, so
most patterns are sequences of little-endian 64-bit words.

    wipe_patterns.py OUT                        patterns for wipe_probe.सूत्र
    wipe_patterns.py OUT KEYFILE MESSAGE-FILE   patterns for `kunchika sign`

Prints the public output the program must print (computed with the
`cryptography` package), so a scan cannot pass on a program that did not do
the work.
"""
import hashlib
import hmac
import json
import struct
import sys

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDFExpand
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

ORDER = 2**252 + 27742317777372353535851937790883648493
raw = (Encoding.Raw, PublicFormat.Raw)


def words(values, width=8):
    """Each value as one 64-bit little-endian word; consecutive runs of `width` values."""
    values = list(values)
    return [b"".join(struct.pack("<Q", v) for v in values[i:i + width])
            for i in range(0, len(values) - width + 1, width)]


def clamp(data):
    out = bytearray(data[:32])
    out[0] &= 248
    out[31] = (out[31] & 127) | 64
    return bytes(out)


class Patterns:
    def __init__(self):
        self.items = {}

    def add(self, name, chunks):
        for index, chunk in enumerate(chunks):
            self.items["%s.%d" % (name, index)] = chunk

    def signing(self, seed, message):
        """Forms of an Ed25519 seed and of what signing `message` derives from it."""
        expanded = hashlib.sha512(seed).digest()
        prefix = expanded[32:]
        nonce_full = hashlib.sha512(prefix + message).digest()
        nonce = (int.from_bytes(nonce_full, "little") % ORDER).to_bytes(32, "little")
        self.add("seed-bytes", words(seed))
        self.add("seed-packed", [seed[i:i + 8] for i in range(0, 32, 8)])
        self.add("seed-be64", words(struct.unpack(">4Q", seed), 4))        # SHA-512 schedule of the seed
        self.add("ed-scalar", words(clamp(expanded)))
        self.add("ed-expanded", words(expanded[:32]))
        self.add("ed-prefix", words(prefix))
        self.add("ed-nonce-hash", words(nonce_full))
        self.add("ed-nonce", words(nonce))

    def write(self, path):
        with open(path, "w", encoding="ascii") as handle:
            for name, chunk in self.items.items():
                handle.write("%s %s\n" % (name, chunk.hex()))


def probe(out_path):
    seed = hashlib.sha256(b"peacock wipe probe seed v1").digest()
    message = b"wipe probe message"
    padded = seed + bytes(32)
    prk = hmac.new(message, seed, hashlib.sha256).digest()
    okm = HKDFExpand(algorithm=hashes.SHA256(), length=32, info=message).derive(prk)
    derived = hashlib.pbkdf2_hmac("sha256", seed, message, 2, 32)
    patterns = Patterns()
    patterns.signing(seed, message)
    patterns.add("seed-le32", words(struct.unpack("<8I", seed), 4))        # ChaCha20 key words
    patterns.add("seed-be32", words(struct.unpack(">8I", seed), 4))        # SHA-256 schedule of the padded HMAC key
    patterns.add("hmac-ipad", words(bytes(b ^ 0x36 for b in padded))[:4])
    patterns.add("hmac-opad", words(bytes(b ^ 0x5C for b in padded))[:4])
    patterns.add("x25519-scalar", words(clamp(seed)))
    patterns.add("hkdf-prk", words(prk))
    patterns.add("hkdf-okm", words(okm))
    patterns.add("pbkdf2-out", words(derived))
    patterns.write(out_path)
    out = Ed25519PrivateKey.from_private_bytes(seed).public_key().public_bytes(*raw)
    out += Ed25519PrivateKey.from_private_bytes(seed).sign(message)
    out += X25519PrivateKey.from_private_bytes(seed).public_key().public_bytes(*raw)
    out += hmac.new(seed, message, hashlib.sha256).digest()
    out += ChaCha20Poly1305(seed).encrypt(bytes(12), message, message)
    out += hashlib.sha256(okm).digest()
    out += hashlib.sha256(derived).digest()
    print(out.hex())


def keyfile(out_path, key_path, message_path):
    with open(key_path, encoding="utf-8") as handle:
        text = json.load(handle)["private"]
    seed = bytes.fromhex(text)
    with open(message_path, "rb") as handle:
        message = handle.read()
    patterns = Patterns()
    patterns.signing(seed, message)
    # The keyfile holds the seed as hexadecimal text: as a string (packed) and as a byte list.
    patterns.add("hex-packed", [text[i:i + 16].encode("ascii") for i in range(0, 64, 16)])
    patterns.add("hex-bytes", words(text.encode("ascii")))
    patterns.write(out_path)
    print(Ed25519PrivateKey.from_private_bytes(seed).sign(message).hex())


def main():
    if len(sys.argv) == 2:
        probe(sys.argv[1])
    elif len(sys.argv) == 4:
        keyfile(*sys.argv[1:])
    else:
        raise SystemExit("usage: wipe_patterns.py OUT [KEYFILE MESSAGE-FILE]")


if __name__ == "__main__":
    main()
