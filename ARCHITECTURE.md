# PEACOCK Architecture

**Version 0.17.0** · language 0.4 · 2026-12-28

This document describes the architecture of the **native toolchain**, which is
the current implementation. The Python reference implementation was retired in
slice 22 (commit `4ec7c4c`) and is no longer in the tree. Everything described
here — compiler, runtime, standard library, tooling — is PEACOCK source
(`.सूत्र`) compiled and run without Python, without a host language runtime, and
without LLVM/GCC/Clang at run time. A C substrate remains as a *documented
platform boundary* (see §8): it is the execution substrate and host ABI, not
a language dependency of the toolchain.

The [bootstrap compiler](bootstrap/README.md) lowers computation grants to
native calls. The [C stack ABI](bootstrap/bootstrap.h) inherits scope on entry
and the [VM](bootstrap/vm.c) stores the same state per guest frame. The
[standalone compiler](docs/sankalak.md) has its own runtime.

The [experimental direct compiler](docs/direct.md) rebuilds its PKB image in
PEACOCK and emits standalone x86-64 programs for Windows and Linux. The
standalone profile covers recursive calls, integer arithmetic, short-circuit
conditions, bounded integer lists and text output. The compiler itself runs on
the C-backed VM.

## Native compilation path

The [PEACOCK compiler](bootstrap/README.md) consumes UTF-8, checks declarations
and types, and lowers expressions to typed stack instructions. The compiler
runs as a native static executable; it emits native machine code and
executables directly. It does not depend on Python, C, LLVM or any external
assembler at run time.

The language specification version remains 0.4, while the package version is
0.17.0. The detailed pipeline descriptions below describe the current native
implementation; read alongside the [current status](STATUS.md) and the
profile boundaries in [`docs/sankalak.md`](docs/sankalak.md).

## 1. Goals and non-goals

PEACOCK is being built as a Sanskrit-native, self-hosting computing ecosystem:

* a statically typed language with first-class tensors, differentiable
  computation, model declarations, bounded agents, Sanskrit grammar tools,
  advanced colour, 2D/3D graphics, UI documents, motion and physics, all
  written in Devanagari-first Sanskrit source;
* a native compiler pipeline and execution path with capability-based
  security and enforced resource budgets;
* full self-hosting: the compiler, runtime, standard library and every
  first-party tool are compiled by PEACOCK from PEACOCK source, verified to a
  byte-identical fixed point;
* an original Sanskrit mathematics architecture grounded in primary
  sources (Śulbasūtras, Āryabhaṭīya, Līlāvatī, Gaṇitasārasaṅgraha, and the
  rest of the recorded corpus), with attested methods, modern generalisations
  and PEACOCK-original research kept strictly separate.

Non-goals for the current release: being a general-purpose replacement for
Python; claiming a complete cross-platform native UI; matching GPU
performance; interpreting every Pāṇinian rule in one deriver; claiming AGI.
The implementation remains auditable and fully tested.

## 2. System map

```
 .सूत्र source (Devanagari-first, Unicode-aware)
     │  lexer (सङ्कलक/पदविभाग.सूत्र)
     ▼
 tokens ──► parser (सङ्कलक/विन्यास.सूत्र) ──► AST
                                              │  semantic analyser + types
                                              ▼  (सङ्कलक/अर्थ.सूत्र)
                                         typed AST / slots / capabilities
                                              │  expansion (सङ्कलक/विस्तार.सूत्र)
                                              ▼
                                          machine-code lowering
                                              │  (सङ्कलक/सङ्केतक.सूत्र + उत्पादक.सूत्र)
                                              ▼
                                          x86-64 / AArch64 instruction stream
                                              │
                                              ▼
                                          executable emission (niṣpadyаm)
                                            ELF64 | PE | Mach-O (static)
                                              │
                                              ▼
                                          direct native execution
                        ┌─────────────────────┼──────────────────────┐
                        ▼                     ▼                      ▼
                  மयूर VM            portable standard library    host ABI
                  (bootstrap/vm.c)    (bootstrap/portable/*.सूत्र) (§8)
```

