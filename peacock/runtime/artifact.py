"""Deterministic binary container for PEACOCK bytecode program images.

Layout (little-endian), format version 1:

    b"PEACOCK\\x1a"     8 bytes
    uint16              format version (1)
    uint16              flags (0)
    uint32              payload length
    payload             canonical JSON bytecode image
    digest              32-byte SHA-256 of the payload

Format version 2 (signed and/or encrypted, see ``emit_artifact``):

    b"PEACOCK\\x1a"     8 bytes
    uint16              format version (2)
    uint16              flags (bit0 encrypted, bit1 signed)
    uint32              payload length
    payload             canonical JSON, or nonce(12) || ChaCha20-Poly1305(ct||tag)
    digest              32-byte SHA-256 of the payload as stored
    trailer             present when signed:
                        b"PKSIG1" | uint16 keyid_len | keyid |
                        32-byte Ed25519 public key | 64-byte signature

The signature covers the 16-byte header plus the stored payload, so
tampering with any of version, flags, length or payload invalidates it.
Format version 1 is unsigned; SHA-256 provides integrity, not
authenticity. Version 2 signatures/encryption are experimental — see
SECURITY.md.
"""

from __future__ import annotations

import hashlib
import json
import struct

from peacock.compiler.bytecode import verify_image
from peacock.security import chacha20, ed25519, hkdf
from peacock.security.keyfile import keyid_for

ARTIFACT_MAGIC = b"PEACOCK\x1a"
ARTIFACT_VERSION = 1
ARTIFACT_VERSION_SIGNED = 2
FLAG_ENCRYPTED = 0x0001
FLAG_SIGNED = 0x0002
KNOWN_FLAGS = FLAG_ENCRYPTED | FLAG_SIGNED
SIGNATURE_MAGIC = b"PKSIG1"
MAX_ARTIFACT_BYTES = 64 * 1024 * 1024

_ENCRYPT_SALT = b"peacock-artifact-v1"
_ENCRYPT_INFO = b"chacha20-poly1305 artifact key"
_NONCE_INFO = b"peacock-artifact-nonce-v1"


class ArtifactFormatError(ValueError):
    pass


class ArtifactSignatureError(ArtifactFormatError):
    """PE5010: signature missing, unverifiable or not by the trusted key."""


class ArtifactTrustError(ArtifactFormatError):
    """PE5011: signature policy violated (unsigned or unknown signer)."""


class ArtifactDecryptionError(ArtifactFormatError):
    """PE5012: passphrase missing/wrong or encrypted payload tampered."""


