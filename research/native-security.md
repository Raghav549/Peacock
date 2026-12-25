# Native cryptographic primitives and bootstrap parity ledger — 2026-12-25

## Status and boundary

`bootstrap/portable/रक्षासङ्केत.सूत्र` is PEACOCK source implementing SHA-256,
HMAC-SHA256, HKDF-Extract and HKDF-Expand over lists of integer bytes. It is
embedded by `tools/embed_native.sh` into `bootstrap/library.inc`; the existing
SHA-256 implementation in `तन्त्रजाल.सूत्र` is unchanged. The algorithms execute
as PEACOCK source on the native runtime. There is no Python- or C-language
implementation of this module in the native path. Python files under
`peacock/security/` and `tests/security/vectors.py` remain reference tooling and
fixtures, not native runtime dependencies.

This increment is **experimental known-answer and fault verification**, not an
independent cryptographic review. It does not claim constant-time execution,
side-channel resistance, secure-key erasure, or suitability to replace a reviewed
cryptographic library. The module rejects bytes outside 0..255, invalid HKDF
output lengths, and HKDF-Expand keys shorter than the 32-byte SHA-256 digest.

## Native regression coverage

`tests/native/security.सूत्र` is run by `tests/native/run.sh` and checks:

- SHA-256 of the empty byte string and `abc`;
- the FIPS 180-4 56-byte `abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq`
  example, which exercises multi-block padding;
- RFC 4231 HMAC-SHA256 cases 1 and 6, including a 131-byte key that must be
  hashed before HMAC block padding;
- all three RFC 5869 Appendix A HKDF-SHA256 vectors: A.1 (42-byte output),
  A.2 (82-byte/three-block output with byte-range inputs), and A.3 (absent salt
  and empty info);
- invalid SHA/HMAC bytes, invalid HMAC data, invalid HKDF info, output length
  8161, and HKDF-Expand keys of 0 and 31 bytes (the RFC 5869 minimum is 32).

The expected values are verification fixtures; the native program performs the
hash, MAC and derivation itself. Passing these vectors is not a substitute for
independent cryptographic review.

## गूढलेख: the native cryptography library

`bootstrap/portable/गूढलेख.सूत्र` is PEACOCK source built on the native compiler's
bitwise operators (`उभय`, `अन्यतर`, `विषम`, `वामगति`, `दक्षिणगति`, `व्यत्यय`). It
implements published, publicly reviewed algorithms only. No cipher, hash or
signature scheme is invented here; the name recalls the Arthaśāstra's term for
secret writing, not a home-made algorithm.

| Function family | Algorithm | Reference |
|---|---|---|
| `गूढलेख_सार२५६`, `गूढलेख_सार५१२` | SHA-256, SHA-512 | FIPS 180-4 |
| `गूढलेख_प्रमाणसारः` | HMAC-SHA-256 | RFC 2104, RFC 4231 |
| `गूढलेख_कुञ्चिकानिष्कर्षः`, `गूढलेख_कुञ्चिकाविस्तारः` | HKDF-SHA-256 | RFC 5869 |
| `गूढलेख_शब्दकुञ्चिका` | PBKDF2-HMAC-SHA-256 | RFC 8018 |
| `गूढलेख_चाचा_खण्डः`, `गूढलेख_चाचा_धारा` | ChaCha20 | RFC 8439 |
| `गूढलेख_पोली_मुद्रा` | Poly1305 | RFC 8439 |
| `गूढलेख_मुद्रितगोपनम्`, `गूढलेख_मुद्रितप्रकाशनम्` | ChaCha20-Poly1305 AEAD | RFC 8439 |
| `गूढलेख_पेटिकागोपनम्`, `गूढलेख_पेटिकाप्रकाशनम्` | the AEAD with a fresh random 96-bit nonce prepended | RFC 8439 |
| `गूढलेख_वक्रविनिमयः`, `गूढलेख_वक्रसार्वजनिका` | X25519 | RFC 7748 |
| `गूढलेख_हस्ताक्षरम्`, `गूढलेख_हस्ताक्षरपरीक्षा` | Ed25519 | RFC 8032 |
| `गूढलेख_कुञ्चिकाजननम्`, `गूढलेख_कुञ्चिकापठनम्` | `peacock-ed25519-v1` keyfiles | same bytes as `peacock keygen` |

