"""Keep the offline playground payload in sync with the reference interpreter."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
PLAY = ROOT / "docs/playground"


class PlaygroundTests(unittest.TestCase):
    def test_canonical_public_logo_and_light_coral_palette(self):
        html = (PLAY / "index.html").read_text(encoding="utf8")
        self.assertIn('src="../assets/peacock.svg"', html)
        self.assertIn('href="../assets/peacock.svg"', html)
        self.assertEqual(
            (PLAY / "../assets/peacock.svg").read_bytes(),
            (ROOT / "assets/peacock.svg").read_bytes(),
        )
        for token in ("color-scheme: light", "#ff485a", "#fff5f6", "#48202a", "#b42340", ":focus-visible"):
            self.assertIn(token, html)

    def test_archive_and_samples(self):
        html = (PLAY / "index.html").read_text(encoding="utf8")
        samples = dict(re.findall(r"^  (\w+): \x60(.*?)\x60,", html, re.M | re.S))
        self.assertEqual(set(samples), {"hello", "tour", "xor", "check", "vyakarana"})
        with tempfile.TemporaryDirectory() as tmp:
            with zipfile.ZipFile(PLAY / "peacock-pkg.zip") as archive:
                for file in (ROOT / "peacock").rglob("*"):
                    if file.suffix in {".py", ".json", ".c", ".h"} and file.is_file():
                        name = file.relative_to(ROOT).as_posix()
                        self.assertEqual(archive.read(name), file.read_text(encoding="utf8").encode(), name)
                archive.extractall(tmp)
            for name, source in samples.items():
                with self.subTest(sample=name):
                    Path(tmp, "main.सूत्र").write_text(source, encoding="utf8")
                    cmd = [sys.executable, "-X", "utf8", "-m", "peacock",
                           "run", "main.सूत्र", "--strict-source"]
                    if name == "xor":
                        cmd.extend(["--grant", "गणना"])
                    result = subprocess.run(cmd, cwd=tmp, env={**os.environ, "PYTHONPATH": tmp},
                                            capture_output=True, encoding="utf8", timeout=60)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertTrue(result.stdout.strip())
