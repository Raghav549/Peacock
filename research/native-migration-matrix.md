# Native migration matrix

Last updated: 2026-12-26 (arbitrary-axis/batched tape increment), branch `arena/b538f0fc-peacock`.

This file tracks the move from the Python reference and the C seed to code written in PEACOCK and compiled by `सङ्कलक`. It is a working list, not a claim of completion.

**The migration is not complete.** `research/foreign-code-ledger.txt` lists the foreign-language code that remains: 125 legacy implementation files (39,183 lines, almost all Python and C) and 87 legacy test files (14,129 lines). The Python reference is still the only implementation of most of the language surface, of the AI stack, and of the main test suite.

## How to read the tables

- **Status**: *done* means a native implementation exists and a test in `tests/native/run.सूत्र` covers it. *partial* means a native implementation exists with the gap named under Blocker. *open* means there is no native implementation.
- **Platform result**: "six targets" means the hosted workflow `Native self-hosted` executed the test on Linux x86-64, Linux AArch64, Windows x86-64, Windows ARM64, macOS x86-64 and macOS ARM64 hardware, in the run named. "x86-64 local" means it ran only in the development sandbox. "emulator" means supplementary evidence from `tools/evidence/`, never a hardware result.
- **Commit**: the commit that introduced the native replacement.

## 1. Artifact security (`.बीज`)

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Container v1/v2 read and write | `peacock/runtime/artifact.py` | `bootstrap/portable/बीजकोश.सूत्र` | `tests/native/artifact.सूत्र` (byte-identical fixtures) | six targets, run 51895489601 | `e4583be` | done |
| Container v3 (PBKDF2 stretching, key commitment, per-record AEAD bound to position, name and sequence, Ed25519 signature) | none (new) | `बीजकोश.सूत्र`; format in `docs/security/beej-native.md` | same; 60 rejection cases; independent native reference `tests/fixtures/beej/generate.सूत्र` | six targets, run 51895489601 | `e4583be`, `ae7d2b1` | done |
| Artifact CLI | `peacock build --sign/--encrypt`, `peacock run` | `tools/beej.सूत्र` | `beej` session in `tests/native/run.सूत्र` | six targets, run 51895489601 | `e4583be` | done for sealing and opening bytes; build and run are the next row |
| Build and run of protected source | `peacock build`, `peacock run`, `peacock/runtime/artifact.py`, `peacock/compiler/pipeline.py` | `सङ्कलक/मयूरः.सूत्र` (`mayura build`, `verify`, `compile`, `run`): compiler and container in one executable, source authenticated and decrypted in memory, local modules sealed with the entry | `mayura` session in `run.sh`: 3-module build, 11 refusals, compile, run with exit status, no temporary file left | six targets, run 51921758072 (`run` executed on the four Linux and macOS targets; refused as designed on the two Windows targets) | `ca98281`, `19d9ff4`, `c62ae96` | `run` works on the Windows targets too (CreateProcessW path in `प्रक्रिया.धावनम्`; executed on all six targets in run 51964388612). The `peacock` command is still Python. Artifacts from `peacock build` hold compiled JSON and are refused (PE5017) |
| Migration of version 1 and 2 artifacts | — | `beej migrate`: authenticate, then re-seal as version 3 without writing the payload; encryption never dropped silently | `run.sh` (v1 fixture migrated, signed, reopened, payload equal; encrypted v2 without a new passphrase refused) | six targets, run 51921758072 | `ca98281` | done for the container. A migrated legacy payload is still compiled JSON and not runnable natively |
| Key generation, signing, verification | `peacock keygen`, `peacock/security/` | `tools/kunchika.सूत्र` | `kunchika` session in `run.sh` | six targets, run 51895489601 | `a625e2d` | done |
| Rollback and replay protection | none | `--min-sequence`; `--state FILE` in `beej` and `mayura` stores the highest accepted sequence per artifact name in an owner-only file (`बीजकोश_स्मृतउद्घाटनम्`) | `run.sh`: older artifact refused after a newer one, same one accepted again, unauthenticated artifact and legacy version refused, missing state file is an error | six targets, run 51921758072 | `e4583be`, `ca98281` | partial: the state file is not protected against the local user, and no directory fsync is done (power-loss durability not claimed); the update itself is atomic — complete new state written to an owner-only temporary sibling, then one renameat2/MoveFileExW (`सञ्चय.नामान्तरणम्`) over it — so a process crash mid-update leaves either the old or the complete new state (`fee9a4d`) |
| Unsigned, unencrypted v3 artifact | — | — | — | — | — | open: accepted when its digest is recomputed; use `--require-signature` |
| Streaming of large artifacts | — | — | — | — | — | open: the whole file is held in memory |

