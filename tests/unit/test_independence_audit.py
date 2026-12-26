import gzip
import json
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT


def _seed_built(tmp: str, source: str, tool_name: str) -> Path:
    """Extract the seed compiler into tmp and build a native tool with it."""
    seed_path = Path(tmp) / "sankalak"
    seed_path.write_bytes(gzip.decompress(
        (REPO_ROOT / "bootstrap/native/sankalak-linux-x86_64.gz").read_bytes()))
    seed_path.chmod(0o755)
    tool = Path(tmp) / tool_name
    subprocess.run([str(seed_path), source, "-o", str(tool)],
                   cwd=REPO_ROOT, check=True, capture_output=True, text=True)
    return tool


class IndependenceAuditTests(unittest.TestCase):
    def test_generated_audit_is_current(self):
        # The audit is a native tool (tools/independence_audit.सूत्र);
        # build it with the checked-in seed compiler and run --check.
        if sys.platform == "linux" and platform.machine() in ("x86_64", "AMD64"):
            with tempfile.TemporaryDirectory() as tmp:
                tool = _seed_built(
                    tmp, "tools/independence_audit.सूत्र", "independence-audit")
                finished = subprocess.run(
                    [str(tool), "--check"],
                    cwd=REPO_ROOT,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(finished.returncode, 0, finished.stdout + finished.stderr)
                self.assertIn("independence audit up to date", finished.stdout)

    def test_audit_records_honest_counts_and_boundaries(self):
        payload = json.loads(
            (REPO_ROOT / "research/independence-audit.json").read_text(encoding="utf-8")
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
