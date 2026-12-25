import json
import subprocess
import sys
import unittest

from tests.support import REPO_ROOT


class IndependenceAuditTests(unittest.TestCase):
    def test_generated_audit_is_current(self):
        finished = subprocess.run(
            [sys.executable, "tools/independence_audit.py", "--check"],
            cwd=REPO_ROOT,
            text=True,
            capture_output=True,
        )
        self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)
        self.assertIn("independence audit up to date", finished.stdout)

    def test_audit_records_honest_counts_and_boundaries(self):
        payload = json.loads(
            (REPO_ROOT / "research" / "independence-audit.json").read_text(encoding="utf-8")
        )
        self.assertGreaterEqual(payload["native_catalog"]["natives_total"], 1001)
        self.assertEqual(payload["native_catalog"]["expanded_catalog_commands"], 1153)
        self.assertEqual(payload["native_catalog"]["missing_docs"], [])
        self.assertGreaterEqual(payload["symbol_registry"]["count"], 2000)
        self.assertEqual(
            payload["symbol_registry"]["count"],
            payload["symbol_registry"]["unique_glyphs"],
        )
        self.assertTrue(payload["symbol_registry"]["all_entries_executable_bindings"])
        self.assertTrue(all(payload["verifier_checks"].values()))
        boundaries = " ".join(payload["documented_boundaries"])
        self.assertIn("174", boundaries)
        self.assertIn("1,153", boundaries)
        self.assertIn("2,185", boundaries)
        self.assertIn("Linux x86-64", boundaries)
        portable = payload["portable_library"]
        self.assertEqual(
            portable["portable_entry_programs_not_embedded"],
            ["attention", "depth", "render", "train"],
        )
        self.assertEqual(portable["portable_missing_importable_modules"], [])


if __name__ == "__main__":
    unittest.main()
