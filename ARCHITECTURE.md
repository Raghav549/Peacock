# PEACOCK Architecture

> **स्थितिसूचकम् (status notice, 2026-12-28):** sections 2–6 and 7 of this
> document still describe the retired Python implementation (the
> `peacock/compiler`, `runtime`, `platforms`, `intelligence`, `frontend`,
> `vyakarana` modules were deleted in CHANGELOG slice 22). The actual current
> architecture is native end to end: PEACOCK sources are compiled by the
> native सङ्कलक (built through the seed→stage bootstrap chain, `bootstrap/
> Makefile`), run directly as machine code or on the mayura VM
> (`bootstrap/vm.c`, `peacock/native/runtime.c`), with the standard library in
> `bootstrap/portable/*.सूत्र` and all first-party tooling in `tools/*.सूत्र`.
> Sections 7 ("Bootstrap and self-hosting"), 10 ("Testing strategy") and the
> dependency ledger in `research/foreign-code-ledger.txt` are accurate. A full
> rewrite of the stale sections is in progress.

The [bootstrap compiler](bootstrap/compiler.सूत्र) lowers computation grants to native calls. The [C stack ABI](bootstrap/bootstrap.h) inherits scope on entry and the [VM](bootstrap/vm.c) stores the same state per guest frame. The [standalone compiler](docs/sankalak.md) has its own runtime.

The [experimental direct compiler](docs/direct.md) rebuilds its PKB image in PEACOCK and emits standalone x86-64 programs for Windows and Linux. The standalone profile covers recursive calls, integer arithmetic, short-circuit conditions, bounded integer lists and text output. The compiler itself runs on the C-backed VM.

## Native compilation path

The [PEACOCK compiler](bootstrap/README.md) consumes UTF-8, checks declarations and types, and lowers expressions to typed stack instructions. It removes redundant arithmetic operations before emitting C. The C toolchain links runtime.c, while the reference compiler targets verified bytecode. These paths share source examples and have different trust boundaries.

The language specification version remains 0.4, while the package version is 0.17.0. The detailed reference-pipeline descriptions below originate in the v0.4 implementation. They should be read alongside the [current status](STATUS.md) and the distinct native profiles:

- Reference: Python frontend and VM, `.बीज` artifacts and the expanded mathematics catalog; the same 1,153 expanded commands are also resolved natively by [सङ्कलक](docs/sankalak.md).
- Portable native VM: `bootstrap/compiler.सूत्र` plus a C-backed VM, PKB images and documented subset semantics.
- Direct compiler: PEACOCK PKB emission and limited standalone x86-64 Windows/Linux output.
- Standalone सङ्कलक: native Linux x86-64 seed → self-compiled PEACOCK compiler/runtime → static executable, with a byte-identical fixed point and a separate portable standard library. Its larger language subset does not yet cover every reference feature.

The runtime and artifact boundaries are not interchangeable. Components marked **planned** below describe the reference architecture unless a newer milestone explicitly supersedes them.

## 1. Goals and non-goals

PEACOCK is being built as an AI-native language and computing ecosystem:

* a statically typed language with first-class tensors, differentiable
  computation, model declarations, bounded agents, Sanskrit grammar tools,
  advanced colour, 2D/3D graphics, UI documents, motion and physics;
* an original compiler pipeline and bytecode runtime with capability-based
  security and enforced resource budgets;
* an ecosystem that can eventually host its own compiler and tools.

Non-goals for v0.4: being a general-purpose replacement for Python, claiming a
complete cross-platform native UI, matching GPU performance, interpreting
every Pāṇinian rule, or claiming AGI. The reference implementation remains
small enough to audit and test.

## 2. System map

