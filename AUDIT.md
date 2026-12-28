# PEACOCK Repository Audit — 2026-11-03

**Addendum — 2026-12-28 (post-release fixes, latest):** four defects closed with source changes, regressions and captured results; no expectation was edited and no error was suppressed.

1. *Builtin divergence (finding C).* The C-seed compiler and the native compiler disagreed on twelve documented builtins. Source: `bootstrap/support.h` (+13 runtime entries: `math.tan`, `math.log2`, `math.trunc`, `math.round`, `math.round_int`, `math.abs_int`, `math.fabs`, `math.pow`, `math.fmin`, `math.fmax`, `math.clamp`, `math.pi`, `math.e`), `bootstrap/compiler.सूत्र` (registry entries, `परिसर` → `RANGE`, integer loop variable over a `सीमा`), seed regenerated. Result: `make -f bootstrap/Makefile builtins-parity` prints *C-seed and native profiles agree line for line* (`cmp` over two 40-line transcripts); `bootstrap/seed.c` = `build/native/one.c` = 83,012 bytes, SHA-256 `d877b14dc49b7c4435b3797f1d26b80c673f33465bcb195b378dbee24dd82449`; `make -f bootstrap/Makefile verify` green. `सङ्कलक/` sources were **not** touched, so `bootstrap/native/sankalak-linux-x86_64.gz` (133,389 bytes) remains the valid bare fixed point and was deliberately not regenerated.
2. *Rounding semantics.* `पूर्णीकरण` truncates; `गणित.पूर्णीत` rounds halves away from zero. Pinned in SPECIFICATION §4.1/§8.1/§8.2 and in both profiles' tests.
3. *Minimum-integer literal (finding B).* Both profiles reject a bare `९२२३३७२०३६८५४७७५८०८` (integer literals are bounded by 2^63−1) and both accept the documented spelling `- ९२२३३७२०३६८५४७७५८०७ - १`. Recorded as a language rule in SPECIFICATION §4.1, asserted in `tests/native/builtins.सूत्र` and `tests/native/run.सूत्र`. This is a documented limitation, **not** a fix: the parser does not fold the negation into the literal.
4. *Two new library modules.* `bootstrap/portable/छन्दस्.सूत्र` (prosody) and `bootstrap/portable/ज्योतिः.सूत्र` (astronomy, mean elements with an in-code disclosure block), both registered in `tools/embed_native.सूत्र`, embedded in `bootstrap/library.inc` (2,749,025 bytes, SHA-256 `7287c04b3130232087bcf3959140418d7b9fb4c04f7c806cb22ca7fbf48af924`), with `tests/native/छन्दस्.सूत्र`, `tests/native/ज्योतिः.सूत्र` and research notes `research/chandas.md`, `research/jyotisha.md`. The astronomy module computes mean positions only; its calendrical output carries no predictive claim.

Full-suite result for this pass: the native runner (`build/native-tests/runner build/native/sankalak`) exited 0 with the summary line naming *prosody, astronomy, builtin-parity*; `./bin/peacock test` was run after `make -f bootstrap/Makefile tools -j2` and its captured result is recorded in the session report and in [CHANGELOG.md](CHANGELOG.md). Assistant model retrained to 181 files / 94,766 entries so the self-training regression matches byte-for-byte. Known limitations unchanged elsewhere in this file, including the macOS matrix gap and the unaudited cryptography.

**Addendum — 2026-12-28 (0.17.0 recheck, supersedes the version-specific claims in the addenda below):** the native fixed point is **5,025,684 bytes** (SHA-256 `9092865bd90082e784114085010b09d6349073631918408f7cd2765fa629db72`); seed archive SHA-256 `2a3b8373…89ac`. The Python implementation was retired in slice 22 (`4ec7c4c`) — the statements below that "the `peacock` command, the AI stack and the main test suite remain Python" are superseded: CLI, AI stack and test suite are native PEACOCK at 0.17.0. Hosted run `52251193755` (2026-12-28) passed Ubuntu cross-build, the foreign-code guard, and the full native suite on Linux x86-64, Linux AArch64, Windows x86-64 and Windows ARM64; both macOS jobs were cancelled before a verdict and are recorded as pending, not passed. Full-suite local evidence: `./bin/peacock test` green (integer 2,765; serialization 4,000; crypto 111 known answers; differential 452; assistant self-training 176 files / 93,201 entries rebuilt byte-identically). Cryptography remains experimental and unaudited — see [`SECURITY.md`](SECURITY.md). The 0.17.0 audit also repaired release-tag resolution in `tools/preview.सूत्र` (root `VERSION` file replaces the retired `pyproject.toml`).

