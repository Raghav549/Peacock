"""Signed and encrypted .बीज artifacts (container format v2).

Covers the keyfile manager (0600), Ed25519-signed artifacts with trust
roots, ChaCha20-Poly1305 payload encryption with HKDF-derived keys,
tamper rejection with dedicated diagnostics (PE5010/PE5011/PE5012),
backwards-compatible format v1 loading, and the build/run CLI surface.
"""

from __future__ import annotations

import hashlib
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

from peacock.compiler.pipeline import compile_source
from peacock.runtime.artifact import (
    ArtifactDecryptionError,
    ArtifactFormatError,
    ArtifactSignatureError,
    ArtifactTrustError,
    artifact_fingerprint,
    emit_artifact,
    image_from_bytes,
    image_to_bytes,
    load_image,
    save_image,
)
from peacock.security.keyfile import KeyError_, generate_keyfile, keyid_for, load_keyfile
from tests.integration.test_cli import run_cli

SOURCE = 'कार्य मुख्य() { मुद्रय("Hello from PEACOCK"); }'
PASSPHRASE = b"correct horse battery staple"


def _image() -> dict:
    result = compile_source(SOURCE, "signed.सूत्र")
    if not result.ok:
        raise AssertionError(result.diagnostics.render_all(SOURCE))
    return result.image


def _flip(data: bytes, index: int) -> bytes:
    raw = bytearray(data)
    raw[index] ^= 0x01
    return bytes(raw)


