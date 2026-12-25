import unittest
import json
import subprocess
import sys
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
        tag = subprocess.check_output(
            [sys.executable, "tools/preview.py"], cwd=root, text=True
        ).strip()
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
