# PEACOCK Roadmap

PEACOCK 0.17.0 is the current stable release: the native toolchain (sankalak + mayura VM + PEACOCK CLI) is verified by the six-target native CI matrix and the full native regression suite (`./bin/peacock test`). Release history lives in [CHANGELOG.md](CHANGELOG.md); current verified status is in [STATUS.md](STATUS.md).

## Independence audit

The [direct compiler](docs/direct.md) is experimental. The fifteen-section scoped audit is [research/independence-sections.md](research/independence-sections.md). The following boundaries remain open. Recheck them when changing the default path.

| Area | Evidence and next acceptance test |
|---|---|
| Bootstrap | bootstrap/compiler.सूत्र shares its frontend with the direct emitters. tools/direct.sh establishes a PKB fixed point. Forward and recursive calls now work. The compiler itself defines records and uses lists of text and records, which the integer-only allocator cannot represent. Implement records, general text, nested collections, exceptions and file I/O before attempting a standalone rebuild. [सङ्कलक](docs/sankalak.md) is a separate compiler whose current local Linux x86-64 fixed point is 4,732,156 bytes (the earlier 2,681,448-byte result is historical); all 174 original catalogued natives now have PEACOCK implementations in its portable library, and the 1,153 expanded `अङ्क`/`तर्क` commands are resolved natively by the compiler (Devanagari index passed as a compile-time constant to a PEACOCK runtime function). Next: other platforms (Windows/macOS x86-64/ARM64), full native registry replacement beyond the existing JSON parity CLI, and broader language/ecosystem expansion. |
| Runtime | bootstrap/control.सूत्र handles control decisions. bootstrap/vm.c and peacock/native/runtime.c still implement value execution and memory. The standalone backend supports bounded frames and a process-lifetime arena for 128 integer lists. The arena test checks exhaustion on allocation 129. It needs managed heap ownership, root tracking and reclamation, stress and memory-safety tests, thread isolation, scheduling and capability enforcement before VM retirement. सङ्कलक carries its own PEACOCK runtime with a conservative collector and an opt-in run-time capability sandbox (`--sandbox`/`--grant`/`--root`). |
| Platforms | The refreshed current-source cross-build emits Linux ELF64 x86-64/AArch64, Windows PE32+ x86-64/ARM64, and macOS Mach-O 64-bit x86-64/ARM64 compilers; independent header inspection confirmed the machine fields. The current Linux x86-64 target passed its fixed-point, native-runner, and hello gates. The other five targets were not executed locally. Hosted native runners, QEMU/Wine/emulation where permitted, ABI/linking fixtures, and differential execution remain required for those targets; inspection is not native execution. |
| Language coverage | The Python reference `builtins.NATIVES` mapping has **1,327 keys** and 1,330 signatures: the original 174 entries (which include aliases and overloads) are preserved, plus 1,153 distinct `अङ्क`/`तर्क` commands. Every new command has Sanskrit source/name mapping, a signature, English and Sanskrit documentation, a Sanskrit example, an independent verifier check and a behaviour/failure test; all 1,153 examples compile together and 256 distinct ternary truth tables are checked. Provenance is `conventional` (standard modern operations, PEACOCK-assigned Sanskrit names). The Python reference and `सङ्कलक` both implement the 1,153 expanded commands with identical printed output (the C VM does not); `सङ्कलक` returns `क्रमगुणन` as exact decimal text because its native integer is 64-bit. The original 174 entries still include aliases/overloads counted as separate keys. See [commands.md](research/commands.md) and [the audit](research/independence-audit.md). |
| Math symbols and primary texts | [primary-texts.md](research/primary-texts.md) records what was actually verified for Pāṇinian, Nyāya, prosody and Sanskrit mathematical sources; [symbols.md](research/symbols.md) catalogues **2,185 unique executable symbols** with explicit provenance (528 `attested`, 43 `modern-generalization`, 10 `conventional`, 1,604 `peacock-original`). The registry is Python-authoritative with native JSON parity coverage and does not embed the Dhātupāṭha, Gaṇapāṭha or any manuscript; historical claims remain at the ledger's stated limits. |
| Grammar | [Range expansion](research/sound-ranges.md) now runs from fourteen rows. tools/embed_grammar.सूत्र now generates the corpus and bounded morphology tables natively. The new role candidates depend on a supplied voice hint. Require competing parses, context tests and licensed witnesses before extending automatic segmentation. |
| Learning and tools | assistant/neural.py still uses PyTorch and assistant/fit.c refits a head. The standalone perceptron tests integer updates on six samples. The experimental `सङ्ख्यमात्रिका` module now tests flat tensors, broadcasting, supported reverse- and forward-mode differentiation and losses natively (`research/native-tensor.md`). `तन्त्रजाल` now tests explicit-width dense construction, Sanskrit activation names, general three-class Adam and SGD/MSE training, model-checkpoint reload, and exact stateful Adam/SGD resume with binding and malformed-sidecar checks (`research/native-neural.md`); held-out training, complete dtype/autodiff parity, keyed checkpoint authentication if required, and general layer/VM/AOT parity remain before replacing the reference stack. The offline agent, MCP host, editor and headless renderer do not establish a native LSP, general reasoning, a GPU pipeline or window event loop. |
| Distribution | The starting checkout contained 167 tracked Python files including reference code, tests and build tools. Compare the full regression suite, package creation, grammar generation and editor behavior before removing each dependency. Preserve the existing interface while replacing the host. `tools/independence_audit.सूत्र` now computes the current inventory (files, Python imports, portable/embedded module coverage, native and symbol counts, verifier status) and `--check` detects drift; run it after repository changes. |

