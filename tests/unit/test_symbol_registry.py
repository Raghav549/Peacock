import gzip
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from peacock.math import symbols as S
from tests.support import REPO_ROOT


def _seed_built(tmp: str, source: str, tool_name: str) -> tuple[Path, Path]:
    """Extract the seed compiler into tmp and build a native tool with it."""
    seed_path = Path(tmp) / "sankalak"
    seed_path.write_bytes(gzip.decompress(
        (REPO_ROOT / "bootstrap/native/sankalak-linux-x86_64.gz").read_bytes()))
    seed_path.chmod(0o755)
    tool = Path(tmp) / tool_name
    subprocess.run([str(seed_path), source, "-o", str(tool)],
                   cwd=REPO_ROOT, check=True, capture_output=True, text=True)
    return seed_path, tool


class SymbolRegistryTests(unittest.TestCase):
    def test_generated_files_are_current(self):
        # The registry is regenerated natively by
        # tools/generate_symbol_registry.सूत्र; build it with the
        # checked-in seed compiler and run --check.
        if sys.platform == "linux" and platform.machine() in ("x86_64", "AMD64"):
            with tempfile.TemporaryDirectory() as tmp:
                _seed, generator = _seed_built(
                    tmp, "tools/generate_symbol_registry.सूत्र", "generate_symbol_registry")
                finished = subprocess.run([str(generator), "--check"],
                                          cwd=REPO_ROOT, text=True, capture_output=True)
                self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)

    def test_independent_verifier_passes(self):
        # The verifier is native (tools/verify_symbol_registry.सूत्र);
        # build it with the checked-in seed compiler and run it.
        if sys.platform == "linux" and platform.machine() in ("x86_64", "AMD64"):
            with tempfile.TemporaryDirectory() as tmp:
                _seed, verifier = _seed_built(
                    tmp, "tools/verify_symbol_registry.सूत्र", "verify_symbol_registry")
                finished = subprocess.run([str(verifier)],
                                          cwd=REPO_ROOT, text=True, capture_output=True)
                self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)
                self.assertIn("symbol registry verified", finished.stdout)

    def test_lookup_by_id_name_and_glyph(self):
        by_id = S.lookup("arya-001")
        self.assertEqual(by_id.glyph, "क")
        self.assertEqual(S.lookup("आर्यभटसंज्ञा_क_अ"), by_id)
        self.assertEqual(S.lookup("क"), by_id)
        self.assertEqual(S.evaluate(by_id), 1)
        with self.assertRaises(KeyError):
            S.lookup("no-such-symbol")

    def test_aryabhata_worked_values(self):
        self.assertEqual(S.evaluate("क"), 1)
        self.assertEqual(S.evaluate("ख"), 2)
        self.assertEqual(S.evaluate("य"), 30)
        self.assertEqual(S.evaluate("ह"), 100)
        self.assertEqual(S.evaluate("कि"), 100)
        self.assertEqual(S.evaluate("गि"), 300)
        self.assertEqual(S.evaluate("ङु"), 50000)
        self.assertEqual(S.evaluate("शु"), 700000)
        # ki and ha genuinely collide in value in the historical notation while
        # remaining distinct symbols.
        self.assertNotEqual(S.lookup("कि").id, S.lookup("ह").id)

    def test_attested_tables(self):
        self.assertEqual(S.evaluate("क्"), 1)
        self.assertEqual(S.evaluate("ञ्"), 0)
        self.assertEqual(S.lookup("पिङ्गलगण_य").expected, "लग्ग")
        self.assertEqual(S.lookup("आर्यभटस्थान_कोटि").expected, 10 ** 7)
        self.assertEqual(S.evaluate("भूतसंख्या_शून्य_०"), 0)
        self.assertEqual(len(S.lookup("प्रत्याहार_हल्").expected), 33)
        self.assertIn("अ इ उ ण्", S.evaluate("shiva-01"))

    def test_truth_functions_and_arity_errors(self):
        self.assertTrue(S.evaluate("truth-006", False, False, True))
        self.assertTrue(S.evaluate("truth-006", False, True, False))
        self.assertFalse(S.evaluate("truth-006", True, True, True))
        self.assertTrue(S.evaluate("truth-255", True, True, True))
        self.assertFalse(S.evaluate("truth-000", True, True, True))
        with self.assertRaises(TypeError):
            S.evaluate("truth-006", True, False)
        with self.assertRaises(TypeError):
            S.evaluate("truth-006", 1, 2, 3)
        with self.assertRaises(TypeError):
            S.evaluate("prime-001", True)

    def test_original_family_semantics(self):
        self.assertEqual(S.evaluate("prime-300"), 1987)
        self.assertEqual(S.evaluate("factorial-005"), 120)
        self.assertEqual(S.evaluate("fib-010"), 55)
        self.assertEqual(S.evaluate("square-012"), 144)
        self.assertAlmostEqual(S.evaluate("radical-002"), 2 ** 0.5)
        self.assertEqual(S.evaluate("fraction-002"), 0.5)
        families = S.families()
        self.assertEqual(sum(families.values()), len(S.load_symbols()))
        self.assertGreaterEqual(len(S.load_symbols()), 2000)


if __name__ == "__main__":
    unittest.main()
