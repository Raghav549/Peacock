<p align="center">
  <img src="assets/peacock-coral.png" alt="PEACOCK coral-pink pixel-tail logo" width="200" />
</p>

<h1 align="center">PEACOCK</h1>

<p align="center">
  <b>An AI-native programming language with a Sanskrit heart</b><br/>
  <sub>Tensors · Transformers · Graphics · Capability-secure runtime — written in Sanskrit syntax, compiled to verifiable bytecode</sub>
</p>

<p align="center">
  <a href="https://github.com/Raghav549/Peacock/actions/workflows/native-preview.yml"><img src="https://img.shields.io/github/actions/workflow/status/Raghav549/Peacock/native-preview.yml?branch=main&amp;label=CI&amp;labelColor=b42340&amp;color=b42340" alt="CI: native regression workflow" /></a>
  <img src="https://img.shields.io/badge/version-0.16.0-b42340?labelColor=b42340&amp;logoColor=white" alt="Version 0.16.0" />
  <img src="https://img.shields.io/badge/language-0.4-b42340?labelColor=b42340" alt="Language version 0.4" />
  <img src="https://img.shields.io/badge/toolchain-native-b42340?labelColor=b42340" alt="Native toolchain" />

  <a href="LICENSE.md"><img src="https://img.shields.io/badge/License-PPL%201.0-b42340?labelColor=b42340" alt="PEACOCK Public License 1.0" /></a>
  <a href="https://github.com/Raghav549/Peacock/releases/latest"><img src="https://img.shields.io/github/v/release/Raghav549/Peacock?label=release&amp;labelColor=b42340&amp;color=b42340" alt="Latest release" /></a>
  <a href="https://github.com/Raghav549/Peacock/wiki"><img src="https://img.shields.io/badge/wiki-reference-b42340?labelColor=b42340&amp;logo=github&amp;logoColor=white" alt="Wiki" /></a>
</p>

<p align="center">
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-why-peacock">Why PEACOCK</a> ·
  <a href="#-screenshots">Screenshots</a> ·
  <a href="#-language-tour">Language tour</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-benchmarks">Benchmarks</a> ·
  <a href="#-documentation">Docs</a> ·
  <a href="https://github.com/Raghav549/Peacock/wiki">Wiki</a> ·
  <a href="https://github.com/Raghav549/Peacock/releases/latest">Release</a>
</p>

---

## सङ्कलक: self-hosted native compiler (Linux, Windows and macOS; x86-64 and ARM64)