```
 .सूत्र source
     │  lexer (compiler/lexer.py)
     ▼
 tokens ──► parser (compiler/parser.py) ──► AST (compiler/ast_nodes.py)
                                              │  semantic analyser
                                              ▼  (compiler/semantic.py + types.py + builtins.py)
                                         typed AST / slots / capabilities
                                              │  IR builder (compiler/ir.py)
                                              ▼
                                         PIR (typed, SSA-like temporaries + named slots)
                                              │  verifier + optimiser (compiler/optimizer.py)
                                              ▼
                                         verified PIR
                                              │  bytecode compiler (compiler/bytecode.py)
                                              ▼
                                         .बीज image (JSON + SHA-256)
                                              │  VM loader + verifier (runtime/vm.py)
                                              ▼
                                         stack VM execution
                        ┌─────────────────────┼──────────────────────┐
                        ▼                     ▼                      ▼
                  host policy           native library         platform hosts
                  (capabilities,        (runtime/native.py)    (platforms/)
                   budgets, sandbox)
```

The intelligence engine (`peacock/intelligence/`) and frontend engine
(`peacock/frontend/`) are libraries used by natives and directly by tests and
embedders. They do not depend on the compiler.

## 3. Compiler pipeline

### 3.1 Lexing

`compiler/lexer.py` is a hand-written scanner over Unicode text with explicit
line/column tracking. It never uses regular expressions. Tokens carry `kind`,
`text`, decoded `value` and a `Span`. Comments are skipped; block comments nest.
Numbers are validated for radix, underscores and 64-bit range. Errors recover and
continue so one run can report several lexical problems.

The source vocabulary lives in the native tree, in one place per profile: the
token and syntax tables of `सङ्कलक/पदविभाग.सूत्र` and `सङ्कलक/विन्यास.सूत्र` for
the native compiler, `bootstrap/compiler.सूत्र` for the C seed compiler, the
builtin registries in `सङ्कलक/अर्थ.सूत्र` and `bootstrap/compiler.सूत्र`, the
canonical formatter in `bootstrap/formatter.inc`, and the editor grammar in
`editors/vscode/syntaxes/peacock.tmLanguage.json`. (The Python module that once
held this inventory, `peacock/sanskrit.py`, was retired with the language
migration and is no longer in the tree.) The lexer applies
Unicode NFC to identifiers, accepts combining marks and Unicode decimal digits,
and canonicalises Sanskrit reserved words to stable internal IDs before parsing.
It rejects withdrawn English reserved spellings with PE1007 rather than building
a second source dialect. Source-facing type, capability, native, disassembly, and
diagnostic displays use the same lexicon in reverse. Serialized artifact keys,
opcodes, and host-policy IDs remain stable implementation representations.

### 3.2 Parsing

`compiler/parser.py` is recursive descent with one-token lookahead. It produces
dataclass AST nodes from `ast_nodes.py`. The grammar is in
[SPECIFICATION.md](SPECIFICATION.md) §3. Error recovery synchronises at statement
and item boundaries; chained comparisons, positional-after-named arguments and
invalid assignment targets have targeted diagnostics.

### 3.3 Semantic analysis

`compiler/semantic.py` performs, in order:

1. declaration collection (functions, structs, models, trainings) with
   collision checks against built-ins;
2. type resolution (primitive, list, tensor, struct, opaque);
3. function-body checking with lexical scopes;
4. model and training validation;
5. entry-point checks (`मुख्य` takes no parameters, returns एकक);
6. capability checking for protected natives and declaration methods.

Each local receives a **slot**; temporaries are assigned in the IR stage. The
analyser is deliberately conservative: it does not infer full flow-sensitive
types, but it does track definite returns and unreachable statements. Diagnostics
are collected in one `DiagnosticBag`; `ErrorType` suppresses cascades.

