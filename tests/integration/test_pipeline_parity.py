"""Plan B — pipeline parity: the PEACOCK kernel chain compiles the mini-corpus.

`peacock.tools.bootstrap.pipeline_parity` runs the seven PEACOCK-written
kernel stages (tokenizer → parser → type model → IR → bytecode → optimizer →
VM) on hello/xor/tour, serializes the verified image to a `.बीज` artifact,
executes it under the Python VM, and compares stdout plus artifact bytes
with the Python-compiled reference.  This test pins that acceptance:
byte-identical stdout, byte-identical artifacts, recorded digests.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from peacock.tools.bootstrap import PIPELINE_PROGRAMS, pipeline_parity


class TestPipelineParity(unittest.TestCase):
    summary: dict = {}

    @classmethod
    def setUpClass(cls) -> None:
        # write=True records build/bootstrap/pipeline-parity.json (acceptance:
        # "artifact digest recorded") and the per-program .बीज artifacts.
        cls.summary = pipeline_parity(write=True, verbose=False)

    def test_three_programs(self) -> None:
        self.assertEqual(self.summary["programs"], 3)
        self.assertEqual(len(PIPELINE_PROGRAMS), 3)

    def test_all_seven_stages_verified(self) -> None:
        expected = ["tokenizer", "parser", "type", "ir", "bytecode", "optimizer", "vm"]
        self.assertEqual(self.summary["stages"], expected)
        for row in self.summary["results"]:
            self.assertTrue(row["ok"], f"{row['program']}: {row.get('error')}")
            for stage in expected:
                self.assertIn(stage, row["stages"], f"{row['program']} missing {stage}")
                self.assertTrue(
                    row["stages"][stage].get("verified"),
                    f"{row['program']} stage {stage} not verified",
                )

    def test_stdout_byte_identical(self) -> None:
        for row in self.summary["results"]:
            self.assertTrue(
                row["stdout_equal"],
                f"{row['program']}: pipeline stdout differs from Python artifact",
            )

    def test_artifacts_byte_identical_and_digest_recorded(self) -> None:
        for row in self.summary["results"]:
            self.assertTrue(row["artifacts_equal"], row["program"])
            self.assertEqual(len(row["digest"]), 64)
            self.assertEqual(row["digest"], row["digest_python"])
            self.assertGreater(row["bytes"], 0)

    def test_report_written(self) -> None:
        report = Path(self.summary["report"])
        self.assertTrue(report.is_file())
        self.assertIn("results", report.read_text(encoding="utf-8"))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
