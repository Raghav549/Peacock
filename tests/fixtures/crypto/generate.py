#!/usr/bin/env python3
"""Generate differential test vectors for गूढलेख from independent implementations.

This is a fixture generator, not a test dependency.  The native test
tests/native/differential.सूत्र reads only the checked-in output
(tests/fixtures/crypto/differential.txt) and runs without Python.

References used to compute the expected values:
  * hashlib (OpenSSL)            SHA-256, SHA-512, HMAC-SHA-256, PBKDF2-HMAC-SHA-256
  * the `cryptography` package   HKDF-SHA-256, ChaCha20-Poly1305, X25519, Ed25519

Inputs come from random.Random(SEED), so the file is reproducible:

    python3 tests/fixtures/crypto/generate.py > tests/fixtures/crypto/differential.txt
    python3 tests/fixtures/crypto/generate.py --check

Line format: OP FIELD... ; a field is lowercase hex, `-` for the empty string,
or a decimal number where the operation takes a count.  The last field is the
expected result; `!` means the operation must be rejected.
"""
import hashlib
import hmac
import random
import sys
from pathlib import Path

from cryptography.exceptions import InvalidSignature, InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

SEED = 20261227
ORDER = 2**252 + 27742317777372353535851937790883648493
BOUNDARY = [0, 1, 2, 31, 32, 33, 55, 56, 57, 63, 64, 65, 111, 112, 113, 119, 120, 127, 128, 129, 191, 192, 255, 256, 257]
# Points of small order on Curve25519 (RFC 7748 §6.1 requires rejecting the all-zero result).
LOW_ORDER = [
    "0000000000000000000000000000000000000000000000000000000000000000",
    "0100000000000000000000000000000000000000000000000000000000000000",
    "e0eb7a7c3b41b8ae1656e3faf19fc46ada098deb9c32b1fd866205165f49b800",
    "5f9c95bca3508c24b1d0b1559c83ef5b04445cc4581c8e86d8224eddd09f1157",
    "ecffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
    "edffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
    "eeffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff7f",
]


def h(data):
    return data.hex() if data else "-"