An explicitly opt-in `--semantic-shadow` path runs **after** this Python
analysis. `selfhost/type_model.सूत्र` represents types, computes relations and
expression result rules, and maintains a lexical binding stack for AST-derived
probes of local declarations, name resolution, assignments, user-function
signatures/calls, conditions and returns. The adapter serialises selected typed
AST facts into generated `.सूत्र` source, compiles/runs the kernel, and compares
probe outcomes with expectations derived from Python's typed AST and selected
diagnostics; separate regressions check diagnostic equality on representative
invalid inputs. The Python analyser still decides compilation and emits diagnostics;
unsupported fields/methods, native
overloads, model/training analysis and diagnostic generation are not shadowed.
This is experimental validation, not a production switch or self-hosting claim.

### 3.4 Typed IR (PIR)

`compiler/ir.py` lowers the typed AST into a linear instruction list per
function:

```
const dst value            slot_get dst slot        slot_set slot src
binop dst op a b           unop  dst op a            call dst fn args
call_native dst name args  method dst recv name args  struct_new dst Type args
field_get dst base field   field_set base field src  index_get dst base idx
index_set base idx src     make_list dst items       make_range dst start end
len dst value              assert cond msg           throw value
jump label                 branch cond then else     label name
try_begin catch_label end  try_end                   catch dst
finally_begin end_label    finally_end normal_label  finally_resume
model_init dst Name seed   training_method dst Training method args
return value
```

Registers are typed. `IRVerifier` checks slot ranges, jump targets, duplicate
labels, stack-ish structure of try scopes, terminators, and binop operand types.
`optimizer.py` performs constant folding, constant branch folding, unreachable
code elimination, dead-temporary elimination, and simple peephole rewrites. It
preserves try/catch/finally scope markers and their structural labels, including
cleanup/resume records that are unreachable only on the normal path. The verifier
runs before and after optimisation.

### 3.5 Bytecode

`compiler/bytecode.py` maps PIR labels to instruction indices and emits a
stack-machine image. The image is a JSON-serialisable dict (sorted keys for
determinism) with:

```
format, format_version, language_version, compiler_version,
module, uses, source_path, source_sha256,
functions: { name: {arity, slots, caps, return_type, params, code, lines} },
structs, models, trainings
```

`verify_image` re-checks the image independently of the compiler: opcode set,
operand shapes, slot ranges, jump/catch targets, native names and arities,
capability names, struct/model/training references, and `main` arity. The VM
calls it again on load, so a tampered artifact cannot reach dispatch.

### 3.6 Artifacts

`runtime/artifact.py` writes `.बीज`:

```
magic b"PEACOCK\x1a" | <H format_version> | <I language minor> |
<I payload length> | canonical JSON | SHA-256(payload prefix)
```

The loader verifies magic, versions, length bounds, JSON shape and the digest
before verification. Models use a separate `.ज्ञान` format with magic
`PEACOCKM`, a versioned header, a parameter table, a float32 payload, and a
SHA-256 digest (`intelligence/serialization.py`).

## 4. Runtime

### 4.1 Execution model

`runtime/vm.py` is a stack VM. Each function call creates a `Frame` with:

* a fixed slot array (locals/parameters, `None` means uninitialised);
* an operand stack;
* a program counter and source-line table;
* active exception/finalization handlers (`start`, `end`, `target`, stack depth);
* stacked cleanup records and saved error/return/jump completions for nested
  `अन्ते` regions;
* declared capabilities.

Execution of each VM is single-threaded and deterministic; explicit host HTTP
and X11 adapters use implementation threads at the boundary. There is no garbage collector
in the language; values are Python objects owned by the host process. Reference
cycles are the host's responsibility. This is a documented bootstrap limitation,
not the planned memory model.

### 4.2 Values

`runtime/values.py` defines `UNIT`, `StructInstance`, `RangeValue`, and display
formatting. Lists, structs, tensors, canvases, models and datasets have reference
semantics; Int, Float, Bool, String, Unit and Range are value-like.

### 4.3 Checked operations

Integer `+ - * **` are checked against the signed 64-bit range; division and
remainder truncate toward zero and reject zero; float `/` by zero is a fault;
math domain errors become catchable faults. Bounds are checked for lists,
strings and tensors. Assertions raise PE4010.

