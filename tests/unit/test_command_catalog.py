import subprocess
import sys
import unittest

from peacock.compiler import builtins as B
from peacock.compiler.pipeline import compile_source
from peacock.math import catalog as C
from peacock.math.catalog import CommandArgumentError
from tests.support import REPO_ROOT, compile_errors, run_source


class CommandCatalogTests(unittest.TestCase):
    def test_generated_catalog_files_are_current(self):
        finished = subprocess.run(
            [sys.executable, "tools/generate_command_catalog.py", "--check"],
            cwd=REPO_ROOT, text=True, capture_output=True,
        )
        self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)

    def test_independent_verifier_passes(self):
        finished = subprocess.run(
            [sys.executable, "tools/verify_command_catalog.py"],
            cwd=REPO_ROOT, text=True, capture_output=True,
        )
        self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)
        self.assertIn("command catalog verified", finished.stdout)

    def test_catalog_has_over_one_thousand_distinct_commands(self):
        self.assertGreaterEqual(len(B.NATIVES), 1001)
        self.assertEqual(len(set(C.COMMANDS) - set(B.NATIVES)), 0)
        self.assertEqual(len(set(B.NATIVES) - set(C.COMMANDS)), 174)
        self.assertEqual(len(C.COMMANDS), 1153)
        self.assertEqual(len({spec.source for spec in C.COMMANDS.values()}), 1153)
        self.assertEqual(len({spec.doc_sa for spec in C.COMMANDS.values()}), 1153)

    def test_sanskrit_program_runs_catalog_commands(self):
        source = """
उपयोग अङ्क
उपयोग तर्क

कार्य मुख्य() -> एकक {
    मुद्रय(अङ्क.अभाज्य_१());
    मुद्रय(अङ्क.अभाज्य_३००());
    मुद्रय(अङ्क.क्रमगुणन_५());
    मुद्रय(अङ्क.भिन्नाङ्क_२());
    मुद्रय(अङ्क.अङ्कमूल_२());
    मुद्रय(तर्क.सत्यत्रिक_६(सत्य, असत्य, सत्य));
    मुद्रय(तर्क.सत्यत्रिक_१५०(अ: असत्य, ब: सत्य, च: सत्य));
}
"""
        output, _outcome, _vm = run_source(source)
        lines = output.splitlines()
        self.assertEqual(lines[:5], ["2", "1987", "120", "0.5", str(2 ** 0.5)])
        # Table 6 is bit 6 = 0b00000110: position (T,F,T)=5 is 0, so false.
        self.assertEqual(lines[5], "असत्य")
        # Table 150 = 0b10010110; position (F,T,T)=3 has bit 3 = 0 -> false.
        self.assertEqual(lines[6], "असत्य")

    def test_wrong_arity_and_types_are_rejected(self):
        wrong_arity = "उपयोग अङ्क\nकार्य मुख्य() -> एकक { मुद्रय(अङ्क.अभाज्य_१(१)); }"
        errors = compile_errors(wrong_arity)
        self.assertTrue(errors)
        wrong_type = (
            "उपयोग तर्क\n"
            "कार्य मुख्य() -> एकक { मुद्रय(तर्क.सत्यत्रिक_६(१, २, ३)); }"
        )
        errors = compile_errors(wrong_type)
        self.assertTrue(errors)
        with self.assertRaises(CommandArgumentError):
            C.invoke("anka.abhaajya_1", [1])
        with self.assertRaises(CommandArgumentError):
            C.invoke("tarka.satyatrika_6", [1, 2, 3])
        with self.assertRaises(CommandArgumentError):
            C.invoke("no.such.command", [])

    def test_example_file_compiles_and_runs(self):
        path = REPO_ROOT / "examples" / "math" / "अङ्ककोश.सूत्र"
        source = path.read_text(encoding="utf-8")
        output, _outcome, _vm = run_source(source)
        self.assertEqual(
            output.splitlines(),
            ["2", "120", "0.5", str(2 ** 0.5), "असत्य"],
        )
        compiled = compile_source(source, str(path), strict_source=True)
        self.assertTrue(compiled.ok, compiled.diagnostics.render_all(source))


if __name__ == "__main__":
    unittest.main()