Historical snapshot. For the 0.16.0 source inventory, use the [generated audit](research/independence-audit.md); [current implementation status](STATUS.md) distinguishes all execution profiles. The native package check covers 24 top-level examples and records file hashes separately. The 1,327-command Python catalog and 2,185-symbol registry are not embedded wholesale in native executables. Auditing [सङ्कलक](docs/sankalak.md) requires a separate Linux fixed-point build and parity checks; counting files, generated symbols or native catalog keys alone does not establish full language independence.

The current fifteen-section scoped audit is [research/independence-sections.md](research/independence-sections.md); it records evidence and open boundaries rather than certifying Python retirement.

**Addendum — 2026-12-26 (second):** the local native fixed point is **4,823,876 bytes**, byte-identical from native-seed and C-seed routes (SHA-256 `4fec41d2ef2c0d4ee0a33bc757adb8e217712226d2208f13dcc00721a89fc4db`). New since the entry below: a native driver, `mayura`, that builds, verifies, compiles and runs sealed source without Python or C; process start in the native runtime for Linux and macOS (not Windows); stored replay state and artifact migration in `beej`; rejection of small-order Ed25519 keys. These ran on hosted Linux x86-64, Linux AArch64, Windows x86-64, Windows ARM64, macOS x86-64 and macOS ARM64 hardware (run 51921758072, commit `c62ae96`); process start and `mayura run` are refused on the two Windows targets because they are not implemented there. The `peacock` command, the AI stack and the main test suite remain Python, and nothing here has been independently reviewed.

**Addendum — 2026-12-26:** the local native fixed point is **4,798,188 bytes**, byte-identical from native-seed and C-seed routes (SHA-256 `9eaf7c22dbbd38d608a7af346eec6f19c71f44e7a670f92b9247dceb88285cd5`). The checked-in seed is now the bare fixed point of the compiler sources and CI fails if it drifts. `research/native-migration-matrix.md` lists what is native and what is still Python or C; `research/native-security.md` records the cryptography evidence and its limits. The paragraph below is the earlier addendum and its numbers are of that date.

**Addendum — 2026-12-25:** the local native fixed point is **4,732,156 bytes**, byte-identical from native-seed and C-seed routes (SHA-256 `5e1fbf42fc5e95fa18bd8a504f897b6ecaa8febb915afdabfd4e2f1687bef611`), with registry, neural, binary64/exact-resume, exact-rational, forward/reverse tensor and SHA-256/HMAC/HKDF regressions passing. Native dense construction now covers explicit input/output widths and Sanskrit activation names, general three-class Adam and SGD/MSE training, model-checkpoint reload, and exact stateful resume with dataset/model binding and malformed-sidecar rejection. The sidecar digest is unkeyed integrity protection, not keyed authentication. The refreshed six-target cross-build produced ELF/PE/Mach-O compilers and independent header inspection confirmed the machine fields. The current Linux x86-64 target also passed stage1=stage2=stage3=input, the full native runner, and hello execution; the other five targets were not executed locally. The hello/xor/tour seven-stage pipeline now requires verified stages, exact optimizer canonical-IR and VM module-summary equality, and byte-identical artifacts/stdout. The VM summary is not full instruction or native-dispatch parity. The test counts, broad-corpus lenient comparisons and missing-feature statements below remain historical evidence; see [research/native-neural.md](research/native-neural.md), [research/native-tensor.md](research/native-tensor.md), [research/native-security.md](research/native-security.md) and [docs/compiler/bootstrap.md](docs/compiler/bootstrap.md) for current scoped evidence and gates.

## Scope of the 0.16.0 recheck