### 4.4 Errors

`runtime/errors.py` defines `VMFault` (catchable) and stack-trace accumulation.
`compiler/diagnostics.py` defines the shared hierarchy: `CapabilityError`
(PE4001), `ResourceLimitError` (PE4003), `PanicError` (PE4011), `HostError`,
`ArtifactError`. PEACOCK `try/catch` catches `PeacockError` subclasses except
`PanicError` and `ResourceLimitError`, which always terminate. Catchable faults,
normal region exits, returns and loop transfers enter `अन्ते` through a cleanup
stack. `FINALLY_RESUME` restores the saved completion; a cleanup throw/return/
jump supersedes it while outer cleanup records remain active. Fatal panic and
resource-limit exits deliberately bypass this machinery.

### 4.5 Capabilities and sandbox

Three enforcement layers:

1. **Static:** the semantic analyser rejects calls to protected natives unless
   the enclosing function declares the capability.
2. **VM:** before every native/method dispatch the VM checks the function's
   declared capabilities and the host's grants.
3. **Host:** `HostPolicy` grants capabilities, enforces step/depth/output/tensor/
   dataset/epoch/file budgets, resolves filesystem paths inside a sandbox root
   (rejecting `..` traversal, absolute paths outside the root, symlink escapes,
   NUL bytes and oversized files), permits `सञ्चय.निधिरचना` only within that root,
   and forwards `चित्र.प्रदर्शय` frames or `दृश्य.प्रदर्शय` documents to attached
   backends, failing with PE4006 when none is attached. It also owns bounded
   HTTP server handles and the optional host-configured LLM runner.

The source capabilities are `गणना`, `सञ्चय`, `दृश्य` and `सञ्जाल`. `दृश्य`
attaches presentation/event hosts; local queue operations alone do not open a
window. `सञ्जाल` gates native HTTP servers and LLM agent execution but does not
select an endpoint or supply credentials.

This is best-effort process-level isolation, **not** a kernel sandbox. See
[SECURITY.md](SECURITY.md).

## 5. Intelligence engine

* `tensor.py`: flat float/int/bool storage plus shape; broadcasting; elementwise
  ops; matmul (2-D + batched N-D via `_batched_matmul`/`_matmul_2d`); reductions;
  softmax/log-softmax; `causal_mask(seq_q,seq_k)` lower-triangular 1/0;
  `scaled_dot_product_attention(Q,K,V,mask,is_causal)` — QKᵀ/√dₖ + mask(-1e9)
  → softmax → V, with `is_causal` generating/broadcast-multiplying the causal
  mask before masking. Float32 rounded on storage; arithmetic uses binary64.
* `random.py`: xoshiro256** with deterministic seeding for reproducible runs.
* `datasets.py`: XOR and synthetic two-arm spiral, plus host-supplied datasets.
* `layers.py`: Dense, LayerNorm (γ/β, last-dim), `positional_encoding` (sin/cos),
  `MultiHeadAttention(input_dim,d_model,num_heads,is_causal)` (Xavier Q/K/V/O,
  split_heads/combine_heads), `TransformerBlock(d_model,num_heads,d_ff)` (residual
  + LayerNorm ×2 + FFN ReLU), `CrossAttention(input_dim,context_dim,d_model,
  num_heads)` (Q decoder, K/V encoder), `DecoderBlock(d_model,num_heads,d_ff)`
  (causal self-attn → cross-attn → FFN, 3× norm), `Sequential(input_dim,layers)`
  with `_in_dim/_out_dim` helpers, `Model(Sequential, shapes)` +
  `build_model(layers,dtype,seed)` and `architecture()` dict tags
  (`dense/layernorm/attention{is_causal}/transformer/decoder/cross_attention`).
