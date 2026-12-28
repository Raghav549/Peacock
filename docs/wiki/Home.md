# Welcome to PEACOCK

![PEACOCK coral-pink pixel-tail logo](../../assets/peacock-coral.png)

PEACOCK provides three distinct execution paths: the Python reference toolchain, the cross-platform C-backed bootstrap VM, and the standalone Linux x86-64 compiler. The [execution profiles](Runtime.md) distinguish these; support in one does not guarantee support in another.

**PEACOCK** is an AI-native programming language with **Sanskrit source syntax**
(`.सूत्र`), a verified bytecode compiler (`.बीज`), a capability-sandboxed VM, its own
tensor/autodiff/transformer engine, and a CPU graphics stack. The reference CLI requires Python 3.11+ and its standard library. Native builds, editor tools and optional training have [separate dependencies](../../DEPENDENCIES.md).

> **Status:** toolchain 0.17.0, language 0.4. The current release is **`v0.17.0`**; see [Release History](Release-History.md) for published assets. The native toolchain carries a 2,185-symbol Sanskrit math registry (JSON data with native parity coverage) and 1,327 native commands (174 original + 1,153 expanded). The [native subset](../../bootstrap/README.md) compiles itself and [सङ्कलक](../sankalak.md) rebuilds standalone on Linux x86-64 and emits Linux AArch64 binaries (`--target linux-aarch64`; native execution verified green in the six-target CI matrix) with the original 174 natives and the 1,153 expanded commands; the 2,185-symbol registry remains Python-authoritative, with native JSON parity coverage. See [Roadmap & Status](Roadmap-and-Status.md).

**License:** [PEACOCK Public License 1.0](../../LICENSE.md), custom license framework; [legacy and third-party notices](../../licenses/README.md) preserved.

## Reference guides

[Mathematics](../mathematics.md) · [Historical sources](../../research/primary-texts.md) · [Command registry](../../research/commands.md) · [Native compiler](../sankalak.md) · [Release history](../../CHANGELOG.md)

## Quick start

```bash
git clone https://github.com/Raghav549/Peacock.git && cd Peacock
./bin/peacock version
./bin/peacock run examples/hello.सूत्र        # Hello from PEACOCK
./bin/peacock run examples/xor.सूत्र --grant गणना  # trains to accuracy 1.0
./bin/peacock test                            # full regression suite
```

## 📚 Wiki navigation

### Learn
| Page | Covers |
| --- | --- |
| [Getting Started](Getting-Started.md) | Installation, first program, examples, grants |
| [Language Syntax](Language-Syntax.md) | Types, declarations, control flow, generics, errors |
| [Sanskrit Grammar](Sanskrit-Grammar.md) | Vocabulary, Unicode rules, व्याकरण engine, boundaries |
| [Tutorials](Tutorials.md) | Tour, XOR net, tensors, aurora, 3D, UI |
| [Mathematics](Mathematics.md) | Historical algorithms, executable symbols and source provenance |
| [Standard Library](Standard-Library.md) | Command registry and reference/native boundaries |

### Build
| Page | Covers |
| --- | --- |
| [Compiler](Compiler.md) | Lexer → parser → types → PIR → `.बीज`, verifier, optimiser |
| [Runtime](Runtime.md) | VM frames, values, faults, budgets, determinism |
| [AI Engine](AI-Engine.md) | Tensors, autodiff, training, model format |
| [Transformers](Transformers.md) | Attention, multi-head, blocks, causal/cross/decoder |
| [Graphics](Graphics.md) | Colour science, rasteriser, UI, 3D, motion |
| [CLI Reference](CLI-Reference.md) | Every command, grants, exit codes |
| [API Reference](API-Reference.md) | Python embedding surface |
| [Application Development](Application-Development.md) | Modular applications, HTML export and host boundaries |

### Ship
| Page | Covers |
| --- | --- |
| [Security](Security.md) | Capability model, sandbox, threat model |
| [Contributing](Contributing.md) | Evidence-first workflow, tests, design issues |
| [Troubleshooting](Troubleshooting.md) | Common errors, fixes, FAQ |
| [Roadmap & Status](Roadmap-and-Status.md) | Verified results, limits and next milestones |
| [FAQ](FAQ.md) | Versions, dependencies, trust boundaries |
| [Release History](Release-History.md) | Version history and downloadable archives |

## 🖼️ See it running

Real captured output lives in the [Visual Showcase](Showcase.md). The 0.17.0 showcase renders below were produced by PEACOCK programs on 2026-12-28 (10,428 / 4,236 / 588 triangles; 2D aurora; a 345,600-pixel Mandelbrot set) — procedural CPU scenes, not photographs. The [captured terminal session](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/terminal.txt) shows version, tokens, signing, Devanagari Fibonacci and SHA-256/Ed25519 from the current checkout; earlier screenshots remain historical evidence in git history.

![PEACOCK 0.17.0 still life: gold torus, teal sphere, orange checker cube](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/peacock3d-gallery.png)

The 13-page static export is regenerated and source-level route checks are tested. The historical browser captures are in the [gallery](../gallery.md).

## 🔗 Elsewhere

- [Repository](https://github.com/Raghav549/Peacock) ·
  [Releases](https://github.com/Raghav549/Peacock/releases) ·
  [Issue tracker](https://github.com/Raghav549/Peacock/issues) ·
  [Documentation index](https://github.com/Raghav549/Peacock/blob/main/docs/README.md)
