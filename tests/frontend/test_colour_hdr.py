"""Plan D: chromatic adaptation (CAT02) and tone mapping (ACES/Reinhard).

Every published reference row must match within tolerance; the property
tests pin the invariants (white maps to white, round-trips, monotonicity,
gamut containment).
"""

from __future__ import annotations

import unittest
from fractions import Fraction

from peacock.frontend.colour import (
    GAMUTS,
    Color,
    ColorError,
    WHITE_POINTS,
    _linear_rgb_to_xyz,
    adapt,
    cat02_adapt,
    chromaticity,
    delta_e_2000,
    rgb_to_xyz,
    tone_map,
    tone_map_aces,
    tone_map_reinhard,
    white_point,
    xyz_to_rgb,
)
from peacock.runtime.errors import VMFault
from tests.frontend import vectors_colour as vectors
from tests.support import run_source


class WhitePointTests(unittest.TestCase):
    def test_white_points_match_cie_reference(self):
        for name, expect in vectors.WHITE_POINTS.items():
            with self.subTest(white=name):
                got = white_point(name)
                for g, e in zip(got, expect):
                    self.assertAlmostEqual(g, e, places=7)

    def test_unknown_white_point_raises(self):
        with self.assertRaises(ColorError):
            white_point("F99")

    def test_chromaticity_of_standard_whites(self):
        # D65 was defined from xy = (0.3127, 0.3290); round-trip recovers it.
        x, y = chromaticity(white_point("D65"))
        self.assertAlmostEqual(x, 0.3127, places=6)
        self.assertAlmostEqual(y, 0.3290, places=6)
        x, y = chromaticity(white_point("E"))
        self.assertAlmostEqual(x, 1.0 / 3.0, places=6)
        self.assertAlmostEqual(y, 1.0 / 3.0, places=6)

    def test_chromaticity_of_zero_tristimulus_raises(self):
        with self.assertRaises(ColorError):
            chromaticity((0.0, 0.0, 0.0))


class Cat02AdaptationTests(unittest.TestCase):
    def test_adaptations_match_reference_within_1e4(self):
        # Acceptance: chromatic adaptation converts under illuminants within 1e-4.
        worst = 0.0
        for src, dst, label, xyz_in, expect in vectors.CAT02_ADAPTATIONS:
            with self.subTest(src=src, dst=dst, colour=label):
                got = cat02_adapt(xyz_in, src, dst)
                error = max(abs(g - e) for g, e in zip(got, expect))
                worst = max(worst, error)
                self.assertLess(error, 1e-4)
        self.assertLess(worst, 1e-6)  # actually ~3e-8 against colour-science

    def test_source_white_maps_exactly_to_destination_white(self):
        for src, dst, got, expect in vectors.CAT02_WHITE_MAPS:
            with self.subTest(src=src, dst=dst):
                direct = cat02_adapt(WHITE_POINTS[src], src, dst)
                for g, e in zip(direct, expect):
                    self.assertAlmostEqual(g, e, places=6)

    def test_round_trip_is_identity(self):
        for src, dst in [("D65", "D50"), ("A", "D65"), ("C", "E"), ("D75", "D65")]:
            with self.subTest(src=src, dst=dst):
                xyz = (0.31, 0.24, 0.12)
                there = cat02_adapt(xyz, src, dst)
                back = cat02_adapt(there, dst, src)
                for g, e in zip(back, xyz):
                    self.assertAlmostEqual(g, e, places=9)

    def test_adapt_color_round_trips(self):
        original = Color.from_hex("#c86432")
        there = adapt(original, "D50", "D65")
        back = adapt(there, "D65", "D50")
        for g, e in zip(back.srgb(), original.srgb()):
            self.assertAlmostEqual(g, e, places=6)

    def test_adapt_color_changes_the_stimulus(self):
        original = Color.from_hex("#c86432")
        adapted = adapt(original, "A", "D65")
        self.assertGreater(
            max(abs(a - b) for a, b in zip(adapted.srgb(), original.srgb())), 1e-3
        )


