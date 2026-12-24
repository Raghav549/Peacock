# PEACOCK Status

## Current release and implementation profiles

The published [0.15.0-preview.1](https://github.com/Raghav549/Peacock/releases/tag/v0.15.0-preview.1) and current source are separate evidence targets. The [0.15.0 preview 2](docs/preview.md) release adds repaired bootstrap operations, all 24 native-example checks, the completed `linux-aarch64` target (all 24 examples verified under Qiling with output identical to x86-64) and release verification; no unreleased archive is implied by these source changes.

| Profile | Current boundary |
| --- | --- |
| Python reference | Full reference-language implementation, expanded mathematical symbols and commands, richer graphics, static-site export and test/build tooling. |
| C-backed native preview | PEACOCK guest compiler and VM control loop with C value operations and host I/O; packaged execution on Linux x64, Windows x64 and macOS ARM64; headless graphics. |
| Direct PKB compiler | Reproducible experimental PKB compiler and bounded standalone integer/list/text executables for Windows and Linux x64; compiler runs on the C-backed VM. |
| सङ्कलक | Self-reproducing static Linux compiler (x86-64 default, AArch64 via `--target linux-aarch64`) and portable runtime in PEACOCK. Not yet a full cross-platform or reference-language replacement. |

See [dependency boundaries](DEPENDENCIES.md), [security profiles](SECURITY.md) and the [independence audit](research/independence-audit.md). The older milestones below are historical evidence rather than current release guarantees.

## 0.15.0 preview: Sanskrit mathematics and command expansion

[Mathematics](docs/mathematics.md) · [Symbols](research/symbols.md) · [Commands](research/commands.md) · [Audit](research/independence-audit.md) · [Primary texts](research/primary-texts.md)

The Python reference toolchain now has an executable **2,185-symbol** Sanskrit mathematical registry (`peacock/math/symbols.py`, unique ids/glyphs/names/definitions, all with executable bindings; 528 `attested`, 43 `modern-generalization`, 10 `conventional`, 1,604 `peacock-original`) and an expanded native catalog of **1,327 commands** (`peacock/math/catalog.py`): the original 174 entries are preserved and 1,153 distinct commands were added under `अङ्क` and `तर्क` (300 primes, 149 factorials, 199 unit fractions, 249 radicals, 256 ternary truth functions), all with Sanskrit names, docs, examples and independent verification. New source ledger [research/primary-texts.md](research/primary-texts.md) records what was verified on 2026-12-23 and separates attested sources from modern generalizations and PEACOCK-original definitions; 23 bibliography entries were added (237 keys). [research/independence-audit.md](research/independence-audit.md) records the current repository inventory and boundaries via `tools/independence_audit.py`.

**Honest boundary:** the symbol registry remains a Python-reference component. The standalone Linux x86-64 सङ्कलक compiler resolves the 1,153 expanded commands natively and its portable library covers the original 174 catalogued natives; the symbol registry is not embedded; the optional `torch` import in `assistant/neural.py` remains the only third-party Python import found by the audit.

## Unreleased: सङ्कलक native compiler

[Guide, coverage and gaps](docs/sankalak.md)

A compiler and runtime written in PEACOCK emit static Linux x86-64 executables. Stage 2 and stage 3 are byte-identical (2,681,448 bytes). All 24 top-level examples type-check; the 10 compiled smoke examples execute cleanly. It builds from a native seed without C or Python. All 174 original catalogued native functions now have PEACOCK library implementations in compiled programs (including auto-loaded `आयामीकरण`, general `तन्त्रजाल` training/eval/`conv2d`/`.ज्ञान` v1 model save & load with pure-PEACOCK SHA-256, bi-directionally verified against Python), and compiled binaries now support an opt-in run-time capability sandbox (`--sandbox`/`नियन्त्रित`, `--grant`/`अनुज्ञा`, `--root`/`मूलपथ` with `PE4001`/`PE4002`/`PE5002` enforcement). The 1,153 expanded `अङ्क`/`तर्क` commands are now native: `अर्थ` range-checks the Devanagari index in the name, `उत्पादक` pushes it as a compile-time constant, and PEACOCK runtime functions in `आधारगणितम्.सूत्र` compute the value; `उपयोग अङ्क`/`उपयोग तर्क` are accepted as built-in namespaces. `tests/integration/test_native_catalog.py` compiles one program calling all 1,153 commands and compares every value with the Python reference, plus per-family range/name/arity/type diagnostics and byte-identical output for `examples/math/अङ्कपरिवार.सूत्र`. `अङ्क.क्रमगुणन_क` returns exact decimal text (the native integer is 64-bit) while printing identically. Other platforms (Windows/macOS x86-64/ARM64) remain unported.

## 0.14.0 experimental runtime

[Standalone profile](docs/direct.md) · [Training results](docs/gallery.md) · [Grammar evidence](research/sound-ranges.md#voice-and-case-candidates-in-the-native-vm)

Windows and Linux x86-64 programs can call functions recursively, update shared integer lists and train a small perceptron. Each target has 17 execution cases. The compiler still needs its C-built VM. The standalone allocator has a fixed capacity and no collector.

## 0.13.0 experimental compiler

[Rebuild and executable checks](docs/direct.md) · [Sound ranges](research/sound-ranges.md) · [Remaining engineering](ROADMAP.md#independence-audit)

The PKB compiler reproduces its image through two direct emissions. The C-built host remains necessary. Only the limited x86-64 profile runs standalone. The previous preview below records the VM example coverage.

## 0.12.0 native preview

[Commands and feature limits](bootstrap/README.md#running-the-24-examples) · [Release](https://github.com/Raghav549/Peacock/releases/tag/v0.12.0-preview.1)

The native package exercises all 23 top-level examples from unchanged source and bytecode. This includes the 11 examples from 0.11 and the following additions.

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

![PEACOCK software rasterizer output](docs/assets/screenshots/native-spectral-012.png)

## 0.11.0 native preview

The [native commands](bootstrap/README.md) open .सूत्र files directly. The PEACOCK compiler discovers transitive imports. The native tools include a self-hosted formatter, compilation checks and a PKB disassembler. The VS Code and Cursor extension exposes formatting, checking, inspection and execution.

Eleven of the 23 top-level examples run in the native VM. The nine from 0.10 are joined by **spiral** (use `--steps 1000000000` for 250 training epochs) and **transformer_demo** (initialization of 976 real trainable parameters). Sequence initialization supports attention projections, normalization, transformer blocks and dense layers. The sequence DSL has no full forward pass or training yet. The PEACOCK spiral generator uses a seeded random stream distinct from the reference implementation.

The remaining twelve examples are aurora, autonomous_agent, colour_lab, colour_spectral, http_server, present, scene3d, spectral_scene, tensors, ui_builder, ui_events and vyakarana. The VM still has a C host. The full compiler and remaining modules require Python. Rebuilding the original neural assistant from scratch still uses PyTorch. The shipped tools use the included model weights.

## 0.10.0 native preview

[Download the preview](https://github.com/Raghav549/Peacock/releases/tag/v0.10.0-preview.1) for Windows x64, Linux x64 or macOS ARM64. The unsigned archives include source and PKB for nine of the 23 top-level examples. Run trusted code only.

| Tested examples | Native coverage |
| --- | --- |
| hello, native, tour, viparyaya | Core language, functions, collections and Unicode |
| motion, agents | Spring integration, two easing curves and single-fact planning |
| gpu | CPU matrix arithmetic. Hardware acceleration is unavailable. |
| xor, layernorm_demo | Two-input, two-class dense networks with Adam and cross-entropy. Both examples use dense layers. The latter prints a Python LayerNorm reference without executing LayerNorm. |

The remaining 14 examples still require the reference path. They cover colour and graphics (aurora, colour_lab, colour_spectral, present, scene3d, spectral_scene, ui_builder, ui_events), networking (autonomous_agent, http_server), models (spiral, tensors, transformer_demo) and grammar (vyakarana).

[PEACOCK control flow](bootstrap/control.सूत्र) now manages calls, returns, jumps, loops and exception transfers. The VM dispatch loop, bytecode loader, values, math primitives and host services still use C. Python remains necessary for the full reference toolchain. [Local neural adaptation](assistant/README.md) uses the frozen base model without importing PyTorch.

## 0.9.0 native preview

The standalone MCP server compiles submitted source without executing it. The [local transformer](assistant/README.md) uses checked-in quantized weights. Attention and depth rasterization run as PEACOCK modules. The hosted runtime is still C. Complete reference .बीज compatibility, the model DSL and interactive graphics remain separate work.

## 0.7.0 development build

The [native VM](bootstrap/README.md) executes the self-compiler and all ten kernels. It accepts source or PKB bytecode, with a file launcher for transitive imports. The portable network and canvas examples are tested against the reference runtime. The full .बीज verifier, model DSL, tensor engine, 3D graphics and interactive display remain on the Python path.

See [0.7.0 results and reproducible setup](docs/release-notes/v0.7.0.md).

## 0.6.0 checkpoint

The Zig-enabled Windows run passed 829 of 837 tests with eight environment skips and no failures. See [regression results](docs/release-notes/v0.6.0.md) and [output captures](docs/gallery.md). On Windows the seed and two subsequent generations emitted identical C. The native compiler builds itself and all ten standalone kernels. The complete VM, models and graphics still use Python.

## Historical measurements from the 0.5 series

Last verified: **2026-12-15** for **v0.5.0** (the v0.5.0 plans — strict-source,
artifact security, colour, native conv2d/solve, differential benchmark,
pipeline chaining, playground route — re-verified in §1; earlier baseline
2026-11-03 for v0.4.0);
not a released/tagged upstream version). Re-run the commands before relying on
any number. Canonical source extension: `.सूत्र`. The compiler is **not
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
python -m unittest discover -s tests -q
# Ran 814 tests in 253.9 s on 2026-12-20 (788 at v0.5.0 + 26 in the
# graphics/colour increment: 16 spectral + 8 renderer + 2 integration; earlier
# 668 at v0.4.0 + 120 across the v0.5.0 plans:
# 23 strict-source + 46 artifact security + 27 colour + 16 conv/linalg
# + 3 differential benchmark + 5 pipeline parity)
# OK (skipped=2)
```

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

The two skips are explicit environment gates: the real OpenCL device parity
test and the real X11 open/draw/close test. CPU fallbacks, source-only mobile
shells and compile-only checks are not counted as hardware/device validation.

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

Focused development runs also passed:

| Area | Observed result |
|---|---|
| `tests/integration/test_finally.py` | 8/8: normal/catch/throw, return, break/continue, nested cleanup, supersession, optimizer parity and disassembly |
| self-host parser differential suite | 2/2: 15-file AST-digest corpus, finalization fixture, tokenizer/parser self-parse |
| self-host IR differential suite | 2/2: 16-file IR-digest corpus (hello/tour/xor/spiral/types/tokenizer etc.), oversized limit documented, 8 builtin IR checks |
| self-host bytecode differential suite | 3/3: 9-file core + 3 linguist bytecode-digest corpus (hello/tour/native/xor/spiral + fixtures), 8 builtin bytecode checks, tokenizer pending |
| self-host optimizer differential suite | 1/1: 16-file IR corpus lenient digest parity (Python vs PEACOCK 5-pass: const-fold/branch-fold/unreachable/peephole/DCE), 6 builtin optimizer checks |
| self-host VM differential suite | 1/1: 17-file lenient VM-digest parity (Python VM vs PEACOCK VM 7-check kernel: checked arithmetic + CALL recursion fact(5)=120 + FINALLY supersession + STRUCT/LIST ops (MAKE_LIST/LEN/INDEX/STRUCT_NEW/FIELD), slot/jump/RET/TRY/FINALLY, call-depth/host-grant budgets + 9 checks + native/pipeline stubs), 10 selfhost kernels, 17 example programs |
| bootstrap fixed-point | 3/3: Python fixed-point (10 selfhost programs → `.बीज` deterministic, 54,940 instr, artifact round-trip SHA-256), PEACOCK pipeline **strict** digest (via VM, **chunked literals** `CHUNK_SIZE=500` + **hash/len parity** `sha256[:16]+len`), `peacock.tools.bootstrap --write` emits `build/bootstrap/*.बीज` (`pipeline.सूत्र` now 4,460 instr/18 fns, 12 checks via wired `lex/parse/type/ir/bytecode/opt/vm` kernels) |
| pipeline stage chaining (`--pipeline`, v0.5.0) | 3/3 programs (hello/xor/tour) × 7 kernel stages verified (tokenizer+parser via `selfhost_parser` bridges, type shadow, IR/bytecode strict, optimizer/VM recorded), chain-verified `.बीज` byte-identical to the Python-compiled reference, stdout byte-identical (xor trains to accuracy 1.0), SHA-256 digests in `build/bootstrap/pipeline-parity.json`; `tests/integration/test_pipeline_parity.py` 5/5 |
| website + playground (v0.5.0) | 13/13 routes HTTP 200 on the local export server incl. `playground.html` (links+embeds the Pyodide runner) and `dist/playground/{index.html,peacock-pkg.zip}`; `test_website.py` 4/4; Vercel `create_deployment` attempted → **Access denied** (no deployment claimed) |
| spectral colour engine (2026-12-20) | `tests/frontend/test_spectral.py` 16/16: Wyman et al. (2013) CMF fit vs CIE 018:2019 reference values (few-% tolerance), red-tail ratio, Planck Wien peak/ratio, black-body colour ordering, McCamy CCT round-trip, equal-energy white (x,y ≈ 1/3), Planckian-D65 approximation, spectrum algebra/validation, HDR preservation, metameric reflectance reconstruction, Kubelka-Munk mixing |
| PBR software renderer upgrade (2026-12-20) | `tests/frontend/test_scene3d.py` 14/14: original 6 tests preserved + 8 new: smooth normals, torus/terrain counts, material validation/assignment, sky gradient + determinism, supersampling, shadow-map darkening, roughness/metallic response, exposure; `tests/integration/test_advanced_natives.py` runs `examples/colour_spectral.सूत्र` (640×240 PNG) and `examples/spectral_scene.सूत्र` through the VM |
| real rendered previews (2026-12-20) | `./bin/peacock run examples/spectral_scene.सूत्र --grant सञ्चय --root .` → `docs/assets/screenshots/spectral_scene.png` (480×300, 3,164 triangles, 2 shadow maps, 2×2 supersampling, ACES); `examples/colour_spectral.सूत्र` → `docs/assets/screenshots/spectral_colour.png` (640×240); both viewed and in README/Wiki/docs |
| native AOT | 8/8: real builds, deterministic C, VM-identical output, recoverable ABI faults and zero live allocations after success/fault runs |
| LLM + compute backends | 18 tests, 1 OpenCL skip: real loopback provider, schema/grant/budget/redirect checks, CPU and non-square matmul |
| HTTP server/finalization/LLM/GPU combined regression | 31 tests, 1 OpenCL skip after the final server hardening |

Fuzzing is deterministic and limited to those inputs; it is not a security
proof. Focused results are included in the complete-suite total, not added to it.

### Packaging and native execution

A `peacock_ai-0.4.0` wheel was built without dependencies, installed into an
empty temporary target and checked for version, all 3,983 sūtra records, four
executable sandhi IDs and `peacock/native/runtime.{c,h}`. The same recipe
produced the v0.5.0 wheel — `dist/peacock_ai-0.5.0-py3-none-any.whl`, sha256
`8854a90b83944a11fa871f80f483377c234e29213b8ada07770f90be63294543` — which
installs into an empty target reporting version `0.5.0`, codename `Fledgling`,
language `0.4`, and all 168 natives including `nn.conv2d` and
`colour.tone_map`. (That wheel is the historical v0.5.0 artifact; the
2026-12-20 increment adds six natives — `colour.wavelength`,
`colour.temperature`, `scene3d.torus`, `scene3d.terrain`,
`scene3d.material`, `scene3d.sky` — for **174 natives** total. No new wheel
was built in that increment.) The **installed**
package then compiled `examples/native.सूत्र` with a host C compiler. The resulting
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
