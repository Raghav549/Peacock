# Changelog

## Unreleased — 2026-12-26

- Native CLI slice 18a: `run --present` is native in `tools/peacock.सूत्र`. The driver runs the program once under the mayura VM with both presentation channels open — `--frames PREFIX` collects `चित्र.प्रदर्शय` frames (`PREFIX-001.png`, ...) and `--output FILE` collects the `दृश्य.प्रदर्शय` PNG stream plus any frame the program printed as bytes (split back into individual PNGs at the `IEND` boundaries) — then writes the collected PNGs out in the Python `WebBackend` layout: `frames/frame_NNNN.png` (0-based, 4-digit), `latest.png`, the static `index.html` gallery page (same template, frame sequence and dimensions read back from the final PNG's IHDR) and `manifest.json` (`peacock-web-frames`, version 1, title `{stem} — PEACOCK`). The manifest and page are byte-identical to the Python backend for presented, unpresented and saved-only programs; the PNG bytes differ — the VM encoder emits RGB at zlib level 1 where the reference carrier emits RGBA at level 6 — so the images are pixel-identical (an opaque canvas: the carrier's alpha channel is uniformly 255) but not byte-identical. Complications found empirically: peacockvm refuses a presenting program without `--frames` and a canvas-printing program without `--output`, so the driver opens both channels unconditionally (a program that raises the other channel's requirement is still reported faithfully); `चित्र.रक्ष`-saved frames are not presentations and stay out of the manifest (the carrier counts only `backend.present`); `--linger` blocks with the same semantics as the carrier's `time.sleep` (negative values block until killed) and is validated with the carrier's `float()` rejection wording (`invalid --linger value: 'abc'`, exit 2); compile failures produce no presentation directory (empty temporaries are cleaned up), and runtime failures after presentations write the structure (the carrier's backend is closed in a finally block), honouring `--json`'s real `frames_presented` count. Remaining unported run surface: `--serve`, `--ui-serve`, `--window`, the LLM backends, and executing validated `.बीज` containers.

- Native CLI slice 17: `run` completion (validation half). The native driver now reads `.बीज` containers with full `image_from_bytes` parity — version-1 and signed/encrypted version-2 parsing in the carrier's exact check order (magic/size, flags incl. the `#06x` message, length, SHA-256, trailer shape/keyid/signer trust, Ed25519 verification, HKDF + ChaCha20-Poly1305 decryption), with byte-identical `error: invalid artifact '{path}': ...` stderr and exit codes (2 for keyfile/passphrase-env usage errors, 3 for artifact errors) across a probe battery of valid, tampered, truncated, wrong-key, wrong-passphrase and crafted-header artifacts. `run --json` renders `cmd_run`'s envelope (captured `output`, internalised sorted `grants`, zero `frames_presented`/`ui_presented`) with `steps`/`calls`/`elapsed_seconds` at `0`/`0.0` and `compiler: {}` — the mayura VM surfaces no counters and Python's timing fields are unreproducible anyway; `--report` emits the carrier's no-report warning (the VM surfaces no training reports yet); `--no-opt` is accepted as a no-op; and the flag validations (presentation-backend mutual exclusion, LLM pairing/env checks, `--trust-root`/`--passphrase-env` restricted to artifacts, source read errors incl. the UTF-8 codec message) match the carrier byte-for-byte. Executing a validated `.बीज` remains pending — its payload is the Python compiler's JSON image and peacockvm runs only mayura bytecode (`PKB\x01` assembly records), so a JSON-to-mayura translator is still to be built; valid artifacts currently fail with an explicit pending message after successful validation, and the presentation/LLM backends stay explicitly unported. A missing `.बीज` file exits cleanly with 2 where the carrier crashes with a traceback, and the invalid-JSON message tail differs (the native reader does not reproduce CPython's parser positions).

- Native CLI slice 16: entry-point flip. `bin/peacock` (and `bin/peacock.cmd`) now run the native driver (`build/native/peacock`, built by `make -f bootstrap/Makefile tools`) instead of `python3 -m peacock.cli`, auto-building on first use — running any command from a fresh checkout compiles the whole native toolchain (sankalak, peacockvm, the seed-built tools and the driver itself) before dispatching, and the user's arguments and exit codes pass through unchanged. The Python driver remains in-tree as the parity oracle until the retirement sweep; `STATUS.md` and `README.md` describe `bin/peacock` as the native entry point accordingly. Because the compiled runtime reserves `--grant`/`--root` in argv for its own sandbox policy (a driver launched with `--grant` cannot spawn the VM — verified empirically), the shim translates the legacy Python spellings `--grant`/`--root` (both `--flag value` and `--flag=value` forms) to the driver's `--capability`/`--sandbox-root` for the run-family commands before exec; a first attempt at driver-side aliases was reverted for exactly this reason. The shim also injects `--sankalak`/`--vm` defaults pointing at this checkout's `build/native/` products (when the user did not pass them), because the driver resolves backends relative to the working directory; `bin/peacock` thus works from any directory, as the Python entry point did.

- Native CLI slice 15: formatter unification. The selfhost formatter (`selfhost/formatter.सूत्र`, regenerated into `bootstrap/formatter.inc` with `tools/embed_native.सूत्र`) is now the single formatter for peacockvm `प्रारूपय`, the editor extension and the native CLI's `fmt`/`lint`: its brace counting is string- and comment-aware (a scanner tracks string literals with escapes, `//` line comments and nested `/* */` block comments across lines), so braces inside strings/comments no longer corrupt indentation depth on deeply nested blocks — previously `मुद्रय("{")` pushed the following lines one level too deep. Block-comment lines emit at the current depth with the comment state carried across lines. The legacy Python formatter's operator-spacing normalization is deliberately not carried over: applied to the corpus it rewrites 170 of 182 files and mangles generics (`सूची<पूर्णाङ्क>` → spaced), one-line blocks and aligned comment banners, while the corpus' fixed point is the selfhost formatter's; the structural rules both agreed on (brace-depth indent, blank collapsing, single trailing newline) are unchanged. Corpus files that the old counter misindented may now format differently (the driver itself still hits peacockvm's pre-existing PE4999 size limit in filter mode, as before). `make verify`/`tools` and the native runner pass with the regenerated include.

- Native CLI slice 14: `lint --json` is now native in `tools/peacock.सूत्र`, and text-mode `lint` stops delegating its check to `sankalak --check`. The driver runs its own collecting compile (the `अव_` pipeline behind `debug`/`build --sign`): lex, parse and semantic diagnostics accumulate in one list with the same stage order and per-stage error exits as `peacock.compiler.pipeline.compile_source`, and `check_ok` mirrors `CompileResult.ok`. `--json` renders `cmd_lint`'s payload byte-for-byte — `check_ok`, `fmt_ok`, and per-diagnostic `code`/`severity`/`message`/`line`/`column` in CPython indent-2 JSON with `ensure_ascii` `\uXXXX` escaping (severity from the PE3100/PE3102 warning codes, as in the native diagnostic renderer) — validated against the Python driver on clean, unformatted, warning-only and type-error sources (exit 0/1/2 as upstream; missing-file and extension errors keep the Python driver's exit-2 wording). Text mode prints the accumulated diagnostics through the native renderer (identical rendering and `N error(s), M warning(s)` summary as `debug`) followed by the same `would be reformatted` / `lint ok:` lines. `fmt_ok` still delegates to the mayura formatter (`सञ्चिकास्वरूपणम्`), so it can disagree with the Python formatter on some invalid sources (e.g. a type-error program the Python formatter rewrites) — formatter unification is the next slice; `--strict-source` remains accepted but unenforced, as in the other native commands. Remaining unported surface: the run presentation/LLM backends.

- Native CLI slice 13: `build --sign`/`--encrypt` are now native in `tools/peacock.सूत्र`. The signing path compiles with the driver's own pipeline (lexer, parser, import merge, semantic pass, IR optimizer and bytecode lowering — the `अव_` modules behind `debug`), serializes the image as canonical JSON (`sort_keys`, compact separators, `ensure_ascii=False`, CPython float reprs, model layers recovered from the stored Python-repr by a small reader), and wraps it in the version-2 `.बीज` container exactly like `peacock.runtime.artifact.emit_artifact`: flags, HKDF-SHA256 key derivation from the passphrase (salt `peacock-artifact-v1`), deterministic nonce (`SHA-256("peacock-artifact-nonce-v1" ‖ payload)[:12]`), ChaCha20-Poly1305 with the 16-byte header as associated data, SHA-256 of the stored payload, and the `PKSIG1` Ed25519 trailer (signing the header+stored payload) from the `गूढलेख` library's keyfile loader. The passphrase comes from the environment variable named by `--passphrase-env`, read natively from `/proc/self/environ`. Signed, encrypted and combined artifacts are byte-identical to the Python driver's (and stdout mirrors `built`/`sha256`/`signed keyid`/`encrypted payload`/`module ...` lines), validated on hello/struct/model+training/layernorm sources with and without `--no-opt`; the Python driver loads and runs the native artifacts. Plain `build` still writes the mayura `.pkb`. Divergences: keyfile validation failures carry the native crypto library's Sanskrit messages (missing-file and permission failures included in wording only), `--semantic-shadow` stays rejected, `--strict-source` is accepted but unenforced (as in plain native build), and output parent directories are created where the Python driver fails. Remaining unported surface: the run presentation/LLM backends and `lint --json`.

- Native CLI slice 12: `fuzz` is now native in `tools/peacock.सूत्र` — a faithful twin of `peacock.fuzzing.run_all` and `cmd_fuzz`: the lexer target lexes seeded random sources with the driver's own lexer (EOF-last plus span ordered/bounded checks in line/column space), the parser target runs the driver's own parser (lexer errors and structured parses are handled; only escaped exceptions crash), and the artifact/model targets mutate golden seed containers — the exact v1 bytes `compile_source`/`build_model` produce for the fixed seeds, assembled natively with SHA-256 — through the four Python mutation modes, validated by native twins of `image_from_bytes`/`model_from_bytes` (size, magic, version/flags, exact length, SHA-256, JSON object, shallow structure; digest-valid mutations are byte-identical to the seed, so the shallow checks accept exactly what the Python verifiers accept). Randomness is a native MT19937 port seeded exactly like CPython's `random.Random(int)` (init_by_array over the little-endian 32-bit words of `abs(seed)`, drawing through `getrandbits`/`_randbelow`), so native and Python fuzzers consume identical sources and identical mutations: text and `--json` output (indent-2 with CPython escaping) are byte-identical at every seed/iteration count tested (0–500 iterations; seeds including 0, negative and >2³²), with exit codes 0/5/2 mirroring the Python driver and the native short-form usage errors on bad arguments. `--json` parent directories are created natively (the Python driver crashes there), the same divergence as the bench slice. No command routes to the deferred stub any more: only the run presentation/LLM backends and build signing/encryption remain unported.