## Earlier native compiler checkpoint

The [independent subset](bootstrap/README.md) reproduces its C output and builds all ten kernels. For full parity, test recursive module resolution and aliases, Unicode normalization, cleanup on exceptional exits and bytecode emission against the reference compiler. Library coverage must include models and graphics before the Python CLI can be retired.

The phase history below includes earlier reference and bootstrap milestones. Consult the current independence audit above before treating an older partial phase or unreleased increment as the latest status.

This roadmap is ordered by dependency, not by excitement. A phase is complete
only when its acceptance criteria are backed by tests in this repository. Phase
statuses are updated in [STATUS.md](STATUS.md); this file defines the plan.

Legend: **done**, **partial**, **planned**, **blocked** (external prerequisite).

---

## Phase 0 — Foundations — **done**

Deliverables: repository structure, [project license](LICENSE.md), README with honest status,
specification skeleton, architecture, contributing/security policies, CLI entry
point, test harness.

Acceptance criteria:

* a clean checkout runs `./bin/peacock version` without third-party packages;
* documentation identifies unimplemented areas and the bootstrap boundary;
* tests can be run with one documented command.

## Phase 1 — Language core — **done** (subset)

Deliverables: hand-written lexer, recursive-descent parser, AST, diagnostic
system, static type model, semantic analyser with scopes and definite-return
checks, capability checking, positive/negative tests for every accepted
construct.

Acceptance criteria:

* every grammar construct in `SPECIFICATION.md` has a positive test and at least
  one negative/diagnostic test;
* malformed input never crashes the lexer/parser (fuzzer, 1,000+ inputs);
* spans and caret diagnostics are correct on multiline input;
* reserved keywords fail with targeted messages.

Delivered incrementally: user file imports (`उपयोग <file>;` with dotted paths,
same-directory and `peacock_modules/` search, recursive merge, circular detection,
qualified `module.func`, and `रूपेण` aliases for both file and builtin namespaces;
233 compiler tests green; see `docs/language/modules.md` and `examples/modules/`). Remaining
for a future version: re-exports, visibility control, package versioning, generics, enums, pattern
matching, closures, traits, concurrency.

## Phase 2 — Compiler and bytecode — **done**

Deliverables: typed PIR, verifier, constant folding/branch folding/DCE/peephole
optimiser, bytecode emitter, image verifier, `.बीज` container with SHA-256
(optional v2 Ed25519 signature and ChaCha20-Poly1305 encryption —
experimental), disassembler, and `--strict-source` mode (PE1101/PE1104/PE1105
plus always-on mixed-script/confusable rejection PE1102/PE1103).

