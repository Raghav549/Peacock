"""Native (सङ्कलक) coverage of the expanded अङ्क/तर्क command catalogue.

The 1,153 expanded commands of `peacock.math.catalog` are parameterised by an
index written in Devanagari digits (``अङ्क.अभाज्य_२५``, ``तर्क.सत्यत्रिक_१७०``).
सङ्कलक resolves these names itself, passes the index to a native PEACOCK
runtime function and emits the call, so a program compiled to a static ELF
executable uses no Python and no library bundle for them.

The tests below compile *one* program that invokes every catalogued command with
the catalogue's own canonical arguments, run it, and compare each printed line
with the Python reference `expected_value`.  Factorials are compared as exact
decimal text: the native runtime returns the digits as `अक्षरमाला`, because the
64-bit native integer representation cannot hold 21! or larger (see
docs/sankalak.md).
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from peacock.math.catalog import COMMANDS, expected_value
from tests.native_toolchain import sankalak
from tests.support import REPO_ROOT

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine() in ("x86_64", "AMD64")

TRUTH_ARGUMENTS = "सत्य, असत्य, सत्य"
DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def deva(number: int) -> str:
    return str(number).translate(str.maketrans("0123456789", "०१२३४५६७८९"))


def call_source(spec) -> str:
    """The Sanskrit call for *spec* using the catalogue's canonical arguments."""
    if spec.binding["op"] == "truth3":
        return f"{spec.source}({TRUTH_ARGUMENTS})"
    return f"{spec.source}()"


def expected_line(spec) -> str:
    value = expected_value(spec)
    if isinstance(value, bool):
        return "सत्य" if value else "असत्य"
    if isinstance(value, float):
        return repr(value)
    return str(value)


def sweep_program() -> str:
    lines = ["प्रकरण स्वीप", "कार्य मुख्य() -> एकक {"]
    for spec in COMMANDS.values():
        call = call_source(spec)
        if spec.binding["op"] == "factorial":
            lines.append(f"    मुद्रय({call});")
        else:
            lines.append(f"    मुद्रय(पाठ्यीकरण({call}));")
    lines.append("}")
    return "\n".join(lines) + "\n"