- Native CLI slice 11: `bench` is now native in `tools/peacock.सूत्र` — a faithful twin of `peacock.benchmarks` over the driver's own lexer/parser/IR machinery: the same environment block (`platform`, `cpu_count`, `total_ram_bytes` as GiB, `git_commit`), the same 21 workload results in the same order with the same units, notes and sample counts (5 repeats, 3 with `--quick`; 200 inference samples; spring 2000/10000 substeps), the same `format_report` layout, and the same `--json PATH` schema (`schema: 1`, `generated_at`, `environment`, `results`, `notes`; parent directories created; trailing `wrote` line). The one unavoidable divergence is time itself: the native VM has no clock, so the wall-clock values all report `0.0` (the same accepted divergence as `debug`'s `*_ms` fields) while every deterministic quantity is really measured natively — the compile notes carry the native pipeline's exact instruction counts (`6 lines -> 6 instructions`, `63 lines -> 477 instructions`, `235 lines -> 1934 instructions`, `13948 bytes, 206 lines`), matching the Python harness, alongside workload sizes (221184 FLOPs) and sample counts. The header and notes say so plainly (`native bootstrap engine`; Python-only note quantities — VM steps, training loss — are dropped or replaced with the workload size), the environment drops the `python` key (`implementation` is `native`), and an unreadable or uncompilable source reports `NaN`/`compile failed` like the harness. Remaining deferred command: fuzz.

- Native CLI slice 10: the native semantic pass — `debug` now runs the complete PE3xxx analysis in `tools/peacock.सूत्र` before IR emission: type resolution (tensor dtypes/shapes, function types, lists, structs/models/trainings), name resolution with did-you-mean suggestions, declaration conflicts and slotting, capability checks, overload resolution over the embedded native tables (1,330 signatures, 47 methods, 12 properties, 16 namespaces, 3 declaration methods), tensor broadcast/matmul shape inference, model-layer and training-option validation, entry-point rules, and the PE3100/PE3102 warnings with `= note:` lines. Diagnostics render byte-identically to the Python driver (severity word, spans, carets, hints, notes, error/warning summaries) and gate IR emission exactly like the pipeline: programs Python rejects now exit 1 natively with the same diagnostics instead of compiling through the shadow classifier. Validated on a 202-case native-vs-Python parity battery, the whole `examples/` corpus and `bootstrap/portable/` (29/29), and — byte-for-byte across all 2,095 diagnostic lines — the driver's own 14,512-line source. Two known divergences remain: an import-collision is reported as `'x' is already declared` where the Python pipeline words it `duplicate function 'x' from import '...'`, and the native parser's VM-subset superset still accepts sources the Python parser rejects with PE2002 before semantic analysis runs. Remaining deferred commands: bench, fuzz.

- Native CLI slice 9: `debug` is now native in `tools/peacock.सूत्र` — a full native reimplementation of `cmd_debug` over the driver's own lexer/parser: source reading with the Python driver's exit-2 messages (missing file, wrong extension, invalid UTF-8), lex/parse diagnostics with the `N error(s), M warning(s)` summary and exit 1, a native IR builder (slot/register allocation, call classification for functions/structs/models/trainings/namespaces/natives with materialised defaults, pipeline-style file-import merging including the `{module}_` prefixed-member rule and the `modules_loaded` stat), the constant-folding/unreachable/peephole/dead-temp optimizer, bytecode lowering with label patching, and the `peacock.runtime.disasm` listing (module header with source sha256, per-function slots/capabilities, `line:col` spans, model/training sections). Byte-identical to the Python driver on the whole `examples/` corpus in all four modes (default, `--no-opt`, `--show-bytecode`, and both), attestable differences confined to the `*_ms` timing fields (the native VM has no clock; they print `0.0`) and `--show-ir`, whose Python form dumps full dataclass reprs including object addresses — not reproducible even between two Python runs — mirrored natively as a deterministic instruction listing. Semantic (PE3xxx) diagnostics are not yet reproduced: programs the Python compiler rejects are compiled by the native shadow classifier instead, the same accepted divergence class as the audit slice's VM-subset reporting; a native semantic pass is the next slice, ahead of `lint` and the `bin/peacock` flip. Remaining deferred commands: bench, fuzz.

- Native CLI slice 8: `doc` is now native in `tools/peacock.सूत्र` — markdown generation over the driver's own lexer/parser reproducing `cmd_doc` byte-for-byte: the `# {stem}` heading, `Source:` line (Path-style rendering), optional `प्रकरण:` line, `उपयोग` entries with aliases, per-function signatures (`कार्य(name: type) -> result`) using the full `type_source` type rendering (nested generics, tensor shapes with ASCII digits, function types), top-level `अधिकार` statements surfaced per function, and `संघटन`/`प्रतिमान`/`अभ्यास` sections; `-o` writes the same bytes with the same `wrote` line. Byte-identical on the full corpus (examples 32/32, portable + fixtures + the driver's own source 31/31) and on crafted edge cases. Remaining deferred commands: debug, bench, fuzz.

- Native CLI slice 7: `audit` is now native in `tools/peacock.सूत्र` — a faithful reimplementation of the Python capability audit over the driver's own lexer/parser: semantic slot allocation (parameters, lets, for-variables, catch variables, counted over the whole body including unreachable code) plus IR register consumption (expression temporaries, omitted-default constants for the 29 natives with defaulted parameters, loop machinery, compound-assignment loads), unreachable-code truncation after return/throw/never-valued calls, and CALL_NATIVE/METHOD/MODEL_INIT/TRAINING_METHOD capability classification against embedded copies of the Python capability tables (30 natives, 4 methods). File imports are merged exactly like the Python pipeline (candidate search relative to the importing file, `peacock_modules/`, parent directory, then `bootstrap/portable/`), so multi-file programs audit identically — byte-identical output (text and `--json`, including CPython `json.dumps(indent=2)` escaping) on every Python-compilable program in the corpus (all of `examples/`, 64/64 checks) and on crafted edge cases. Programs the Python compiler rejects semantically (the VM-subset library sources) still diverge: the native audit is parse-based and reports them instead of semantic diagnostics; warning-only differences (unused-variable, unreachable-code) affect stderr only, never stdout or exit codes. Remaining deferred commands: doc, debug, bench, fuzz.

- Native CLI slice 6: `व्याकरण` is now native in `tools/peacock.सूत्र` — all 29 grammar operations (sūtra lookup/search, pratyāhāra expansion, sandhi join/split/verify, paradigms, dhātu conjugations, samāsa, kāraka, derivation traces, word/sentence validation, rule detail, ordered rule application, adhikāra scope, varṇa classification) over the embedded `:सूत्रकोशः`…`:अधिकारकोशः` tables. Query logic reuses the portable `:व्याकरण` library module; a thin adapter layer reproduces the Python driver's output formats (coverage line, CPython dict/list reprs) and error wording exactly. The driver build now also embeds `bootstrap/grammar.inc` (Makefile, native runner section 11, Python CLI tests). Remaining deferred commands: audit, doc, debug, bench, fuzz.

- Native CLI slice 5: `test` is now native in `tools/peacock.सूत्र` — it builds the native regression runner (`tests/native/run.सूत्र`) with sankalak and runs the full native suite, propagating the runner's 0/1 verdict like the Python driver's unittest run. `--quiet` reduces a passing run to the runner's summary line; `--pattern` values other than the Python default are rejected explicitly (the native runner is one fixed suite). Section 11 of `tests/native/run.सूत्र` now builds the native CLI and checks its version output, tokens listing, AST printing, and the deferred-command and pattern rejections, so CLI coverage survives the Python suite's retirement; the usage text also gains the `ast` line slice 4 missed. Remaining deferred commands: audit, doc, debug, bench, fuzz, व्याकरण.

- Native CLI slice 4: `ast` is now native in `tools/peacock.सूत्र` — a full parser port (precedence ladder, named arguments, ranges, try/catch/finally, capability statements, struct/model/training declarations, tensor types) reproducing the Python parser's diagnostics exactly (spans, PE2xxx codes, recovery), an exact decimal→binary64 float conversion, NFC normalisation with the 404-entry lexicon, and a native port of CPython's `pprint` with the `pprint.pprint(module, width=110, compact=True)` layout. Output is byte-identical to the Python driver on the whole checked-in corpus (182 files), the invalid fixtures, and the driver's own 5,742-line source. Remaining deferred commands: audit, doc, debug, bench, fuzz, test, व्याकरण.

- Native CLI slice 3: `tokens` is now native in `tools/peacock.सूत्र` — a full reimplementation of the Python lexer (identifiers/keywords with the 272-entry legacy-English table and script checks, decimal/radix/additive Brahmi–Kharoshthi numerals, strings with `\u{...}` escapes, nested block comments) emitting byte-identical token listings and PE1xxx diagnostics (rendering included) on every oracle fixture and on the whole checked-in corpus. The invalid-UTF‑8 path reproduces CPython's codec message exactly (lead-byte error positions and reasons). Remaining deferred commands: ast, audit, doc, debug, bench, fuzz, test, व्याकरण.

