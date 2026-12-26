# Native migration matrix

Last updated: 2026-12-26, branch `arena/e2a69d01-peacock`.

This file tracks the move from the Python reference and the C seed to code written in PEACOCK and compiled by `सङ्कलक`. It is a working list, not a claim of completion.

**The migration is not complete.** `research/foreign-code-ledger.txt` lists the foreign-language code that remains: 126 legacy implementation files (39,150 lines, almost all Python and C) and 87 legacy test files (14,053 lines). The Python reference is still the only implementation of most of the language surface, of the AI stack, and of the main test suite.

## How to read the tables

- **Status**: *done* means a native implementation exists and a test in `tests/native/run.sh` covers it. *partial* means a native implementation exists with the gap named under Blocker. *open* means there is no native implementation.
- **Platform result**: "six targets" means the hosted workflow `Native self-hosted` executed the test on Linux x86-64, Linux AArch64, Windows x86-64, Windows ARM64, macOS x86-64 and macOS ARM64 hardware, in the run named. "x86-64 local" means it ran only in the development sandbox. "emulator" means supplementary evidence from `tools/evidence/`, never a hardware result.
- **Commit**: the commit that introduced the native replacement.

## 1. Artifact security (`.बीज`)

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Container v1/v2 read and write | `peacock/runtime/artifact.py` | `bootstrap/portable/बीजकोश.सूत्र` | `tests/native/artifact.सूत्र` (byte-identical fixtures) | six targets, run 51895489601 | `e4583be` | done |
| Container v3 (PBKDF2 stretching, key commitment, per-record AEAD bound to position, name and sequence, Ed25519 signature) | none (new) | `बीजकोश.सूत्र`; format in `docs/security/beej-native.md` | same; 60 rejection cases; independent reference `tests/fixtures/beej/reference.py` | six targets, run 51895489601 | `e4583be`, `ae7d2b1` | done |
| Artifact CLI | `peacock build --sign/--encrypt`, `peacock run` | `tools/beej.सूत्र` | `beej` session in `tests/native/run.sh` | six targets, run 51895489601 | `e4583be` | partial: the `peacock` CLI still calls the Python container and cannot read v3 |
| Key generation, signing, verification | `peacock keygen`, `peacock/security/` | `tools/kunchika.सूत्र` | `kunchika` session in `run.sh` | six targets, run 51895489601 | `a625e2d` | done |
| Rollback protection | none | `--min-sequence` in `beej` | rejection cases in `artifact.सूत्र` | six targets | `e4583be` | partial: the minimum is supplied by the caller; no stored state |
| Unsigned, unencrypted v3 artifact | — | — | — | — | — | open: accepted when its digest is recomputed; use `--require-signature` |
| Streaming of large artifacts | — | — | — | — | — | open: the whole file is held in memory |

## 2. Cryptography (`गूढलेख`, experimental, not reviewed)

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| SHA-256/512, HMAC, HKDF, PBKDF2, ChaCha20-Poly1305, X25519, Ed25519 | `peacock/security/*.py`, `hashlib` | `bootstrap/portable/गूढलेख.सूत्र` | `tests/native/cryptography.सूत्र`, 95 published vectors and fault cases | six targets, run 51895489601 | `a625e2d` | done |
| Differential corpus | 391 unrecorded cases | 452 seeded cases, `tests/fixtures/crypto/` | `tests/native/differential.सूत्र` | six targets, run 51904912642 | `b8a90d5` | done |
| Constant-flow evidence | none | `tools/evidence/ct_trace.sh` (blocks, memory addresses, division operands; two leaky controls) | 12 operations, 3–4 secrets each | emulator, x86-64 and AArch64 | `4597605` | partial: evidence for the compared runs only; no timing model; not a proof (`research/native-security.md`) |
| Erasure of key residue | none | builtin `प्रक्रिया.स्मृतिमार्जनम्()`; called by `kunchika`, `beej` | `tests/native/wipe.सूत्र` (function); `tools/evidence/wipe_scan.sh` (effect) | function: six targets, run 51904912642; effect: emulator | `53e2278` | partial: live objects, caller frames and vector registers are not cleared |
| Key and encoding validation | — | canonical `S`, canonical and on-curve public key, all-zero X25519 result refused, byte range and length checks | `cryptography.सूत्र`, `differential.सूत्र` | six targets, run 51904912642 | `a625e2d`, `b8a90d5` | partial: small-order Ed25519 public keys are accepted, as RFC 8032 allows |
| Independent review | — | — | — | — | — | open: none has taken place. Needs a qualified external reviewer |
| `रक्षासङ्केत` consumers | separate arithmetic-only SHA-256/HMAC/HKDF in `रक्षासङ्केत.सूत्र` | `रक्षासङ्केत` is seven calls into `गूढलेख`; `resume.सूत्र` imports `गूढलेख` | `tests/native/security.सूत्र` (RFC vectors through the old names), `resume.सूत्र` | six targets, run 51904912642 | `436cfdf` | done. `तन्त्रजाल.सूत्र` still has its own SHA-256 for model files: open |