The **standard library** (`bootstrap/portable/`) is a set of PEACOCK modules —
arithmetic, calculus, tensors, attention/training, graphics, cryptography,
logic, grammar, classical mathematics — compiled into each program. The
**tooling** (`tools/`) is PEACOCK programs built by the same compiler: the CLI
(`tools/peacock.सूत्र`), the assistant (`सहायक.सूत्र`), the package
generator, the registry generators and verifiers, the cross-compiler, the
playground builder, the independence audit and the foreign-code guard.

## 3. Compiler pipeline

The compiler is a single self-compiling set of PEACOCK modules under
`सङ्कलक/`. Each stage is a `.सूत्र` module; no stage is a Python or C
program.

### 3.1 Lexing

`सङ्कलक/पदविभाग.सूत्र` is a hand-written scanner over UTF-8 text with
explicit line/column tracking. It never uses regular expressions. Tokens carry
kind, text, decoded value and a span. Comments are skipped; block comments
nest. Numbers are validated for radix, underscores and 64-bit range, including
Devanagari numerals. Errors are reported with code (`PE1xxx` family) and
position.

The source vocabulary lives in the native tree, in one place per profile: the
token and syntax tables of `पदविभाग.सूत्र` and `विन्यास.सूत्र`, the builtin
registries in `अर्थ.सूत्र`, the canonical formatter in `bootstrap/formatter.inc`,
and the editor grammar in `editors/vscode/syntaxes/peacock.tmLanguage.json`.
The lexer applies Unicode NFC to identifiers, accepts combining marks and
Unicode decimal digits, and follows the repository's normalisation rules.

### 3.2 Parsing

`सङ्कलक/विन्यास.सूत्र` is recursive descent with one-token lookahead. It
produces the AST. The grammar is in the source table of the module; the same
grammar drives the editor grammar and the diagnostics.

### 3.3 Semantic analysis and types

`सङ्कलक/अर्थ.सूत्र` performs, in order:

* name resolution and scope handling (local scopes, modules, capability
  declarations);
* type checking and type inference over the typed AST, including list,
  record, tensor and function types;
* capability checking (`सञ्चय` grants) against the host policy;
* declaration of the fixed type set: `एकक`, `पूर्णाङ्क`, `दशमलव`,
  `सत्यता`, `अक्षरमाला`, lists, records, tensors.

Semantic errors carry the `PE2xxx`/`PE3xxx` diagnostic families and precise
spans.

### 3.4 IR and expansion

`सङ्कलक/विस्तार.सूत्र` expands `प्रतिमान` (model) and `अभ्यास`
(training) declarations into ordinary calls that the runtime modules
(`attention.सूत्र`, `train.सूत्र`, `depth.सूत्र`) handle. `सङ्केतक.सूत्र`
builds the typed instruction representation (x86-64 and AArch64 register and
condition encodings), and `उत्पादक.सूत्र` lowers the typed tree to real
machine code — a genuine register-level code generator, not an interpreter
back-end and not an LLVM path.

### 3.5 Machine-code and executable emission

`उत्पादक.सूत्र` emits native machine code for the target architecture:

* x86-64: call convention, stack management, relocation of labels and data,
  import binding for host operations;
* AArch64: the matching register convention and call lowering.

`niṣpadyаm.सूत्र` emits complete static executables in the three host formats:

* **ELF64** for Linux (x86-64 and AArch64);
* **PE** for Windows (x86-64 and ARM64);
* **Mach-O** for macOS (x86-64 and ARM64).

The emitted images are static and carry no external runtime dependency: the
compiler itself is the only tool needed to produce a runnable program.

### 3.6 The C-backed VM path

