<p align="center">
  <img src="assets/peacock-256.png" width="112" alt="PEACOCK logo">
</p>

<h1 align="center">PEACOCK</h1>

<p align="center">
  A Sanskrit-native programming language whose compiler, VM, CLI and
  standard library are written in PEACOCK itself — self-hosting down to a
  byte-reproducible native seed.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/toolchain-0.17.0-2ea44f" alt="Toolchain version 0.17.0">
  <img src="https://img.shields.io/badge/language-0.4-blue" alt="Language version 0.4">
  <img src="https://img.shields.io/badge/source-.%E0%A4%B8%E0%A5%82%E0%A4%A4%E0%A5%8D%E0%A4%B0-orange" alt=".सूत्र sources">
  <img src="https://img.shields.io/badge/license-PEACOCK%20Public%201.0-lightgrey" alt="PEACOCK Public License 1.0">
  <img src="https://img.shields.io/github/v/release/Raghav549/Peacock?label=latest%20release" alt="Latest GitHub release">
</p>

PEACOCK programs are written in Sanskrit with Devanagari numerals
(`.सूत्र` sources, `.बीज` sealed artifacts, `.pkb` bytecode). The toolchain
is *native*: सङ्कलक (the compiler) compiles PEACOCK to standalone
executables, the मयूर VM runs bytecode, and the `peacock` CLI that drives
both is itself a PEACOCK program. A tiny checked-in seed compiler
bootstraps the first build; from then on the compiler rebuilds itself at a
verified fixed point — no Python, no C compiler in the loop.

