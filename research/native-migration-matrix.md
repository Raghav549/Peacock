# Native migration matrix

Last updated: 2026-12-25, branch `arena/e2a69d01-peacock`.

This file tracks the move from the Python reference and the C seed to code
written in PEACOCK and compiled by `सङ्कलक`. It is a working list, not a claim
of completion. **The migration is not complete**: the repository still holds
197 Python files and 20 C files (`research/independence-audit.md`), and the
Python reference remains the only implementation of most of the language
surface.

Status words: **done** — implemented natively and covered by a test that
`tests/native/run.sh` runs; **partial** — a native implementation exists with
the stated gap; **open** — no native implementation.

## Compiler and runtime

| Item | Status | Evidence or gap |
|---|---|---|
| Self-hosted compiler, six targets | done | `tools/native-compiler.sh`; fixed point 4,732,156 bytes from both seed routes |
| Bitwise operators on `पूर्णाङ्क` | done | `tests/native/bitwise.सूत्र` |
| OS random source | done | Linux `getrandom`, macOS `/dev/urandom`, Windows `BCryptGenRandom` |
| Owner-only secret write and read | done | `सञ्चय.गुप्तलेखन`, `सञ्चय.गुप्तपठन`; POSIX mode and Windows DACL checks in `tests/native/run.sh` |
| Windows base relocations | done | canonical per-page table; windows-arm64 hosted run |
| Hexadecimal literals | open | the lexer accepts decimal only |
| Unsigned, checked and rotating integer operations as language features | open | written by hand in `गूढलेख` with shifts and masks |
| Fixed-width integer and byte-array types | open | bytes are `सूची<पूर्णाङ्क>`, eight bytes of storage per byte |
| Regenerating the checked-in seed from current sources | open | the seed is the original 85,491-byte compiler; compiler sources must not use the new operators until this is done |
| Reference VM and C VM support for the bitwise words | open | `गूढलेख`, `बीजकोश` and the tools below are native-only |

## Security

| Item | Status | Evidence or gap |
|---|---|---|
| SHA-256/512, HMAC, HKDF, PBKDF2, ChaCha20-Poly1305, X25519, Ed25519 | done | `tests/native/cryptography.सूत्र`, 95 known answers and fault cases |
| Key generation, signing, verification tool | done | `tools/kunchika.सूत्र`; keyfiles and signatures interoperate with Python |
| `.बीज` versions 1 and 2, read and write | done | `tests/native/artifact.सूत्र`, byte-identical fixtures |
| `.बीज` version 3 | done | same test; format in `docs/security/beej-native.md` |
| Artifact tool | done | `tools/beej.सूत्र`, end-to-end session in `tests/native/run.sh` |
| `peacock build --sign/--encrypt` and `peacock run` on the native path | open | the Python CLI still uses `peacock/runtime/artifact.py`; `सङ्कलक` does not produce or load `.बीज` |
| Constant-time behaviour | open | not claimed; no machine-code inspection has been done |
| Secret erasure | partial | lists are zeroed in place; runtime copies are not tracked |
| Independent review | open | none |
| Differential test corpus (391 cases against Python) | partial | run once during development; generator and cases are not checked in |
| `रक्षासङ्केत` consumers moved to `गूढलेख` | open | `tests/native/security.सूत्र` and `resume.सूत्र` still use the arithmetic-only module so that they run on all three implementations |
| Streaming reader for large artifacts | open | the whole file is held in memory |
| Stored rollback state | open | `--min-sequence` is supplied by the caller |

## Libraries, tools, AI engine

| Item | Status | Evidence or gap |
|---|---|---|
| 174 original catalogued native functions | done | `bootstrap/portable/*.सूत्र` (earlier work) |
| Exact rationals, flat tensors, dense networks with resume | done | `tests/native/fractions`, `tensor`, `neural_roundtrip`, `resume` |
| 1,153 expanded catalogue commands (`anka`, `tarka`, …) | open | Python reference only |
| General tensor and neural stack (autograd beyond the listed operations, convolution training at scale) | open | Python reference only |
| Assistant and AI engine | open | `assistant/` trains and runs through Python |
| Formatter | done | embedded through `bootstrap/formatter.inc` |
| Language server, playground, package tooling | open | Python and JavaScript |
| Test suite | partial | native runner covers the items above; the 1,021-test suite is Python |

## Continuous integration

| Item | Status | Evidence or gap |
|---|---|---|
| Hosted execution of the native runner on six targets | partial | workflow `Native self-hosted`; five targets passed at `e4583be`, macOS ARM64 got no runner (see `STATUS.md`) |
| A check that fails when a native tool or library gains a Python or C dependency | open | `tools/independence_audit.py --check` reports inventory drift only |
| `Native release` workflow | open | failing before this branch; not investigated |

## Documentation still out of date

- `DEPENDENCIES.md` and `docs/language/*` do not mention the bitwise words, the
  new builtins, `गूढलेख` or `बीजकोश`.
- Some pages still describe Linux AArch64 as emulator-only.
- `research/native-neural.md` and `research/native-tensor.md` carry older
  fixed-point numbers.
