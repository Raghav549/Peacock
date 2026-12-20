import math
import unittest

from peacock.frontend.colour import Color
from peacock.frontend.spectral import (
    D65_TEMPERATURE_K,
    SPECTRUM_STEP,
    SpectralError,
    Spectrum,
    blackbody_color,
    blackbody_spectrum,
    cie_xyz_1931,
    correlated_colour_temperature,
    d65_illuminant,
    mix_kubelka_munk,
    mix_reflectances,
    planck_radiance,
    reflectance_for_color,
    wavelength_to_color,
)


class ColourMatchingTests(unittest.TestCase):
    def test_fit_matches_published_cie_values(self):
        # CIE 1931 2-degree table values (CIE 018:2019); the Wyman et al.
        # multi-lobe analytic fit is expected to agree within a few percent.
        reference = {
            450: (0.3362, 0.0380, 1.7721),
            500: (0.0049, 0.3230, 0.2720),
            550: (0.4334, 0.9949, 0.0087),
            555: (0.5121, 1.0000, 0.0057),
            600: (1.0622, 0.6310, 0.0008),
            650: (0.2835, 0.1070, 0.0000),
            700: (0.01136, 0.00410, 0.0000),
        }
        for wavelength, expected in reference.items():
            with self.subTest(wavelength=wavelength):
                got = cie_xyz_1931(wavelength)
                for value, target in zip(got, expected):
                    self.assertAlmostEqual(value, target, delta=max(0.012, target * 0.05 + 0.002))
        self.assertAlmostEqual(cie_xyz_1931(555)[1], 1.0, delta=0.01)

    def test_deep_red_tail_stays_red(self):
        for wavelength in (660, 700, 740, 780):
            x, y, _z = cie_xyz_1931(wavelength)
            self.assertGreaterEqual(x, 2.5 * y)
        self.assertEqual(cie_xyz_1931(740)[2], 0.0)

    def test_invalid_wavelengths_rejected(self):
        for bad in (359.0, 831.0, float("nan"), float("inf"), True):
            with self.subTest(bad=bad), self.assertRaises(SpectralError):
                cie_xyz_1931(bad)

    def test_wavelength_display_colours(self):
        self.assertEqual(wavelength_to_color(650.0).to_hex(), "#ff0000")
        self.assertEqual(wavelength_to_color(520.0).to_hex(), "#00ff00")
        blue = wavelength_to_color(450.0)
        self.assertGreater(blue.b, blue.g)
        self.assertGreater(blue.b, blue.r)
        with self.assertRaises(SpectralError):
            wavelength_to_color(900.0)