The Python inventory below describes the reference path. To audit the independent build, inspect bootstrap/seed.c, compiler.सूत्र, the host headers and peacock/native/runtime.c. Compare two generations and run the kernel tests. Matching generated C alone cannot establish source correctness or binary provenance.

Branch: working tree at audit time (668 tests OK, skipped=2; all 8 selfhost kernels OK + 18 attention tests, causal/cross/decoder landed)

This file fulfills **Phase A — Audit** of the self-hosting migration strategy.

## 1. Python Dependency Graph

### Compiler & Language Front-end (authoritative, to be replaced by PEACOCK)
| Python module | LOC | Responsibility | Self-host replacement | Status |
|---|---|---|---|---|
| `peacock/compiler/lexer.py` | 412 | Unicode lexer, NFC, Devanagari digits, diagnostics | `selfhost/tokenizer.सूत्र` 235L + `selfhost/parser.सूत्र` 1142L lex stage | **done** — parity-tested, `selfhost/tokenizer.सूत्र` `OK` |
| `peacock/compiler/parser.py` | 766 | Recursive-descent parser, recovery | `selfhost/parser.सूत्र` 1142L | **done** — 15-file AST digest, strict errors (no recovery) |
| `peacock/compiler/tokens.py` | 159 | Token tables, `KNOWN_CAPABILITIES` | `selfhost/type_model` + `peacock/sanskrit.py` | **partial** — capability list duplicated in `host.py` |
| `peacock/compiler/types.py` | 206 | `PrimitiveType`, `Tensor<dtype,shape>` | `selfhost/type_model.सूत्र` 563L | **experimental** — typed AST probes, Python authoritative |
| `peacock/compiler/semantic.py` | 2110 | Scopes, return/capability/type checking, `अन्ते` unwind | `selfhost/type_model.सूत्र` | **partial** — covers `यत्न/गृह्ण/अन्ते` but not every native/member/model rule |
| `peacock/compiler/ir.py` | 873 | PIR: slots + virtual `regs`, labels/jumps | `selfhost/ir.सूत्र` 774L | **done** — 53 fns, 6376 instrs, 8 checks, 16-file digest |
| `peacock/compiler/bytecode.py` | 431 | Stack bytecode, `STORE_SLOT/BINOP/CALL/.../FINALLY`, `verify_image` | `selfhost/bytecode.सूत्र` 635L | **done** — 83 fns, 4702 instrs, 8 checks, 9+3 file digest |
| `peacock/compiler/optimizer.py` | 355 | 5-pass: const-fold, branch-fold, unreachable, peephole, DCE | `selfhost/optimizer.सूत्र` 650L | **done** — historical 16-file lenient IR digest; current hello/xor/tour gate requires exact canonical optimized-IR equality |
| `peacock/compiler/diagnostics.py` | 200 | `PE1xxx–PE6xxx` spans, `add_trace` | mirrored in PEACOCK via `क्षिप` + `VMFault` | **partial** — PEACOCK diagnostics not yet native |
| `peacock/compiler/pipeline.py` | 305 | `compile_source` orchestration | to be `peacock/tools/compile.सूत्र` | **missing** — still Python-only |
| `peacock/compiler/selfhost_*.py` | 287+407+253+197 | Differential oracles (IR/bytecode/optimizer/VM) | — | **done** — Python oracle, PEACOCK kernel under test |
| `peacock/sanskrit.py` | — | `INTERNAL_TO_SOURCE`, `LEGACY_KEYWORDS`, `surface` | needs PEACOCK lexer tables | **partial** |
| `peacock/tools/formatter.py` | — | `peacock fmt` | `selfhost/formatter.सूत्र` 169L | **done** — 8 fns, 1011 instrs |

