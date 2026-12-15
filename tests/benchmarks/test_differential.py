"""Plan G: checked-in differential (VM vs native) benchmark artifacts."""

from __future__ import annotations

import json
import unittest

from tests.support import REPO_ROOT, compile_ok


class DifferentialBenchmarkArtifacts(unittest.TestCase):
    def test_checked_in_json_records_both_backends(self):
        path = REPO_ROOT / "benchmarks" / "differential-vm-native.json"
        document = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(document["schema"], 1)
        environment = document["environment"]
        for key in ("python", "platform", "machine", "cpu_count", "total_ram_bytes",
                    "c_compiler", "git_commit"):
            self.assertIn(key, environment)
        program = document["program"]
        self.assertIn("max_steps", program)
        self.assertIn("source_bytes", program)
        self.assertTrue(program["stdout"])
        self.assertTrue(program["stdout_sha256"])
        row = document["results"][0]
        self.assertEqual(row["category"], "differential")
        self.assertGreater(row["vm"]["seconds"], 0.0)
        self.assertGreater(row["native"]["seconds"], 0.0)
        self.assertGreaterEqual(len(row["vm"]["samples"]), 3)
        self.assertGreaterEqual(len(row["native"]["samples"]), 3)
        self.assertIn("flags", row["native"])
        self.assertIn("-std=c11", row["native"]["flags"])
        self.assertGreater(row["speedup_vm_over_native"], 0.0)
        self.assertTrue(row["stdout_identical"])
        self.assertTrue(document["reproduction"])
        self.assertTrue(
            any("differential.py" in command for command in document["reproduction"])
        )

    def test_docs_note_documents_reproduction_and_result(self):
        note = (REPO_ROOT / "docs" / "benchmarks" / "differential.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("benchmarks/differential.py", note)
        self.assertIn("checksum: 40354591", note)
        self.assertIn("Speedup", note)
        self.assertIn("slower", note)  # the slower-case publishing rule

    def test_kernel_is_checked_in_and_compiles(self):
        source = (REPO_ROOT / "benchmarks" / "differential_kernel.सूत्र").read_text(
            encoding="utf-8"
        )
        result = compile_ok(source, "benchmarks/differential_kernel.सूत्र")
        self.assertTrue(result.ok)


if __name__ == "__main__":
    unittest.main()