class PlanckTests(unittest.TestCase):
    def test_radiance_finite_and_peaks_near_wien(self):
        for temperature in (1500.0, 3000.0, 6500.0, 12000.0):
            values = [planck_radiance(w, temperature) for w in range(360, 831, 5)]
            self.assertTrue(all(math.isfinite(v) and v >= 0.0 for v in values))
            self.assertGreater(max(values), 0.0)
        # Wien peak is in the near infrared for 3000 K and inside the visible
        # band for 6500 K.
        peak_6500 = max(range(360, 831, 2), key=lambda w: planck_radiance(w, 6500.0))
        self.assertTrue(440 <= peak_6500 <= 480)
        self.assertGreater(planck_radiance(500.0, 5000.0), planck_radiance(500.0, 3000.0))

    def test_radiance_is_scale_consistent(self):
        # B_lambda(T1) / B_lambda(T2) must equal the ratio of the Planck
        # denominator terms at the same wavelength.
        from peacock.frontend.spectral import SECOND_RADIATION_CONSTANT_UM_K

        w = 550.0
        hot = planck_radiance(w, 6000.0)
        cold = planck_radiance(w, 3000.0)
        expected = math.expm1(SECOND_RADIATION_CONSTANT_UM_K / (w / 1000.0 * 3000.0)) / math.expm1(
            SECOND_RADIATION_CONSTANT_UM_K / (w / 1000.0 * 6000.0)
        )
        self.assertAlmostEqual(hot / cold, expected, delta=1e-6)
        self.assertGreater(hot, cold)

    def test_invalid_temperatures_rejected(self):
        for bad in (0.0, -10.0, 99.0, 100001.0, float("nan")):
            with self.subTest(bad=bad), self.assertRaises(SpectralError):
                planck_radiance(550.0, bad)
        with self.assertRaises(SpectralError):
            planck_radiance(0.0, 6500.0)

    def test_blackbody_colours_follow_temperature(self):
        warm = blackbody_color(3000.0)
        neutral = blackbody_color(6500.0)
        cool = blackbody_color(12000.0)
        self.assertGreater(warm.srgb()[0], warm.srgb()[2] * 1.8)
        self.assertGreater(cool.srgb()[2], cool.srgb()[0] * 1.1)
        channels = neutral.srgb()
        self.assertLess(max(channels) - min(channels), 0.06)

    def test_mccamy_cct_round_trip(self):
        for temperature in (3000.0, 4000.0, 6500.0, 9000.0):
            colour = blackbody_color(temperature)
            estimated = correlated_colour_temperature(colour)
            self.assertAlmostEqual(estimated, temperature, delta=temperature * 0.04)
        with self.assertRaises(SpectralError):
            blackbody_color(50.0)


class SpectrumTests(unittest.TestCase):
    def test_equal_energy_white_point(self):
        white = Spectrum.constant(1.0, 380.0, 780.0, 5.0)
        x, y = white.chromaticity()
        self.assertAlmostEqual(x, 1.0 / 3.0, delta=0.004)
        self.assertAlmostEqual(y, 1.0 / 3.0, delta=0.004)

    def test_planckian_d65_approximation_near_d65(self):
        x, y = d65_illuminant().chromaticity()
        # Real D65 is (0.3127, 0.3290); the 6504 K black body is close but not
        # identical because D65 is a daylight distribution.
        self.assertAlmostEqual(x, 0.3127, delta=0.004)
        self.assertAlmostEqual(y, 0.3290, delta=0.008)
        self.assertEqual(d65_illuminant().wavelengths[0], 400.0)
        self.assertEqual(len(d65_illuminant().wavelengths), 31)

    def test_algebra_and_validation(self):
        grid = Spectrum.grid()
        self.assertEqual(len(grid), 31)
        self.assertAlmostEqual(grid[1] - grid[0], SPECTRUM_STEP)
        a = Spectrum.constant(0.25)
        b = Spectrum.constant(0.5)
        self.assertEqual((a + b).values[0], 0.75)
        self.assertEqual((a * b).values[0], 0.125)
        self.assertEqual(a.scale(4.0).values[0], 1.0)
        self.assertEqual(a.mix(b, 0.5).values[0], 0.375)
        self.assertAlmostEqual(a.normalized(2.0).luminance(), 2.0, delta=1e-12)
        with self.assertRaises(SpectralError):
            Spectrum((400.0, 400.0), (1.0, 1.0))
        with self.assertRaises(SpectralError):
            Spectrum((400.0, 410.0), (-1.0, 1.0))
        with self.assertRaises(SpectralError):
            a + Spectrum.constant(1.0, 400.0, 700.0, 20.0)
        with self.assertRaises(SpectralError):
            a.mix(b, 1.5)
        with self.assertRaises(SpectralError):
            Spectrum.constant(1.0).scale(-1.0)
        with self.assertRaises(AttributeError):
            Spectrum.constant(1.0).wavelengths = ()

    def test_blackbody_to_color_normalised_and_hdr_preserved(self):
        colour = blackbody_spectrum(6500.0).to_color()
        self.assertAlmostEqual(colour.xyz()[1], 1.0, delta=1e-9)
        # Monochromatic green is outside the linear sRGB gamut and must keep a
        # negative component rather than being silently clipped.
        band = Spectrum.from_function(lambda w: 1.0 if abs(w - 530.0) < 6.0 else 0.0, 400.0, 700.0, 5.0)
        hdr = band.to_color()
        self.assertTrue(hdr.r < 0.0 or hdr.b < 0.0 or hdr.g > 1.0)
        flat = Spectrum.constant(1.0)
        self.assertAlmostEqual(flat.to_color(d65_illuminant()).g, 1.0, delta=0.01)
        with self.assertRaises(SpectralError):
            Spectrum.constant(0.0).to_color()


