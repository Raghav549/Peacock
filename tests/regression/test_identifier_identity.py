"""PCK-0001: source identifiers must survive compilation, execution and display.

The lexer used to translate every identifier that happened to match the standard
vocabulary into its internal name. Record ``ब`` with field ``क्ष`` printed as
``b(x=1)`` and ``ब``/``b`` were one symbol. User names are now kept as written in
the AST, symbol tables, IR, ``.बीज`` images and at run time.
"""

from __future__ import annotations

import io
import json
import random
import shutil
import subprocess
import tempfile
import unicodedata
import unittest
from pathlib import Path

from peacock import cli
from peacock.compiler.pipeline import compile_source
from peacock.runtime.artifact import image_from_bytes, image_to_bytes
from peacock.runtime.disasm import disassemble
from peacock.runtime.errors import format_error
from peacock.runtime.host import HostPolicy
from peacock.runtime.vm import VM
from peacock.sanskrit import INTERNAL_TO_SOURCE, SOURCE_TO_INTERNAL, source_name, surface_type
from tests.native_toolchain import CC, LINUX_X86_64, c_vm, run_native
from tests.support import compile_errors, compile_ok, expect_diagnostic, run_source

EXACT = """संघटन ब { क्ष: पूर्णाङ्क }
कार्य मुख्य() -> एकक {
    मुद्रय(पाठ्यीकरण(ब(१)));
}
"""

# Valid in every implementation: Devanagari names only, text output only.
SHARED = """संघटन ब { क्ष: पूर्णाङ्क }
संघटन त्र { ज्ञ: ब, र्क: सूची<ब>, शृ: अक्षरमाला }
संघटन अँॐ { कृ_१: दशमलव, त्र्यम्बकः: सत्यता }
संघटन र { अ: पूर्णाङ्क, य: पूर्णाङ्क, ग: पूर्णाङ्क, त: पूर्णाङ्क, च: पूर्णाङ्क }
कार्य ब_कुरु(अ: पूर्णाङ्क) -> ब { प्रत्यानय ब(अ); }
कार्य मुख्य() -> एकक {
    स्थापय परिवर्तनीय अ = ब_कुरु(१);
    मुद्रय(पाठ्यीकरण(अ));
    मुद्रय(पाठ्यीकरण([अ, ब(२)]));
    मुद्रय(पाठ्यीकरण(त्र(अ, [ब(३), ब(-४)], "क\\"ख")));
    मुद्रय(पाठ्यीकरण(अँॐ(१.५, सत्य)));
    मुद्रय(पाठ्यीकरण(र(१, २, ३, ४, ५)));
    अ.क्ष = अ.क्ष + ६;
    मुद्रय(पाठ्यीकरण(अ));
}
"""
SHARED_OUTPUT = """ब(क्ष=1)
[ब(क्ष=1), ब(क्ष=2)]
त्र(ज्ञ=ब(क्ष=1), र्क=[ब(क्ष=3), ब(क्ष=-4)], शृ="क\\"ख")
अँॐ(कृ_१=1.5, त्र्यम्बकः=सत्य)
र(अ=1, य=2, ग=3, त=4, च=5)
ब(क्ष=7)
"""


def output(source: str, **options) -> str:
    return run_source(source, **options)[0]


class ExactFailureTests(unittest.TestCase):
    def test_reported_record_prints_its_sanskrit_names(self):
        self.assertEqual(output(EXACT), "ब(क्ष=1)\n")

    def test_direct_print_and_type_name(self):
        source = EXACT.replace("मुद्रय(पाठ्यीकरण(ब(१)));", "मुद्रय(ब(१)); मुद्रय(प्रकारनाम(ब(१)));")
        self.assertEqual(output(source), "ब(क्ष=1)\nब\n")

    def test_shared_fixture(self):
        self.assertEqual(output(SHARED), SHARED_OUTPUT)
        unoptimised = compile_source(SHARED, "s.सूत्र", optimize_ir=False)
        out = io.StringIO()
        VM(unoptimised.image, HostPolicy(), stdout=out).run()
        self.assertEqual(out.getvalue(), SHARED_OUTPUT)

    def test_serialised_image_keeps_names(self):
        image = compile_ok(SHARED).image
        self.assertEqual(image["structs"]["ब"], ["क्ष"])
        restored = image_from_bytes(image_to_bytes(image))
        self.assertEqual(restored["structs"], image["structs"])
        out = io.StringIO()
        VM(restored, HostPolicy(), stdout=out).run()
        self.assertEqual(out.getvalue(), SHARED_OUTPUT)