class ToneMappingTests(unittest.TestCase):
    def test_aces_matches_published_fit(self):
        for x_str, y_frac, expect in vectors.ACES_NARKOWICZ:
            with self.subTest(x=x_str):
                x = float(Fraction(x_str))
                got = tone_map_aces(x, clamp=False)
                self.assertAlmostEqual(got, expect, places=7)
                # and against the exact rational evaluation
                self.assertAlmostEqual(got, float(Fraction(y_frac)), places=9)

    def test_aces_is_monotonic_and_bounded(self):
        previous = -1.0
        x = 0.0
        while x <= 6.0:
            y = tone_map_aces(x)  # clamped form used by tone_map()
            self.assertGreaterEqual(y, previous)
            self.assertGreaterEqual(y, 0.0)
            self.assertLessEqual(y, 1.0)
            previous = y
            x += 0.25
        self.assertGreater(previous, 0.99)  # large input clamps to ~1
        self.assertEqual(tone_map_aces(0.0), 0.0)
        self.assertEqual(tone_map_aces(-3.0), 0.0)

    def test_reinhard_matches_reference(self):
        for x_str, y_frac, expect in vectors.REINHARD:
            with self.subTest(x=x_str):
                x = float(Fraction(x_str))
                self.assertAlmostEqual(
                    tone_map_reinhard(x, clamp=False), expect, places=7
                )
                self.assertAlmostEqual(
                    tone_map_reinhard(x, clamp=False), float(Fraction(y_frac)), places=12
                )

    def test_reinhard_extended_matches_reference_and_hits_white(self):
        for x_str, y_frac, expect in vectors.REINHARD_EXTENDED_LW4:
            with self.subTest(x=x_str):
                x = float(Fraction(x_str))
                got = tone_map_reinhard(x, white=4.0, clamp=False)
                self.assertAlmostEqual(got, expect, places=7)
        # The extended curve reaches exactly 1 at x = white.
        self.assertAlmostEqual(tone_map_reinhard(4.0, white=4.0, clamp=False), 1.0, places=12)
        with self.assertRaises(ColorError):
            tone_map_reinhard(1.0, white=0.0)

    def test_reinhard_is_monotonic(self):
        previous = -1.0
        for i in range(0, 200):
            x = i * 0.25
            y = tone_map_reinhard(x)
            self.assertGreaterEqual(y, previous)
            previous = y

    def test_tone_map_color_is_in_gamut(self):
        hdr = Color(2.0, 4.0, 0.5)  # scene-linear HDR
        for method in ("aces", "reinhard"):
            with self.subTest(method=method):
                ldr = tone_map(hdr, method)
                self.assertTrue(ldr.in_gamut())
                for channel in (ldr.r, ldr.g, ldr.b):
                    self.assertGreaterEqual(channel, 0.0)
                    self.assertLessEqual(channel, 1.0)
                # channel order preserved (brightest stays brightest)
                self.assertGreater(ldr.g, ldr.r)
                self.assertGreater(ldr.r, ldr.b)

    def test_tone_map_rejects_unknown_method(self):
        with self.assertRaises(ColorError):
            tone_map(Color(1.0, 1.0, 1.0), "hable")


class DeltaEReferenceTests(unittest.TestCase):
    def test_delta_e_2000_matches_reference(self):
        # Includes the Sharma boundary pair with dH exactly -180 degrees,
        # which regressed when the Lab round-trip drifted by ~1e-5.
        for lab1, lab2, expect in vectors.DELTA_E_2000:
            with self.subTest(lab1=lab1, lab2=lab2):
                a = Color.from_lab(*lab1)
                b = Color.from_lab(*lab2)
                self.assertAlmostEqual(delta_e_2000(a, b), expect, places=5)

    def test_lab_round_trip_is_exact(self):
        lab = (50.0, 2.49, -0.001)
        back = Color.from_lab(*lab).lab()
        for g, e in zip(back, lab):
            self.assertAlmostEqual(g, e, places=9)


