# PEACOCK implementation & dependency matrix

This page records the historical baseline below. Consult the [current inventory](../research/independence-audit.md), [standalone backend](sankalak.md) and [0.16.0 notes](preview.md) for newer platform and command coverage.

For the historical compiler checkpoint, distinguish native compiler coverage from reference VM parity. [Native build and limits](../bootstrap/README.md) and [current release evidence](release-notes/v0.16.0.md) describe the two checks.

Date: 2026-12-15 · Branch: `arena/c1075bae-peacock` · Baseline: `4e2db0d`

This matrix classifies every subsystem of the repository by what the **code**
does (not what the prose claims), and gives every partial roadmap item a plan
with **measurable acceptance criteria**. Classifications:

| Class | Meaning |
|---|---|
| `completed-verified` | implemented, exercised by tests that run in this repository |
| `partial` | real implementation with a documented gap |
| `experimental` | real code, but not held to production standards (labelled) |
| `weak` | implemented narrowly; wider inputs/inputs not covered |
| `external-dependent` | code exists, but verification needs hardware/SDK/display not present here |
| `unverified` | implementation exists, no automated proof in-repo |
| `missing` | not implemented |
| `misdocumented` | documentation overstates the code (none found at baseline — re-check after every docs edit) |

---

## 1. Compiler & language core

| Item | Class | Evidence |
|---|---|---|
| Lexer, parser, AST, diagnostics, type model, semantic analyser | completed-verified | `tests/compiler/`, 233 compiler tests, fuzzer 1,000+ inputs |
| Capability checking, budgets, sandbox FS | completed-verified | `tests/security/test_capabilities.py`, Phase 3 criteria |
| Optimiser (fold/peephole/DCE), verifier, `.बीज` SHA-256 container | completed-verified | Phase 2 criteria, tamper tests |
| Module system (`उपयोग`, dotted paths, `रूपेण`) | completed-verified | `docs/language/modules.md`, `examples/modules/` |
| Generics, enums, pattern matching, closures, traits, concurrency | missing | SPECIFICATION §12 "Not in 0.4" — correctly documented |
| Parser error-recovery parity (`PE2xxx` on negative corpus) | partial | selfhost parser has no recovery; bootstrap negative-corpus parity pending |
| **Sanskrit-only strict source mode** (reject Latin identifiers outside strings/URLs/FFI, mixed-script and confusable rejection, Devanagari-numeral canonicality) | **delivered** (Plan A) | `--strict-source` on check/run/build/lint: PE1101 (letters, digits and marks outside the Devanagari profile), PE1104 (non-Devanagari digits, radix prefixes, exponent markers in numerals), PE1105 (non-NFC input); PE1102/PE1103 always-on in every mode; Sanskrit messages; strings/comments/URLs/FFI exempt; imports inherit strict; 14 positive + 12 negative fixtures in `tests/compiler/test_strict_source.py`, examples/selfhost corpus gate green |

**Plan A — strict Sanskrit source mode.**
Implement `peacock check --strict-source` (and an equivalent env/pragma) that:
(1) rejects any identifier or keyword containing Latin letters when it is not a
string/URL/FFI escape; (2) rejects mixed-script identifiers (UTS #39
highly-restrictive profile: single script per identifier, Devanagari or the
explicitly whitelisted Latin *string/FFI* contexts) and confusable-script
characters (Cyrillic/Greek lookalikes) anywhere in identifiers; (3) normalises
to NFC and rejects non-NFC input; (4) treats Devanagari numerals as canonical
digits in identifiers. Diagnostics: new `PE11xx` codes with Sanskrit messages.
*Acceptance:* a corpus of ≥12 positive and ≥12 negative fixtures; Latin, mixed
and Cyrillic identifiers rejected under `--strict-source`; all 21 examples and
the Linguist sample corpus still pass without the flag; new unit tests green.