## 3. Platform security

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| OS entropy | `os.urandom` | `प्रक्रिया.यादृच्छिकाष्टकाः`: `getrandom`, `/dev/urandom` (macOS), `BCryptGenRandom`; no fallback | `cryptography.सूत्र`, `kunchika keygen` | six targets, run 51895489601 | `f3ab5a2` | done |
| Owner-only secret files | `os.open(…, 0o600)` | `सञ्चय.गुप्तलेखन`, `सञ्चय.गुप्तपठन` (exclusive create, no symlinks, owner and mode check; protected DACL on Windows) | POSIX mode and `icacls` checks in `run.sh` | six targets, run 51895489601 | `f3ab5a2` | partial: on Windows only the exact DACL the writer creates is accepted, and the check and the read are two steps on one handle |

## 4. Language and compiler

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Bitwise words `उभय अन्यतर विषम वामगति दक्षिणगति व्यत्यय` | none | `सङ्कलक/`; specified in `docs/language/integers.md` | `tests/native/bitwise.सूत्र` | six targets, run 51895489601 | `247cfcc` | done |
| Modular words, logical shift, rotation | hand-written masks | `चक्रयोग चक्रान्तर चक्रगुण शून्यगति वामावर्त दक्षिणावर्त` | `tests/native/integer.सूत्र` (2,765 cases) | six targets, run 51895489601 | `1d2b3f9` | done |
| Base-16 and base-2 literals | none | `०ष…`, `०द…` | same | six targets, run 51895489601 | `1d2b3f9` | done |
| Unsigned, checked, saturating, multiword, byte-order, modular arithmetic | none | `bootstrap/portable/सूक्ष्माङ्क.सूत्र` | same | six targets, run 51895489601 | `1d2b3f9` | done as a library; there is no unsigned type |
| Big integers | Python `int` | `bootstrap/portable/महासङ्ख्या.सूत्र` | `tests/native/fractions.सूत्र` | six targets | earlier | done |
| Binary serialization; byte-list fill, copy, slice, compare, search | `struct`, `bytes` in Python | `bootstrap/portable/अष्टकक्रम.सूत्र` (`docs/language/serialization.md`) | `tests/native/serialization.सूत्र`: hand-computed encodings, 28 rejections, 4,000 round trips | six targets, run 51904912642 | `436cfdf` | done as a library |
| Byte-array type, raw memory access | — | — | — | — | — | open: bytes are `सूची<पूर्णाङ्क>`, one 64-bit cell per byte; no packed storage, no pointers. Needs a compiler and runtime change |
| SIMD and architecture-specific instructions | — | — | — | — | — | open |
| Sanskrit number words, Pandulipi syntax, historical numerals, Paninian rules in the native compiler | `peacock/vyakarana/`, `peacock/frontend/` | — | — | — | — | open: Python reference only |
| Python reference and C VM support for the operator words | — | none planned | — | — | — | will not be done: the instruction is to migrate, not to extend the legacy implementations |

