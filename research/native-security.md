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

## Fixed-point and execution evidence

The latest local compiler fixed point is **4,512,756 bytes**. Both commands
completed their stage comparisons and produced byte-identical `sankalak`
binaries (SHA-256 `410a8b53dd7894e0671769c0a0a7c3f37823a2a878ba44482cb0bd869a6b7e61`):

```bash
bash tools/native-compiler.sh /tmp/peacock-current-native-fixed
bash tools/native-compiler.sh /tmp/peacock-current-c-fixed --c-seed
cmp /tmp/peacock-current-native-fixed/sankalak \
    /tmp/peacock-current-c-fixed/sankalak
```

The checked-in bootstrap seed remains the original **85,491-byte** compiler seed.
The C-seed route is bootstrap evidence, not a C implementation of the new crypto
module. No new hosted Windows, macOS or AArch64 execution claim is made.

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
native registry, neural, binary64/resume, exact-rational, tensor, and security regressions: ok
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