**Status: delivered.** `Lexer(strict=…)` → `lex(…, strict=…)` →
`compile_source(strict_source=…)`, threaded through import resolution so
imported files inherit the profile, surfaced as `--strict-source` on
`check`/`run`/`build`/`lint`. PE1101/PE1104/PE1105 are strict-only;
PE1102 (foreign script) and PE1103 (mixed script) apply in every mode with
Sanskrit messages. The ten mixed-script identifiers in
`selfhost/bytecode.सूत्र` were renamed to pure Devanagari
(`प्रतिमाननाम`, `संघटननाम`, `लक्ष्यस्थान`), and the shadow harnesses form
generated locals through `generated_ident()` so a Latin prefix never joins
a Devanagari name. Acceptance met: 14 positive + 12 negative fixtures,
examples/selfhost corpus gate, import inheritance, and CLI coverage for all
four commands (`tests/compiler/test_strict_source.py`, 27 tests). All 50 valid tracked source files compile in strict mode, including the ten top-level selfhost programs, website, benchmark, Linguist samples and 23 top-level examples plus two module files and four portable AI and graphics sources. Five negative parser fixtures retain their expected errors. Latin text remains legal inside strings and comments. Strict mode is still opt-in for external programs.

## 2. Self-hosting / Python independence (Phase 9)

| Stage | Class | Evidence |
|---|---|---|
| 1 tokenizer | completed-verified | token parity, `selfhost/tokenizer.सूत्र` |
| 2 parser + AST | completed-verified (recovery partial) | 15-file digest parity + self-parse |
| 3 semantic/type | partial | 56 checks; diagnostics/fields/methods Python-authoritative |
| 4 IR/optimizer/bytecode | completed-verified (optimizer lenient) | 16/9-file parity harnesses |
| 5 VM + host ABI | partial | 9+7+7 checks; `--pipeline` mode (Plan B) chains all 7 kernel bridges on hello/xor/tour with `.बीज` stdout parity; `pipeline.सूत्र` tag-chain/hash gate retained for 60K selfhost sources |
| 6 fixed point | partial | native subset reproduces its C output, complete bytecode path still Python |
| Production stack requires Python | external-dependent | `pyproject.toml` Python ≥3.11, zero runtime deps — bootstrap boundary documented |

**Plan B — pipeline stage chaining.**
Make `selfhost/pipeline.सूत्र` execute the real `tokenizer → parser →
type_model → ir → bytecode → optimizer → vm` kernels on a fixed mini-corpus
and emit a `.बीज` that the Python VM executes with output identical to the
Python-compiled artifact. *Acceptance:* ≥3 programs (hello, xor-lite, tour
subset) compiled by the PEACOCK pipeline run under the Python VM with
byte-identical stdout and artifact digest recorded; `bootstrap.py` gains a
`--pipeline` mode; tests/integration gains the parity test. Full
stage-1/stage-2 self-compilation fixed point remains **out of scope for this
milestone** and stays classified `partial` until it exists.

Delivered: `bootstrap.py --pipeline` runs the seven-stage kernel chain on
hello/xor/tour — tokenizer + parser via the new
`peacock/compiler/selfhost_parser.py` bridges (kernel `lex` token-stream
parity; kernel `parse_program` canonical-AST parity against a Python
renderer that mirrors `node()`/`वृक्षनाम`/`अंशनाम` and recovers raw
lexemes from spans), type model via `semantic_mode="shadow"`, and the
existing IR/bytecode/optimizer/VM bridges (bytecode strict; optimizer/VM
record `py_vs_peacock_match` during convergence). The verified image is
serialized to `.बीज`, executed under the Python VM with the `गणना` grant,
and compared with the Python-compiled reference: byte-identical stdout and
byte-identical artifacts for all three programs, digests recorded in
`build/bootstrap/pipeline-parity.json`. `tests/integration/test_pipeline_parity.py`
(5 tests) pins the acceptance. Stage-1/2 fixed point stays `partial`.

## 3. Intelligence engine (Phase 4)

