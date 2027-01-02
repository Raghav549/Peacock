# PEACOCK Status

## Current release and implementation profiles

**PEACOCK 0.17.0 is the current release** (2026-12-28); see the [0.17.0 notes](docs/preview.md) and [release record](docs/release-notes/v0.17.0.md). The [0.16.0](https://github.com/Raghav549/Peacock/releases/tag/v0.16.0) release remains available as the previous stable. No archive is treated as published until the exact tagged workflows pass.

| Profile | Current boundary |
| --- | --- |
| Native toolchain (current) | सङ्कलक compiler + मयूर VM + PEACOCK CLI (`tools/peacock.सूत्र`), all native; 1,327 commands and the 2,185-symbol registry resolved natively. The Python reference implementation was **retired in slice 22** (`4ec7c4c`); only `tools/evidence/*.py` remain Python. `./bin/peacock version` → `PEACOCK AI 0.17.0 (native toolchain)`, language 0.4. |
| C-backed native VM | PEACOCK guest compiler and VM control loop with C value operations and host I/O; packaged execution on Linux x64, Windows x64 and macOS ARM64; headless graphics. |
| Direct PKB compiler | Reproducible experimental PKB compiler and bounded standalone integer/list/text executables for Windows and Linux x64; compiler runs on the C-backed VM. |
| सङ्कलक | Self-reproducing static compiler (Linux x86-64/AArch64, Windows PE and macOS Mach-O cross-output) and portable runtime in PEACOCK. Not yet a full reference-language replacement: profile subset boundaries in [`docs/sankalak.md`](docs/sankalak.md). Fixed point at 0.17.0: 5,025,684 bytes (SHA-256 `9092865b…`). |

See [dependency boundaries](DEPENDENCIES.md), [security profiles](SECURITY.md) and the [independence audit](research/independence-audit.md). The older milestones below are historical evidence rather than current release guarantees.

## 0.17.0 recheck — 2026-12-28

Full audit and documentation reconstruction for the 0.17.0 release (see [`AUDIT.md`](AUDIT.md) addendum, [`DISCOVERIES.md`](DISCOVERIES.md), [`docs/development-history.md`](docs/development-history.md)).

- **Native suite green:** `./bin/peacock test` passed 2026-12-28 at 0.17.0 — registry/JSON parity, neural, binary64/resume, exact-rational, tensor, key-derivation, integer (2,765 checks), serialization (4,000 round-trips), cryptography (111 known answers), memory wipe, differential (452), signing-tool, artifact, digest parity, process, assistant self-training (176 files, 93,201 entries), native CLI, protected-source driver.
- **Six-target CI run `52251193755`:** Ubuntu cross-build ✓, foreign-code guard ✓, linux-x86_64 ✓, linux-aarch64 ✓, windows-x86_64 ✓, windows-arm64 ✓. macos-arm64 cancelled infra-side and macos-x86_64 cancelled after >10 min in progress — both **pending re-verification**, recorded as such wherever platform status is claimed. (Slice 59 evidence: green jobs finish in 3–11 min; a historical macos-x86_64 stall pattern >30 min remains an open incident with death markers in place.)
- **Post-0.17.0 matrix repair (CI run `52558809582`):** the tranche additions exposed five target failures — linux-x86_64 (suite required a VM binary the cross worktree lacks; now presence-guarded), windows-x86_64/windows-arm64 (the Windows getcwd emitter passed global addresses instead of slot values to `GetCurrentDirectoryW`, corrupting emitter globals), linux-aarch64 (asm-generic `getcwd` is 17, not x86-64's 79; `sched_getaffinity` is 123, not 204), macos-x86_64 (no getcwd syscall exists on Darwin: userspace parent-walk via openat/fstat64/getdirentries64 added; Darwin rmdir/symlink numbers corrected to 137/57, clock_gettime/sysconf mapped to ENOSYS with runtime `-1` fallbacks). Seed regenerated (sha256 `ac3a879b…`), `assistant/model.tsv` regenerated (243 files, 109,682 entries); the full linux-x86_64 native-target job passes locally. **CI re-verification pending.**
- **Version of record:** toolchain 0.17.0 (root `VERSION` file; CLI banner + bytecode `compiler_version`), language 0.4, catalog regenerated at 0.17.0 (1,327 commands; one named parity exception — क्रमगुणन decimal text vs bigint).
- **Cryptography:** experimental, known-answer-tested, **not independently audited**, no constant-time claims. See [`SECURITY.md`](SECURITY.md).
- **Showcase:** 0.17.0 renders produced by PEACOCK itself (10,428 / 4,236 / 588 triangles; 2D aurora; 345,600-pixel Mandelbrot) with reproduction commands in [`docs/showcase.md`](docs/showcase.md). Pre-0.17 screenshots retired.

## वज्रचक्र heterogeneous-computing stack (development branch, 2026-12-29)

Six new portable-library modules in `bootstrap/portable/`, all genuine executable PEACOCK source (Devanagari identifiers and digits), plus two host primitives (`प्रक्रिया.समयः()` monotonic milliseconds and `प्रक्रिया.कोरसंख्या()` logical CPU count, wired through the semantic checker, both code generators, all six targets, and the C seed):

- **`वज्रचक्र`** — hardware-independent parallel representation: device discovery (host CPU device plus an honestly labelled deterministic simulator device `आभासिकयन्त्रम्`), elementwise/map operations, sequential-sum reductions with separate tree reduction, tiled matrix multiplication, a dependency-ordered task program with a work-stealing deque model, `मायास्मृति` budgeted paging with exact transfer accounting, lossless run-length compression, opt-in int8 quantization with measured maximum error, measured tile autotuning, and Sanskrit-key profile persistence (`.रूपक्रम`).
- **`वज्रसङ्कलक`** — a parallel compiler over its own IR: reference executor, optimizer fixed point (constant folding, dead-code elimination with remapping, `योग`+`रेलु`→`योगरेलु` fusion), and a SPIR-V 1.3 compute-shader emitter for a documented subset (scalar constants, storage-buffer arrays). Emitted modules are checked by a structural validator and independently decoded; no physical-GPU execution is claimed (no GPU was available for validation), and emissible/validated subsets are stated in the module header.
- **`प्रज्ञाशक्ति`** — native AI training building blocks: materialized vs tiled online-softmax attention (peak score storage measured and reported), MLP training with activation checkpointing (identical gradients, fewer stored activations; finite-difference checked), and LoRA-style low-rank adapter training on a frozen base with honest trainable/frozen parameter counts (no full-parameter-training claim).
- **`विश्वरूप`** + **`रश्मिपथ`** — a native ray tracer (sphere/triangle intersection, Lambert + Blinn-Phong shading, shadow rays, bounded metallic reflection) with strip-tiled rendering and reported band residency, a BVH accelerator whose nearest-hit results are regression-checked byte-for-byte against linear traversal, and genuine 4D mathematics (tesseract topology, dual-plane rotation with norm-preservation checks, 4D→3D perspective projection).
- **`स्वानुकूलन`** — measured self-selection: candidates are ranked only from measured median time / memory / error under caller constraints; feasible candidates always outrank infeasible ones, and the all-infeasible case is reported as such.

Regression coverage: `tests/native/{वज्रचक्र,वज्रसङ्कलक,प्रज्ञाशक्ति,विश्वरूप,रश्मिपथ,स्वानुकूलन}.सूत्र`, wired into `tests/native/run.सूत्र` section 3z. The full native suite passes locally (including the regenerated `assistant/model.tsv`, now 222 source files / 105,427 frequency entries, reproduced byte-for-byte by the trainer regression). **Unverified:** physical-GPU performance and the Ryzen 7 7000 / RTX 3050 Laptop target named in the originating request — no such hardware was available in the validation environment; the simulated device and CPU paths are the validated semantics, and are labelled as such in code, tests, and reports.

### वज्रचक्र tranche 2 (2026-12-29, same development branch)

- **`सहस्रगति`** — measured scheduler: adaptive elements-per-ms calibration of the squared-map kernel (clock `प्रक्रिया.समयः`), rate-proportional partitioning with exact endpoints, ideal-balanced makespan model, deterministic greedy list scheduling (documented as a model over measured rates, not thread execution), and critical-path length over `वज्रकार्यक्रम` dependency graphs.
- **`यन्त्रपरीक्षक`** — benchmark framework: warm-up + repeated wall-clock measurement (median/min/max) for `वर्गनक्शा`/`आव्यूहगुणन`/`टाइलआव्यूहगुणन`/`योगसम`, documented element-footprint model (never reported as VRAM), `.यन्त्र` Sanskrit-key report format with save/load round-trip, device inventory with honest simulator labelling, and a reproducible hardware-validation package text naming the Ryzen 7 7000 / RTX 3050 Laptop target as **unverified**.
- **`वज्रसङ्कलक` extensions** — common-subexpression elimination (integrated into the optimizer fixed point; `निवेश` leaves never merged), a documented liveness/register-pressure estimate (`वसङ्क_जीवितशिखर`), and a native x86-64 machine-code emitter for the one-element float-add pattern (exact documented encoding, regression-checked byte-for-byte; the runtime has no executable-memory primitive, so the kernel is not executed in-process). `माया_पूर्वानुमान` in `वज्रचक्र` predicts pages/residency/transfers before execution under a documented streaming model.
- **`प्रज्ञाशक्ति` extensions** — valid cross-correlation convolution (direct-definition reference) and global-norm gradient clipping, both regression-checked against hand-computed values.
- **`विश्वरूप` extensions** — deterministic Monte-Carlo path tracing (seeded LCG integrator: diffuse bounces, emissive spheres, sky on miss; whole-image bit-for-bit determinism regression-checked), 4D hyperplane cross-sections of the tesseract (w=0 gives 8 cube points), and temporal 3D interpolation kept strictly separate from 4D geometry.
- **`भौतिकी`** — particle dynamics: semi-implicit Euler, gravity, floor restitution, impulse-form elastic collisions with momentum/kinetic-energy conservation checks; fully deterministic.
- **`संरचना`** — declarative document tree (`पृष्ठ`/`स्तम्भ`/`पङ्क्ति`/`पाठ`/`पेटी`), intrinsic measure + preorder layout rectangles with space clamping, canvas rendering, and the `.संरचना` text format with recursive round-trip parsing. Text runs render as their layout boxes; glyph rasterization is future work.
- **Demonstration** — `examples/वज्रचक्रप्रदर्शन.सूत्र` exercises all of the above in one program (verified run; `चित्र_रक्ष` writes a real PNG when invoked with the host `--output FILE` flag).
- Regression: `tests/native/{सहस्रगति,यन्त्रपरीक्षक,भौतिकी,संरचना}.सूत्र` added to harness section 3z; `assistant/model.tsv` regenerated (231 source files, 107,386 entries); full native suite passes locally.

**Remaining unverified / not yet built:** physical-GPU execution and performance (SPIR-V subset is emitted and structurally validated only); AArch64 machine-code emission (x86-64 subset only so far); named web-ecosystem modules `रूपविन्यास`/`क्रियासूत्र`/`सेवायन्त्र`/`अन्तरजाल`/`निधि` beyond the pre-existing `सेवक` server module and database components; `.दृश्य` scene serialization; glyph rasterization in `संरचना`. None of these are claimed as done.


### वज्रचक्र tranche 3 (2026-12-29, same development branch)

Closes the recorded tranche-2 gaps: AArch64 emission, IR scheduling levels, `.दृश्य` serialization, and the named web/application ecosystem modules built on the pre-existing `सेवक` (loopback HTTP server primitives), `कोषः` (transactional key-value store with atomic persistence), and `दृश्य` (scene/UI engine) rather than duplicating them.

- **`वज्रसङ्कलक` extensions** — an AArch64 machine-code emitter for the one-element float-add pattern (`वसङ्क_योजनबाइटआर्म`: `ldr s0,[x1]; ldr s1,[x2]; fadd s0,s0,s1; str s0,[x0]; ret`, 20 bytes, regression-checked byte-for-byte; like the x86-64 emitter it is not executed in-process, there being no executable-memory primitive), and ASAP IR scheduling levels (`वसङ्क_स्तराणि`: longest-path level per node, regression-checked on a diamond graph).
- **`विश्वरूप` extension** — the `.दृश्य` scene format (`विश्व_दृश्यलेखन`/`विश्व_दृश्यपठन` plus file save/load): sky, spheres, triangles and lights serialize as `|`-separated lines with a local decimal reader (both digit sets, exponents), malformed lines refused loudly; field-by-field round-trip regression.
- **`सेवक` extension** — status-aware replies (`सेवक_प्रत्युत्तरस्थिति` for 200/400/404/500 with a fixed reason table; unknown codes refused) alongside the original 200-only reply, which is unchanged.
- **`रूपविन्यास`** — flex-style single-axis layout engine: basis/grow/shrink water-filling with iterative freezing at min/max clamps, shrink weighted by basis×shrink, five justify modes (start/center/end/space-between/space-around), cross-axis alignment including stretch, and row/column coordinate mapping. Exact-arithmetic regressions including both clamp-release directions.
- **`क्रियासूत्र`** — request routing as pure logic: `:param` segment capture, trailing `*` wildcard capture (`शेषम्`), ASCII-case-insensitive methods, `*` any-method routes, first-match-wins, query parsing with presence-vs-empty distinction, and template substitution that preserves unknown placeholders literally.
- **`अन्तरजाल`** — HTTP client protocol plus loopback transport: URL decomposition that loudly refuses non-`http` schemes (no TLS downgrade) and non-`127.0.0.1` hosts (the native transport ABI is loopback-only), GET/POST only (matching `सेवक` acceptance), exact wire-form construction, and response parsing that verifies `Content-Length` byte counts. The transport (`अन्तर_योजना` over `सञ्चय.सम्बन्धः` stream primitives) was verified live in a two-process run against `सेवायन्त्र` (GET 200 with substituted body, POST 200, unknown path 404); the suite runner cannot pass the runtime `--listen` flag, so the suite covers the pure protocol logic and the live check is recorded here rather than in the harness.
- **`सेवायन्त्र`** — service engine over `सेवक`+`क्रियासूत्र`: pure dispatch (200 matched / 404 unmatched, templated bodies) and a bounded socket loop that serves a fixed request count and shuts down cleanly on accept timeout, returning the serviced count; malformed requests propagate `सेवक` errors loudly instead of being silently mapped.
- **`निधि`** — named record collections over `कोषः`: validated key/field names, duplicate-key refusal, AND queries (`समम्`/`न्यूनम्`/`अधिकम्`/`अन्तः`/`आरम्भः`) where an absent field never matches, a declared comparison rule (numeric when both sides parse as numbers, otherwise codepoint order — regression-proved), stable sorting, distinct-value indexes, and atomic `.निधि` persistence through `कोषः` hex entries with corruption-detecting load validation.
- **`अनुप्रयोग`** — application shell over `दृश्य`+`रूपविन्यास`+`कोषः`: persistent key-value state, data-driven bindings (matched by node action name or `#node`, optionally filtered by event type; applied in list order) with five actions — increment/decrement, set (including `{घटनापाठः}` event-text capture), boolean toggle, and text-node synchronisation — plus flex-row composition into `दृश्य` panels and event-queue draining that returns the processed count.
- Regression: `tests/native/{रूपविन्यास,क्रियासूत्र,अन्तरजाल,सेवायन्त्र,निधि,अनुप्रयोग}.सूत्र` wired into harness section 3z2; `assistant/model.tsv` regenerated (243 source files, 109,583 entries); full native suite passes locally (`SUITE_RC=0`). Cross-compilation spot checks produced working `windows-x86_64` and `linux-aarch64` binaries for the new stack's tests.

**Remaining unverified / not yet built:** physical-GPU execution and performance (SPIR-V subset emitted and structurally validated only); native byte emitters are byte-checked, not executed; glyph rasterization in `संरचना`; HTTP beyond loopback (no TLS or external-host transport in the native ABI); socket transports are covered by a recorded two-process live check rather than the suite runner. None of these are claimed as done.

### वज्रचक्र tranche 4 (2026-12-29, same development branch)

- **`सहस्रगति` real execution backend** — the scheduler's measured partitioning now has a genuine process-parallel executor: `सह_कर्मकरप्रवेशः` (worker entry; host programs re-exec themselves in `वज्रकर्मकर` mode), `सह_समानान्तरआव्यूहगुणनम्`, `सह_समानान्तरनक्शा`, and `सह_समानान्तरयोगसमः`. Row/element partitioning is bit-identical to the sequential `वज्र` kernels (per-element accumulation order preserved); summation merges fixed-order partials deterministically (last-bit reassociation versus `वज्र_योगसम` is documented, not hidden). Payloads move as exact binary64 byte files in the caller's work directory with byte-exact `गतागतम्` accounting; any worker failure kills siblings, cleans up, and throws — no silent sequential fallback. Workers are processes on the host CPU device; there is still no thread primitive and no GPU claim. Regression: `tests/native/सहस्रगतिसमानान्तरम्.सूत्र` in harness section 3z (self-path argument convention mirroring `process.सूत्र`, so it runs on all six CI targets).
- **Measured on this sandbox** (2× Xeon @2.60GHz, hardware binary64, single runs): sequential vs 2-worker matmul wall times — 128³: 19ms vs 99ms; 256³: ~98ms vs 225ms; 384³: ~377ms vs 593ms; 512³: ~1245ms vs 1388ms. Process startup + file IPC + codec overhead dominates below 512³ on 2 cores; the backend is exactness-first (persistent worker pools and in-process threads are the recorded next steps, not claimed here).
- **Evidence render**: `examples/showcase/वज्रचित्रणम्.सूत्र` renders the `विश्वरूप` sample scene (320×240) to a real PNG (`docs/assets/showcase/vajra-render.png`, 231,903 bytes); a re-render is byte-identical (SHA-256 `03dc41b4…`), 0.297s wall on this sandbox.
- **Documentation**: dedicated architecture/evidence page `docs/वज्रचक्र.md`.
- **Verified**: `bootstrap/library.inc` regenerated via `embed_native` (seed unchanged — no `सङ्कलक/` edits); `assistant/model.tsv` regenerated (245 source files per trainer count / 110,326 entries); full native regression set for the stack passes locally; **all eight CI checks green at `7d0bcb1` (2026-12-29)** — six targets + Ubuntu cross-build + foreign-language guard. Honest episode: `windows-x86_64` failed twice at the new parallel test (`568770b`, `674c2aa`) with worker 3 exiting nonzero; root cause was not isolated (intermittent/environmental behaviour on that runner class is suspected — the same code passes on the other seven checks and passed on `windows-x86_64` at `7d0bcb1` after diagnostics were added). Worker failures now embed the exit code and the worker's captured stderr, so a recurrence is diagnosable from CI annotations alone.

**Remaining unverified / not yet built:** unchanged from tranche 3 — physical-GPU execution and performance; native byte emitters byte-checked, not executed (no executable-memory primitive); glyph rasterization in `संरचना`; HTTP beyond loopback; plus: thread-based parallelism (the runtime has no thread primitive; the process backend above is the current parallelism) and persistent worker pools. None of these are claimed as done.

## 0.16.0 release: Sanskrit mathematics and command expansion

[Mathematics](docs/mathematics.md) · [Symbols](research/symbols.md) · [Commands](research/commands.md) · [Audit](research/independence-audit.md) · [Primary texts](research/primary-texts.md)

The Python reference toolchain now has an executable **2,185-symbol** Sanskrit mathematical registry (`peacock/math/symbols.py`, unique ids/glyphs/names/definitions, all with executable bindings; 528 `attested`, 43 `modern-generalization`, 10 `conventional`, 1,604 `peacock-original`) and an expanded native catalog of **1,327 commands** (`peacock/math/catalog.py`): the original 174 entries are preserved and 1,153 distinct commands were added under `अङ्क` and `तर्क` (300 primes, 149 factorials, 199 unit fractions, 249 radicals, 256 ternary truth functions), all with Sanskrit names, docs, examples and independent verification. New source ledger [research/primary-texts.md](research/primary-texts.md) records what was verified on 2026-12-23 and separates attested sources from modern generalizations and PEACOCK-original definitions; 23 bibliography entries were added (237 keys). [research/independence-audit.md](research/independence-audit.md) records the current repository inventory and boundaries via `tools/independence_audit.सूत्र`; [research/independence-sections.md](research/independence-sections.md) records the fifteen-section scoped audit.

**Honest boundary:** the symbol registry remains Python-authoritative, with native PEACOCK `dump-json` output checked byte-for-byte by native and integration regressions. The standalone Linux x86-64 सङ्कलक compiler resolves the 1,153 expanded commands natively and its portable library covers the original 174 catalogued natives; the optional `torch` import in `assistant/neural.py` remains the only third-party Python import found by the audit.

## सङ्कलक native compiler

[Guide, coverage and gaps](docs/sankalak.md)

A compiler and runtime written in PEACOCK emit static Linux x86-64 executables. The current local fixed-point rebuild is **4,956,596 bytes**, SHA-256 `8f3d643c3f7279bcadad4eb691039a23eef414fd0390d4fc54bd9cb47d9172e7`, with stage comparisons passing and native-seed/C-seed outputs byte-identical; native registry, JSON parity, argument, neural, binary64/exact-resume, exact-rational, tensor, and security regressions also pass. It builds from a native seed without C or Python. Historical 24-example and Linux AArch64 evidence is retained separately from the current local run. All 174 original catalogued native functions now have PEACOCK library implementations in compiled programs (including auto-loaded `आयामीकरण`, general `तन्त्रजाल` training/eval/`conv2d`/`.ज्ञान` v1 model save & load with pure-PEACOCK SHA-256, bi-directionally verified against Python), and compiled binaries now support an opt-in run-time capability sandbox (`--sandbox`/`नियन्त्रित`, `--grant`/`अनुज्ञा`, `--root`/`मूलपथ` with `PE4001`/`PE4002`/`PE5002` enforcement). The 1,153 expanded `अङ्क`/`तर्क` commands are now native: `अर्थ` range-checks the Devanagari index in the name, `उत्पादक` pushes it as a compile-time constant, and PEACOCK runtime functions in `आधारगणितम्.सूत्र` compute the value; `उपयोग अङ्क`/`उपयोग तर्क` are accepted as built-in namespaces. `tests/integration/test_native_catalog.py` compiles one program calling all 1,153 commands and compares every value with the Python reference, plus per-family range/name/arity/type diagnostics and byte-identical output for `examples/math/अङ्कपरिवार.सूत्र`. `अङ्क.क्रमगुणन_क` returns exact decimal text (the native integer is 64-bit) while printing identically. The current six-target cross-build produced ELF64 x86-64/AArch64, PE32+ x86-64/ARM64, and Mach-O 64-bit x86-64/ARM64 compilers; independent header inspection confirmed the machine fields. The full native suite was executed on all six hosted targets for this increment (run 51967478851 at `716cafc`; the macos-arm64 job succeeded on its third attempt after two ~15-minute no-runner cancellations); cross-builds and header inspection alone are not counted as target-execution evidence.

The experimental `सङ्ख्यमात्रिका` module adds flat N-dimensional storage, right-aligned broadcasting for supported elementwise operations, rank-two and broadcast batched matrix multiplication, arbitrary-axis reductions and transpose, stable softmax/cross-entropy, MSE, and both reverse-mode gradients and forward-mode tangent propagation for those operations. Its native regression is `tests/native/tensor.सूत्र`; scope and remaining blockers are recorded in [research/native-tensor.md](research/native-tensor.md). The `तन्त्रजाल` module now also has an explicit-width general dense constructor with Sanskrit activation names, general three-class Adam and SGD/MSE training, Float32 `.ज्ञान` v1 reload, and exact stateful resume through a versioned `.state` sidecar. Adam and SGD six-epoch runs match uninterrupted versus 2+4-epoch save/restore/continue runs exactly for weights, optimizer moments/correction factors, counters, RNG, shuffle order, and all six caller-visible losses. Wrong-dataset, cross-checkpoint, tampered, truncated, and malformed sidecars are rejected; held-out evaluation remains unimplemented. See [research/native-neural.md](research/native-neural.md). Neither module is yet a general replacement for the Python tensor, dtype, layer, optimizer-checkpoint, or full neural-training implementations.

`सङ्कलक` also has six wrapping bitwise operators on `पूर्णाङ्क` (`उभय`, `अन्यतर`, `विषम`, `वामगति`, `दक्षिणगति`, unary `व्यत्यय`), an operating-system random source (`प्रक्रिया.यादृच्छिकाष्टकाः`) and an owner-only, never-overwriting file writer (`सञ्चय.गुप्तलेखन`). The experimental PEACOCK-source library `गूढलेख` builds on them: SHA-256/512, HMAC, HKDF, PBKDF2, ChaCha20-Poly1305, X25519 and Ed25519, plus the native signing tool `tools/kunchika.सूत्र`, whose keyfiles and signatures interoperate with the Python reference. `tests/native/cryptography.सूत्र` passes 95 known answers and fault cases. Limits: the Python reference and the C VM do not implement the bitwise words, so `गूढलेख` is native-only; the library is not independently reviewed and not constant-time. See [research/native-security.md](research/native-security.md).

The native `.बीज` container `बीजकोश` and the tool `tools/beej.सूत्र` read and write artifact versions 1 and 2 byte-identically with the Python writer and add a record-based version 3 (PBKDF2 key stretching, key commitment, per-record authenticated encryption, authenticated name and sequence number, Ed25519 signature). `tests/native/artifact.सूत्र` checks eight fixtures and sixty rejection cases. Secret files are written and read owner-only on POSIX and Windows (`सञ्चय.गुप्तलेखन`, `सञ्चय.गुप्तपठन`). `peacock build` and `peacock run` still use the Python implementation and do not read version 3. Format and limits: [docs/security/beej-native.md](docs/security/beej-native.md). What has and has not moved to native code is listed in [research/native-migration-matrix.md](research/native-migration-matrix.md).

Added on 2026-12-26: the native driver `mayura` (`सङ्कलक/मयूरः.सूत्र`) builds, verifies, compiles and runs sealed source without Python or C. It is the compiler and the `.बीज` container in one executable; source from an artifact is authenticated and decrypted in memory and compiled in the same process. Supporting builtins: `प्रक्रिया.धावनम्` (process start and wait on all six targets; fork/execve/wait4 on Linux and macOS, CreateProcessW on Windows), `सञ्चय.गुप्तनिष्पाद्यलेखन` and `सञ्चय.लोपः`. `beej` gained `migrate` (re-seal an older artifact as version 3) and `--state` (stored highest sequence per artifact name; older artifacts refused). Ed25519 verification now refuses small-order public keys and small-order `R`. The hosted workflow executed this on all six targets (run 51921758072, commit `c62ae96`); the first attempt (run 51920890865) failed on five targets and was fixed, as recorded in [research/native-migration-matrix.md](research/native-migration-matrix.md). Windows process start is implemented and executed: the full native suite, including the 26-check process test and `mayura run`, passes on all six hosted targets (run 51964388612, commit `bd1b067`). Not done: execution of the compiled JSON payload that `peacock build` writes (refused with PE5017); the `peacock` CLI itself is still Python.

Added after that: six modular operator words (`चक्रयोग`, `चक्रान्तर`, `चक्रगुण`, `शून्यगति`, `वामावर्त`, `दक्षिणावर्त`), base-16 (`०ष…`) and base-2 (`०द…`) literals, and the machine-word library `सूक्ष्माङ्क`, specified in [docs/language/integers.md](docs/language/integers.md) and checked by 2,765 generated cases; 452 seeded differential cases for `गूढलेख` against OpenSSL-computed values; `प्रक्रिया.स्मृतिमार्जनम्()`, which zeroes freed memory and the dead stack; a regenerated native seed that CI requires to equal the bare fixed point of the compiler sources; and a CI guard that fails when Python or C code is added or grows. Emulator traces found no secret-dependent branch, memory address or division operand in the `गूढलेख` operations that were compared on x86-64 and AArch64, and a memory scan found no key residue after the wipe; both are supplementary evidence with stated limits ([research/native-security.md](research/native-security.md)), not a constant-time guarantee and not a review. `गूढलेख` remains experimental and unreviewed.

Also added: the library `अष्टकक्रम` for binary serialization and byte-list memory operations (bounds-checked cursor reads, strict variable-length integers, length-prefixed bytes and text), checked by `tests/native/serialization.सूत्र`. It is a library over integer lists; the language still has no byte-array type.

Hosted evidence for commit `436cfdf` (workflow `Native self-hosted`, run 51904912642): the cross-build with `--require-current-seed`, the foreign-code guard, and the complete native runner on all six targets passed. The runner now includes the 452 differential cases, the memory-wipe test and the serialization test.

Hosted evidence for commit `1d2b3f9` (run 51895489601): all six targets passed, including the 2,765 integer cases on Linux AArch64 hardware, where an incorrect overflow check in unary minus had been found under emulation and fixed.

Hosted evidence for commit `ae7d2b1` (workflow `Native self-hosted`, run 51835758822): the complete native runner, including the cryptography, `kunchika`, `.बीज` and `beej` regressions, passed on all six targets — Linux x86-64, Linux AArch64, Windows x86-64, Windows ARM64, macOS x86-64 and macOS ARM64. Later commits on this branch change documentation only unless the changelog says otherwise.

`रक्षासङ्केत` keeps its seven earlier function names (SHA-256, HMAC-SHA256, HKDF-Extract, HKDF-Expand) as calls into `गूढलेख`; it has no implementation of its own any more and is native-only. `tests/native/security.सूत्र` passes FIPS multi-block SHA-256, RFC 4231 HMAC cases 1 and 6, all three RFC 5869 HKDF vectors, and malformed-input checks. These are known-answer and fault regressions, not an independent cryptographic review or a constant-time/side-channel claim; [research/native-security.md](research/native-security.md) records the boundary. The seven-stage hello/xor/tour bootstrap pipeline also requires exact optimizer IR and VM module-summary equality, with byte-identical artifacts and stdout. The VM summary covers module uses, function names, and bytecode lengths; it is not full VM instruction or native-dispatch parity.

## Earlier experimental runtime

[Standalone profile](docs/direct.md) · [Training results](docs/gallery.md) · [Grammar evidence](research/sound-ranges.md#voice-and-case-candidates-in-the-native-vm)

Windows and Linux x86-64 programs can call functions recursively, update shared integer lists and train a small perceptron. Each target has 17 execution cases. The compiler still needs its C-built VM. The standalone allocator has a fixed capacity and no collector.

## Earlier experimental compiler

[Rebuild and executable checks](docs/direct.md) · [Sound ranges](research/sound-ranges.md) · [Remaining engineering](ROADMAP.md#independence-audit)

The PKB compiler reproduces its image through two direct emissions. The C-built host remains necessary. Only the limited x86-64 profile runs standalone. The previous preview below records the VM example coverage.

## Earlier native VM checkpoint

[Commands and feature limits](bootstrap/README.md#running-the-24-examples) · [Release archive](https://github.com/Raghav549/Peacock/releases)

The native package exercises all 23 top-level examples from unchanged source and bytecode. This includes 11 earlier examples and the following additions.

| Examples | Native behaviour |
| --- | --- |
| tensors | Rank-two matrix operations, stable softmax, automatic gradients and a closed-form cross-check |
| colour_lab, colour_spectral | Oklab, pigment mixing, gamut mapping, wavelength and black-body colours |
| aurora, present | PNG output and numbered presentation frames |
| scene3d, spectral_scene | Procedural meshes, projection, depth testing, approximate shadows and supersampling |
| ui_builder, ui_events | HTML export, hit testing and one explicit click with before and after frames |
| vyakarana, autonomous_agent | Attributed corpus lookup, limited morphology and a deterministic offline lookup agent |
| http_server | One opt-in loopback connection, bounded UTF-8 HTTP GET or POST |

The native implementation covers the example paths. Full reference semantics, live UI and general LLM-backed agents remain separate work. Control flow, linking and the VM execution loop are written in PEACOCK. C is still required for bootstrapping, byte decoding, primitive instruction execution, memory and host I/O. Python remains in the reference toolchain, tests and table generation. Training the original base model still uses PyTorch. The native ZIP requires none of those development tools to run.

![PEACOCK 0.17.0 software rasterizer output](docs/assets/showcase/peacock3d-gallery.png)

## Earlier native VM checkpoint (continued)

The [native commands](bootstrap/README.md) open .सूत्र files directly. The PEACOCK compiler discovers transitive imports. The native tools include a self-hosted formatter, compilation checks and a PKB disassembler. The VS Code and Cursor extension exposes formatting, checking, inspection and execution.

The native CLI driver `tools/peacock.सूत्र` (built by `make -f bootstrap/Makefile tools` as `build/native/peacock`, seed-built like the other generator tools) now drives the toolchain natively over sankalak + the mayura VM: version, check, run, build (.pkb), native (AOT), disasm, fmt/पुनःस्वरूपय, new, init, lint, keygen, train, infer, agent, scene and colour (info). Because the PEACOCK runtime reserves `--grant`/`--root` in argv for its own host sandbox policy (a granted binary may not spawn processes), the CLI spells the child program's flags `--capability`/`--sandbox-root`. The colour converter now mirrors the Python CLI byte-for-byte for css/oklab/xyz output (including `:.4f` formatting and half-even channel rounding), and `package`/`install`/`update` implement the deterministic fingerprint package manager natively: TOML manifest parsing with upstream's regex grammar, sha256 fingerprints over `relpath NUL bytes NUL` streams, validated installs with fingerprint verification, and identical manifest JSON. `tokens` and `ast` are full native ports in the driver: the lexer matches the Python driver byte-for-byte (including the 272-entry legacy-English table, script checks, all numeral forms, string escapes, and nested block comments), the parser reproduces its diagnostics exactly (spans, PE2xxx codes, error recovery), and the AST printer is a native port of CPython's `pprint.pprint(module, width=110, compact=True)` — identical output on the whole checked-in corpus. `test` builds the native regression runner (tests/native/run.सूत्र) with sankalak and runs the full native suite through it, propagating the runner's verdict as exit 0/1; the runner's section 11 exercises the native CLI binary itself, so CLI coverage survives the Python suite's retirement. `व्याकरण` is native too: the 29 grammar operations query the embedded `:सूत्रकोशः`…`:अधिकारकोशः` tables (bootstrap/grammar.inc, now in the driver build) through the portable `:व्याकरण` library, with a thin adapter reproducing the Python driver's formats and error wording (including CPython dict/list reprs) — byte-identical on the command battery except argparse usage text and the Python driver's uncaught-traceback case. `audit` is native as well: it reimplements the Python capability audit over the driver's own parser — semantic slot allocation plus IR register consumption (including omitted-default constants and unreachable-code truncation), capability classification for natives/methods/models/trainings, and `pipeline`-style file-import merging — byte-identical (text and `--json`) on every Python-compilable program in the corpus; VM-subset library sources that Python rejects semantically are reported by the native audit instead of a diagnostic. `doc` is native too, reproducing `cmd_doc` markdown exactly (stem/Source lines, प्रकरण, उपयोग aliases, full `type_source` signatures, per-function अधिकार lines, संघटन/प्रतिमान/अभ्यास sections, and `-o` file output) — byte-identical on the whole checked-in corpus. `debug` is native too — native IR emission (call classification, file-import merging with prefixed member resolution, materialised native defaults), the folding/unreachable/dead-temp optimizer, bytecode lowering, and the disassembly listing over the driver's own parser, byte-identical on the `examples/` corpus in all modes modulo the `*_ms` fields (the native VM has no clock, so they print `0.0`) and the non-reproducible `--show-ir` dataclass dump (mirrored as a deterministic listing). `debug` now also runs the full native semantic pass before IR emission — type and name resolution, declaration conflicts, capability and overload checks over the embedded native tables (1,330 signatures, 47 methods, 12 properties, 16 namespaces), tensor broadcast/matmul shape inference, model-layer and training-option validation, and the PE3100/PE3102 warnings — rendering PE3xxx diagnostics byte-identically to the Python driver and rejecting invalid programs with exit 1 exactly like the pipeline (validated on a 202-case parity battery, the `examples/` and `bootstrap/portable/` corpora, and the driver's own source; the pipeline's import-collision wording `duplicate function 'x' from import '...'` is the one known phrasing divergence). `bench` is native too — the same environment block, 21-result report layout and `--json` schema as the Python harness, with deterministic native measurements (the compile notes' instruction counts and workload sizes match the Python harness exactly) and timed values reporting `0.0`, since the native VM has no clock (the same accepted divergence as `debug`'s `*_ms` fields). `fuzz` is native too — the four seeded fuzzers (lexer, parser, artifact container, model container) run over the driver's own lexer/parser and native twins of the two container validators, drawing from a native MT19937 port seeded exactly like CPython's `random.Random`, so text and `--json` output are byte-identical to the Python implementation at every seed and iteration count (exit 5 when crashes are found). `build --sign`/`--encrypt` are native too — the driver's own compile pipeline (the `अव_` modules behind `debug`) serializes the bytecode image as canonical JSON and wraps it in the version-2 `.बीज` container (ChaCha20-Poly1305 with an HKDF-derived key and deterministic nonce, Ed25519 signature trailer from the `गूढलेख` library keyfile loader; the passphrase is read from the named environment variable via `/proc/self/environ`), byte-identical artifacts and stdout to the Python driver for plain-signed, encrypted and combined builds alike (the Python driver loads and runs the native artifacts). Plain `build` still writes the `.pkb` VM artifact; known divergences in the signing path: keyfile validation errors carry the native crypto library's Sanskrit wording instead of `load_keyfile`'s English messages, `--semantic-shadow` remains unsupported, `--strict-source` is accepted but not enforced, and missing output parent directories are created (the Python driver fails). `lint --json` is native too — the check now runs the driver's own collecting pipeline (lex/parse/semantic diagnostics accumulated exactly like `compile_source`, with the same per-stage early exits) and renders `cmd_lint`'s payload (`check_ok`/`fmt_ok`/diagnostics with code, severity, message, line, column; CPython indent-2 JSON with `ensure_ascii` escaping), byte-identical to the Python driver on clean, unformatted, warning-only and type-error sources modulo the formatter backend (`--strict-source` remains accepted but unenforced). Text-mode `lint` now prints the same accumulated diagnostics through the native renderer instead of delegating the check to `sankalak --check`. Two deliberate divergences: package validation delegates to `sankalak --check`, which is stricter than the Python compiler (Devanagari module names and a `मुख्य` function are required, and sankalak diagnostics reach stderr); and absolute paths are resolved textually with the working directory taken from `/bin/pwd -P` (symlinks are not dereferenced like `pathlib`). Manifest-file installs re-emit the standard manifest keys. The `run` command now also parses and validates `.बीज` containers natively with the Python carrier's exact diagnostics and exit codes (header/digest checks, trust-root signature verification, passphrase decryption — in the same check order, including the PE5010/PE5011/PE5012 messages), renders the `--json` envelope (stdout captured; `steps`/`calls`/`elapsed_seconds` report `0`/`0.0` and `compiler` is `{}` — the mayura VM does not surface them, and Python's own timing fields are not reproducible between runs), warns for `--report` like the carrier does when no report was produced (the native VM does not surface training reports yet), accepts `--no-opt` as a no-op (it only changes Python-side bytecode), and reproduces the carrier's flag validations (backend mutual exclusion, LLM url/model/key-env pairing and env presence, `--trust-root`/`--passphrase-env` on sources). Validated `.बीज` artifacts now execute natively too: the driver translates the Python-compiler JSON image into mayura bytecode (each image function becomes one PKB `BEGIN` whose dispatch `LOOP` picks the current basic block, with CFG liveness slot colouring plus handler-stack simulation for TRY/THROW and cross-call throw propagation), writes it to a temporary `.pkb`, runs it under the VM and always removes the temp file — stdout, stderr and exit codes match the Python carrier across the example corpus, the signed/encrypted container battery and the labelled error paths. The portable-library natives the mayura kernel lacks (colour, grammar, graphics, scene3d, ui, agent, server, gpu, motion and the nn dataset constructors — 131 dotted names mapped through the sanskrit lexicon, a few via their `*_विस्तृत` variants, arity-shorter ones like `colour.oklch`'s alpha forwarded by prefix) now execute too: the translator calls a sentinel per portable native, and the driver compiles a stub program (one forwarding wrapper per needed native, each carrying a unique string sentinel) with peacockvm `सङ्कलय`, locates each wrapper by sentinel, and splices the stub's blocks (minus its stub main) into the translated PKB with renumbered ids and the `ENTRY` record last — falling back to plain `NATIVE` emission (kernel PE4002) whenever the stub cannot be built, and always cleaning its temporaries. The example corpus now matches the carrier byte-for-byte on colour_lab and motion, and — granted the capabilities the carrier requires — on agents and gpu (modulo three documented items below); Dense `MODEL_INIT`/`TRAINING_METHOD` images now execute too (slice 21b): the image parser records model layer specs and training configs, the translator emits dynamic sentinel calls (`61000 + model`, `62000 + training` for run, `63000 + training` for evaluate), and the stub generator builds per-model wrappers over the portable dense-net API (`तन्त्रजाल.सघनारम्भ_सक्रियणैः` construction, `तन्त्रजाल.अभ्यासय` training, `तन्त्रजाल.शुद्धता` evaluation) with the spec baked in as literals, plus an `nn.loss` row whose cross-entropy form routes to `तन्त्रजाल.दोष_विस्तृत` (`दोष` is a reserved word in call position) and whose माध्यवर्ग form computes through `तन्त्रजाल.पूर्वानुमान` + `तन्त्रजाल.माध्यवर्गदोष`; the dataset `size` property lowers to the portable `नमूनाः.मान` field. xor, spiral and layernorm_demo now run natively to completion (epoch counts and accuracy 1.0 match the carrier; final-loss values differ — different seeded init stream and float64 arithmetic vs the carrier's float32), with the `.बीज` execution spawn defaulting to the VM's maximum step budget (the translated dispatch loops inflate instruction counts far past the 300M default; `--max-steps` still overrides). Non-dense models (transformer_demo's attention/layernorm/transformer layers) and the `parameter_count` property stay unsupported with the explicit message. The tensor slice (21a) covers the tensor-valued natives (`tensor`, `nn.parameter`, `nn.mse`, `nn.max_abs_diff`, `gpu.add`/`gpu.matmul`), tensor `METHOD`s (`matmul`, `transpose`, `softmax`, `item`, `backward`), the `shape`/`grad` properties (lowered to the portable `मात्रिका` fields `आकृति`/`अवकल`), tensor arithmetic (`-`, `*`, `+` routed by a per-function taint pre-scan in the translator to portable `मात्रिका.व्यवकलन`/`गुणन` wrappers, scalar×tensor included, element-wise `*` included) and `str()` of a tensor (routed by the same scan to `मात्रिका.पाठ्यीकरण`), all through the 145-row embedding table — at portable float64 semantics, so `str()` prints the carrier's `आयाम(दशमलव…)` shape without the `३२` dtype marker and last-digit loss/gradient values differ from the carrier's float32 results exactly as the native source run does (`tensors` and `gpu` now run to completion natively with values matching the carrier, byte-identical to their source runs modulo gpu's `आयाम(...)` wrapper versus the kernel's nested-list print); `vyakarana.*` returns follow the portable grammar's summaries where the Python engine prints full derivation detail (the same values the native source run produces), and `agent.autonomous` stays offline where the carrier would call a network endpoint; the garbage-JSON tail message, a missing `.बीज` file (clean exit 2 instead of the carrier's uncaught traceback), the host-fault-vs-language-throw catching difference (the mayura VM catches only explicit `THROW`s, so a caught division-by-zero errors natively where the carrier catches it) and the captured-stdout ordering on `--json` runtime errors (the VM's error line lands first) remain the documented divergences. `run --present DIR` is native too: the driver runs the program once under the mayura VM with both presentation channels open (`--frames` collects `चित्र.प्रदर्शय` frames, `--output` collects the `दृश्य.प्रदर्शय` PNG stream — plus the frames the program saved), then rewrites the collected PNGs into the WebBackend layout (`frames/frame_NNNN.png`, `latest.png`, the `index.html` gallery page and the `manifest.json` index) byte-identically to the Python backend, with `--linger` holding like the carrier's (a negative value blocks until killed, as in Python) and `--json` reporting the real `frames_presented` count. The PNG bytes differ from the carrier's (the VM's RGB zlib-level-1 encoder vs the reference RGBA level-6 encoder) — the images are pixel-identical (the canvas is opaque) but not byte-identical, unlike the manifest and page. Programs that fail before presenting produce no presentation directory, like the carrier at compile time; a runtime failure after presentations still writes the structure, also like the carrier's backend cleanup. The remaining run backends are native too (slice 18b): `run --serve`, `--ui-serve` and `--window` execute the program once under the mayura VM while the driver itself serves HTTP on the loopback interface, polling the VM's frame/output files between accepts. `--serve` mirrors the carrier's frame server (viewer page, `/frame.png`, `/manifest.json`, `/healthz`, the pre-frame 503 text) with the bound port in the `serving at` banner, and `--ui-serve` binds lazily on the first `दृश्य.प्रदर्शय` snapshot, serves the snapshot document with `data-node` attributes injected in node order plus the carrier's refresh script, and validates `POST /event` exactly like the carrier handler (kind/node/coordinate/limit checks, 202 with incrementing ids) — but accepted events are dropped, because the mayura VM's only event channel is a one-shot `--click` injection and no live channel into a running VM exists yet (the documented divergence; `/healthz` `pending` therefore stays 0). `--window` reproduces the carrier's no-DISPLAY behaviour (banner, then PE5003 for UI programs and PE4006 for canvas programs). All three backends first go through the carrier's compile-before-backend ordering, their banner/PE4001 (missing `दृश्य` grant at the first प्रस्तुतिकर)/PE4006/PE5003 outcomes match the carrier's matrix, and a program presenting the wrong channel kind is killed at its first such present like the carrier's abort. The `--llm-*` options now run the carrier's validation natively (url/model pairing, key-env presence, http(s)-without-userinfo and loopback-only-plain-HTTP rules); actually calling an LLM endpoint remains unimplemented, as the mayura VM has no HTTP client. Binding a fixed port needed one substrate change: `सञ्चय.श्रवणम्` now takes a port argument (0 = ephemeral) in both runtimes — the C loopback transport, the mayura आधार runtime, the compiler's arity tables and the seed compiler (bootstrap/seed.c regenerated, checked-in sankalak seed rebuilt) — which also lets the `सेवक` wrapper pass its port through; `bin/peacock` injects `--listen` for serve runs because the compiled runtime only enables its loopback natives with that token in argv (the driver consumes and discards it). Frame PNGs over `--serve` travel as UTF-8-expanded text (the transport is text-only), so the served bytes expand the VM encoder's PNG exactly the way `--present`'s pixel-identical-but-not-byte-identical files do. `bin/peacock` now execs the native driver (auto-building `build/native/peacock` on first use via `make -f bootstrap/Makefile tools`), so the native CLI is the default entry point. The Python implementation has since been retired wholesale (slice 22): the `peacock/` Python package (compiler, VM, frontend, intelligence), the Python test suite, `benchmarks/differential.py` and `pyproject.toml` are deleted — nothing in the toolchain, CI or entry points depended on them any more (bin/peacock and both GitHub workflows were already native-only) — leaving the C mayura VM + runtime (`peacock/native/`, `bootstrap/vm.c`, the generated `bootstrap/seed.c`), the native regression runner (`tests/native/`, `./bin/peacock test`) and the small `tools/evidence/` ptrace harness (still Python-driven, retained as evidence tooling) as the only foreign-code pockets, tracked in `research/foreign-code-ledger.txt` (legacy: 11 files). The Python-era data tables under `peacock/{math,vyakarana}/data/` stay: native generator tools (`embed_grammar`, `generate_symbol_registry`) read/write them. Because the compiled runtime reserves `--grant`/`--root` in argv for its own host sandbox policy (a driver launched with `--grant` may not spawn the VM), `bin/peacock` translates those legacy spellings to the driver's `--capability`/`--sandbox-root` for the run-family commands before exec, so existing scripts and docs keep working unchanged; it also injects `--sankalak`/`--vm` defaults for this checkout's `build/native/` products (unless the user passed them), since the driver otherwise resolves backends relative to the working directory — the shim therefore works from any directory like the Python one did. The formatter is unified on the selfhost formatter (`selfhost/formatter.सूत्र`, embedded as `bootstrap/formatter.inc` and run by peacockvm): brace-depth indentation with string- and comment-aware brace counting (braces in strings, line comments and nested block comments no longer move the depth — the old counter drifted on such lines), blank collapsing and trimming as before. The legacy Python formatter's inner-spacing normalization was deliberately not adopted: it mangles this codebase's style (`सूची<पूर्णाङ्क>` gains spaces, one-line blocks lose theirs, aligned comments are re-indented), and the corpus is formatted to the selfhost fixed point; only the structure rules (indent, blanks, trailing newline) were ever shared. `fmt` and the `fmt_ok` half of `lint` therefore follow the selfhost formatter everywhere, and the Python formatter retires with the Python driver. Known pre-existing limit: peacockvm's filter rejects very large sources (the driver itself, `tests/native/integer.सूत्र`) with PE4999, unchanged by this slice. CI repair (slice 24): the six-target hosted workflow had never been green on this branch; three breaks masked each other — the workflow compiled `tools/native-target.सूत्र` without `--target` (nothing bakes the build target into a cross-built compiler, so the aarch64/macOS sankalaks emitted linux-x86_64 binaries their runners could not exec; windows-arm64 additionally needs the `tools/native-exec.ps1` launcher because that runner's bash is x64), the PE import bucket tables in `सङ्कलक/निष्पाद्यम्.सूत्र` were shifted by one import against the documented DLL boundaries (WSAStartup in KERNEL32, BCryptGenRandom in WS2_32, connect in KERNEL32#2, SetFilePointerEx in WS2_32#2 — no Windows binary could load; the seed was regenerated after fixing the tables), and `tests/native/run.सूत्र`'s VM-backed CLI checks spawned `build/native/peacockvm`, which CI never builds (they now run when it is present and skip with a printed notice when it is not). All three are verified locally (bucket-correct PE imports by header re-parse, seed fixed point, full native suite, linux-x86_64 fixed point, and the peacockvm-absent path); hosted six-target re-verification is the `Native self-hosted` workflow run on this commit. That run's linux-x86_64 job passed (the first green target job on this branch); the Windows jobs then exposed one more break (slice 25): the tools spawn children with stdin at the literal path `/dev/null`, which the Windows process branch in `आधारयन्त्रम्` did not translate to `NUL` (only `""` was), so every spawn died with PE5002 before starting — fixed by translating both spellings in `आधार_विन्डोप्रक्रियारम्भः`, with the seed regenerated. The following run then showed `CreateProcessW` itself failing (slice 26): the UTF-8 command-line buffer is a raw address held across later allocations in both Windows spawn paths, unrooted for the mark-sweep collector — it is now rooted in global slot 448 at construction (the wide-path helpers root at 424/432 for the same reason), and the error message names the program. That same period's macos-x86_64 job passed its fixed point and suites 1–5, then hung in a later suite spawn until the 30-minute timeout (exit 255); `run.सूत्र` now prints per-compile and per-section markers so the next hosted log localizes the hanging step on the Darwin/AArch64 runners. The next Windows run still failed at the first spawn (`cannot start process: git`): the STARTUPINFO buffer was the second unrooted raw buffer in the path (the creation helper allocates twice before `CreateProcessW`) — now rooted in slot 472 alongside the command line (slice 27). Slice 28 then added a `GetLastError` diagnostic to the spawn failure (the `(err N)` suffix), which reported 10038 on both Windows architectures — a Winsock code, not a CreateProcessW one; an instruction-level audit of the cross-built compiler (descriptor bucket thresholds, cumulative IAT offsets and displacement arithmetic, verified against its disassembly) proved the PE import chain correct, and locally compiled Windows binaries carry correct CreateProcessW/GetLastError sites. The remaining cause was in the spawn arguments themselves: the creation call passed the wide program path as `lpApplicationName`, which disables PATH search, and bare names stay bare on Windows (`साधनपाठः` only probes Unix bin directories), so `git` could never resolve — the Win32 lowering now passes NULL there and lets the command line's first token drive the standard search (slice 29). That unblocked both Windows jobs: x86_64 now runs through the fixed point and the suites (registry, integer, cryptography, … all passing, dying only at the signing-tool compile with a silent child crash — the spawn helpers now report crash-like exit codes so the next log names it), and arm64 passes its fixed point but its pwsh-launcher spawn forgot the program name itself (`--runtime` was executed as the program; now prepended) (slice 30). The slice-30 run then reached `tests/native/run.सूत्र` on ARM64 — which carries its own copy of the launcher bug (fixed in slice 31, program prepended there too) — while x86_64 still dies silently right after compiling `tools/kunchika.सूत्र` with no crash diagnostic (its exit code is ≤ 255 or the death is runner-side in `चक्रम्`, which exited 1 silently; both runners now print `spawn rc=<n>: <prog>` for any nonzero code and `चक्रम्` prints `चक्रम् failed`, so the next hosted log names the exact stage). Slice 32 then routed windows-x86_64 through the same pwsh launcher (its `sh -c` hop died with rc 87 — Git Bash exec of native PEs is unreliable on the hosted runners, the reason the launcher exists on ARM64) and stopped the launcher cwd-joining bare names (the ARM64 `icacls` probe looked for `tests\icacls`); `तुलनचक्रम्` now prints before exiting too. The slice-32 run then pinpointed the long-mysterious `Invalid parameter "C:\Program Files\Git\grant"` (rc 87, both arches): MSYS2 rewrites the icacls `/grant` switch into that path when `sh` spawns a native child, and icacls rejects it — that one call now spawns directly with an absolute key path (slice 33). Slice 34 then implemented the documented PE5016 refusal in `मयूरः.सूत्र` — the Windows `run` step previously executed the temp program and propagated its 8 instead of refusing (status 2); seed regenerated. Slice 35 removed the ps1 launcher host banner: on Windows the suite captures child stderr to files and asserts emptiness/first-lines, and the banner (written into pwsh's redirected stderr) broke the assistant section's MCP/fit checks. Slice 36 raised the PE stack reserve from 1 MiB to 32 MiB (the CLI section died compiling the driver — the suite's largest compile — past the old reserve) and widened the workflow diagnostic tail to 16000 bytes while dropping the per-spawn launcher stderr line that crowded it out; seed regenerated (slice 36). Slice 37 fixed the diagnostic itself: GitHub truncates long annotations head-first, so the failure message now leads with the log's death lines (`spawn rc=`/`failed`) ahead of a short tail; slice 38 shrank that tail to 1000 bytes so the annotation cap no longer eats the log's end (the `== peacock driver built` marker now survives). Slice 39 confirmed the driver builds on Windows and dies inside a CLI invocation; the CLI section now echoes each step's tag, exit code and captured driver output, and the annotation budget shrank to fit GitHub's cap. Slice 40 fixed what the instrumentation exposed: the driver's `doc` stem helpers split paths on `/` only, so a Windows path titled the page with the full path; they now treat `\` as a separator too. Slice 41 applied the same fix to the import directory helper `अव_निर्देशिका`, whose `/`-only split sent multi-module loads to the wrong directory on Windows (`debug examples/modules/main.सूत्र` exited 1). Slice 42 names the next death the same way: `bench --quick` exits 3 on Windows from an uncaught throw; bench now catches and prints `bench failed: <exception>` (rc 3 preserved) so the log names it — but slice 42's run showed no such line and no uncaught-throw text either, so the exit is process-level; slice 43 marks bench's phases (`benchphase` markers) to localize it; slice 44 moved those markers to stdout after slice 43's run showed the driver's stderr never reaches the log through the sh→pwsh chain, and the suite now echoes a `cliout1:` first-line per CLI step. Slice 44's trail (`benchphase entry`, then nothing) localized the silent exit 3 to root resolution: `कार्यनिर्देशिका` spawned the nonexistent `/bin/pwd` and threw; slice 45 guards it with a bare-`pwd` PATH fallback and gives bench's git lookup the same treatment. Slice 45's bench then reached the report phase and died inside the joined-report print; slice 46 splits the join and the print with `joined`/`printed` markers to localize it: slice 46's `joined`/`printed` markers then proved both succeed on Windows, narrowing the death to after the print — slice 47 marks bench's `wrote`/`returning` ends and the suite's post-check points (`bench1`/`bench2 checked`); slice 47 then showed bench completing in the driver (`wrote`/`returning`) with the death suite-side before `bench2 checked`, so slice 48 marks the `bench.json` read-back (`preread`/`read len=`) and lets the deaths grep catch runtime error lines too; slice 48 then showed even the read-back marker missing (death inside the post-spawn checks, no failure text at all), so slice 49 marks each check boundary (`echoed`/`rcchecked`/`wrotechecked`) and the annotation now carries the raw log tail beside the deaths window; slice 49's raw tail then named the real death — the suite's `wrote …/bench.json` needle (forward slash) never matches the driver's backslash path on Windows — so slice 50 normalises separators suite-side (`पथसामान्यः`), the slice-40/41 pattern — the suite then went fully green on Windows, and slice 51 gave native-target's digest step the same bare-name PATH fallback for `sha256sum` (`उनाम` pattern) instead of Unix-bin-dir probing only — both Windows jobs then ran fully green (fixed point, suite, hello, digests), and slice 52 removed the temporary benchphase/bench-marker diagnostics now that the bench death is explained. Slice 53 bounds the hosted native-target run with `timeout 1800` (job timeout 45m) so the long-hanging linux-aarch64/macos-x86_64 jobs conclude with rc=124 and the annotation names the hang marker; slice 53's bound then fired on linux-aarch64 but the annotation was eaten by a `pipefail` grep no-match, and macos-x86_64's runner lacks coreutils timeout entirely — slice 54 guards the grep and adds a portable watchdog fallback; slice 54's linux-aarch64 annotation (rc=124) then showed a near-empty log — the hang sits in native-target's first spawns, before the fixed-point marker — so slice 55 marks those steps (`nt start/root/uname/chmod/cwd`) and makes the annotation tail line-based with guarded kills; slice 55 then proved the aarch64 hang sits in the first git spawn's start/wait/readback (byte-audit of clone/execve/wait4/ppoll all correct), so slice 56 marks native-target's spawn helpers (`spawn/spawned/waited/captured`); slice 56's stdout markers were buffered (flush happens only pre-clone), so slice 57 moves them to stderr for true ordering. Slice 58 then root-caused the aarch64 hang: the ppoll lowering pushed the timespec's seconds value (reg0) instead of the pointer left in reg3, so the wait slept forever on a NULL timeout — fixed in `उ_सिस्कप्रक्षेपः` with the seed regenerated (also refreshing a seed that had drifted stale from the sources, now the current fixed point); emitted code re-verified by disassembly. Slice 59 raises the hosted native-run bound 1800s→3300s (job timeout 75m) after job-duration evidence (green jobs: 3–11 min total) showed macos-x86_64's suite spawns completing steadily until the bound — the rc1/2 lines are expected negative-test failures and its spawn path audits clean — and mirrors the suite's compile/run markers to stderr so any stall names its spawn in the log tail. Slice 59's run then proved the ppoll fix (aarch64 now passes the fixed point and dies at a suite assertion instead), and slicing into the asm-generic table found abstract 79 (getcwd) mapped to 17 (prctl) — fixed to 79 with the seed regenerated (slice 60); suite stderr markers now carry the `== cli` prefix the deaths grep keeps. Slice 61 traced the aarch64 suite's exit-1 (empty `count` capture with spawn rc 0) to the asm-generic table: dup2 mapped to 23 (`dup`, lowest-free-fd) instead of 24 (`dup3`), so child stdout never reached capture files on AArch64; fixed to 24, seed regenerated, full table re-audited. Slice 61's run then failed earlier (`spawn rc=127` spawning stage1 — execve failure) despite all local checks passing, so slice 62 reverts its fchmod→fchmodat lowering (a no-op: the kernel answers EINVAL to a NULL pathname and the open mode already grants +x) while keeping dup3, and nt now chmods stage1 and logs its size/magic (`== cli stage1 …`) before spawning it.

Eleven of the 23 top-level examples run in the native VM. Nine earlier examples are joined by **spiral** (use `--steps 1000000000` for 250 training epochs) and **transformer_demo** (initialization of 976 real trainable parameters). Sequence initialization supports attention projections, normalization, transformer blocks and dense layers. The sequence DSL has no full forward pass or training yet. The PEACOCK spiral generator uses a seeded random stream distinct from the reference implementation.

The remaining twelve examples are aurora, autonomous_agent, colour_lab, colour_spectral, http_server, present, scene3d, spectral_scene, tensors, ui_builder, ui_events and vyakarana. The VM still has a C host. The full compiler and remaining modules require Python. Rebuilding the original neural assistant from scratch still uses PyTorch. The shipped tools use the included model weights.

## Earlier native VM checkpoint (initial archive)

[Download earlier archives](https://github.com/Raghav549/Peacock/releases) for Windows x64, Linux x64 or macOS ARM64. The unsigned archives include source and PKB for nine of the 23 top-level examples. Run trusted code only.

| Tested examples | Native coverage |
| --- | --- |
| hello, native, tour, viparyaya | Core language, functions, collections and Unicode |
| motion, agents | Spring integration, two easing curves and single-fact planning |
| gpu | CPU matrix arithmetic. Hardware acceleration is unavailable. |
| xor, layernorm_demo | Two-input, two-class dense networks with Adam and cross-entropy. Both examples use dense layers. The latter prints a Python LayerNorm reference without executing LayerNorm. |

The remaining 14 examples still require the reference path. They cover colour and graphics (aurora, colour_lab, colour_spectral, present, scene3d, spectral_scene, ui_builder, ui_events), networking (autonomous_agent, http_server), models (spiral, tensors, transformer_demo) and grammar (vyakarana).

[PEACOCK control flow](bootstrap/control.सूत्र) now manages calls, returns, jumps, loops and exception transfers. The VM dispatch loop, bytecode loader, values, math primitives and host services still use C. Python remains necessary for the full reference toolchain. [Local neural adaptation](assistant/README.md) uses the frozen base model without importing PyTorch.

## Earlier native VM checkpoint (initial examples)

The standalone MCP server compiles submitted source without executing it. The [local transformer](assistant/README.md) uses checked-in quantized weights. Attention and depth rasterization run as PEACOCK modules. The hosted runtime is still C. Complete reference .बीज compatibility, the model DSL and interactive graphics remain separate work.

## Earlier development build

The [native VM](bootstrap/README.md) executes the self-compiler and all ten kernels. It accepts source or PKB bytecode, with a file launcher for transitive imports. The portable network and canvas examples are tested against the reference runtime. The full .बीज verifier, model DSL, tensor engine, 3D graphics and interactive display remain on the Python path.

The earlier results are historical; see the [current release notes](docs/release-notes/v0.16.0.md) for current verification.

## Earlier compiler checkpoint

The Zig-enabled Windows run passed 829 of 837 tests with eight environment skips and no failures. See [current release evidence](docs/release-notes/v0.16.0.md) and [output captures](docs/gallery.md). On Windows the seed and two subsequent generations emitted identical C. The native compiler builds itself and all ten standalone kernels. The complete VM, models and graphics still use Python.

## Historical measurements from earlier development

The earlier development series recorded strict-source mode, artifact security,
colour, native conv2d/solve, differential benchmark, pipeline chaining, and
playground-route checks. These are historical measurements, not a released or
tagged upstream version. Re-run the commands before relying on any number.
Canonical source extension: `.सूत्र`. The compiler is **not
self-hosting** (`peacock.tools.bootstrap --pipeline` chains all 7
PEACOCK-written kernel stages on the hello/xor/tour mini-corpus and proves
byte-identical `.बीज` stdout and artifact bytes against the Python compiler,
with digests recorded; `pipeline.सूत्र` keeps the chunked-literal tag-chain
hash/len gate for 60K-class selfhost sources; new decoder/cross-attention/causal
DSL is Python-authoritative until selfhost IR catches up). GitHub does **not**
yet recognise PEACOCK; local Linguist metadata and the prepared submission are
not upstream acceptance.

## 1. Current verification

### Complete suite

```bash
python3 -m unittest discover -s tests -t . -q
# Ran 1021 tests in 383.994s
# OK (skipped=3)
```

The targeted Python/integration/security run passed **77 tests**. The native-only
runner passed the 2,185-entry registry, byte-for-byte JSON parity, argument,
neural, binary64/exact-resume, exact-rational, tensor, and security regressions
on Linux x86-64 with the 4,732,156-byte fixed-point compiler of that date.

New in 2026-11-02/03: **Transformer stack — encoder + decoder with causal & cross-attention.**
* `peacock/intelligence/tensor.py:layer_norm`, `causal_mask(seq_q,seq_k)` and
  `scaled_dot_product_attention(..., is_causal)` — lower-triangular 1/0 mask,
  broadcast combine, -1e9 masked softmax; `matmul` rank N-D with batched ND.
* `peacock/intelligence/layers.py:LayerNorm` (γ/β, finite-diff), `MultiHeadAttention`
  (Xavier, split/combine, `is_causal` flag), `TransformerBlock` (872p @8/2/16),
  `CrossAttention` (Q decoder, K/V encoder, 8 tensors), `DecoderBlock` (causal
  self→cross→FFN, 3 norms), `positional_encoding` sinusoid, `Sequential`/`Model`
  with `causal_mask` support — 18 attention tests + causal/decoder smoke.
* PEACOCK DSL now accepts `सामान्यीकरण(सामान्यमान: N, सहिष्णुता: eps)`,
  `एकाग्रता(प्रारूपविस्तार: M, शीर्षसंख्या: H, कारणबद्ध: सत्य/असत्य)`,
  `रूपान्तरक(प्रारूपविस्तार: M, शीर्षसंख्या: H, अग्रविस्तार: F)`,
  `विसंकेतक(प्रारूपविस्तार: M, शीर्षसंख्या: H, अग्रविस्तार: F)` and
  `तिर्यगेकाग्रता(प्रारूपविस्तार: M, शीर्षसंख्या: H)`; `is_causal` preserved in
  `.बीज`, `disasm` shows `एकाग्रता(M,H,causal)`/`विसंकेतक`/`तिर्यगेकाग्रता`. CLI
  gives PE4001 hint `add --grant गणना`.
  see `tests/ai/test_attention.py`, `examples/transformer_demo.सूत्र`.

The current run reports three environment-gated skips. CPU fallbacks,
source-only mobile shells and compile-only checks are not counted as
hardware/device validation.

### Additional checks

```bash
./bin/peacock fuzz --iterations 1000 --seed 1
# lexer    OK handled=1000 crashes=0
# parser   OK handled=1000 crashes=0
# artifact OK handled=1000 crashes=0
# model    OK handled=666  crashes=0

python -m unittest tests.unit.test_documentation -q
# Ran 7 tests — OK

git diff --check
# clean
```

Historical focused development runs also passed:

| Area | Observed result |
|---|---|
| `tests/integration/test_finally.py` | 8/8: normal/catch/throw, return, break/continue, nested cleanup, supersession, optimizer parity and disassembly |
| self-host parser differential suite | 2/2: 15-file AST-digest corpus, finalization fixture, tokenizer/parser self-parse |
| self-host IR differential suite | 2/2: 16-file IR-digest corpus (hello/tour/xor/spiral/types/tokenizer etc.), oversized limit documented, 8 builtin IR checks |
| self-host bytecode differential suite | 3/3: 9-file core + 3 linguist bytecode-digest corpus (hello/tour/native/xor/spiral + fixtures), 8 builtin bytecode checks, tokenizer pending |
| self-host optimizer differential suite | 1/1: 16-file IR corpus lenient digest parity (Python vs PEACOCK 5-pass: const-fold/branch-fold/unreachable/peephole/DCE), 6 builtin optimizer checks |
| self-host VM differential suite | 1/1: 17-file lenient VM-digest parity (Python VM vs PEACOCK VM 7-check kernel: checked arithmetic + CALL recursion fact(5)=120 + FINALLY supersession + STRUCT/LIST ops (MAKE_LIST/LEN/INDEX/STRUCT_NEW/FIELD), slot/jump/RET/TRY/FINALLY, call-depth/host-grant budgets + 9 checks + native/pipeline stubs), 10 selfhost kernels, 17 example programs |
| bootstrap fixed-point | 3/3: Python fixed-point (10 selfhost programs → `.बीज` deterministic, 54,940 instr, artifact round-trip SHA-256), PEACOCK pipeline **strict** digest (via VM, **chunked literals** `CHUNK_SIZE=500` + **hash/len parity** `sha256[:16]+len`), `peacock.tools.bootstrap --write` emits `build/bootstrap/*.बीज` (`pipeline.सूत्र` now 4,460 instr/18 fns, 12 checks via wired `lex/parse/type/ir/bytecode/opt/vm` kernels) |
| pipeline stage chaining (`--pipeline`) | 3/3 programs (hello/xor/tour) × 7 kernel stages verified (tokenizer+parser via `selfhost_parser` bridges, type shadow, IR/bytecode strict, optimizer canonical-IR and VM module-summary strict equality), `.बीज` byte-identical to the Python-compiled reference, stdout byte-identical (xor trains to accuracy 1.0), SHA-256 digests in `build/bootstrap/pipeline-parity.json`; `tests/integration/test_pipeline_parity.py` 5/5. The VM summary is not full instruction/native-dispatch parity |
| website + playground (earlier development series) | 13/13 routes HTTP 200 on the local export server incl. `playground.html` (links+embeds the Pyodide runner) and `dist/playground/{index.html,peacock-pkg.zip}`; `test_website.py` 4/4; Vercel `create_deployment` attempted → **Access denied** (no deployment claimed) |
| spectral colour engine (2026-12-20) | `tests/frontend/test_spectral.py` 16/16: Wyman et al. (2013) CMF fit vs CIE 018:2019 reference values (few-% tolerance), red-tail ratio, Planck Wien peak/ratio, black-body colour ordering, McCamy CCT round-trip, equal-energy white (x,y ≈ 1/3), Planckian-D65 approximation, spectrum algebra/validation, HDR preservation, metameric reflectance reconstruction, Kubelka-Munk mixing |
| PBR software renderer upgrade (2026-12-20) | `tests/frontend/test_scene3d.py` 14/14: original 6 tests preserved + 8 new: smooth normals, torus/terrain counts, material validation/assignment, sky gradient + determinism, supersampling, shadow-map darkening, roughness/metallic response, exposure; `tests/integration/test_advanced_natives.py` runs `examples/colour_spectral.सूत्र` (640×240 PNG) and `examples/spectral_scene.सूत्र` through the VM |
| real rendered previews (2026-12-20) | `./bin/peacock run examples/spectral_scene.सूत्र --grant सञ्चय --root .` → `docs/assets/screenshots/spectral_scene.png` (480×300, 3,164 triangles, 2 shadow maps, 2×2 supersampling, ACES); `examples/colour_spectral.सूत्र` → `docs/assets/screenshots/spectral_colour.png` (640×240); both viewed and in README/Wiki/docs |
| native AOT | 8/8: real builds, deterministic C, VM-identical output, recoverable ABI faults and zero live allocations after success/fault runs |
| LLM + compute backends | 18 tests, 1 OpenCL skip: real loopback provider, schema/grant/budget/redirect checks, CPU and non-square matmul |
| HTTP server/finalization/LLM/GPU combined regression | 31 tests, 1 OpenCL skip after the final server hardening |

Fuzzing is deterministic and limited to those inputs; it is not a security
proof. Focused results are included in the complete-suite total, not added to it.

### Packaging and native execution

Historical packaging checks built and installed wheels in empty temporary
targets and verified package data. Those artifacts are not current 0.16.0
release candidates; no new wheel is implied by this status page. The installed
historical package then compiled `examples/native.सूत्र` with a host C compiler.
The resulting
standalone executable printed:

```text
native total: 30
native list: [1, 2, 3, 30]
स्वतन्त्रम्
```

The installed-package shared library returned the same output with zero live
allocations. The same generated example completed under AddressSanitizer and
UndefinedBehaviorSanitizer with leak detection enabled. The native
shared-library/desktop path was also built and inspected during
development: an x86-64 PIE desktop launcher used the generated PEACOCK C library
plus system C/math libraries, not Python, and its output matched the VM
byte-for-byte. Android/iOS were not built.

## 2. Working implementations

* **Sanskrit language/core:** hand-written Unicode lexer, recursive-descent
  parser and recovery diagnostics; NFC identifiers and Devanagari digits;
  static types/scopes/returns; capability checking; typed PIR, verification and
  optimisation; verified `.बीज` artifacts and disassembly; `अक्षरमाला.विपर्यय()`
  (string reverse, `examples/viparyaya.सूत्र` smoke-test) and `सूची.विपर्यय()`.
* **Runtime:** checked 64-bit arithmetic, lists/strings/structs/ranges, catchable
  faults, uncatchable panic/resource exits, nested `यत्न`/`गृह्ण`/`अन्ते`
  unwinding and cleanup supersession. `अन्ते` is included in the self-hosted
  tokenizer/parser and AST-digest oracle.
* **Independee.
* **Independent native subset:** deterministic C11 control-flow generation,
  checked values/operators/lists/strings/functions, standalone executables and
  an embeddable `peacock_run` shared-library ABI with output callbacks and
  recoverable errors. Unsupported opcodes fail before C compilation.
* **AI:** broadcasting tensors, reverse-mode autodiff, Dense/LayerNorm/
  MultiHeadAttention/Transformer/CrossAttention/Decoder + positional_encoding +
  causal masking, SGD/Adam, XOR/spiral training, evaluation, `.ज्ञान`
  serialisation and int8 analysis; deterministic Dijkstra agents; bounded
  OpenAI-compatible LLM/tool agents with schemas, grants, traces and aggregate budgets.
* **Compute:** CPU addition/multiplication/ReLU/matmul and a real OpenCL 1.2
  implementation using device kernels/buffers. CPU tests pass, including
  non-square `[m,k] × [k,n]`; actual OpenCL execution remains untested here.
  Transformer/decoder training uses only the CPU autodiff path.
* **Graphics/UI:** advanced sRGB/XYZ/Lab/Oklab/Oklch colour, CIEDE2000, weighted
  and approximate-subtractive mixing, gamut mapping; spectral colour engine
  (`spectral.py`: analytic CIE 1931 CMFs, Planck black-body spectra, immutable
  `Spectrum`, CAT02-adapted reflectance colour, metameric reconstruction,
  single-constant Kubelka-Munk); RGBA canvas/PNG with optional ACES/Reinhard
  tone mapping at save; CPU 3-D renderer with perspective, per-subsample depth,
  smooth normals, Cook-Torrance/GGX materials, procedural patterns, torus and
  noise-fBm terrain meshes, sky gradient, depth-map shadows and 1–4×
  supersampling; retained Sanskrit UI, layout, audits, bounded bubbling events,
  text/enabled/focus mutation and HTML export. Real previews:
  `docs/assets/screenshots/{spectral_scene,spectral_colour}.png`.
* **Interactive hosts:** browser `/event` + `/fragment` UI host and native X11
  window/pointer/key/close host. Real loopback browser event tests pass; the
  display-dependent X11 test is skipped without `DISPLAY`.
* **Servers:** fixed frame HTTP hosting and PEACOCK-owned synchronous HTTP
  listeners with numeric-IP binding, bounded UTF-8 requests/responses, actual
  port query and host cleanup. Real Sanskrit POST/201 and raw-socket negative
  tests pass.
* **Grammar:** attributed offline corpus of all 3,983 Aṣṭādhyāyī sūtra texts,
  inheritance/anuvṛtti display, generic Māheśvara pratyāhāra expansion, 20
  executable sandhi rules with varṇa/paribhāṣā/adhikāra ordering and derivation
  traces, plus śabda (12 paradigms)/dhātu (12 dhātus)/samāsa (17)/kāraka (9
  sentence kinds)/validator and 10 vyutpatti prakriyās (`6.1.77`, `6.1.78`,
  `6.1.87`, `6.1.88`, `6.1.101`, `6.1.109`, `6.1.113`, `8.2.39`, `8.3.15`, `8.3.23`,
  `8.3.34`, `8.4.40` etc.; 46 executable transforms via `sutra_engine` with 5
  paribhāṣā — 1.4.2 paraṃ kāryam, 1.4.1, 1.1.66, 1.1.67, 8.2.1 asiddha).
* **Self-host components:** PEACOCK-written tokenizer, full-grammar parser
  with AST-digest parity, deterministic `formatter.सूत्र` (brace-depth,
  operator spacing, idempotent) and user-module system (`उपयोग <file>;`
  file imports with recursive merge, qualified `module.func`, `रूपेण` aliases for file and builtin namespaces, circular detection, 233 compiler tests);
  experimental VM-executed semantic-shadow probes, `selfhost/ir.सूत्र` PIR builder (765 lines, 8 checks, 16-file parity) and `selfhost/bytecode.सूत्र` bytecode emitter (628 lines, 8 checks, 9-file core + 3 linguist parity) and `selfhost/optimizer.सूत्र` optimiser (650 lines, 6 checks, constant/branch/unreachable/peephole/DCE with 5-pass pipeline — `parser.सूत्र`/`type_model.सूत्र` exceed 256-slot VM limit). Python remains authoritative
  for production semantics, IR, bytecode and VM.
* **Applications/tooling:** thirteen-route PEACOCK-authored static website
  (incl. the Playground route that embeds the browser runner),
  examples, CLI compiler/VM/native/grammar/audit/bench/fuzz/test/keygen commands,
  signed/encrypted `.बीज` containers (v2), strict-source mode, generated
  Linguist/VS Code grammars and linked subsystem manuals.

## 3. Partial implementations and explicit boundaries

* **Native AOT:** only the opcodes/natives listed in `docs/native.md`. General
  cleanup unwinding, structs/maps/objects, user modules, UI, HTTP, tensors/GPU
  and model declarations are not silently
  compiled. Embedded C state is currently process-global, not thread-safe or
  reentrant; the ABI is not stable across versions.
* **Language:** user modules are file-based `उपयोग` with qualified `module.func` and `रूपेण` aliases (flat+qualified merge, no visibility control or package versioning); functions can be stored and passed as values without captured state; generics, closures, enums/match, traits, general concurrency and async/await remain unimplemented.
* **LLM agents:** bounded iteration over host-registered tools, not AGI,
  unrestricted autonomy or a bundled model. No external hosted-model quality
  evaluation was performed. Tool handlers are cooperative and need their own
  I/O timeouts; schema validation is not semantic proof that an action is safe.
* **GPU:** four synchronous operations only. No OpenCL device was available;
  CUDA/Metal/Vulkan, device-resident graphs, GPU autodiff/training and GPU 3-D
  are not implemented.
* **UI:** no complete complex-script shaping, native accessibility API,
  text-input widget, drag/drop or general frame scheduler. Browser and X11 are
  limited hosts, not a finished cross-platform widget toolkit.
* **Servers:** plaintext development/native transports without authentication,
  TLS, multi-tenant isolation, chunked requests, pipelining, binary bodies or
  concurrent request dispatch. Loopback is the CLI default; exposure needs OS
  isolation and a hardened proxy.
* **Grammar:** 3,983 searchable texts; 46 executable transformations (20 sandhi + 26 paribhāṣā/kāraka/śabda/dhātu/samāsa). Executable coverage is measured separately from textual corpus.
  Declension, conjugation, samāsa, kāraka, ordered rule interaction and complete
  executable Pāṇini remain open. Connected-literature entries are a catalogue,
  not bundled full texts.
* **Models:** one input/output, Dense only, small local datasets and no general
  data pipeline. Quantised models are analysis output, not an executable format.
* **Self-hosting:** parser diagnostics/recovery and typed AST are incomplete;
  the semantic shadow does not cover every native/member/model rule. There is
  no compiler fixed point independent of Python.
* **CPython-scale completeness:** user modules, maps/containers, independent GC,
  concurrency, Unicode shaping, packaging and broad platform CI remain gaps.
  The pinned inspection and the implemented `अन्ते` response are recorded in
  [`docs/CPYTHON_AUDIT.md`](docs/CPYTHON_AUDIT.md).

## 4. Platform evidence

| Target | Current status | Evidence / missing gate |
|---|---|---|
| Linux VM/headless | working | complete suite and real CLI examples |
| Static web/frame host | working | PNG/manifest/HTML and real HTTP tests |
| Interactive browser UI | working development host | real POST wakes VM and republishes Sanskrit UI |
| PEACOCK HTTP server | working bounded subset | real request/response and raw-socket limits |
| Native executable/library | working documented subset | real C builds, `ctypes` ABI and installed-wheel smoke |
| Linux desktop shell | executed | x86-64 PIE; VM-identical output |
| Native X11 window | implementation + model tests | real display test skipped; requires X11/`DISPLAY` |
| OpenCL | implementation + CPU reference | hardware parity skipped; no device/driver |
| Android | source/generated-C only | SDK/NDK, JNI build, APK and emulator/device tests pending |
| iOS | source only | Xcode simulator/device/signing/distribution tests pending |
| WebAssembly | not implemented | backend and browser ABI required |
| Non-Linux desktop | not tested | no hosts available |

## 5. Historical bootstrap benchmarks

The checked-in reference snapshot was generated at commit `755fbc8` on a dirty
working tree: CPython 3.11.2, Linux 6.1.158 x86_64, 2 vCPUs, 3.8 GiB RAM, no
GPU. It was **not re-run** for 0.4 and contains no native-AOT/GPU comparison.
Generate a new report with `./bin/peacock bench --json benchmarks/latest.json`.

| Category | Measurement | Historical result |
|---|---|---:|
| Compiler | hello, full pipeline | 0.518 ms |
| Compiler | tour (63 lines, 477 instrs) | 4.130 ms |
| Compiler | selfhost tokenizer | 14.793 ms |
| Compiler | synthetic throughput | 311.6 KiB/s |
| Runtime | tight loop, 640,027 steps | 224.9 ms |
| Runtime | VM dispatch | 2.85 M steps/s |
| Intelligence | 48×48 matmul | 8.032 ms (27.5 MFLOP/s) |
| Intelligence | XOR, 100 epochs | 30.148 ms (loss 0.010279, acc 1.0) |
| Frontend | 320×180 gradient | 123.7 ms |
| Frontend | PNG encode 320×180 | 73.5 ms |
| Motion | spring substeps | 772,727 steps/s |

These values describe the pure-Python bootstrap on one container, not native
PEACOCK or production hardware. See `research/benchmark-methodology.md`.

## 6. External boundaries and known deviations

* Core runtime/tests use Python 3.11 standard-library modules; no NumPy,
  PyTorch, LLVM, React or third-party runtime package is required. Optional
  native builds need a C compiler; X11/OpenCL/mobile toolchains are platform
  boundaries. An LLM provider is contacted only when explicitly configured and
  invoked; no provider is bundled.
* Float32 tensors round on storage but arithmetic uses binary64 before storage;
  this is a documented deviation from strict binary32 arithmetic.
* `Int / Int` truncates toward zero and `%` takes the dividend's sign.
* VM memory is managed by CPython, including its own cyclic GC outside PEACOCK
  semantics. There is no independent language GC API; native AOT tracks and
  releases run-scoped allocations. Neither provides a complete process-memory quota.
* Capability confinement is process-level and best effort, with filesystem
  TOCTOU exposure. It is not a kernel sandbox or proof of multi-tenant safety.
* Tokenizer parity compares counts and non-string token classification; string
  escape decoding is not fully differentially asserted. Parser AST digests
  intentionally elide literal values and source spans.
* `.gitattributes` is only a local language hint. The Linguist submission is
  prepared, not submitted/accepted; VS Code metadata is not a published extension.

## 7. Next priorities

1. Broaden cited executable grammar rules and derivation/ambiguity tests.
2. Harden UI tree concurrency, shaping/accessibility and real-display coverage.
3. Expand VM/native differential coverage and make embedded native state
   thread-safe before claiming concurrent embedding.
4. Run Android/iOS/X11/OpenCL platform CI on real toolchains/hardware.
5. Complete self-host parser diagnostics and semantic parity without promoting
   the experimental shadow prematurely.
6. Add user modules, deterministic packaging and the next independent compiler
   stages; do not label bounded agents as AGI or subset servers as production
   multi-tenant infrastructure.

See [ROADMAP.md](ROADMAP.md) for acceptance criteria and dependencies.
