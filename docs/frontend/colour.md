# Colour science and advanced mixing

`peacock/frontend/colour.py` stores unbounded linear-light sRGB plus straight
alpha and converts on demand. No third-party colour library is used.

## Implemented spaces and operations

* sRGB transfer functions (IEC 61966-2-1), D65 XYZ and CIELAB;
* Oklab/Oklch conversion, interpolation, lightening, hue rotation and palettes;
* WCAG 2.x relative luminance and contrast ratio;
* CIEDE2000 colour difference through `रङ्ग.वर्णान्तर(अ, ब)`;
* chroma-reducing sRGB gamut mapping through `रङ्ग.वर्णक्षेत्रीकरण(वर्णमूल्य)`;
* CAT02 chromatic adaptation between standard whites through
  `रङ्ग.सामञ्जस्य(वर्ण, श्वेत)` and `adapt()` (D65, D50, A, C, E, D75, B);
* ACES (Narkowicz fit) and Reinhard tone mapping through
  `रङ्ग.प्रकाशमापन(वर्ण, विधि)` and `tone_map()` (`"aces"` / `"reinhard"`);
* Display-P3 and Rec.2020 ↔ XYZ conversions with published matrices through
  `rgb_to_xyz(..., gamut=)` / `xyz_to_rgb(..., gamut=)` (round-trips ≤ 1e-6);
* deterministic LUT-backed gradients and HDR-preserving clipping only at the
  requested display boundary.

The CIEDE2000 implementation is checked against the published reference pairs
including the Sharma `Δh = −180°` boundary case, and CAT02 against 36
colour-science-generated adaptation rows plus the white-maps-to-white property
(worst observed error ≈ 3 × 10⁻⁸, acceptance 10⁻⁴). Identity and symmetry are
also tested.

## Chromatic adaptation and tone mapping

`cat02_adapt(xyz, src, dst)` applies complete-adaptation (degree *D* = 1)
von Kries scaling in the CAT02 cone space; `adapt(color, dst, src="D65")`
does the same for a `Color` through its XYZ conversion. The standard
illuminant XYZ values live in `WHITE_POINTS`; `chromaticity()` returns CIE
*x, y*. A source white always maps exactly onto the destination white, and
adaptation round-trips are identities to 10⁻⁹.

`tone_map_aces(x)` evaluates the published Narkowicz (2016) ACES filmic fit
(`a=2.51, b=0.03, c=2.43, d=0.59, e=0.14`, pre-exposure ×1/0.6);
`tone_map_reinhard(x, white=None)` is `x/(1+x)` or the extended form that
reaches exactly 1 at `x = white`. `tone_map(color, method, exposure=1.0,
white=None)` maps each **linear** channel into display-linear [0, 1] — encode
with the sRGB transfer function afterwards:

```python
from peacock.frontend.colour import Color, adapt, tone_map, linear_to_srgb
hdr = Color(2.0, 4.0, 0.5)          # scene-linear, can exceed 1
ldr = tone_map(hdr, "aces")         # linear channels clamped to [0, 1]
display = tuple(linear_to_srgb(c) for c in (ldr.r, ldr.g, ldr.b))
viewing = adapt(Color.from_hex("#c86432"), "D50")   # viewed under D50
```

The tone curves and white points are pinned to exact published/CIE values in
`tests/frontend/vectors_colour.py`; the curves are monotonic and bounded, and
`tone_map()` output is always in the sRGB gamut. Like the rest of this
module, the primitives are reference-tested but carry no claim of
colour-management-grade certification.

## Weighted mixtures

`रङ्ग.बहुमिश्रय(वर्णावलीः, भारावली, वर्णावकाश)` accepts equally sized non-empty
lists (up to 256 colours), finite non-negative weights and a positive total.
Weights are normalized automatically.

| Space value | Semantics |
|---|---|
| `"रैखिक"` | component mixing in linear-light sRGB |
| `"ओकलैब"` | perceptual rectangular Oklab mixing |
| `"ओकएलसीएच"` | Oklch lightness/chroma with weighted circular hue mean |
| `"एसआरजीबी"` | component mixing in encoded sRGB |
| `"व्यवकलन"` | approximate subtractive/pigment mixing |

Oklch's circular mean avoids the erroneous 180° result when mixing hues around
350° and 10°. The subtractive mode applies a single-constant Kubelka–Munk curve
to three broad linear-sRGB reflectance channels. It is useful for digital art,
but is explicitly **not** a spectral, measured-paint or colourant-database
simulation.

`examples/colour_lab.सूत्र` executes weighted perceptual/subtractive mixtures,
CIEDE2000 and gamut mapping through the VM. ICC profiles, full spectral
rendering, Display-P3 conversion and measured pigment libraries remain future
work.