Design decisions that matter for safety:

- **Randomness** comes only from `प्रक्रिया.यादृच्छिकाष्टकाः`, which reads the
  operating system's source and raises PE5002 on any failure. There is no
  fallback generator.
- **Keyfiles** are written with `सञ्चय.गुप्तलेखन`: `O_CREAT|O_EXCL`, mode 0600,
  never overwritten. Loading checks the type, lengths, key identifier and that
  the public key matches the private seed.
- **Authenticated decryption** compares the tag before releasing any plaintext,
  with a comparison that reads every byte.
- **Ed25519 verification** is strict: `S` must be below the group order, a
  non-canonical `y` or a point off the curve is rejected, and the function
  returns false rather than raising.
- **X25519** rejects an all-zero shared secret (RFC 7748 §6.1).
- The field arithmetic follows the TweetNaCl layout (16 limbs of 16 bits) and
  the Poly1305 code the 26-bit-limb layout; both keep every intermediate inside
  a signed 64-bit integer, and PEACOCK's overflow fault (PE4004) would trap any
  violation instead of silently wrapping.

### What was verified

`tests/native/cryptography.सूत्र` (run by `tests/native/run.sh`) checks **95**
known answers and fault cases: FIPS 180-4 examples and padding boundaries for
both hashes; RFC 4231 cases 1, 2 and 6; RFC 5869 A.1; RFC 7914 §11 PBKDF2
vectors, including 4096 iterations; RFC 8439 §2.3.2, §2.4.2, §2.5.2 and §2.8.2;
RFC 7748 §5.2 and §6.1; RFC 8032 §7.1 tests 1, 2, 3 and SHA(abc); tampered tags,
ciphertext and associated data; wrong keys and lengths; a malleable `S + L`
signature; non-canonical and off-curve public keys; a low-order X25519 point;
malformed hex, UTF-8 and keyfiles; and that an existing keyfile is not
overwritten and keeps mode 0600.

During development the same build also passed 391 randomly generated cases
compared against the independent Python reference (`hashlib`,
`peacock.security.chacha20`, `peacock.security.ed25519` and a separate X25519
ladder). Keyfiles and signatures were exchanged in both directions between
`tools/kunchika.सूत्र` and the Python reference. That differential run is not a
checked-in test.

Platforms: Linux x86-64 executed natively here. The hosted workflow
`Native self-hosted` ran the same regressions, including the `kunchika` and
`beej` sessions, on Linux x86-64, Linux AArch64, Windows x86-64, Windows ARM64
and macOS x86-64. macOS ARM64 last ran before the `.बीज` container was added;
see `STATUS.md` for commits and results.

### Limits

- **Not independently reviewed.** Known answers show the functions compute the
  right values; they do not show the absence of side channels or misuse hazards.
- **Not constant-time.** List bounds checks, the allocator and garbage
  collection all depend on data. Scalar multiplication uses a fixed ladder and
  branch-free selection, but that is not a timing guarantee on this runtime.
- **Secret erasure is best effort.** `गूढलेख_शून्यीकरणम्` zeroes a list in
  place; copies made by the runtime may remain in memory.
- **Native-only.** The Python reference and the C VM do not implement the
  bitwise words, so they cannot load `गूढलेख`. `रक्षासङ्केत` keeps its own
  arithmetic-only SHA-256 so that it still runs on all three.
- **Windows permission checks are narrow.** `सञ्चय.गुप्तपठन` accepts only the
  exact DACL that `सञ्चय.गुप्तलेखन` writes (protected, one owner-rights entry).
  A file that is private by some other arrangement of ACLs is refused; copy the
  secret into a file made by `kunchika keygen` or `beej passphrase`.
- **The check and the read are separate steps on Windows** (query the DACL,
  then read through the same handle). On POSIX the check uses `fstat` on the
  open descriptor.
- **`.बीज` has two implementations.** The native container
  (`docs/security/beej-native.md`) reads and writes versions 1, 2 and 3.
  `peacock build` and `peacock run` still use the Python code for versions 1
  and 2 and do not read version 3.
