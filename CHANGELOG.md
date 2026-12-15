# Changelog

All notable changes to PEACOCK are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
with the project convention that the language version (`0.4`) tracks the
implemented subset of [SPECIFICATION.md](SPECIFICATION.md).

## [0.4.0 "Fledgling"] — 2026-12-15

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

[0.4.0 "Fledgling"]: https://github.com/Raghav549/Peacock/releases/tag/v0.4.0