## 2. Cryptography (`गूढलेख`, experimental, not reviewed)

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| SHA-256/512, HMAC, HKDF, PBKDF2, ChaCha20-Poly1305, X25519, Ed25519 | `peacock/security/*.py`, `hashlib` | `bootstrap/portable/गूढलेख.सूत्र` | `tests/native/cryptography.सूत्र`, 95 published vectors and fault cases | six targets, run 51895489601 | `a625e2d` | done |
| Differential corpus | 391 unrecorded cases | 452 seeded cases, `tests/fixtures/crypto/` | `tests/native/differential.सूत्र` | six targets, run 51904912642 | `b8a90d5` | done |
| Constant-flow evidence | none | `tools/evidence/ct_trace.sh` (blocks, memory addresses, division operands; two leaky controls) | 12 operations, 3–4 secrets each | emulator, x86-64 and AArch64 | `4597605` | partial: evidence for the compared runs only; no timing model; not a proof (`research/native-security.md`) |
| Erasure of key residue | none | builtin `प्रक्रिया.स्मृतिमार्जनम्()`; called by `kunchika`, `beej` | `tests/native/wipe.सूत्र` (function); `tools/evidence/wipe_scan.sh` (effect) | function: six targets, run 51904912642; effect: emulator | `53e2278` | partial: live objects, caller frames and vector registers are not cleared |
| Key and encoding validation | — | canonical `S`, canonical and on-curve public key, small-order public key and small-order `R` refused, all-zero X25519 result refused, byte range and length checks; `गूढलेख_हस्ताक्षर_कुञ्चिकावैधता` for keyfiles and `--trust` | `cryptography.सूत्र` (111 known answers: eight small-order encodings, two non-canonical ones, three forgeries that the unchanged code accepted), `differential.सूत्र` (452) | six targets, run 51921758072 | `a625e2d`, `b8a90d5`, `ca98281` | done |
| `तन्त्रजाल` SHA-256 | own arithmetic `शा२५६` + `बिट_*` helpers in `bootstrap/portable/तन्त्रजाल.सूत्र` | `गूढलेख_सार२५६` (native bitwise) — duplicate deleted (~140 lines), all 7 call sites migrated; `रक्षासङ्केत_शा२५६` was already a shim over गूढलेख | `tests/native/digest_parity.सूत्र` rewritten post-migration (shim agreement on 204 lengths + FIPS KATs incl. 10^6 x 'a'); `neural_roundtrip`/`resume` exercise the migrated digest paths | Linux x86-64 local; Python-VM coverage of तन्त्रजाल examples retired per path (b): xor/layernorm_demo/transformer_demo/tensors/spiral now run through native sankalak in `tests/integration/test_bootstrap_compiler.py` and native-determinism in `test_sankalak.py`, same output assertions | done (path b) |
| Independent review | — | — | — | — | — | open: none has taken place. Needs a qualified external reviewer |
| `रक्षासङ्केत` consumers | separate arithmetic-only SHA-256/HMAC/HKDF in `रक्षासङ्केत.सूत्र` | `रक्षासङ्केत` is seven calls into `गूढलेख`; `resume.सूत्र` imports `गूढलेख` | `tests/native/security.सूत्र` (RFC vectors through the old names), `resume.सूत्र` | six targets, run 51904912642 | `436cfdf` | done. `तन्त्रजाल.सूत्र` still has its own SHA-256 for model files: open |

## 3. Platform security

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| OS entropy | `os.urandom` | `प्रक्रिया.यादृच्छिकाष्टकाः`: `getrandom`, `/dev/urandom` (macOS), `BCryptGenRandom`; no fallback | `cryptography.सूत्र`, `kunchika keygen` | six targets, run 51895489601 | `f3ab5a2` | done |
| Owner-only secret files | `os.open(…, 0o600)` | `सञ्चय.गुप्तलेखन`, `सञ्चय.गुप्तपठन` (exclusive create, no symlinks, owner and mode check; protected DACL on Windows) | POSIX mode and `icacls` checks in `run.sh` | six targets, run 51895489601 | `f3ab5a2` | partial: verification happens on the open handle (fstat/DACL read on the same fd, so no path race); Windows creation itself builds the protected DACL in the CreateFileW lowering and verification requires that exact SDDL form. Remaining gap is execution evidence: Windows/macOS binaries are cross-built and header-inspected locally, not yet executed on native Windows/macOS hardware in this environment (CI matrix covers them) |