Acceptance criteria:

* optimised and unoptimised programs produce identical observable behaviour;
* the verifier rejects bad registers, jump targets, arities, unknown natives and
  unknown capabilities;
* artifact round-trips are byte-identical and tampering is detected;
* compilation is deterministic.

## Phase 3 — Runtime and security — **done** (subset)

Deliverables: stack VM, checked arithmetic, list/string/tensor operations, struct
values, try/catch/`अन्ते`, capability gate, resource budgets, sandboxed filesystem
(including grant-gated `सञ्चय.निधिरचना`), fuzzers and security regression suite,
plus signed/encrypted `.बीज` containers (v2: `keygen`, `build --sign|--encrypt`,
`run --trust-root`, PE5010–PE5012;46 security tests, experimental until
independent review).

Acceptance criteria:

* every `try/catch` path is tested, including rethrow and uncatchable panics;
* `अन्ते` is tested for normal/error/return/break/continue completion, nesting,
  cleanup supersession and optimised/unoptimised parity;
* `..`, absolute paths, symlinks, NUL bytes and oversized files are rejected;
* the host can deny declared capabilities and the denial grants nothing;
* step/depth/output/tensor/dataset/epoch limits are enforced;
* fuzzers find no crash in lexer/parser/artifact/model loaders across seeds.

Remaining: process-level sandbox hardening (seccomp/landlock or WASM isolation),
memory accounting and collection, deterministic scheduling.

## Phase 4 — Intelligence engine — **done** (small + transformer models)

Deliverables: tensor engine with broadcasting and reverse-mode autodiff, Dense/
LayerNorm/MultiHeadAttention/Transformer/CrossAttention/Decoder + positional
encoding + causal masking, batched matmul and scaled dot-product attention,
SGD/Adam, cross-entropy/MSE, XOR and spiral datasets, training reports,
evaluation metrics, `.ज्ञान` serialisation and int8 quantisation, `nn.conv2d`
with reverse-mode gradients (finite-difference verified) and
`lu_decomposition`/`nn.solve` (partial pivoting, exact-rational reference,
singular → PE6001). DSL layers
`सघन/सामान्यीकरण/एकाग्रता(कारणबद्ध)/रूपान्तरक/विसंकेतक/तिर्यगेकाग्रता` with
`प्रारूपविस्तार/शीर्षसंख्या/अग्रविस्तार/निवेशविस्तार/प्रसङ्गविस्तार` are
type-checked and round-trip via `.बीज`. Phase 4 also has a bounded
symbolic-agent library (string blackboards, condition/action/effect rules,
positive-cost Dijkstra planning, salience tie-breaking, execution and traces,
gated by `गणना`) and a bounded LLM/tool loop (host-configured providers, JSON
schemas, capability checks, redirects disabled, aggregate budgets, gated by
`सञ्जाल`; default tools offline grammar/calculator). `gpu.py` adds tested CPU
ops and an OpenCL 1.2 implementation for add/multiply/ReLU/matmul, with no
actual-device result in this environment.

Acceptance criteria:

* finite-difference gradient checks pass for representative graphs (now includes
  attention and layernorm);
* XOR reaches accuracy 1.0 and loss < 0.01 with a recorded configuration;
* transformer forward/serialisation round-trip preserves output (tested);
* model round-trips preserve predictions;
* corrupt/truncated models are rejected.

Still planned: convolution, embedding/sequence data loaders, mixed precision,
larger-scale training, CPU performance, device-resident/autodiff GPU graphs
(GPU attention not yet), beam search/KV-cache and actual OpenCL hardware CI.
Agent follow-up requires cancellable tool execution, richer host tools,
persistent blackboards, plan monitoring and model quality/safety evaluation;
none of that is an AGI claim.

## Phase 5 — Frontend, colour and UI — **partial**