### Runtime & VM (to be independent of Python objects)
| Module | LOC | Responsibility | Native boundary |
|---|---|---|---|
| `peacock/runtime/vm.py` | 745 | Stack VM, `Handler/Completion/Cleanup`, `Frame`, `CALL`, `TRY/CATCH/FINALLY`, `RET`, budgets (`max_steps=2M`, `max_call_depth=128`, `max_output=1M`), `HostPolicy` caps/fs | **PEACOCK kernel `selfhost/vm.सूत्र` 517L** — 40 fns, 5990 instrs, **9 checks**, single→multi-frame, `vm_host_has_grant`, `vm_invoke`, depth `गभीरता`, grants `अनुदानानि` |
| `peacock/runtime/host.py` | ~120 | `HostPolicy` (grants/root/max_tensor/max_dataset/max_epochs/max_file, `presenter`, `llm_runner`, `server_handles`) | C11 sandbox (`root` resolve, symlink TOCTOU best-effort) remains |
| `peacock/runtime/native.py` | 1664 | `NativeContext`, `call_native/call_method/get_property`, `native_capability/method_capability`, capability mapping per native, tensor/model/LLM/colour/canvas/scene dispatch | **staged** — PEACOCK VM stubs `CALL` only; full `native.py` still Python |
| `peacock/runtime/values.py` | — | `UNIT`, `RangeValue`, `StructInstance`, `Tensor` | Python objects as value repr (doc’d temporary) |
| `peacock/runtime/artifact.py` | — | `.बीज` verify/serialize (now includes `attention{is_causal}`, `decoder`, `cross_attention` layers) | Python `verify_image` still authoritative |
| `peacock/runtime/errors.py` | — | `VMFault`, `PanicError`, `ResourceLimitError`, `CapabilityError` | PEACOCK `क्षिप` + `PE4xxx` |
| `peacock/intelligence/*` | — | `tensor.py` (broadcast, autodiff, `causal_mask`/`scaled_dot_product_attention`), `layers.py` (Dense/LayerNorm/MHA/Transformer/CrossAttention/Decoder/positional_encoding, 827L), `training.py` (Dense/SGD/Adam, `.ज्ञान`), `gpu.py` (CPU/OpenCL), `llm.py`, `agent.py` | CPython-only; no PEACOCK tensor kernel yet; `causal`/`cross` not yet in selfhost IR |
| `peacock/frontend/*` | — | `colour.py` (sRGB/XYZ/Lab/Oklab/Oklch, CIEDE2000, gamut), `canvas.py`, `scene3d.py`, `ui.py`, `physics.py`, `spring.py`, etc. | Working but CPython; PEACOCK colour/3D APIs exist but not self-hosted |
| `peacock/platforms/*` | — | `headless.py`, `httpd.py`, `server.py`, `window.py`, `web.py` | Python hosts; PEACOCK `present.सूत्र` etc. use them |
| `peacock/native/*` | — | `builder.py`/`codegen.py` → deterministic C11, `peacock_run` ABI | C11 boundary allowed; VM-identical output verified |
| `peacock/cli.py` | — | `init/new/build/run/test/check/fmt/lint/package/install/doc/debug/train/infer/agent/scene/colour` | Python `argparse`; PEACOCK CLI staged |
| `peacock/vyakarana/*` | — | 3,983 sūtra texts, `sandhi.py` (20), `sutra_engine.py` (46), `dhatu/samasa/karaka/shabda/validator` | Executable coverage 46/3983; grammar is searchable corpus, not full executable Aṣṭādhyāyī |
| `peacock/tools/package.py` | — | package manager, `peacock install` | Python; PEACOCK manager missing |

**Zero external pip dependencies** (`pyproject.toml dependencies = []`). Optional native hosts need C compiler, X11/OpenCL drivers, Android SDK/Xcode — all platform boundaries, not pip.

## 2. Completed / Partial / Missing

**Working & tested (evidence in STATUS.md):**
- Lexer/parser with recovery diagnostics (668 tests), typed PIR + optimiser + bytecode + VM `अन्ते` (nested unwinding), tensor transformer stack (causal mask, MHA, CrossAttention, DecoderBlock, LayerNorm, positional_encoding, 18 attention tests), native AOT deterministic C, bounded agents (rule/Dijkstra + LLM/tool loopback), CPU/OpenCL tensor ops (OpenCL hardware skip), colour science + 2D/3D, UI/layout/events, HTTP frame server, desktop shell, grammar 20 sandhi + 46-transform ordered engine with 5 paribhāṣā and derivation traces.