## 4. Language and compiler

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Bitwise words `उभय अन्यतर विषम वामगति दक्षिणगति व्यत्यय` | none | `सङ्कलक/`; specified in `docs/language/integers.md` | `tests/native/bitwise.सूत्र` | six targets, run 51895489601 | `247cfcc` | done |
| Modular words, logical shift, rotation | hand-written masks | `चक्रयोग चक्रान्तर चक्रगुण शून्यगति वामावर्त दक्षिणावर्त` | `tests/native/integer.सूत्र` (2,765 cases) | six targets, run 51895489601 | `1d2b3f9` | done |
| Base-16 and base-2 literals | none | `०ष…`, `०द…` | same | six targets, run 51895489601 | `1d2b3f9` | done |
| Unsigned, checked, saturating, multiword, byte-order, modular arithmetic | none | `bootstrap/portable/सूक्ष्माङ्क.सूत्र` | same | six targets, run 51895489601 | `1d2b3f9` | done as a library; there is no unsigned type |
| Big integers | Python `int` | `bootstrap/portable/महासङ्ख्या.सूत्र` | `tests/native/fractions.सूत्र` | six targets | earlier | done |
| Binary serialization; byte-list fill, copy, slice, compare, search | `struct`, `bytes` in Python | `bootstrap/portable/अष्टकक्रम.सूत्र` (`docs/language/serialization.md`) | `tests/native/serialization.सूत्र`: hand-computed encodings, 28 rejections, 4,000 round trips | six targets, run 51904912642 | `436cfdf` | done as a library |
| Process start | `subprocess` | builtin `प्रक्रिया.धावनम्` (fork/clone, execve, wait4 on Linux/macOS; CreateProcessW + WaitForSingleObject + GetExitCodeProcess via abstract 317/319/320/321 on Windows, with the MSVC command line quoted by `आधार_विन्डोकमान्द` in the runtime); `सञ्चय.गुप्तनिष्पाद्यलेखन`, `सञ्चय.लोपः` | `tests/native/process.सूत्र` (26 checks, same on every target) | all six targets execute the full native suite (run 51964388612), including this 26-check test on Windows x86-64 and ARM64 hardware; PE import grouping additionally parse-verified (CreateProcessW/WaitForSingleObject/GetExitCodeProcess under KERNEL32) | `ca98281`; Windows spawn in this commit | done: all six targets execute it. Note: the same change corrected the PE import ranges (`WSAStartup`/`BCryptGenRandom` were filed under the wrong DLLs); import indices unchanged |
| Byte-array type, raw memory access | — | — | — | — | — | open: bytes are `सूची<पूर्णाङ्क>`, one 64-bit cell per byte; no packed storage, no pointers. Needs a compiler and runtime change |
| SIMD and architecture-specific instructions | — | — | — | — | — | open |
| Sanskrit number words, Pandulipi syntax, historical numerals, Paninian rules in the native compiler | `peacock/vyakarana/`, `peacock/frontend/` | — | — | — | — | open: Python reference only |
| Python reference and C VM support for the operator words | — | none planned | — | — | — | will not be done: the instruction is to migrate, not to extend the legacy implementations |

## 5. Self-hosting

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Compiler | `peacock/compiler/`, `bootstrap/seed.c` | `सङ्कलक/` | `tools/native-compiler.sh` (stage1 = stage1-self, stage2 = stage3) | six targets self-compile, run 51895489601 | earlier | done |
| Seed derivable from source | 85,491-byte seed of an earlier compiler | seed = bare fixed point of `सङ्कलक/` (599,484 bytes); `tools/regenerate-seed.सूत्र` (seed-built) | `--require-current-seed` in the CI cross-build; native and C routes give the same seed and the same compiler | hosted cross-build, run 51904912642 | `53e2278` | done. The C route remains as an independent cross-check, not as a build requirement |
| ELF, PE32+, Mach-O output on x86-64 and AArch64 | — | `सङ्कलक/निष्पाद्यम्.सूत्र` | every `run.sh` program | six targets, run 51895489601 | earlier, `e4583be` | done |
| Build without C or Python | — | restricted-PATH job in `Native self-hosted`; `mayura` for build and run of sealed programs | cross-build job; `mayura` session | Linux x86-64 hosted | earlier, `ca98281` | done for the compiler and for `mayura`; the `peacock` CLI and the main test suite still need Python |

