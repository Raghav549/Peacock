# Native cryptographic primitives and bootstrap parity ledger — 2026-12-25

## Status and boundary

`bootstrap/portable/गूढलेख.सूत्र` is the one PEACOCK-source implementation of the
primitives listed below. `bootstrap/portable/रक्षासङ्केत.सूत्र`, which used to
carry a separate arithmetic-only SHA-256, HMAC-SHA256 and HKDF, now only keeps
its seven function names as calls into `गूढलेख`. Both are embedded by
`tools/embed_native.सूत्र` into `bootstrap/library.inc`. `तन्त्रजाल.सूत्र` still has
its own SHA-256 for model files. The algorithms execute as PEACOCK source on
the native runtime; no Python or C implementation is in the native path. Python
files under `peacock/security/` and `tests/security/vectors.py` are reference
tooling and fixtures.

This increment is **experimental known-answer and fault verification**, not an
independent cryptographic review. It does not claim constant-time execution,
side-channel resistance, secure-key erasure, or suitability to replace a reviewed
cryptographic library. The module rejects bytes outside 0..255, invalid HKDF
output lengths, and HKDF-Expand keys shorter than the 32-byte SHA-256 digest.

## Native regression coverage

`tests/native/security.सूत्र` is run by `tests/native/run.सूत्र` and checks:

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
  returns false rather than raising. A public key or an `R` of small order
  (order 1, 2, 4 or 8: eight times the point is the identity) is rejected too.
  Without that check the identity as public key accepts `(R = S·B, S)` for
  every message. `गूढलेख_हस्ताक्षर_कुञ्चिकावैधता` applies the key checks on their
  own; keyfiles and `--trust` keys go through it. RFC 8032 permits both the
  strict and the permissive behaviour, so a signature that a permissive
  verifier accepts under a small-order key is refused here.
- **X25519** rejects an all-zero shared secret (RFC 7748 §6.1).
- The field arithmetic follows the TweetNaCl layout (16 limbs of 16 bits) and
  the Poly1305 code the 26-bit-limb layout; both keep every intermediate inside
  a signed 64-bit integer, and PEACOCK's overflow fault (PE4004) would trap any
  violation instead of silently wrapping.

### What was verified

`tests/native/cryptography.सूत्र` (run by `tests/native/run.सूत्र`) checks **95**
known answers and fault cases: FIPS 180-4 examples and padding boundaries for
both hashes; RFC 4231 cases 1, 2 and 6; RFC 5869 A.1; RFC 7914 §11 PBKDF2
vectors, including 4096 iterations; RFC 8439 §2.3.2, §2.4.2, §2.5.2 and §2.8.2;
RFC 7748 §5.2 and §6.1; RFC 8032 §7.1 tests 1, 2, 3 and SHA(abc); tampered tags,
ciphertext and associated data; wrong keys and lengths; a malleable `S + L`
signature; non-canonical and off-curve public keys; a low-order X25519 point;
malformed hex, UTF-8 and keyfiles; and that an existing keyfile is not
overwritten and keeps mode 0600.

`tests/native/differential.सूत्र` (also run by `tests/native/run.सूत्र`) checks
**452** seeded cases from `tests/fixtures/crypto/differential.txt`. The expected
values are recomputed by the native reference generator
`tests/fixtures/crypto/generate.सूत्र` (seed 20261227), whose independent
implementations of each primitive were cross-checked against OpenSSL; the test itself
reads only the checked-in file and runs no other language. The cases cover both
hashes at every padding boundary, HMAC with short, block-sized and long keys,
HKDF up to the 8,160-byte limit, PBKDF2, ChaCha20-Poly1305 sealing and opening,
thirty forged ciphertexts (changed text, tag, associated data, nonce or key),
X25519 including seven small-order points that must be refused, and Ed25519
key derivation, signing and fifty verification cases (changed message, `R`,
`S`, `S + L`, wrong key, truncated signature). Changing any expected value, any
verification verdict, or the number of lines makes the test fail; this was
checked.

