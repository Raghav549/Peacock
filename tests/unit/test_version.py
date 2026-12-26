import unittest
import gzip
import json
import platform
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

import peacock
from peacock.compiler.tokens import KNOWN_CAPABILITIES, KNOWN_NAMESPACES, RESERVED_FUTURE
from peacock.compiler import builtins


class VersionTests(unittest.TestCase):
    def test_package_metadata(self):
        self.assertEqual(peacock.__version__, "0.16.0")
        root = Path(__file__).resolve().parents[2]
        package = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        editor = json.loads((root / "editors/vscode/package.json").read_text(encoding="utf-8"))
        self.assertEqual(package["project"]["version"], peacock.__version__)
        self.assertEqual(editor["version"], peacock.__version__)
        self.assertEqual(peacock.LANGUAGE_VERSION, "0.4")
        self.assertEqual(peacock.__codename__, "Fledgling")
        self.assertEqual(package["tool"]["peacock"]["preview"], 0)

    def test_release_tag_from_native_preview_tool(self):
        # The tag is resolved by tools/preview.सूत्र; build it with the
        # checked-in native seed compiler and run it in the source tree.
        if sys.platform != "linux" or platform.machine() not in ("x86_64", "AMD64"):
            self.skipTest("the checked-in seed compiler is linux-x86_64 only")
        root = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            seed = Path(tmp) / "sankalak"
            seed.write_bytes(gzip.decompress(
                (root / "bootstrap/native/sankalak-linux-x86_64.gz").read_bytes()))
            seed.chmod(0o755)
            preview = Path(tmp) / "preview"
            subprocess.run(
                [str(seed), "tools/preview.सूत्र", "--library",
                 "bootstrap/library.inc", "-o", str(preview)],
                cwd=root, check=True, capture_output=True, text=True)
            tag = subprocess.check_output([str(preview)], cwd=root, text=True).strip()
        self.assertEqual(tag, "v0.16.0")

    def test_capabilities_are_documented_and_small(self):
        self.assertEqual(set(KNOWN_CAPABILITIES), {"compute", "fs", "ui", "network"})
        self.assertEqual(set(builtins.NAMESPACES), set(KNOWN_NAMESPACES) | {"text", "process", "fs"})

    def test_reserved_future_keywords(self):
        self.assertIn("मिलान", RESERVED_FUTURE)
        self.assertIn("असामकालिक", RESERVED_FUTURE)
        self.assertIn("कार्यान्वयन", RESERVED_FUTURE)

    def test_every_native_has_a_signature_and_doc(self):
        missing = [name for name in builtins.NATIVES if name not in builtins.NATIVE_DOCS]
        self.assertEqual(missing, [])
        for name, signatures in builtins.NATIVES.items():
            self.assertTrue(signatures, name)
            for signature in signatures:
                self.assertTrue(signature.capability is None or signature.capability in KNOWN_CAPABILITIES)


if __name__ == "__main__":
    unittest.main()