* `training.py`: mini-batch SGD/Adam loops, cross-entropy and MSE, finite-loss
  guards, training reports. Transformer training uses the same CPU autodiff graph.
* `evaluation.py`: accuracy, confusion matrix, per-class report.
* `optim.py`: original SGD (optional momentum) and Adam.
* `serialization.py`: `.ज्ञान` v1 with per-parameter dtype/shape, float payload,
  metadata, SHA-256, and int8 quantisation helpers.
* `agent.py`: inspectable string blackboards, condition/action/effect rules,
  positive-cost Dijkstra planning with cumulative-salience tie-breaking, bounded
  state expansion, execution and before/after traces.
* `llm.py`, `default_agent.py`: a bounded non-streaming provider, JSON-schema
  tool registry, capability checks, aggregate budgets and sanitized offline
  default tools. Endpoint/credentials are host configuration; redirects are not
  followed and no shell/filesystem/network tool is registered by default.
* `gpu.py`: CPU reference and dynamically loaded OpenCL 1.2 operations for
  addition, multiplication, ReLU and rank-2 matmul. Explicit `त्वरक` never falls
  back; automatic selection may use CPU. This is separate from autodiff/training;
  GPU does not yet accelerate attention/matmul gradients.

Gradient correctness is checked against finite differences in tests
(`test_tensor.py`, `test_training.py`, `test_attention.py` — matmul/softmax/MSE/
attention LayerNorm/Transformer) with tolerances around 1e-9 / 1e-3 for the
small analytic cases. This is numerical validation, not a proof.

## 6. Frontend engine

* `colour.py`: sRGB transfer functions, XYZ, CIELAB, Oklab/Oklch, WCAG,
  CIEDE2000, weighted linear/perceptual/polar/subtractive mixing, circular hue
  means, palettes, gradients and Oklch gamut mapping.
* `canvas.py`: premultiplied RGBA software framebuffer; 4×4 supersampled
  rectangles/circles/lines; additive glow; perceptual gradients; procedural
  aurora; explicit dimension/pixel limits.
* `png.py`: original PNG container writer/reader (IHDR/IDAT/IEND, filter 0,
  zlib, CRC validation), tone mapping for HDR values.
* `easing.py`, `spring.py`, `timeline.py`: deterministic motion.
* `layout.py`: row/column flex layout with grow factors, padding, gaps, minimum
  sizes and overflow reporting.
* `physics.py`: fixed-step AABB rigid bodies with gravity, restitution,
  friction and positional correction.
* `ui.py`: retained UI nodes, flow/grid layout, absolute hit testing, bounded
  bubbling event dispatch, text/enabled/focus mutation, contrast/overflow/
  touch-target audits and escaped responsive Sanskrit HTML export.
* `scene3d.py`: cube/UV-sphere meshes, Euler transforms, perspective projection,
  back-face culling, reciprocal-depth buffering and coloured point lights.

The 2-D and 3-D renderers are CPU-only. Interactive UI hosts are implemented in
`platforms/ui.py` (browser events/fragments) and `platforms/window.py` (native
X11 pointer/key/close events and retained-tree drawing). Complex-script shaping,
native accessibility and a general frame scheduler remain gaps. The separate
static website exporter is an application of the toolchain, not a substitute for
those host APIs.

`peacock/vyakarana/` is a sibling native engine, independent of the compiler:
`corpus.py` loads the attributed 3,983-text corpus and inheritance references;
`pratyahara.py` interprets Māheśvara ranges; `sandhi.py` implements four traced
vowel-boundary rules. Complete text coverage and executable rule coverage are
separate architectural metrics.

## 7. Host boundaries and platforms

`peacock/platforms/` defines frame and interactive-host contracts:

* `HeadlessBackend` — keeps the latest frame, optionally writes PNGs.
* `WebBackend` — writes frames, `latest.png`, a manifest and a static HTML
  viewer (no JavaScript/framework).
