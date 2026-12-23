"""Every backend must print the same text and stop with the same fault.

``PEACOCK_FUZZ_PROGRAMS`` raises the number of programs per backend (default 60)
and ``PEACOCK_FUZZ_SEED`` moves the starting seed.
"""

from __future__ import annotations

import os
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.differential import runner
from tests.differential.generator import digits, generate
from tests.native_toolchain import CC, LINUX_X86_64, c_vm, sankalak
from tests.support import run_source

COUNT = int(os.environ.get("PEACOCK_FUZZ_PROGRAMS", "60"))
FIRST = int(os.environ.get("PEACOCK_FUZZ_SEED", "0"))
RESOURCE = "PE4003"  # memory and output budgets differ between backends by design
MUTATIONS = ["{", "}", "(", ")", "[", "]", ";", ",", "..", "->", "==", "+=", '"', "\\", "/*", "*/", "यदि", "प्रति",
             "कार्य", "संघटन", "यत्न", "अन्ते", "९" * 20, "१.५", "\0", "\u200d", "🦚", "सूची<", "न", "\ufeff", "क्षिप"]


class DifferentialTests(unittest.TestCase):
    def compare(self, other, **options):
        compared = 0
        for seed in range(FIRST, FIRST + COUNT):
            source = generate(seed, **options)
            expected = runner.python_vm(source)
            self.assertFalse(expected[1].startswith("compile:"), f"seed {seed}: {expected[1]}")
            actual = other(source)
            if RESOURCE in (expected[1], actual[1]):
                continue
            self.assertEqual(actual, expected, f"seed {seed}")
            compared += 1
        self.assertGreater(compared, COUNT * 0.9)

    @unittest.skipUnless(LINUX_X86_64, "सङ्कलक emits Linux x86-64 executables")
    def test_native_compiler(self):
        self.compare(runner.native)

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_c_vm(self):
        self.compare(runner.c_virtual_machine, catching=False, extended=False)


class FloatTextTests(unittest.TestCase):
    """PCK-0003 and PCK-0004."""

    SOURCE = """कार्य मुख्य() -> एकक {
    स्थापय परिवर्तनीय य: दशमलव = १.०;
    य += ०.५;
    य -= ०.२५;
    स्थापय परिवर्तनीय स = [१.०];
    स[०] += य;
    मुद्रय(पाठ्यीकरण(स));
    मुद्रय(पाठ्यीकरण([१५२४१५७८७८१०५४६१८.०, -३३६१९४८८०३४९४३९२४.०, ९९९९९९९९९९९९९९९८.०, १२३४५६७८९०१२३४५६७८.०]));
}
"""
    EXPECTED = "[2.25]\n[1.5241578781054618e+16, -3.3619488034943924e+16, 9999999999999998.0, 1.2345678901234568e+17]\n"

    def test_reference(self):
        self.assertEqual(run_source(self.SOURCE)[0], self.EXPECTED)

    @unittest.skipUnless(LINUX_X86_64, "सङ्कलक emits Linux x86-64 executables")
    def test_native(self):
        self.assertEqual(runner.native(self.SOURCE), (self.EXPECTED, ""))

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_c_vm(self):
        self.assertEqual(runner.c_virtual_machine(self.SOURCE), (self.EXPECTED, ""))

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_c_aot_string_reversal(self):
        """PCK-0009: accepted by the C AOT compiler, then failed at run time."""
        import contextlib
        import io
        from peacock import cli
        with tempfile.TemporaryDirectory() as tmp:
            path, exe = Path(tmp) / "s.सूत्र", Path(tmp) / "s"
            path.write_text('कार्य मुख्य() -> एकक { मुद्रय("aé🦚क्ष".विपर्यय()); }', encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["native", str(path), "-o", str(exe)]), 0)
            done = subprocess.run([str(exe)], capture_output=True, timeout=60)
        self.assertEqual(done.stdout.decode("utf-8"), "ष्क🦚éa\n")


class MalformedSourceTests(unittest.TestCase):
    """Damaged programs end in a diagnostic or a normal run, never in a crash."""

    def damage(self, seed):
        rng = random.Random(seed)
        text = generate(seed, catching=False, extended=False)[:4000]
        for _ in range(rng.randint(1, 4)):
            at = rng.randrange(len(text) + 1)
            text = text[:at] + rng.choice(MUTATIONS) + text[at + rng.choice((0, 0, 1, 3, 20)):]
        data = text.encode("utf-8")
        if rng.random() < 0.1:
            data = bytes(rng.randrange(256) if rng.random() < 0.02 else b for b in data)
        return data

    def check(self, command):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "p.सूत्र"
            for seed in range(FIRST, FIRST + COUNT):
                path.write_bytes(self.damage(seed))
                done = subprocess.run(command(path), capture_output=True, timeout=60)
                self.assertIn(done.returncode, (0, 3), f"seed {seed}: {done.stderr[-400:]!r}")
                if done.returncode:
                    self.assertRegex(done.stderr.decode("utf-8", "replace"), r"^PE\d{4}", f"seed {seed}")

    @unittest.skipUnless(LINUX_X86_64, "सङ्कलक emits Linux x86-64 executables")
    def test_native_compiler(self):
        self.check(lambda path: [str(sankalak()), str(path), "-o", str(path.with_suffix(".bin"))])

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_c_vm(self):
        self.check(lambda path: [str(c_vm()), str(path)])


class GeneratorTests(unittest.TestCase):
    def test_programs_are_reproducible(self):
        self.assertEqual(generate(7), generate(7))
        self.assertEqual(digits(-120), "-१२०")


if __name__ == "__main__":
    unittest.main()
