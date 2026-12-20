"""Exercise the bootstrap compiler through three native generations."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from peacock.tools.bootstrap_compiler import seed
from tests.support import REPO_ROOT, run_source


class BootstrapCompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compiler = os.environ.get("PEACOCK_ZIG")
        cls.cc = [compiler, "cc"] if compiler else [shutil.which("cc")]
        if not cls.cc[0]:
            raise unittest.SkipTest("requires cc or PEACOCK_ZIG")
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        seed(cls.root)
        cls.source = (cls.root / "compiler.सूत्र").read_bytes()
        cls.build("seed")
        for previous, target in (("seed", "one"), ("one", "two")):
            result = cls.invoke(previous, cls.source)
            if result.returncode:
                raise RuntimeError(result.stderr.decode())
            cls.build(target, result.stdout)

    @classmethod
    def build(cls, name, source=None):
        if source is not None:
            (cls.root / (name + ".c")).write_bytes(source)
        subprocess.run([*cls.cc, "-std=c11", "-O1", "-s", name + ".c", "runtime.c",
                        "-lm", "-o", name + ".exe"], cwd=cls.root, check=True, timeout=180)

    @classmethod
    def invoke(cls, name, data=b""):
        # No subprocess tools available to the native program through PATH.
        return subprocess.run([str(cls.root / (name + ".exe"))], input=data,
                              cwd=cls.root, env={**os.environ, "PATH": ""},
                              capture_output=True, timeout=60)

    def test_self_rebuild(self):
        third = self.invoke("two", self.source)
        self.assertEqual(third.returncode, 0, third.stderr)
        for name in ("one", "two"):
            self.assertEqual(third.stdout, (self.root / (name + ".c")).read_bytes())
        self.assertIn(b"K_ENTRY(", third.stdout)

    def compare(self, source):
        expected = run_source(source)[0]
        first = self.invoke("one", source.encode())
        second = self.invoke("two", source.encode())
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.build("program", second.stdout)
        output = self.invoke("program")
        self.assertEqual(output.returncode, 0, output.stderr)
        self.assertEqual(output.stdout.decode(), expected)
        return second.stdout

    def test_hello(self):
        self.compare((REPO_ROOT / "examples/hello.सूत्र").read_text(encoding="utf-8"))

    def test_scope_calls_loops_and_optimization(self):
        code = self.compare("""
        कार्य मुख्य() -> एकक {
            स्थापय परिवर्तनीय योग = ०;
            स्थापय परिवर्तनीय क = १;
            यावत् क <= ५ {
                योग = योग + गणय(क);
                क += १;
            }
            निश्चिनु योग == १५३;
            यदि सत्य वा (१ / ० == ०) { मुद्रय(पाठ्यीकरण(योग)); }
        }
        कार्य गणय(क: पूर्णाङ्क) -> पूर्णाङ्क {
            यदि क <= १ { प्रत्यानय १; }
            प्रत्यानय (क + ०) * गणय(क - १);
        }
        """)
        self.assertNotIn(b'K_INT(0)\nK_BINARY("+")', code)

    def test_record_and_list(self):
        self.compare(r'''
        संघटन बिन्दुः { निर्देशाङ्कः: पूर्णाङ्क }
        कार्य मुख्य() -> एकक {
            स्थापय स्थानम् = बिन्दुः(२);
            स्थापय फलम्: सूची<पूर्णाङ्क> = [];
            स्थानम्.निर्देशाङ्कः = ९;
            फलम्.योजय(स्थानम्.निर्देशाङ्कः);
            मुद्रय("🦚 \"क\" " + पाठ्यीकरण(फलम्.प्राप्नु(०)));
        }
        ''')

    def test_reject_before_emission(self):
        for body in (
            "स्थापय क = १; क = २;", "स्थापय क = क;", "स्थापय क = १; स्थापय क = २;",
            "स्थापय अ: पूर्णाङ्क = सत्य;", "यदि १ {}", "प्रत्यानय १;", "विच्छिन्दु;",
            "स्थापय x = ३;", "स्थापय क = ١;", "स्थापय क = 1;", "अज्ञात();",
            'मुद्रय("अ", "ब");', 'मुद्रय("अ);', "सञ्चय.पाठ्यपठन(\"-\");",
            'यदि सत्य { स्थापय अ = १; } मुद्रय(पाठ्यीकरण(अ));',
        ):
            with self.subTest(body=body):
                result = self.invoke("two", ("कार्य मुख्य() { " + body + " }").encode())
                self.assertEqual(result.returncode, 3, result.stdout[:200])
                self.assertEqual(result.stdout, b"")
                self.assertTrue(result.stderr)