| Item | Class | Evidence |
|---|---|---|
| Tensor + broadcast + reverse-mode AD, gradient checks | completed-verified | `tests/ai/` |
| Dense/LayerNorm/MHA/Transformer/CrossAttention/Decoder, positional encoding, causal mask | completed-verified | round-trip tests |
| SGD/Adam, cross-entropy/MSE, XOR/spiral, reports | completed-verified | xor100 acc 1.0 loss 0.0103 (bench) |
| `.ज्ञान` v1 container, SHA-256, int8 quantisation | completed-verified (quantise = analysis-only) | `serialization.py`, corruption tests |
| Seeded RNG (uniform/normal/permutation) | completed-verified | `intelligence/random.py` |
| OpenCL kernels | external-dependent | 2 parity tests skipped (no device) |
| Convolution, embedding/sequence loaders, mixed precision, beam/KV-cache | partial | `conv2d` delivered (plan C); sequence loaders, mixed precision and beam/KV-cache still missing |
| **conv2d with AD + LU/solve linear algebra** | completed-verified | `conv2d` direct convolution with reverse-mode grads (FD check <1e-6, fixed seed, Float64); `lu_decomposition`/`lu_solve`/`solve` with partial pivoting (4x4 vs exact-rational reference <=1e-4, PA=LU <=1e-12, singular raises); natives `तन्त्रजाल.संवहनद्विक`/`तन्त्रजाल.समाधाय` (`tests/ai/test_conv_linalg.py`, 16 tests); no NumPy/PyTorch import (test-enforced) |

**Plan C — native math/AI increments.**
Add `conv2d` (im2col or direct, stride/padding, reverse-mode gradient) and
`lu_decomposition`/`solve` to `intelligence/tensor.py` (or new
`intelligence/linalg.py`), wired through natives where the SPECIFICATION §8
table allows. *Acceptance:* finite-difference gradient check for conv2d on a
fixed seed; LU solve matches analytic solution to 1e-4 on a 4×4 system and
on a singular matrix raises; ≥8 new tests; no NumPy/PyTorch import anywhere.

Delivered: `conv2d` in `intelligence/tensor.py` (NCHW x OIHW, stride, zero
padding, optional bias, gradients to all three inputs) and
`intelligence/linalg.py` (`lu_decomposition`, `lu_solve`, `solve`, partial
pivoting, singular-matrix `TensorError`); natives `nn.conv2d` /
`nn.solve` (`तन्त्रजाल.संवहनद्विक` / `तन्त्रजाल.समाधाय`, capability
`गणना`); SPEC 8.9 rows added and the "Not in 0.4" bullet amended;
16 tests in `tests/ai/test_conv_linalg.py`. Acceptance met: fixed-seed
finite-difference gradient check <1e-6; 4x4 solve <=1e-4 vs exact-rational
reference; singular raises; 16 >= 8 tests; a test asserts no
NumPy/PyTorch/SciPy import anywhere under `peacock/`.

## 4. Frontend, colour, graphics (Phase 5, requirement 7)

| Item | Class | Evidence |
|---|---|---|
| sRGB/XYZ/Lab/Oklab/Oklch, WCAG, CIEDE2000, mixing, gamut | completed-verified | reference-value tests |
| Canvas/PNG/flex layout/retained UI/events/a11y audits | completed-verified | UI + browser host tests |
| 3-D meshes, Euler transforms, perspective, culling, depth, point lights | completed-verified | scene3d tests |
| Chromatic adaptation (CAT02), HDR tone mapping, wide-gamut (P3/Rec.2020) | completed-verified | CAT02 36 colour-science rows worst 3e-8 + white→white; ACES/Reinhard exact-rational published formulas; P3/Rec.2020 matrices round-trip ≤1e-6 (`tests/frontend/test_colour_hdr.py`, 27 tests) |
| Spectral colour (CIE analytic CMFs, Planck, Kubelka-Munk, metameric reconstruction) | completed-verified | `peacock/frontend/spectral.py`; 16 tests in `tests/frontend/test_spectral.py`; real PNG `docs/assets/screenshots/spectral_colour.png` |
| Cook-Torrance/GGX materials, smooth normals, torus/terrain meshes, sky gradient, depth-map shadows, 1–4× supersampling, exposure | completed-verified (CPU) | 14 tests in `tests/frontend/test_scene3d.py`; real 480×300 render `docs/assets/screenshots/spectral_scene.png` from `examples/spectral_scene.सूत्र` |
| UV image textures, orthographic camera, particles, skeletal animation, GPU 3-D | missing | Phase 5/6 "Still required" |
| X11 native window run, GPU 3-D | external-dependent | no display / no GPU |