Delivered: perceptual colour pipeline (sRGB/XYZ/CIELAB/Oklab/Oklch, WCAG,
CIEDE2000, weighted/perceptual/polar/approximate-subtractive mixing, gamut
mapping, CAT02 chromatic adaptation, ACES/Reinhard tone mapping and
Display-P3/Rec.2020 wide gamuts — colour-science-reference pinned), software
RGBA canvas, PNG, flex layout, and a reusable retained UI
library with panels/text/buttons/links, flow/grid layout, hit testing,
accessibility audits and escaped responsive HTML. It now includes bounded event
bindings/queues, bubbling, text/enabled/focus mutation, an interactive browser
host and a native X11 window/event host. A separate app-specific static
website exports thirteen routes through the real toolchain, including a
Playground route that links and embeds the Pyodide browser runner. Phase 5 also
includes CPU 3-D cube/UV-sphere meshes, Euler transforms, perspective,
back-face culling, reciprocal-depth buffering and coloured point lights.

Acceptance criteria met: colour reference values, CIEDE2000 vectors, mixing and
gamut tests, UI layout/hit-test/audit/HTML tests, real browser POST/event
dispatch and headless X11 event-model tests, 3-D geometry/depth/light tests,
real `.सूत्र` UI/3-D exports, PNG round-trip/CRC rejection and website routes.
An actual X11 display was not available, so native-window execution is not yet
recorded as verified.

Historical graphics increment (2026-12-20): `peacock/frontend/spectral.py`
adds analytic CIE 1931 colour matching (Wyman, Sloan & Shirley 2013), Planck
black-body spectra, a discrete `Spectrum` with CAT02-adapted reflectance
colour, metameric reflectance reconstruction and single-constant Kubelka-Munk
mixing; `scene3d.py` gains smooth normals, a Cook-Torrance/GGX direct-lighting
material, procedural patterns, torus and height-field terrain meshes, sky
gradient, depth-map shadows (first four point lights, 100° cone), 1–4×
supersampling and exposure; real previews are rendered by
`examples/spectral_scene.सूत्र` and `examples/colour_spectral.सूत्र`; 16 spectral
tests and 7 new renderer tests. The subtractive mixing mode still uses the
three-channel approximation, and the renderer shades RGB albedos rather than
integrating spectra per pixel (no spectral path tracer).

Still required before a complete interactive UI/3-D platform: text measurement
and complex-script shaping, native accessibility APIs, text-input widgets,
theming, image decoding beyond PNG, UV image textures, orthographic camera,
image-based lighting, ray tracing, particles, skeletal animation and GPU 3-D.
Browser layout uses HTML/CSS with a small explicit event/refresh script, not a
general browser PEACOCK runtime.

## Phase 6 — Motion and physics — **partial**

Delivered: named easings, cubic Bézier solver, damped springs, keyframe
timelines with numeric/colour interpolation, row/column layout, deterministic
2-D AABB physics.

Still required: animation composition/cancellation, gesture-driven motion,
constraint solver, 3-D rigid bodies, collision broadphase, particles, and
integration with a real frame scheduler.

## Phase 7 — Platform hosts — **partial**

> **0.17.0 update (2026-12-28):** six-target cross-build green in CI; native execution verified on Linux x86-64, Linux AArch64, Windows x86-64 and Windows ARM64 (run `52251193755`). Both macOS jobs in that run were cancelled before a verdict — macOS execution remains **pending re-verification**. Phase stays *partial* until macOS execution concludes.

Delivered: platform-neutral `Frame`/`Backend` contract; headless PNG host;
static web viewer; stdlib HTTP frame server; interactive retained-UI browser
host; native X11 window host; PEACOCK-owned bounded synchronous HTTP servers;
and `चित्र.प्रदर्शय`/`दृश्य.प्रदर्शय` with the `दृश्य` capability. Native C
shared-library generation is embedded by an executed Linux desktop shell.
Android Activity/JNI and iOS SwiftUI/Objective-C shell sources are present, but
have not been built on their platform toolchains here.