class WideGamutTests(unittest.TestCase):
    def test_matrices_match_reference(self):
        for name, matrix in vectors.GAMUT_MATRICES.items():
            for row_index, expect in enumerate(matrix):
                with self.subTest(gamut=name, row=row_index):
                    for g, e in zip(GAMUTS[name][row_index], expect):
                        self.assertAlmostEqual(g, e, places=9)

    def test_conversion_samples_match_reference(self):
        # colour-science cross-check rows for Display-P3 and Rec.2020.
        for gamut, rgb, expect in vectors.GAMUT_SAMPLES:
            with self.subTest(gamut=gamut, rgb=rgb):
                got = rgb_to_xyz(*rgb, gamut=gamut)
                for g, e in zip(got, expect):
                    self.assertAlmostEqual(g, e, places=6)

    def test_round_trips_within_1e6(self):
        # Acceptance: P3/Rec.2020 round-trips within 1e-6.
        for gamut in GAMUTS:
            for rgb in [(1.0, 0.0, 0.0), (0.2, 0.5, 0.8), (0.9, 0.1, 0.4)]:
                with self.subTest(gamut=gamut, rgb=rgb):
                    back = xyz_to_rgb(*rgb_to_xyz(*rgb, gamut=gamut), gamut=gamut)
                    for g, e in zip(back, rgb):
                        self.assertAlmostEqual(g, e, places=6)

    def test_srgb_entry_matches_module_matrix(self):
        rgb = (0.3, 0.6, 0.9)
        self.assertEqual(rgb_to_xyz(*rgb), _linear_rgb_to_xyz(*rgb))

    def test_white_is_common_across_gamuts(self):
        # The colour-science wide-gamut matrices land on WHITE_POINTS["D65"]
        # to ~1e-8. The module's canonical 7 dp sRGB matrix sums to the
        # older D65 estimate (0.95047, 1, 1.08883), which differs by
        # 2.3e-4 in Z — allow 3e-4 for that historical data split.
        for gamut in GAMUTS:
            with self.subTest(gamut=gamut):
                xyz = rgb_to_xyz(1.0, 1.0, 1.0, gamut=gamut)
                tolerance = 1e-6 if gamut != "srgb" else 3e-4
                for g, e in zip(xyz, WHITE_POINTS["D65"]):
                    self.assertLess(abs(g - e), tolerance)

    def test_unknown_gamut_raises(self):
        with self.assertRaises(ColorError):
            rgb_to_xyz(1.0, 1.0, 1.0, gamut="prophoto")
        with self.assertRaises(ColorError):
            xyz_to_rgb(0.5, 0.5, 0.5, gamut="prophoto")


class ColourNativeTests(unittest.TestCase):
    """Language surface: रङ्ग.सामञ्जस्य (adapt) and रङ्ग.प्रकाशमापन (tone_map)."""

    def test_adapt_and_tone_map_natives(self):
        source = (
            "उपयोग रङ्ग;\n"
            "कार्य मुख्य() {\n"
            '  स्थापय क = रङ्ग.षोडशात्("#c86432");\n'
            '  स्थापय अनु = रङ्ग.सामञ्जस्य(क, "D50");\n'
            "  मुद्रय(रङ्ग.शैलीपाठ्य(अनु));\n"
            '  स्थापय साय = रङ्ग.प्रकाशमापन(क, "aces");\n'
            "  मुद्रय(रङ्ग.शैलीपाठ्य(साय));\n"
            "  मुद्रय(रङ्ग.वर्णान्तर(क, अनु));\n"
            "}\n"
        )
        output, _outcome, _vm = run_source(source)
        lines = output.strip().splitlines()
        self.assertEqual(lines[0], "rgb(208 98 34)")  # CAT02 D65 -> D50
        self.assertEqual(lines[1], "rgb(231 153 62)")  # ACES-mapped
        self.assertAlmostEqual(float(lines[2]), 2.679, places=3)

    def test_unknown_tone_method_faults(self):
        source = (
            "उपयोग रङ्ग;\n"
            "कार्य मुख्य() {\n"
            '  रङ्ग.प्रकाशमापन(रङ्ग.षोडशात्("#ffffff"), "hable");\n'
            "}\n"
        )
        with self.assertRaises(VMFault) as caught:
            run_source(source)
        self.assertEqual(caught.exception.code, "PE7001")

    def test_unknown_white_faults(self):
        source = (
            "उपयोग रङ्ग;\n"
            "कार्य मुख्य() {\n"
            '  रङ्ग.सामञ्जस्य(रङ्ग.षोडशात्("#ffffff"), "F99");\n'
            "}\n"
        )
        with self.assertRaises(VMFault) as caught:
            run_source(source)
        self.assertEqual(caught.exception.code, "PE7001")


if __name__ == "__main__":
    unittest.main()