- Native CLI slice 2: `colour` conversion and the `package`/`install`/`update` family are now native in `tools/peacock.सूत्र`. Colour mirrors the Python CLI byte-for-byte (`rgb(...)` css with `:.3f` alpha, `oklab(...)`/`xyz(...)` with `:.4f` components, identical parse-error wording; `--to srgb|oklch|lab` still fall through to css exactly as upstream). The package manager parses `peacock.toml` with upstream's regex grammar, fingerprints sources (sha256 over `relpath NUL bytes NUL`), validates with `sankalak --check` (stricter than the Python compiler: Devanagari module names and a `मुख्य` function are required, and sankalak diagnostics reach stderr), writes byte-identical manifests, and installs with fingerprint verification into `peacock_modules/`. Absolute paths resolve textually via `/bin/pwd -P` (POSIX; no symlink dereferencing). `--to` choice errors keep the native CLI's custom wording instead of argparse's usage text.

- Native CLI driver landed: `tools/peacock.सूत्र` (seed-built, embedded गूढलेख library; `make -f bootstrap/Makefile tools` now also builds it as `build/native/peacock`) implements version, check, run, build (.pkb via the mayura VM), native (sankalak AOT), disasm, fmt/पुनःस्वरूपय, new, init, lint, keygen (0600 keyfiles the Python loader accepts), train, infer, agent, scene and the colour info card, delegating compilation to sankalak and execution/formatting/disassembly to peacockvm with the Python driver's exit-code contract (0/1/2/3/4) and mirrored error wording where the backends allow. The runtime reserves `--grant`/`--root` in argv for its own host sandbox policy, so the child program's flags are spelled `--capability`/`--sandbox-root`. Not-yet-ported commands (tokens, ast, audit, doc, debug, bench, fuzz, test, package, install, update, व्याकरण, colour conversion, run presentation/LLM backends, build signing/encryption) fail explicitly with exit 2; `bin/peacock` remains until their slices land. The mayura formatter behind `fmt` currently diverges from the legacy Python formatter on spacing/deep nesting (formatter unification is scheduled).

- `.github/workflows/python-package.yml` retired: the flake8+pytest workflow is deleted, and `native-preview.yml`'s tag gate `tagged-python` goes with it (`publish` now needs only the native `test` matrix, which builds the toolchain and runs the native regression suite on Linux, macOS and Windows). The Python unittest suite still runs locally during the migration; CI is native.

- `tests/fixtures/beej/reference.py` replaced by the native `tests/fixtures/beej/generate.सूत्र` (seed-built): the independent generator of the ten checked-in `.बीज` fixtures (payload.json, source.txt and the v1/v2/v3 binaries) now recomputes them natively — the legacy v1/v2 artifact layout and the v3 specification (PBKDF2-HMAC-SHA256, HKDF labels, per-record ChaCha20-Poly1305, trailing SHA-256, optional PKSIG1/PKSIG3 Ed25519 signatures) over the same independently written crypto primitives as the crypto fixture generator, still sharing no code with the `बीजकोश` library under test. All ten outputs (and the printed digest lines) are byte-identical to the Python generator's; regenerate by seed-building `generate.सूत्र` and passing the fixtures directory.

- `bootstrap/Makefile`'s `tools` target and `bootstrap/build.ps1` no longer build the retired C assistant (`assist.c`/`mcp.c`/`fit.c`/cJSON, deleted earlier): both now step the sanctioned bootstrap route (C seed → `peacockc` → stage0 → stage1 sankalak), build the native `tools/assistant-pack.सूत्र` and produce `peacock-sahayak` from `सङ्कलक/सहायक.सूत्र` with its embedded model data; `make -f bootstrap/Makefile tools` builds end to end and the VS Code editor handler tests pass against the result.

- `tests/fixtures/crypto/generate.py` replaced by the native `tests/fixtures/crypto/generate.सूत्र` (seed-built): the deterministic generator of `tests/fixtures/crypto/differential.txt` (452 cases, seed 20261227) now recomputes every expected value natively — independent implementations of SHA-256 and SHA-512, HMAC, HKDF, PBKDF2, ChaCha20-Poly1305, X25519 and Ed25519 over a faithful reimplementation of CPython's `random.Random` stream, still independent of the `गूढलेख` library under test. The emitted file is byte-identical to the Python generator's output apart from the header comment naming the generator; regenerate by seed-building `generate.सूत्र` and redirecting its stdout to `tests/fixtures/crypto/differential.txt`.

- `tests/fixtures/integer/generate.py` replaced by the native `tests/fixtures/integer/generate.सूत्र` (seed-built): the deterministic generator of `tests/native/integer.सूत्र` (2,765 checks, seed 20261226) now computes its reference stream natively — a faithful reimplementation of CPython's `random.Random` (MT19937 with `init_by_array` seeding and the `getrandbits`/`randrange` draw semantics) together with exact 128-bit, multiword and modular reference arithmetic, still independent of the सूक्ष्माङ्क library under test. The emitted program is byte-identical to the Python generator's output apart from the header comment naming the generator; regenerate by seed-building `generate.सूत्र` and redirecting its stdout to `tests/native/integer.सूत्र`.

- `tests/native/run.sh` replaced by the native `tests/native/run.सूत्र` (seed-built), absorbing the `tools/native-exec.sh` pwsh launcher (deleted; on windows-arm64 every stage still runs through `tools/native-exec.ps1`): the whole native regression runner — symbol registry and dumps, arguments, neural/binary64/resume/fractions/tensor/transformer/security, bitwise/rename/integer/serialization/cryptography, the kunchika signing-tool session, wipe, differential, numerals, numeral literals, the artifact and beej sessions, digest parity, the process suite, the mayura driver session, the assistant-train reproduction and the assistant pack/fix/suggest/neural/MCP/fit section — matches the shell runner's stdout, stderr, exit status and output trees (modulo the random keys/passphrases and the artifacts derived from them). Test programs run through an `sh -c` cwd bridge because the spawn primitive has no working-directory parameter. The contract is unchanged, `run PATH-TO-SANKALAK [OUT-DIR] [TARGET]`, except that the shell runner's `PEACOCK_TARGET` environment fallback is dropped (a native tool cannot read the environment). `tools/native-target.सूत्र` now builds and runs the native runner for each target, and the independence guard's runner scan follows it.

- `tools/direct.sh` replaced by the native `tools/direct.सूत्र` (seed-built): the whole direct-build harness — PKB fixed point, 24 example images, range/role checks, the sadhoṣ standalone samples and the checker run — is identical, including stdout, stderr and the entire output tree byte for byte (the sample sources are embedded exactly as the shell heredocs/printfs wrote them). The preview workflow builds it with the freshly built compiler; the release packager's fixed file list names the native harness.

- `tools/native-cross-compiler.sh`, `tools/regenerate-seed.sh` and `tools/native-target.sh` replaced by the native `tools/native-cross-compiler.सूत्र`, `tools/regenerate-seed.सूत्र` and `tools/native-target.सूत्र` (seed-built; the target tool is built with each downloaded cross compiler on its runner): the six-target cross-build (manifest and provenance byte-identical), the seed regeneration (gzip -9n bytes, sizes and hashes identical) and the per-target fixed-point/native-regression/hello execution (result.txt and SHA256SUMS identical) all match the shell tools. The pwsh launcher logic of `tools/native-exec.sh` is absorbed into the target tool (the shell helper remains for `tests/native/run.sh` until that runner is ported); RUNNER_OS/RUNNER_ARCH become explicit trailing arguments. The self-hosted workflow seed-builds both tools.

- `tools/check-native-independence.sh` and `tools/foreign_guard.sh` replaced by the native `tools/check-native-independence.सूत्र` and `tools/foreign_guard.सूत्र` (seed-built): the zone-A/zone-B freeze guard (frozen list now lives in the native tool; the runner-Python scan replicates the old grep) and the foreign-code ledger guard (--write, ledger diff in GNU normal format via an LCS walk, --base new-file/growth rules) produce identical output, exits and regenerated ledger (header generator name aside). The preview workflow runs the independence guard with the freshly built compiler; the self-hosted workflow seed-builds the foreign guard.


- `tools/native-compiler.sh` replaced by the native `tools/native-compiler.सूत्र`, seed-built like the other generator tools (the checked-in seed extracts and builds it; it then performs the full stage 0/1/2/3 fixed-point build): identical output on all four routes — default, `--require-current-seed`, `--from`, and `--c-seed` (the builder bridges `cc` through `/bin/sh -c` with an explicit PATH, since process spawning passes an empty environment). Seed bytes and finals are unchanged (sankalak 5,023,452 B, mayura 5,134,556 B). The test harness and `tools/regenerate-seed.sh`/`tools/native-cross-compiler.sh` seed-build it in the same way, and the preview workflow's bootstrap job steps the C-seed route inline (the C-seed `peacockc` dialect, which lacks the bitwise word operators, cannot compile the builder) before using a first sankalak to build it. The full suite and `make verify` pass; this also re-verifies the earlier standalone-checker change.

- `tools/test-standalone.sh` replaced by the native `tools/test-standalone.सूत्र` (seed-built): the standalone ELF/PE header checks (GNU_STACK RW, no INTERP/DYNAMIC/RWE, single KERNEL32.dll import), empty-environment timed runs and exit/output comparisons are identical, spawn timeouts included (5 s). `tools/direct.sh` builds it with a caller-supplied sankalak (the preview workflow passes the freshly built compiler) or, on Linux x86-64, with the checked-in seed; the release packager's fixed file list names the native checker.

- `tools/embed_native.sh` replaced by the native `tools/embed_native.सूत्र` (seed-built): the portable-module embedding into `bootstrap/library.inc` and `bootstrap/formatter.inc` is byte-identical (same module table, same C-string escaping order), and the independence audit now reads the embedded-module table from the native tool. The preview workflow builds and runs it with the freshly built compiler.

- `tools/independence_audit.py` replaced by the native `tools/independence_audit.सूत्र`, seed-built like the other generator tools: the whole inventory — file walk, extension/area tallies, the masked-line Python-import scan (1,263 statements, agreeing with the retired AST scan), the NATIVES/NATIVE_DOCS literal inventory with the expanded catalog and its Sanskrit round-trip checks, symbol-registry counts, सङ्कलक family wiring, portable-library embedding, static test counts and core artifacts — is computed natively, and the five verifier checks decompress the checked-in seed with the native inflate copied from `tools/preview.सूत्र` and seed-build/run the native tools. `research/independence-audit.json`/`.md` are byte-identical to the Python tool's output except the generator name in the header/about text; the freeze list in `tools/check-native-independence.sh` drops the last Python tool entry.