class EveryStandardWordTests(unittest.TestCase):
    """Every vocabulary word that may name a field must print as written."""

    def test_all_vocabulary_words_as_fields(self):
        words = sorted(SOURCE_TO_INTERNAL)
        for start in range(0, len(words), 40):
            part = words[start : start + 40]
            fields = ", ".join(f"{word}: पूर्णाङ्क" for word in part)
            values = ", ".join(str(i) for i in range(len(part)))
            source = f"संघटन अभिलेख_ {{ {fields} }}\nकार्य मुख्य() -> एकक {{ मुद्रय(अभिलेख_({values})); }}"
            expected = ", ".join(f"{word}={i}" for i, word in enumerate(part))
            self.assertEqual(output(source), f"अभिलेख_({expected})\n")

    def test_all_usable_vocabulary_words_as_record_names(self):
        accepted = 0
        for word in sorted(SOURCE_TO_INTERNAL):
            source = f"संघटन {word} {{ क्ष: पूर्णाङ्क }}\nकार्य मुख्य() -> एकक {{ मुद्रय({word}(१)); }}"
            result = compile_source(source, "s.सूत्र")
            if not result.ok:  # built-in types, namespaces, global functions and the entry point
                self.assertIn("PE3001", [e.code for e in result.diagnostics.errors()], word)
                continue
            accepted += 1
            self.assertEqual(output(source), f"{word}(क्ष=1)\n")
        self.assertGreater(accepted, 200)


class CollisionTests(unittest.TestCase):
    def test_latin_and_sanskrit_spellings_are_distinct_symbols(self):
        self.assertEqual(
            output("कार्य मुख्य() -> एकक { स्थापय ब = १; स्थापय b = २; मुद्रय(ब); मुद्रय(b); }"), "1\n2\n"
        )

    def test_records_fields_and_functions_do_not_collide(self):
        source = """
        संघटन ब { x: पूर्णाङ्क, क्ष: पूर्णाङ्क }
        संघटन b { क्ष: पूर्णाङ्क, x: पूर्णाङ्क }
        कार्य वाम(left: पूर्णाङ्क, दक्षिण: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय left - दक्षिण; }
        कार्य left(वाम: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय वाम * १०; }
        कार्य मुख्य() -> एकक {
            मुद्रय(ब(१, २)); मुद्रय(b(३, ४)); मुद्रय(ब(१, २).क्ष); मुद्रय(b(३, ४).x);
            मुद्रय(वाम(दक्षिण: ३, left: ९)); मुद्रय(left(वाम: ७));
        }"""
        self.assertEqual(output(source), "ब(x=1, क्ष=2)\nb(क्ष=3, x=4)\n2\n4\n6\n70\n")

    def test_named_argument_must_match_the_declared_spelling(self):
        expect_diagnostic(
            "कार्य क(ब: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय ब; }\nकार्य मुख्य() -> एकक { मुद्रय(क(b: १)); }",
            "PE3004", "'b'",
        )

    def test_every_vocabulary_pair_is_distinct(self):
        latin = [w for w in INTERNAL_TO_SOURCE if compile_source(
            f"कार्य मुख्य() -> एकक {{ स्थापय {w} = १; मुद्रय({w}); }}", "s.सूत्र").ok]
        self.assertIn("b", latin)
        self.assertIn("left", latin)
        for word in latin:
            sanskrit = INTERNAL_TO_SOURCE[word]
            source = f"कार्य मुख्य() -> एकक {{ स्थापय {word} = १; स्थापय {sanskrit} = २; मुद्रय([{word}, {sanskrit}]); }}"
            self.assertEqual(output(source), "[1, 2]\n", word)