## 6. Libraries, tools, AI engine

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| 174 original catalogued functions | `peacock/runtime/` | `bootstrap/portable/*.सूत्र` | native registry regression | six targets | earlier | done |
| Exact rationals, flat tensors, dense networks, resume | `peacock/intelligence/` (part) | `भिन्नाङ्क`, `सङ्ख्यमात्रिका`, `तन्त्रजाल` | `fractions`, `tensor`, `neural_roundtrip`, `resume` | six targets | earlier | partial: see next row |
| General tensor engine, autodiff, optimizers, layers, attention, checkpoints, training | `peacock/intelligence/` (14 files) | — | — | — | — | open. No gradient-check or convergence test exists for a native general engine |
| Assistant frequency model | `assistant/train.py` (Python) | `tools/assistant-train.सूत्र` (native; byte-identical output verified against the Python trainer before retirement) | `tests/native/run.सूत्र` assistant-train section: reproduces checked-in `assistant/model.inc` (143 files, 48,168 entries) | Linux x86-64 local; release workflow builds it via `--c-seed` on all three OSes | `4eeeb2f` | training done natively; inference (`assistant/assist.c` suggest/fix/neural modes, `fit.c`, `mcp.c`) still C — open |
| 1,153 expanded catalogue commands | `peacock/math/` | — | — | — | — | open: Python reference only |
| Formatter | `peacock/tools/formatter.py` | embedded `bootstrap/formatter.inc` | `tests/native/run.सूत्र` | six targets | earlier | done |
| Debugger, profiler, package manager, linter, build system, language server, notebook | `peacock/tools/`, JavaScript | — | — | — | — | open |
| Test suite | `tests/**/*.py` (1,018 tests) | `tests/native/run.सूत्र` (17 test programs and the `kunchika`, `beej` and `mayura` sessions) | — | six targets | — | partial: the native runner covers the rows marked done; everything else is tested only through Python. The runner itself is native PEACOCK, seed-built |

## 7. Continuous integration

| Dependency | Path | Native replacement | Test | Platform result | Commit | Status and blocker |
|---|---|---|---|---|---|---|
| Six-target native execution | — | workflow `Native self-hosted` | — | run 51921758072 at `c62ae96`: all six passed (run 51920890865 at `ca98281` failed on five: wrong default target in `mayura`, backslash paths on Windows ARM64; both fixed in `19d9ff4`, `c62ae96`) | earlier | done. macOS ARM64 runners are sometimes not allocated in time; that cancels the job and needs a re-run |
| Guard against new Python or C | `tools/independence_audit.सूत्र --check` (inventory drift only) | `tools/foreign_guard.सूत्र` (seed-built), ledger, job `foreign-guard` | negative tests run by hand (new file, grown file, new C file, stale ledger; shrinking and evidence files allowed) | hosted job, run 51904912642 | `0a00857` | done. It counts lines; it cannot judge whether a PEACOCK file is a thin wrapper |
| `Native release` workflow | `.github/workflows/native-preview.yml` | — | — | fails on `main` in 27 s | — | cause found: `assistant/model.inc` on `main` is stale, so the `git diff --exit-code` step fails. It is regenerated on this branch; the workflow runs only for `main` and pull requests, so the fix is unverified until a pull request is opened |

## Documentation still out of date

- Some pages still describe Linux AArch64 as emulator-only.
- `research/native-neural.md` and `research/native-tensor.md` carry older fixed-point numbers.
- `docs/implementation-matrix.md` predates the six-target runs.
- The trace and residue tables in `research/native-security.md` were measured with compiler `9eaf7c22…` and have not been repeated for the current compiler; `mayura` has not been measured.

## Not started

These parts of the migration have no native implementation yet. Each needs compiler or library work of its own; none is blocked by an outside resource except where noted.

