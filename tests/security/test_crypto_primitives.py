"""RFC vector tests for the experimental security primitives.

Covers ChaCha20 (RFC 8439 Appendix A.1), ChaCha20-Poly1305 AEAD
(RFC 8439 §2.8.2), HKDF-SHA256 (RFC 5869 Appendix A) and Ed25519
(RFC 8032 §7.1) — every published vector must match byte for byte.
"""

from __future__ import annotations

import unittest
from binascii import unhexlify

from peacock.security import chacha20, ed25519, hkdf
from peacock.security.keyfile import keyid_for
from tests.security import vectors


class ChaCha20StreamTests(unittest.TestCase):
    def test_rfc8439_appendix_a1_vectors(self):
        for index, (key, nonce, counter, plaintext, ciphertext) in enumerate(
            vectors.CHACHA20_STREAM
        ):
            with self.subTest(vector=index):
                got = chacha20.chacha20_xor(
                    unhexlify(key), counter, unhexlify(nonce), unhexlify(plaintext)
                )
                self.assertEqual(got, unhexlify(ciphertext))

    def test_chacha20_block_is_64_bytes(self):
        block = chacha20.chacha20_block(b"\x00" * 32, 0, b"\x00" * 12)
        self.assertEqual(len(block), 64)

    def test_chacha20_rejects_bad_key_and_nonce(self):
        with self.assertRaises(ValueError):
            chacha20.chacha20_block(b"\x00" * 16, 0, b"\x00" * 12)
        with self.assertRaises(ValueError):
            chacha20.chacha20_block(b"\x00" * 32, 0, b"\x00" * 8)


class ChaCha20Poly1305Tests(unittest.TestCase):
    def test_rfc8439_section_2_8_2_vectors(self):
        for index, (key, nonce, aad, plaintext, ciphertext, tag) in enumerate(
            vectors.CHACHA20_POLY1305_AEAD
        ):
            with self.subTest(vector=index):
                got_ct, got_tag = chacha20.aead_encrypt(
                    unhexlify(key),
                    unhexlify(nonce),
                    unhexlify(plaintext),
                    unhexlify(aad),
                )
                self.assertEqual(got_ct, unhexlify(ciphertext))
                self.assertEqual(got_tag.hex(), tag)
                recovered = chacha20.aead_decrypt(
                    unhexlify(key),
                    unhexlify(nonce),
                    unhexlify(aad),
                    got_ct,
                    got_tag,
                )
                self.assertEqual(recovered, unhexlify(plaintext))

    def test_tampered_tag_is_rejected(self):
        key, nonce, aad, plaintext, ciphertext, tag = vectors.CHACHA20_POLY1305_AEAD[0]
        bad_tag = bytes(unhexlify(tag)[:15]) + bytes([unhexlify(tag)[15] ^ 1])
        with self.assertRaises(ValueError):
            chacha20.aead_decrypt(
                unhexlify(key), unhexlify(nonce), unhexlify(aad), unhexlify(ciphertext), bad_tag
            )

    def test_tampered_ciphertext_is_rejected(self):
        key, nonce, aad, plaintext, ciphertext, tag = vectors.CHACHA20_POLY1305_AEAD[0]
        ct = bytearray(unhexlify(ciphertext))
        ct[0] ^= 1
        with self.assertRaises(ValueError):
            chacha20.aead_decrypt(
                unhexlify(key), unhexlify(nonce), unhexlify(aad), bytes(ct), unhexlify(tag)
            )

    def test_wrong_associated_data_is_rejected(self):
        key, nonce, aad, plaintext, ciphertext, tag = vectors.CHACHA20_POLY1305_AEAD[0]
        with self.assertRaises(ValueError):
            chacha20.aead_decrypt(
                unhexlify(key),
                unhexlify(nonce),
                unhexlify(aad) + b"\x00",
                unhexlify(ciphertext),
                unhexlify(tag),
            )

    def test_wrong_key_is_rejected(self):
        key, nonce, aad, plaintext, ciphertext, tag = vectors.CHACHA20_POLY1305_AEAD[0]
        with self.assertRaises(ValueError):
            chacha20.aead_decrypt(
                b"\x00" * 32, unhexlify(nonce), unhexlify(aad), unhexlify(ciphertext), unhexlify(tag)
            )