Acceptance criteria met: PNG frames served over HTTP, viewer contains no script,
health route works, malformed routes fail cleanly; a program presents four frames
through the real VM and the manifest records all four. Real browser/UI POST and
PEACOCK HTTP request/response tests pass; native desktop output matches the VM
byte-for-byte and uses the generated C library without a Python runtime. The independently
PEACOCK-authored `website/site.सूत्र` exporter also builds thirteen static
HTML/CSS routes (plus the separately copied browser playground runner), but is
not a platform runtime or an interactive UI system (see
[website/README.md](website/README.md)).

Still planned:

| Host | Status | Prerequisite |
|---|---|---|
| Headless/server (Linux) | working; reachable from `.सूत्र` via `--serve` | — |
| Static web viewer | working and reachable from `.सूत्र` via `--present` | — |
| Interactive UI browser | working; real POST/event test | production auth/TLS if exposed |
| Native X11 window | source and event model tested; display run pending | X11 + `DISPLAY` |
| Native C desktop shell | working on Linux x86-64; VM-identical output | wider AOT opcode coverage |
| Android | Activity/JNI/C sources only here | SDK/NDK build, APK and emulator/device tests |
| iOS | SwiftUI/Objective-C/C sources only here | macOS + Xcode simulator/device/signing tests |
| WASM runtime | planned | bytecode/WASM backend and browser ABI |

No mobile target may be claimed until it builds, installs and runs on a device or
emulator and the result is recorded.

## Phase 8 — Native performance backend — **partial**

Delivered: checked native value representation, deterministic C11 control-flow
codegen for a verified bytecode subset, standalone executables, an embeddable
`peacock_run` shared-library ABI with output callbacks/recoverable faults, and
an executed Linux desktop host. Strict warning builds and eight native AOT tests
cover VM-identical output, deterministic generation, unsupported-opcode rejection
and embedding failures. This is not whole-language AOT or a stable plugin ABI.

Still required: `अन्ते`/general objects/modules and wider native-library parity;
thread-safe/reentrant runtime state; independent memory-management design;
cross-platform builds; and reproducible interpreter/native benchmarks recording
hardware, compiler, flags and input sizes. No performance advantage is claimed
without those measurements.

Acceptance criteria for completion:

* every opcode declared supported passes the same semantic fixtures on VM and
  native backends, optimised and unoptimised;
* the performance report states hardware, compiler, flags and input sizes;
* no benchmark claim is made without a checked-in reproduction command;
* bounds, capabilities and resource limits are preserved, with unsupported
  privileged operations rejected before C compilation.

## Phase 9 — Self-hosting — **partial**

> **0.17.0 update (2026-12-28):** compiler fixed point verified in CI (seed SHA-256 `2a3b8373…89ac`; compiler 5,025,684 bytes, SHA-256 `9092865b…`); CLI and tools are native PEACOCK. Remaining partiality is profile-subset coverage ([`docs/sankalak.md`](docs/sankalak.md)), not the bootstrap chain.

Delivered: `selfhost/tokenizer.सूत्र` with token parity, and
`selfhost/parser.सूत्र` covering the full 0.4 grammar, including
model/training declarations and `अन्ते`. The parser produces a canonical AST digest that is
byte-identical to the bootstrap parser on its 15-file core corpus (seven
examples, six Linguist samples and two syntax fixtures), plus self-parse. This
increment expands `selfhost/type_model.सूत्र` into an executable PEACOCK kernel for recursive type
relations, expression result rules, lexical bindings, declarations, assignments,
user-function signatures/calls, conditions, returns and iterable checks.
`compile_source(..., semantic_mode="shadow")` and opt-in CLI `--semantic-shadow`
flags translate supported typed-AST facts into generated PEACOCK probes, execute
them in the VM, and compare against the Python oracle. Regressions cover valid
and invalid inputs, selected diagnostic equality, the `.सूत्र` corpus and
ErrorType iterable recovery. Python semantic analysis remains authoritative;
the kernel does not generate diagnostics, misses several semantic domains and
is not a replacement analyser. This increment adds `selfhost/ir.सूत्र` — a flat
PIR builder with slots/registers, labels/branches/jumps, const/slot/binop/call/method/make_list/range/index/field/len/assert/struct/try/catch/finally/model_init/training_method and structural verification. It achieves IR-digest parity with the Python IR on a 16-file corpus (examples, linguist, fixtures, tokenizer, xor/spiral) via `peacock/compiler/selfhost_ir.py` and `tests/integration/test_selfhost_ir.py` (the 1,139-line parser and 563-line type_model exceed the 256-slot VM limit for the single-`main` shadow wrapper).