**Partially completed:**
- Self-host: tokenizer ✅, parser ✅ (no recovery), `type_model` ⚠️ experimental, IR ✅, bytecode ✅, optimizer ✅ (historical 16-file lenient comparison; strict mini-corpus gate now), VM ✅ (checked arithmetic, slots/jumps/RET/TRY, CALL + recursion + depth + host grants, 9 checks, historical 17-file lenient summary; strict mini-corpus module-summary gate now; full `HOST`, `FINALLY`, `STRUCT/FIELD/INDEX/LIST/RANGE/LEN/ASSERT/THROW` and tensor/model native dispatch still Python), formatter ✅; new `attention{is_causal}/decoder/cross_attention` DSL is Python-authoritative until selfhost IR extends.
- CLI: `fmt/new/init/lint/doc` now have PEACOCK `formatter.सूत्र` backing, but `cli.py` itself and `check/test/build/package` still Python; `peacock run` now hints `add --grant गणना` on PE4001.
- Grammar: 3,983 searchable + 20 sandhi + 46 transforms (5 paribhāṣā, adhikāra/anuvṛtti, derivation traces, 12 śabda/12 dhātu/17 samāsa/9 kāraka); broader consonant/visarga sandhi and fuller paradigms remain open.

**Broken / Missing (roadmap):**
- The seven-kernel **shadow** pipeline covers hello/xor/tour with verified stages and byte-identical artifacts/stdout, but full chunked staged hosting in `pipeline.सूत्र`, `host.सूत्र`, `native.सूत्र`, tensor/autodiff/LLM, UI/3D engine and `agent.सूत्र` runtime remain open; no user module re-exports, generics, closures, pattern matching, `map`, iterators, async/concurrency, GC, reflection, macros.
- Python retirement **not started** — correct per Phase D gate. `verify_image`, `NativeContext`, `HostPolicy` root resolve, `.बीज`/`.ज्ञान` remain Python.
- Broader-corpus strict VM instruction/native-dispatch parity remains open. The historical 17-file comparison was lenient; the current hello/xor/tour gate requires exact module-use/function-name/`code len` summary equality, which is not full VM execution parity.

## 3. Duplicates & Inconsistencies

- `ir.सूत्र` types duplicated in `optimizer.सूत्र` and `bytecode.सूत्र` (intentional bootstrap, to be unified in `type_model.सूत्र`).
- `KNOWN_CAPABILITIES` defined in both `peacock/compiler/tokens.py` and `peacock/runtime/host.py` (frozenset mirror).
- `README` honest-status vs `STATUS` verified counts reconciled 2026-11-03 (668 tests, 3,983 sūtra, 9 VM checks, 20/46 grammar, causal/cross/decoder landed).
- `.सूत्र` is Linguist hint only; GitHub does not recognise PEACOCK yet (submission prepared not accepted).

## 4. Test Coverage Gaps

- 668 tests cover lexer/parser/semantic/IR/VM/`अन्ते`/capabilities/tensor/training (dense+transformer)/colour/3D/UI/platforms/native/grammar (20 sandhi + derivation traces).
- Skipped: real OpenCL device parity, real X11 `DISPLAY` open.
- Not covered: self-host VM CALL/native, `FINALLY` differential (8/8 `test_finally` still Python VM), multi-tenant TOCTOU, HDR/wide-gamut, Android/iOS/X11 hardware, LLM provider live, tensor GPU vs CPU parity, full Aṣṭādhyāyī derivation/ambiguity.

## 5. Migration Path Forward

**Phase B next:** finish `vm.सूत्र` FINALLY/Cleanup supersession, `STRUCT/FIELD/INDEX/MAKE_LIST/RANGE/LEN`, `native.सूत्र` stubs, `pipeline.सूत्र`; then **Phase C bootstrap** (compile `selfhost/*.सूत्र` with PEACOCK compiler, compare `.बीज`, fixed-point test); only then Phase D Python retirement.

> “Do not hide Python behind another interface. Make PEACOCK genuinely independent.” — C11 remains allowed for OS/hardware, but compiler/semantics/runtime/AI/stdlib must become PEACOCK-native.