@unittest.skipIf(sys.platform == "win32", "POSIX file modes")
class KeyfileTests(unittest.TestCase):
    def test_keygen_writes_0600_and_roundtrips(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "signing.json"
            document = generate_keyfile(path)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            key = load_keyfile(path, require_private=True)
            self.assertEqual(key["keyid"], document["keyid"])
            self.assertEqual(len(key["public"]), 32)
            self.assertEqual(len(key["private"]), 32)
            # The stored seed really derives the stored public key.
            self.assertEqual(keyid_for(key["public"]), key["keyid"])

    def test_keygen_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "signing.json"
            generate_keyfile(path)
            with self.assertRaises(KeyError_):
                generate_keyfile(path)

    def test_keyfile_rejects_public_private_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "signing.json"
            document = generate_keyfile(path)
            document["public"] = "11" * 32
            path.write_text(
                '{"type": "peacock-ed25519-v1", "keyid": "%s", "public": "%s", "private": "%s"}'
                % (document["keyid"], document["public"], document["private"]),
                encoding="utf-8",
            )
            with self.assertRaises(KeyError_):
                load_keyfile(path, require_private=True)

    def test_keyfile_rejects_loose_permissions(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "signing.json"
            generate_keyfile(path)
            os.chmod(path, 0o644)
            with self.assertRaises(KeyError_):
                load_keyfile(path)


class ArtifactSigningTests(unittest.TestCase):
    def setUp(self):
        self.image = _image()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.key_path = self.root / "key.json"
        generate_keyfile(self.key_path)
        self.key = load_keyfile(self.key_path, require_private=True)

    def test_format_v1_is_unchanged_for_plain_builds(self):
        data = image_to_bytes(self.image)
        self.assertEqual(data[:8], b"PEACOCK\x1a")
        self.assertEqual(data[8:10], (1).to_bytes(2, "little"))
        self.assertEqual(data[10:12], (0).to_bytes(2, "little"))
        self.assertEqual(len(data), 16 + len(data[16:-32]) + 32)
        self.assertEqual(image_from_bytes(data), self.image)
        self.assertEqual(artifact_fingerprint(self.image), hashlib.sha256(data).hexdigest())

    def test_v1_artifacts_still_load_with_default_loader(self):
        path = self.root / "plain.बीज"
        save_image(self.image, str(path))
        self.assertEqual(load_image(str(path)), self.image)

    def test_signed_artifact_roundtrip(self):
        data = emit_artifact(self.image, seed=self.key["private"])
        self.assertEqual(data[8:10], (2).to_bytes(2, "little"))  # container v2
        loaded = image_from_bytes(
            data, verify_public=self.key["public"], require_signature=True
        )
        self.assertEqual(loaded, self.image)

    def test_signed_artifact_loads_without_trust_root(self):
        # Verification is opt-in: plain loads still work, metadata only.
        data = emit_artifact(self.image, seed=self.key["private"])
        self.assertEqual(image_from_bytes(data), self.image)

    def test_payload_tamper_is_rejected(self):
        data = emit_artifact(self.image, seed=self.key["private"])
        with self.assertRaises(ArtifactFormatError):
            image_from_bytes(
                _flip(data, 40), verify_public=self.key["public"], require_signature=True
            )

    def test_signature_tamper_reports_pe5010(self):
        data = emit_artifact(self.image, seed=self.key["private"])
        with self.assertRaises(ArtifactSignatureError) as ctx:
            image_from_bytes(
                _flip(data, len(data) - 1),
                verify_public=self.key["public"],
                require_signature=True,
            )
        self.assertIn("PE5010", str(ctx.exception))

    def test_trusted_but_unsigned_v1_is_rejected(self):
        data = image_to_bytes(self.image)
        with self.assertRaises(ArtifactTrustError) as ctx:
            image_from_bytes(
                data, verify_public=self.key["public"], require_signature=True
            )
        self.assertIn("PE5011", str(ctx.exception))

    def test_wrong_trust_root_is_rejected(self):
        other_path = self.root / "other.json"
        generate_keyfile(other_path)
        other = load_keyfile(other_path)
        data = emit_artifact(self.image, seed=self.key["private"])
        with self.assertRaises(ArtifactTrustError) as ctx:
            image_from_bytes(
                data, verify_public=other["public"], require_signature=True
            )
        self.assertIn("PE5011", str(ctx.exception))

    def test_keyid_mismatch_reports_pe5010(self):
        data = emit_artifact(self.image, seed=self.key["private"])
        # Corrupt one hex character of the ASCII keyid in the trailer.
        trailer_keyid = data.rfind(self.key["keyid"].encode("ascii"))
        self.assertGreater(trailer_keyid, 0)
        corrupted = bytearray(data)
        corrupted[trailer_keyid] ^= 0x01
        with self.assertRaises(ArtifactSignatureError) as ctx:
            image_from_bytes(
                bytes(corrupted), verify_public=self.key["public"], require_signature=True
            )
        self.assertIn("PE5010", str(ctx.exception))


class ArtifactEncryptionTests(unittest.TestCase):
    def setUp(self):
        self.image = _image()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.key_path = self.root / "key.json"
        generate_keyfile(self.key_path)
        self.key = load_keyfile(self.key_path, require_private=True)

    def test_encrypted_roundtrip(self):
        data = emit_artifact(self.image, passphrase=PASSPHRASE)
        self.assertEqual(data[8:10], (2).to_bytes(2, "little"))
        self.assertEqual(data[10:12], (1).to_bytes(2, "little"))  # FLAG_ENCRYPTED
        self.assertEqual(image_from_bytes(data, passphrase=PASSPHRASE), self.image)

    def test_encryption_is_deterministic_for_reproducible_builds(self):
        first = emit_artifact(self.image, passphrase=PASSPHRASE)
        second = emit_artifact(self.image, passphrase=PASSPHRASE)
        self.assertEqual(first, second)

    def test_missing_passphrase_reports_pe5012(self):
        data = emit_artifact(self.image, passphrase=PASSPHRASE)
        with self.assertRaises(ArtifactDecryptionError) as ctx:
            image_from_bytes(data)
        self.assertIn("PE5012", str(ctx.exception))

    def test_wrong_passphrase_reports_pe5012(self):
        data = emit_artifact(self.image, passphrase=PASSPHRASE)
        with self.assertRaises(ArtifactDecryptionError) as ctx:
            image_from_bytes(data, passphrase=b"wrong passphrase")
        self.assertIn("PE5012", str(ctx.exception))

    def test_ciphertext_tamper_with_forged_digest_reports_pe5012(self):
        # A tamperer who recomputes the outer SHA-256 still fails the AEAD tag.
        data = bytearray(emit_artifact(self.image, passphrase=PASSPHRASE))
        data[16 + 12] ^= 0x01  # first ciphertext byte (after the 12-byte nonce)
        import hashlib

        payload = bytes(data[16 : 16 + int.from_bytes(data[12:16], "little")])
        data[16 + int.from_bytes(data[12:16], "little") : 16 + int.from_bytes(data[12:16], "little") + 32] = (
            hashlib.sha256(payload).digest()
        )
        with self.assertRaises(ArtifactDecryptionError) as ctx:
            image_from_bytes(bytes(data), passphrase=PASSPHRASE)
        self.assertIn("PE5012", str(ctx.exception))

    def test_signed_and_encrypted_roundtrip(self):
        data = emit_artifact(
            self.image, seed=self.key["private"], passphrase=PASSPHRASE
        )
        self.assertEqual(data[10:12], (3).to_bytes(2, "little"))  # both flags
        loaded = image_from_bytes(
            data,
            passphrase=PASSPHRASE,
            verify_public=self.key["public"],
            require_signature=True,
        )
        self.assertEqual(loaded, self.image)

    def test_wrong_passphrase_fails_before_signature_verification(self):
        # Decryption runs before signature verification, so a wrong passphrase
        # surfaces as PE5012 even on a correctly signed artifact.
        data = emit_artifact(
            self.image, seed=self.key["private"], passphrase=PASSPHRASE
        )
        with self.assertRaises(ArtifactDecryptionError):
            image_from_bytes(
                data,
                passphrase=b"other",
                verify_public=self.key["public"],
                require_signature=True,
            )


class SignedArtifactCLITests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self.source = self.root / "app.सूत्र"
        self.source.write_text(SOURCE, encoding="utf-8")
        self.key_path = self.root / "key.json"

    def test_keygen_creates_keyfile(self):
        result = run_cli("keygen", str(self.key_path))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("keyid", result.stdout)
        self.assertTrue(self.key_path.exists())

    def test_build_sign_then_run_with_trust_root(self):
        self.assertEqual(run_cli("keygen", str(self.key_path)).returncode, 0)
        build = run_cli("build", str(self.source), "--sign", str(self.key_path))
        self.assertEqual(build.returncode, 0, build.stderr)
        self.assertIn("signed keyid", build.stdout)
        artifact = self.source.with_suffix(".बीज")
        run = run_cli("run", str(artifact), "--trust-root", str(self.key_path))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Hello from PEACOCK", run.stdout)

    def test_tampered_signature_fails_the_run(self):
        self.assertEqual(run_cli("keygen", str(self.key_path)).returncode, 0)
        self.assertEqual(
            run_cli("build", str(self.source), "--sign", str(self.key_path)).returncode, 0
        )
        artifact = self.source.with_suffix(".बीज")
        data = artifact.read_bytes()
        artifact.write_bytes(_flip(data, len(data) - 1))
        run = run_cli("run", str(artifact), "--trust-root", str(self.key_path))
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("PE5010", run.stderr)

    def test_unsigned_artifact_fails_with_trust_root(self):
        self.assertEqual(run_cli("keygen", str(self.key_path)).returncode, 0)
        self.assertEqual(run_cli("build", str(self.source)).returncode, 0)
        artifact = self.source.with_suffix(".बीज")
        run = run_cli("run", str(artifact), "--trust-root", str(self.key_path))
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("PE5011", run.stderr)

    def test_encrypted_artifact_roundtrip_via_cli(self):
        os.environ["PEACOCK_TEST_PASSPHRASE"] = "cli-passphrase"
        try:
            build = run_cli(
                "build",
                str(self.source),
                "--encrypt",
                "--passphrase-env",
                "PEACOCK_TEST_PASSPHRASE",
            )
            self.assertEqual(build.returncode, 0, build.stderr)
            self.assertIn("encrypted payload", build.stdout)
            artifact = self.source.with_suffix(".बीज")
            ok = run_cli(
                "run", str(artifact), "--passphrase-env", "PEACOCK_TEST_PASSPHRASE"
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertIn("Hello from PEACOCK", ok.stdout)
            missing = run_cli("run", str(artifact))
            self.assertEqual(missing.returncode, 3, missing.stdout)
            self.assertIn("PE5012", missing.stderr)
            os.environ["PEACOCK_TEST_PASSPHRASE"] = "not-the-passphrase"
            wrong = run_cli(
                "run", str(artifact), "--passphrase-env", "PEACOCK_TEST_PASSPHRASE"
            )
            self.assertEqual(wrong.returncode, 3, wrong.stdout)
            self.assertIn("PE5012", wrong.stderr)
        finally:
            os.environ.pop("PEACOCK_TEST_PASSPHRASE", None)

    def test_trust_root_on_source_file_is_a_usage_error(self):
        self.assertEqual(run_cli("keygen", str(self.key_path)).returncode, 0)
        run = run_cli("run", str(self.source), "--trust-root", str(self.key_path))
        self.assertEqual(run.returncode, 2, run.stdout)

    def test_encrypt_requires_passphrase_env(self):
        build = run_cli("build", str(self.source), "--encrypt")
        self.assertEqual(build.returncode, 2, build.stdout)
        self.assertIn("--passphrase-env", build.stderr)


if __name__ == "__main__":
    unittest.main()