**Current release: PEACOCK 0.17.0** (language specification 0.4).
See the [changelog](CHANGELOG.md), [release notes](docs/preview.md) and the
[Wiki](https://github.com/Raghav549/Peacock/wiki) for the full picture.

---

## Visual showcase — rendered by PEACOCK itself

Every image below was produced on 2026-12-28 by running PEACOCK programs
from [`examples/showcase/`](examples/showcase/) with the checked-in seed
compiler. No external renderer, compositor or image editor touched the
pixels (only lossless size optimisation for the web). Reproduction commands
are in [`docs/showcase.md`](docs/showcase.md).

| 3D still life — torus, sphere, checker cube, shadow rays (`peacock3d-gallery.सूत्र`, 10,428 triangles) | Lunar aurora — 2D canvas gradients, glow, stars (`demo_art.सूत्र`) |
|---|---|
| ![PEACOCK 3D still life: gold torus, teal sphere and orange checker cube on green terrain](docs/assets/showcase/peacock3d-gallery.png) | ![PEACOCK 2D aurora scene with crescent moon](docs/assets/showcase/demo-art.png) |

| Orbital studio — sphere, two torus rings, checker pedestal (`demo_3d.सूत्र`, 4,236 triangles) | The Mandelbrot set, computed per-pixel in PEACOCK (`mandelbrot.सूत्र`, 345,600 pixels) |
|---|---|
| ![PEACOCK orbital studio render](docs/assets/showcase/orbital-studio.png) | ![Mandelbrot set computed by a PEACOCK program](docs/assets/showcase/mandelbrot.png) |

| First-light primitives — cube and sphere (`scene3d.सूत्र`, 588 triangles) | Terminal session — version, compiler tokens, signing, Devanagari Fibonacci, SHA-256 + Ed25519 |
|---|---|
| ![PEACOCK cube and sphere render](docs/assets/showcase/scene3d.png) | ![Captured PEACOCK terminal output](docs/assets/showcase/terminal.txt) |

The [full gallery](docs/gallery.md) records older evidence as history;
[v0.17.0 assets](docs/assets/showcase/) supersede the retired pre-0.17
screenshots.

---

## Quick start

Build the native toolchain from the checked-in seed (Linux x86-64):

```bash
make -f bootstrap/Makefile tools     # builds build/native/{sankalak,peacockvm,peacock}
./bin/peacock version                # PEACOCK AI 0.17.0 (native toolchain)
./bin/peacock run examples/hello.सूत्र
# Hello from PEACOCK
./bin/peacock test                   # full native regression suite
```

Hello world in PEACOCK — grammatically ordinary Sanskrit, Devanagari
numerals where numbers appear:

```peacock
// The smallest PEACOCK program.
प्रकरण अभिवादनम्

कार्य मुख्य() -> एकक {
    मुद्रय("Hello from PEACOCK");
}
```

Compile to a standalone native executable, sign a bytecode artifact with a
fresh Ed25519 key, or ask the compiler to show its own tokens:

```bash
./bin/peacock native examples/hello.सूत्र -o hello
./bin/peacock keygen demo.key                 # mode-0600 keyfile
./bin/peacock build examples/hello.सूत्र -o hello.pkb --sign demo.key
./bin/peacock tokens examples/hello.सूत्र      # lexer trace with spans
```

Release archives (Linux x64, Windows x64, macOS ARM64) with JSON manifests
and `SHA256SUMS` are attached to the
[v0.17.0 GitHub Release](https://github.com/Raghav549/Peacock/releases/tag/v0.17.0).
Verify the checksums before extracting; archives are unsigned — run them
only with programs you trust (see [SECURITY.md](SECURITY.md)).

---

## Why PEACOCK is unusual

- **A whole toolchain in one young language.** Lexer, parser, type rules,
  code generators for six targets, a bytecode VM, a package driver, an
  assistant trainer and the release tooling are PEACOCK sources under
  `सङ्कलक/`, `tools/` and `bootstrap/portable/`.
- **Self-hosting with a fixed point.** The checked-in seed
  (`bootstrap/native/sankalak-linux-x86_64.gz`, SHA-256
  `2a3b8373…89ac`) compiles the compiler sources to a 5,025,684-byte
  binary that is byte-identical to compiling those sources with itself.
  CI fails if the seed drifts from the sources.
- **Python retired, on purpose.** The original Python reference
  implementation was deleted in the native migration (slice 22,
  `4ec7c4c`); what remains Python is only two evidence utilities under
  `tools/evidence/`. The migration ledger is
  [`research/native-migration-matrix.md`](research/native-migration-matrix.md).
- **Sanskrit as executable structure, not decoration.** Grammar rules of
  the language are data-driven (`peacock/vyakarana/`), Devanagari numerals
  are first-class literals, and the 2,185-symbol mathematical registry
  (`peacock/math/data/symbols.json`) names classical results in Sanskrit.
- **Honest boundaries.** Unsupported constructs fail explicitly
  (`commands not yet ported fail explicitly`); cryptography is experimental
  and unaudited (see below); platform claims cite the exact CI run that
  verified them.

The research behind these claims — including the incidents that produced
them — is recorded in [`DISCOVERIES.md`](DISCOVERIES.md); the full
commit-by-commit story is in [`docs/development-history.md`](docs/development-history.md).

---

## Distinctive engineering achievements (verified)

1. **Linux AArch64 brought from hang to green by audit, not trial and
   error.** Four hand-audited syscall-lowering defects were isolated and
   fixed in sequence — ppoll timespec pointer (slice 58), getcwd number
   79≠17 (60), dup2→dup3 number 24 (61), and an EINVAL fchmodat lowering
   reverted after kernel-level proof it was a no-op (62). Result: the
   six-target matrix run `52251193755` went green on Ubuntu cross-build,
   Linux x86-64, Linux AArch64, Windows x86-64 and Windows ARM64.
2. **A compiler that reproduces itself.** Fixed-point seed regeneration,
   six-target cross-compilation (ELF/PE/Mach-O) with header inspection,
   and a foreign-code guard in CI.
3. **1,327 native commands.** 174 original natives plus 1,153 expanded
   Sanskrit math/logic commands (primes, factorials, unit fractions,
   radicals, truth functions) resolved natively at compile time; the
   catalog regenerates byte-identically from `tools/generate_command_catalog.सूत्र`.
4. **Differential parity as a gate.** 452 differential cases compare VM
   and native AOT behaviour; thousands of integer/serialization
   round-trips and 111 cryptographic known-answer tests (FIPS 180-4,
   RFC 4231/5869/7748/7914/8032/8439) run in `./bin/peacock test`.
5. **A self-describing assistant.** `assistant/model.tsv` (176 tracked
   `.सूत्र` files, 93,201 frequency entries) is retrained by the suite
   itself and must reproduce byte-for-byte — editing any tracked source
   without retraining fails the build.
6. **Graphics with no external engine.** A software rasteriser in
   PEACOCK: perspective projection, z-buffer, point-light shading with
   blackbody temperatures, shadow rays, materials, ACES tone mapping and
   PNG encoding. The showcase above is its output.
7. **Native cryptography, labelled honestly.** SHA-256/HMAC/HKDF,
   ChaCha20-Poly1305, X25519 and Ed25519 implemented in PEACOCK and
   gated by known-answer tests. This is **experimental, unaudited**
   cryptography — not production-ready (see [SECURITY.md](SECURITY.md)).

---

## Architecture

```mermaid
flowchart LR
    src[.सूत्र source] --> lex[Lexer<br/>सङ्कलक/शब्दच्छेद.सूत्र]
    lex --> parse[Parser + grammar rules<br/>व्याकरण data]
    parse --> chk[Checker]
    chk -->|bytecode| pkb[.pkb PKB 1]
    chk -->|AOT| codegen[Code generators<br/>x86-64 · AArch64 · PE · Mach-O]
    pkb --> vm[मयूर VM]
    codegen --> exe[standalone executable]
    cli[peacock CLI<br/>tools/peacock.सूत्र] --> lex
    cli --> vm
    cli --> codegen
    seed[checked-in seed compiler] -. bootstrap .-> cli
    seed -. fixed point .-> codegen
```

The pipeline, runtime, profiles and their boundaries are documented in
[ARCHITECTURE.md](ARCHITECTURE.md), [SPECIFICATION.md](SPECIFICATION.md)
(language 0.4) and [`docs/sankalak.md`](docs/sankalak.md).

## Commands at a glance

```
run · check · build · native · disasm · tokens · ast · test · fmt · lint
keygen · package · install · update · train · infer · agent · scene
colour · व्याकरण · new · init · version
```

`./bin/peacock --help` is authoritative. The generated command catalog
(1,327 entries) lives in [`research/commands.md`](research/commands.md);
the math registry in [`research/symbols.md`](research/symbols.md) and
[`docs/mathematics.md`](docs/mathematics.md).

## Performance evidence

The checked-in differential benchmark (commit `0b8d8d6`, raw JSON in
[`benchmarks/`](benchmarks/), write-up in
[`docs/benchmarks/differential.md`](docs/benchmarks/differential.md))
measured a 7.4173 s VM median against a 0.2513 s native median — 29.5× —
on one integer workload with identical checksum output (40354591),
excluding compilation. It is a historical, single-workload measurement,
not a standing claim; re-measure on your own workload before quoting it.

## Platform support

| Target | Compiler output | Native execution evidence |
|---|---|---|
| Linux x86-64 | ✓ | ✓ full suite green (run `52251193755`, 2026-12-28) |
| Linux AArch64 | ✓ | ✓ full suite green (same run) |
| Windows x86-64 | ✓ PE | ✓ full suite green (same run) |
| Windows ARM64 | ✓ PE | ✓ full suite green (same run) |
| macOS ARM64 | ✓ Mach-O cross-build | Cross-build inspected; execution re-verification pending |
| macOS x86-64 | ✓ Mach-O cross-build | Cross-build inspected; execution re-verification pending |

macOS execute evidence is marked *pending*, not claimed: in run
`52251193755` both macOS jobs were cancelled before a verdict (one
infra-side, one after exceeding ten minutes in progress). The Darwin
code paths were not changed by the fixes above; the next complete matrix
run will settle them.

## Documentation

| Document | Contents |
|---|---|
| [Wiki](https://github.com/Raghav549/Peacock/wiki) | Tutorials, language and compiler guides, showcase, history |
| [SPECIFICATION.md](SPECIFICATION.md) | Language 0.4 definition and implementation profiles |
| [STATUS.md](STATUS.md) | Verified current status per profile |
| [SECURITY.md](SECURITY.md) | Threat model, crypto limits, reporting |
| [CHANGELOG.md](CHANGELOG.md) | Release-by-release history |
| [DISCOVERIES.md](DISCOVERIES.md) | Verified unusual findings and incidents |
| [docs/development-history.md](docs/development-history.md) | 333-commit history, 2026-10-17 → 0.17.0 |
| [docs/showcase.md](docs/showcase.md) | How every showcase image was produced |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Building, testing, seed discipline |

## Development

```bash
make -f bootstrap/Makefile tools   # native toolchain from seed
./bin/peacock test                 # full regression suite (~5 min)
```

Contributions must keep the seed at its fixed point, retrain
`assistant/model.tsv` after touching tracked `.सूत्र` files, and keep the
foreign-code guard green. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Known limitations

- Native `run` forwards program arguments after `--` for `.सूत्र` sources
  through the AOT backend. Other artifact types remain unsupported;
  programs that need host runtime flags (e.g. `--output`) should still be
  run as native executables. See [`docs/showcase.md`](docs/showcase.md).
- The native profiles accept a subset of the reference language
  (explicit differences in [`docs/sankalak.md`](docs/sankalak.md));
  rejecting a construct in a subset profile does not change the language.
- Cryptography is experimental and has **not** been independently
  audited. Do not use it to protect real secrets.
- Release archives are unsigned; verify `SHA256SUMS` and run only trusted
  programs.

## License

PEACOCK Public License 1.0 — see [LICENSE](LICENSE) (formatted copy:
[LICENSE.md](LICENSE.md)). The licence is custom (`LicenseRef-PEACOCK-Public-1.0`),
not an OSI-approved licence and not an SPDX-registered identifier; its
terms are preserved unchanged by the 0.17.0 documentation refresh.
Third-party notices are in [`licenses/`](licenses/) and
[DEPENDENCIES.md](DEPENDENCIES.md).

---

*PEACOCK 0.17.0 — toolchain audited, documented and released 2026-12-28.
Every claim on this page traces to a commit, a CI run, or a production in
`examples/showcase/`.*