- With a random 96-bit nonce, do not seal more than about 2^32 messages under
  one key with `गूढलेख_पेटिकागोपनम्`.

## Fixed-point and execution evidence

The latest local compiler fixed point is **4,732,156 bytes**. Both commands
completed their stage comparisons and produced byte-identical `sankalak`
binaries (SHA-256 `5e1fbf42fc5e95fa18bd8a504f897b6ecaa8febb915afdabfd4e2f1687bef611`):

```bash
bash tools/native-compiler.sh /tmp/peacock-current-native-fixed
bash tools/native-compiler.sh /tmp/peacock-current-c-fixed --c-seed
cmp /tmp/peacock-current-native-fixed/sankalak \
    /tmp/peacock-current-c-fixed/sankalak
```

The checked-in bootstrap seed remains the original **85,491-byte** compiler seed.
The C-seed route is bootstrap evidence, not a C implementation of the new crypto
module.

A second embedding into a temporary directory matched both checked-in includes:

```bash
bash tools/embed_native.sh /tmp/peacock-current-embed
cmp bootstrap/library.inc /tmp/peacock-current-embed/library.inc
cmp bootstrap/formatter.inc /tmp/peacock-current-embed/formatter.inc
```

The current fixed-point compiler passed the complete native runner:

```text
native symbol registry: 2185 entries verified
native neural round-trip: ok
loss: 0.7314002985880707 -> 0.0005891757597478176
native multiclass and activation round-trip: ok
multiclass loss: 1.5843812500490315 -> 0.024459124388013787
यादृच्छिकअवरोह-माध्यवर्गदोष: 1.6177318387679152 -> 0.034447347271029154
binary64 known answers: ok
resumable training and checkpoint integrity: ok
भिन्नाङ्कपरीक्षा: सिद्धम्
सङ्ख्यमात्रिकापरीक्षा: सिद्धम्
रक्षासङ्केतपरीक्षा: सिद्धम्
द्वयङ्कपरीक्षा: सिद्धम्
गूढलेखपरीक्षा: सिद्धम् (95 ज्ञातोत्तराणि)
बीजकोशपरीक्षा: सिद्धम्
native registry, neural, binary64/resume, exact-rational, tensor, security, bitwise, cryptography, signing-tool, and artifact regressions: ok
```

Command:

```bash
tests/native/run.sh /tmp/peacock-current-native-fixed/sankalak \
  /tmp/peacock-current-full-native
```

The SGD/MSE measurement and timing details are in [native-neural.md](native-neural.md).

## Strict bootstrap pipeline gate

`python3 -m unittest tests.integration.test_pipeline_parity -v` passed **5 tests**
on the latest source. `build/bootstrap/pipeline-parity.json` records `all_ok:
true` for hello/xor/tour. For every program:

- all seven stages report `verified: true`;
- optimizer reports exact canonical optimized-IR equality;
- VM reports exact canonical module-summary equality;
- `stages_verified`, `digest_parity`, `stdout_equal`, and `artifacts_equal` are
  true; and
- the artifact SHA-256 equals the Python-compiled reference digest.

A stage with `verified: false`, a recorded digest mismatch, or a missing
optimizer/VM `py_vs_peacock_match: true` fails the gate. Non-empty output alone is
not accepted.

The VM summary contains module uses, function names and bytecode lengths. **It is
not full bytecode-instruction, VM-execution, or native-dispatch parity.** The
broader historical 16-file optimizer and 17-file VM corpus comparisons remain
distinct from this strict hello/xor/tour gate; see
[docs/compiler/bootstrap.md](../docs/compiler/bootstrap.md).

## Reference security regression

The Python reference security tests also passed after aligning `hkdf_expand`
with RFC 5869's minimum-PRK rule (0, 1, and 31-byte keys are rejected):

```bash
python3 -m unittest tests.security.test_crypto_primitives -q
# Ran 20 tests — OK
```

The complete-suite command and current result are recorded in
[STATUS.md](../STATUS.md). The generated repository inventory is refreshed with
`python3 tools/independence_audit.py --write` and checked with `--check`.