- Tape generality completed for the remaining matrix operations: `अवकलग्राफ_अक्षयोगसम_अक्षेण` and `अवकलग्राफ_अक्षरमाध्य_अक्षेण` reduce over any axis (negative axes normalised and stored per node; the last-axis entry points delegate to them), `अवकलग्राफ_अक्षविपर्यय` transposes any pair of axes, and `अवकलग्राफ_पुंजआव्यूहगुणन` multiplies matrices over the final two axes with right-aligned broadcast of leading batch dimensions, accumulating gradients over broadcast slices. All three carry exact reverse-mode and forward-mode rules in `bootstrap/portable/सङ्ख्यमात्रिका.सूत्र`. Verified in `tests/native/tensor.सूत्र` (`परीक्षा_अक्षयोगसम_अक्षेण`, `परीक्षा_अक्षविपर्यय`, `परीक्षा_पुंजआव्यूहगुणन`: exact values and weighted gradients, forward/reverse dot-product agreement, negative axes, invalid-axis and shape rejection); the full native suite passes locally on Linux x86-64 and on all six hosted targets (run 51967478851 at `716cafc`; the macos-arm64 job succeeded on attempt 3 after two ~15-minute no-runner cancellations). Fixed point **4,956,596 bytes**, SHA-256 `8f3d643c3f7279bcadad4eb691039a23eef414fd0390d4fc54bd9cb47d9172e7`, identical from the native seed and the C seed (`tools/native-compiler.sh --c-seed`); the bare compiler seed is unchanged (compiler sources untouched). `assistant/model.inc` regenerated (144 files, 49,728 entries).

- Windows process start implemented natively: `प्रक्रिया.धावनम्` on the Windows targets now spawns through `CreateProcessW` (abstract calls 317/319/320/321: create, wait-infinite, get-exit-code, close-handle; new PE imports 31-33 under a second KERNEL32 descriptor). The runtime builds the MSVC-quoted command line in Sanskrit (`आधार_विन्डोकमान्द`/`आधार_विन्डाउद्धरण` in `सङ्कलक/आधारपाठः.सूत्र`), converts it and the application name to UTF-16 with the existing `आधार_विन्डोपथ`, presets `STARTUPINFOW.cb`, propagates the full 32-bit exit code, mirrors execve failure as 127, and retries once with a `.exe` suffix for extensionless names. This also fixes the PE import grouping, which had placed `WSAStartup` under KERNEL32 and `BCryptGenRandom` under WS2_32 (every Windows binary would have failed to load); import indices are unchanged, only the per-DLL ranges were corrected, verified by parsing the generated PE import table. The first hosted CI run then caught a result-normalisation bug: `WaitForSingleObject` reports success as DWORD 0, which the BOOL normaliser mapped to failure; abstract 319 now uses its own inverse normalisation (`उ_विन्डोवेटफलम्`: 0 stays 0, anything else becomes -1). `tests/native/process.सूत्र` drops its PE5016 tolerance and runs all 26 checks on every target (the hosted run 51964388612 executes the full native suite green on all six targets, Windows process spawn included). Regenerated the native seed (624,292 bytes; 127,261 compressed); fixed point **4,927,844 bytes**, SHA-256 `39b13ec3a3c79aa1a5c2ed7c9a7fd87c514324560d09d593b967e0a02a846c28`, identical from the old native seed, the regenerated seed, and the C seed (`tools/native-compiler.sh --c-seed`).
- Tape generality: `अवकलग्राफ_आकारबन्धन` (reshape with element-count check, copy-not-alias), `अवकलग्राफ_अक्षयोगसम` (last-axis sum) and `अवकलग्राफ_अक्षरमाध्य` (last-axis mean) join `सङ्ख्यमात्रिका` with exact forward and reverse rules (identity/copy for reshape, row-broadcast/row-sum for the reductions); `रूपान्तरक_स्तम्भः` stacks pre-norm blocks over a shared parameter list. Verified in `tests/native/tensor.सूत्र` (`परीक्षा_आकारबन्धन`, `परीक्षा_अक्षयोगसम`: values, weighted gradients, forward/reverse dot-product agreement, rank-1 reduction, copy-not-alias) and `tests/native/transformer.सूत्र` phase 4 (two-layer pre-norm stack trained with Adam, cross-entropy 1.86 -> 2.8e-04 in 60 steps). `assistant/model.inc` regenerated (144 files, 49,342 entries).

- `तन्त्रजाल` SHA-256 deduplication complete: its arithmetic `शा२५६` and `बिट_*` helpers (~140 lines) are deleted; all seven digest call sites now use `गूढलेख_सार२५६`. Equivalence was proven pre-migration by `digest_parity` (204 lengths), which now guards the `रक्षासङ्केत` shim agreement plus FIPS KATs. The Python-VM/bootstrap-dialect coverage of तन्त्रजाल-using examples (xor, layernorm_demo, transformer_demo, tensors, spiral) migrated to native sankalak execution with unchanged output assertions (`tests/integration/test_bootstrap_compiler.py`, `test_sankalak.py`); both suites are green (24 + 52). The compiler-internal arithmetic SHA in `सङ्कलक/निष्पाद्यम्.सूत्र` remains by necessity: the C-seed bootstrap dialect has no bitwise operators. `assistant/model.inc` regenerated (144 files, 48,928 entries).


- Pre-norm transformer block `रूपान्तरक_स्तरितखण्डः` composes the layernorm tape op inside the block (LN before attention and FFN with residuals on the unnormalised stream); trained with Adam in `tests/native/transformer.सूत्र` phase 3, cross-entropy 1.89 -> 3.2e-04 in 50 steps. Constant-time audit recorded in `docs/security/beej-native.md`: secret comparisons use branchless `गूढलेख_समकालसमता` (verified dynamically — no early-exit timing signal over 20,000 x 8 KiB comparisons) and X25519 uses branchless `गूढलेख_क्षेत्र_वरणम्`; the library remains experimental pending independent review. `assistant/model.inc` regenerated (144 files, 48,915 entries).


- Tape autodiff completed: `अवकलग्राफ_संयोजन` (last-axis concatenation) and `अवकलग्राफ_स्तरमानकीकरण` (layernorm over the last axis, epsilon stored per node) join the native tape with exact reverse-mode and forward-mode rules; `आदमस्थितिः`/`आदम_नव`/`आदम_चरण` add bias-corrected Adam over tape leaf parameters (state indexed by a fixed caller parameter list, moments survive graph rebuilds). `रूपान्तरक_बहुशीर्षखण्डः` adds multi-head attention (per-head projections, concatenation, output projection, residual) beside the single-head block. Verified: finite-difference + forward/reverse dot-product checks in `tests/native/tensor.सूत्र`; two-head block trained with Adam reduces cross-entropy 1.86 -> 1.9e-05 in 60 steps in `tests/native/transformer.सूत्र`. `assistant/model.inc` regenerated (144 files, 48,821 entries). No compiler/seed change.


- Source numeral literals now cover historical scripts in both lexers: positional decimal digits of Bengali, Gurmukhi, Gujarati, Oriya, Tamil, Telugu, Kannada, Malayalam and Brahmi (U+11066) mix freely with Devanagari digits in integer/float literals, and Brahmi (U+11052..U+11065, with the U+1107F multiply joiner after 100/1000) and Kharoshthi (U+10A40..U+10A47) additive signs form a single integer literal. Native lexer `पद_दशमाङ्कमानम्`/`पद_योजनप्रकारः` in `सङ्कलक/पदविभाग.सूत्र` and Python `peacock/compiler/lexer.py` (`_additive_number`) implement the same rules; overflow past signed 64-bit is a lex error. Regressions: `tests/native/numeral-literals.सूत्र` and two cases in `tests/compiler/test_lexer.py`. Regenerated the native seed (613,812 bytes; 125,334 compressed); fixed point **4,892,300 bytes**, SHA-256 `ea5597f6fcb23bac1542a8e9b9af95e0036b259d9d5b15c6cd50c442fea7cb00`, identical from the native seed, the regenerated seed, and the C seed; `assistant/model.inc` regenerated (144 files, 48,350 entries).