**Plan D — colour science expansion.**
Add to `peacock/frontend/colour.py`: (1) CAT02 chromatic adaptation between
white points (D65↔D50↔A) using the published M_CAT02 matrix; (2) tone mapping
operators (Reinhard and ACES-fitted) for HDR linear values; (3) Display-P3 and
Rec.2020 ↔ XYZ conversions with published matrices. *Acceptance:* D65→D50
adapting pure white returns white within 1e-6; published reference pairs
(white under A vs D65) within documented tolerance; tone-map monotonicity and
[0,1] output tests; P3/Rec.2020 round-trips within 1e-6; ≥12 new tests. Any
"engine-rendered preview" must be generated by `peacock scene`/`colour` or an
example script, with the reproduction command recorded.

Delivered: `cat02_adapt`/`adapt` (7 standard whites, complete adaptation),
`tone_map_aces`/`tone_map_reinhard`/`tone_map` (Narkowicz fit + Reinhard
plain/extended), `rgb_to_xyz`/`xyz_to_rgb` with `GAMUTS` (srgb,
display-p3, rec2020), natives `रङ्ग.सामञ्जस्य` and `रङ्ग.प्रकाशमापन`, plus
27 tests in `tests/frontend/test_colour_hdr.py` pinned to
`vectors_colour.py` (colour-science 0.4.7 rows + exact rational tone
curves). Acceptance met: white-to-white <=1e-6 (exact), reference rows
<=1e-4 (observed ~3e-8), monotonic [0,1] tone maps, P3/Rec.2020
round-trips <=1e-6 (observed ~1e-16), 27 >= 12 tests. A pre-existing
CIEDE2000 boundary-case defect (Lab round-trip drift ~1e-5 flipping the
dH = -180 degree branch) was fixed as part of this plan.

## 5. Motion & physics (Phase 6)

| Item | Class |
|---|---|
| Easings, Bézier, springs, keyframe timelines, AABB physics | completed-verified |
| Animation composition/cancellation, gestures, constraint solver, 3-D rigid bodies, broadphase, particles, frame scheduler | missing (documented) |

## 6. Platform hosts (Phase 7)

| Host | Class |
|---|---|
| Headless PNG, static viewer, stdlib HTTP, interactive UI browser, PEACOCK HTTP servers | completed-verified |
| Native X11 window | external-dependent (source tested, display run pending) |
| Native C desktop shell (Linux x86-64) | completed-verified |
| Android / iOS shells | external-dependent (sources only; no SDK here) |
| WASM runtime | missing (documented) |

## 7. Native backend (Phase 8)

| Item | Class | Evidence |
|---|---|---|
| C11 codegen for verified subset, `peacock_run` ABI, 8 AOT tests | completed-verified | deterministic generation, unsupported-opcode rejection |
| Whole-language AOT, `अन्ते`/objects/modules parity, thread-safe runtime, cross-platform builds | missing | documented |
| Reproducible native vs VM performance report | completed-verified | `benchmarks/differential-vm-native.json` (both columns, hardware/cc/flags/input size, stdout SHA-256) + `benchmarks/differential.py` + `docs/benchmarks/differential.md`; VM ~2.07 s vs native ~0.055 s (38x) on the checksum kernel |

## 8. Ecosystem tooling (Phase 10)

| Item | Class |
|---|---|
| fmt/lint/new/init/doc/package/install/update/debug/train/infer/agent/scene/colour | completed-verified |
| TextMate/VS Code grammars | completed-verified in-repo (published = external-dependent on marketplace review) |
| Language server | missing (documented) |
| Deterministic package version resolution | missing (documented) |
| Reproducible experiment runner, dataset/model registries | missing (documented) |

## 9. Sanskrit grammar (Phase 11)

| Item | Class |
|---|---|
| 3,983 sūtra texts + lookup/inheritance/anuvṛtti display | completed-verified (textual) |
| 16→20 sandhi rules, pratyāhāra, śabda/dhātu/samāsa/kāraka/derivation, 32 natives, Sanskrit CLI | completed-verified (executable subset) |
| Full consonant/visarga sandhi, larger paradigms, segmentation with ambiguity, connected-literature corpora | missing (documented with denominators) |