[सङ्कलक](docs/sankalak.md) is a compiler written in PEACOCK that rebuilds itself byte for byte on Linux x86-64 and emits executables for six targets: Linux, Windows and macOS, each on x86-64 and ARM64 (`--target`). The native regression runner `tests/native/run.सूत्र` passed on hosted hardware for all six (workflow `Native self-hosted`, run 51904912642, commit `436cfdf`). It builds from a native seed without C or Python. It does not cover the whole language, and most of the toolchain around it is still Python; see [what is missing](docs/sankalak.md#not-supported-yet) and the [migration matrix](research/native-migration-matrix.md).

```sh
gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > build/seed && chmod +x build/seed
build/seed tools/native-compiler.सूत्र -o build/native-compiler
build/native-compiler build/sankalak
build/sankalak/sankalak examples/tour.सूत्र -o tour && ./tour
```

## 0.16.0 — Sanskrit mathematics and command expansion

The Python reference toolchain now carries an **executable math symbol registry** of **2,185 unique symbols** (10 Devanagari digits, 297 Āryabhaṭa syllables, 33 Kaṭapayādi consonants, 14 Māheśvara sūtras, 43 row-local pratyāhāras, 8 Piṅgala gaṇas, 10 Āryabhaṭa place names, 166 Bhūtasaṃkhyā words, 256 ternary truth functions and counted conventional families) and an **expanded reference command catalog** of **1,327 commands**: the 174 original entries are preserved and 1,153 distinct commands were added under `अङ्क` (`anka`: indexed primes, factorials, unit fractions, radicals) and `तर्क` (`tarka`: all 256 ternary Boolean truth functions). Every command has a signature, English and Sanskrit documentation, a Sanskrit example and an executable binding. Provenance is explicit: 528 symbols attested in primary texts, 43 labelled modern generalizations, 10 conventional and 1,604 PEACOCK-original; the added commands are labelled conventional. See [mathematics](docs/mathematics.md), [symbols](research/symbols.md), [commands](research/commands.md), the [primary-text ledger](research/primary-texts.md) and the [independence audit](research/independence-audit.md).

**Boundary:** the 2,185-symbol registry remains Python-authoritative, with native PEACOCK `dump-json` output checked byte-for-byte against the Python artifact. The standalone Linux [सङ्कलक](docs/sankalak.md) compiler (x86-64 and AArch64) covers the 174 catalogued natives through its portable PEACOCK library and resolves all 1,153 expanded `अङ्क`/`तर्क` commands natively (only `क्रमगुणन` differs: it returns exact decimal text because the native integer is 64-bit); compiled binaries also add an opt-in run-time capability sandbox (`--sandbox`, `--grant`, `--root`).

**AArch64:** Linux AArch64, Windows ARM64 and macOS ARM64 binaries are executed on hosted ARM64 runners by the `Native self-hosted` workflow (run 51904912642). The earlier Qiling emulation results (24 examples, an older build) are historical and are not the basis of this statement.

## Native downloads and source builds

The [0.16.0 release](https://github.com/Raghav549/Peacock/releases/tag/v0.16.0) provides the source and tested platform packages. See [0.16.0](docs/preview.md) for packaging changes and verification notes, and the [bootstrap guide](bootstrap/README.md) for local builds.

### Earlier native preview

[Train an integer perceptron](docs/direct.md#शिक्षणप्रयोगः) · [Windows execution report](docs/gallery.md) · [Sanskrit role analysis](research/sound-ranges.md#voice-and-case-candidates-in-the-native-vm)

The [experimental direct compiler](docs/direct.md) rebuilds its PKB image in PEACOCK and emits standalone x86-64 programs for Windows and Linux. The standalone profile covers recursive calls, integer arithmetic, short-circuit conditions, bounded integer lists and text output. The compiler itself runs on the C-backed VM.

[Download native releases](https://github.com/Raghav549/Peacock/releases) · [Offline code suggestions, Cursor, Claude and Codex setup](assistant/README.md)

All [24 top-level examples](STATUS.md) have native source and bytecode paths without installing Python, PyTorch or Node. Graphics use headless outputs, the agent uses offline sūtra lookup, and the HTTP server requires an explicit loopback flag. See [example commands and limits](bootstrap/README.md#running-the-24-examples) for the required flags. Use the [Sanskrit command guide](bootstrap/README.md) for direct file execution, module discovery and formatting.

```sh
./peacockvm examples/modules/main.सूत्र
./peacockvm परीक्षस्व examples/transformer_demo.सूत्र
./peacockvm निरीक्षस्व examples/hello.सूत्र
./peacockvm पदसीमा 1000000000 examples/spiral.सूत्र
```

Try `./peacockvm --run < xor.pkb` after extracting the archive on Linux or macOS. The two-class model trains locally. PEACOCK now handles bytecode linking and the execution loop. A C backend still executes value operations and provides host services.

The portable library now includes rectangular matrix multiplication, masked attention and depth-tested triangles. The native VM can rebuild the compiler bytecode using compiler.pkb. The runtime still uses C and the full reference toolchain still uses Python. A small trained transformer ranks lines from the project corpus. The native peacock-sahayak assistant (including its MCP mode) and local inference run without Node.js or Python. Semicolon repairs use separate rules.

## 🦚 What is PEACOCK?

PEACOCK is a statically-checked, **AI-native programming language** whose source is written
in **Sanskrit** (`.सूत्र` files), compiled to a verified bytecode artifact (`.बीज`), and executed
by a capability-sandboxed virtual machine. It ships with its own **tensor engine,
autodiff, neural-network trainer and transformer/attention implementation**, plus a
**CPU graphics stack** — perceptual colour, anti-aliased rasteriser, retained UI,
3D scenes and motion — all driven from the same language.

The [native compiler](bootstrap/README.md) compiles itself from a checked-in C seed without Python. It builds all ten selfhost kernels. For the full language, use the reference CLI on Python 3.11+.

On Windows with PowerShell 7 and Zig, run from the checkout root.

```powershell
./bootstrap/build.ps1 -Rebuild -Source examples/tour.सूत्र
./build/native/program-tour.exe
./bootstrap/run.ps1 examples/modules/main.सूत्र
./bootstrap/run.ps1 bootstrap/portable/train.सूत्र
./bootstrap/run.ps1 bootstrap/portable/render.सूत्र | Set-Content -Encoding ascii feather.ppm
```

An earlier development build adds a native bytecode VM, transitive imports, neural training and a raster canvas. Run trusted local files with PowerShell 7 after the initial build. The VM uses its own PKB encoding. Reference .बीज files, model declarations and the full graphics stack still need Python.

See [tested outputs and historical website captures](docs/gallery.md) and [current limits](STATUS.md).

---

## ✨ Why PEACOCK?

| Capability | What you get |
|---|---|
| **Sanskrit-first syntax** | Devanagari keywords and identifiers, Unicode-native lexer, Pāṇini-inspired grammar foundations documented honestly in [SPECIFICATION.md](SPECIFICATION.md) |
| **AI in the language itself** | `प्रतिमान` model declarations, `एकाग्रता` (attention), `रूपान्तरक` (transformer), `सघन` (dense layers) — trains XOR to 100% accuracy in 400 epochs with PEACOCK source on the Python reference engine |
| **Tensor engine + autodiff** | f32 tensors, matmul/broadcasting, reverse-mode autodiff verified against closed-form gradients (max abs difference `0.0`) |
| **Transformer stack** | scaled dot-product attention, multi-head projection, residual + LayerNorm, feed-forward blocks — causal/cross/decoder variants |
| **Capability-secure runtime** | no ambient authority: programs must request explicit grants (`गणना`, `सञ्चय`, `दृश्य`, `सञ्जाल`) |
| **Graphics stack** | OKLab/CIEDE2000 + spectral/Planckian colour science, anti-aliased rasteriser with PNG output, retained UI with HTML export, CPU 3D renderer with Cook-Torrance materials, smooth normals, shadows and supersampling |
| **Verifiable artifacts** | `.बीज` bytecode images are checked by a verifier; fuzzed for crashes (200 iterations × 4 targets = 0 crashes) |
| **No third-party Python runtime dependencies** | reference runtime uses Python 3.11+ standard library; native build/tooling have separately documented requirements |

---

## 📸 Screenshots

Historical captures from commit `9854b50`; the current package is 0.16.0 (language 0.4). All artwork is generated by the linked PEACOCK source, not by an external image generator. The host for these renders is the Python CPU reference implementation.

<table>
<tr>
<td align="center"><b>Exploded-view 3D burger</b><br/>17,392 triangles · 640 × 800 · 2×2 sampling<br/><img src="docs/assets/screenshots/current/burger-exploded.png" alt="Six layered components of a PEACOCK rendered burger" width="320"/></td>
<td align="center"><b>Assembled burger</b><br/>Same scene geometry at rest<br/><img src="docs/assets/screenshots/current/burger-assembled.png" alt="Assembled PEACOCK burger" width="320"/></td>
</tr>
<tr>
<td align="center"><b>Orbital studio</b><br/>4,236 triangles · PEACOCK geometry and materials<br/><img src="docs/assets/screenshots/current/orbital-studio.png" alt="Orbital studio CPU-rendered geometry" width="480"/></td>
<td align="center"><b>Lunar aurora</b><br/>Procedural canvas<br/><img src="docs/assets/screenshots/current/lunar-aurora.png" alt="Lunar aurora canvas generated by PEACOCK" width="480"/></td>
</tr>
<tr>
<td align="center"><b>Spectral sunset</b><br/>3,164 triangles · shadows · ACES<br/><img src="docs/assets/screenshots/current/spectral_scene.png" alt="Current spectral sunset CPU render" width="480"/></td>
<td align="center"><b>Spectral colour bands</b><br/>380–780 nm · 1500–15000 K<br/><img src="docs/assets/screenshots/current/spectral_colour.png" alt="Current spectral colour bands" width="480"/></td>
</tr>
<tr>
<td align="center"><b>CLI transcript</b><br/>Real version, hello, XOR and sandhi output<br/><img src="docs/assets/screenshots/current/terminal.png" alt="Verified current CLI output" width="600"/></td>
<td align="center"><b>Procedural aurora</b><br/>960 × 540 actual PNG<br/><img src="docs/assets/screenshots/current/aurora.png" alt="Current procedural aurora" width="480"/></td>
</tr>
</table>

[Reproduce the showcase and inspect reference evidence](docs/gallery.md#reference-renders-and-historical-captures). Older platform measurements are retained in the historical gallery with their original dates and versions.

<details>
<summary><b>PEACOCK brand assets</b> (coral-pink logo, social preview, banner)</summary>

<br/>

<img src="assets/peacock-banner.svg" alt="PEACOCK banner with coral-pink pixel-tail logo on a light surface" width="100%"/>

The solid coral mark is `#ff485a`; blush and white are the presentation surfaces. The deeper rose `#b42340` supports high-contrast labels, icons and badges.

- [`assets/peacock-coral.png`](assets/peacock-coral.png) — current transparent logo used in README and documentation
- [`assets/peacock.svg`](assets/peacock.svg) — canonical scalable vector of the same logo
- [`assets/peacock-animated.svg`](assets/peacock-animated.svg) — animated coral-pink pixel-tail mark
- [`assets/peacock.gif`](assets/peacock.gif) — animated coral-pink pixel-tail GIF
- `assets/peacock-{1024,512,256,128,64}.png`, `assets/favicon.png` — transparent PNG scales
- [`assets/peacock-app-icon.png`](assets/peacock-app-icon.png) — opaque blush-backed iOS launcher rendition
- [`assets/social-preview.png`](assets/social-preview.png) — repository social preview (1280×630), coral mark on a light surface
- [`assets/peacock-banner.svg`](assets/peacock-banner.svg) — wide light-surface banner with the coral mark

</details>

---

## 🚀 Quick start

### Install

```bash
git clone https://github.com/Raghav549/Peacock.git
cd Peacock
${CC:-cc} --version        # a C compiler for the bootstrap seed + mayura VM
./bin/peacock version      # native driver (builds automatically on first use)
```

There is no Python package to install: the toolchain is the native driver
(`tools/peacock.सूत्र`) over sankalak + the mayura VM, built from the
checked-in seed in `bootstrap/`.

### Hello, world

Create `hello.सूत्र`:

```peacock
प्रकरण hello

कार्य मुख्य() -> एकक {
    मुद्रय("Hello from PEACOCK");
}
```

Run it:

```bash
./bin/peacock run hello.सूत्र
# Hello from PEACOCK
```

### Try the examples

```bash
./bin/peacock run examples/tour.सूत्र            # language tour
./bin/peacock run examples/xor.सूत्र --grant गणना   # train a neural net
./bin/peacock run examples/aurora.सूत्र --grant सञ्चय  # render a PNG
./bin/peacock check examples/vyakarana.सूत्र     # Sanskrit grammar engine
./bin/peacock test                             # native regression suite
```

> **Grants.** PEACOCK is capability-sandboxed. `--grant गणना` (compute),
> `--grant सञ्चय` (storage), `--grant दृश्य` (display), `--grant सञ्जाल` (network)
> open exactly what the program asks for — nothing else. See
> [docs/security/capabilities.md](docs/security/capabilities.md).

---

## 🕉️ Language tour

### Core syntax

```peacock
संघटन Point {
    क्ष: पूर्णाङ्क
    य: पूर्णाङ्क
}

कार्य distance_squared(अ: Point, ब: Point) -> पूर्णाङ्क {
    स्थापय dx = अ.क्ष - ब.क्ष;
    स्थापय dy = अ.य - ब.य;
    प्रत्यानय dx * dx + dy * dy;
}
```

`स्थापय` binds, `प्रत्यानय` returns, `यदि`/`यावत्`/`प्रति` are if/while/for,
`यत्न … गृह्ण` is try/catch, `निश्चिनु` asserts — a complete tour lives in
[`examples/tour.सूत्र`](examples/tour.सूत्र).

### Neural networks without leaving the language

```peacock
प्रतिमान विषमयोगजालम् {
    निवेश क्ष: आयाम<दशमलव३२, [२]>
    निर्गम य: आयाम<दशमलव३२, [२]>
    क्रम {
        सघन(एककानि: ८, सक्रियण: धनाङ्क)
        सघन(एककानि: २)
    }
}

अभ्यास विषमयोगाभ्यासः {
    उद्देश्य: "अन्तरएन्ट्रॉपी"
    अनुकूलक: "आदम"
    आवृत्ति: ४००
    अधिगमदर: ०.०५
    बीज: ७
}

कार्य मुख्य() -> एकक {
    अधिकार गणना;
    मुद्रय("run with --grant गणना to train");
}
```

Running `examples/xor.सूत्र` trains the model and prints:

```
epochs: 400
final loss: 0.0013468142908857894
accuracy: 1.0
```

### Transformers, in Sanskrit

```peacock
प्रतिमान TinyTransformer {
    निवेश क्ष: आयाम<दशमलव३२, [4, 8]>
    निर्गम य: आयाम<दशमलव३२, [4, 8]>
    क्रम {
        एकाग्रता(प्रारूपविस्तार: ८, शीर्षसंख्या: २)   // multi-head attention
        सामान्यीकरण(सामान्यमान: ८)                 // layer norm
        रूपान्तरक(प्रारूपविस्तार: ८, शीर्षसंख्या: २, अग्रविस्तार: १६)
        सघन(एककानि: ८)
    }
}

कार्य मुख्य() -> एकक {
    मुद्रय("attention → norm → transformer → dense");
}
```

See [`examples/transformer_demo.सूत्र`](examples/transformer_demo.सूत्र) and
[docs/ai-engine/tensors.md](docs/ai-engine/tensors.md).

### Sanskrit grammar engine

```bash
./bin/peacock व्याकरण संधि राम इन्द्रः
# रामेन्द्रः   (dedicated sandhi rule; 20 IDs and 3,983 source texts)
```

Details: [docs/language/vyakarana.md](docs/language/vyakarana.md).

---

## 🏛️ Architecture

```mermaid
flowchart LR
    subgraph Source[".सूत्र source"]
        A[Sanskrit lexer] --> B[Parser / AST]
        B --> C[Type checker]
        C --> D[PIR + bytecode .बीज]
    end

    subgraph Tools["Toolchain (Python 3.11, zero deps)"]
        CLI[CLI: check · run · build · test · bench · fuzz]
        FMT[fmt · lint · doc · package]
    end

    subgraph Runtime["Runtime"]
        V[Verified VM]
        CAP[Capability sandbox<br/>गणना · सञ्चय · दृश्य · सञ्जाल]
        V --- CAP
    end

    subgraph AI["AI engine"]
        T[Tensors + autodiff]
        N[Trainer · MLP]
        X[Attention · Transformer]
        T --> N
        T --> X
    end

    subgraph GFX["Graphics"]
        CO[OKLab colour]
        RA[Rasteriser + PNG]
        UI[UI builder → HTML]
        S3[Scene3D + motion]
    end

    Source --> Runtime
    Tools --> Source
    Runtime --> AI
    Runtime --> GFX
    CLI --> Source
```

Read the full story in [ARCHITECTURE.md](ARCHITECTURE.md) and the
[Wiki](https://github.com/Raghav549/Peacock/wiki).

---

## ⚡ Benchmarks

Historical reference measurement: [release-016.json](benchmarks/release-016.json), Linux x86-64 with CPython 3.12.16, 9 visible CPUs, 9.7 GiB RAM, source `9854b50` with documentation/preview changes in the worktree. The current package is 0.16.0. Compile hello 0.893 ms, tour 9.181 ms, VM tight loop 1.867M steps/s. These are local in-process medians, not cross-language speed comparisons.

Historical measurements with `./bin/peacock bench --json benchmarks/reference-machine.json` on **2026-12-15**, commit `fbdfb0a`,
CPython 3.11.2, Linux x86_64, 2 CPUs / 3.8 GiB RAM. Raw report:
[`benchmarks/reference-machine.json`](benchmarks/reference-machine.json).

| Workload | Result |
|---|---|
| Compile `hello.सूत्र` | **0.468 ms** |
| Compile `tour.सूत्र` | **4.738 ms** |
| Compile throughput | **354.7 KiB/s** |
| VM execution | **2,746,295 steps/s** |
| Matmul 48×48 | **7.873 ms** (28.09 MFLOP/s) |
| MLP train step | **2.528 ms** |
| Train XOR, 100 epochs | **29.54 ms** → loss 0.0103, accuracy **1.0** |
| Gradient 320×180 | 117.56 ms |
| Aurora render 160×90 | 100.48 ms |
| PNG encode 320×180 | 75.79 ms |

**Correctness evidence (same day):**

- Use [Actions](https://github.com/Raghav549/Peacock/actions) for per-commit verification and `./bin/peacock test` for the local native regression suite.
- `./bin/peacock fuzz --iterations 200 --seed 1` → lexer/parser/artifact/model: **0 crashes**
- Autodiff vs closed-form gradient: **max abs difference 0.0** (`examples/tensors.सूत्र`)
- All **24 examples** pass `./bin/peacock check`

---

## 🗺️ Documentation & Wiki

| Where | What |
|---|---|
| **[📖 Wiki](https://github.com/Raghav549/Peacock/wiki)** | Tutorials, language reference, compiler, runtime, AI engine, Transformers, Sanskrit grammar, graphics, security, APIs, troubleshooting, contributing |
| **[docs/](docs/README.md)** | In-repo documentation index (compiler, runtime, security, platforms, CLI) |
| **[SPECIFICATION.md](SPECIFICATION.md)** | Normative language description |
| **[ARCHITECTURE.md](ARCHITECTURE.md)** | System design and phase map |
| **[STATUS.md](STATUS.md)** · **[ROADMAP.md](ROADMAP.md)** | Honest current state and plans |
| **[Current release notes](docs/release-notes/v0.16.0.md)** · **[Changelog](CHANGELOG.md)** | Release history |
| **[🎮 Playground](https://raghav549.github.io/Peacock/playground/)** | Run PEACOCK in your browser (WebAssembly Python) |

---

## 🛠️ Development

```bash
./bin/peacock test     # full suite
./bin/peacock bench    # performance report
./bin/peacock fuzz     # crash-finding harness
for f in examples/*.सूत्र; do ./bin/peacock check "$f" || exit 1; done
```

CI builds the native toolchain and runs the native regression suite on every
push — see [.github/workflows/native-preview.yml](.github/workflows/native-preview.yml).

Contributions welcome: read [CONTRIBUTING.md](CONTRIBUTING.md) (evidence-first rules —
spec, tests, diagnostics, docs and status must agree), and open a design issue before
changing the language.

---

## ⚠️ Known limitations (0.16.0)

- **Full-language self-hosting remains open.** [सङ्कलक](docs/sankalak.md) compiles itself natively and runs the examples, but misses parts of the language. Its portable library covers the original 174 catalogued natives and it resolves the 1,153 expanded `अङ्क`/`तर्क` commands natively; the 2,185-symbol registry is not embedded wholesale; native `dump-json` parity is covered, and the reference toolchain still uses Python.
- Phases 5–9 and 11 of the roadmap are **partial**; some planned features are stubs.
- OpenCL device-parity and X11 tests are **skipped** in headless CI environments.
- No PyPI package yet — install from GitHub (see Quick start).
- The language surface is a deliberate **0.4 subset** of [SPECIFICATION.md](SPECIFICATION.md).

---

## 🧭 Roadmap

1. **Self-hosting migration** — replace Python front-end stages with PEACOCK-written
   kernels (parity harness already in `selfhost/`) — see [ROADMAP.md](ROADMAP.md).
2. **GitHub Linguist recognition** — submission prepared in [`linguist/`](linguist/).
3. **Editor tooling** — VS Code grammar exists ([editors/vscode/](editors/vscode/));
   more editors next.
4. **Native shells & packaging polish** — verified-subset C AOT ([docs/native.md](docs/native.md)).
5. **Language-surface gaps** — per specification gap analysis in [AUDIT.md](AUDIT.md).

---

## 🤝 Acknowledgements & license

- **Language inspiration:** Pāṇinian grammar and the Sanskrit linguistic tradition —
  PEACOCK borrows structure and vocabulary; the design decisions are documented in
  [research/architecture-decisions.md](research/architecture-decisions.md).
- **Implementation:** original work by the repository author and contributors,
  preserved in full git history.

**License:** [PEACOCK Public License 1.0](LICENSE.md), a reusable custom permissive licensing framework for expressly covered project material. Prior grants and third-party notices remain effective; see [scope and historical notices](licenses/README.md). This custom license is not OSI-approved.

<p align="center">
  <img src="assets/peacock-coral.png" width="48" alt="PEACOCK coral-pink pixel-tail logo" />
  <br/>
  <sub><b>PEACOCK</b> · v0.16.0 · <a href="https://github.com/Raghav549/Peacock">github.com/Raghav549/Peacock</a></sub>
</p>