def build():
    rng = random.Random(SEED)
    rb = lambda n: bytes(rng.randrange(256) for _ in range(n))
    lines = []
    emit = lambda *fields: lines.append(" ".join(str(f) for f in fields))

    for index in range(60):
        message = rb(BOUNDARY[index] if index < len(BOUNDARY) else rng.randrange(0, 700))
        emit("sha256", h(message), hashlib.sha256(message).hexdigest())
        emit("sha512", h(message), hashlib.sha512(message).hexdigest())

    for index in range(50):
        key = rb([0, 1, 31, 32, 63, 64, 65, 128, 129][index] if index < 9 else rng.randrange(1, 200))
        message = rb(rng.choice(BOUNDARY) if index % 2 else rng.randrange(0, 400))
        emit("hmac", h(key), h(message), hmac.new(key, message, hashlib.sha256).hexdigest())

    for index in range(30):
        salt = rb(rng.choice([0, 1, 16, 32, 64, 65, 100]))
        material = rb(rng.randrange(1, 100))
        info = rb(rng.choice([0, 1, 10, 55, 80]))
        length = [1, 31, 32, 33, 64, 255 * 32][index] if index < 6 else rng.randrange(1, 300)
        okm = HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(material)
        emit("hkdf", h(salt), h(material), h(info), length, okm.hex())

    for index in range(20):
        password = rb(rng.choice([1, 8, 20, 64, 65, 130]))
        salt = rb(rng.choice([1, 8, 16, 32, 70]))
        iterations = [1, 2, 3][index] if index < 3 else rng.randrange(1, 60)
        length = [1, 20, 32, 33, 64, 65][index] if index < 6 else rng.randrange(1, 100)
        emit("pbkdf2", h(password), h(salt), iterations, length,
             hashlib.pbkdf2_hmac("sha256", password, salt, iterations, length).hex())

    for index in range(50):
        key, nonce = rb(32), rb(12)
        aad = rb(rng.choice([0, 1, 12, 15, 16, 17, 64]))
        plain = rb([0, 1, 15, 16, 17, 63, 64, 65, 127, 128, 129, 255, 256, 257][index] if index < 14
                   else rng.randrange(0, 500))
        sealed = ChaCha20Poly1305(key).encrypt(nonce, plain, aad or None)
        emit("aead", key.hex(), nonce.hex(), h(aad), h(plain), sealed.hex())
        if index < 30:
            forged = bytearray(sealed)
            choice = index % 5
            bad_key, bad_nonce, bad_aad = key, nonce, aad
            if choice == 0:
                forged[rng.randrange(len(forged))] ^= 1 << rng.randrange(8)
            elif choice == 1:
                forged[-1 - rng.randrange(16)] ^= 0x80
            elif choice == 2:
                bad_aad = aad + b"\x00"
            elif choice == 3:
                bad_nonce = bytes([nonce[0] ^ 1]) + nonce[1:]
            else:
                bad_key = key[:-1] + bytes([key[-1] ^ 1])
            try:
                ChaCha20Poly1305(bad_key).decrypt(bad_nonce, bytes(forged), bad_aad or None)
                raise SystemExit("reference accepted a forgery")
            except InvalidTag:
                pass
            emit("aead-open", bad_key.hex(), bad_nonce.hex(), h(bad_aad), bytes(forged).hex(), "!")

    for index in range(30):
        scalar = rb(32)
        other = X25519PrivateKey.from_private_bytes(rb(32)).public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        if index % 6 == 5:
            # RFC 7748 §5: the top bit of the u-coordinate is ignored.
            other = other[:31] + bytes([other[31] | 0x80])
        shared = X25519PrivateKey.from_private_bytes(scalar).exchange(X25519PublicKey.from_public_bytes(other))
        emit("x25519", scalar.hex(), other.hex(), shared.hex())
    for index in range(15):
        scalar = [bytes(32), bytes([255]) * 32][index] if index < 2 else rb(32)
        public = X25519PrivateKey.from_private_bytes(scalar).public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        emit("x25519-base", scalar.hex(), public.hex())
    for point in LOW_ORDER:
        scalar = rb(32)
        try:
            X25519PrivateKey.from_private_bytes(scalar).exchange(X25519PublicKey.from_public_bytes(bytes.fromhex(point)))
            raise SystemExit("reference accepted a small-order point")
        except ValueError:
            pass
        emit("x25519", scalar.hex(), point, "!")

    def verify(public, message, signature):
        try:
            Ed25519PublicKey.from_public_bytes(public).verify(signature, message)
            return 1
        except (InvalidSignature, ValueError):
            return 0

    for index in range(25):
        seed = [bytes(32), bytes([255]) * 32][index] if index < 2 else rb(32)
        private = Ed25519PrivateKey.from_private_bytes(seed)
        public = private.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        message = rb([0, 1, 31, 32, 33, 64, 111, 112, 128][index] if index < 9 else rng.randrange(0, 300))
        signature = private.sign(message)
        emit("ed-public", seed.hex(), public.hex())
        emit("ed-sign", seed.hex(), h(message), signature.hex())
        emit("ed-verify", public.hex(), h(message), signature.hex(), verify(public, message, signature))
        variant = index % 6
        bad_public, bad_message, bad = public, message, bytearray(signature)
        if variant == 0:
            bad_message = message + b"\x00"
        elif variant == 1:
            bad[rng.randrange(32)] ^= 1 << rng.randrange(8)           # R
        elif variant == 2:
            bad[32 + rng.randrange(31)] ^= 1 << rng.randrange(8)      # S
        elif variant == 3:
            # S + L: the same residue, not canonical.  RFC 8032 §5.1.7 requires rejection.
            scalar = int.from_bytes(signature[32:], "little") + ORDER
            bad[32:] = scalar.to_bytes(32, "little")
        elif variant == 4:
            bad_public = Ed25519PrivateKey.from_private_bytes(rb(32)).public_key().public_bytes(
                Encoding.Raw, PublicFormat.Raw)
        else:
            bad = bad[:63]
        expected = verify(bad_public, bad_message, bytes(bad))
        if expected != 0:
            raise SystemExit("reference accepted a forged signature")
        emit("ed-verify", bad_public.hex(), h(bad_message), bytes(bad).hex(), 0)
    return "# generated by tests/fixtures/crypto/generate.py, seed %d, %d cases\n" % (SEED, len(lines)) + \
        "\n".join(lines) + "\n"


def main():
    text = build()
    if "--check" in sys.argv:
        path = Path(__file__).with_name("differential.txt")
        if path.read_text(encoding="ascii") != text:
            raise SystemExit("differential.txt is stale")
        print("differential.txt is current")
        return
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
