# PEACOCK output gallery

## Bootstrap VM output at 0b8d8d6

![Visible spectrum and temperature bands rendered by PEACOCK](assets/screenshots/bootstrap-spectral.png)

After `make -f bootstrap/Makefile verify`, run `build/native/peacockvm --steps 1000000000 --output bands.png examples/colour_spectral.सूत्र` from the repository root with a fresh output path. The Linux capture measures 640 × 240 pixels and has SHA-256 `1ca1ead864ec224296eceba3a07cd9ebb6802b7d64895832efb112c09f12ee6e`.

## Standalone integer training on Windows x64

The [PEACOCK source](../bootstrap/direct/शिक्षणप्रयोग.सूत्र) trains from zero twice and checks predictions after reversing the labels. This Edge capture shows a source excerpt, actual stdout and process exit codes. The [reproduction guide](direct.md) describes the training set and limits.

![Windows training output and runtime failures](assets/screenshots/learning-014.png)

After one warm-up, 21 launches of learning.exe took a median 24.35 ms, ranging from 21.48 to 29.40 ms. Each timed interval included process startup, two fits, checks and output collection on this machine with an empty environment. Every output matched the VM. This is a process measurement, unsuitable for comparing learning algorithms.

## Standalone Windows x64 output

This Edge screenshot shows the [program](../bootstrap/direct/वर्गयोग.सूत्र) and the captured UTF-8 output, exit status and file sizes from five actual Windows executables. The two failure cases deliberately trigger an assertion and signed overflow. [Rebuild and run](direct.md) the same tests.

![Windows executable report with the sum of squares and exit codes](assets/screenshots/direct-013.png)

On this Windows x64 host, 21 launches of the 2,048-byte sum.exe after one warm-up had a median wall time of 19.28 ms and a range of 17.50–22.56 ms. Each sample timed subprocess creation through exit and captured stdout with an empty environment. Every output matched the VM. This measures local process startup and I/O as well as the small calculation. It cannot estimate instruction throughput.

## Native VM on Windows x64

The [training and rendering programs](../bootstrap/README.md) run through the file launcher. This Edge capture displays the four predictions from stdout and the PPM raster at integer scale.

![Portable network predictions and feather raster](assets/screenshots/portable.png)

## Windows x64 command output from 0.6.0

These are Edge captures of formatted stdout from successful commands. The [native build instructions](../bootstrap/README.md) reproduce the tour and direct module binaries.

![Reference version, hello and XOR training](assets/screenshots/terminal.png)

![Native tour and module program](assets/screenshots/native.png)

## Reference renders

The following PNGs are program output. Run the corresponding sources under examples/ with the reference CLI and the grants specified by the examples. For present.सूत्र use --grant दृश्य --present out/preview and inspect latest.png.

### Aurora canvas

[Source](../examples/aurora.सूत्र)

![Aurora canvas](assets/screenshots/aurora.png)

### 3D rasterizer

[Source](../examples/scene3d.सूत्र)

![3D rasterizer](assets/screenshots/scene3d.png)

### Spectral bands

[Source](../examples/colour_spectral.सूत्र)

![Spectral bands](assets/screenshots/spectral_colour.png)

### Spectral shading

[Source](../examples/spectral_scene.सूत्र)

![Spectral shading](assets/screenshots/spectral_scene.png)

### Fourth frame

[Source](../examples/present.सूत्र)

![Fourth frame](assets/screenshots/present.png)

## Local website export

These 1440 × 1000 Edge captures show the initial viewport of each [exported page](../website/README.md). The playground image shows its host page. The sample tests exercise the archive locally under CPython. They do not verify a network-loaded Pyodide session.

- [Ai Engine](assets/screenshots/site/ai-engine.png)
- [Community](assets/screenshots/site/community.png)
- [Compiler](assets/screenshots/site/compiler.png)
- [Docs](assets/screenshots/site/docs.png)
- [Download](assets/screenshots/site/download.png)
- [Examples](assets/screenshots/site/examples.png)
- [Frontend Studio](assets/screenshots/site/frontend-studio.png)
- [Index](assets/screenshots/site/index.png)
- [Language](assets/screenshots/site/language.png)
- [Playground](assets/screenshots/site/playground.png)
- [Research](assets/screenshots/site/research.png)
- [Roadmap](assets/screenshots/site/roadmap.png)
- [Security](assets/screenshots/site/security.png)
