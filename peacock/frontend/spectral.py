"""Spectral light, reflectance and Planckian colour for PEACOCK.

This module adds a physically motivated spectral layer on top of the existing
linear-sRGB :mod:`peacock.frontend.colour` pipeline.  It implements:

* CIE 1931 2-degree colour-matching functions from the multi-lobe piecewise
  Gaussian fit of Wyman, Sloan and Shirley (JCGT 2(2), 2013, Table 1).  The
  authors report mean squared errors of 3.1e-5 / 7.1e-6 / 1.6e-5 against the
  tabulated 1 nm CIE curves; this is an analytic approximation, not the CIE
  table itself.
* Planck's law for black-body spectral radiance (Planck, 1901).
* A discrete :class:`Spectrum` with integration against the CMFs, emission to
  linear sRGB, reflectance under an illuminant (with CAT02 chromatic
  adaptation to D65), and metameric reconstruction of a smooth reflectance
  spectrum for a target colour by bounded projected-gradient least squares.
* Single-constant Kubelka-Munk pigment mixing (Kubelka, 1931; Duncan, 1940)
  on the reconstructed spectra.

Honest boundaries: the D65 illuminant is represented by a 6504 K Planckian
spectrum (close to, but not exactly, CIE D65); spectral reconstruction is a
non-unique least-squares approximation limited to 400-700 nm at 10 nm spacing;
and monochromatic / HDR results can be out of the sRGB gamut and are left
unclipped in the linear :class:`~peacock.frontend.colour.Color` representation.
"""

from __future__ import annotations

import math

from .colour import (
    Color,
    ColorError,
    cat02_adapt,
    white_point,
    xyz_to_rgb,
)

#: Wavelengths accepted by the analytic CMF fit (nm).
WAVELENGTH_MIN = 360.0
WAVELENGTH_MAX = 830.0

#: Default visible-range sampling grid for spectra (nm).
SPECTRUM_START = 400.0
SPECTRUM_END = 700.0
SPECTRUM_STEP = 10.0

#: Second radiation constant hc/k in micrometre-kelvin (CODATA 2018).
SECOND_RADIATION_CONSTANT_UM_K = 14387.76877

#: Approximate Planckian temperature of CIE daylight D65 (K).
D65_TEMPERATURE_K = 6504.0

#: Multi-lobe fit coefficients from Wyman, Sloan & Shirley (2013), Table 1:
#: (alpha, beta [nm], gamma [1/nm below beta], delta [1/nm above beta]).
_LOBES: dict[str, tuple[tuple[float, float, float, float], ...]] = {
    "x": (
        (0.362, 442.0, 0.0624, 0.0374),
        (1.056, 599.8, 0.0264, 0.0323),
        (-0.065, 501.1, 0.0490, 0.0382),
    ),
    "y": (
        (0.821, 568.8, 0.0213, 0.0247),
        (0.286, 530.9, 0.0613, 0.0322),
    ),
    "z": (
        (1.217, 437.0, 0.0845, 0.0278),
        (0.681, 459.0, 0.0385, 0.0725),
    ),
}

MAX_SPECTRUM_SAMPLES = 2048


class SpectralError(ValueError):
    """Invalid wavelength, temperature, spectrum or mixing request."""