## 10. Security posture (requirement 8/9)

| Item | Class | Evidence |
|---|---|---|
| Capability model, budgets, sandbox, tamper-evident artifacts | completed-verified | SECURITY.md + tests |
| Independent standard crypto primitives with published test vectors | completed-verified (experimental) | `peacock/security/`: ChaCha20-Poly1305, Ed25519, HKDF-SHA256 pure Python; RFC 8439 A.1/§2.8.2, RFC 8032 §7.1, RFC 5869 App. A vectors byte-exact (`tests/security/test_crypto_primitives.py`) |
| Signed compiler outputs / authenticated bytecode | completed-verified (experimental) | `build --sign KEYFILE` (container v2, `PKSIG1` trailer) + `run --trust-root KEYFILE`; tamper → PE5010, trust violations → PE5011; format v1 byte-identical (`tests/security/test_signed_artifacts.py`) |
| Encrypted `.सूत्र`/`.बीज`/`.ज्ञान` at rest | partial — `.बीज` delivered | `build --encrypt --passphrase-env VAR` ChaCha20-Poly1305 payload (HKDF key), PE5012 on wrong/missing passphrase; source and model at-rest encryption not implemented (documented) |
| Local key management (offline, no external KMS) | completed-verified | `peacock keygen KEYFILE`: Ed25519 keyfile, mode 0600, O_EXCL, no network |
| Post-quantum / superconducting hardware track | experimental-research | documentation only; no hardware claims permitted |

**Plan E — independent crypto + signed artifacts.**
Implement in a new `peacock/security/` package, pure Python, no third-party
deps: (1) ChaCha20-Poly1305 AEAD validated against RFC 8439 §2.8.2 vectors;
(2) Ed25519 sign/validate against RFC 8032 §7.1 vectors; (3) HKDF-SHA256
against RFC 5869 vectors; (4) a local keyfile manager (0600 files under a
user-declared directory, no network); (5) `peacock build --sign <keyfile>`
adds an Ed25519 signature block to `.बीज` (format v2, backwards-compatible
read of v1), and `peacock run` verifies when a trust root is configured;
(6) optional ChaCha20-Poly1305 encryption of `.बीज` payloads with a
passphrase-derived (HKDF) key, clearly documented as protecting data at rest
on an *uncompromised* host only. *Acceptance:* every RFC vector byte-exact;
tampered signature/ ciphertext rejected with a dedicated diagnostic; v1
artifacts still load; ≥20 new tests; SECURITY.md threat model updated;
**no claim of production-grade cryptography without independent review** —
the module ships as `experimental` until a reviewer signs off.

Delivered: `peacock/security/` (chacha20, ed25519, hkdf, keyfile) + artifact container v2 in `peacock/runtime/artifact.py` (flags for signed/encrypted, `PKSIG1` trailer, PE5010–PE5012 diagnostics) + CLI `keygen` / `build --sign|--encrypt|--passphrase-env` / `run --trust-root|--passphrase-env` + 46 tests in `tests/security/`; SECURITY.md threat model updated. Format v1 artifacts and `image_to_bytes` remain byte-identical; unsigned builds are unchanged. Source (`.सूत्र`) and model (`.ज्ञान`) at-rest encryption remain open (bounded gap above).

## 11. Website (requirement 12)

| Item | Class | Evidence |
|---|---|---|
| Whole site authored as `website/site.सूत्र`, 13 routes, no runtime JS | completed-verified | `tests/integration/test_website.py`, website/README |
| Interactive playground executing real `.सूत्र` in a resource-limited isolated env | completed-verified (local) | `docs/playground/` Pyodide runner, verified hello/tour/PE3002/xor/vyakarana |
| Playground reachable from the deployed site | completed-verified (local) | `playground.html` route (Plan F) links **and** embeds the runner (`dist/playground/` copied by the documented build step); all 13 routes + runner assets return 200 on the local export server |
| Deployment to authorised Vercel project | external-dependent | `create_deployment` **attempted** 2026-12-15 with `git_source` (branch `arena/c1075bae-peacock`, repoId 1423501284, build command = documented export + runner copy) → **Access denied**: "Your token may not have the required permissions. The account lacks permission for this action or scope." `list_projects`/`list_deployments` also denied (state unverifiable) → **no deployment claimed**; needs token scope/team review in Vercel |

