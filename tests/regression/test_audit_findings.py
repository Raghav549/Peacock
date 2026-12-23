"""Regressions for defects found while auditing the repository.

Each test names its entry in ``docs/bugs/registry.json``.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from peacock.compiler.lexer import lex
from peacock.sanskrit import LEGACY_KEYWORDS
from tests.native_toolchain import CC, LINUX_X86_64, c_vm, run_native
from tests.support import expect_diagnostic, run_source

EQUIVALENT = "संघटन {0} {{ {1}: पूर्णाङ्क }}\nकार्य मुख्य() -> एकक {{\n    स्थापय अ = {1}(७);\n    मुद्रय(पाठ्यीकरण(अ.{0}));\n    मुद्रय(पाठ्यीकरण(अ));\n}}\n"
PAIRS = (("\u095c", "\u0921\u093c", "\u0921\u093c"), ("\u0929", "\u0928\u093c", "\u0929"),
         ("\u0931", "\u0930\u093c", "\u0931"), ("\u0915\u094d\u093c", "\u0915\u093c\u094d", "\u0915\u093c\u094d"))


class CanonicalEquivalenceTests(unittest.TestCase):
    """PCK-0002: canonically equivalent spellings are one name in every backend."""

    def check(self, run):
        for left, right, normal in PAIRS:
            self.assertEqual(run(EQUIVALENT.format(left, right)), f"7\n{normal}({normal}=7)\n", normal)

    def test_reference(self):
        self.check(lambda source: run_source(source)[0])

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_c_vm(self):
        def run(source):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "s.सूत्र"
                path.write_text(source, encoding="utf-8")
                done = subprocess.run([str(c_vm()), str(path)], capture_output=True, timeout=60)
            self.assertEqual(done.stderr.decode("utf-8"), "")
            return done.stdout.decode("utf-8")
        self.check(run)

    @unittest.skipUnless(LINUX_X86_64, "सङ्कलक emits Linux x86-64 executables")
    def test_native(self):
        self.check(lambda source: run_native(source).stdout.decode("utf-8"))


class DiagnosticTests(unittest.TestCase):
    def test_match_arrow_has_its_own_diagnostic(self):
        """PCK-0005: '=>' was tokenised as '=' '>' and PE1005 never appeared."""
        _, diag = lex("क => ख")
        self.assertEqual([e.code for e in diag.errors()], ["PE1005"])

    def test_parser_messages_name_sanskrit_keywords(self):
        """PCK-0006: hints named withdrawn English keywords."""
        expect_diagnostic("स्थापय क्ष = !सत्य;", "PE1004", "'न'")
        for source in ("क", "कार्य १", "संघटन १", "प्रतिमान १", "अभ्यास १", "उपयोग १", "प्रकरण १"):
            _, diagnostics = _errors(source)
            for message in diagnostics:
                quoted = re.findall(r"after '([a-z]+)'", message) + re.findall(r"\(([a-z, ]+)\)", message)
                self.assertFalse(set(re.split(r"[ ,]+", " ".join(quoted))) & set(LEGACY_KEYWORDS), message)

    def test_surrogate_escape_is_rejected(self):
        """PCK-0007: a lone surrogate produced a string that cannot be printed."""
        for escape in (r"\u{D800}", r"\u{dfff}", r"\u{110000}"):
            expect_diagnostic(f'कार्य मुख्य() -> एकक {{ मुद्रय("{escape}"); }}', "PE1024", "invalid unicode escape")
        self.assertEqual(run_source(r'कार्य मुख्य() -> एकक { मुद्रय("\u{E000}\u{10FFFF}"); }')[0], "\ue000\U0010ffff\n")

    def test_slot_limit_is_the_documented_256(self):
        """PCK-0008: 256 locals were rejected with a message that allows 256."""
        def source(count):
            return "कार्य मुख्य() -> एकक {\n" + "".join(f"स्थापय स_{i} = {i};\n" for i in range(count)) + f"मुद्रय(स_{count - 1});\n}}"
        self.assertEqual(run_source(source(256))[0], "255\n")
        expect_diagnostic(source(257), "PE3012", "needs 257 local slots")


def _errors(source):
    from peacock.compiler.pipeline import compile_source
    result = compile_source(source, "s.सूत्र")
    return result, [e.message for e in result.diagnostics.errors()]


if __name__ == "__main__":
    unittest.main()