Stages:

1. tokenizer — **done** (4 fns, 1951 instrs, token parity);
2. parser + AST — **done** (57 fns, 8619 instrs, 15-file digest + self-parse; recovery `PE2xxx` still pending);
3. semantic analyser/type checker — **partial** (32 fns, 5535 instrs, 56 checks; scope/name/call/return/condition/iterable probed, diagnostics/fields/methods still Python-authoritative);
4. IR/optimiser/bytecode emitter — **done** (PIR `ir.सूत्र` 774L 53 fns 6376 instrs 8 checks 16-file parity + `bytecode.सूत्र` 635L 83 fns 4702 instrs 8 checks 9+3 parity + `optimizer.सूत्र` broader 16-file corpus comparison historically lenient; the hello/xor/tour bootstrap gate now requires exact canonical optimized-IR equality);
5. VM + host ABI — **partial** (`vm.सूत्र` 845L 48 fns 10146 instrs 9 checks: checked arithmetic, CALL recursion, `FINALLY` supersession, `MAKE_LIST/LEN/INDEX/STRUCT/FIELD`, `TRY/CATCH/FINALLY`, depth/host-grant budgets; `native.सूत्र` 106L 7 fns 3624 instrs 6 checks; `pipeline.सूत्र` 172L 7 fns 3455 instrs 6 checks);
6. fixed point — **partial** (`peacock/tools/bootstrap.py` strict Python fixed-point for 10 selfhost programs → `.बीज` 53k instr SHA-256 deterministic + artifact round-trip, `peacock_lenient` via VM `pipeline.सूत्र` 6 checks, `build/bootstrap/*.बीज` written, `tests/integration/test_bootstrap.py` 3/3); **`--pipeline` now chains all seven real kernels** (`tokenizer→parser→type_model→ir→bytecode→optimizer→vm`) on the hello/xor/tour mini-corpus — new `selfhost_parser` bridges give token-stream and canonical-AST parity, optimizer and VM stages require exact canonical optimized-IR/module-summary equality, and the `.बीज` is byte-identical to the Python-compiled reference with recorded stdout/digests (`tests/integration/test_pipeline_parity.py` 5/5). The VM summary is not full instruction or native-dispatch parity. What remains for the fixed point is stage-1 self-compilation of the full compiler (60K-class sources stay on the tag-chain/hash gate) and stage-2 reproduction.

Acceptance criteria for "self-hosting": a reproducible build where stage 1 is
produced by the bootstrap compiler, stage 2 by stage 1, and stage 1/stage 2 agree
on output; the bootstrap is not required to run the tests. The native subset reaches a C fixed point. Full-language self-hosting remains open.

## Phase 10 — Ecosystem and research tooling — **partial**

Delivered: deterministic `peacock fmt`/`पुनःस्वरूपय` (Python bootstrap + PEACOCK-native `selfhost/formatter.सूत्र` 1011-instr shadow, brace-depth + operator-spacing, idempotent, `--check` gate), `peacock lint` (check+fmt), `peacock new`/`peacock init` project scaffolds (`peacock.toml`, `main.सूत्र`, `.gitignore` templates: app/lib/site), `peacock doc` markdown generator from typed AST, `peacock package` with deterministic sha256 fingerprinting and validation, `peacock install`/`update` into `peacock_modules/` with provenance (`peacock.install.json`), plus `peacock debug`/`train`/`infer`/`agent`/`scene`/`colour` developer commands, and expanded `peacock tools.formatter`/`package` libraries. Editor TextMate/VS Code grammars remain prepared-but-unpublished; language server and full experiment runner are still planned.

Still required: language server, deterministic package version resolution, reproducible experiment runner, dataset/model registries.

