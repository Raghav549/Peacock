# PEACOCK output gallery

## PEACOCK 0.17.0 showcase (2026-12-28)

Rendered by PEACOCK itself from the sources in
[`../examples/showcase/`](../examples/showcase/) with the checked-in seed
compiler; reproduction commands and provenance in
[`showcase.md`](showcase.md). Only lossless optimisation was applied.

| Result | Source |
|---|---|
| [3D still life — 10,428 triangles](assets/showcase/peacock3d-gallery.png) | [peacock3d-gallery.सूत्र](../examples/showcase/peacock3d-gallery.सूत्र) |
| [Orbital studio — 4,236 triangles](assets/showcase/orbital-studio.png) | [demo_3d.सूत्र](../examples/showcase/demo_3d.सूत्र) |
| [Lunar aurora (2D canvas)](assets/showcase/demo-art.png) | [demo_art.सूत्र](../examples/showcase/demo_art.सूत्र) |
| [Mandelbrot set — 345,600 pixels](assets/showcase/mandelbrot.png) | [mandelbrot.सूत्र](../examples/showcase/mandelbrot.सूत्र) |
| [Cube and sphere primitives — 588 triangles](assets/showcase/scene3d.png) | [scene3d.सूत्र](../examples/scene3d.सूत्र) |
| [Terminal session](assets/showcase/terminal.txt) | live `peacock` commands, 2026-12-28 |

![PEACOCK 0.17.0 still life: gold torus, teal sphere, orange checker cube on terrain](assets/showcase/peacock3d-gallery.png)

![PEACOCK 0.17.0 lunar aurora](assets/showcase/demo-art.png)

No performance comparison against another language is implied by these
images; the checked-in differential benchmark is documented in
[`benchmarks/differential.md`](benchmarks/differential.md).

## Historical evidence (pre-0.17.0)

## Historical evidence

These earlier runs document their original version, operating system and methodology. The older gallery remains here to preserve the record, not as a current screenshot claim.

## Bootstrap VM output at 0b8d8d6

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

After `make -f bootstrap/Makefile verify`, run `build/native/peacockvm --steps 1000000000 --output bands.png examples/colour_spectral.सूत्र` from the repository root with a fresh output path. The Linux capture measures 640 × 240 pixels and has SHA-256 `1ca1ead864ec224296eceba3a07cd9ebb6802b7d64895832efb112c09f12ee6e`.

## Standalone integer training on Windows x64

The [PEACOCK source](../bootstrap/direct/शिक्षणप्रयोग.सूत्र) trains from zero twice and checks predictions after reversing the labels. This Edge capture shows a source excerpt, actual stdout and process exit codes. The [reproduction guide](direct.md) describes the training set and limits.

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

After one warm-up, 21 launches of learning.exe took a median 24.35 ms, ranging from 21.48 to 29.40 ms. Each timed interval included process startup, two fits, checks and output collection on this machine with an empty environment. Every output matched the VM. This is a process measurement, unsuitable for comparing learning algorithms.

## Standalone Windows x64 output

This Edge screenshot shows the [program](../bootstrap/direct/वर्गयोग.सूत्र) and the captured UTF-8 output, exit status and file sizes from five actual Windows executables. The two failure cases deliberately trigger an assertion and signed overflow. [Rebuild and run](direct.md) the same tests.

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

On this Windows x64 host, 21 launches of the 2,048-byte sum.exe after one warm-up had a median wall time of 19.28 ms and a range of 17.50–22.56 ms. Each sample timed subprocess creation through exit and captured stdout with an empty environment. Every output matched the VM. This measures local process startup and I/O as well as the small calculation. It cannot estimate instruction throughput.

## Native VM on Windows x64

The [training and rendering programs](../bootstrap/README.md) run through the file launcher. This Edge capture displays the four predictions from stdout and the PPM raster at integer scale.

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

## Historical Windows x64 command output

These are Edge captures of formatted stdout from successful commands. The [native build instructions](../bootstrap/README.md) reproduce the tour and direct module binaries.

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

## Reference renders

The following PNGs are program output. Run the corresponding sources under examples/ with the reference CLI and the grants specified by the examples. For present.सूत्र use --grant दृश्य --present out/preview and inspect latest.png.

### Aurora canvas

[Source](../examples/aurora.सूत्र)

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

### 3D rasterizer

[Source](../examples/scene3d.सूत्र)

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

### Spectral bands

[Source](../examples/colour_spectral.सूत्र)

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

### Spectral shading

[Source](../examples/spectral_scene.सूत्र)

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

### Fourth frame

[Source](../examples/present.सूत्र)

*Historical capture retired in the 0.17.0 asset cleanup; recoverable from git history (v0.16.0 tree).*

## Historical local website export (pre-rebrand)

These archived 1440 × 1000 Edge captures record the initial viewport of each [exported page](../website/README.md). The playground image shows its host page. The sample tests exercise the archive locally under CPython. They do not verify a network-loaded Pyodide session.

- Ai Engine (capture retired in 0.17.0)
- Community (capture retired in 0.17.0)
- Compiler (capture retired in 0.17.0)
- Docs (capture retired in 0.17.0)
- Download (capture retired in 0.17.0)
- Examples (capture retired in 0.17.0)
- Frontend Studio (capture retired in 0.17.0)
- Index (capture retired in 0.17.0)
- Language (capture retired in 0.17.0)
- Playground (capture retired in 0.17.0)
- Research (capture retired in 0.17.0)
- Roadmap (capture retired in 0.17.0)
- Security (capture retired in 0.17.0)
