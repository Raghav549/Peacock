# Graphics

[Home](Home.md) · [AI Engine](AI-Engine.md) · [Tutorials](Tutorials.md)

Four sub-systems, all pure CPU Python, all driven from `.सूत्र`.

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

## Scene3D & motion

- CPU meshes, perspective projection, depth buffering, coloured lights —
  `examples/scene3d.सूत्र` renders **588 triangles** (`examples/out/scene3d.png`).
- Motion: easing, springs, timelines, layout animation, physics — used by
  `examples/present.सूत्र --present out/preview`, which writes frame pipelines
  (see `out/preview/`).

## Grants involved

Rendering to disk needs `--grant सञ्चय` (files) and/or `--grant दृश्य`
(display/presentation) — see [Security](Security.md).

**Next:** [Tutorials](Tutorials.md) · [CLI Reference](CLI-Reference.md)