The C-backed VM (`bootstrap/vm.c`, with the shared host ABI in
`bootstrap/bootstrap.h` and the runtime substrate in `peacock/native/runtime.c`)
is the historical execution substrate. It remains supported and is used for
profiles that need the documented subset semantics and the `.बीज`
protected-source driver. It is a **platform boundary**, not a language
dependency: the compiler emits native machine code without it, and the
self-hosting chain (§11) produces a compiler that does not require it.

## 4. Runtime

`bootstrap/vm.c` is the mayura VM: a stack machine with per-call frames. Each
function call creates a `Frame` with its own slot storage and call state; the
host ABI inherits scope on entry. Guest values are represented natively
(integers, decimals, strings, lists, records, tensors) with checked
operations; faults carry catchable error values and stack traces.

The **portable standard library** (`bootstrap/portable/*.सूत्र`) is compiled
into every program and provides, at the language level:

* arithmetic: `अङ्कशास्त्रम्` (integers, big integers), `भिन्नाङ्क` (exact
  rationals), `महासङ्ख्या`, `दशमलवरूपम्` (binary64);
* calculus and series: `कलनम्`;
* linear algebra and tensors: `त्रिअयाम`;
* machine learning: `attention`, `train`, `depth` (tensors, autodiff,
  backpropagation, optimisers, transformers);
* graphics: `दृश्य` (2D), `त्रिअयाम` 3D, `चित्र`, `रङ्ग`, `रूपान्तरकः`;
* cryptography: `गूढलेख`, `रक्षासङ्केत`;
* logic: `न्यायः`;
* grammar: `व्याकरण` (Pāṇinian: pratyāhāra, sandhi, corpus lookups);
* classical mathematics: `प्राचीनगणितम्`, `खगोलः`, `ज्योतिः`,
  `छन्दस्` (prosody/combinatorics), `पाण्डुलिपिः`;
* concurrency and networking: `समकालः`, `तन्त्रजाल`;
* files and text: `पाठ`, `कोषः`, `सङ्केतसूची`.

Every operation has a real implementation with typed parameters and precise
semantics; there are no placeholder definitions in the shipped library.

## 5. Intelligence engine

The intelligence engine is native PEACOCK: the assistant (`सहायक.सूत्र`)
provides line suggestions, semicolon repair and neural completion, and an
MCP (JSON-RPC 2.0) server — fully native, replacing the former C stack
(`assistant/assist.c`, `mcp.c`). The model weights and the suggestion table are
read from the embedded `कोश` produced by the native assistant tooling
(`tools/assistant-train.सूत्र`, `tools/assistant-pack.सूत्र`), and the
generator (`generate_command_catalog.सूत्र`) produces the machine-readable
catalog from the actual source.

Training, attention, tensors and serialisation are the library modules listed
in §4 (`attention.सूत्र`, `train.सूत्र`, `depth.सूत्र`, with bytecode
serialisation via `बीजकोश`). No PyTorch, TensorFlow or external ML framework
is used.

## 6. Frontend and graphics engine

Graphics and the desktop/web frontend are native PEACOCK programs using the
library modules in §4:

* `दृश्य.सूत्र` — 2D canvas, shapes, gradients, text, motion, layout and
  physics in PEACOCK; headless rendering (PNG output) and windowed hosts;
* `त्रिअयाम` — 3D meshes, transforms, projection and rendering;
* `website/site.सूत्र` — a verified PEACOCK-authored static-site exporter: one
  `.सूत्र` compilation unit defining reusable component nodes, route/navigation
  data, twelve page functions, HTML escaping/rendering and responsive CSS.
  The CLI compiles and runs it with a `सञ्चय` grant; it emits no JavaScript
  and no UI framework. Twelve routes are covered by an integration test;
  there is no browser-based visual regression or general client-side event
  runtime. See [website/README.md](website/README.md).