## 5. Self-hosting

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Compiler | `peacock/compiler/`, `bootstrap/seed.c` | `सङ्कलक/` | `tools/native-compiler.sh` (stage1 = stage1-self, stage2 = stage3) | six targets self-compile, run 51895489601 | earlier | done |
| Seed derivable from source | 85,491-byte seed of an earlier compiler | seed = bare fixed point of `सङ्कलक/` (599,484 bytes); `tools/regenerate-seed.sh` | `--require-current-seed` in the CI cross-build; native and C routes give the same seed and the same compiler | hosted cross-build, run 51904912642 | `53e2278` | done. The C route remains as an independent cross-check, not as a build requirement |
| ELF, PE32+, Mach-O output on x86-64 and AArch64 | — | `सङ्कलक/निष्पाद्यम्.सूत्र` | every `run.sh` program | six targets, run 51895489601 | earlier, `e4583be` | done |
| Build without C or Python | — | restricted-PATH job in `Native self-hosted` | cross-build job | Linux x86-64 hosted | earlier | done for the compiler; the `peacock` CLI and the main test suite still need Python |

## 6. Libraries, tools, AI engine

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| 174 original catalogued functions | `peacock/runtime/` | `bootstrap/portable/*.सूत्र` | native registry regression | six targets | earlier | done |
| Exact rationals, flat tensors, dense networks, resume | `peacock/intelligence/` (part) | `भिन्नाङ्क`, `सङ्ख्यमात्रिका`, `तन्त्रजाल` | `fractions`, `tensor`, `neural_roundtrip`, `resume` | six targets | earlier | partial: see next row |
| General tensor engine, autodiff, optimizers, layers, attention, checkpoints, training | `peacock/intelligence/` (14 files) | — | — | — | — | open. No gradient-check or convergence test exists for a native general engine |
| Assistant model | `assistant/*.c`, `assistant/train.py` | — | — | — | — | open: trained by Python, run by C |
| 1,153 expanded catalogue commands | `peacock/math/` | — | — | — | — | open: Python reference only |
| Formatter | `peacock/tools/formatter.py` | embedded `bootstrap/formatter.inc` | `run.sh` | six targets | earlier | done |
| Debugger, profiler, package manager, linter, build system, language server, notebook | `peacock/tools/`, JavaScript | — | — | — | — | open |
| Test suite | `tests/**/*.py` (1,018 tests) | `tests/native/run.sh` (15 test programs and the `kunchika` and `beej` sessions) | — | six targets | — | partial: the native runner covers the rows marked done; everything else is tested only through Python |

## 7. Continuous integration

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Six-target native execution | — | workflow `Native self-hosted` | — | run 51895489601 at `1d2b3f9`: all six passed | earlier | done. macOS ARM64 runners are sometimes not allocated in time; that cancels the job and needs a re-run |
| Guard against new Python or C | `tools/independence_audit.py --check` (inventory drift only) | `tools/foreign_guard.sh`, ledger, job `foreign-guard` | negative tests run by hand (new file, grown file, new C file, stale ledger; shrinking and evidence files allowed) | hosted job, run 51904912642 | `0a00857` | done. It counts lines; it cannot judge whether a PEACOCK file is a thin wrapper |
| `Native release` workflow | `.github/workflows/native-preview.yml` | — | — | fails on `main` in 27 s | — | cause found: `assistant/model.inc` on `main` is stale, so the `git diff --exit-code` step fails. It is regenerated on this branch; the workflow runs only for `main` and pull requests, so the fix is unverified until a pull request is opened |

## Documentation still out of date

- Some pages still describe Linux AArch64 as emulator-only.
- `research/native-neural.md` and `research/native-tensor.md` carry older fixed-point numbers.
- `docs/implementation-matrix.md` and `docs/platforms/README.md` predate the six-target runs.