**Plan F — website/playground integration + deploy.**
(1) Add a `उदाहरण`/`प्रयोगशाला` (playground) route to `website/site.सूत्र` that
links/embeds the playground runner and a Sanskrit quick-tour; (2) regenerate
`website/dist` through the documented export command; (3) attempt
`create_deployment` on project `peacock-website` with inline files (or
`git_source` if scope allows); (4) verify every public route over HTTPS.
*Acceptance:* `test_website.py` route count updated and green; local export
serves all routes with 200; deployment result recorded honestly — if the
connector still denies writes, the exact API error is recorded in the final
report and no "deployed" claim is made.

Delivered: (1) `playground.html` route in `website/site.सूत्र` — cards on
the WebAssembly runner, an "Open the full playground" link plus an embedded
`<iframe>` of `playground/index.html`, and a three-step Sanskrit
quick-tour (check → run → the program itself); nav and in-page route
counts updated 12 → 13. (2) `website/dist` regenerated through the
documented export, plus a documented copy step for the binary runner
assets (`site.सूत्र` writes text only): `dist/playground/{index.html,
peacock-pkg.zip}`; the site generator writes the canonical `dist/assets/peacock.svg`. `test_website.py`
now pins 13 routes, copies the runner in setup, and stays green (4/4);
every route and asset returns HTTP 200 on the local export server
(live preview). (3) `create_deployment` attempted with `git_source`
(branch pushed, repoId 1423501284, build command = export + copy step)
→ **Access denied** (exact error in the table above); project/deployment
reads also denied, so state is unverifiable and **no deployment is
claimed**. (4) HTTPS verification therefore pending on a working Vercel
token scope; local 200s recorded instead.

## 12. Performance (requirement 13)

| Item | Class | Evidence |
|---|---|---|
| `peacock bench` suite + reference-machine.json + methodology doc | completed-verified | numbers in STATUS.md |
| Cache-awareness/SIMD/lazy eval/fusion/parallel/incremental compile evidence | missing | no measured implementations yet — must not be claimed |
| Native-vs-VM reproducible benchmark | partial | plan G |

**Plan G.** Add one differential benchmark (VM vs `peacock native` on the
same program), record hardware/compiler/flags/input size and the reproduction
command in `benchmarks/`. *Acceptance:* checked-in JSON with both columns and
a `docs/benchmarks/` note; if native is slower, publish that number too.

Delivered: `benchmarks/differential_kernel.सूत्र` (integer checksum kernel,
byte-identical stdout on both backends), `benchmarks/differential.py`
(regenerates the JSON; fails on stdout divergence),
`benchmarks/differential-vm-native.json` with vm/native columns, medians,
samples, C flags, compiler version, hardware, input size and reproduction
commands, plus `docs/benchmarks/differential.md`. Result on the reference
machine: VM median ~2.07 s, native ~0.055 s (38x, native build ~0.50 s
recorded separately). 3 tests in `tests/benchmarks/test_differential.py`.
The slower-native case is covered by policy in the note: both columns are
always recorded.

## 13. Testing (requirement 14) — baseline inventory

668 unit/integration/security/frontend/AI/compiler tests + 7 doc tests + fuzz
(500 iterations, 0 crashes) + benchmarks. Skips: OpenCL parity, X11 (both
honestly labelled). Gaps addressed by plans A–G: Unicode strict-mode corpus,
crypto RFC vectors, conv/LU numerical tests, colour CAT/tone-map/P3 vectors,
pipeline chaining parity, website route+playground e2e, native-vs-VM bench.

## 14. Documentation & release (requirements 15/16)

Every claim above must be reflected in STATUS/ROADMAP/ARCHITECTURE/SPEC/SECURITY
with the four-way classification (implemented-verified / implemented-unverified /
experimental / partial / blocked). The earlier release shipped only what plans A–G
actually land, with checksums for artifacts built in this repository.
