"""Run complete reference programs in the Markdown guides in isolated roots."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.support import REPO_ROOT


class DocumentationTests(unittest.TestCase):
    def test_complete_reference_programs(self):
        count = 0
        for folder in (REPO_ROOT, REPO_ROOT / "docs"):
            pattern = "*.md" if folder == REPO_ROOT else "**/*.md"
            for path in sorted(folder.glob(pattern)):
                source = path.read_text(encoding="utf8")
                for block in re.finditer(r"^```[^\n]*\n(.*?)^```", source, re.M | re.S):
                    program = block.group(1)
                    if not re.search(r"^कार्य मुख्य\s*\(", program, re.M):
                        continue
                    count += 1
                    with self.subTest(path=path, line=source.count("\n", 0, block.start()) + 1):
                        self.run_program(program)
        self.assertGreaterEqual(count, 16)

    def run_program(self, program):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            main = root / "main.सूत्र"
            main.write_text(program, encoding="utf8")
            (root / "input.txt").write_text("test", encoding="utf8")
            helper = REPO_ROOT / "examples/modules/सहायक.सूत्र"
            (root / helper.name).write_bytes(helper.read_bytes())
            args = [sys.executable, "-X", "utf8", "-m", "peacock", "run", str(main), "--root", tmp]
            for cap in ("सञ्चय", "गणना", "दृश्य"):
                if "अधिकार " + cap in program:
                    args.extend(["--grant", cap])
            if "चित्र.प्रदर्शय" in program:
                args.extend(["--present", str(root / "frames")])
            result = subprocess.run(args, cwd=REPO_ROOT, capture_output=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stderr.decode("utf8"))