AGI research tooling is scoped as infrastructure for experiments (tensor
programs, deterministic runs, evaluation, provenance), **not** as a claim that
PEACOCK is an AGI or that AGI has been achieved. Safety, interpretability and
evaluation work must be documented with negative results and limitations.

Acceptance criteria:

* package installation is deterministic and capability-audited;
* every experiment records seeds, data provenance, code revision and environment;
* no benchmark or capability claim is made without a reproducible artifact.

## Phase 11 — Sanskrit grammar and connected literature — **partial**

Delivered: an attributed, offline package of all 3,983 Aṣṭādhyāyī sūtra texts;
validated lookup/search, inheritance references and anuvṛtti display; generic
Māheśvara pratyāhāra expansion; 16 executable sandhi rules with varṇa/paribhāṣā
and ordered interaction, plus śabda/dhātu/samāsa/kāraka/derivation/validator with
derivation traces and 32 native `.सूत्र` calls and a Sanskrit CLI (26 executable
transforms). Provenance and the distinction between textual and executable
coverage are recorded in `peacock/vyakarana/data/` and `docs/language/vyakarana.md`.

Still required: broader sandhi (full consonant/visarga coverage beyond the 20
rules), expanded śabda/dhātu paradigms beyond the initial 12 each, additional
samāsa/kāraka sentence patterns, segmentation with explicit ambiguity, and
independently licensed, validated connected-literature corpora. The 20/46-rule
core is not a full Aṣṭādhyāyī; catalogue entries for the Mahābhāṣya, Kāśikāvṛtti,
Dhātupāṭha, Gaṇapāṭha, Vākyapadīya and related works are not full texts or
executable semantics.

Acceptance criteria for broader coverage: each rule family cites its source,
has positive and negative derivation tests, reports ambiguity rather than
inventing certainty, and has a published coverage denominator. “Complete
Pāṇini” requires the whole ordered rule system and regression corpus—not merely
3,983 searchable strings.

---

## Cross-cutting dependencies

```
Phase 0 ─► Phase 1 ─► Phase 2 ─► Phase 3 ─┬─► Phase 4 ─► Phase 10
                                     ├─► Phase 5 ─► Phase 6
                                     ├─► Phase 7
                                     ├─► Phase 8 ─► Phase 9
                                     └─► Phase 9
```

Phase 9 depends on a stable language and bytecode format (Phases 1–3). Phase 8
can proceed in parallel with Phase 9 but must not fork semantics. Phase 10 waits
for the packaging and experiment infrastructure that Phases 3–4 make possible.
Phase 11 builds on the stable Sanskrit lexer and native-call/capability boundary
from Phases 1–3; it does not wait for self-hosting or native code generation.

## Next priorities

1. **Deepen executable grammar coverage**: design cited rule environments,
   transformations, inheritance and ordered interaction; keep textual and
   executable coverage metrics separate and add derivation regressions first.
2. **Harden interactive UI**: thread-safe tree snapshots, complex-script text
   measurement/shaping, native accessibility and real-display tests without
   weakening static HTML export.
3. **Expand native semantic coverage**: finalization, objects/modules and wider
   natives behind VM/native differential fixtures; make embedded runtime state
   thread-safe before advertising concurrent use, then measure native/VM workloads.
4. **Verify real platforms and accelerators**: Android SDK/emulator, iOS
   simulator/device, X11 display and OpenCL hardware CI; keep source-only and
   skipped results distinct from execution.
5. **Complete parser-stage parity**: error recovery, bootstrap `PE2xxx`
   diagnostic/span parity on a fixed negative corpus, and a typed AST
   representation; keep the existing parser oracle tests intact.
6. **Close the semantic shadow gap incrementally**: broaden differential edge
   cases and diagnostics while Python remains authoritative, then port the next
   supported semantic domains only behind measured parity gates. Do not promote
   the shadow kernel to production.
7. **Build independent packaging/module infrastructure**: deterministic user
   modules, distribution packages and reproducible stage-4 compiler fixtures;
   retain bounded server/agent interfaces rather than claiming production
   multi-tenancy or AGI.
