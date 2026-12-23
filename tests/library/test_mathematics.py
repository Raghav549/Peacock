"""The PEACOCK-source mathematics library, checked against independent Python computations.

Every expected value here is computed by Python integers, continued fractions or
brute force, or is a worked example printed in the literature. Nothing is copied
from the output of the library itself.
"""
from __future__ import annotations

import io
import math
import random
import subprocess
import tempfile
import unittest
from fractions import Fraction
from itertools import product
from pathlib import Path

from peacock.compiler.pipeline import compile_source
from peacock.runtime.host import HostPolicy
from peacock.runtime.vm import VM
from tests.native_toolchain import CC, LINUX_X86_64, c_vm, run_native

HEADER = "उपयोग महासङ्ख्या\nउपयोग प्राचीनगणितम्\n"
SHOW_PAIR = ("कार्य युग्मम्(क: सूची<महासङ्ख्या>) -> अक्षरमाला "
             "{ प्रत्यानय महासङ्ख्या_पाठ्यम्(क[०]) + \" \" + महासङ्ख्या_पाठ्यम्(क[१]); }\n")


DEVANAGARI = str.maketrans("0123456789", "०१२३४५६७८९")


def source_number(value) -> str:
    """Numbers in PEACOCK source are written with Devanagari digits."""
    return str(value).translate(DEVANAGARI)


def main(body: str) -> str:
    return f"कार्य मुख्य() -> एकक {{\n{body}\n}}\n"


def on_reference(source: str) -> str:
    result = compile_source(source)
    if not result.ok:
        raise AssertionError(result.diagnostics.render_all(source))
    text = io.StringIO()
    VM(result.image, HostPolicy(max_steps=50_000_000), stdout=text).run()
    return text.getvalue()


class ReferenceExamples(unittest.TestCase):
    """Worked examples from the texts, on the reference VM."""

    def check(self, expression: str, expected: str):
        source = HEADER + SHOW_PAIR + main(f"मुद्रय({expression});")
        self.assertEqual(on_reference(source).rstrip("\n"), expected)

    def show(self, expression: str, expected):
        self.check(f"पाठ्यीकरण(प्राचीनगणितम्.{expression})", str(expected))

    def test_kuttaka_examples_of_the_lilavati(self):
        self.show("कुट्टकः(२२१, १९५, ६५)", [5, 6])
        self.show("कुट्टकः(१००, ६३, ९०)", [18, 30])
        self.show("कुट्टकः(१००, ६३, -९०)", [45, 70])

    def test_bhaskara_example_for_61(self):
        self.check("युग्मम्(प्राचीनगणितम्.चक्रवालम्(६१))", "1766319049 226153980")

    def test_composition_examples_of_brahmagupta(self):
        # 10² - 92·1² = 8 with itself; 9² - 83·1² = -2 finished to 82² - 83·9² = 1; 24² - 92·(5/2)² = 1 doubled.
        big = "महासङ्ख्या.नव({})".format
        self.check(f"युग्मम्(प्राचीनगणितम्.भावना(९२, {big('१०')}, {big('१')}, {big('१०')}, {big('१')}))", "192 20")
        self.check(f"युग्मम्(प्राचीनगणितम्.क्षेपसमापनम्(८३, {big('९')}, {big('१')}, -२))", "82 9")
        self.check("युग्मम्(प्राचीनगणितम्.चक्रवालभावना(९२))", "1151 120")

    def test_table_of_sine_differences(self):
        self.show("ज्याखण्डाः()", [225, 224, 222, 219, 215, 210, 205, 199, 191, 183, 174, 164,
                                    154, 143, 131, 119, 106, 93, 79, 65, 51, 37, 22, 7])

    def test_square_root_of_41_in_the_bakhshali_form(self):
        self.show("आसन्नमूलम्(४१)", [11833, 1848])
        self.show("द्विकरणी()", [577, 408])

    def test_folded_squares_of_narayana(self):
        self.show("सम्पुटभद्रम्(४, ४०)", [[17, 13, 2, 8], [1, 9, 16, 14], [18, 12, 3, 7], [4, 6, 19, 11]])
        self.show("सम्पुटभद्रम्(५, ६५)", [[14, 10, 1, 22, 18], [20, 11, 7, 3, 24], [21, 17, 13, 9, 5],
                                          [2, 23, 19, 15, 6], [8, 4, 25, 16, 12]])

    def test_cows_after_twenty_years(self):
        self.show("गोसङ्ख्या(२०)", 2745)

    def test_moric_enumeration_of_five(self):
        self.check('प्राचीनगणितम्.मात्राप्रस्तारः(५).संयोजय(" ")',
                   "लगग गलग लललग गगल ललगल लगलल गललल ललललल")

    def test_katapayadi_word(self):
        self.check('प्राचीनगणितम्.कटपयादिः("आयुरारोग्यसौख्यम्")', "1712210")

    def test_faults_instead_of_wrong_answers(self):
        for expression, text in (("कुट्टकः(६, ४, ३)", "खिलम्"), ("चक्रवालम्(४९)", "वर्गः"),
                                 ("नष्टम्(३, ९)", "प्रस्तारात् बहिः"), ('उद्दिष्टम्("गक")', "वर्णः"),
                                 ("सम्पुटभद्रम्(६, १११)", "क्रमः"), ("सम्पुटभद्रम्(४, ४१)", "गुणः"),
                                 ("माधवचापः(१.५, १०)", "अधिका"), ("भास्करज्या(१९०.०)", "अंशाः")):
            with self.subTest(expression):
                source = HEADER + main("यत्न { स्थापय _क = प्राचीनगणितम्." + expression
                                       + '; मुद्रय("अदोषः"); } गृह्ण (दोषः) { मुद्रय(दोषः); }')
                self.assertIn(text, on_reference(source))