- Added `सञ्चय.नामान्तरणम्(पुराणः, नवीनः)`: atomic file replacement through a new abstract syscall (renameat2 on Linux, renameat on Darwin, MoveFileExW with REPLACE_EXISTING|WRITE_THROUGH as PE import 30 on Windows). `बीजकोश` replay-state updates now write the complete new state to an owner-only temporary sibling and rename it over the state file, so a crash mid-update can no longer leave an empty/missing state file (directory fsync is still not done; power-loss durability is not claimed). Regenerated the native seed (613,548 bytes; 124,512 compressed); fixed point **4,892,036 bytes**, SHA-256 `8f4d4ff0c25fe02e3465cd6433d4ecdec8367b81dd6db8c111cddbf99c35b043`, identical from the native seed, the regenerated seed, and the C seed. Added `tests/native/rename.सूत्र`.
- Added Sanskrit cardinal-word parsing/generation and historical numeral systems to `प्राचीनगणितम्` (Brahmi/Kharoshthi additive numerals, positional digit scripts, Roman, bhūta-saṅkhyā, Katapayadi inverse, Pandulipi fractions) with `tests/native/numerals.सूत्र`.
- Added `धनाङ्क` (relu), `वर्ग` (square) and `एम्बेडिङ्ग` (embedding gather) plus `विपर्यय` (transpose) to the `सङ्ख्यमात्रिका` autodiff tape in both modes, and the new portable module `रूपान्तरकः`: a single-head transformer block (scaled causal attention + FFN, residual) composed only from tape ops. `tests/native/transformer.सूत्र` trains a tiny causal LM end to end (loss 1.857 → 0.00526).
- Added the native protected-source driver `mayura` (`सङ्कलक/मयूरः.सूत्र`; built by `tools/native-compiler.sh` next to `sankalak`): `build` checks a program and seals its source, with every module that is not in the standard library, as a `.बीज` version 3 artifact with one authenticated record per source line; `verify`, `compile` and `run` authenticate and decrypt the artifact in memory and compile it in the same process, without writing source to disk. `run` uses an owner-only temporary executable and returns the program's exit status. Not implemented: `run` on the Windows targets (PE5016). Artifacts written by `peacock build` hold compiled JSON, not source, and are refused with PE5017.
- Added three native builtins: `प्रक्रिया.धावनम्(पथः, तर्काः)` (fork/clone, execve, wait4 on Linux and macOS for x86-64 and AArch64; returns the exit status; empty environment; refused in the sandbox; PE5016 on Windows), `सञ्चय.गुप्तनिष्पाद्यलेखन` (exclusive create, no symbolic link, mode 0700) and `सञ्चय.लोपः` (remove a file).
- Moved the compiler's command line from `सङ्कलक/आदेशः.सूत्र` into `सङ्कलक/चालकः.सूत्र` (`आदेश_धावनम्`). It can now compile from source held in memory and return the executable bytes (`--no-output`); in that mode it reads no source from the file system.
- `गूढलेख` Ed25519: verification refuses public keys and `R` values of small order. Before, the identity as public key accepted one signature for every message; three such forgeries are now test cases. Added `गूढलेख_हस्ताक्षर_कुञ्चिकावैधता`; keyfiles and `--trust` keys are validated with it. The known-answer test has 111 cases (was 95); the 452 differential cases still pass.
- `बीजकोश`: stored replay state. `--state FILE` in `beej` and `mayura` remembers the highest sequence accepted for each artifact name in an owner-only file and refuses an older artifact (PE5014). It requires an authenticated version 3 artifact and an existing state file (`beej state FILE`).
- Added `beej migrate`: authenticate a version 1, 2 or 3 artifact and seal its payload again as version 3 without writing the payload to disk. Encryption is never dropped silently.
- Added `tests/native/process.सूत्र`, `tests/native/digest_parity.सूत्र` (the SHA-256 that `तन्त्रजाल` still carries equals `गूढलेख` on 204 lengths) and the `mayura` session in `tests/native/run.sh`.
- `mayura compile` and `mayura run` build for the target `mayura` itself was compiled for (the compiler's own default is linux-x86_64 on every host); `यन्त्र.लक्ष्यम्()` is accepted outside the runtime for that. On the two Windows targets the compiler also splits the entry path at `\`. Both were found by the hosted run of the first commit, which failed on five of six targets.
- Regenerated the native seed three times, each in one step from the seed of the commit before (607,820 bytes; 123,865 compressed). Fixed point **4,823,876 bytes**, SHA-256 `4fec41d2ef2c0d4ee0a33bc757adb8e217712226d2208f13dcc00721a89fc4db`, identical from the native seed and the C seed.
- Added six modular operator words to `सङ्कलक`: `चक्रयोग`, `चक्रान्तर`, `चक्रगुण` (arithmetic modulo 2⁶⁴), `शून्यगति` (logical shift right), `वामावर्त` and `दक्षिणावर्त` (rotation). Added base-16 literals `०ष…` (digits ०–९ then अ आ इ ई उ ऊ) and base-2 literals `०द…`. The twelve operator words, their faults, precedence and the literal grammar are specified in [docs/language/integers.md](docs/language/integers.md). The editor grammars know the new words and literals.
- Added the PEACOCK-source library `सूक्ष्माङ्क`: branch-free selection, unsigned comparison/division/printing, carry and high-word multiplication, overflow tests, narrow widths, bit counting, byte order, multiword add/subtract/multiply, and modular arithmetic including inverse, power and a deterministic primality test. `tests/native/integer.सूत्र` checks 2,765 cases generated by `tests/fixtures/integer/generate.py`.
- Fixed unary minus on AArch64: the generated code tested the overflow flag after an instruction that does not set it. Negating the least integer was not trapped, and a negation after an overflowing comparison raised PE4004 wrongly. Found by running the integer cases under emulation; confirmed fixed on the hosted Linux AArch64 runner.
- Added `tests/native/differential.सूत्र`: 452 seeded cases for `गूढलेख` with expected values computed by OpenSSL (`tests/fixtures/crypto/generate.py`, seed 20261227). The test reads only the checked-in fixture. This replaces the earlier 391-case run, whose generator and cases had not been kept.
- Added the builtin `प्रक्रिया.स्मृतिमार्जनम्()`: a collection followed by zeroing of every free heap cell and page, the unused tail of large objects, and 256 KiB of dead stack. `tools/kunchika.सूत्र` and `tools/beej.सूत्र` call it before exit. `tests/native/wipe.सूत्र` checks on every target that live data survives.
- Added evidence tooling under `tools/evidence/` (not part of the build or the test runner): `elfrun.py` runs a static Linux x86-64 or AArch64 executable under the Unicorn emulator; `ct_trace.sh` compares block, memory-address and division-operand traces of each secret-dependent `गूढलेख` operation across secrets, with two leaky controls; `wipe_scan.sh` searches the whole emulated process for key residue. Results and limits are in [research/native-security.md](research/native-security.md). They are not a constant-time proof.
- Regenerated the checked-in native seed from the current sources through the C route (`tools/regenerate-seed.sh`). The seed is now the bare fixed point of `सङ्कलक/` (599,484 bytes; 122,278 compressed), and the CI cross-build fails if it is not.
- Added `tools/foreign_guard.sh` and the ledger `research/foreign-code-ledger.txt`. CI fails when a Python, C or other foreign-language file is added outside the fixture and evidence directories, or when a legacy file grows.
- Added the PEACOCK-source library `अष्टकक्रम` (`bootstrap/portable/अष्टकक्रम.सूत्र`): binary serialization over byte lists (fixed widths of 1 to 8 bytes in either byte order, signed or unsigned; LEB128 variable-length integers; zigzag signed integers; length-prefixed byte strings and UTF-8 text; booleans; integer lists) and memory operations (fill, overlap-safe copy, slice, compare, search). Every read checks bounds through a cursor; truncated input, non-minimal variable-length forms, lengths larger than the remaining input and invalid UTF-8 are errors. `tests/native/serialization.सूत्र` checks hand-computed encodings, 28 rejections and 4,000 round trips. It is a library over `सूची<पूर्णाङ्क>`, not a byte-array type: each byte still occupies one 64-bit list cell.
- `रक्षासङ्केत` no longer carries its own arithmetic-only SHA-256, HMAC and HKDF. Its seven public functions now call `गूढलेख`, so there is one implementation of each primitive. `tests/native/security.सूत्र` passes unchanged; `tests/native/resume.सूत्र` uses `गूढलेख` directly. Consequence: `रक्षासङ्केत` now needs the bitwise words and no longer loads on the Python reference or the C VM.
- `गूढलेख` Ed25519: the secret scalar slice in public-key derivation, and the hash prefix, the prefix-and-message buffer and the 64-byte nonce hash in signing, were unnamed temporaries and were not zeroed. They are now named and zeroed after use.
- Rebuilt the native fixed point at **4,798,188 bytes**; native-seed and C-seed routes produce identical bytes (SHA-256 `9eaf7c22dbbd38d608a7af346eec6f19c71f44e7a670f92b9247dceb88285cd5`).
- Added six bitwise operators to the native compiler `सङ्कलक`, spelled as Sanskrit words so the lexer is unchanged: `उभय` (and), `अन्यतर` (or), `विषम` (xor), `वामगति` (shift left), `दक्षिणगति` (arithmetic shift right) and unary `व्यत्यय` (not). They take `पूर्णाङ्क` only, wrap instead of trapping, and a shift count outside 0..63 is the catchable fault PE4002. x86-64 and AArch64 encodings are emitted directly. **The Python reference and the C VM do not implement these words yet**, so sources that use them build only with `सङ्कलक`.
- Added two native builtins: `प्रक्रिया.यादृच्छिकाष्टकाः(n)` reads `n` bytes (0..65536) from the operating system's random source and fails closed with PE5002; `सञ्चय.गुप्तलेखन(पथः, अष्टकाः)` creates a file with `O_CREAT|O_EXCL` and mode 0600 and never overwrites.
- Added the PEACOCK-source cryptography library `गूढलेख` (`bootstrap/portable/गूढलेख.सूत्र`): SHA-256, SHA-512, HMAC-SHA-256, HKDF, PBKDF2-HMAC-SHA-256, ChaCha20, Poly1305, the ChaCha20-Poly1305 AEAD, X25519, Ed25519 with strict verification, hex and UTF-8 helpers, and the `peacock-ed25519-v1` keyfile format. Only published, reviewed algorithms are implemented; no cipher is invented. `tests/native/cryptography.सूत्र` checks 95 known answers and fault cases from FIPS 180-4 and RFCs 4231, 5869, 7914, 8439, 7748 and 8032. Not independently reviewed and not claimed constant-time; see `research/native-security.md`.
- Added the native signing tool `tools/kunchika.सूत्र` (`keygen`, `public`, `sign`, `verify`). Its keyfiles and signatures interoperate in both directions with `peacock keygen` and `peacock.security.ed25519`.
- Added the native `.बीज` container `बीजकोश` (`bootstrap/portable/बीजकोश.सूत्र`) and the tool `tools/beej.सूत्र` (`seal`, `open`, `verify`, `inspect`, `passphrase`). Versions 1 and 2 are byte-identical with `peacock/runtime/artifact.py`. Version 3 is new: PBKDF2 (600,000 iterations by default) and HKDF key schedule, a key commitment checked before decryption, independent ChaCha20-Poly1305 records bound to the manifest, their index and the record count, an authenticated name and sequence number with a rollback check (PE5014, PE5015), and a domain-separated Ed25519 signature that is verified whenever present. Format, commands and limits: `docs/security/beej-native.md`. Experimental; not independently reviewed.
- Added `tests/native/artifact.सूत्र` with fixtures in `tests/fixtures/beej/` (sixty rejection cases) and an end-to-end `beej` session to `tests/native/run.sh`.
- `प्रक्रिया.यादृच्छिकाष्टकाः` now uses `getrandom` on Linux, `/dev/urandom` on macOS and `BCryptGenRandom` on Windows. Before this, Windows had no random source and key generation failed there with PE5002.
- `सञ्चय.गुप्तलेखन` now refuses symbolic links and, on Windows, creates the file with a protected DACL that grants access to the owner only. Added `सञ्चय.गुप्तपठन(पथः)`, which refuses symbolic links, non-regular files, files of another owner and files accessible to anyone but the owner (PE5013); `kunchika` and `beej` read private keys and passphrases only through it. Added `यन्त्र.लक्ष्यम्()`.
- Fixed Windows executables with more than a few data relocations: the base relocation table is now one sorted block per page. The earlier table repeated the same page in many blocks, and Windows on ARM64 refused to start such an image ("not a valid application").
- Added `tests/native/bitwise.सूत्र` and extended `tests/native/run.sh` with the bitwise, cryptography and signing-tool regressions.
- Added the PEACOCK-source `भिन्नाङ्क` exact-rational module on top of `महासङ्ख्या`: canonical reduction, exact decimal/fraction parsing, arithmetic, comparison, arbitrary-precision powers, and greedy unit-fraction expansion. No Python, C, floating-point, or external runtime is used by the module.
- Added `tests/native/fractions.सूत्र` to the native regression runner, with large-integer, large-exponent, invalid-input, and historical worked-example coverage. The regression also passes on the reference and C VMs.
- Added the experimental PEACOCK-source `सङ्ख्यमात्रिका` flat-tensor module with right-aligned broadcasting for elementwise binary operations, rank-two matrix multiplication, stable softmax/cross-entropy, MSE, unary operations, and native reverse- and forward-mode differentiation regressions. It does not replace the general Python tensor/neural stack; see `research/native-tensor.md`.
- Added the explicit-width native dense constructor `सघनारम्भ_सक्रियणैः` with Sanskrit activation names while preserving the existing two-class constructor as a compatibility wrapper. Native regressions now cover three-class Adam training, SGD/MSE, all supported activations, checkpoint reload, and activation-metadata rejection; see `research/native-neural.md`. Added exact stateful Adam/SGD resume with a versioned `.state` sidecar, legacy v1 loading, dataset/model binding, and tampered/truncated/malformed-sidecar regressions. The resume regression compares weights, optimizer moments/correction factors, counters, RNG, shuffle order, and **all six caller-visible losses** between uninterrupted and save/restore/continue runs; held-out evaluation remains open.
- Added the PEACOCK-source `रक्षासङ्केत` module with SHA-256, HMAC-SHA256, HKDF-Extract, and HKDF-Expand over checked byte lists. `tests/native/security.सूत्र` covers FIPS multi-block SHA-256 padding, RFC 4231 HMAC cases 1 and 6, all RFC 5869 HKDF vectors, and malformed byte/length/key inputs, including short HKDF-Expand PRKs. The Python reference now applies the same RFC 5869 minimum-PRK validation. This is vector verification, not an independent cryptographic review; see `research/native-security.md`.
- Made the seven-stage bootstrap pipeline reject unverified stages and missing or mismatched optimizer/VM canonical digest comparisons. The hello/xor/tour pipeline now requires exact optimized-IR and VM module-summary parity as well as byte-identical artifacts and stdout.
- Rebuilt the native fixed point at **4,732,156 bytes**; native-seed and C-seed routes produce identical bytes (SHA-256 `5e1fbf42fc5e95fa18bd8a504f897b6ecaa8febb915afdabfd4e2f1687bef611`). The checked-in bootstrap seed remains the original 85,491-byte compiler seed. (Earlier entry of this unreleased section: the fixed point and the seed have since changed, see above.)
- Added the fifteen-section scoped independence/evidence audit at `research/independence-sections.md`, with explicit limits for Python retirement, self-hosting, native platforms, and keyed checkpoint authentication. The complete Python suite passes **1,021 tests** (three environment-gated skips), and the complete native runner passes with the strengthened resume regression.

## Licensing policy (24 December 2026)

- Publish the reusable [PEACOCK Public License 1.0](LICENSE.md) and an explicit scope and contribution policy. Earlier copyright permissions and all third-party notices are preserved. Include licensing material in reference, native, editor and playground distributions.

## 0.16.0 — 2026-12-25

- Updated the Python package, VS Code extension, mobile bundle metadata, README, documentation, research documents, status files, and Wiki sources to **0.16.0**. Language specification **0.4** is unchanged.
- Added native PEACOCK JSON serialization for the 2,185-entry math symbol registry, including JSON escaping, native round-trip float formatting, and byte-for-byte native-versus-Python parity regressions.
- Added stable release-tag support: `preview = 0` resolves to `v0.16.0`, while positive preview values retain the existing preview-tag convention. The native publisher now distinguishes stable releases from prereleases.
- Added the dedicated [0.16.0 release notes](docs/release-notes/v0.16.0.md) and refreshed the [release overview](docs/preview.md).
- Verified the native fixed point (4,375,844 bytes), native registry/neural regressions, 52 `test_sankalak` integration tests, nine registry/audit unit tests, and the Python symbol-registry generator/verifier. The exact tagged source must also pass the hosted release workflows.

> The sections below are historical release records. The current package/release is **0.16.0** (`v0.16.0`); language specification **0.4**.

## Earlier native compiler and bootstrap checkpoint

### सङ्कलक: the linux-aarch64 target is complete

- The standalone सङ्कलक compiler now emits working **Linux AArch64** executables with `--target linux-aarch64` (alias `linux-arm64`): an ELF64/AArch64 backend covering the encoder, runtime hooks, the x86→a64 syscall table and deferred absolute-address patching in the ELF layout.
- All fixes are arch-guarded, so x86-64 output stays byte-identical: chained-comparison flag setup, list-element addressing, 64-bit address materialisation, the per-loop indirect increment, try/catch handler `adrp+add` patching in VA space (header size 240), double unary minus as a sign-bit flip (`eor`, not `orr`) and integer-multiply overflow detection via `smulh`+`cmp` (AArch64 `mul` sets no flags, so the branch is NE on a64 and `jo` on x86).
- **Verification:** all **24 top-level examples** run under the Qiling 1.4.6 user-mode emulator with exit code 0 and stdout matching the x86-64 reference; the x86-64 gate is byte-identical (24/24) against the baseline build; `tools/independence_audit.py` and `tools/native-compiler.sh` pass; no ARMv8.0 LSE atomic instructions are emitted.

### सङ्कलक: the expanded command catalog is now native

- The standalone सङ्कलक compiler now resolves all **1,153 expanded `अङ्क`/`तर्क` commands itself**, so compiled static Linux x86-64 executables use them without Python, an interpreter or a library bundle. `अर्थ` parses the Devanagari index in the member name (`अभाज्य_२५`), range-checks it and fixes the result type; `उत्पादक` pushes the index as a compile-time constant and calls a PEACOCK runtime function in `आधारगणितम्.सूत्र` (`आधार_अभाज्य`, `आधार_क्रमगुणन`, `आधार_भिन्नाङ्क`, `आधार_अङ्कमूल`, `आधार_सत्यत्रिक`). `उपयोग अङ्क;` and `उपयोग तर्क;` are accepted as built-in namespaces, so portable programs keep their import lines.
- New verification `tests/integration/test_native_catalog.py`: one generated program calls every catalogued command and each printed value is compared with `peacock.math.catalog.expected_value` (1,153/1,153 identical); range, missing-index, unknown-member, arity and type diagnostics are checked per family; `examples/math/अङ्कपरिवार.सूत्र` compiles natively and its output must equal the Python reference byte for byte. `examples/math/अङ्ककोश.सूत्र` was made portable (`पाठ्यीकरण`) so it runs on every profile.
- Documented signature difference: `अङ्क.क्रमगुणन_क` returns exact decimal text instead of an arbitrary-precision integer, because the native value representation is 64-bit and 21! already overflows; printing is identical to the Python reference.
- `sankalak --catalog` (आदेशसूची) prints the native family table (prefix, Devanagari index range, result type) and the test suite cross-checks it against `peacock.math.catalog`'s own bounds and types.
- Rebuilt fixed point: 2,681,448 bytes, `stage2 == stage3`; the compiler still rebuilds itself from the checked-in native seed without C or Python. `tools/independence_audit.py` now derives the native family coverage from the सङ्कलक sources (`research/independence-audit.md`).
- Documentation synchronised: [docs/sankalak.md](docs/sankalak.md), [research/commands.md](research/commands.md), [ROADMAP.md](ROADMAP.md), [STATUS.md](STATUS.md), [DEPENDENCIES.md](DEPENDENCIES.md), [docs/mathematics.md](docs/mathematics.md), README and the Wiki sources stated that the expanded catalog was native in सङ्कलक and that the registry remained a Python-reference component. The current 0.16.0 documentation adds native JSON parity coverage for that registry.

### Bootstrap and verification

- Restore tensor, colour and graphics compilation in the C bootstrap and scope computation grants to calls.
- Make link validation portable, distinguish empty OpenCL installations from driver errors and regenerate assistant suggestions.
- Check the 24 native examples by name and include per-platform archive manifests. Release publication requires the tagged Python and native jobs.
- At that checkpoint, refreshed the documentation and Wiki source and regenerated the gallery from actual reference runs from that checkpoint, with reproducible showcase programs, a captured CLI transcript and machine-specific benchmark report. The current 0.16.0 documentation identifies those captures and measurements as historical.

## Earlier mathematics and command-expansion checkpoint

### Sanskrit mathematics and command expansion (Python reference)

- Added an executable Sanskrit mathematical symbol registry (`peacock/math/symbols.py`, `peacock/math/data/symbols.json`) with **2,185 unique symbols** in 15 families and distinct ids, glyphs, names, definitions and executable bindings. Provenance is explicit: 528 `attested`, 43 `modern-generalization`, 10 `conventional` and 1,604 `peacock-original`. The registry covers Devanagari digits, Āryabhaṭa alphabetical numeration and place names, Kaṭapayādi consonants, Māheśvara sūtras, row-local pratyāhāra expansions, Piṅgala gaṇas, Bhūtasaṃkhyā words, all 256 ternary truth functions, radicals, unit fractions, factorials, primes, Fibonacci values and squares. Generated catalogue: [research/symbols.md](research/symbols.md); source ledger: [research/primary-texts.md](research/primary-texts.md); verifier: `tools/verify_symbol_registry.py` (citation keys, uniqueness, independent recomputation, worked Āryabhaṭīya example and URI bindings).
- Added 23 primary-text bibliography entries (237 keys total) for Pāṇinian, Nyāya, prosody, Śulbasūtra, Āryabhaṭa, Brahmagupta, Bhāskara, Mahāvīra, Śrīdhara, Nārāyaṇa Paṇḍita, Sūryasiddhānta, Kerala-school, Kaṭapayādi and Bhūtasaṃkhyā sources, with what was actually verified on 2026-12-23 recorded in the ledger.
- Expanded the Python reference native command catalog with **1,153 distinct commands** (`peacock/math/catalog.py`), preserving the original 174 entries for **1,327 total**. `अङ्क` (`anka`) adds 300 indexed primes, 149 factorials, 199 unit fractions and 249 radicals; `तर्क` (`tarka`) adds all 256 ternary Boolean truth functions. Every command has generated Sanskrit names, a signature, English and Sanskrit documentation, a Sanskrit example and an executable binding; all are labelled `conventional`. Generated catalogue: [research/commands.md](research/commands.md); verifier: `tools/verify_command_catalog.py` (independent recomputation, arity/type rejection, 256 distinct truth tables, compilation of all 1,153 examples). Added the strict Sanskrit example `examples/math/अङ्ककोश.सूत्र` and unit tests `tests/unit/test_symbol_registry.py`, `tests/unit/test_command_catalog.py`.
- Added `tools/independence_audit.py` and generated [research/independence-audit.md](research/independence-audit.md) / [independence-audit.json](research/independence-audit.json) from repository contents: file/line inventory, Python import scan (only optional `torch` in `assistant/neural.py`), native/portable coverage, static test inventory, verifier status and documented boundaries. The historical audit stated that the expanded commands and symbol registry were Python-reference components; the standalone सङ्कलक portable library remained at the original 174 natives. The current 0.16.0 audit records native command coverage and native JSON parity for the registry.
- The earlier package shipped `peacock.math` data files and `examples/math` in `pyproject.toml`; editor package metadata was aligned. Current package and editor metadata are 0.16.0.

### सङ्कलक native compiler (Linux x86-64)

- Closed the last 9 catalogued native gaps in `सङ्कलक`: auto-loaded `आयामीकरण` (`tensor`) without importing a tensor module, and implemented `तन्त्रजाल` `दत्तरचना` (`dataset`), `अभ्यासय` (`train`, `cross_entropy`+`mse`, `adam`+`sgd`), `शुद्धता` (`accuracy`), generalized `दोष` (`loss`), `पूर्वानुमान` (`predict`), `संवहनद्विक` (`conv2d`, 4-D NCHW/OIHW `चतुरायाम`), `रक्ष` (`save`) and `आहारय` (`load`). Model persistence writes and reads the exact `.ज्ञान` v1 binary format (canonical JSON, little-endian IEEE-754 float32 payload, pure-PEACOCK SHA-256 digest) via new binary byte-list I/O (`सञ्चय.अष्टकपठन`/`सञ्चय.अष्टकलेखन`), verified bi-directionally with Python `peacock.intelligence.serialization`.
- Added an opt-in run-time capability sandbox to `सङ्कलक`'s Linux x86-64 runtime (`--sandbox`/`नियन्त्रित`, `--grant`/`अनुज्ञा`, `--root`/`मूलपथ`, globals `376..400`), enforcing `PE4001` capability denials across `सञ्चय`, `दृश्य`, `सञ्जाल` and compute-gated `तन्त्रजाल` ops (`प्रक्रिया.अनुमतिपरीक्षा`), `PE4002` root confinement via `getcwd` (79) and `readlink` (89) symlink checks, and `PE5002` for unknown grants or missing roots. Rebuilt `सङ्कलक` to a byte-identical 2,669,720-byte fixed point (`stage2 == stage3`).
- सङ्कलक now implements 30 more catalogued natives as PEACOCK functions in `bootstrap/portable/*.सूत्र` bundled through `bootstrap/library.inc`: all 12 remaining `रङ्ग` colour operations, `चित्र` `शुद्धय`/`रेखा`/`प्रभा`, `गणनयन्त्र` `पश्चात्तन्त्राणि`/`गुणय`/`धनाङ्क`, `तन्त्रजाल` `अन्तरएन्ट्रॉपी`/`समाधाय`, `अभिकर्तृ` `तथ्यावली`, `दृश्य` `सम्पर्क`/`जालक`/`परिसीमा`/`एचटीएमएलपाठ्य`/`घटनाप्रेषय`/`घटनासंख्या`/`सक्रियतास्थापय`/`अवधान`, and all 12 `व्याकरण` natives including `नियमप्रयोग` (`rule_apply`, ported from `sutra_engine.apply_rules` with ordered sapāda/tripādī application, notes and conflict strings). Compiled output matches the Python reference for colour, UI, `rule_apply` and facts; canvas line/glow channels stay within 2/255 because the portable canvas stores 8-bit sRGB; cross-entropy and solve match Python numerically. `tools/embed_grammar.py` also generates the `अधिकारकोशः` table.
- Added a mathematics library written in PEACOCK: `महासङ्ख्या` (unlimited integers) and `प्राचीनगणितम्` (historical algorithms, each with its source in [research/algorithms.json](research/algorithms.json)). See [the guide](docs/mathematics.md).
- Functions are values in the reference implementation and सङ्कलक: `कार्य(दशमलव) -> दशमलव` is a type, and a function can be stored, passed, returned and called through a variable. There are no closures. The C VM and the C AOT backend reject them.
- `र.विधिः(…)` calls the function `प्रकारः_विधिः` with the record as first argument.
- Records and fields print with the names in the source: `ब(क्ष=1)`, not `b(x=1)`.
- सङ्कलक builds from a native seed without C or Python; the C seed gives the same bytes.
- Fixed the module loader: a file used from two places was reported as a circular import, and built-in modules imported by an imported file were lost.
- Fixed the compiler build from a native compiler, which kept the old runtime modules.
- All repaired defects are listed in [docs/bugs/registry.json](docs/bugs/registry.json).
- Added सङ्कलक, a self-hosted compiler and runtime in PEACOCK that emits static Linux x86-64 executables and reproduces itself. See [the guide](docs/sankalak.md) for coverage and gaps.
- The C seed's input, output, stack, call-depth and step limits can be overridden at build time; defaults are unchanged.
- सङ्कलक supports `अन्ते`, and `गृह्ण` now catches runtime faults with the Python runtime's messages.
- सङ्कलक supports ranges as values, `विह्वल`, `पूर्णीकरण`, `निरपेक्ष`, `दशमलवीकरण`, all of `गणित`, `पाठ्य.सङ्ख्याक्षर` and every string method (`बृहदक्षर`/`लघ्वक्षर` with full Unicode case mapping), matching the Python runtime's results (within 1 ulp) and fault messages.
- सङ्कलक emits only reachable functions: `hello.सूत्र` is now a 10 KB binary instead of 91 KB.
- Fixed in the Python implementation: `गणित` rounding of ∞/NaN could crash or overflow, `round(0.49999999999999994)` gave 1, `प्रति` over a stored range failed, and `प्रकरण न` crashed the CLI.
- Fixed two `अन्ते`/`गृह्ण` bugs in the Python VM and `selfhost/vm.सूत्र`: a branch to the end of a `यत्न` body dropped its handler (an error could escape a `गृह्ण`, or fail with `PE4999`), and `प्रत्यानय`, `विच्छिन्दु` or `अनुवर्तय` through nested `अन्ते` blocks skipped the outer ones.

## Earlier experimental runtime checkpoint

Added native function linking, recursion limits, short-circuit logic, checked division and remainder, nested loop jumps, integer lists and a standalone perceptron. Native grammar can expose multiple case and role analyses with an explicit voice hint.

## Earlier direct-compiler checkpoint

Added direct PKB emission with two-generation verification, experimental standalone Windows and Linux x86-64 writers and native sound-range expansion. See [the tested profile](docs/direct.md) for prerequisites and limitations.

## Earlier standalone VM checkpoint

- Added a standalone VM and native PKB bytecode generation, with self-compilation and kernel comparisons.
- Added transitive import checks and a PowerShell file launcher with automatic dependency discovery.
- Added a portable two-layer network with backpropagation and a raster canvas with PPM export.
- See the [native guide](bootstrap/README.md) for setup, format limits and commands.

## Earlier source checkpoint

- Added a self-compiling native subset with a checked-in seed, typed IR, arithmetic simplification, C output and explicit direct imports.
- Bundled compiler sources and examples in the wheel. Aligned the VS Code package version.
- Rebuilt the playground archive and [capture gallery](docs/gallery.md). See the [current release notes](docs/release-notes/v0.16.0.md) for current verification.

All notable changes to PEACOCK are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with the project convention that the language version (`0.4`) tracks the
implemented subset of [SPECIFICATION.md](SPECIFICATION.md).

## Earlier graphics and colour checkpoint before the version bump (2026-12-20)

At this earlier checkpoint the language subset was 0.4; the current package version is 0.16.0.

### Added

- **Spectral colour engine** — `peacock/frontend/spectral.py`: CIE 1931 2-degree
  colour matching from the Wyman, Sloan & Shirley (2013) multi-lobe analytic
  fit, Planck black-body radiance and spectra, an immutable discrete `Spectrum`
  with CMF integration and CAT02-adapted reflectance colour, Planckian and
  monochromatic display colours, metameric reflectance reconstruction by bounded
  projected-gradient least squares, and single-constant Kubelka-Munk pigment
  mixing. 16 tests in `tests/frontend/test_spectral.py`.
- **Physically based 3-D renderer upgrade** — `peacock/frontend/scene3d.py` now
  has smooth vertex normals, Cook-Torrance/GGX/Schlick direct lighting with
  roughness/metallic/specular materials, procedural solid/checker/stripes
  patterns, torus and procedural height-field terrain meshes, two-colour sky
  gradients, depth-map shadows from up to four lights, 1–4× supersampling and
  scene-linear exposure. Per-subsample visibility replaces the earlier
  accumulate-on-overdraw path. 8 new renderer tests.
- **Sanskrit-native APIs** — `त्रिअयाम.वलय`, `त्रिअयाम.भूखण्ड`,
  `त्रिअयाम.पदार्थ`, `त्रिअयाम.आकाश`; `त्रिअयाम.अङ्कन` accepts optional
  `प्रतिचयन` (samples), `छाया` (shadows) and `प्रकाशांश` (exposure);
  spectral natives `रङ्ग.तापक्रम(K)` and `रङ्ग.तरङ्गदैर्घ्य(nm)`;
  `चित्र.रक्ष` accepts an optional tone-map mode
  (`"aces"`, `"reinhard"`, `"clip"`). 174 natives total (was 168).
- **Real rendered previews and examples** — `examples/colour_spectral.सूत्र`
  and `examples/spectral_scene.सूत्र`, with real outputs
  `docs/assets/screenshots/spectral_colour.png` and
  `docs/assets/screenshots/spectral_scene.png` (3,164 triangles, 2×2
  supersampling, shadow maps, ACES tone mapping). Integrated into the README,
  colour/scene documentation and Wiki Graphics page.
- **Research references** — Wyman et al. (2013), Planck (1901), Kubelka & Munk
  (1931), Duncan (1940), Cook & Torrance (1982), Walter et al. (2007), Schlick
  (1994), McCamy (1992), CIE 018:2019 added to `research/references.bib` with
  notes on what is and is not redistributed.

### Remaining boundaries

- The renderer is still CPU-only: no UV image textures, image-based lighting,
  ray tracing, GPU 3-D, skeletal animation or glTF. Shadows cover a 100-degree
  cone per light. The renderer shades with RGB albedos, not per-pixel spectra.
- This checkpoint predated the native self-compiling subset. No GitHub release, Wiki publish or Vercel deployment was
  performed in this increment.

## Earlier Fledgling development release — 2026-12-15

Evidence-tracked evolution milestone delivered as seven plans: strict-source
mode, artifact signing/encryption, colour-engine expansion, native
conv2d/linear algebra, a differential VM-vs-native benchmark, seven-stage
pipeline chaining, and the website playground route. Every item is verified
by the in-repo test suite (**788 tests**) or by checked-in evidence files.
The language subset stays `0.4` (spec amendments are additive).

### Added

- **Strict source mode** — `--strict-source` on `check`/`run`/`build`/`lint`
  rejects Latin identifiers and ASCII digits in code (PE1101/PE1104) and
  non-NFC input (PE1105); mixed-script/confusable rejection (PE1102/PE1103)
  is always on. The default mode stays lenient. 23 tests,
  `tests/compiler/test_strict_source.py`.
- **Signed and encrypted artifacts** — `.बीज` container v2
  (`magic8 | u16 ver | u16 flags | u32 len | payload | sha256 | trailer`)
  with Ed25519 signatures (`PKSIG1` trailer, PE5010–PE5012) and optional
  ChaCha20-Poly1305 payload encryption under an HKDF passphrase key;
  `peacock keygen`, `build --sign|--encrypt|--passphrase-env`,
  `run --trust-root`. Format v1 and unsigned builds stay byte-identical.
  46 tests; SECURITY.md threat model updated. **Experimental — no claim of
  production-grade cryptography without independent review.**
- **Colour engine expansion** — CAT02 chromatic adaptation (7 standard
  whites; 36 colour-science reference rows to ~3e-8), ACES and Reinhard
  tone mapping (≤5e-9 vs rational reference), CIEDE2000 (3.6e-7), wide
  gamuts (Display-P3/Rec.2020, round-trips ≤1e-6) and the exact-inverse
  XYZ matrix fix; natives `colour.adapt` / `colour.tone_map`. 27 tests
  with references generated from colour-science 0.4.7.
- **Native conv2d and linear algebra** — `nn.conv2d` (NCHW×OIHW,
  stride/zero-padding, reverse-mode gradients; finite-difference check
  4.1e-09) and `nn.solve`/`lu_decomposition` (partial pivoting; 4×4 solve
  2.0e-15 vs exact rational reference, PA=LU 4.4e-16, singular matrices
  raise PE6001). SPECIFICATION §8.9 rows; source names
  `तन्त्रजाल.संवहनद्विक`/`तन्त्रजाल.समाधाय`;16 tests; no NumPy/PyTorch
  import anywhere under `peacock/`.
- **Differential benchmark** — `benchmarks/differential.py` runs one
  checksum kernel under the VM and under `peacock native`, fails on any
  stdout divergence, and records compiler/flags/hardware/samples in
  `benchmarks/differential-vm-native.json`. Reference machine: VM
  2074.5 ms vs native 54.9 ms (**37.8×**), byte-identical stdout. 3 tests.
- **Pipeline chaining (`--pipeline`)** — `peacock.tools.bootstrap
  --pipeline` executes the seven PEACOCK-written kernel stages (tokenizer,
  parser, type model, IR, bytecode, optimizer, VM) on hello/xor/tour,
  serializes the chain-verified image to `.बीজ`, runs it under the Python
  VM and proves **byte-identical stdout and artifact bytes** against the
  Python-compiled reference, recording SHA-256 digests in
  `build/bootstrap/pipeline-parity.json`. New
  `peacock/compiler/selfhost_parser.py` bridges: kernel `lex` token-stream
  parity and kernel `parse_program` canonical-AST parity via a span-based
  renderer (raw-lexeme recovery for internalised identifiers). 5 tests.
  The stage-1/2 self-compilation fixed point remains out of scope.
- **Playground route** — the PEACOCK-authored site grows a 13th route
  `playground.html` that links and embeds the Pyodide browser runner plus a
  three-step Sanskrit quick-tour; the export documents the binary copy
  step for `dist/playground/`. All 13 routes and runner assets verified
  HTTP 200 on the local export server.

### Changed

- Website export emits 13 pages (Playground joins the navigation); route
  counts and `test_website.py` updated (4/4 green).
- `bootstrap.py` docstring and `docs/compiler/bootstrap.md` document the
  new Stage 6a (`--pipeline`) alongside the retained tag-chain/hash gate
  for 60K-class selfhost sources.

### Security

- Artifact container v2 signs and optionally encrypts payloads; AAD is the
  16-byte header, the key is `hkdf(passphrase, "peacock-artifact-v1",
  "chacha20-poly1305 artifact key")`, the nonce is
  `sha256("peacock-artifact-nonce-v1" + payload)[:12]`. Tampering is
  rejected with dedicated diagnostics. See SECURITY.md for the threat
  model and its explicit limits.

### Not changed

- Language version remains **0.4** (`LANGUAGE_VERSION` is independent of
  the toolchain version); SPECIFICATION amendments are additive.
- Full stage-1/stage-2 self-hosting fixed point: still **partial**.
- Vercel deployment: attempted and denied (token scope) — no deployment
  is claimed; see docs/implementation-matrix.md §11.

## Earlier Fledgling baseline — 2026-12-15

First published release. Everything below is verified by the in-repo test
suite (668 tests) or by checked-in evidence files.

### Added

- **Language (0.4 subset)** — Devanagari keywords/identifiers, `प्रकरण` modules,
  `कार्य` functions, `संघटन` structs, generics (`सूची<T>`, `आयाम<T, shape>`),
  `यत्न/गृह्ण` error handling, `निश्चिनु` assertions, ranges and loops
  ([SPECIFICATION.md](SPECIFICATION.md)).
- **Compiler** — Unicode lexer, recursive-descent parser, type checker, PIR
  lowering, `.बीज` bytecode images with an independent verifier; `check`,
  `tokens`, `ast`, `disasm` CLI surfaces.
- **Runtime** — verified VM (~2.7M steps/s on the reference machine),
  capability sandbox with explicit grants (`गणना`, `सञ्चय`, `दृश्य`, `सञ्जाल`).
- **AI engine** — f32 tensor engine with broadcasting and reverse-mode autodiff,
  MLP training (`train_xor_100_epochs` → accuracy 1.0), attention/transformer
  stack (multi-head, residual, LayerNorm, feed-forward; causal/cross/decoder
  variants), model serialisation.
- **Graphics** — OKLab/CIEDE2000 perceptual colour with gamut mapping,
  anti-aliased CPU rasteriser with PNG encode, retained UI builder with HTML
  export and accessibility audit, CPU 3D scenes with depth buffering, motion
  (easing/springs/timelines), `present` frame pipelines.
- **Sanskrit tooling** — `व्याकरण` CLI with pratyāhāra/sandhi engine (20
  executable rules over the 3983-sūtra corpus), colour lab, `fmt`, `lint`,
  `doc`, `package` tooling.
- **AI agents** — deterministic planners and schema-checked LLM/tool agents
  (bounded, offline-testable).
- **Evidence tooling** — `bench` (JSON reports under `benchmarks/`), `fuzz`
  (crash harness), `audit`, full `test` runner.
- **Examples** — 21 canonical `.सूत्र` programs (hello, tour, xor, tensors,
  transformer, vyakarana, aurora, scene3d, ui, present, …).
- **Website** — PEACOCK-authored 12-route static site source (`website/`).

### Documentation

- In-repo docs index ([docs/README.md](docs/README.md)) covering compiler,
  language, runtime, security, platforms, native, CLI.
- Honest status/roadmap/audit ([STATUS.md](STATUS.md), [ROADMAP.md](ROADMAP.md),
  [AUDIT.md](AUDIT.md)) and ADRs under `research/`.
- This repository's GitHub Wiki (multi-page: tutorials → reference →
  troubleshooting).

### Verification (2026-12-15)

- `./bin/peacock test` → **668 tests OK** (2 environment-gated skips).
- `./bin/peacock fuzz --iterations 200 --seed 1` → 0 crashes across
  lexer/parser/artifact/model.
- All 21 examples pass `./bin/peacock check`.
- Benchmark report: [`benchmarks/reference-machine.json`](benchmarks/reference-machine.json).

### Known limitations

- Not self-hosting yet (Python bootstrap; `selfhost/` kernels in progress).
- Roadmap phases 5–9 and 11 partial.
- OpenCL parity and X11 tests skip in headless environments.
- No PyPI publication yet — install from GitHub.

[Earlier Fledgling baseline]: https://github.com/Raghav549/Peacock/releases