An earlier differential run of 391 cases against the Python reference was not
kept: neither its generator nor its cases were checked in, so it cannot be
reproduced. The 452 cases above replace it. Keyfiles and signatures were also
exchanged in both directions between `tools/kunchika.सूत्र` and the Python
reference during development.

Platforms: Linux x86-64 executed natively here. The hosted workflow
`Native self-hosted` ran the same regressions, including the `kunchika` and
`beej` sessions, on Linux x86-64, Linux AArch64, Windows x86-64, Windows ARM64,
macOS x86-64 and macOS ARM64 (run 51835758822, commit `ae7d2b1`; again with the integer cases in run
51895489601, commit `1d2b3f9`; again with the small-order cases, the `mayura`
session and the process test in run 51921758072, commit `c62ae96`).

### Limits

- **Not independently reviewed.** Known answers show the functions compute the
  right values; they do not show the absence of side channels or misuse hazards.
- **No constant-time guarantee.** The trace measurements below found no
  secret-dependent branch, memory address or division operand in the runs that
  were compared. That is evidence about those runs on two instruction sets, not
  a proof and not a statement about caches, speculation, power or any
  particular processor. See "Trace evidence" for what is and is not covered.
- **Secret erasure needs a call.** `गूढलेख_शून्यीकरणम्` zeroes one list in
  place. Copies that the library and the runtime make while working (hash
  schedules, padded keys, clamped scalars, strings) stay in freed memory until
  the program calls `प्रक्रिया.स्मृतिमार्जनम्()`. `kunchika` and `beej` call it
  before exit; a program that uses `गूढलेख` directly must call it itself. See
  "Residue after use".
- **Native-only.** The Python reference and the C VM do not implement the
  bitwise words, so they cannot load `गूढलेख`, nor `रक्षासङ्केत`, which now
  calls it.
- **Windows permission checks are narrow.** `सञ्चय.गुप्तपठन` accepts only the
  exact DACL that `सञ्चय.गुप्तलेखन` writes (protected, one owner-rights entry).
  A file that is private by some other arrangement of ACLs is refused; copy the
  secret into a file made by `kunchika keygen` or `beej passphrase`.
- **The check and the read are separate steps on Windows** (query the DACL,
  then read through the same handle). On POSIX the check uses `fstat` on the
  open descriptor.
- **`.बीज` has two implementations.** The native container
  (`docs/security/beej-native.md`) reads and writes versions 1, 2 and 3, and
  the native driver `mayura` builds, verifies, compiles and runs sealed
  source. `peacock build` and `peacock run` still use the Python code for
  versions 1 and 2 and do not read version 3; `mayura` does not execute the
  compiled JSON payload that `peacock build` writes.
- **The trace and residue tables below were measured with an earlier
  compiler** (SHA-256 `9eaf7c22…`). Since then only Ed25519 verification and
  key validation changed in `गूढलेख`, both of which handle public data; the
  measurements were not repeated, and `mayura` was not measured at all.
- With a random 96-bit nonce, do not seal more than about 2^32 messages under
  one key with `गूढलेख_पेटिकागोपनम्`.

## Trace evidence

**Question.** Does the machine code that `सङ्कलक` emits for `गूढलेख` take a
different path, touch different memory, or divide different numbers when only
the secret changes?

**Method.** `tools/evidence/ct_probe.सूत्र` runs one operation between two
markers. `tools/evidence/ct_trace.sh` runs it under a CPU emulator
(`tools/evidence/elfrun.py`, Unicorn) several times with secrets of equal
length and compares three hashes taken between the markers: every basic block
executed, every data address read or written (`--mem`), and the operands of
every division instruction executed (`--div`; division is the one instruction
the compiler emits whose duration depends on its operands on common
processors). Two controls with deliberately leaky code in the probe (an
early-exit comparison, a division by secret bytes) must come out different, and
do.

**Result.** Compiler SHA-256 `9eaf7c22…88285cd5`, 4,798,188 bytes.

