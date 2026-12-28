# Dependencies and bootstrap boundary

The Python reference installation has no third-party runtime requirements. An OpenCL loader may be present with zero platforms. The CPU backend remains usable in that case. Native release builds need Python, Node and a host compiler. See the [generated inventory](research/independence-audit.md) for optional training imports.

## Choosing a build

Running the reference CLI requires Python. Rebuilding the C-backed portable native profile requires a C compiler with GNU extensions and 128-bit integers; the Windows build uses PowerShell 7 and Zig. See the [native guide](bootstrap/README.md) for the Make targets and separate reference regeneration steps.

The independent Linux x86-64 [सङ्कलक](docs/sankalak.md) build uses a checked-in compressed native seed and Bash, gzip and coreutils, with no C compiler or Python. Starting from the C seed is optional and must reproduce the same bytes. Windows/macOS do not yet have this standalone compiler profile. The packaged portable preview is a different C-backed executable; installing Python, Node or an external compiler is unnecessary for running its supported examples.

Status audited 2026-12-23 by `tools/independence_audit.सूत्र` (results in
[research/independence-audit.md](research/independence-audit.md)); earlier
detailed audit 2026-10-22. This file distinguishes dependencies needed to build
or run the current implementation from tools required only for optional
platform work. No external service or paid compute is required for the current
core workflow.

## Core implementation today

| Dependency | Required? | Purpose / policy |
|---|---|---|
| Python 3.11+ | Yes, current toolchain | Temporary bootstrap compiler, CLI, VM, standard library natives, tensor/agent engines, grammar library, frontend and tests. This is a genuine language implementation written in Python, not `.सूत्र` source. |
| Python standard library | Yes | `argparse`, `json`, `hashlib`, `struct`, `zlib`, `http.server`, `unittest`, `math`, `random`, `pathlib`, and related modules. No third-party runtime package is declared. |
| setuptools >= 61 | Build backend | `pyproject.toml` build-system requirement, used when installing a Python package. Running `./bin/peacock` itself uses Python directly. |
| pytest and flake8 | CI only | Reference runtime has no dependency on either; the Python CI workflow explicitly installs both for tests and lint. |

`pyproject.toml` has `dependencies = []`. No NumPy, PyTorch, TensorFlow, LLVM,
React, Flutter, downloaded model or external training dataset is required by the
current core. The attributed Aṣṭādhyāyī sūtra corpus is vendored package data,
not a runtime download; its provenance is recorded under `peacock/vyakarana/data/`.
The 0.17.0 math symbol registry (`peacock/math/data/symbols.json`) is generated
repository data and is shipped through `pyproject.toml` package data; it adds no
dependency. The only third-party Python import found by the audit's AST scan is
`torch` in `assistant/neural.py`, an optional assistant dependency not required
by the core package.

The expanded 1,153-command catalog is computed by the native generator
`tools/generate_command_catalog.सूत्र` (whose `--check` mode gates staleness) and
consumed natively: सङ्कलक resolves all 1,153 expanded commands, and its portable
library (`bootstrap/portable/`) implements the original 174 catalogued natives.
The 2,185-symbol registry remains repository data
(`peacock/math/data/symbols.json`); it is not embedded wholesale in the सङ्कलक
binary or the C VM. The Python toolchain that once dispatched these entries
(`peacock/compiler/builtins.py`, `peacock/runtime/native.py`) was retired with
the language migration and no longer exists in this tree.

## Current migration state

`selfhost/tokenizer.सूत्र` and `selfhost/parser.सूत्र` are executed by the Python
compiler/VM and have parity tests. `selfhost/type_model.सूत्र` adds an executable
PEACOCK-written kernel for type relations, expression result rules and lexical
bindings. The opt-in `compile_source(..., semantic_mode="shadow")` adapter and
`--semantic-shadow` CLI flags derive probes from typed ASTs and compare outcomes
with Python on supported expressions, declarations, scopes, assignments,
user-function signatures/calls, conditions and returns. This is experimental:
Python remains authoritative and there is no switch-over. Diagnostic recovery
parity and several semantic domains remain unimplemented.

`website/site.सूत्र` is a PEACOCK-authored static website exporter verified through
the actual CLI and compiler/VM. It generates twelve HTML routes, CSS and an SVG
asset from one `.सूत्र` compilation unit (there is no user module system yet). Its
browser output uses no JavaScript or external UI framework. The export command
needs a 10,000,000-step VM budget; generated `website/dist/` is ignored. Tests
check routes, links, semantic/accessibility markers, source examples and CSS;
there is no browser screenshot suite. The following remain Python bootstrap
implementations:

- production lexer/parser/AST/diagnostics and parser recovery;
- semantic analysis, name resolution and the production type model;
- IR construction, verification, optimization, bytecode emission and artifact handling;
- VM, host policy, native dispatch and standard-library implementation;
- tensor/autodiff/training/serialization, bounded-agent and grammar libraries;
- colour, 2-D/CPU-3-D, retained-UI and platform libraries;
- CLI, packaging and test runner.

Migration policy: add a `.सूत्र` implementation behind a stable contract, build a
corpus of positive/negative cases, compare against the Python oracle, add runtime
and resource-limit coverage, then switch callers only after parity is measured.
Retain the Python implementation as an oracle until reproducible bootstrap/fixed
point criteria are met. Do not label components self-hosted merely because a
`.सूत्र` prototype exists.