class UnicodeIdentityTests(unittest.TestCase):
    def test_canonically_equivalent_spellings_are_one_symbol(self):
        # NFC decomposes U+0958..U+095F and composes na/ra/lla + nukta.
        for composed, decomposed in (("\u095c", "\u0921\u093c"), ("\u0958", "\u0915\u093c"),
                                     ("\u0929", "\u0928\u093c"), ("\u0931", "\u0930\u093c")):
            source = (f"संघटन {composed} {{ {decomposed}: पूर्णाङ्क }}\n"
                      f"कार्य मुख्य() -> एकक {{ स्थापय अ = {decomposed}(७); मुद्रय(अ); मुद्रय(अ.{composed}); }}")
            name = unicodedata.normalize("NFC", composed)
            self.assertEqual(output(source), f"{name}({name}=7)\n7\n")

    def test_joiners_and_visually_similar_scripts_are_rejected(self):
        for name in ("क्\u200dष", "क्\u200cष", "क\u200bख"):
            self.assertTrue(any(e.code == "PE1002" for e in compile_errors(EXACT.replace("क्ष", name))))
        self.assertTrue(any(e.code == "PE1103" for e in compile_errors(EXACT.replace("क्ष", "कx"))))

    def test_random_devanagari_names_round_trip(self):
        rng = random.Random(20261223)
        consonants = [chr(c) for c in range(0x0915, 0x093A)]
        signs = [chr(c) for c in range(0x093E, 0x094D)] + ["ं", "ः", "ँ", ""]
        for _ in range(60):
            names: list[str] = []
            while len(names) < 6:
                name = "".join(
                    "्".join(rng.choice(consonants) for _ in range(rng.randint(1, 4))) + rng.choice(signs)
                    for _ in range(rng.randint(1, 4)))
                name = unicodedata.normalize("NFC", name + rng.choice(["", "_१", "०", "ॐ"]))
                if name not in names and name not in SOURCE_TO_INTERNAL:
                    names.append(name)
            record, *fields = names
            source = (f"संघटन {record} {{ {', '.join(f'{f}: पूर्णाङ्क' for f in fields)} }}\n"
                      f"कार्य मुख्य() -> एकक {{ मुद्रय([{record}(१, २, ३, ४, ५)]); }}")
            compiled = compile_source(source, "s.सूत्र")
            if not compiled.ok:  # a generated word can be a reserved keyword such as न
                self.assertTrue(all(e.code.startswith("PE2") for e in compiled.diagnostics.errors()), source)
                continue
            body = ", ".join(f"{f}={i}" for i, f in enumerate(fields, 1))
            self.assertEqual(output(source), f"[{record}({body})]\n")


class ToolingTests(unittest.TestCase):
    def test_diagnostics_use_source_spelling(self):
        missing = expect_diagnostic(EXACT.replace("ब(१)", "ब(१).त"), "PE3015", "struct 'ब' has no field 'त'")
        self.assertEqual(missing.hint, "fields: क्ष")
        expect_diagnostic("संघटन ब { क्ष: पूर्णाङ्क, क्ष: पूर्णाङ्क }\nकार्य मुख्य() -> एकक { }",
                          "PE3001", "duplicate field 'क्ष' in struct 'ब'")
        expect_diagnostic("कार्य मुख्य() -> एकक { स्थापय र = १; र = २; }", "PE3007", "'र'")

    def test_stack_trace_and_disassembly_use_source_spelling(self):
        source = ("कार्य त(b: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय १ / b; }\n"
                  "कार्य t(ब: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय त(ब); }\nकार्य मुख्य() -> एकक { मुद्रय(t(०)); }")
        with self.assertRaises(Exception) as caught:
            run_source(source)
        trace = format_error(caught.exception)
        self.assertIn("at त (", trace)
        self.assertIn("at t (", trace)
        self.assertIn("at मुख्य (", trace)
        listing = disassemble(compile_ok(source).image)
        self.assertIn("function त(b)", listing)
        self.assertIn("function t(ब)", listing)
        self.assertIn("CALL 'त'", listing)

    def test_type_display_translates_whole_words_only(self):
        self.assertEqual(surface_type("List<Interval>"), "सूची<Interval>")
        self.assertEqual(surface_type("Tensor<Float32, [2]>"), "आयाम<दशमलव३२, [2]>")
        self.assertEqual(surface_type("Coloring"), "Coloring")
        self.assertEqual(source_name("main"), "मुख्य")
        self.assertEqual(source_name("b"), "b")

    def test_imported_records_and_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "ब.सूत्र").write_text(
                "संघटन त { क्ष: पूर्णाङ्क }\nकार्य य(अ: पूर्णाङ्क) -> त { प्रत्यानय त(अ); }\n", encoding="utf-8")
            entry = folder / "मूल.सूत्र"
            entry.write_text("उपयोग ब रूपेण र;\nउपयोग गणित रूपेण ग;\n"
                             "कार्य मुख्य() -> एकक { मुद्रय([र.य(५), र.त(६)]); मुद्रय(ग.वर्गमूल(४.०)); }\n",
                             encoding="utf-8")
            result = compile_source(entry.read_text(encoding="utf-8"), str(entry))
            self.assertTrue(result.ok, result.diagnostics.render_all(""))
            out = io.StringIO()
            VM(result.image, HostPolicy(), stdout=out).run()
            self.assertEqual(out.getvalue(), "[त(क्ष=5), त(क्ष=6)]\n2.0\n")

    def test_doc_command_renders_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, target = Path(tmp) / "p.सूत्र", Path(tmp) / "p.md"
            path.write_text("उपयोग गणित;\nसंघटन ब { क्ष: सूची<ब>, य: आयाम<दशमलव३२, [2]> }\n"
                            "कार्य क(b: ब) -> पूर्णाङ्क { अधिकार गणना; प्रत्यानय १; }\nकार्य मुख्य() -> एकक { }\n",
                            encoding="utf-8")
            self.assertEqual(cli.main(["doc", str(path), "-o", str(target)]), 0)
            text = target.read_text(encoding="utf-8")
        for expected in ("- उपयोग `गणित`", "## कार्य `क(b: ब) -> पूर्णाङ्क`", "अधिकार: गणना",
                         "## संघटन `ब`", "- `क्ष: सूची<ब>`", "- `य: आयाम<दशमलव३२, [2]>`"):
            self.assertIn(expected, text)

    def test_image_json_contains_no_translated_user_names(self):
        image = compile_ok(SHARED).image
        self.assertEqual(sorted(image["functions"]), ["main", "ब_कुरु"])
        self.assertEqual(json.loads(json.dumps(image["structs"])), {
            "ब": ["क्ष"], "त्र": ["ज्ञ", "र्क", "शृ"], "अँॐ": ["कृ_१", "त्र्यम्बकः"], "र": ["अ", "य", "ग", "त", "च"]})