| Operation | Secrets compared | x86-64 blocks | AArch64 blocks | Memory accesses | Divisions | x86-64 | AArch64 |
|---|---|---|---|---|---|---|---|
| constant-time comparison | 4 | 397 | 404 | 956 | 3 | same | same |
| SHA-256 | 3 | 13,810 | 13,946 | 33,995 | 31 | same | same |
| SHA-512 | 3 | 99,552 | 99,926 | 151,053 | 91 | same | same |
| HMAC-SHA-256 | 4 | 52,654 | 53,438 | 133,581 | 104 | same | same |
| PBKDF2 (few iterations) | 3 | 106,692 | 108,343 | 290,592 | 201 | same | same |
| AEAD seal | 4 | 32,409 | 33,130 | 86,419 | 71 | same | same |
| AEAD open, valid tag | 3 | 35,836 | 36,557 | 92,520 | 81 | same | same |
| AEAD open, wrong tag | 3 | 23,531 | 23,952 | 57,179 | 60 | same | same |
| X25519 | 4 | 21,097,758 | 21,991,122 | 53,149,250 | 35,777 | same | same |
| X25519 public key | 3 | 21,099,184 | 21,992,553 | 53,151,767 | 35,782 | same | same |
| Ed25519 public key | 4 | 37,064,657 | 38,564,469 | 91,965,052 | 64,746 | same | same |
| Ed25519 sign | 4 | 74,320,622 | 77,323,066 | 184,331,757 | 129,545 | same | same |
| control: early-exit comparison | 2 | 328 | 344 | 607 | 3 | differs (required) | differs (required) |
| control: division by secret bytes | 2 | 1,969 | 2,016 | 3,698 | 40 | differs (required) | differs (required) |

Both runs ended with status 0: all twelve operations gave identical block,
memory-address and division-operand hashes across their secrets on both
instruction sets, and both controls differed. Memory-access and division counts
are the same on the two instruction sets; block counts differ because the code
generators differ. No division had operands the tool could not capture.

**One false alarm, kept here because it shows what the tool sees.** The first
run reported differences for three operations. The cause was in the probe, not
in `गूढलेख`: the runtime allocates a one-character string the first time each
character is indexed, so parsing an all-zero secret left the heap in a
different state from parsing a secret with sixteen distinct hexadecimal digits,
and the allocator later refilled a size class at a different moment. The probe
now touches all sixteen digits before the first marker.

**What this does not show.**

- Three or four secrets per operation were compared, including all-zero and
  all-one keys. Other secrets were not.
- The emulator records which instructions ran. It does not model time. Whether
  multiplication, shifts or loads take constant time is a property of the
  processor.
