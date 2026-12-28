# Visual Showcase — rendered by PEACOCK itself

Every image below was produced on **2026-12-28** by PEACOCK programs with
the checked-in seed compiler. No external renderer or image editor touched
the pixels (only lossless optimisation). Full provenance:
[docs/showcase.md](https://github.com/Raghav549/Peacock/blob/v0.17.0/docs/showcase.md).

![PEACOCK 0.17.0 still life: gold torus, teal sphere, orange checker cube on green terrain](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/peacock3d-gallery.png)

*3D still life — terrain, torus, sphere, checker cube, shadow rays, ACES tone mapping (`peacock3d-gallery.सूत्र`, 10,428 triangles).*

![PEACOCK 0.17.0 lunar aurora](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/demo-art.png)

*2D aurora — gradients, glow and star field on the चित्र canvas (`demo_art.सूत्र`).*

![PEACOCK 0.17.0 orbital studio](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/orbital-studio.png)

*Orbital studio — sphere, two torus rings, checker pedestal (`demo_3d.सूत्र`, 4,236 triangles).*

![Mandelbrot set computed by PEACOCK](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/mandelbrot.png)

*The Mandelbrot set, computed per-pixel in PEACOCK (`mandelbrot.सूत्र`, 345,600 pixels).*

![PEACOCK cube and sphere primitives](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/scene3d.png)

*Cube and sphere primitives (`scene3d.सूत्र`, 588 triangles, asserted in-source).*

## Reproduce them

```bash
build/seed-bin --library bootstrap/library.inc \
  examples/showcase/<name>.सूत्र -o /tmp/<name>
/tmp/<name> --output <destination.png>
```

The seed compiler is `bootstrap/native/sankalak-linux-x86_64.gz`
decompressed; `make -f bootstrap/Makefile tools` provides the same
compiler after a normal build. The native `run` backend does not forward
program arguments after `--` yet, which is why renders use the
`--output` channel of the compiled executable.

Also captured: a [terminal session](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/terminal.txt)
showing `version`, compiler tokens, artifact signing, a Devanagari-digit
Fibonacci program, and SHA-256 + Ed25519 — all computed by PEACOCK code.