class ReflectanceTests(unittest.TestCase):
    def test_metameric_reconstruction_matches_targets(self):
        illuminant = d65_illuminant()
        for text in ("#808080", "#c86432", "#ffffff", "#202020"):
            with self.subTest(colour=text):
                target = Color.from_hex(text)
                spectrum, error = reflectance_for_color(target)
                self.assertLess(error, 0.02)
                self.assertEqual(spectrum.wavelengths[0], 400.0)
                self.assertEqual(len(spectrum.values), 31)
                self.assertTrue(all(0.0 <= v <= 1.0 for v in spectrum.values))
                rebuilt = spectrum.to_color(illuminant)
                for got, want in zip(rebuilt.srgb(), target.srgb()):
                    self.assertAlmostEqual(got, want, delta=0.07)
        # A mid-grey reflectance must be nearly wavelength-flat; darker greys
        # may tilt slightly because the smoothness prior dominates at low Y.
        grey, _ = reflectance_for_color(Color.from_hex("#808080"))
        self.assertLess(max(grey.values) - min(grey.values), 0.25)
        dark, _ = reflectance_for_color(Color.from_hex("#202020"))
        self.assertLess(max(dark.values) - min(dark.values), 0.25)

    def test_reconstruction_validation_and_determinism(self):
        first, error_first = reflectance_for_color(Color.from_hex("#4a8fd0"), iterations=120)
        second, error_second = reflectance_for_color(Color.from_hex("#4a8fd0"), iterations=120)
        self.assertEqual(first.values, second.values)
        self.assertEqual(error_first, error_second)
        with self.assertRaises(SpectralError):
            reflectance_for_color("not a colour")
        with self.assertRaises(SpectralError):
            reflectance_for_color(Color.from_hex("#808080"), iterations=0)
        with self.assertRaises(SpectralError):
            reflectance_for_color(Color.from_hex("#808080"), smoothness=-1.0)

    def test_kubelka_munk_is_darker_than_linear_mix(self):
        yellow = Spectrum.from_function(lambda w: 0.9 if 520.0 <= w <= 620.0 else 0.06)
        blue = Spectrum.from_function(lambda w: 0.9 if 400.0 <= w <= 480.0 else 0.06)
        linear = mix_reflectances([yellow, blue], [0.5, 0.5])
        pigment = mix_kubelka_munk([yellow, blue], [0.5, 0.5])
        linear_lum = linear.luminance()
        pigment_lum = pigment.luminance()
        self.assertLess(pigment_lum, linear_lum)
        self.assertTrue(all(0.0 <= v <= 1.0 for v in pigment.values))
        # Mixing a reflectance with itself is the identity.
        same = mix_kubelka_munk([yellow, yellow], [1.0, 3.0])
        for got, want in zip(same.values, yellow.values):
            self.assertAlmostEqual(got, want, delta=1e-3)
        with self.assertRaises(SpectralError):
            mix_kubelka_munk([yellow], [1.0, 2.0])
        with self.assertRaises(SpectralError):
            mix_kubelka_munk([yellow, yellow], [0.0, 0.0])
        with self.assertRaises(SpectralError):
            mix_kubelka_munk([yellow], [-0.5])


if __name__ == "__main__":
    unittest.main()