@unittest.skipUnless(LINUX_X86_64 and shutil.which("gzip"), "needs Linux x86-64 and gzip")
class NativeCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dir = Path(tmp.name)
        cls.compiler = sankalak()

    def compile(self, source: str, name: str) -> subprocess.CompletedProcess:
        path = self.dir / f"{name}.सूत्र"
        path.write_text(source, encoding="utf-8")
        return subprocess.run([str(self.compiler), path.name, "-o", str(self.dir / name)],
                              cwd=self.dir, capture_output=True, timeout=120)

    def run_program(self, source: str, name: str = "p") -> subprocess.CompletedProcess:
        built = self.compile(source, name)
        self.assertEqual(built.returncode, 0, built.stdout.decode() + built.stderr.decode())
        return subprocess.run([str(self.dir / name)], cwd=self.dir, capture_output=True,
                              env={}, timeout=120)

    def body(self, statement: str) -> str:
        return f"प्रकरण परीक्षा\nकार्य मुख्य() -> एकक {{\n    {statement}\n}}\n"

    def test_catalog_size(self):
        """The expanded catalogue holds exactly the 1,153 documented commands."""
        self.assertEqual(len(COMMANDS), 1153)
        self.assertEqual({spec.provenance for spec in COMMANDS.values()}, {"conventional"})
        families = {}
        for spec in COMMANDS.values():
            families[spec.family] = families.get(spec.family, 0) + 1
        self.assertEqual(families, {"primes": 300, "factorials": 149, "unit-fractions": 199,
                                    "radicals": 249, "truth-functions": 256})

    def test_every_expanded_command_is_native_and_correct(self):
        """One program calls all 1,153 expanded commands; every value matches Python."""
        result = self.run_program(sweep_program(), "sweep")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        got = result.stdout.decode("utf-8").splitlines()
        want = [expected_line(spec) for spec in COMMANDS.values()]
        self.assertEqual(len(got), len(want))
        for spec, produced, expected in zip(COMMANDS.values(), got, want):
            self.assertEqual(produced, expected, f"{spec.source} in the native backend")

    def test_sample_values_are_exact(self):
        """Spot checks across the five families, including the largest indices."""
        program = "\n".join([
            "प्रकरण परीक्षा",
            "कार्य मुख्य() -> एकक {",
            "    मुद्रय(पाठ्यीकरण(अङ्क.अभाज्य_३००()));",
            "    मुद्रय(अङ्क.क्रमगुणन_१५०());",
            "    मुद्रय(पाठ्यीकरण(अङ्क.भिन्नाङ्क_२००()));",
            "    मुद्रय(पाठ्यीकरण(अङ्क.अङ्कमूल_२५०()));",
            "    मुद्रय(पाठ्यीकरण(तर्क.सत्यत्रिक_२५५(सत्य, सत्य, सत्य)));",
            "}",
        ]) + "\n"
        result = self.run_program(program, "sample")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        lines = result.stdout.decode("utf-8").splitlines()
        import math
        self.assertEqual(lines[0], str(1987))
        self.assertEqual(lines[1], str(math.factorial(150)))
        self.assertEqual(lines[2], repr(1.0 / 200))
        self.assertEqual(lines[3], repr(math.sqrt(250)))
        self.assertEqual(lines[4], "सत्य")

    def test_out_of_range_index_is_rejected(self):
        cases = [
            ("अङ्क.अभाज्य_०()", "अङ्क.अभाज्य सीमा १..३००"),
            ("अङ्क.अभाज्य_३०१()", "अङ्क.अभाज्य सीमा १..३००"),
            ("अङ्क.क्रमगुणन_१()", "अङ्क.क्रमगुणन सीमा २..१५०"),
            ("अङ्क.क्रमगुणन_१५१()", "अङ्क.क्रमगुणन सीमा २..१५०"),
            ("अङ्क.भिन्नाङ्क_१()", "अङ्क.भिन्नाङ्क सीमा २..२००"),
            ("अङ्क.अङ्कमूल_२५१()", "अङ्क.अङ्कमूल सीमा २..२५०"),
            ("तर्क.सत्यत्रिक_२५६(सत्य, सत्य, सत्य)", "तर्क.सत्यत्रिक सीमा ०..२५५"),
        ]
        for index, (expression, message) in enumerate(cases):
            with self.subTest(expression=expression):
                result = self.compile(self.body(f"मुद्रय(पाठ्यीकरण({expression}));"), f"bad{index}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr.decode("utf-8", "replace"))

    def test_unknown_family_and_missing_index_are_rejected(self):
        cases = [
            ("अङ्क.अक्षर_१()", "अज्ञातविधिः अङ्क.अक्षर_१"),
            ("अङ्क.अभाज्य()", "उपसर्ग_सङ्ख्या अपेक्षिता"),
            ("तर्क.द्विचर_१(सत्य, सत्य)", "अज्ञातविधिः तर्क.द्विचर_१"),
        ]
        for index, (expression, message) in enumerate(cases):
            with self.subTest(expression=expression):
                result = self.compile(self.body(f"मुद्रय(पाठ्यीकरण({expression}));"), f"unk{index}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr.decode("utf-8", "replace"))

    def test_arity_and_type_diagnostics(self):
        cases = [
            ("अङ्क.अभाज्य_५(१)", "तर्कसङ्ख्या न मिलति: अभाज्य_५"),
            ("अङ्क.क्रमगुणन_५(१)", "तर्कसङ्ख्या न मिलति: क्रमगुणन_५"),
            ("तर्क.सत्यत्रिक_१(१, २, ३)", "अपेक्षितः सत्यता, प्राप्तः पूर्णाङ्क"),
            ("तर्क.सत्यत्रिक_१(सत्य, सत्य)", "तर्कसङ्ख्या न मिलति"),
        ]
        for index, (expression, message) in enumerate(cases):
            with self.subTest(expression=expression):
                result = self.compile(self.body(f"मुद्रय(पाठ्यीकरण({expression}));"), f"arity{index}")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr.decode("utf-8", "replace"))

    def test_catalog_flag_lists_the_native_families(self):
        """`सङ्कलक --catalog` declares the families the compiler itself resolves."""
        result = subprocess.run([str(self.compiler), "--catalog"], capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        declared = {}
        for line in result.stdout.decode("utf-8").splitlines():
            prefix, low, high, result_type = line.split()
            declared[prefix] = (int(low.translate(DEVANAGARI_DIGITS)), int(high.translate(DEVANAGARI_DIGITS)),
                                result_type)
        type_names = {"I": "पूर्णाङ्क", "F": "दशमलव", "B": "सत्यता"}
        expected = {}
        for spec in COMMANDS.values():
            prefix = spec.source.rsplit("_", 1)[0]
            index = int(spec.member.rsplit("_", 1)[1])
            low, high, _ = expected.get(prefix, (index, index, None))
            result_type = "अक्षरमाला" if spec.binding["op"] == "factorial" else type_names[spec.returns]
            expected[prefix] = (min(low, index), max(high, index), result_type)
        self.assertEqual(declared, expected)

    def test_shipped_example_matches_the_python_reference(self):
        """examples/math/अङ्कपरिवार.सूत्र gives identical output natively and in Python."""
        source = (REPO_ROOT / "examples" / "math" / "अङ्ककोश.सूत्र").read_text(encoding="utf-8")
        native = self.run_program(source, "ankakosha")
        self.assertEqual(native.returncode, 0, native.stderr.decode("utf-8", "replace"))
        reference = subprocess.run([sys.executable, "-m", "peacock.cli", "run",
                                    str(REPO_ROOT / "examples" / "math" / "अङ्ककोश.सूत्र")],
                                   cwd=REPO_ROOT, capture_output=True, timeout=120,
                                   env={"PYTHONPATH": str(REPO_ROOT), "PATH": "/usr/bin:/bin"})
        self.assertEqual(reference.returncode, 0, reference.stderr.decode("utf-8", "replace"))
        self.assertEqual(native.stdout, reference.stdout)

    def test_factorial_result_is_usable_text(self):
        """The factorial text can be compared and measured inside PEACOCK itself."""
        program = "\n".join([
            "प्रकरण परीक्षा",
            "कार्य मुख्य() -> एकक {",
            "    स्थापय अङ्कः = अङ्क.क्रमगुणन_२५();",
            "    यदि दैर्घ्य(अङ्कः) == २६ { मुद्रय(\"२६ अङ्काः\"); }",
            "    यदि अङ्कः == \"15511210043330985984000000\" { मुद्रय(\"समम्\"); }",
            "    यदि अङ्क.अभाज्य_५() + अङ्क.अभाज्य_६() == २४ { मुद्रय(\"योगः\"); }",
            "}",
        ]) + "\n"
        result = self.run_program(program, "factorial")
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        self.assertEqual(result.stdout.decode("utf-8").splitlines(), ["२६ अङ्काः", "समम्", "योगः"])


if __name__ == "__main__":
    unittest.main()