def _canonical(image: dict) -> bytes:
    return json.dumps(
        image, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def _header(version: int, flags: int, payload_length: int) -> bytes:
    return ARTIFACT_MAGIC + struct.pack("<HHI", version, flags, payload_length)


def _derive_key(passphrase: bytes) -> bytes:
    return hkdf.hkdf(passphrase, _ENCRYPT_SALT, _ENCRYPT_INFO, 32)


def _derive_nonce(payload: bytes) -> bytes:
    return hashlib.sha256(_NONCE_INFO + payload).digest()[:12]


def image_to_bytes(image: dict) -> bytes:
    payload = _canonical(image)
    if len(payload) > MAX_ARTIFACT_BYTES:
        raise ArtifactFormatError("bytecode image exceeds the artifact size limit")
    digest = hashlib.sha256(payload).digest()
    return _header(ARTIFACT_VERSION, 0, len(payload)) + payload + digest


def emit_artifact(
    image: dict, *, seed: bytes | None = None, passphrase: bytes | None = None
) -> bytes:
    """Serialize *image* as an artifact.

    Without ``seed``/``passphrase`` this is the plain format version 1.
    ``passphrase`` encrypts the payload (ChaCha20-Poly1305 with an
    HKDF-derived key; deterministic for reproducible builds). ``seed``
    (32-byte Ed25519 seed) appends a signature trailer. Both together
    produce a signed, encrypted version 2 artifact whose signature covers
    the stored ciphertext.
    """

    payload = _canonical(image)
    if len(payload) > MAX_ARTIFACT_BYTES:
        raise ArtifactFormatError("bytecode image exceeds the artifact size limit")
    if seed is None and passphrase is None:
        return image_to_bytes(image)
    flags = 0
    if passphrase is not None:
        flags |= FLAG_ENCRYPTED
    if seed is not None:
        flags |= FLAG_SIGNED
    stored = payload
    if passphrase is not None:
        key = _derive_key(passphrase)
        nonce = _derive_nonce(payload)
        # Associated data binds the header (version/flags/length) to the ciphertext.
        encrypt_header = _header(ARTIFACT_VERSION_SIGNED, flags, 12 + len(payload) + 16)
        ciphertext, tag = chacha20.aead_encrypt(key, nonce, payload, encrypt_header)
        stored = nonce + ciphertext + tag
    header = _header(ARTIFACT_VERSION_SIGNED, flags, len(stored))
    digest = hashlib.sha256(stored).digest()
    trailer = b""
    if seed is not None:
        signature = ed25519.sign(header + stored, seed)
        public = ed25519.public_key(seed)
        keyid = keyid_for(public).encode("ascii")
        trailer = (
            SIGNATURE_MAGIC
            + struct.pack("<H", len(keyid))
            + keyid
            + public
            + signature
        )
    data = header + stored + digest + trailer
    if len(data) > MAX_ARTIFACT_BYTES + 64 + 128:
        raise ArtifactFormatError("signed artifact exceeds the size limit")
    return data


def _parse_trailer(trailer: bytes) -> tuple[str, bytes, bytes]:
    if len(trailer) < 6 + 2 + 32 + 64 or not trailer.startswith(SIGNATURE_MAGIC):
        raise ArtifactFormatError("artifact signature trailer is malformed")
    keyid_len = struct.unpack_from("<H", trailer, 6)[0]
    offset = 8
    keyid_end = offset + keyid_len
    if keyid_end + 32 + 64 != len(trailer):
        raise ArtifactFormatError("artifact signature trailer is malformed")
    try:
        keyid = trailer[offset:keyid_end].decode("ascii")
    except UnicodeDecodeError as exc:
        raise ArtifactFormatError("artifact keyid is not ASCII") from exc
    public = trailer[keyid_end : keyid_end + 32]
    signature = trailer[keyid_end + 32 :]
    return keyid, public, signature


def image_from_bytes(
    data: bytes,
    *,
    passphrase: bytes | None = None,
    verify_public: bytes | None = None,
    require_signature: bool = False,
) -> dict:
    if not isinstance(data, (bytes, bytearray)):
        raise ArtifactFormatError("artifact data must be bytes")
    if len(data) > MAX_ARTIFACT_BYTES + 64 + 128:
        raise ArtifactFormatError("artifact exceeds the size limit")
    if len(data) < 16 + 32 or bytes(data[:8]) != ARTIFACT_MAGIC:
        raise ArtifactFormatError("not a PEACOCK bytecode artifact")
    version, flags, length = struct.unpack_from("<HHI", data, 8)
    if version == ARTIFACT_VERSION:
        if flags != 0:
            raise ArtifactFormatError("unsupported artifact flags")
        if require_signature:
            raise ArtifactTrustError(
                "PE5011: artifact is unsigned but a trust root was configured"
            )
        start = 16
        end = start + length
        if end + 32 != len(data):
            raise ArtifactFormatError("artifact length does not match header")
        payload = bytes(data[start:end])
        digest = bytes(data[end:])
        if hashlib.sha256(payload).digest() != digest:
            raise ArtifactFormatError("artifact integrity check failed (SHA-256 mismatch)")
    elif version == ARTIFACT_VERSION_SIGNED:
        if flags & ~KNOWN_FLAGS:
            raise ArtifactFormatError(f"unsupported artifact flags {flags:#06x}")
        start = 16
        end = start + length
        signed = bool(flags & FLAG_SIGNED)
        trailer_start = end + 32
        trailer = bytes(data[trailer_start:]) if signed else b""
        if signed and trailer_start >= len(data):
            raise ArtifactFormatError("signed artifact is missing its signature trailer")
        if not signed and trailer_start != len(data):
            raise ArtifactFormatError("artifact length does not match header")
        if end + 32 > len(data):
            raise ArtifactFormatError("artifact length does not match header")
        stored = bytes(data[start:end])
        digest = bytes(data[end : end + 32])
        if hashlib.sha256(stored).digest() != digest:
            raise ArtifactFormatError("artifact integrity check failed (SHA-256 mismatch)")
        header = bytes(data[:16])
        keyid = None
        if flags & FLAG_ENCRYPTED:
            if len(stored) < 12 + 16:
                raise ArtifactDecryptionError("PE5012: encrypted payload is truncated")
            if passphrase is None:
                raise ArtifactDecryptionError(
                    "PE5012: artifact is encrypted; a passphrase is required"
                )
            key = _derive_key(passphrase)
            nonce = stored[:12]
            ciphertext = stored[12:-16]
            tag = stored[-16:]
            try:
                payload = chacha20.aead_decrypt(key, nonce, header, ciphertext, tag)
            except ValueError as exc:
                raise ArtifactDecryptionError(
                    "PE5012: artifact decryption failed (wrong passphrase or tampered data)"
                ) from exc
        else:
            payload = stored
        if signed:
            keyid, public, signature = _parse_trailer(trailer)
            if keyid != keyid_for(public):
                raise ArtifactSignatureError(
                    "PE5010: artifact keyid does not match its public key"
                )
            if verify_public is not None:
                if public != verify_public:
                    raise ArtifactTrustError(
                        f"PE5011: artifact signer {keyid} is not the configured trust root"
                    )
                if not ed25519.verify(signature, header + stored, public):
                    raise ArtifactSignatureError(
                        "PE5010: artifact signature verification failed"
                    )
        elif require_signature or verify_public is not None:
            raise ArtifactTrustError(
                "PE5011: artifact is unsigned but a trust root was configured"
            )
    else:
        raise ArtifactFormatError(f"unsupported artifact version {version}")
    try:
        image = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ArtifactFormatError(f"invalid artifact JSON: {exc}") from exc
    if not isinstance(image, dict):
        raise ArtifactFormatError("artifact payload is not an object")
    verify_image(image)
    return image


def save_image(
    image: dict,
    path: str,
    *,
    seed: bytes | None = None,
    passphrase: bytes | None = None,
) -> int:
    data = emit_artifact(image, seed=seed, passphrase=passphrase)
    with open(path, "wb") as fh:
        fh.write(data)
    return len(data)


def load_image(
    path: str,
    *,
    passphrase: bytes | None = None,
    verify_public: bytes | None = None,
    require_signature: bool = False,
) -> dict:
    with open(path, "rb") as fh:
        data = fh.read(MAX_ARTIFACT_BYTES + 65 + 128)
    return image_from_bytes(
        data,
        passphrase=passphrase,
        verify_public=verify_public,
        require_signature=require_signature,
    )


def artifact_fingerprint(image: dict) -> str:
    return hashlib.sha256(image_to_bytes(image)).hexdigest()
