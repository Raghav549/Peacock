# Visual showcase — how every 0.17.0 image was produced

All images in [`assets/showcase/`](assets/showcase/) were rendered on
**2026-12-28** by PEACOCK programs in [`../examples/showcase/`](../examples/showcase/),
compiled with the checked-in seed compiler (SHA-256
`2a3b837344baec370e6dc2153da1cfa404f5cffcdd733d6ea5ebadc4965f89ac`) on
Linux x86-64. No external renderer, compositor or retouching was used.
The only post-processing was lossless PNG optimisation and, where the
canvas exceeded 1280 px wide, a Lanczos downscale (Pillow) — pixels were
never painted, filtered or composited by hand.

## Reproduction recipe

Native `run` forwards arguments after `--` for `.सूत्र` sources through
the AOT backend. `चित्र.रक्ष` needs `--output` in the program's argv, so
the showcase recipe below runs the resulting native executable directly
with that host option:

```bash
build/seed-bin --library bootstrap/library.inc \
  examples/showcase/<name>.सूत्र -o /tmp/<name>
/tmp/<name> --output <destination.png>
```

(`build/seed-bin` is `bootstrap/native/sankalak-linux-x86_64.gz`
decompressed; see [`native-bootstrap.md`](native-bootstrap.md). On a
built checkout, `make -f bootstrap/Makefile tools` provides the same
compiler as `build/native/sankalak`.)

## The assets

| Asset | Source | What it proves | Reported output |
|---|---|---|---|
| `peacock3d-gallery.png` (640×400) | `examples/showcase/peacock3d-gallery.सूत्र` | Terrain mesh, torus, sphere, checker cube; sky gradient (आकाश), materials (पदार्थ), two blackbody-temperature lights (रङ्ग.तापक्रम), shadow rays, ACES tone mapping | `triangles: 10428` |
| `orbital-studio.png` (640×400) | `examples/showcase/demo_3d.सूत्र` | Sphere + two tilted torus rings over a checker pedestal (pre-existing gallery snapshot, re-rendered 0.17.0) | `triangles: 4236` |
| `scene3d.png` (320×200) | `examples/scene3d.सूत्र` | Cube + sphere primitive scene with in-source assertion `त्रिभुजसंख्या == ५८८` | `3D triangles: 588` |
| `demo-art.png` (960×540) | `examples/showcase/demo_art.सूत्र` | 2D canvas: vertical gradients, glow (प्रभा), dawn light (उषोद्युति), circles and star field — the aurora/crescent composition | — |
| `mandelbrot.png` (720×480) | `examples/showcase/mandelbrot.सूत्र` | Per-pixel escape-time computation written directly into the चित्र pixel list (packed `0xRRGGBB`), PNG-encoded by चित्र.रक्ष | `mandelbrot pixels: 345600` |
| `vajra-render.png` (320×240) | `examples/showcase/वज्रचित्रणम्.सूत्र` | वज्रचक्र `विश्वरूप` CPU ray tracer sample scene (strip budget 16), PNG via `चित्र_रक्ष`; deterministic — re-render byte-identical (SHA-256 `03dc41b4…`, 231,903 bytes, 0.297s on the tranche-4 sandbox) | — |
| `terminal.txt` | live commands 2026-12-28 | `version`, `run hello`, `colour --to oklab`, `tokens`, signed `build`, Devanagari Fibonacci (`devanagari-fib.सूत्र`, fib(88) = ११०००८७७७८३६६१०१९३१), SHA-256 + Ed25519 (`crypto-demo.सूत्र`) | verbatim stdout |

Crypto honesty notes: `crypto-demo.सूत्र` uses a **fixed, published
throwaway seed** so its output is reproducible; its SHA-256 output equals
the FIPS 180-4 known answer for `"abc"`
(`ba7816bf…20015ad`), and verification rejects a tampered message. The
terminal capture's `build --sign` line used a disposable `keygen` key —
keyids and digests will differ when you regenerate your own, which is
expected and proves nothing was staged.

## Environment and provenance

- Seed compiler: `sankalak-linux-x86_64.gz`, SHA-256 `2a3b8373…89ac`;
  fixed-point compiler SHA-256 `9092865b…`.
- OS/arch: Linux x86-64 sandbox, 2026-12-28.
- Optimisation: Pillow `save(optimize=True)`, Lanczos resize only above
  1280 px width (no asset exceeded it except none — largest canvas is
  960 px; demo-art shrank 1,558,503 → 165,025 bytes by optimisation
  alone).
- Retired: pre-0.17 screenshots (`docs/assets/screenshots/current/`)
  and the animated banner/GIF under `assets/` were removed in the
  0.17.0 cleanup; their historical record remains in git history and in
  [`development-history.md`](development-history.md).

## Gallery snapshots

`examples/showcase/Burger-assembled.सूत्र` and `Burger-exploded.सूत्र`
(17,392-triangle procedural model) remain in the tree as reproducible
sources; they were not re-rendered for 0.17.0, so no 0.17.0 burger image
is claimed. Reproduce them with the same recipe if desired.
