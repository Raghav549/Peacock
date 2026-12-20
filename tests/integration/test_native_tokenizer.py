"""Compare the standalone compiled kernel with the bootstrap lexer."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from peacock.compiler.lexer import lex
from peacock.compiler.tokens import KEYWORDS
from peacock.tools.native_tokenizer import emit
from tests.support import REPO_ROOT


def expected_dump(source):
    tokens, diagnostics = lex(source, strict=True)
    assert not diagnostics.has_errors, diagnostics.render_all(source)
    labels = [str(len(tokens) - 1)]
    for t in tokens[:-1]:
        if t.kind.name == "STRING":
            labels.append("str:" + source[t.span.start + 1:t.span.end - 1])
        elif t.kind.name in ("INT", "FLOAT"):
            labels.append("num:" + t.text)
        elif t.kind.name == "IDENT":
            labels.append("id:" + t.text)
        else:
            labels.append(("kw:" if t.text in KEYWORDS else "op:") + t.text)
    return ("\n".join(labels) + "\n").encode()


class NativeFrontend(unittest.TestCase):
    stage = "tokenizer"

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        directory = Path(cls.tmp.name)
        key = "PEACOCK_" + cls.stage.upper()
        if key in os.environ:
            cls.exe = Path(os.environ[key]).resolve(strict=True)
        elif shutil.which("cc"):
            emit(directory, cls.stage)
            cls.exe = directory / (cls.stage + (".exe" if os.name == "nt" else ""))
            subprocess.run(["cc", "-std=c11", "-O2", "runtime.c", cls.stage + ".c",
                            "-lm", "-o", str(cls.exe)], cwd=directory, check=True)
        else:
            raise unittest.SkipTest(f"requires cc or {key}")

    def invoke(self, data, *args):
        return subprocess.run([str(self.exe), *args], input=data, capture_output=True,
                              timeout=30, cwd=self.tmp.name, env={**os.environ, "PATH": ""})


class NativeTokenizerTests(NativeFrontend):
    def test_distribution_token_streams(self):
        for folder in ("examples", "selfhost", "benchmarks", "linguist", "website"):
            for path in sorted((REPO_ROOT / folder).rglob("*.सूत्र")):
                if path.parent.name == "invalid":
                    continue
                with self.subTest(path=path):
                    source = path.read_text(encoding="utf-8")
                    result = self.invoke(source.encode(), "--dump")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    expected = expected_dump(source)
                    if expected != result.stdout:
                        for i, (a, b) in enumerate(zip(expected.splitlines(), result.stdout.splitlines())):
                            self.assertEqual(a, b, f"dump line {i+1}: {a[:80]!r} != {b[:80]!r}")
                        self.fail("dump lengths or line endings differ")

    def test_input_boundary(self):
        for invalid in (b"\xc0\x80", b"\xe0\x80\x80", b"\xed\xa0\x80", b"\xf4\x90\x80\x80",
                        b"\x80", b"\xf0\x90", b"a" * (256 * 1024 + 1)):
            with self.subTest(prefix=invalid[:4]):
                result = self.invoke(invalid)
                self.assertEqual(result.returncode, 3)
                self.assertFalse(result.stdout)
        self.assertEqual(self.invoke(b"", "filename").returncode, 2)
        self.assertEqual(self.invoke(b"").stdout, b"0\n")

    def test_long_string_and_nested_comments(self):
        source = '/* क /* ख */ ग */ "' + '🦚किं' * 2048 + r'\"अ"'
        result = self.invoke(source.encode(), "--dump")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, expected_dump(source))


class NativeParserTests(NativeFrontend):
    stage = "parser"

    def test_distribution_source_ast(self):
        from peacock.compiler.parser import parse
        from peacock.compiler.selfhost_parser import _render_module

        for folder in ("examples", "selfhost", "benchmarks", "linguist", "website"):
            for path in sorted((REPO_ROOT / folder).rglob("*.सूत्र")):
                if path.parent.name == "invalid":
                    continue
                with self.subTest(path=path):
                    source = path.read_text(encoding="utf-8")
                    tokens, diagnostics = lex(source, str(path), strict=True)
                    self.assertFalse(diagnostics.has_errors)
                    module, diagnostics = parse(tokens, source, str(path))
                    self.assertFalse(diagnostics.has_errors)
                    result = self.invoke(source.encode())
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.decode().strip(), _render_module(module, source).strip())

    def test_positioned_errors(self):
        from tests.integration.test_selfhost_parser import INVALID_SYNTAX

        for path, message in INVALID_SYNTAX.items():
            with self.subTest(path=path):
                result = self.invoke((REPO_ROOT / path).read_bytes())
                self.assertEqual(result.returncode, 3)
                for expected in ("PE4020", message, "line ", "column "):
                    self.assertIn(expected, result.stderr.decode())
        self.assertEqual(self.invoke(b"", "--dump").returncode, 2)


class NativeKernelChecks(unittest.TestCase):
    def test_native_kernel_checks_match_vm(self):
        from peacock.tools.native_tokenizer import CHECKS
        from tests.support import run_source

        supplied = os.environ.get("PEACOCK_KERNEL_DIR")
        if not supplied and not shutil.which("cc"):
            self.skipTest("requires cc or PEACOCK_KERNEL_DIR")
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(supplied or tmp).resolve()
            for stage in CHECKS:
                with self.subTest(stage=stage):
                    exe = directory / ("peacock-" + stage + (".exe" if os.name == "nt" else ""))
                    if not supplied:
                        emit(directory, stage)
                        subprocess.run(["cc", "-std=c11", "-O1", "runtime.c", stage + ".c",
                                        "-lm", "-o", str(exe)], cwd=directory, check=True)
                    source = (REPO_ROOT / "selfhost" / (stage + ".सूत्र")).read_text(encoding="utf-8")
                    stdout, _, _ = run_source(source)
                    result = subprocess.run([str(exe)], cwd=tmp, capture_output=True, input=b"",
                                            env={**os.environ, "PATH": ""}, timeout=30)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.decode(), stdout)
                    self.assertIn("checks passed", stdout)