The renderers are CPU-only. Interactive UI hosts are bounded platform
interfaces (§8): browser-based previews use the exporter's static output and
the OS window interfaces use the platform ABI. Complex-script shaping, native
accessibility and a general frame scheduler remain gaps.

## 7. Sanskrit grammar engine

`vyakaran.सूत्र` is the Pāṇinian engine, independent of the compiler:

* the Māheśvara (Śiva) sūtras as the pratyāhāra engine — the fourteen
  received sūtra strings are primary-source verified (Kāśikāvṛtti, GRETIL)
  and pinned by `tests/native/शिवसूत्र.सूत्र`;
* `sandhi` operations on vowel boundaries;
* the 3,983-sūtra corpus under `peacock/vyakarana/data/` with its own
  provenance record (`PROVENANCE.md`);
* kosha lookups (`सूत्रकोश`, `सन्धिकोश`, `वर्णकोश`).

Complete rule coverage and executable rule coverage are separate metrics: the
engine implements the verified subset, and the corpus is searchable. The
attested/engineered separation is recorded in
[research/primary-texts.md](research/primary-texts.md).

## 8. Host boundaries and dependencies

PEACOCK is native end to end; the only platform boundaries are the ones the
host itself forces. Every external interface is documented, bounded and
declared.

| Boundary | Where | Scope |
|---|---|---|
| C execution substrate | `bootstrap/vm.c`, `peacock/native/runtime.c`, `bootstrap/bootstrap.h` | the historical VM and the shared value/host ABI. A platform substrate, not a language dependency of the compiler; the compiler emits native code without it. |
| Host C11 compiler | bootstrap chain only | builds the *seed* compiler and the C substrate from checked-in C. Not required to run compiled PEACOCK programs; the self-hosted compiler replaces it for subsequent generations. |
| OS filesystem / process / sockets | `सञ्चय` capability system | mediated by explicit capability grants (`सञ्चय`), never implicit. |
| OS executable formats | `niṣpadyаm.सूत्र` | ELF64/PE/Mach-O emission is native PEACOCK code. |
| Browser | static previews, web previews | presentation only; no browser language runtime is required. |
| Python | `tools/evidence/*.py` only | deliberately retained *independent evidence oracles* for the wipe/constant-time scans (they compute the reference outputs with third-party libraries so the native scan cannot pass on a program that did not do the work). Not part of the build, the runtime or the test runner. |

No NumPy, PyTorch, TensorFlow, JAX, LLVM, MLIR, Rust, Node, React or Flutter is
used anywhere in the core. The foreign-code ledger
([research/foreign-code-ledger.txt](research/foreign-code-ledger.txt)) and the
automated [independence audit](research/independence-audit.md) record the
exact inventory and the boundaries above. The native independence gate
(`tools/check-native-independence.सूत्र`, `tools/foreign_guard.सूत्र`) fails
the build if foreign code appears where it must not.

## 9. Performance and memory

Representative measurements are in [STATUS.md](STATUS.md) and
`benchmarks/latest.json` when generated. They characterise this bootstrap and
are not used to claim superiority.

* The compiler is a single native static executable; compilation of the full
  test suite completes in seconds, with no interpreter overhead.
* Executed programs are native machine code (direct path) or run on the
  stack VM (substrate path).
* Memory is managed by the runtime substrate with checked operations;
  language-level values use native representations (integers, decimals,
  strings, lists, records, tensors) with bounded tensor and canvas sizes.
* The optimiser operates on the typed AST before lowering; there is no
  SSA-with-dominance-frontier pass — that remains a planned optimisation.
* Planned performance work: a register-based IR with real register
  allocation, profile-guided intrinsics, wider native coverage of the
  language profile, and device-resident operations.

## 10. Testing strategy

Testing is native: `tests/native/run.सूत्र` is a PEACOCK program that compiles
and runs every native test module and asserts the expected transcripts. The
suite is invoked by `./bin/peacock test` and by CI. Modules include:

