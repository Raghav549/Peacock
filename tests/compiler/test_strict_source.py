"""Strict source mode: Devanagari-only executable source (Plan A).

Covers the always-on script rules (PE1102 foreign script, PE1103 mixed
script) and the strict-only profile enforced by ``--strict-source``
(PE1101 Latin/digit identifiers and keywords, PE1104 Latin forms inside
numeric literals, PE1105 non-NFC identifier input), the defined escapes
(strings, comments, URLs and FFI names stay exempt), import inheritance
of strict mode, the repository corpus gate, and the CLI flag itself.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from peacock.compiler.pipeline import compile_source
from tests.integration.test_cli import run_cli
from tests.support import REPO_ROOT

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def strict_result(source: str, path: str = "strict.सूत्र"):
    return compile_source(source, path, strict_source=True)


def expect_strict_ok(source: str) -> None:
    result = strict_result(source)
    if not result.ok:
        raise AssertionError(
            "expected strict compilation to succeed for:\n"
            + source
            + "\nbut got:\n"
            + result.diagnostics.render_all(source)
        )


def expect_strict(source: str, code: str, contains: str | None = None):
    result = strict_result(source)
    if result.ok:
        raise AssertionError(f"expected {code} but compilation succeeded for:\n{source}")
    errors = result.diagnostics.errors()
    matching = [d for d in errors if d.code == code]
    if not matching:
        rendered = "\n".join(f"{d.code}: {d.message}" for d in errors)
        raise AssertionError(f"expected diagnostic {code}, got:\n{rendered}")
    if contains is not None and not any(contains in d.message for d in matching):
        raise AssertionError(
            f"expected {code} containing {contains!r}, got "
            + "; ".join(d.message for d in matching)
        )
    return matching[0]


def expect_lenient(source: str, code: str):
    """The default (non-strict) mode must still apply the always-on rules."""
    result = compile_source(source, "lenient.सूत्र")
    if result.ok:
        raise AssertionError(f"expected {code} even without strict mode for:\n{source}")
    errors = result.diagnostics.errors()
    matching = [d for d in errors if d.code == code]
    if not matching:
        rendered = "\n".join(f"{d.code}: {d.message}" for d in errors)
        raise AssertionError(f"expected diagnostic {code}, got:\n{rendered}")
    return matching[0]


# ---------------------------------------------------------------------------
# Fixtures: strict mode positives (each must compile with zero diagnostics)
# ---------------------------------------------------------------------------

STRICT_POSITIVE: list[tuple[str, str]] = [
    (
        "hello",
        'कार्य मुख्य() { मुद्रय("Hello from PEACOCK"); }',
    ),
    (
        "let-devanagari-numeral",
        "कार्य मुख्य() { स्थापय अंक = १; मुद्रय(पाठ्यीकरण(अंक)); }",
    ),
    (
        "float-and-underscored-int",
        "कार्य मुख्य() { स्थापय अंक = २.५; स्थापय बड़ = १_०००; मुद्रय(अंक); }",
    ),
    (
        "underscore-identifier",
        "कार्य मुख्य() { स्थापय प्रथम_द्वितीय = ५; मुद्रय(पाठ्यीकरण(प्रथम_द्वितीय)); }",
    ),
    (
        "devanagari-digits-in-identifier",
        "कार्य मुख्य() { स्थापय दशमलव३२ = ५; मुद्रय(पाठ्यीकरण(दशमलव३२)); }",
    ),
    (
        "typed-function",
        "कार्य योग(क: पूर्णाङ्क, ख: पूर्णाङ्क) -> पूर्णाङ्क {\n"
        "    प्रत्यानय क + ख;\n"
        "}\n"
        "कार्य मुख्य() { मुद्रय(पाठ्यीकरण(योग(१, २))); }",
    ),
    (
        "struct-and-constructor",
        "संघटन बिन्दु {\n    क्ष: पूर्णाङ्क\n    य: पूर्णाङ्क\n}\n"
        "कार्य मुख्य() {\n    स्थापय ब = बिन्दु(१, २);\n    मुद्रय(पाठ्यीकरण(ब.क्ष));\n}",
    ),
    (
        "model-declaration",
        "प्रतिमान एककनेट {\n"
        "    निवेश क्ष: आयाम<दशमलव३२, [२]>\n"
        "    निर्गम य: आयाम<दशमलव३२, [२]>\n"
        "    क्रम {\n"
        "        सघन(एककानि: ८, सक्रियण: धनाङ्क)\n"
        "        सघन(एककानि: २)\n"
        "    }\n"
        "}\n"
        'कार्य मुख्य() { मुद्रय("model ok"); }',
    ),
    (
        "training-declaration",
        "अभ्यास एककअभ्यास {\n"
        '    उद्देश्य: "अन्तरएन्ट्रॉपी"\n'
        '    अनुकूलक: "आदम"\n'
        "    आवृत्ति: २\n"
        "    अधिगमदर: ०.०५\n"
        "    समूहमान: ४\n"
        "    बीज: ७\n"
        "}\n"
        'कार्य मुख्य() { मुद्रय("training ok"); }',
    ),
    (
        "url-and-english-comment",
        "कार्य मुख्य() {\n"
        '    // English documentation comment stays allowed\n'
        '    स्थापय पाठ = "Visit https://example.com now";\n'
        "    मुद्रय(पाठ);\n"
        "}",
    ),
    (
        "english-words-inside-strings",
        'कार्य मुख्य() { मुद्रय("fn if else struct English words are data here"); }',
    ),
    (
        "block-comment-english",
        "/* English block comment with fn, if, struct inside */\n"
        "कार्य मुख्य() { मुद्रय(\"ok\"); }",
    ),
    (
        "booleans-and-lists",
        "कार्य मुख्य() {\n"
        "    स्थापय ध्वज = सत्य;\n"
        "    स्थापय सूचीम् = [१, २, ३];\n"
        "    मुद्रय(पाठ्यीकरण(दैर्घ्य(सूचीम्)));\n"
        "}",
    ),
    (
        "capability-and-qualified-call",
        "कार्य मुख्य() -> एकक {\n"
        "    अधिकार गणना;\n"
        '    मुद्रय("caps ok");\n'
        "}",
    ),
]

# ---------------------------------------------------------------------------
# Fixtures: strict mode negatives (each must report the given code)
# ---------------------------------------------------------------------------

STRICT_NEGATIVE: list[tuple[str, str, str]] = [
    ("latin-identifier", "कार्य foo() { मुद्रय(\"x\"); }", "PE1101"),
    ("latin-identifier-with-digit", "कार्य मुख्य() { स्थापय x1 = ५; }", "PE1101"),
    ("latin-type-name", "संघटन Point { क्ष: पूर्णाङ्क }", "PE1101"),
    ("ascii-digits-in-identifier", "कार्य मुख्य() { स्थापय दशमलव32 = ५; }", "PE1101"),
    ("cyrillic-identifier", "कार्य मुख्य() { स्थापय тест = ५; }", "PE1102"),
    ("greek-identifier", "कार्य मुख्य() { स्थापय λ = ५; }", "PE1102"),
    ("mixed-script-identifier", "कार्य मुख्य() { स्थापय model_नाम = ५; }", "PE1103"),
    ("mixed-script-reversed", "कार्य मुख्य() { स्थापय नाम_x = ५; }", "PE1103"),
    ("ascii-digit-literal", "कार्य मुख्य() { स्थापय अंक = 1; }", "PE1104"),
    ("exponent-literal", "कार्य मुख्य() { स्थापय अंक = २.५e३; }", "PE1104"),
    ("radix-literal", "कार्य मुख्य() { स्थापय अंक = 0x१०; }", "PE1104"),
    ("legacy-english-keyword", "fn foo() { }", "PE1007"),
]

# U+0958 (DEVANAGARI LETTER QA) has a canonical decomposition, so a source
# spelling built from it is not NFC — strict mode rejects it, the default
# mode silently normalises it.
NON_NFC_IDENT = chr(0x958)


class StrictPositiveTests(unittest.TestCase):
    def test_all_positive_fixtures_compile_under_strict(self):
        for name, source in STRICT_POSITIVE:
            with self.subTest(fixture=name):
                expect_strict_ok(source)

    def test_positive_fixture_count_is_at_least_twelve(self):
        self.assertGreaterEqual(len(STRICT_POSITIVE), 12)


class StrictNegativeTests(unittest.TestCase):
    def test_non_devanagari_decimals(self):
        for digit in "١１১":
            for literal in (digit, "१_" + digit, "१." + digit):
                with self.subTest(literal=literal):
                    expect_strict("कार्य मुख्य() { स्थापय अंक = " + literal + "; }", "PE1104")

    def test_foreign_digits_marks_and_variation_selectors(self):
        for suffix in ("١", "１", "\u05b0", "\ufe0f", "\u20dd"):
            with self.subTest(suffix=suffix):
                expect_strict("कार्य मुख्य() { स्थापय क" + suffix + " = १; }", "PE1101")
        expect_strict_ok('कार्य मुख्य() { स्थापय कि_१ = १.२; मुद्रय("١１১"); }')

    def test_all_negative_fixtures_report_their_code(self):
        for name, source, code in STRICT_NEGATIVE:
            with self.subTest(fixture=name):
                expect_strict(source, code)

    def test_negative_fixture_count_is_at_least_twelve(self):
        self.assertGreaterEqual(len(STRICT_NEGATIVE), 12)

    def test_latin_identifier_message_is_sanskrit(self):
        diagnostic = expect_strict("कार्य foo() { }", "PE1101")
        self.assertIn("violates strict source mode", diagnostic.message)
        self.assertTrue(diagnostic.hint)

    def test_non_nfc_identifier_rejected_only_in_strict(self):
        source = f"कार्य मुख्य() {{ स्थापय {NON_NFC_IDENT} = ५; }}"
        expect_strict(source, "PE1105")
        result = compile_source(source, "nfc.सूत्र")
        self.assertTrue(
            result.ok,
            "default mode must normalise silently:\n" + result.diagnostics.render_all(source),
        )


class AlwaysOnRuleTests(unittest.TestCase):
    """Foreign and mixed script identifiers are rejected in every mode."""

    def test_cyrillic_identifier_rejected_without_flag(self):
        expect_lenient("कार्य मुख्य() { स्थापय тест = ५; }", "PE1102")

    def test_greek_identifier_rejected_without_flag(self):
        expect_lenient("कार्य मुख्य() { स्थापय λ = ५; }", "PE1102")

    def test_mixed_script_identifier_rejected_without_flag(self):
        expect_lenient("कार्य मुख्य() { स्थापय model_नाम = ५; }", "PE1103")

    def test_latin_identifier_still_accepted_without_flag(self):
        result = compile_source('कार्य foo() { मुद्रय("x"); }', "latin.सूत्र")
        self.assertTrue(
            result.ok,
            "default mode keeps Latin identifiers for bootstrap compatibility:\n"
            + result.diagnostics.render_all('कार्य foo() { मुद्रय("x"); }'),
        )

    def test_ascii_digits_still_accepted_without_flag(self):
        result = compile_source("कार्य मुख्य() { स्थापय अंक = 1; }", "digits.सूत्र")
        self.assertTrue(result.ok, result.diagnostics.render_all("कार्य मुख्य() { स्थापय अंक = 1; }"))


class ImportInheritanceTests(unittest.TestCase):
    """strict_source applies to imported files, not only the entry file."""

    def _compile_pair(self, main: str, helper: str, strict: bool):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "सहायक.सूत्र").write_text(helper, encoding="utf-8")
            (root / "मुख्य.सूत्र").write_text(main, encoding="utf-8")
            return compile_source(
                main, str(root / "मुख्य.सूत्र"), strict_source=strict
            )

    def test_strict_entry_inherits_into_imported_file(self):
        main = "प्रकरण मुख्य\nउपयोग सहायक\nकार्य मुख्य() { मुद्रय(\"ok\"); }"
        helper = "प्रकरण सहायक\nकार्य foo() -> पूर्णाङ्क { प्रत्यानय १; }"
        result = self._compile_pair(main, helper, strict=True)
        self.assertFalse(result.ok)
        codes = {d.code for d in result.diagnostics.errors()}
        self.assertIn("PE1101", codes)

    def test_pure_pair_passes_strict(self):
        main = "प्रकरण मुख्य\nउपयोग सहायक\nकार्य मुख्य() { मुद्रय(पाठ्यीकरण(शुभकार्य())); }"
        helper = "प्रकरण सहायक\nकार्य शुभकार्य() -> पूर्णाङ्क { प्रत्यानय १; }"
        result = self._compile_pair(main, helper, strict=True)
        self.assertTrue(
            result.ok,
            "pure Sanskrit pair must pass strict:\n" + result.diagnostics.render_all(main),
        )

    def test_default_mode_accepts_latin_helper(self):
        main = "प्रकरण मुख्य\nउपयोग सहायक\nकार्य मुख्य() { मुद्रय(\"ok\"); }"
        helper = "प्रकरण सहायक\nकार्य foo() -> पूर्णाङ्क { प्रत्यानय १; }"
        result = self._compile_pair(main, helper, strict=False)
        self.assertTrue(
            result.ok,
            "default mode accepts Latin identifiers in imports:\n"
            + result.diagnostics.render_all(main),
        )


class CorpusGateTests(unittest.TestCase):
    """The repository corpus still compiles without the strict flag."""

    def _assert_files_compile(self, paths, *, strict=False):
        failures = []
        for path in paths:
            source = path.read_text(encoding="utf-8")
            result = compile_source(source, str(path), strict_source=strict)
            if not result.ok:
                failures.append(
                    str(path)
                    + ":\n"
                    + "\n".join(f"  {d.code}: {d.message}" for d in result.diagnostics.errors())
                )
        self.assertEqual(failures, [], "\n".join(failures))

    def test_all_examples_compile_in_strict_mode(self):
        paths = sorted((REPO_ROOT / "examples").rglob("*.सूत्र"))
        self.assertTrue(paths)
        self._assert_files_compile(paths, strict=True)

    def test_all_examples_compile_without_strict(self):
        paths = sorted((REPO_ROOT / "examples").rglob("*.सूत्र"))
        self.assertGreaterEqual(len(paths), 21)
        self._assert_files_compile(paths)

    def test_remaining_distribution_sources_are_strict(self):
        # Preserve negative parser fixtures and check why each one fails.
        invalid = {
            "bad_model_section": "PE2010",
            "chained_comparison": "PE2031",
            "missing_semicolon": "PE2002",
            "unclosed_block": "PE2002",
            "unterminated_string": "PE1021",
        }
        for folder in ("benchmarks", "linguist", "selfhost", "website"):
            paths = sorted((REPO_ROOT / folder).rglob("*.सूत्र"))
            self.assertTrue(paths, folder)
            for path in paths:
                with self.subTest(path=path):
                    if path.parent.name != "invalid":
                        self._assert_files_compile([path], strict=True)
                        continue
                    result = strict_result(path.read_text(encoding="utf-8"), str(path))
                    errors = result.diagnostics.errors()
                    self.assertEqual(errors[0].code, invalid.pop(path.stem))
                    self.assertFalse(any(d.code.startswith("PE11") for d in errors))
        self.assertFalse(invalid)

    def test_all_selfhost_programs_compile_without_strict(self):
        paths = sorted((REPO_ROOT / "selfhost").glob("*.सूत्र"))
        self.assertGreaterEqual(len(paths), 10)
        self._assert_files_compile(paths)

    def test_corpus_has_no_mixed_or_foreign_identifiers(self):
        """Always-on rules must not break any .सूत्र file in the repository.

        Scans code only — strings and comments are exempt escapes, so they
        are stripped with a small state machine before the identifier scan.
        """
        import re

        def code_only(source: str) -> str:
            out: list[str] = []
            i, n = 0, len(source)
            while i < n:
                ch = source[i]
                if ch == '"':
                    i += 1
                    while i < n and source[i] != '"':
                        i += 2 if source[i] == "\\" else 1
                    i += 1
                elif source.startswith("//", i):
                    while i < n and source[i] != "\n":
                        i += 1
                elif source.startswith("/*", i):
                    depth = 1
                    i += 2
                    while i < n and depth:
                        if source.startswith("/*", i):
                            depth += 1
                            i += 2
                        elif source.startswith("*/", i):
                            depth -= 1
                            i += 2
                        else:
                            i += 1
                else:
                    out.append(ch)
                    i += 1
            return "".join(out)

        offenders = []
        for path in REPO_ROOT.rglob("*.सूत्र"):
            if ".git" in path.parts:
                continue
            source = code_only(path.read_text(encoding="utf-8"))
            for match in re.finditer(r"[^\W\d][\w\u0900-\u097F]*", source):
                token = match.group(0)
                has_latin = bool(re.search(r"[A-Za-z]", token))
                has_devanagari = bool(re.search(r"[\u0900-\u097F]", token))
                if has_latin and has_devanagari:
                    offenders.append(f"{path}: {token}")
        self.assertEqual(offenders, [], "mixed-script identifiers found:\n" + "\n".join(offenders))


class StrictSourceCLITests(unittest.TestCase):
    LATIN_FILE = 'कार्य foo() { मुद्रय("x"); }'
    PURE_FILE = 'कार्य मुख्य() { मुद्रय("Hello"); }'

    def _write(self, directory: Path, source: str) -> Path:
        path = directory / "sample.सूत्र"
        path.write_text(source, encoding="utf-8")
        return path

    def test_check_strict_rejects_latin_identifier(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(Path(td), self.LATIN_FILE)
            result = run_cli("check", "--strict-source", str(path))
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("PE1101", result.stderr)

    def test_check_without_flag_accepts_latin_identifier(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(Path(td), self.LATIN_FILE)
            result = run_cli("check", str(path))
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_strict_accepts_pure_program(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(Path(td), self.PURE_FILE)
            result = run_cli("check", "--strict-source", str(path))
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_run_strict_rejects_latin_identifier(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(Path(td), self.LATIN_FILE)
            result = run_cli("run", "--strict-source", str(path))
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("PE1101", result.stderr)

    def test_build_strict_rejects_latin_identifier(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(Path(td), self.LATIN_FILE)
            result = run_cli("build", "--strict-source", str(path))
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("PE1101", result.stderr)

    def test_lint_strict_rejects_latin_identifier(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._write(Path(td), self.LATIN_FILE)
            result = run_cli("lint", "--strict-source", str(path))
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("PE1101", result.stderr)


if __name__ == "__main__":
    unittest.main()
