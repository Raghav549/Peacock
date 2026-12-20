# Roadmap & Status

[Home](Home.md) · [Contributing](Contributing.md) · [Troubleshooting](Troubleshooting.md)

Authoritative, living documents:
[`STATUS.md`](https://github.com/Raghav549/Peacock/blob/main/STATUS.md) ·
[`ROADMAP.md`](https://github.com/Raghav549/Peacock/blob/main/ROADMAP.md) ·
[`AUDIT.md`](https://github.com/Raghav549/Peacock/blob/main/AUDIT.md) ·
[`CHANGELOG.md`](https://github.com/Raghav549/Peacock/blob/main/CHANGELOG.md)

## Where we are — v0.5.0 "Fledgling" (2026-12-15)

### ✅ Verified working

| Area | Evidence |
| --- | --- |
| Language 0.4 subset | all 21 examples pass `check` |
| Compiler → `.बीज` | verifier + `disasm` + SHA-256 images |
| Runtime VM | 2,746,295 steps/s (reference machine) |
| Capability sandbox | 3-layer enforcement, `audit` reports |
| Tensors + autodiff | closed-form gradient match: **0.0** |
| Training | XOR → accuracy **1.0**, loss 0.0013 |
| Transformers | causal/cross/decoder — 18 attention tests |
| Graphics | aurora PNG, 588-tri 3D, UI→HTML, motion frames |
| Sanskrit grammar | 3,983 sūtras, 20 executable sandhi rules |
| Test suite | **814 tests OK** (2 env-gated skips), 253.9 s on the 2026-12-20 cloud check |
| Artifact security | `.बीज` v2 sign/encrypt, RFC vectors, 46 tests (experimental) |
| Colour engine | CAT02/ACES/Reinhard/ΔE2000 pinned to colour-science 0.4.7 |
| Native math | `nn.conv2d` FD <1e-6, `nn.solve` exact-rational ≤1e-4, 16 tests |
| Pipeline chaining | `--pipeline` 7 kernel stages, byte-identical `.बीज` + stdout |
| Website | 13 routes incl. Playground; all HTTP 200 locally |
| Fuzzing | 200×4 targets, **0 crashes** (seed 1) |

### ⚠️ Partial or not yet done (honest list)

- **Not self-hosting** — Python remains authoritative; `selfhost/` kernels reach
  pipeline-digest parity for covered stages; decoder/cross/causal DSL is
  Python-authoritative until selfhost IR catches up.
- Roadmap **phases 5–9 and 11 partial**; some features are stubs.
- OpenCL parity & X11 tests skip on headless machines.
- Full executable Pāṇinian grammar beyond 20 sandhi rules — roadmap work.
- GitHub Linguist recognition — submission **prepared** (`linguist/`), not accepted.
- Native AOT covers a documented **subset** (`docs/native.md`).
- No PyPI publication yet — install from GitHub.

## What's next (from ROADMAP.md)

1. **Self-hosting migration** — replace Python front-end stages with PEACOCK
   kernels; parity harness in `selfhost/`, `--semantic-shadow` already bridges
   type checking into the VM.
2. **Linguist upstreaming** — land `.सूत्र`/`.बीज` recognition on GitHub.
3. **Editor support** — VS Code grammar exists; more editors.
4. **Native shells & packaging** — widen the verified AOT subset.
5. **v0.5 language surface** — close spec gaps listed in AUDIT.md.

## Release history

See [CHANGELOG.md](https://github.com/Raghav549/Peacock/blob/main/CHANGELOG.md) and
[Releases](https://github.com/Raghav549/Peacock/releases). Current:
**[v0.5.0 "Fledgling"](https://github.com/Raghav549/Peacock/releases/tag/v0.5.0)** ·
[**v0.4.0 "Fledgling"**](https://github.com/Raghav549/Peacock/releases/tag/v0.4.0).

**Home:** [Welcome to PEACOCK](Home.md)