* `trait`-level checks: registry/JSON parity, neural training, binary64/
  resume, exact rationals, tensors, key derivation, integer arithmetic
  (2,765 checks), serialisation round-trips, cryptography known-answer
  tests, memory wipe, differential tests, signing tool, artifact handling;
* the POSIX harness, package checks, protected-source driver, native CLI;
* **parity**: `builtins-parity` compiles `tests/native/builtins.सूत्र` with
  the C seed compiler and with the native compiler and compares the two
  transcripts line for line — a cross-profile conformance check, not a
  Python check;
* **conformance**: the five-target cross-compile matrix compiles the test
  harness for every target (windows/macOS targets are compile-only in this
  environment, with no wine or pwsh available);
* **mathematics**: every historical-mathematics implementation carries its
  primary-source contract and vector tests (e.g. `शुल्बवृत्त.सूत्र`,
  `त्रैराशिक.सूत्र`, `बहुराशिक.सूत्र`, `शिवसूत्र.सूत्र`).

Fuzzing is not present as a Python subsystem; the native suite includes
differential and boundary tests for the lexer, parser and artifact paths.
They are not a security proof.

## 11. Bootstrap and self-hosting

The self-hosting chain is deterministic and reproducible. The bootstrap
(`bootstrap/Makefile`, `bootstrap/README.md`):

1. **Seed** — the checked-in `bootstrap/seed.c` is the C emitted by the
   PEACOCK compiler itself; it builds the first-generation compiler with a
   host C compiler. Its SHA-256 is recorded
   (`571d89a810c3f348b9e57c55c8785ff875ee2bf9e9de398afbdde651d68a4c1a` for
   the generated bytes with LF line endings).
2. **stage0** — the seed compiles `bootstrap/compiler.सूत्र` (the
   tokenizer/parser subset) into a native executable.
3. **stage1 (sankalak)** — stage0 compiles the full compiler bundle
   (`STAGE0_MODULES`: पदविभाग, विस्तार, विन्यास, अर्थ, दशमलवरूपम्,
   सङ्केतक, उत्पादक, निष्पाद्यम्, सङ्कलनम्, पुस्तकालयः, बीज) into
   `sankalak`, the standalone native compiler.
4. **Regeneration** — `sankalak` recompiles the compiler and the runtime;
   the output is byte-identical to the previous generation (fixed point at
   0.17.0: 5,025,684 bytes, SHA-256 `9092865b…`).

The fixed-point comparison (`make verify`) compares the emitted C of two
consecutive generations; the suite (`run.सूत्र`) then runs the full native
test battery against the fresh compiler. Every first-party tool
(`tools/*.सूत्र`, including the CLI and the assistant) is built by the same
native compiler. The historical seed is isolated, documented and never
required for normal operation after the chain completes.

## 12. Known architectural gaps

* **Profile subset.** The native compiler does not yet cover every feature of
  the reference language profile; the exact boundary is in
  [`docs/sankalak.md`](docs/sankalak.md).
* **VM substrate.** The C-backed VM is the documented execution substrate;
  language-level garbage collection beyond the substrate's checked allocation
  is not implemented.
* **Graphics.** CPU-only rendering; no GPU path, no general client-side UI
  event runtime; browser visual regression tests are absent.
* **Grammatics.** The Pāṇinian engine covers the verified subset (pratyāhāra,
  sandhi, corpus search); a full Pāṇinian deriver covering all sūtras is not
  implemented.
* **Cryptography.** Experimental, known-answer-tested, not independently
  audited; no constant-time guarantee (see [SECURITY.md](SECURITY.md)).
* **Mobile.** Android/iOS shells remain source-only; no device validation.
* **macOS targets.** Compile-only in this environment; the CI run recorded
  macos-arm64 and macos-x86_64 as pending re-verification (see STATUS.md).
* **Evidence tooling.** The two Python files under `tools/evidence/` are
  deliberately retained independent oracles; they are outside the toolchain.