* `ServerBackend` — a stdlib HTTP host serving the latest frame, manifest,
  viewer and health check.
* `UIWebBackend` — a lazy interactive UI host with same-origin event POSTs and
  fragment refresh, attached by `--ui-serve`.
* `NativeWindowBackend` — a dynamically loaded X11 window/event/drawing host,
  attached by `--window`.
* `httpd.BoundedHTTPServer` — program-owned synchronous numeric-IP listeners,
  bounded UTF-8 requests/responses and host-owned handles, gated by `सञ्जाल`.

Frame presentation uses `HostPolicy(presenter=...)`; retained UI uses
`ui_presenter=...`. The VM calls host policy rather than importing platform
backends. Browser and X11 events therefore implement the same language-level
queue without changing compiler semantics.

`peacock/native/` is a separate AOT branch from verified bytecode: it validates
a strict opcode/native subset, emits direct C control flow and checked runtime
calls, and builds either an executable or a shared library. `peacock_run` uses
output callbacks and recoverable error boundaries instead of terminating its
host. `shells/desktop/` embeds that ABI in a small Linux desktop launcher;
`shells/android/` and `shells/ios/` contain Activity/JNI and SwiftUI/Objective-C
hosts around generated C. Only the Linux build/run was executed in this
environment; mobile source presence is not device validation.

Separately, `website/site.सूत्र` is a verified PEACOCK-authored static-site
exporter, not an extension of the frame `WebBackend`. Its single `.सूत्र`
compilation unit defines reusable component nodes, route/navigation data, twelve
page functions, HTML escaping/rendering and responsive CSS. The CLI compiles and
runs it with `सञ्चय` granted; it reads repository examples and the SVG logo, then
writes browser-readable HTML, CSS and SVG. It emits no JavaScript or UI framework.
Twelve routes are covered by an integration test, but there is no browser-based
visual regression, general client-side UI/event runtime, or app-module system.
See [website/README.md](website/README.md).

## 8. External dependencies

| Dependency | Use | Why it is allowed |
|---|---|---|
| CPython 3.11+ | runs bootstrap compiler/VM | temporary host; language definition does not depend on it |
| `zlib` | DEFLATE in PNG | documented platform compression library; PNG framing/CRC are ours |
| `hashlib` | SHA-256 digests | standard library primitive |
| OS filesystem | `सञ्चय` capability | documented interop boundary behind the sandbox |
| Browser | static preview and explicit interactive UI host | presentation/events; no JS framework or browser language runtime |
| HTTP stdlib / OS sockets | frame, UI and PEACOCK-controlled server hosts | bounded transport boundary, not implicit language authority |
| Host C11 compiler | optional native AOT executables/libraries | explicit build boundary; generated runtime has no Python dependency |
| X11 | optional native window host | dynamically loaded; requires a real display for execution |
| OpenCL 1.2 | optional tensor accelerator | dynamically loaded; explicit hardware requests never silently fall back |
| OpenAI-compatible HTTP(S) provider | optional bounded LLM agent | host-configured endpoint/model/key; invoked only by the program |
| Android SDK/NDK, Xcode | mobile shell builds | required for platform verification; unavailable in the current environment |

No NumPy, PyTorch, TensorFlow, JAX, LLVM, MLIR, Rust, Node, React or Flutter is
used in the core. No code from other language implementations was copied;
research ideas are cited in `research/references.bib`.

## 9. Performance and memory

The reference engine is pure Python. Representative measurements on the
recorded machine are in [STATUS.md](STATUS.md) and
`benchmarks/latest.json` when generated. They characterise this bootstrap only
and are not used to claim superiority over other languages. The reference VM is
a switch dispatch over Python lists with no JIT or tiering. The separate native
AOT path emits C for a verified subset and uses bounded native values; it is not
whole-language native compilation. CPU tensors are flat lists; OpenCL operations
use temporary contiguous device buffers but do not retain a device tensor graph.
The optimiser operates on a straight-line IR, not an SSA graph with dominance
frontiers.