@unittest.skipUnless(CC, "needs a C compiler")
class CBackendTests(unittest.TestCase):
    def test_c_aot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.सूत्र"
            path.write_text(SHARED, encoding="utf-8")
            exe = Path(tmp) / "s"
            self.assertEqual(cli.main(["native", str(path), "-o", str(exe)]), 0)
            result = subprocess.run([str(exe)], capture_output=True, timeout=60)
        self.assertEqual(result.stdout.decode("utf-8"), SHARED_OUTPUT)

    @unittest.skipUnless(shutil.which("cc"), "needs cc")
    def test_c_vm(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "s.सूत्र"
            path.write_text(SHARED, encoding="utf-8")
            result = subprocess.run([str(c_vm()), str(path)], capture_output=True, timeout=60)
        self.assertEqual((result.stdout.decode("utf-8"), result.stderr), (SHARED_OUTPUT, b""))


@unittest.skipUnless(LINUX_X86_64, "सङ्कलक emits Linux x86-64 executables")
class NativePeacockTests(unittest.TestCase):
    """The implementation that replaces Python must keep the same guarantee."""

    def test_exact_failure(self):
        self.assertEqual(run_native(EXACT).stdout.decode("utf-8"), "ब(क्ष=1)\n")

    def test_shared_fixture(self):
        result = run_native(SHARED)
        self.assertEqual((result.stdout.decode("utf-8"), result.stderr), (SHARED_OUTPUT, b""))

    def test_vocabulary_words_as_fields(self):
        words = [w for w in sorted(SOURCE_TO_INTERNAL) if w != "बीज"]
        lines, expected, records = [], [], []
        for start in range(0, len(words), 12):
            part = words[start : start + 12]
            name = f"अभिलेख_{start}".translate(str.maketrans("0123456789", "०१२३४५६७८९"))
            records.append(f"संघटन {name} {{ {', '.join(f'{w}: पूर्णाङ्क' for w in part)} }}")
            lines.append(f"मुद्रय(पाठ्यीकरण({name}({', '.join('१' for _ in part)})));")
            expected.append(f"{name}({', '.join(f'{w}=1' for w in part)})")
        source = "\n".join([*records, "कार्य मुख्य() -> एकक {", *lines, "}"])
        result = run_native(source)
        self.assertEqual(result.stderr.decode("utf-8"), "")
        self.assertEqual(result.stdout.decode("utf-8").splitlines(), expected)


if __name__ == "__main__":
    unittest.main()