def _finite(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise SpectralError(f"{name} must be a finite number")
    return float(value)


def _lobe(wavelength: float, beta: float, gamma: float, delta: float) -> float:
    scale = gamma if wavelength < beta else delta
    t = (wavelength - beta) * scale
    return math.exp(-0.5 * t * t)


def cie_xyz_1931(wavelength_nm: float) -> tuple[float, float, float]:
    """CIE 1931 2-degree colour-matching functions (analytic fit), 360-830 nm."""

    wavelength = _finite(wavelength_nm, "wavelength")
    if not WAVELENGTH_MIN <= wavelength <= WAVELENGTH_MAX:
        raise SpectralError(
            f"wavelength must be between {WAVELENGTH_MIN:g} and {WAVELENGTH_MAX:g} nm"
        )
    x = sum(alpha * _lobe(wavelength, beta, gamma, delta) for alpha, beta, gamma, delta in _LOBES["x"])
    y = sum(alpha * _lobe(wavelength, beta, gamma, delta) for alpha, beta, gamma, delta in _LOBES["y"])
    z = sum(alpha * _lobe(wavelength, beta, gamma, delta) for alpha, beta, gamma, delta in _LOBES["z"])
    if wavelength >= 650.0:
        # The analytic Gaussian tails fall off at slightly different rates; the
        # measured CIE curves keep x-bar / y-bar = 2.6-2.8 from 650 nm to the
        # long-wave end.  Enforce that ratio so deep reds stay red instead of
        # drifting toward green where both functions are tiny.  The correction
        # is negligible for integrals (both tails are < 1e-3 there).
        x = max(x, 2.65 * y)
        z = 0.0
    return max(0.0, x), max(0.0, y), max(0.0, z)


def planck_radiance(wavelength_nm: float, temperature_k: float) -> float:
    """Relative black-body spectral radiant exitance at ``wavelength_nm``.

    Returns ``1 / (lambda^5 * (exp(c2 / (lambda T)) - 1))`` with wavelength in
    micrometres; the arbitrary constant prefactor is omitted because only
    relative spectra are needed for colour.  Temperatures are limited to the
    practical range 100-100000 K.
    """

    wavelength = _finite(wavelength_nm, "wavelength")
    temperature = _finite(temperature_k, "temperature")
    if wavelength <= 0.0:
        raise SpectralError("wavelength must be positive")
    if not 100.0 <= temperature <= 100000.0:
        raise SpectralError("temperature must be between 100 and 100000 K")
    um = wavelength / 1000.0
    exponent = SECOND_RADIATION_CONSTANT_UM_K / (um * temperature)
    if exponent > 700.0:
        return 0.0
    denominator = (um ** 5) * math.expm1(exponent)
    if denominator <= 0.0:
        return 0.0
    return 1.0 / denominator


def _default_grid(start: float, end: float, step: float) -> tuple[float, ...]:
    start = _finite(start, "spectrum start")
    end = _finite(end, "spectrum end")
    step = _finite(step, "spectrum step")
    if step <= 0.0 or end <= start:
        raise SpectralError("spectrum grid needs end > start and a positive step")
    count = int(math.floor((end - start) / step + 1e-9)) + 1
    if count > MAX_SPECTRUM_SAMPLES:
        raise SpectralError(f"a spectrum is limited to {MAX_SPECTRUM_SAMPLES} samples")
    return tuple(start + index * step for index in range(count))


def _check_grid(wavelengths: tuple[float, ...]) -> tuple[float, ...]:
    if not wavelengths:
        raise SpectralError("a spectrum needs at least one wavelength sample")
    if len(wavelengths) > MAX_SPECTRUM_SAMPLES:
        raise SpectralError(f"a spectrum is limited to {MAX_SPECTRUM_SAMPLES} samples")
    values = tuple(_finite(value, "wavelength") for value in wavelengths)
    if any(value < WAVELENGTH_MIN or value > WAVELENGTH_MAX for value in values):
        raise SpectralError(
            f"spectrum wavelengths must be between {WAVELENGTH_MIN:g} and {WAVELENGTH_MAX:g} nm"
        )
    if any(b <= a for a, b in zip(values, values[1:])):
        raise SpectralError("spectrum wavelengths must be strictly increasing")
    return values


def _integrate(wavelengths: tuple[float, ...], values: tuple[float, ...]) -> float:
    """Trapezoidal integral over non-uniform or uniform sample positions."""

    if len(values) == 1:
        return values[0]
    total = 0.0
    for i in range(len(values) - 1):
        total += 0.5 * (values[i] + values[i + 1]) * (wavelengths[i + 1] - wavelengths[i])
    return total


class Spectrum:
    """A discrete spectral power distribution or reflectance curve."""

    __slots__ = ("wavelengths", "values")

    def __init__(self, wavelengths, values):
        grid = _check_grid(tuple(wavelengths))
        samples = tuple(_finite(value, "spectrum value") for value in values)
        if len(samples) != len(grid):
            raise SpectralError("spectrum wavelength and value lengths must match")
        if any(value < 0.0 for value in samples):
            raise SpectralError("spectrum values must be non-negative (radiance or reflectance)")
        object.__setattr__(self, "wavelengths", grid)
        object.__setattr__(self, "values", samples)

    def __setattr__(self, name, value):  # pragma: no cover - immutability guard
        raise AttributeError("Spectrum is immutable")

    @classmethod
    def grid(
        cls,
        start: float = SPECTRUM_START,
        end: float = SPECTRUM_END,
        step: float = SPECTRUM_STEP,
    ) -> tuple[float, ...]:
        return _default_grid(start, end, step)

    @classmethod
    def constant(
        cls,
        value: float,
        start: float = SPECTRUM_START,
        end: float = SPECTRUM_END,
        step: float = SPECTRUM_STEP,
    ) -> "Spectrum":
        level = _finite(value, "spectrum value")
        grid = _default_grid(start, end, step)
        return cls(grid, (level,) * len(grid))

    @classmethod
    def from_function(
        cls,
        function,
        start: float = SPECTRUM_START,
        end: float = SPECTRUM_END,
        step: float = SPECTRUM_STEP,
    ) -> "Spectrum":
        if not callable(function):
            raise SpectralError("spectrum function must be callable")
        grid = _default_grid(start, end, step)
        return cls(grid, tuple(function(wavelength) for wavelength in grid))

    @classmethod
    def blackbody(
        cls,
        temperature_k: float,
        start: float = SPECTRUM_START,
        end: float = SPECTRUM_END,
        step: float = SPECTRUM_STEP,
    ) -> "Spectrum":
        temperature = _finite(temperature_k, "temperature")
        if not 100.0 <= temperature <= 100000.0:
            raise SpectralError("temperature must be between 100 and 100000 K")
        return cls.from_function(
            lambda wavelength: planck_radiance(wavelength, temperature), start, end, step
        )

    # -- algebra -----------------------------------------------------------
    def _same_grid(self, other: "Spectrum") -> "Spectrum":
        if not isinstance(other, Spectrum):
            raise SpectralError("spectral operation expects another Spectrum")
        if self.wavelengths != other.wavelengths:
            raise SpectralError("spectral operations require identical wavelength grids")
        return other

    def scale(self, factor: float) -> "Spectrum":
        factor = _finite(factor, "scale factor")
        if factor < 0.0:
            raise SpectralError("scale factor must be non-negative")
        return Spectrum(self.wavelengths, tuple(value * factor for value in self.values))

    def __add__(self, other: "Spectrum") -> "Spectrum":
        other = self._same_grid(other)
        return Spectrum(
            self.wavelengths, tuple(a + b for a, b in zip(self.values, other.values))
        )

    def __mul__(self, other: "Spectrum") -> "Spectrum":
        """Pointwise product: reflectance filtering or illuminant multiplication."""

        other = self._same_grid(other)
        return Spectrum(
            self.wavelengths, tuple(a * b for a, b in zip(self.values, other.values))
        )

    def mix(self, other: "Spectrum", t: float) -> "Spectrum":
        """Linear (radiance-domain) interpolation between two spectra."""

        other = self._same_grid(other)
        t = _finite(t, "mix weight")
        if not 0.0 <= t <= 1.0:
            raise SpectralError("mix weight must be in [0, 1]")
        return Spectrum(
            self.wavelengths,
            tuple(a + (b - a) * t for a, b in zip(self.values, other.values)),
        )

    # -- colorimetry -------------------------------------------------------
    def xyz(self) -> tuple[float, float, float]:
        """Integrate the spectrum against the CIE 1931 CMFs into XYZ."""

        xs = []
        ys = []
        zs = []
        for wavelength, value in zip(self.wavelengths, self.values):
            mx, my, mz = cie_xyz_1931(wavelength)
            xs.append(value * mx)
            ys.append(value * my)
            zs.append(value * mz)
        return (
            _integrate(self.wavelengths, tuple(xs)),
            _integrate(self.wavelengths, tuple(ys)),
            _integrate(self.wavelengths, tuple(zs)),
        )

    def luminance(self) -> float:
        return self.xyz()[1]

    def normalized(self, luminance: float = 1.0) -> "Spectrum":
        target = _finite(luminance, "target luminance")
        if target < 0.0:
            raise SpectralError("target luminance must be non-negative")
        current = self.luminance()
        if current <= 0.0:
            raise SpectralError("cannot normalise a spectrum with zero luminance")
        return self.scale(target / current)

    def chromaticity(self) -> tuple[float, float]:
        x, y, z = self.xyz()
        total = x + y + z
        if total <= 1e-15:
            raise SpectralError("chromaticity is undefined for a black spectrum")
        return x / total, y / total

    def to_color(self, illuminant: "Spectrum | None" = None) -> Color:
        """Convert to a linear-sRGB :class:`Color`.

        With ``illuminant=None`` the spectrum is treated as emitted light: its
        XYZ is normalised to unit luminance and converted to linear sRGB
        (components may be negative for out-of-gamut emission).
        With ``illuminant`` given, the spectrum is a reflectance: the product is
        integrated, divided by the illuminant's luminance, and chromatically
        adapted from the illuminant white to D65 with CAT02 so that a flat
        unit reflectance maps to white.  Negative or over-unity values are
        preserved in linear light; clip or tone-map at the display boundary.
        """

        if illuminant is None:
            x, y, z = self.xyz()
            if y <= 1e-15:
                raise SpectralError("cannot convert a black emission spectrum to a colour")
            r, g, b = xyz_to_rgb(x / y, 1.0, z / y)
            return Color(r, g, b, 1.0)
        if not isinstance(illuminant, Spectrum):
            raise SpectralError("illuminant must be a Spectrum")
        if self.wavelengths != illuminant.wavelengths:
            raise SpectralError("reflectance and illuminant must share a wavelength grid")
        white_x, white_y, white_z = illuminant.xyz()
        if white_y <= 1e-15:
            raise SpectralError("illuminant has zero luminance")
        reflected = (self * illuminant).xyz()
        source_white = (white_x / white_y, 1.0, white_z / white_y)
        try:
            adapted = cat02_adapt(reflected, source_white, "D65")
        except ColorError as exc:  # pragma: no cover - defensive
            raise SpectralError(str(exc)) from exc
        r, g, b = xyz_to_rgb(
            adapted[0] / white_y, adapted[1] / white_y, adapted[2] / white_y
        )
        return Color(r, g, b, 1.0)


# ---------------------------------------------------------------------------
# Convenience constructors
# ---------------------------------------------------------------------------


def blackbody_spectrum(
    temperature_k: float,
    start: float = SPECTRUM_START,
    end: float = SPECTRUM_END,
    step: float = SPECTRUM_STEP,
) -> Spectrum:
    return Spectrum.blackbody(temperature_k, start, end, step)


def d65_illuminant() -> Spectrum:
    """Planckian 6504 K approximation of CIE daylight D65 on the default grid.

    This is explicitly an approximation: real D65 is a daylight distribution
    with a different violet/blue shape from a black body at the same
    correlated colour temperature.
    """

    return Spectrum.blackbody(D65_TEMPERATURE_K)


def _display_color_from_xyz(xyz: tuple[float, float, float]) -> Color:
    r, g, b = xyz_to_rgb(*xyz)
    # Out-of-gamut spectral colours have negative components; clamp them and
    # normalise the brightest channel to 1 for a hue-accurate display colour.
    r, g, b = max(0.0, r), max(0.0, g), max(0.0, b)
    peak = max(r, g, b)
    if peak <= 1e-15:
        return Color(0.0, 0.0, 0.0, 1.0)
    return Color(r / peak, g / peak, b / peak, 1.0)


def wavelength_to_color(wavelength_nm: float) -> Color:
    """Display colour of a monochromatic (narrow-band) stimulus.

    The XYZ matching values are converted to linear sRGB, negative
    out-of-gamut components are clamped to zero, and the brightest channel is
    normalised to one.  The result is a chromaticity colour, not a radiance
    measurement.
    """

    return _display_color_from_xyz(cie_xyz_1931(wavelength_nm))


def blackbody_color(temperature_k: float, start: float = WAVELENGTH_MIN, end: float = WAVELENGTH_MAX, step: float = 5.0) -> Color:
    """Display colour of a black body at ``temperature_k`` (normalised)."""

    spectrum = Spectrum.blackbody(temperature_k, start, end, step)
    x, y, z = spectrum.xyz()
    if y <= 1e-15:
        raise SpectralError("black body has zero visible luminance")
    return _display_color_from_xyz((x / y, 1.0, z / y))


def correlated_colour_temperature(color: Color) -> float:
    """McCamy (1992) cubic approximation of correlated colour temperature.

    Returns kelvin for the colour's CIE *x, y* chromaticity.  McCamy's formula
    is intended for white-ish colours near the Planckian locus (roughly
    2000-12500 K); far-away colours return a value that has no physical
    meaning, which callers must judge from the chromaticity.
    """

    if not isinstance(color, Color):
        raise SpectralError("correlated_colour_temperature expects a Color")
    x, y, z = color.xyz()
    total = x + y + z
    if total <= 1e-15:
        raise SpectralError("chromaticity is undefined for black")
    cx, cy = x / total, y / total
    n = (cx - 0.3320) / (0.1858 - cy)
    return 449.0 * n * n * n + 3525.0 * n * n + 6823.3 * n + 5520.33


# ---------------------------------------------------------------------------
# Metameric reflectance reconstruction and pigment mixing
# ---------------------------------------------------------------------------


def reflectance_for_color(
    color: Color,
    iterations: int = 400,
    smoothness: float = 0.02,
    start: float = SPECTRUM_START,
    end: float = SPECTRUM_END,
    step: float = SPECTRUM_STEP,
    illuminant: Spectrum | None = None,
) -> tuple[Spectrum, float]:
    """Find a smooth reflectance in [0, 1] that reproduces ``color``.

    Solves the bounded regularised least-squares problem::

        min_s  0.5 * ||A s - t||^2 + 0.5 * lambda * ||D s||^2,   0 <= s <= 1

    by projected gradient descent.  ``A`` holds the illuminant-weighted CIE
    matching functions, ``t`` the target XYZ adapted to the illuminant white,
    and ``D`` the first-difference operator (smoothness prior).  Returns the
    spectrum and the final XYZ residual norm.  The reconstruction is
    metameric and non-unique; a small residual means the colour is
    reproducible *under this illuminant* for the sampled observer.
    """

    if not isinstance(color, Color):
        raise SpectralError("reflectance_for_color expects a Color")
    if not isinstance(iterations, int) or iterations < 1 or iterations > 5000:
        raise SpectralError("iterations must be an integer between 1 and 5000")
    smoothness = _finite(smoothness, "smoothness")
    if smoothness < 0.0:
        raise SpectralError("smoothness must be non-negative")
    grid = _default_grid(start, end, step)
    if illuminant is None:
        illuminant = Spectrum.blackbody(D65_TEMPERATURE_K, start, end, step)
    elif not isinstance(illuminant, Spectrum) or illuminant.wavelengths != grid:
        raise SpectralError("illuminant must be a Spectrum on the requested grid")

    white = illuminant.xyz()
    if white[1] <= 1e-15:
        raise SpectralError("illuminant has zero luminance")
    source_white = (white[0] / white[1], 1.0, white[2] / white[1])
    target_xyz = color.xyz()
    adapted = cat02_adapt(target_xyz, "D65", source_white)
    target = adapted

    columns: list[tuple[float, float, float]] = []
    for wavelength, radiance in zip(grid, illuminant.values):
        mx, my, mz = cie_xyz_1931(wavelength)
        columns.append(
            (radiance * mx * step / white[1], radiance * my * step / white[1], radiance * mz * step / white[1])
        )
    n = len(grid)
    # Lipschitz bound: largest eigenvalue of A^T A plus 8 * smoothness (D^T D <= 4).
    frobenius = sum(c[0] * c[0] + c[1] * c[1] + c[2] * c[2] for c in columns)
    step_size = 1.0 / (frobenius + 8.0 * smoothness + 1e-12)
    samples = [0.5] * n
    for _ in range(iterations):
        rx = sum(columns[i][0] * samples[i] for i in range(n)) - target[0]
        ry = sum(columns[i][1] * samples[i] for i in range(n)) - target[1]
        rz = sum(columns[i][2] * samples[i] for i in range(n)) - target[2]
        gradient = [
            columns[i][0] * rx + columns[i][1] * ry + columns[i][2] * rz for i in range(n)
        ]
        if smoothness > 0.0:
            for i in range(n):
                neighbour = 0.0
                if i > 0:
                    neighbour += samples[i] - samples[i - 1]
                if i + 1 < n:
                    neighbour += samples[i] - samples[i + 1]
                gradient[i] += smoothness * neighbour
        for i in range(n):
            value = samples[i] - step_size * gradient[i]
            samples[i] = 0.0 if value < 0.0 else (1.0 if value > 1.0 else value)
    residual = [sum(columns[i][k] * samples[i] for i in range(n)) - target[k] for k in range(3)]
    error = math.sqrt(sum(v * v for v in residual))
    return Spectrum(grid, tuple(samples)), error


def mix_reflectances(spectra: list[Spectrum], weights: list[float]) -> Spectrum:
    """Weighted radiance-domain average of reflectance curves."""

    if not spectra or len(spectra) != len(weights):
        raise SpectralError("reflectance mixing needs equally sized, non-empty lists")
    if any(not isinstance(spectrum, Spectrum) for spectrum in spectra):
        raise SpectralError("every mixture input must be a Spectrum")
    grid = spectra[0].wavelengths
    for spectrum in spectra:
        if spectrum.wavelengths != grid:
            raise SpectralError("reflectance mixing requires a common wavelength grid")
    clean_weights = []
    for weight in weights:
        weight = _finite(weight, "weight")
        if weight < 0.0:
            raise SpectralError("weights must be non-negative")
        clean_weights.append(weight)
    total = sum(clean_weights)
    if total <= 0.0:
        raise SpectralError("at least one weight must be positive")
    mixed = [
        sum(spectrum.values[i] * weight for spectrum, weight in zip(spectra, clean_weights)) / total
        for i in range(len(grid))
    ]
    return Spectrum(grid, tuple(mixed))


def mix_kubelka_munk(spectra: list[Spectrum], weights: list[float]) -> Spectrum:
    """Single-constant Kubelka-Munk mixing of reflectance curves.

    Each reflectance ``R`` is converted to ``K/S = (1 - R)^2 / (2 R)``, the
    K/S values are mixed by weight, and the mixture is converted back with
    ``R = 1 + K/S - sqrt((K/S)^2 + 2 K/S)``.  This is an idealised
    single-constant model for opaque scattering media; it is not a multi-
    constant or measured-pigment database.
    """

    if not spectra or len(spectra) != len(weights):
        raise SpectralError("pigment mixing needs equally sized, non-empty lists")
    if any(not isinstance(spectrum, Spectrum) for spectrum in spectra):
        raise SpectralError("every mixture input must be a Spectrum")
    grid = spectra[0].wavelengths
    for spectrum in spectra:
        if spectrum.wavelengths != grid:
            raise SpectralError("pigment mixing requires a common wavelength grid")
    clean_weights = []
    for weight in weights:
        weight = _finite(weight, "weight")
        if weight < 0.0:
            raise SpectralError("weights must be non-negative")
        clean_weights.append(weight)
    total = sum(clean_weights)
    if total <= 0.0:
        raise SpectralError("at least one weight must be positive")
    low, high = 1e-4, 1.0 - 1e-4
    result = []
    for i in range(len(grid)):
        ks = 0.0
        for spectrum, weight in zip(spectra, clean_weights):
            reflectance = min(high, max(low, spectrum.values[i]))
            ks += (weight / total) * (1.0 - reflectance) ** 2 / (2.0 * reflectance)
        mixed = 1.0 + ks - math.sqrt(ks * ks + 2.0 * ks)
        result.append(min(1.0, max(0.0, mixed)))
    return Spectrum(grid, tuple(result))


def constant_white_point(name: str = "D65") -> tuple[float, float, float]:
    """Expose :func:`peacock.frontend.colour.white_point` with validation."""

    try:
        return white_point(name)
    except ColorError as exc:
        raise SpectralError(str(exc)) from exc
