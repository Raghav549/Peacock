# Graphics

Native examples include PNG output, procedural 3D geometry, spectral display colours, static HTML export and explicit click replay. They do not constitute an interactive GPU graphics editor. Colour algorithms are based on published models; there is no claim of inventing a new physical colour space.

[Native spectral output](../gallery.md) shows the C bootstrap rendering 640 × 240 pixels without a display.

The [render gallery](../gallery.md) includes the Aurora canvas, two 3D scenes, spectral bands and a presentation frame. These run on the reference frontend.

[Home](Home.md) · [AI Engine](AI-Engine.md) · [Tutorials](Tutorials.md)

The complete reference graphics stack is CPU Python, driven from `.सूत्र`. The C-backed native VM and standalone Linux library implement selected headless paths; their outputs need not match the reference PBR renderer pixel-for-pixel.

## Colour science — `frontend/colour.py`

- Stores **unbounded linear-light sRGB** + straight alpha; converts on demand.
- sRGB transfer (IEC 61966-2-1), D65 XYZ, CIELAB, **Oklab/Oklch** (interpolation,
  lightening, hue rotation, palettes).
- WCAG 2.x luminance/contrast; **CIEDE2000** via `रङ्ग.वर्णान्तर` — checked
  against the published reference pair (2.042459… vs reference 2.0425).
- Gamut mapping `रङ्ग.वर्णक्षेत्रीकरण` (chroma-reducing), deterministic LUT
  gradients, HDR clipping only at the display boundary.
- Weighted mixes `रङ्ग.बहुमिश्रय` in `रैखिक` / `ओकलैब` / `ओकएलसीएच` spaces
  (up to 256 colours, normalised weights).

Try it: `./bin/peacock colour <value>` and `examples/colour_lab.सूत्र`.

## Rasteriser — `frontend/canvas.py`

- `चित्र.चित्रपट्ट(चौड़ाई, ऊर्ध्वाधार)` canvas, anti-aliased CPU rasterisation,
  **PNG encode** (320×180 ≈ 75.79 ms on the reference machine).
- Demo: `./bin/peacock run examples/aurora.सूत्र --grant सञ्चय` renders the
  aurora gradient shown in the README.

## UI builder — `frontend/ui.py`

- Retained UI tree, layout, events, **accessibility audit**, HTML export.
- Demo: `./bin/peacock run examples/ui_builder.सूत्र --grant सञ्चय --root .`
  emits `examples/out/ui.html`.

## Spectral colour — `frontend/spectral.py`

- CIE 1931 2° colour matching from the Wyman, Sloan & Shirley (2013) multi-lobe
  Gaussian fit; Planck black-body radiance; an immutable discrete `Spectrum`
  with CMF integration and CAT02-adapted reflectance colour.
- `रङ्ग.तरङ्गदैर्घ्य(nm)` (monochromatic wavelength) and `रङ्ग.तापक्रम(K)`
  (black-body temperature) return normalised display colours.
- Metameric reflectance reconstruction (bounded projected-gradient least
  squares) and single-constant Kubelka-Munk pigment mixing. The D65 illuminant
  is the 6504 K black-body approximation, not the daylight spectrum.
- 0.17.0 showcase: the aurora demo below (`examples/showcase/demo_art.सूत्र`)
  exercises the same gradient/glow pipeline; reproduce it with the seed
  compiler recipe in [Showcase](Showcase.md).

![PEACOCK 0.17.0 aurora demo (demo_art.सूत्र)](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/demo-art.png)

## Scene3D & motion

- CPU triangle renderer with smooth vertex normals, Cook-Torrance/GGX
  direct lighting, roughness/metallic/specular materials, procedural
  checker/stripes patterns, torus and procedural height-field terrain
  meshes, sky gradients, depth-map shadows (first four lights, 100° cone),
  1–4× supersampling and scene-linear exposure.
- `examples/scene3d.सूत्र` renders **588 triangles** (`examples/out/scene3d.png`).
- `examples/showcase/peacock3d-gallery.सूत्र` renders a terrain still life
  with **10,428 triangles**, shadow rays and ACES tone mapping (0.17.0
  showcase, below).
- Motion: easing, springs, timelines, layout animation, physics — used by
  `examples/present.सूत्र --present out/preview`, which writes frame pipelines
  (see `out/preview/`).

![PEACOCK 0.17.0 still life: terrain, torus, sphere, checker cube — 10,428 triangles](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/peacock3d-gallery.png)

![PEACOCK 0.17.0 orbital studio, 4,236 triangles](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/orbital-studio.png)

![PEACOCK 0.17.0 cube and sphere primitives, 588 triangles](https://raw.githubusercontent.com/Raghav549/Peacock/v0.17.0/docs/assets/showcase/scene3d.png)

Reference renderer limits: no UV image textures, image-based lighting, ray tracing,
GPU 3-D, skeletal animation, particles. Rendering shades RGB albedos; it is
not a spectral path tracer.

## Grants involved

Rendering to disk needs `--grant सञ्चय` (files) and/or `--grant दृश्य`
(display/presentation) — see [Security](Security.md).

**Next:** [Tutorials](Tutorials.md) · [CLI Reference](CLI-Reference.md)