| Item | What is missing |
|---|---|
| Byte-array type, unsigned type, raw memory access for user code, SIMD | compiler and runtime changes |
| Sanskrit number words, Pandulipi syntax, historical numerals as **source literals** | library functions in `प्राचीनगणितम्` (`tests/native/numerals.सूत्र`) plus literal support in both lexers: positional digits (Devanagari, Bengali, Gurmukhi, Gujarati, Oriya, Tamil, Telugu, Kannada, Malayalam, Brahmi U+11066) and Brahmi/Kharoshthi additive signs are integer literals (`सङ्कलक/पदविभाग.सूत्र` `पद_दशमाङ्कमानम्`/`पद_योजनप्रकारः`; Python `peacock/compiler/lexer.py` `_additive_number`); seed regenerated (613,812 B), C-seed fixed point byte-identical | `tests/native/numeral-literals.सूत्र` + `tests/compiler/test_lexer.py` (`test_positional_digit_scripts`, `test_additive_numeral_literals`) | Linux x86-64 local (native + Python lexers); other targets via cross-built compilers from the same lexer source | done |
| `mayura run` and `प्रक्रिया.धावनम्` on Windows | `CreateProcessW`, `WaitForSingleObject`, `GetExitCodeProcess` in the PE import table and code generator |
| Multi-head attention, layernorm, tape optimizer (Adam), general N-D tensors | `रूपान्तरक_बहुशीर्षखण्डः` (per-head projections + `अवकलग्राफ_संयोजन` concat + output projection + residual) beside the single-head block; `अवकलग्राफ_स्तरमानकीकरण` layernorm op (per-node epsilon, exact reverse + forward tangents, finite-difference verified); `आदमस्थितिः`/`आदम_नव`/`आदम_चरण` bias-corrected Adam over tape leaves (state keyed by fixed parameter-list position, survives per-step graph rebuilds); two-head block + Adam: cross-entropy 1.86 -> 1.9e-05 in 60 steps; pre-norm block `रूपान्तरक_स्तरितखण्डः` (स्तरमानकीकरण inside the block) trained with Adam 1.89 -> 3.2e-04 in 50 steps (`transformer.सूत्र` phase 3); tape generality: `अवकलग्राफ_आकारबन्धन` reshape (element-count checked, copy-not-alias), `अवकलग्राफ_अक्षयोगसम` last-axis sum, `अवकलग्राफ_अक्षरमाध्य` last-axis mean (exact forward/reverse rules), and `रूपान्तरक_स्तम्भः` multi-layer pre-norm stacking; two-layer stack + Adam: 1.86 -> 2.8e-04 in 60 steps (`transformer.सूत्र` phase 4). arbitrary-axis reductions `अवकलग्राफ_अक्षयोगसम_अक्षेण`/`अवकलग्राफ_अक्षरमाध्य_अक्षेण` (negative axes normalised, axis stored per node), arbitrary-axis transpose `अवकलग्राफ_अक्षविपर्यय`, and broadcast batched matmul `अवकलग्राफ_पुंजआव्यूहगुणन` (right-aligned batch broadcast with broadcast-slice gradient accumulation), each with exact forward and reverse rules | `tests/native/tensor.सूत्र` (`परीक्षा_संयोजन`, `परीक्षा_स्तरमानकीकरण`, `परीक्षा_आकारबन्धन`, `परीक्षा_अक्षयोगसम`, `परीक्षा_अक्षयोगसम_अक्षेण`, `परीक्षा_अक्षविपर्यय`, `परीक्षा_पुंजआव्यूहगुणन`), `tests/native/transformer.सूत्र` phases 2-4 | six targets, run 51967478851 | multi-head/Adam/layernorm/pre-norm/multi-layer stacks done; arbitrary-axis reductions/transpose and batched matmul implemented and covered by the tensor regression (full native suite executed on all six hosted targets at `716cafc`, run 51967478851; the macos-arm64 job succeeded on attempt 3 after two ~15-minute no-runner cancellations with no steps executed) |
| Assistant inference (`assist` suggest/fix/neural, `fit`, MCP server) | native replacement for `assistant/assist.c`, `assistant/fit.c`, `assistant/mcp.c`; training already native (`tools/assistant-train.सूत्र`) |
| 1,153 expanded catalogue commands | native implementations; today Python only |
| Debugger, profiler, package manager, linter, build system, language server, notebook, test runner | native tools |
| Test suite without bash or Python | a native runner; `tests/native/run.सूत्र` is seed-built PEACOCK (retiring the Python suite remains) |
| Removal of `bootstrap/seed.c`, `peacock/native/*.c`, the C VM and the Python package | everything above |
| Independent security review of `गूढलेख` and `बीजकोश` | an external reviewer; cannot be done from inside the project |
| Constant-time evidence on hardware | measurements on physical processors; only emulator traces exist |