## Native compiler boundary (सङ्कलक)

- Evidence tools under `tools/evidence/` need Python 3 with `unicorn`, `capstone` and
  `cryptography`. Fixture generators under `tests/fixtures/` need Python 3, and the
  cryptography one needs `cryptography`. Neither is used by the build or by
  `tests/native/run.सूत्र`; the generated fixtures are checked in.
- The native library `गूढलेख`, the `.बीज` container `बीजकोश`, `सूक्ष्माङ्क`, and the tools
  `kunchika` and `beej` are PEACOCK source compiled by `सङ्कलक`. They use the bitwise and
  modular operator words, which the Python reference and the C VM do not implement.
- Rebuilding the self-hosted compiler and its static Linux x86-64 executables uses the checked-in
  native seed `bootstrap/native/sankalak-linux-x86_64.gz` with bash, gzip and coreutils. The
  resulting binaries need no C compiler, Python, libc, assembler or dynamic loader. On
  2026-12-23 in WSL, `tools/native-compiler.sh build/sankalak` reached a byte-identical fixed
  point of 2,669,720 bytes.
- The Python 3.11+ reference toolchain is still required for the CLI, tests, grammar/Unicode
  table generation and reference semantics. A C compiler is optional and needed only for the
  `--c-seed` cross-check, C VM tests and C AOT workflows; this Windows/WSL environment has no
  `cc`, so those tests are skipped here while compiled programs were exercised directly.
- Compiled programs support an opt-in run-time capability sandbox (`--sandbox`/`नियन्त्रित`,
  `--grant`/`अनुज्ञा`, `--root`/`मूलपथ`); without those flags they remain unrestricted for
  backwards compatibility. The remaining platform/signature differences are tracked in
  [docs/sankalak.md](docs/sankalak.md#not-supported-yet).

## Optional platform/tooling dependencies

Optional native/platform workflows have separate tool requirements. Source
presence or a host syntax check is not treated as platform execution:

| Target/workflow | Likely external tooling | Current status |
|---|---|---|
| Static website export | Browser for viewing; optional Python standard-library static HTTP server | Implemented by `website/site.सूत्र` as HTML/CSS/SVG export, with actual CLI integration tests. No browser automation or visual-regression tooling is installed. Not the same as the frame `WebBackend`; no JS or general interactive UI runtime. |
| WebAssembly | WASM assembler/runtime or a PEACOCK-authored emitter and browser ABI | No backend currently exists. Prefer specifying ABI and validating generated artifacts before choosing a tool. |
| Native AOT/desktop shell | C11 compiler and system C/math linker; no Python in the resulting program | Executed on Linux x86-64 for the documented subset, including installed-wheel and shared-library/desktop checks. |
| Native X11 UI | X11 client library and working `DISPLAY` | Dynamically loaded implementation and event-model tests; real-display test skipped here. |
| Android | Android SDK/NDK, Gradle/CMake/JNI, signing/package tools | Activity/JNI/C sources and strict generated-C host checks only; no APK or device validation. |
| iOS | macOS, Xcode, Apple SDKs, signing credentials | SwiftUI/Objective-C/C sources only; unavailable and unbuilt in this Linux environment. |
| OpenCL tensor operations | OpenCL 1.2 platform library and GPU/accelerator driver | Backend and kernels implemented; CPU reference passes, actual OpenCL parity test skipped without a device. CUDA/Metal/Vulkan and GPU rendering are not implemented. |
| VS Code extension | VS Code runtime for manual integration testing; no npm runtime dependency currently required by the grammar files | Package is prepared, not published or editor-integration tested. |
| Linguist contribution | Ruby/Bundler and Linguist's own grammar/sample tools in an upstream checkout | Not run; proposed contribution is not submitted and usage evidence is presently inadequate. |

## Installation and reproducibility

Current direct run: Python 3.11+ and `./bin/peacock <command>`. For package
installation, use `python -m pip install .` in an isolated environment. On
2026-10-22, `pip wheel . --no-deps --no-build-isolation` produced a
An earlier `peacock_ai` wheel containing the native engines, sūtra corpus, literature/
provenance and `peacock/native/runtime.{c,h}`. A temporary `--target`
installation outside the checkout passed `version`, 3,983/4 coverage and native
resource checks. The installed package also compiled `examples/native.सूत्र`
into a standalone executable whose output matched the VM. This validates the
local wheel path, not a published release or every platform. No lockfile is applicable
while runtime dependencies are empty. Platform-specific dependencies must not be
added to the core requirement set unless the implementation genuinely imports
them and has tests/build coverage. For 0.17.0, `pyproject.toml` package data
includes `peacock.math` JSON/Markdown and `examples/math`; no wheel was built in
this environment.

## Dependency reduction milestones

1. Port semantic/type primitives and diagnostics into `.सूत्र`, parity-test, and
   wire them into a compiler path while retaining Python as oracle.
2. Port IR/verification and deterministic bytecode generation; compare artifact
   bytes.
3. Port VM and host ABI with resource/capability parity.
4. Retire Python only after a reproducible fixed-point build and full regression
   suite; keep Python optional as a reference oracle for at least one release.
