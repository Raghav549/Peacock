# Colour science and advanced mixing

The [spectral capture](../gallery.md) exercises native colour conversion. The C bootstrap maps द्विस्पर्शज्या to atan2 with the vertical coordinate first. Rounding operations reject results outside signed 64-bit range.

Compare the historical [spectral bands](../assets/screenshots/spectral_colour.png) with examples/colour_spectral.सूत्र. The reference run reported rgb(255 0 0) at 650 nm and rgb(255 247 253) at 6500 K. These inputs use different physical units.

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

## Spectral light and reflectance (historical increment)

`peacock/frontend/spectral.py` adds a spectral layer to the RGB colour engine:

* **CIE 1931 colour matching** — the multi-lobe piecewise Gaussian fit of
  Wyman, Sloan and Shirley [wyman2013cmf] on 360–830 nm. The paper reports
  mean squared errors of 3.1e-5 / 7.1e-6 / 1.6e-5 against the tabulated CIE
  curves; the fit is an analytic approximation, not a redistributed CIE table.
  It is tested against selected CIE 018:2019 values [cie2019xyz] with a
  few-percent tolerance. Above 650 nm the fit's Gaussian tails are corrected
  to the measured x̄/ȳ ratio (2.6–2.8) so deep reds stay red.
* **Planck black-body radiance** — `planck_radiance(wavelength_nm, T)` and
  `Spectrum.blackbody(T)` implement the relative spectral distribution of
  Planck's law [planck1901law]. Temperatures are limited to 100–100000 K.
* **Spectrum algebra and colorimetry** — an immutable discrete `Spectrum`
  (default grid 400–700 nm at 10 nm, 31 samples) supports addition, pointwise
  multiplication (reflectance × illuminant), scaling, mixing, trapezoidal
  CMF integration, luminance, chromaticity, emission colour and reflectance
  colour. Reflectance colours are adapted from the illuminant white to D65
  with CAT02 so a flat unit reflectance maps to white. HDR and out-of-gamut
  linear values are preserved; clip or tone-map only at the display boundary.
* **Display colours** — `blackbody_color(T)` and `wavelength_to_color(nm)`
  (natives `रङ्ग.तापक्रम(K)` and `रङ्ग.तरङ्गदैर्घ्य(nm)`) return normalised
  linear sRGB chromaticity colours with negative components clamped and the
  brightest channel scaled to 1. `correlated_colour_temperature(color)`
  implements McCamy's cubic CCT approximation [mccamy1992correlated] purely
  as a validation helper near the Planckian locus.
* **Reflectance reconstruction** — `reflectance_for_color(color)` solves a
  bounded, smoothness-regularised least-squares problem (projected gradient
  descent, 400 iterations by default) for a reflectance in [0, 1] that is
  metameric to the target colour under the 6504 K Planckian approximation of
  D65. Greys and mid-chroma colours reconstruct to within ΔE-style sRGB
  channel error ≤ 0.05; highly saturated primaries leave a small residual
  because the reconstruction is smooth and non-unique. It is not a
  spectrometer measurement or a unique inverse.
* **Pigment mixing** — `mix_kubelka_munk(spectra, weights)` implements
  single-constant Kubelka-Munk mixing with K/S = (1 − R)² / (2R)
  [kubelka1931optik] [duncan1940colour]. It models idealised opaque scattering
  media, not a multi-constant or measured-paint database. For comparison,
  `mix_reflectances` is the radiance-domain weighted average.

The D65 illuminant used for reconstruction is a 6504 K black body
(`d65_illuminant()`): its chromaticity (≈0.3138, 0.3245) is close to, but not
identical with, CIE D65 (0.3127, 0.3290) because real D65 is a daylight
distribution. The renderer in `scene3d.py` shades with RGB albedos; it does
not integrate spectra per pixel, so this is spectral colour computation and
preview generation, not a spectral path tracer.

```bash
./bin/peacock run examples/colour_spectral.सूत्र --grant सञ्चय --root .
# writes docs/assets/screenshots/spectral_colour.png:
# top band = 380–780 nm monochromatic colours; bottom band = 1500–15000 K black bodies
# prints: 650 nm: rgb(255 0 0) / 6500 K: rgb(255 247 253)
```

![Spectral colour bands](../assets/screenshots/spectral_colour.png)

Tests live in `tests/frontend/test_spectral.py` (16 tests): CMF fit against CIE
reference values, red-tail ratio, Planck Wien-peak and ratio checks,
temperature→colour ordering, McCamy round-trip, equal-energy and Planckian
white points, algebra/validation, HDR preservation, metameric reconstruction
and Kubelka-Munk mixing.