- No garbage collection happened inside a measured window (each operation
  allocates less than the collector's threshold). The collector scans the stack
  conservatively, so its path does depend on the values it finds there. A long
  computation on secrets that triggers a collection is not covered.
- Operations on public data (verification, hex parsing, key files) are not
  measured and are not meant to be constant-time.
- Windows and macOS binaries use the same code generator but were not traced.
- This is emulator output. It is supplementary evidence, not a hardware
  measurement, and it is not an independent review.

The tools need Python with `unicorn`, `capstone` and `cryptography`. They are
not part of the build or of `tests/native/run.सूत्र`.

```bash
python3 -m venv /tmp/venv && /tmp/venv/bin/pip install unicorn capstone cryptography
PYTHON=/tmp/venv/bin/python bash tools/evidence/ct_trace.sh build/sankalak/sankalak /tmp/ct --mem --div
PYTHON=/tmp/venv/bin/python bash tools/evidence/ct_trace.sh build/sankalak/sankalak /tmp/ct-a64 --mem --div --target linux-aarch64
```

## Residue after use

**Question.** After a program has finished using a key, is the key, or
something derived from it, still in the process's memory?

**Method.** `tools/evidence/wipe_scan.sh` runs a program under the same
emulator and, at a chosen point, searches every mapped byte of the process
(image, heap, both stacks, 44 to 46 MB) and the general registers for the
secret and for values derived from it, in the forms `गूढलेख` holds them: byte
lists, the SHA-256 and SHA-512 message schedules, the padded HMAC keys, the
ChaCha20 key words, the clamped scalars, the Ed25519 expanded key, prefix and
nonce, and the HKDF and PBKDF2 outputs (`tools/evidence/wipe_patterns.py`).

**Result.**

| Case | Forms searched | Found, x86-64 | Found, AArch64 |
|---|---|---|---|
| Probe: the secret operations of `गूढलेख`, no wipe (control) | 61 | 48 | 48 |
| Probe: the same, then `प्रक्रिया.स्मृतिमार्जनम्()` | 61 | 0 | 0 |
| `kunchika sign` at process exit (the tool calls the wipe) | 45 | 0 | 0 |
| `kunchika sign` built without the wipe call, at exit (control) | 45 | 34 | 34 |

Without the wipe, key material was found in most of the listed forms even
though the library zeroes the lists it names: the copies live in freed memory
and in dead stack frames. After `प्रक्रिया.स्मृतिमार्जनम्()` none of the listed
forms was found, on either instruction set. Before the Ed25519 temporaries were
named and zeroed (see the changelog), the two no-wipe rows read 52 and 39; the
explicit zeroing removed some copies and the wipe removes the rest.

Raw output of these runs and of the trace runs is not checked in; the commands
below reproduce it.

**What the wipe does.** It runs a collection, then writes zeros over every free
heap cell, every free heap page, the unused tail of large objects, and 256 KiB
of the program stack below the caller.

**What it does not do.**

- It does not touch live objects or the callers' stack frames. A secret that is
  still referenced stays.
- It does not clear vector registers, and the scan does not look at them.
- Only the listed forms are searched. Intermediate curve points are not on the
  list because they cannot be predicted without reimplementing the ladder.
- Copies outside the process (the page cache of a keyfile, swap, a core dump
  taken earlier) are out of reach.
- The scan is one emulated run per case on Linux. The wipe runs on all six
  targets (`tests/native/wipe.सूत्र` checks on each that it leaves live data,
  the free lists and deep call stacks intact), but its effect on memory was
  observed only under the emulator.

```bash
PYTHON=/tmp/venv/bin/python bash tools/evidence/wipe_scan.sh build/sankalak/sankalak /tmp/wipe
PYTHON=/tmp/venv/bin/python bash tools/evidence/wipe_scan.sh build/sankalak/sankalak /tmp/wipe-a64 --target linux-aarch64
```

## Fixed-point and execution evidence

The latest local compiler fixed point is **4,823,876 bytes**. Both commands
completed their stage comparisons and produced byte-identical `sankalak`
binaries (SHA-256 `4fec41d2ef2c0d4ee0a33bc757adb8e217712226d2208f13dcc00721a89fc4db`):

```bash
bash tools/native-compiler.sh /tmp/peacock-current-native-fixed
bash tools/native-compiler.sh /tmp/peacock-current-c-fixed --c-seed
cmp /tmp/peacock-current-native-fixed/sankalak \
    /tmp/peacock-current-c-fixed/sankalak
```

The checked-in seed was regenerated from these sources through the native route
(`tools/regenerate-seed.sh WORK`; three commits, each one step from the seed of the commit before): 123,865
bytes compressed, 607,820 bytes, SHA-256
`947f18b0d642d22def11075f68c9bb172755d6907fd10460681ef0a4bb1f7fa9`. The C route
(`--c-seed`) produces the same seed bytes.
It is the bare fixed point of `सङ्कलक/`, and the cross-build in CI fails if it
stops being so. The C-seed route is bootstrap evidence, not a C implementation
of the crypto module.

A second embedding into a temporary directory matched both checked-in includes:

```bash
build/native-compiler-out/sankalak tools/embed_native.सूत्र -o build/embed-native
build/embed-native /tmp/peacock-current-embed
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
गूढलेखपरीक्षा: सिद्धम् (111 ज्ञातोत्तराणि)
बीजकोशपरीक्षा: सिद्धम्
native registry, neural, binary64/resume, exact-rational, tensor, security, bitwise, integer, serialization, cryptography, memory-wipe, differential, signing-tool, artifact, digest-parity, process, and protected-source driver regressions: ok
```

Command:

```bash
./run /tmp/peacock-current-native-fixed/sankalak \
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
`tools/independence_audit.सूत्र --write` (seed-built) and checked with `--check`.