Planned performance work includes typed CPU buffers, a register-based bytecode
or closure IR, wider native/AOT coverage, device-resident operations and
profile-guided intrinsics. Memory: no language GC tuning or arenas; the Python
host manages VM object lifetimes, while the native subset tracks allocations
per run and releases them on normal/fault boundaries. Canvas and tensor sizes are bounded by host policy and
explicit library limits.

## 10. Testing strategy

`tests/` uses only `unittest` and is split by subsystem:

* `compiler/` — lexer, parser, types, semantics, IR/optimiser, pipeline/artifacts,
  VM, diagnostics;
* `ai/` — tensors, autodiff, training, serialisation;
* `frontend/` — colour, canvas/PNG, motion/layout/physics, platform hosts;
* `security/` — capability bypass attempts, sandbox escapes, resource limits,
  artifact tampering;
* `integration/` — the real CLI end-to-end, examples, self-host tokenizer and parser parity,
  fuzzing;
* `benchmarks/` — the benchmark harness itself;
* `unit/` — diagnostics and metadata invariants.

Every positive construct has negative/diagnostic tests where it can fail. The
fuzzers (`peacock/fuzzing.py`) check the lexer, parser, artifact loader and model
loader with deterministic mutated inputs; they are not proof of security.

## 11. Bootstrap and self-hosting

The Python implementation is split into (a) the language definition and
compiler stages, and (b) host services. The self-hosting plan reimplements (a)
in `.सूत्र` while keeping OS access behind natives:

1. tokenizer — **done** (`selfhost/tokenizer.सूत्र`, parity-tested);
2. parser and AST — **partial** (`selfhost/parser.सूत्र`): full 0.4 syntax,
   including model/training declarations, with canonical AST-digest parity on the
   15-file corpus and self-parse; strict first-error reporting, no recovery or
   `PE2xxx` diagnostic parity yet, and no typed AST nodes;
3. semantic analyser and type checker — **shadow prototype**:
   `semantic_mode="shadow"` / `--semantic-shadow` emits PEACOCK VM probes from
   supported typed-AST expressions, declarations, local scopes/names, assignments,
   user-function signatures/calls, conditions and returns. Python remains
   authoritative; the kernel does not generate diagnostics and several semantic
   domains are still unsupported;
4. IR/bytecode emitter;
5. VM in PEACOCK (with a small host ABI for allocation, I/O and time);
6. bootstrap chain: Python compiler builds the PEACOCK compiler, which then
   rebuilds itself; the Python compiler is retired only when the fixed point and
   test suite pass.

See `docs/compiler/bootstrap.md` and ADR-0003.

## 12. Known architectural gaps

* The VM interprets JSON images directly; there is no linker, separate
  compilation, or module cache.
* No user modules, generics, closures, or first-class functions.
* Native AOT is a small verified subset, with no general cleanup/object/module
  support, stable cross-version plugin ABI, garbage collector or mobile run
  evidence. The current C library state is not thread-safe/reentrant.
* OpenCL covers four synchronous tensor operations only; there are no device-
  resident/autodiff tensors, convolution/attention layers or data loader pipeline.
* UI has no complete complex-script shaping/native accessibility stack, text
  input widgets or general frame scheduler; 3D has no GPU path, smooth mesh
  normals or texture pipeline. Actual X11/OpenCL hardware was unavailable here.
* Android/iOS source shells still need SDK/Xcode build, lifecycle, packaging,
  simulator/device and distribution verification.
* The complete sūtra corpus is searchable, but only the documented pratyāhāra
  and four sandhi operations are executable; there is no full Pāṇinian deriver.
* Capability isolation is process-level and best effort; it is not a hardened
  multi-tenant sandbox.
* The Python bootstrap adds latency and memory overhead that the native path is
  intended to remove.