class HkdfTests(unittest.TestCase):
    def test_rfc5869_appendix_a_vectors(self):
        for index, (ikm, salt, info, length, okm) in enumerate(vectors.HKDF_SHA256):
            with self.subTest(vector=index):
                got = hkdf.hkdf(
                    unhexlify(ikm),
                    unhexlify(salt) if salt else None,
                    unhexlify(info) if info else b"",
                    length,
                )
                self.assertEqual(got.hex(), okm)

    def test_extract_then_expand_matches_combined(self):
        ikm = b"\x0b" * 22
        salt = bytes(range(13))
        info = bytes(range(10))
        combined = hkdf.hkdf(ikm, salt, info, 42)
        stepwise = hkdf.hkdf_expand(hkdf.hkdf_extract(salt, ikm), info, 42)
        self.assertEqual(combined, stepwise)

    def test_expand_rejects_impossible_length(self):
        with self.assertRaises(ValueError):
            hkdf.hkdf_expand(b"\x00" * 32, b"", 255 * 32 + 1)

    def test_expand_rejects_short_prk(self):
        for size in (0, 1, 31):
            with self.subTest(size=size), self.assertRaises(ValueError):
                hkdf.hkdf_expand(b"\x00" * size, b"", 32)


class Ed25519Tests(unittest.TestCase):
    def test_rfc8032_section_7_1_vectors(self):
        for index, (seed, public, message, signature) in enumerate(vectors.ED25519_RFC8032):
            with self.subTest(vector=index):
                seed_b, public_b = unhexlify(seed), unhexlify(public)
                message_b, signature_b = unhexlify(message), unhexlify(signature)
                self.assertEqual(ed25519.public_key(seed_b), public_b)
                self.assertEqual(ed25519.sign(message_b, seed_b, public=public_b), signature_b)
                self.assertTrue(ed25519.verify(signature_b, message_b, public_b))

    def test_tampered_message_is_rejected(self):
        seed, public, message, signature = vectors.ED25519_RFC8032[0]
        self.assertFalse(
            ed25519.verify(unhexlify(signature), b"not the message", unhexlify(public))
        )
        self.assertFalse(
            ed25519.verify(unhexlify(signature), unhexlify(message) + b"x", unhexlify(public))
        )

    def test_tampered_signature_is_rejected(self):
        seed, public, message, signature = vectors.ED25519_RFC8032[0]
        bad = bytearray(unhexlify(signature))
        bad[0] ^= 1
        self.assertFalse(ed25519.verify(bytes(bad), unhexlify(message), unhexlify(public)))

    def test_non_canonical_s_is_rejected(self):
        # s >= L must fail verification (RFC 8032 §5.1.7 malleability guard).
        seed, public, message, signature = vectors.ED25519_RFC8032[0]
        bad = unhexlify(signature)[:32] + b"\xff" * 32
        self.assertFalse(ed25519.verify(bad, unhexlify(message), unhexlify(public)))

    def test_invalid_public_key_is_rejected(self):
        seed, public, message, signature = vectors.ED25519_RFC8032[0]
        self.assertFalse(
            ed25519.verify(unhexlify(signature), unhexlify(message), b"\x00" * 32)
        )

    def test_wrong_signer_key_is_rejected(self):
        seed_a, public_a, message, signature = vectors.ED25519_RFC8032[0]
        seed_b, public_b = vectors.ED25519_RFC8032[1][0], vectors.ED25519_RFC8032[1][1]
        # Signature by key A must not verify under key B.
        self.assertFalse(
            ed25519.verify(unhexlify(signature), unhexlify(message), unhexlify(public_b))
        )

    def test_sign_rejects_bad_seed_length(self):
        with self.assertRaises(ValueError):
            ed25519.sign(b"m", b"short")
        with self.assertRaises(ValueError):
            ed25519.public_key(b"short")


class KeyIdTests(unittest.TestCase):
    def test_keyid_is_stable_sixteen_hex_characters(self):
        public = unhexlify(vectors.ED25519_RFC8032[0][1])
        keyid = keyid_for(public)
        self.assertEqual(keyid, keyid_for(public))
        self.assertEqual(len(keyid), 16)
        int(keyid, 16)  # must be hex
        self.assertNotEqual(keyid, keyid_for(unhexlify(vectors.ED25519_RFC8032[1][1])))


if __name__ == "__main__":
    unittest.main()