def pell(n: int) -> tuple[int, int]:
    """Least solution of x² - n·y² = 1 from the continued fraction of √n."""
    root = math.isqrt(n)
    m, d, a = 0, 1, root
    p0, p, q0, q = 1, a, 0, 1
    while p * p - n * q * q != 1:
        m = d * a - m
        d = (n - m * m) // d
        a = (root + m) // d
        p0, p, q0, q = p, a * p + p0, q, a * q + q0
    return p, q


def quotient(a: int, b: int) -> int:
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


@unittest.skipUnless(LINUX_X86_64, "needs the native compiler")
class NativeProperties(unittest.TestCase):
    def output(self, source: str, data: str = "") -> list[str]:
        run = run_native(HEADER + SHOW_PAIR + source, "प", data=data.encode(), timeout=300)
        self.assertEqual(run.returncode, 0, run.stderr.decode("utf-8", "replace")[:500])
        return run.stdout.decode().splitlines()

    def test_big_integers_against_python(self):
        rng = random.Random(20261223)

        def number() -> int:
            digits = rng.choice([1, 2, 9, 10, 18, 19, 27, 40, 90, 200])
            block = 10 ** 9
            value = rng.randrange(10 ** digits) if rng.random() < 0.7 else rng.choice(
                [10 ** digits - 1, 10 ** digits, block ** (digits // 9 + 1) // 2,
                 block ** (digits // 9 + 1) - block ** (digits // 9)])
            return value if rng.random() < 0.6 else -value

        calls, expected = [], []
        for index in range(400):
            a, b = number(), number() or 7
            if index % 4 == 0:
                a = b * number() + rng.choice([-1, 0, 1])
            exponent, modulus = abs(b) % 10 ** 30, abs(number()) + 1
            calls.append(f'कार्य प{index}() -> एकक {{ परीक्षा("{a}", "{b}", "{exponent}", "{modulus}"); }}'.translate(DEVANAGARI))
            q = quotient(a, b)
            expected += map(str, (a + b, a - b, a * b, q, a - b * q, math.gcd(a, b), math.isqrt(abs(a)),
                                  pow(a, exponent, modulus), (a > b) - (a < b)))
        body = "\n".join(f"प{i}();" for i in range(400)).translate(DEVANAGARI)
        source = "\n".join(calls) + """
कार्य परीक्षा(क: अक्षरमाला, ख: अक्षरमाला, घातः: अक्षरमाला, मापः: अक्षरमाला) -> एकक {
    स्थापय अ = महासङ्ख्या.पाठात्(क);
    स्थापय ब = महासङ्ख्या.पाठात्(ख);
    स्थापय भागौ = अ.भागः(ब);
    प्रति फलम् मध्ये [अ.योगः(ब), अ.अन्तरम्(ब), अ.गुणनम्(ब), भागौ[०], भागौ[१], अ.महत्तमः(ब), अ.परिमाणम्().मूलम्(),
            अ.घातशेषः(महासङ्ख्या.पाठात्(घातः), महासङ्ख्या.पाठात्(मापः))] { मुद्रय(फलम्.पाठ्यम्()); }
    मुद्रय(पाठ्यीकरण(अ.तुलना(ब)));
}
""" + main(body)
        self.assertEqual(self.output(source), expected)

    def test_big_integer_edges(self):
        self.assertEqual(self.output(main("""
    मुद्रय(महासङ्ख्या.नव(-९२२३३७२०३६८५४७७५८०७ - १).पाठ्यम्());
    मुद्रय(पाठ्यीकरण(महासङ्ख्या.पाठात्("-9223372036854775808").पूर्णाङ्कः()));
    मुद्रय(महासङ्ख्या.पाठात्("-000").पाठ्यम्());
    यत्न { मुद्रय(पाठ्यीकरण(महासङ्ख्या.पाठात्("9223372036854775808").पूर्णाङ्कः())); } गृह्ण (दोषः) { मुद्रय("अतिप्रवाहः"); }
    यत्न { मुद्रय(महासङ्ख्या.नव(१).भागफलम्(महासङ्ख्या.नव(०)).पाठ्यम्()); } गृह्ण (दोषः) { मुद्रय(दोषः); }
    यत्न { मुद्रय(महासङ्ख्या.पाठात्("१२क").पाठ्यम्()); } गृह्ण (दोषः) { मुद्रय(दोषः); }""")),
            ["-9223372036854775808", "-9223372036854775808", "0", "अतिप्रवाहः",
             "महासङ्ख्या: शून्येन भागः", "महासङ्ख्या: अवैधः अङ्कः क"])

    def test_cakravala_gives_the_least_solution(self):
        numbers = [n for n in range(2, 1101) if math.isqrt(n) ** 2 != n]
        lines = self.output(main("""
    प्रति प्र मध्ये २..११०१ {
        स्थापय मूलम् = प्राचीनगणितम्.वर्गमूलम्(प्र);
        यदि मूलम्[१] != ० {
            मुद्रय(युग्मम्(प्राचीनगणितम्.चक्रवालम्(प्र)) + " " + युग्मम्(प्राचीनगणितम्.चक्रवालभावना(प्र)));
        }
    }"""))
        self.assertEqual(len(lines), len(numbers))
        for n, line in zip(numbers, lines):
            x, y = pell(n)
            self.assertEqual(line, f"{x} {y} {x} {y}", n)

    def test_kuttaka_against_brute_force(self):
        lines = self.output(main("""
    प्रति अ मध्ये १..२५ { प्रति ब मध्ये १..२५ { प्रति क्ष मध्ये -३०..३१ {
        यदि क्ष % प्राचीनगणितम्.महत्तमः(अ, ब) == ० {
            मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.कुट्टकः(अ, ब, क्ष)) + पाठ्यीकरण(प्राचीनगणितम्.स्थिरकुट्टकः(अ, ब, क्ष)));
        }
    } } }"""))
        expected = []
        for a, b, c in product(range(1, 25), range(1, 25), range(-30, 31)):
            if c % math.gcd(a, b) == 0:
                x = next(x for x in range(b) if (a * x + c) % b == 0)
                expected.append(f"{[x, (a * x + c) // b]}" * 2)
        self.assertEqual(lines, expected)

    def test_kuttaka_with_two_remainders(self):
        lines = self.output(main("""
    प्रति अ मध्ये १..१४ { प्रति ब मध्ये १..१४ { प्रति क मध्ये ०..अ { प्रति ख मध्ये ०..ब {
        यदि (क - ख) % प्राचीनगणितम्.महत्तमः(अ, ब) == ० {
            मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.साग्रकुट्टकः(अ, क, ब, ख)));
        }
    } } } }"""))
        expected = [str(next(n for n in range(a * b) if n % a == r and n % b == s))
                    for a in range(1, 14) for b in range(1, 14) for r in range(a) for s in range(b)
                    if (r - s) % math.gcd(a, b) == 0]
        self.assertEqual(lines, expected)

    def test_digit_by_digit_roots(self):
        rng = random.Random(4)
        numbers = list(range(0, 1200)) + [rng.randrange(2 ** rng.randrange(8, 63)) for _ in range(300)]
        numbers += [k * k + d for k in (999, 10 ** 6, 3037000499) for d in (-1, 0)]
        numbers += [k ** 3 + d for k in (999, 10 ** 5, 2097151) for d in (-1, 0)] + [2 ** 63 - 1]
        half = len(numbers) // 2
        lines = self.output(
            f"कार्य क() -> सूची<पूर्णाङ्क> {{ प्रत्यानय {source_number(numbers[:half])}; }}\n"
            f"कार्य ख() -> सूची<पूर्णाङ्क> {{ प्रत्यानय {source_number(numbers[half:])}; }}\n"
            + main("""
    प्रति सूचिका मध्ये [क(), ख()] { प्रति स मध्ये सूचिका {
        मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.वर्गमूलम्(स)) + पाठ्यीकरण(प्राचीनगणितम्.घनमूलम्(स)));
    } }"""))
        for n, line in zip(numbers, lines, strict=True):
            square = math.isqrt(n)
            cube = next(k for k in range(max(0, round(n ** (1 / 3)) - 2), 2097153) if (k + 1) ** 3 > n)
            self.assertEqual(line, f"{[square, n - square ** 2]}{[cube, n - cube ** 3]}", n)

    def test_enumeration_of_metres(self):
        lines = self.output(main("""
    प्रति प मध्ये ०..९ {
        मुद्रय(प्राचीनगणितम्.प्रस्तारः(प).संयोजय(","));
        मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.मेरुपङ्क्तिः(प)));
        स्थापय नष्टानि: सूची<अक्षरमाला> = [];
        प्रति वृत्तम् मध्ये प्राचीनगणितम्.प्रस्तारः(प) {
            नष्टानि.योजय(प्राचीनगणितम्.नष्टम्(प, प्राचीनगणितम्.उद्दिष्टम्(वृत्तम्)));
        }
        मुद्रय(नष्टानि.संयोजय(","));
        मुद्रय(प्राचीनगणितम्.मात्राप्रस्तारः(प).संयोजय(","));
        मुद्रय(प्राचीनगणितम्.मात्रासङ्ख्या(प).पाठ्यम्() + " " + प्राचीनगणितम्.वृत्तसङ्ख्या(प * ५०).पाठ्यम्());
    }"""))
        for n in range(9):
            rows, meru, back, moric, counts = lines[5 * n:5 * n + 5]
            # Guru before laghu, the first syllable varying fastest.
            table = ["".join(reversed(row)) for row in product("गल", repeat=n)]
            self.assertEqual(rows, ",".join(table))
            self.assertEqual(back, rows)
            self.assertEqual(meru, str([math.comb(n, k) for k in range(n + 1)]))
            valid = {"".join(m) for k in range(n + 1) for m in product("गल", repeat=k)
                     if sum(2 if s == "ग" else 1 for s in m) == n}
            # Compared from the right, guru comes before laghu here too.
            self.assertEqual(moric, ",".join(sorted(valid, key=lambda m: m[::-1])))
            self.assertEqual(counts, f"{len(valid)} {2 ** (50 * n)}")

    def test_series_sums_and_counts(self):
        lines = self.output(main("""
    प्रति प मध्ये ०..४१ {
        मुद्रय(पाठ्यीकरण([प्राचीनगणितम्.चितिघनः(प), प्राचीनगणितम्.वर्गचितिघनः(प), प्राचीनगणितम्.घनचितिघनः(प), प्राचीनगणितम्.गोसङ्ख्या(प)]));
        स्थापय भङ्गाः: सूची<पूर्णाङ्क> = [];
        स्थापय वाराः: सूची<पूर्णाङ्क> = [];
        प्रति क मध्ये ०..८ { भङ्गाः.योजय(प्राचीनगणितम्.भङ्गसङ्ख्या(प, क)); वाराः.योजय(प्राचीनगणितम्.वारसङ्कलितम्(प, क)); }
        मुद्रय(पाठ्यीकरण(भङ्गाः) + पाठ्यीकरण(वाराः));
    }
    प्रति ब मध्ये १..६ { मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.सामासिकीपङ्क्तिः(ब, २०))); }"""))
        herd = [1, 2, 3]
        while len(herd) < 41:
            herd.append(herd[-1] + herd[-3])
        repeated = [[0] + [1] * 40]
        for _ in range(9):
            previous = repeated[-1]
            repeated.append([sum(previous[:n + 1]) for n in range(41)])
        for n in range(41):
            self.assertEqual(lines[2 * n], str([
                sum(k * (k + 1) // 2 for k in range(n + 1)), sum(k * k for k in range(n + 1)),
                sum(k ** 3 for k in range(n + 1)), herd[n]]))
            self.assertEqual(lines[2 * n + 1], str([math.comb(n, k) for k in range(8)])
                             + str([repeated[k + 1][n] for k in range(8)]))
        for q, line in enumerate(lines[82:], 1):
            row = [1, 1]
            while len(row) < 20:
                row.append(sum(row[-q:]))
            self.assertEqual(line, str(row))

    def test_unit_fractions(self):
        lines = self.output(main("""
    प्रति प मध्ये २..३० { मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.रूपविभागः(प))); }
    प्रति ह मध्ये २..१६ { प्रति अ मध्ये १..ह { मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.भिन्नविभागः(अ, ह))); } }"""))
        rows = [[int(x) for x in line.strip("[]").split(",")] for line in lines]
        for n, row in zip(range(2, 30), rows):
            self.assertEqual((len(row), sum(Fraction(1, d) for d in row)), (n, 1))
        for (h, a), row in zip([(h, a) for h in range(2, 16) for a in range(1, h)], rows[28:], strict=True):
            self.assertEqual(sum(Fraction(1, d) for d in row), Fraction(a, h))
            self.assertEqual(len(set(row)), len(row))

    def test_folded_squares_are_magic(self):
        orders = [3, 4, 5, 7, 8, 9, 11, 12, 16, 20]
        lines = self.output(main("\n".join(
            f"मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.सम्पुटभद्रम्({source_number(n)}, {source_number(n * (n * n + 1) // 2)})));" for n in orders)))
        for n, line in zip(orders, lines, strict=True):
            square = [[int(x) for x in row.split(",")] for row in line.strip("[]").split("], [")]
            total = n * (n * n + 1) // 2
            self.assertEqual(sorted(sum(square, [])), list(range(1, n * n + 1)), n)
            lanes = square + [list(column) for column in zip(*square)]
            diagonals = [[square[i][(s + d * i) % n] for i in range(n)] for s in range(n) for d in (1, -1)]
            principal = [[square[i][i] for i in range(n)], [square[i][n - 1 - i] for i in range(n)]]
            lanes += diagonals if n % 4 == 0 else principal
            self.assertEqual({sum(lane) for lane in lanes}, {total}, n)

    def test_digits_of_pi(self):
        # Machin's formula, independent of the √12 series.
        def arctan_inverse(x: int, unity: int) -> int:
            term = total = unity // x
            k, sign = 3, -1
            while term:
                term //= x * x
                total += sign * (term // k)
                k, sign = k + 2, -sign
            return total

        unity = 10 ** 420
        digits = str((4 * (4 * arctan_inverse(5, unity) - arctan_inverse(239, unity))))[:401]
        self.assertEqual(self.output(main("मुद्रय(प्राचीनगणितम्.परिध्यङ्काः(४००));")), [f"3.{digits[1:]}"])

    def test_decimal_rules(self):
        lines = [float(x) for x in self.output(main("""
    प्रति अं मध्ये ०..१८१ { मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.भास्करज्या(दशमलवीकरण(अं)))); }
    प्रति क मध्ये ०..२५ { मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.आर्यभटज्या(२२५.० * दशमलवीकरण(क)))); }
    प्रति क मध्ये ०..९१ { मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.खण्डखाद्यज्या(६०.० * दशमलवीकरण(क)))); }
    प्रति सं मध्ये ०..४ { मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.माधवपरिधिः(५०, सं))); }
    मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.माधवशीघ्रपरिधिः(२१)));
    प्रति क मध्ये -६..७ {
        स्थापय य = दशमलवीकरण(क) / ४.०;
        मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.माधवज्या(य, १५)));
        मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.माधवकोटिज्या(य, १५)));
        मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.माधवचापः(य / २.०, ८०)));
    }
    मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.चतुर्भुजफलम्(१३.०, १४.०, १५.०, ०.०)));"""))]
        degrees, lines = lines[:181], lines[181:]
        worst = max(abs(v - math.sin(math.radians(d))) for d, v in enumerate(degrees))
        self.assertLess(worst, 0.00166)  # the known maximum error of the rule is about 0.0016
        self.assertGreater(worst, 0.0015)
        table, lines = lines[:25], lines[25:]
        for k, value in enumerate(table):
            self.assertLess(abs(value - 3438 * math.sin(math.radians(3.75 * k))), 1.0)
        interpolated, lines = lines[:91], lines[91:]
        second = max(abs(v - 150 * math.sin(math.radians(d))) for d, v in enumerate(interpolated))
        self.assertLess(second, 0.75)
        errors = [abs(v - math.pi) for v in lines[:4]]
        self.assertEqual(errors, sorted(errors, reverse=True))
        self.assertLess(errors[3], 1e-11)
        # Twenty-one terms give the published 3.14159265359 when cut after eleven places.
        self.assertEqual(f"{lines[4]:.15f}"[:13], "3.14159265359")
        self.assertLess(abs(lines[4] - math.pi), 1e-11)
        for k, row in enumerate(zip(*[iter(lines[5:44])] * 3, strict=True), -6):
            x = k / 4
            self.assertAlmostEqual(row[0], math.sin(x), places=14)
            self.assertAlmostEqual(row[1], math.cos(x), places=14)
            self.assertAlmostEqual(row[2], math.atan(x / 2), places=12)
        self.assertEqual(lines[44], 84.0)

    def test_cyclic_quadrilateral_from_a_circle(self):
        rng = random.Random(9)
        cases, body = [], []
        for _ in range(60):
            angles = sorted(rng.uniform(0, 2 * math.pi) for _ in range(4))
            points = [(7 * math.cos(t), 7 * math.sin(t)) for t in angles]
            sides = [math.dist(points[i], points[(i + 1) % 4]) for i in range(4)]
            if min(sides) < 0.05:
                continue
            area = abs(sum(points[i][0] * points[(i + 1) % 4][1] - points[(i + 1) % 4][0] * points[i][1]
                           for i in range(4))) / 2
            # The first diagonal joins the ends of the sides a, b.
            cases.append((area, math.dist(points[0], points[2]), math.dist(points[1], points[3])))
            text = ", ".join(source_number(f"{side:.17f}") for side in sides)
            body.append(f"मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.चतुर्भुजफलम्({text})) + \" \" + "
                        f"पाठ्यीकरण(प्राचीनगणितम्.कर्णौ({text})));")
        for case, line in zip(cases, self.output(main("\n".join(body))), strict=True):
            for got, want in zip(line.replace("[", "").replace("]", "").replace(",", "").split(), case, strict=True):
                self.assertAlmostEqual(float(got), want, places=6)


@unittest.skipUnless(LINUX_X86_64 and CC, "needs the native compiler and a C compiler")
class BackendAgreement(unittest.TestCase):
    def test_library_program_gives_the_same_text_everywhere(self):
        source = HEADER + SHOW_PAIR + main("""
    मुद्रय(युग्मम्(प्राचीनगणितम्.चक्रवालभावना(१०९)));
    मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.सम्पुटभद्रम्(८, २६०)));
    मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.प्रस्तारः(४)));
    मुद्रय(प्राचीनगणितम्.परिध्यङ्काः(२०));
    मुद्रय(पाठ्यीकरण(प्राचीनगणितम्.माधवपरिधिः(३०, ३)));
    मुद्रय(महासङ्ख्या_पाठ्यम्(महासङ्ख्या.क्रमगुणितम्(३०)));""")
        expected = on_reference(source)
        native = run_native(source)
        self.assertEqual((native.returncode, native.stdout.decode()), (0, expected))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "प.सूत्र"
            path.write_text(source, encoding="utf-8")
            machine = subprocess.run([str(c_vm()), path.name], cwd=folder, capture_output=True, timeout=120)
        self.assertEqual(machine.stdout.decode(), expected, machine.stderr.decode("utf-8", "replace"))


if __name__ == "__main__":
    unittest.main()
