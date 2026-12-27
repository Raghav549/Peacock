"""Tests for सङ्कलक, the self-hosted x86-64 native compiler.

The compiler is built once from the native seed (tools/native-compiler.सूत्र,
seed-built, which also checks that stage1 reproduces itself and that
stage2 == stage3).
Programs compiled by it are static ELF files; where possible their behaviour
is compared with the C VM.
"""
from __future__ import annotations

import io
import json
import os
import platform
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from peacock.compiler.pipeline import compile_source
from peacock.runtime.host import HostPolicy
from peacock.runtime.vm import VM
from tests.native_toolchain import CC, c_vm, native_compiler, sankalak
from tests.support import REPO_ROOT

SOURCES = REPO_ROOT / "सङ्कलक"
BOOTSTRAP = REPO_ROOT / "bootstrap"
LIBRARY = ["--library", str(BOOTSTRAP / "library.inc"), "--library", str(BOOTSTRAP / "grammar.inc")]
LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine() in ("x86_64", "AMD64")


def program(body: str, declarations: str = "") -> str:
    return f"प्रकरण परीक्षा\n{declarations}कार्य मुख्य() -> एकक {{\n{body}\n}}\n"


@unittest.skipUnless(LINUX_X86_64 and shutil.which("cc") and shutil.which("basenc"),
                     "needs Linux x86-64, a C compiler and basenc")
class SankalakTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.dir = Path(tmp.name)
        cls.compiler = sankalak()
        cls.vm = c_vm()

    def compile(self, path: Path, name: str, cwd: Path | None = None) -> Path:
        out = self.dir / name
        result = subprocess.run([str(self.compiler), path.name, "-o", str(out)], cwd=cwd or path.parent,
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        return out

    def build(self, source: str, name: str = "p") -> Path:
        path = self.dir / f"{name}.सूत्र"
        path.write_text(source, encoding="utf-8")
        return self.compile(path, name)

    def run_binary(self, exe: Path, data: bytes = b"", cwd: Path | None = None, args=()):
        return subprocess.run([str(exe), *args], input=data, capture_output=True, timeout=60,
                              cwd=cwd or self.dir, env={})

    def assert_runs(self, source: str, stdout: str, code: int = 0, stderr: str = "", name: str = "p"):
        result = self.run_binary(self.build(source, name))
        self.assertEqual(result.stderr.decode("utf-8"), stderr)
        self.assertEqual(result.stdout.decode("utf-8"), stdout)
        self.assertEqual(result.returncode, code)

    def assert_matches_vm(self, path: Path, cwd: Path | None = None):
        cwd = cwd or path.parent
        native = self.run_binary(self.compile(path, path.stem, cwd), cwd=cwd)
        reference = subprocess.run([str(self.vm), path.name], capture_output=True, timeout=60, cwd=cwd)
        self.assertEqual((native.returncode, native.stdout, native.stderr),
                         (reference.returncode, reference.stdout, reference.stderr))

    # तन्त्रजाल now delegates SHA-256 to गूढलेख (native bitwise words), which
    # the Python-VM dialect cannot parse. These four examples therefore run
    # native-only: compiled by sankalak, checked for determinism and for the
    # same output markers the VM-era assertions used (see matrix row:
    # तन्त्रजाल SHA-256 dedup, path (b)).
    NATIVE_ONLY_EXAMPLES = {
        "examples/tensors.सूत्र": ("max abs difference: 0.0",),
        "examples/xor.सूत्र": ("epochs: 400", "accuracy: 1.0"),
        "examples/layernorm_demo.सूत्र": ("epochs: 100", "accuracy: 1.0"),
        "examples/transformer_demo.सूत्र": ("params: 976",),
    }

    def assert_matches_native(self, path: Path, markers):
        exe = self.compile(path, path.stem)
        first = self.run_binary(exe)
        second = self.run_binary(exe)
        self.assertEqual(first.returncode, 0, first.stderr.decode("utf-8", "replace"))
        self.assertEqual((first.returncode, first.stdout, first.stderr),
                         (second.returncode, second.stdout, second.stderr))
        for marker in markers:
            self.assertIn(marker.encode(), first.stdout)

    def assert_files_match_vm(self, path: Path, options=()):
        """Run both with --output/--frames in empty directories and compare every file."""
        exe = self.compile(path, path.stem)
        results = []
        for kind, command in (("native", [str(exe)]), ("vm", [str(self.vm)])):
            folder = self.dir / f"{path.stem}-{kind}"
            folder.mkdir()
            args = [*command, "--output", "out", "--frames", "frame", *options]
            if kind == "vm":
                args.append(str(path))
            result = subprocess.run(args, cwd=folder, capture_output=True, timeout=120, env={})
            files = {f.name: f.read_bytes() for f in sorted(folder.iterdir())}
            results.append((result.returncode, result.stdout, result.stderr, files))
        self.assertEqual(results[0][:3], results[1][:3])
        self.assertEqual(results[0][3], results[1][3])
        return results[0]

    # ---------- bootstrap ----------

    def test_output_is_a_static_elf(self):
        data = self.compiler.read_bytes()
        self.assertEqual(data[:5], b"\x7fELF\x02")
        phoff, phentsize, phnum = struct.unpack_from("<Q14xHH", data, 32)
        types = [struct.unpack_from("<I", data, phoff + i * phentsize)[0] for i in range(phnum)]
        self.assertNotIn(3, types, "PT_INTERP: the binary needs a dynamic loader")
        self.assertNotIn(2, types, "PT_DYNAMIC: the binary is dynamically linked")

    def test_unreachable_functions_are_not_emitted(self):
        hello = self.build(program('    मुद्रय("नमः");'), "tiny")
        upper = self.build(program('    मुद्रय("नमः".बृहदक्षर());'), "upper")
        self.assertLess(hello.stat().st_size, 20_000)
        # The case-mapping tables are linked only when used.
        self.assertGreater(upper.stat().st_size, hello.stat().st_size + 15_000)

    def test_compiler_reproduces_itself(self):
        out = self.dir / "again"
        subprocess.run([str(self.compiler), *LIBRARY, "आदेशः.सूत्र", "-o", str(out)], cwd=SOURCES, check=True,
                       capture_output=True, timeout=60, env={})
        self.assertEqual(out.read_bytes(), self.compiler.read_bytes())

    @unittest.skipUnless(CC, "needs a C compiler")
    def test_native_and_c_seeds_reach_the_same_compiler(self):
        """Two unrelated seeds, one result: neither can add anything of its own."""
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([str(native_compiler()), tmp, "--c-seed"], cwd=REPO_ROOT,
                           check=True, capture_output=True, timeout=600)
            self.assertEqual((Path(tmp) / "sankalak").read_bytes(), sankalak().read_bytes())

    def test_runtime_directory_replaces_the_embedded_runtime(self):
        """PCK-0012: a compiler built by an older one must take the runtime of its own source tree."""
        with tempfile.TemporaryDirectory() as tmp:
            for path in SOURCES.glob("*.सूत्र"):
                shutil.copy(path, tmp)
            changed = Path(tmp) / "आधाररूपम्.सूत्र"
            text = changed.read_text(encoding="utf-8")
            self.assertIn('"असत्य"', text)
            changed.write_text(text.replace('"असत्य"', '"नैव"'), encoding="utf-8")
            entry = Path(tmp) / "प.सूत्र"
            entry.write_text(program("मुद्रय(पाठ्यीकरण([१ > २]));"), encoding="utf-8")
            for options, expected in (((), "[असत्य]\n"), (("--runtime", tmp + "/"), "[नैव]\n")):
                subprocess.run([str(sankalak()), *options, str(entry), "-o", tmp + "/p"], check=True, timeout=60)
                self.assertEqual(subprocess.run([tmp + "/p"], capture_output=True, timeout=60).stdout.decode(), expected)
        script = (REPO_ROOT / "tools" / "native-compiler.सूत्र").read_text(encoding="utf-8")
        self.assertIn('"--runtime"', script)
        self.assertIn('"/stage0"', script)

    def test_build_needs_neither_c_nor_python(self):
        # The builder binary needs no PATH at all: it extracts the seed
        # natively and resolves pwd/env/chmod by absolute path.
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            subprocess.run([str(native_compiler()), str(out)], cwd=REPO_ROOT,
                           check=True, capture_output=True, timeout=600, env={})
            self.assertEqual((out / "sankalak").read_bytes(), sankalak().read_bytes())

    def test_native_build_of_the_c_backend_compiler_reproduces_seed(self):
        native = self.compile(REPO_ROOT / "bootstrap" / "compiler.सूत्र", "peacockc_native")
        for source, expected in (("compiler.सूत्र", "seed.c"), ("control.सूत्र", "control.inc")):
            with self.subTest(source=source):
                result = self.run_binary(native, (REPO_ROOT / "bootstrap" / source).read_bytes())
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, (REPO_ROOT / "bootstrap" / expected).read_bytes())

    # ---------- differential ----------

    def test_repository_programs_match_the_vm(self):
        for relative in ("examples/hello.सूत्र", "examples/native.सूत्र", "examples/tour.सूत्र",
                         "examples/viparyaya.सूत्र", "examples/historical_math.सूत्र", "bootstrap/direct/वर्गयोग.सूत्र",
                         "bootstrap/portable/render.सूत्र", "bootstrap/portable/attention.सूत्र",
                         "bootstrap/portable/depth.सूत्र", "bootstrap/portable/train.सूत्र",
                         "selfhost/bytecode.सूत्र", "selfhost/ir.सूत्र", "selfhost/native.सूत्र",
                         "selfhost/optimizer.सूत्र", "selfhost/pipeline.सूत्र", "selfhost/type_model.सूत्र",
                         "selfhost/vm.सूत्र",
                         # modules built into the compiler, and model declarations
                         "examples/agents.सूत्र", "examples/autonomous_agent.सूत्र",
                         "examples/colour_lab.सूत्र", "examples/gpu.सूत्र", "examples/motion.सूत्र",
                         "examples/tensors.सूत्र", "examples/vyakarana.सूत्र", "examples/xor.सूत्र",
                         "examples/layernorm_demo.सूत्र", "examples/transformer_demo.सूत्र"):
            with self.subTest(path=relative):
                if relative in self.NATIVE_ONLY_EXAMPLES:
                    self.assert_matches_native(REPO_ROOT / relative,
                                               self.NATIVE_ONLY_EXAMPLES[relative])
                else:
                    self.assert_matches_vm(REPO_ROOT / relative)

    def test_native_symbol_registry_json_matches_python(self):
        """The target emits the registry without a host-language JSON runtime."""
        exe = self.dir / "symbol-registry-json"
        built = subprocess.run(
            [str(self.compiler), "--library", str(BOOTSTRAP / "library.inc"),
             "symbol_registry.सूत्र", "-o", str(exe)],
            cwd=REPO_ROOT / "tools", capture_output=True, timeout=60,
        )
        self.assertEqual(built.returncode, 0, built.stderr.decode("utf-8", "replace"))
        verified = self.run_binary(exe, args=("verify",))
        self.assertEqual(verified.returncode, 0, verified.stderr.decode("utf-8", "replace"))
        dumped = self.run_binary(exe, args=("dump-json",))
        self.assertEqual(dumped.returncode, 0, dumped.stderr.decode("utf-8", "replace"))
        self.assertEqual(dumped.stderr, b"")
        self.assertEqual(
            dumped.stdout,
            (REPO_ROOT / "peacock" / "math" / "data" / "symbols.json").read_bytes(),
        )

    def test_graphics_and_ui_files_match_the_vm(self):
        for name, options in (("colour_spectral", ()), ("present", ()), ("ui_builder", ()),
                              ("ui_events", ("--click", "100,130"))):
            with self.subTest(name=name):
                code, _, stderr, files = self.assert_files_match_vm(REPO_ROOT / "examples" / f"{name}.सूत्र", options)
                self.assertEqual(code, 0, stderr)
                self.assertTrue(files)
        # The Sanskrit option names work like the English ones (last loop: ui_events).
        folder = self.dir / "ui_events-sanskrit"
        folder.mkdir()
        result = self.run_binary(self.dir / "ui_events", cwd=folder,
                                 args=("निर्गम", "out", "चित्रावली", "frame", "स्पर्श", "100,130"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({f.name: f.read_bytes() for f in folder.iterdir()}, files)

    def test_loopback_server_answers_like_the_vm(self):
        path = REPO_ROOT / "examples" / "http_server.सूत्र"
        exe = self.compile(path, "http_server")
        denied = self.run_binary(exe)
        self.assertEqual((denied.returncode, denied.stderr),
                         (3, b"PE4002: loopback server requires --listen\n"))
        body = "नमस्ते".encode()
        request = b"POST /x HTTP/1.1\r\nContent-Length: %d\r\n\r\n" % len(body) + body
        answers = []
        for command in ([str(exe), "--listen"], [str(self.vm), "--listen", str(path)]):
            with subprocess.Popen(command, cwd=self.dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as server:
                try:
                    port = int(server.stdout.readline().split()[-1])
                    with socket.create_connection(("127.0.0.1", port), timeout=10) as client:
                        client.sendall(request)
                        response = b"".join(iter(lambda: client.recv(65536), b""))
                    out, err = server.communicate(timeout=10)
                finally:
                    server.kill()
            answers.append((server.returncode, out, err, response))
        self.assertEqual(answers[0], answers[1])
        self.assertTrue(answers[0][3].startswith(b"HTTP/1.1 200 OK"), answers[0])

    def test_model_declaration_errors_have_locations(self):
        path = self.dir / "model.सूत्र"
        path.write_text("प्रकरण परीक्षा\nउपयोग तन्त्रजाल\nप्रतिमान म {\n    निवेश क्ष: आयाम<दशमलव३२, [३]>\n"
                        "    निर्गम य: आयाम<दशमलव३२, [२]>\n    क्रम { सघन(एककानि: २) }\n}\n"
                        "कार्य मुख्य() -> एकक { }\n", encoding="utf-8")
        result = subprocess.run([str(self.compiler), path.name, "--check"], cwd=self.dir,
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 3)
        self.assertRegex(result.stderr.decode(), r"^PE4020: model\.सूत्र:\d+:\d+: विन्यासदोषः: आयामदोषः")

    def test_language_semantics_match_the_vm(self):
        source = """प्रकरण परीक्षा
संघटन अन्तः { सूची: सूची<दशमलव>  मूल्यम्: सत्यता }
संघटन बाह्यः { नाम: अक्षरमाला  आन्तरः: अन्तः  बहवः: सूची<अन्तः> }

कार्य बाह्यः_वर्णनम्(ब: बाह्यः) -> अक्षरमाला { प्रत्यानय ब.नाम + "/" + पाठ्यीकरण(दैर्घ्य(ब.बहवः)); }
कार्य फिब(क: पूर्णाङ्क) -> पूर्णाङ्क { यदि क < २ { प्रत्यानय क; } प्रत्यानय फिब(क - १) + फिब(क - २); }
कार्य प्रयत्न(क: पूर्णाङ्क) -> पूर्णाङ्क {
    यत्न { यदि क == १ { प्रत्यानय १०; } क्षिप "क्ष"; } गृह्ण (अ) { प्रत्यानय २०; }
    प्रत्यानय ३०;
}

कार्य मुख्य() -> एकक {
    मुद्रय(पाठ्यीकरण(फिब(२०)) + " " + पाठ्यीकरण(-७ / २) + " " + पाठ्यीकरण(-७ % २) + " " + पाठ्यीकरण(७ % -२));
    मुद्रय(पाठ्यीकरण(१.५ * २.०) + " " + पाठ्यीकरण(१.० / ३.०) + " " + पाठ्यीकरण(१००००००००००००००००.०) + " " + पाठ्यीकरण(-०.०));
    स्थापय ब = बाह्यः("क\\\\ख\\"", अन्तः([१.५], सत्य), [अन्तः([], असत्य), अन्तः([२.०, ३.०], सत्य)]);
    मुद्रय(पाठ्यीकरण(ब));
    मुद्रय(ब.वर्णनम्());
    स्थापय सूची: सूची<पूर्णाङ्क> = [५, ३, ९, १, ३];
    सूची.योजय(-२);
    सूची.क्रमय();
    सूची.विपर्यय();
    मुद्रय(पाठ्यीकरण(सूची.निष्कासय()) + " " + पाठ्यीकरण(सूची) + " " + पाठ्यीकरण(सूची.सूचकाङ्क(३)) + " " + पाठ्यीकरण(सूची.अन्तर्भूत(४)));
    स्थापय उ = "a𝔘ñ€क्षि";
    मुद्रय(पाठ्यीकरण(दैर्घ्य(उ)) + " " + उ.विपर्यय() + " " + उ[१] + उ.उपपाठ्य(३, ७) + " " + पाठ्यीकरण(पाठ्य.अष्टकसंख्या(उ)));
    प्रति व मध्ये ["a", "क", "्", " ", "५", "9", "_", "漢"] {
        मुद्रय(पाठ्यीकरण(पाठ्य.वर्णः(व)) + पाठ्यीकरण(पाठ्य.अङ्कः(व)) + पाठ्यीकरण(पाठ्य.रिक्तिः(व)) + पाठ्यीकरण(पाठ्य.चिह्नमात्रा(व)));
    }
    मुद्रय("[" + "  \\t\\n क ख \\r\\n  ".शोधय() + "]" + पाठ्यीकरण("aaaa".विभाजय("aa")) + "aaaa".प्रतिस्थापय("", "."));
    मुद्रय(पाठ्यीकरण(पाठ्य.पङ्क्तिविभाजन("a\\r\\n\\rb")) + पाठ्यीकरण(["क", "ख"].संयोजय("-")));
    यत्न {
        यत्न { क्षिप "क"; } गृह्ण (अ) { क्षिप अ + "ख"; }
    } गृह्ण (आ) { मुद्रय(आ); }
    मुद्रय(पाठ्यीकरण(प्रयत्न(१)) + पाठ्यीकरण(प्रयत्न(२)));
    प्रति क मध्ये ०..३ { यत्न { यदि क == १ { अनुवर्तय; } क्षिप "य" + पाठ्यीकरण(क); } गृह्ण (अ) { मुद्रय(अ); } }
    क्षिप "अन्तः";
}
"""
        path = self.dir / "semantics.सूत्र"
        path.write_text(source, encoding="utf-8")
        self.assert_matches_vm(path)

    def test_math_is_close_to_libm(self):
        source = program("""    प्रति क मध्ये [०.५, १.०, १.४, २.०, १०.०, १००.०] {
        मुद्रय(पाठ्यीकरण(गणित.ज्या(क)));
        मुद्रय(पाठ्यीकरण(गणित.कोटिज्या(क)));
        मुद्रय(पाठ्यीकरण(गणित.घाताङ्क(क)));
        मुद्रय(पाठ्यीकरण(गणित.लघुगणक(क)));
        मुद्रय(पाठ्यीकरण(गणित.वर्गमूल(क)));
    }""", "उपयोग गणित;\n")
        import math
        result = self.run_binary(self.build(source))
        self.assertEqual(result.returncode, 0, result.stderr)
        values = [float(line) for line in result.stdout.split()]
        expected = [f(x) for x in (0.5, 1.0, 1.4, 2.0, 10.0, 100.0)
                    for f in (math.sin, math.cos, math.exp, math.log, math.sqrt)]
        self.assertEqual(len(values), len(expected))
        for got, want in zip(values, expected):
            self.assertLessEqual(abs(got - want), math.ulp(want), (got, want))

    def test_large_angles_use_payne_hanek(self):
        import math
        # Past 2^19·π/2 the Cody–Waite reduction is inexact; includes Kahan's
        # double closest to a multiple of π/2 (61 bits of cancellation). The
        # literal m·2^e is exact because ** is exact for powers of two.
        kahan = math.ldexp(6381956970095103, 797)
        xs = [823550.0, -1e6, 2.0 ** 40, 1e22, -1e300, kahan]

        def literal(x):
            mantissa, exponent = math.frexp(x)
            text = f"{abs(int(mantissa * 2 ** 53))}.0 * (२.० ** {exponent - 53}.0)"
            text = text.translate(str.maketrans("0123456789", "०१२३४५६७८९"))
            return f"-({text})" if x < 0 else text

        body = "".join(f"    मुद्रय(पाठ्यीकरण(गणित.ज्या({literal(x)})) + \" \" + पाठ्यीकरण(गणित.कोटिज्या({literal(x)})));\n" for x in xs)
        result = self.run_binary(self.build(program(body, "उपयोग गणित;\n"), "angles"))
        self.assertEqual(result.returncode, 0, result.stderr)
        got = [float(v) for v in result.stdout.split()]
        # cos(kahan) is -4.687165924254627611...e-19; some libm builds are
        # several ulp off there, so it is compared with the true value.
        want = [f(x) for x in xs for f in (math.sin, math.cos)][:-1] + [-4.687165924254628e-19]
        self.assertEqual(len(got), len(want))
        for x, g, w in zip((x for x in xs for _ in range(2)), got, want):
            self.assertLessEqual(abs(g - w), math.ulp(w), (x, g, w))

    def test_reserved_words_are_not_names(self):
        for source in (program("    स्थापय न = १;"), program("    प्रति प्रतीक्षा मध्ये ०..२ { }")):
            path = self.dir / "kw.सूत्र"
            path.write_text(source, encoding="utf-8")
            result = subprocess.run([str(self.compiler), path.name, "--check"], cwd=self.dir,
                                    capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 3)
            self.assertIn("आरक्षितपदं प्राप्तम्", result.stderr.decode("utf-8"))

    def test_capability_declaration_rules(self):
        cases = {
            "    अधिकार गणना;\n    अधिकार गणना;": "अधिकारः द्विः घोषितः",
            "    यदि सत्य { अधिकार सञ्चय; }": "साक्षात् घोषणीयः",
        }
        for body, message in cases.items():
            path = self.dir / "cap.सूत्र"
            path.write_text(program(body), encoding="utf-8")
            result = subprocess.run([str(self.compiler), path.name, "--check"], cwd=self.dir,
                                    capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 3, body)
            self.assertIn(message, result.stderr.decode("utf-8"))
        # A declaration covers the whole function, as in the specification.
        self.assert_runs(program("    मुद्रय(पाठ्यीकरण(सञ्चय.अस्ति(\"नास्ति\")));\n    अधिकार सञ्चय;"), "असत्य\n", name="cap_late")

    def assert_rejected_like_the_vm(self, files: dict[str, str], message: str):
        """Both compilers reject files (entry is m.सूत्र) and name the same problem."""
        folder = Path(tempfile.mkdtemp(dir=self.dir))
        for stem, text in files.items():
            (folder / f"{stem}.सूत्र").write_text(text, encoding="utf-8")
        for command in ([str(self.compiler), "m.सूत्र", "--check"], [str(self.vm), "--check", "m.सूत्र"]):
            result = subprocess.run(command, cwd=folder, capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 3, (command, result.stdout))
            self.assertIn(message, result.stderr.decode("utf-8"), command)

    def test_module_rules_match_the_vm(self):
        main = "कार्य मुख्य() -> एकक { }\n"
        root = "प्रकरण मूल\nउपयोग क\n" + main

        def module(name, header=""):
            return f"प्रकरण {name}\n{header}कार्य {name}_फ() -> एकक {{ }}\n"

        cases = {
            "cycle": ({"m": root, "क": module("क", "उपयोग ख\n"), "ख": module("ख", "उपयोग क\n")},
                      "चक्राकारः उपयोगः क"),
            "duplicate_use": ({"m": "प्रकरण मूल\nउपयोग क\nउपयोग क\n" + main, "क": module("क")},
                              "पुनरुपयोगः क"),
            "duplicate_module": ({"m": root + "प्रकरण क\nप्रकरण क\n", "क": module("क")}, "पुनः प्रकरणम् क"),
            "unreachable": ({"m": root, "क": module("क") + module("ख")}, "अनपेक्षितं प्रकरणम्"),
            "header": ({"m": root, "क": module("ख")}, "प्रकरणनामदोषः क"),
            "missing": ({"m": root}, "प्रकरणम् अनुपलब्धम् क"),
            "main_in_module": ({"m": "प्रकरण मूल\nउपयोग क\n", "क": module("क") + main},
                               "मुख्यकार्यं मूलप्रकरणे एव"),
            "late_use": ({"m": root + "उपयोग ख\n", "क": module("क"), "ख": module("ख")}, "अपेक्षितम्"),
            "trailing_comma": ({"m": program("    स्थापय अ = [१, २, ];")}, ""),
            "named_struct": ({"m": program("    स्थापय अ = स(क: १);", "संघटन स { क: पूर्णाङ्क }\n")}, ""),
        }
        for name, (files, message) in cases.items():
            with self.subTest(name=name):
                self.assert_rejected_like_the_vm(files, message)

    def test_module_sections_and_user_names(self):
        """A file may hold several modules; user names never reach the runtime."""
        folder = self.dir / "sections"
        folder.mkdir()
        (folder / "आधार.सूत्र").write_text(
            "प्रकरण आधार\nउपयोग सहायः\nकार्य आधारनाम() -> अक्षरमाला { प्रत्यानय सहायः.नाम(); }\n"
            "प्रकरण सहायः\nकार्य सहायः_नाम() -> अक्षरमाला { प्रत्यानय \"सहायः\"; }\n", encoding="utf-8")
        (folder / "m.सूत्र").write_text(
            "प्रकरण मूलम्\nउपयोग आधार\n"
            "कार्य दैर्घ्य(क: सूची<पूर्णाङ्क>) -> पूर्णाङ्क { प्रत्यानय ९९; }\n"
            "कार्य अक्षरमाला_विपर्यय(क: अक्षरमाला) -> अक्षरमाला { प्रत्यानय \"मम \" + क; }\n"
            "कार्य मुख्य() -> एकक {\n"
            "    मुद्रय(आधारनाम() + पाठ्यीकरण(दैर्घ्य([१])) + \"abc\".विपर्यय() + पाठ्यीकरण(१.५));\n"
            "    स्थापय आधार = [१];\n    आधार.योजय(२);\n    मुद्रय(पाठ्यीकरण(आधार));\n}\n", encoding="utf-8")
        self.assert_matches_vm(folder / "m.सूत्र")

    def test_named_arguments(self):
        source = program(
            "    मुद्रय(पाठ्यीकरण(घट(ग: कथय(१), क: कथय(२), ख: कथय(३))));\n"
            "    मुद्रय(पाठ्यीकरण(घट(कथय(४), ग: कथय(५), ख: कथय(६))));",
            "कार्य कथय(क: पूर्णाङ्क) -> पूर्णाङ्क { मुद्रय(पाठ्यीकरण(क)); प्रत्यानय क; }\n"
            "कार्य घट(क: पूर्णाङ्क, ख: पूर्णाङ्क, ग: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय क * १०० + ख * १० + ग; }\n")
        self.assert_runs(source, "1\n2\n3\n231\n4\n5\n6\n465\n", name="named")
        for call in ("घट(क: १, २, ३)", "घट(१, २, क: ३)", "घट(१, २, घ: ३)", "घट(क: १, क: २, ख: ३)"):
            with self.subTest(call=call):
                path = self.dir / "bad_named.सूत्र"
                path.write_text(program(f"    मुद्रय(पाठ्यीकरण({call}));",
                                        "कार्य घट(क: पूर्णाङ्क, ख: पूर्णाङ्क, ग: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय ०; }\n"),
                                encoding="utf-8")
                result = subprocess.run([str(self.compiler), path.name, "--check"], cwd=self.dir,
                                        capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 3, result.stdout)

    def test_compound_assignment(self):
        source = program(
            "    स्थापय परिवर्तनीय अ = १००;\n    अ *= ३;\n    अ /= -७;\n    अ %= ५;\n"
            "    स्थापय परिवर्तनीय द = १०.०;\n    द *= २.५;\n    द /= ४.०;\n"
            "    स्थापय सू = [१०, २०];\n    सू[१] *= ७;\n    सू[०] %= ३;\n"
            "    मुद्रय(पाठ्यीकरण(अ) + \" \" + पाठ्यीकरण(द) + \" \" + पाठ्यीकरण(सू));")
        self.assert_runs(source, "-2 6.25 [1, 140]\n", name="compound")

    # ---------- runtime ----------

    def test_power_operator(self):
        source = program(
            "    मुद्रय(पाठ्यीकरण(२ ** ३ ** २) + \" \" + पाठ्यीकरण(-३ ** २) + \" \" + पाठ्यीकरण(२ * ३ ** २ * २));\n"
            "    मुद्रय(पाठ्यीकरण((-२) ** ६३) + \" \" + पाठ्यीकरण(० ** ०) + \" \" + पाठ्यीकरण((-१) ** ९२२३३७२०३६८५४७७५८०७));\n"
            "    मुद्रय(पाठ्यीकरण(२.० ** ०.५) + \" \" + पाठ्यीकरण(१.१ ** -७.३) + \" \" + पाठ्यीकरण((-२.५) ** ३.०));\n"
            "    स्थापय ऋणशून्यम् = -०.०;\n"
            "    मुद्रय(पाठ्यीकरण(ऋणशून्यम् ** ३.०) + \" \" + पाठ्यीकरण(१०.० ** -४००.०));")
        # Values as computed by Python's math.pow (within 1 ulp; these are exact matches).
        self.assert_runs(source, "512 -9 36\n-9223372036854775808 1 -1\n"
                                 f"{2.0 ** 0.5!r} {1.1 ** -7.3!r} -15.625\n-0.0 0.0\n", name="power")
        faults = {
            "२ ** -१": "PE4004: integer exponent must be non-negative",
            "३ ** ४०": "PE4004: integer overflow in exponentiation",
            "(-८.०) ** (१.० / ३.०)": "PE4004: float exponentiation: math domain error",
            "०.० ** -१.०": "PE4004: float exponentiation: math domain error",
            "१०.० ** ४००.०": "PE4004: float exponentiation: math range error",
        }
        for index, (expression, message) in enumerate(faults.items()):
            with self.subTest(expression=expression):
                result = self.run_binary(self.build(program(f"    मुद्रय(पाठ्यीकरण({expression}));"), f"pow{index}"))
                self.assertEqual((result.returncode, result.stderr.decode()), (3, message + "\n"))

    def test_field_and_digit_separators_match_the_reference(self):
        source = (
            "प्रकरण परीक्षा\n"
            "संघटन बिन्दु { क: पूर्णाङ्क; ख: दशमलव, घ: अक्षरमाला }\n"
            "कार्य मुख्य() -> एकक {\n"
            "    मुद्रय(पाठ्यीकरण(बिन्दु(१_०००_०००, ०.२_५, \"\\'\")) + पाठ्यीकरण(१_२ + १));\n"
            "}\n")
        self.assert_matches_reference(source, "separators")
        for index, literal in enumerate(("१__०", "१_", "१._५")):
            with self.subTest(literal=literal):
                path = self.dir / f"sep{index}.सूत्र"
                path.write_text(program(f"    मुद्रय(पाठ्यीकरण({literal}));"), encoding="utf-8")
                result = subprocess.run([str(self.compiler), path.name, "--check"], cwd=self.dir,
                                        capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 3, result.stderr)

    def test_uncaught_math_faults_use_the_reference_codes(self):
        cases = {
            "गणित.घाताङ्क(१०००.०)": "PE4000: math.exp: math range error",
            "गणित.ज्या(अनन्तम्)": "PE4000: math.sin: math domain error",
        }
        for index, (expression, message) in enumerate(cases.items()):
            with self.subTest(expression=expression):
                body = ("    स्थापय बृहत् = १००००००००००००००००००००.० ** १५.०;\n    स्थापय अनन्तम् = बृहत् * बृहत्;\n"
                        f"    मुद्रय(पाठ्यीकरण({expression}));")
                source = program(body).replace("प्रकरण परीक्षा\n", "प्रकरण परीक्षा\nउपयोग गणित\n")
                result = self.run_binary(self.build(source, f"mathfault{index}"))
                self.assertEqual((result.returncode, result.stderr.decode()), (3, message + "\n"))

    def assert_matches_reference(self, source, name):
        compiled = compile_source(source)
        self.assertTrue(compiled.ok, compiled.diagnostics.render_all(source))
        output = io.StringIO()
        VM(compiled.image, HostPolicy(), stdout=output).run()
        self.assert_runs(source, output.getvalue(), name=name)

    def test_runtime_faults_are_catchable_like_the_reference(self):
        body = []
        for statement in (
            "स्थापय म = ९२२३३७२०३६८५४७७५८०७; मुद्रय(पाठ्यीकरण(म + १));",
            "स्थापय म = -९२२३३७२०३६८५४७७५८०७; मुद्रय(पाठ्यीकरण(म - २));",
            "स्थापय म = ९२२३३७२०३६८५४७७५८०७; मुद्रय(पाठ्यीकरण(म * २));",
            "स्थापय म = -९२२३३७२०३६८५४७७५८०७ - १; मुद्रय(पाठ्यीकरण(-म));",
            "स्थापय म = -९२२३३७२०३६८५४७७५८०७ - १; मुद्रय(पाठ्यीकरण(म / -१));",
            "स्थापय श = ०; मुद्रय(पाठ्यीकरण(७ / श));",
            "स्थापय श = ०; मुद्रय(पाठ्यीकरण(७ % श));",
            "स्थापय श = ०.०; मुद्रय(पाठ्यीकरण(७.० / श));",
            "स्थापय सू = [१, २]; मुद्रय(पाठ्यीकरण(सू[-१]));",
            "स्थापय सू = [१, २]; सू[२] = ३;",
            "मुद्रय(पाठ्यीकरण(३ ** ४०));",
            "मुद्रय(पाठ्यीकरण(गणित.वर्गमूल(-४.०)));",
            "मुद्रय(पाठ्यीकरण(गणित.लघुगणक(०.०)));",
            "निश्चिनु असत्य, \"न सिद्धम्\";",
            "निश्चिनु असत्य;",
            "क्षिप \"अहम्\";",
        ):
            body.append("    यत्न { %s } गृह्ण (त्रुटिः) { मुद्रय(त्रुटिः); }" % statement)
        source = "प्रकरण परीक्षा\nउपयोग गणित\nकार्य मुख्य() -> एकक {\n%s\n}\n" % "\n".join(body)
        self.assert_matches_reference(source, "faults")

    def test_finally_matches_the_reference(self):
        source = program(
            """
    यत्न { मुद्रय("देह"); } अन्ते { मुद्रय("अन्ते"); }
    यत्न { क्षिप "दोषः"; } गृह्ण (अ) { मुद्रय("ग्रह " + अ); } अन्ते { मुद्रय("पश्चात्"); }
    यत्न { यत्न { क्षिप "पुनः"; } अन्ते { मुद्रय("आन्तरम्"); } } गृह्ण (अ) { मुद्रय("बाह्यम् " + अ); }
    यत्न { यत्न { क्षिप "क"; } गृह्ण (अ) { क्षिप अ + "ख"; } अन्ते { मुद्रय("अन्ते२"); } } गृह्ण (ब) { मुद्रय(ब); }
    यत्न { यत्न { क्षिप "प्रथमः"; } अन्ते { क्षिप "द्वितीयः"; } } गृह्ण (अ) { मुद्रय(अ); }
    प्रति क मध्ये ०..५ {
        यत्न { यदि क == १ { अनुवर्तय; } यदि क == ३ { विच्छिन्दु; } मुद्रय("देह " + पाठ्यीकरण(क)); }
        अन्ते { मुद्रय("अन्ते " + पाठ्यीकरण(क)); }
    }
    स्थापय परिवर्तनीय ग = ०;
    यावत् ग < ४ {
        ग += १;
        यत्न {
            यत्न { क्षिप "घ"; } गृह्ण (अ) { यदि ग == २ { अनुवर्तय; } यदि ग == ३ { विच्छिन्दु; } }
            अन्ते { मुद्रय("अन्तः " + पाठ्यीकरण(ग)); }
        } अन्ते { मुद्रय("बहिः " + पाठ्यीकरण(ग)); }
    }
    मुद्रय(मूल्यम्());
    मुद्रय(पाठ्यीकरण(गणना()));
    मुद्रय(स्थानान्तरम्());""",
            """कार्य मूल्यम्() -> अक्षरमाला {
    यत्न { यत्न { प्रत्यानय "प्रथमम्"; } अन्ते { मुद्रय("आ"); प्रत्यानय "द्वितीयम्"; } }
    अन्ते { मुद्रय("ब"); }
}
कार्य गणना() -> पूर्णाङ्क {
    स्थापय परिवर्तनीय य = १;
    यत्न { प्रत्यानय य; } अन्ते { य = २; मुद्रय("य " + पाठ्यीकरण(य)); }
}
कार्य स्थानान्तरम्() -> अक्षरमाला {
    प्रति क मध्ये ०..३ {
        यत्न { प्रति ख मध्ये ०..३ { यत्न { यदि ख == १ { प्रत्यानय "फलम्"; } } अन्ते { मुद्रय("ख"); } } }
        अन्ते { मुद्रय("क"); }
    }
    प्रत्यानय "नास्ति";
}
""")
        self.assert_matches_reference(source, "finally")

    def test_ranges_conversions_and_code_points_match_the_reference(self):
        body = """    स्थापय र = ०..३;
    स्थापय श = परिसर(५, ५);
    मुद्रय(पाठ्यीकरण(र) + " " + पाठ्यीकरण(दैर्घ्य(र)) + " " + पाठ्यीकरण(दैर्घ्य(श)) + " " + प्रकारनाम(श));
    मुद्रय(पाठ्यीकरण([र, श, परिसर(-३, १०)]) + पाठ्यीकरण(धारक(१..२)));
    मुद्रय(पाठ्यीकरण([र, श].अन्तर्भूत(परिसर(५, ५))) + पाठ्यीकरण([र, श].सूचकाङ्क(१..२)));
    प्रति क मध्ये र { मुद्रय(पाठ्यीकरण(क)); }
    प्रति क मध्ये १ + १..५ - १ { मुद्रय(पाठ्यीकरण(क)); }
    मुद्रय(पाठ्यीकरण(पूर्णीकरण(-३.९)) + " " + पाठ्यीकरण(पूर्णीकरण(५)) + " " + पाठ्यीकरण(दशमलवीकरण(२))
        + " " + पाठ्यीकरण(निरपेक्ष(-२.५)) + " " + पाठ्यीकरण(निरपेक्ष(-०.०)) + " " + पाठ्यीकरण(निरपेक्ष(-७)));
    मुद्रय(पाठ्य.सङ्ख्याक्षर(६५) + पाठ्य.सङ्ख्याक्षर(२३२५) + पाठ्य.सङ्ख्याक्षर(१२८५१२) + पाठ्य.सङ्ख्याक्षर(२३३));
    प्रति क मध्ये [५५२९६, -१, १११४११२] {
        यत्न { मुद्रय(पाठ्य.सङ्ख्याक्षर(क)); } गृह्ण (त्रु) { मुद्रय(त्रु); }
    }
    यत्न { मुद्रय(पाठ्यीकरण(निरपेक्ष(-९२२३३७२०३६८५४७७५८०७ - १))); } गृह्ण (त्रु) { मुद्रय(त्रु); }"""
        source = "प्रकरण परीक्षा\nउपयोग पाठ्य\nसंघटन धारक { प: सीमा }\nकार्य मुख्य() -> एकक {\n" + body + "\n}\n"
        self.assert_matches_reference(source, "ranges")

    def test_string_methods_match_the_reference(self):
        words = ["", "abc XyZ", "straße ﬁx ǅ İ ᾳ 𐐨", "ΣΟΦΟΣ. ΟΔΟΣ'Σ Σ ΑΣ\u0301 Σ1", "संस्कृतम् ²", "\u1f88\u0390"]
        literals = ", ".join(f'"{w}"' for w in words)
        source = program(
            f"    प्रति श मध्ये [{literals}] {{\n"
            "        मुद्रय(श.बृहदक्षर() + \"|\" + श.लघ्वक्षर() + \"|\" + पाठ्यीकरण(दैर्घ्य(श.बृहदक्षर())));\n"
            "        मुद्रय(पाठ्यीकरण(श.आरम्भयुक्त(\"ab\")) + पाठ्यीकरण(श.अन्तयुक्त(\"Σ1\"))"
            " + पाठ्यीकरण(श.आरम्भयुक्त(\"\")) + पाठ्यीकरण(श.अन्तयुक्त(श)));\n"
            "    }")
        self.assert_matches_reference(source, "strings")

    def test_math_on_special_values_matches_the_reference(self):
        """Fault messages must be identical; results may differ by one ulp."""
        one = ["वर्गमूल", "घाताङ्क", "लघुगणक", "द्विलघुगणक", "ज्या", "कोटिज्या", "स्पर्शज्या",
               "अधोमूल्य", "ऊर्ध्वमूल्य", "पूर्णीत"]
        two = ["घात", "द्विस्पर्शज्या", "न्यूनतम", "अधिकतम"]

        def attempt(expression):
            return f"    यत्न {{ मुद्रय(पाठ्यीकरण({expression})); }} गृह्ण (त्रु) {{ मुद्रय(त्रु); }}\n"

        calls = "".join(attempt(f"गणित.{name}(क)") for name in one)
        calls += "".join(attempt(e) for e in ("पूर्णीकरण(क)", "निरपेक्ष(क)", "गणित.सीमित(क, -१.५, १.५)"))
        pairs = "".join(attempt(f"गणित.{name}(क, ख)") for name in two) + attempt("क ** ख")
        source = ("प्रकरण परीक्षा\nउपयोग गणित\nकार्य मुख्य() -> एकक {\n"
                  "    स्थापय बृहत् = १००००००००००००००००००००.० ** १५.०;\n"
                  "    स्थापय अ = बृहत् * बृहत्;\n"
                  "    स्थापय सू = [०.०, -०.०, १.०, -१.०, ०.५, -२.०, ३.०, अ, -अ, अ - अ, बृहत्, १०००.०, -१०००.०, ७१०.०, ४५०३५९९६२७३७०४९५.५];\n"
                  "    प्रति क मध्ये सू {\n" + calls + "    प्रति ख मध्ये सू {\n" + pairs + "    }\n    }\n}\n")
        compiled = compile_source(source)
        self.assertTrue(compiled.ok, compiled.diagnostics.render_all(source))
        output = io.StringIO()
        VM(compiled.image, HostPolicy(max_steps=10_000_000), stdout=output).run()
        result = self.run_binary(self.build(source, "special"))
        self.assertEqual(result.returncode, 0, result.stderr)
        got, want = result.stdout.decode("utf-8").split("\n"), output.getvalue().split("\n")
        self.assertEqual(len(got), len(want))
        for line, (g, w) in enumerate(zip(got, want)):
            if g != w:
                self.assertTrue(self.within_one_ulp(g, w), f"line {line}: {g!r} != {w!r}")

    @staticmethod
    def within_one_ulp(got: str, want: str) -> bool:
        try:
            a, b = (struct.unpack("q", struct.pack("d", float(v)))[0] for v in (got, want))
        except ValueError:
            return False
        return (a < 0) == (b < 0) and abs(a - b) <= 1

    def test_panic_exits_without_running_finally(self):
        self.assert_runs(
            program("    मुद्रय(पाठ्यीकरण(भीति(१)));\n    यत्न { भीति(०); } गृह्ण (त्रु) { मुद्रय(त्रु); } अन्ते { मुद्रय(\"अन्ते\"); }",
                    "कार्य भीति(क: पूर्णाङ्क) -> पूर्णाङ्क {\n    यदि क > ० { प्रत्यानय क; } अन्यथा { विह्वल(\"ऋणम्\"); }\n}\n"),
            "1\n", code=3, stderr="PE4011: ऋणम्\n", name="panic")

    def test_uncaught_faults_inside_finally_keep_their_code(self):
        result = self.run_binary(self.build(program(
            "    यत्न { स्थापय श = ०; मुद्रय(पाठ्यीकरण(१ / श)); } अन्ते { मुद्रय(\"अन्ते\"); }"), "uncaught"))
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (3, "अन्ते\n".encode(), b"PE4005: division by zero\n"))

    def test_bare_blocks_capability_lists_and_core_syntax_fixture(self):
        self.assert_runs(program(
            "    अधिकार गणना, सञ्चय;\n"
            "    { स्थापय अन्तः = \"खण्डः\"; मुद्रय(अन्तः); }\n"
            "    { स्थापय अन्तः = \"पुनः\"; मुद्रय(अन्तः); }\n"
            "    सञ्चय.पाठ्यलेखन(\"c.txt\", \"ठीक\");\n"
            "    मुद्रय(सञ्चय.पाठ्यपठन(\"c.txt\"));"), "खण्डः\nपुनः\nठीक\n", name="blocks")
        fixture = self.dir / "core_syntax.सूत्र"
        shutil.copy(REPO_ROOT / "selfhost" / "fixtures" / "core_syntax.सूत्र", fixture)
        result = self.run_binary(self.compile(fixture, "core_syntax"))
        self.assertEqual((result.returncode, result.stdout.decode()),
                         (0, "block\nnegative zero positive\n1 two सत्य\ndone\n"))

    def test_website_generator_matches_python(self):
        # website/site.सूत्र uses सञ्चय.निधिरचना, which the C VM lacks, so the
        # Python implementation is the reference here.
        roots = {}
        for side in ("native", "python"):
            root = self.dir / f"site-{side}"
            for folder in ("assets", "examples", "website"):
                shutil.copytree(REPO_ROOT / folder, root / folder, ignore=shutil.ignore_patterns("dist"))
            roots[side] = root
        exe = self.compile(REPO_ROOT / "website" / "site.सूत्र", "site")
        native = self.run_binary(exe, cwd=roots["native"])
        # bin/peacock is the native driver now; the Python implementation
        # is invoked directly as the reference oracle.
        env = dict(os.environ, PYTHONPATH=str(REPO_ROOT))
        reference = subprocess.run([sys.executable, "-m", "peacock.cli", "run", "website/site.सूत्र",
                                    "--grant", "सञ्चय", "--max-steps", "500000000"],
                                   cwd=roots["python"], capture_output=True, timeout=300, env=env)
        self.assertEqual(native.returncode, 0, native.stderr)
        self.assertEqual(reference.returncode, 0, reference.stderr)
        self.assertEqual(native.stdout, reference.stdout)
        trees = {side: {p.relative_to(root): p.read_bytes() for p in (root / "website" / "dist").rglob("*") if p.is_file()}
                 for side, root in roots.items()}
        self.assertGreater(len(trees["python"]), 10)
        self.assertEqual(trees["native"], trees["python"])

    def test_garbage_collection_reclaims_and_preserves(self):
        source = """प्रकरण परीक्षा
संघटन पृष्ठम् { क्र: पूर्णाङ्क  नाम: अक्षरमाला  अंशाः: सूची<पूर्णाङ्क> }
कार्य मुख्य() -> एकक {
    स्थापय स्थायी: सूची<पृष्ठम्> = [];
    स्थापय परिवर्तनीय सञ्चितम् = ०;
    प्रति आ मध्ये ०..२००००० {
        स्थापय अंशाः: सूची<पूर्णाङ्क> = [];
        प्रति क मध्ये ०..२०० { अंशाः.योजय(आ + क); }
        स्थापय प = पृष्ठम्(आ, "पृ" + पाठ्यीकरण(आ), अंशाः);
        यदि आ % १००० == ० { स्थायी.योजय(प); }
        सञ्चितम् += प.अंशाः[१९९] % ७;
    }
    स्थापय परिवर्तनीय दोषाः = ०;
    प्रति प मध्ये स्थायी {
        यदि प.अंशाः[५] != प.क्र + ५ वा प.नाम != "पृ" + पाठ्यीकरण(प.क्र) वा दैर्घ्य(प.अंशाः) != २०० { दोषाः += १; }
    }
    मुद्रय(पाठ्यीकरण(सञ्चितम्) + " " + पाठ्यीकरण(दैर्घ्य(स्थायी)) + " " + पाठ्यीकरण(दोषाः));
}
"""
        exe = self.build(source, "gc")
        # About 350 MB is allocated in total; a 256 MiB address space limit
        # for data would be exceeded without reclamation.
        result = subprocess.run(["bash", "-c", "ulimit -d 262144 2>/dev/null; exec /usr/bin/env -i \"$0\"", str(exe)],
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.decode(), "600003 200 0\n")

    def test_unbounded_allocation_traps(self):
        exe = self.build(program(
            "    स्थापय अ: सूची<अक्षरमाला> = [];\n"
            "    यावत् सत्य { अ.योजय(\"क\" + पाठ्यीकरण(दैर्घ्य(अ))); }"), "exhaust")
        result = subprocess.run(["bash", "-c", "ulimit -d 262144 2>/dev/null; exec /usr/bin/env -i \"$0\"", str(exe)],
                                capture_output=True, timeout=60)
        self.assertEqual((result.returncode, result.stderr), (3, b"PE4003: native allocation failed\n"))

    def test_traps_exit_with_status_three(self):
        cases = {
            "bounds": ("    स्थापय अ = [१, २];\n    मुद्रय(पाठ्यीकरण(अ[२]));", "PE4002: index 2 out of bounds for सूची of length 2"),
            "overflow": ("    स्थापय अ = ९२२३३७२०३६८५४७७५८०७;\n    मुद्रय(पाठ्यीकरण(अ + १));", "PE4004: integer overflow in addition"),
            "divide": ("    स्थापय अ = ०;\n    मुद्रय(पाठ्यीकरण(७ % अ));", "PE4005: remainder by zero"),
            "float_divide": ("    स्थापय अ = ०.०;\n    मुद्रय(पाठ्यीकरण(१.० / अ));", "PE4005: float division by zero"),
            "throw": ("    क्षिप \"मम दोषः\";", "PE4020: मम दोषः"),
            "assert": ("    निश्चिनु १ == २;", "PE4010: assertion failed"),
            "assert_message": ("    निश्चिनु १ == २, \"न मिलति\";", "PE4010: न मिलति"),
            "pop_empty": ("    स्थापय अ: सूची<पूर्णाङ्क> = [];\n    स्थापय ब = अ.निष्कासय();", "PE4002"),
        }
        for name, (body, message) in cases.items():
            with self.subTest(name=name):
                result = self.run_binary(self.build(program(body), name))
                self.assertEqual(result.returncode, 3)
                self.assertTrue(result.stderr.decode().startswith(message), result.stderr)

    def test_deep_recursion_traps_instead_of_crashing(self):
        source = program("    मुद्रय(पाठ्यीकरण(गहन(१०००००)));\n"
                         "    यत्न { मुद्रय(पाठ्यीकरण(गहन(१००००००००))); } गृह्ण (अ) { मुद्रय(\"गृहीतम्\"); }",
                         "कार्य गहन(क: पूर्णाङ्क) -> पूर्णाङ्क { यदि क == ० { प्रत्यानय ०; } प्रत्यानय गहन(क - १) + १; }\n")
        self.assert_runs(source, "100000\n", 3, "PE4003: native call depth exceeded\n")

    def test_files_arguments_and_exit_status(self):
        source = """प्रकरण परीक्षा
कार्य मुख्य() -> एकक {
    अधिकार सञ्चय;
    स्थापय तर्काः = प्रक्रिया.तर्कावली();
    स्थापय पाठः = सञ्चय.पाठ्यपठन(तर्काः[०]);
    सञ्चय.पाठ्यलेखन(तर्काः[१], पाठः + पाठः);
    मुद्रय(पाठ्यीकरण(सञ्चय.अस्ति(तर्काः[१])) + पाठ्यीकरण(सञ्चय.अस्ति("नास्ति")));
    मुद्रय(सञ्चय.पाठ्यपठन("-"));
    प्रक्रिया.निर्गमनम्(७);
}
"""
        exe = self.build(source, "files")
        (self.dir / "in.txt").write_text("नमः\n", encoding="utf-8")
        result = self.run_binary(exe, "प्रवेशः".encode(), args=("in.txt", "out.txt"))
        self.assertEqual(result.returncode, 7, result.stderr)
        self.assertEqual(result.stdout.decode(), "सत्यअसत्य\nप्रवेशः\n")
        self.assertEqual((self.dir / "out.txt").read_text(encoding="utf-8"), "नमः\nनमः\n")

    def test_modules_resolve_next_to_the_entry_file(self):
        project = self.dir / "project"
        (project / "peacock_modules").mkdir(parents=True, exist_ok=True)
        (project / "गणना.सूत्र").write_text("प्रकरण गणना\nउपयोग सहायः\nकार्य गणना_द्वि(क: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय सहायः_योगः(क, क); }\n", encoding="utf-8")
        (project / "peacock_modules" / "सहायः.सूत्र").write_text("प्रकरण सहायः\nकार्य सहायः_योगः(क: पूर्णाङ्क, ख: पूर्णाङ्क) -> पूर्णाङ्क { प्रत्यानय क + ख; }\n", encoding="utf-8")
        (project / "main.सूत्र").write_text("प्रकरण मूलम्\nउपयोग गणना\nकार्य मुख्य() -> एकक { मुद्रय(पाठ्यीकरण(गणना.द्वि(२१))); }\n", encoding="utf-8")
        result = self.run_binary(self.compile(project / "main.सूत्र", "modules"))
        self.assertEqual((result.returncode, result.stdout), (0, "42\n".encode()), result.stderr)

    def test_diagnostics_report_file_line_and_column(self):
        path = self.dir / "bad.सूत्र"
        path.write_text(program("    स्थापय अ: पूर्णाङ्क = \"क\";"), encoding="utf-8")
        result = subprocess.run([str(self.compiler), path.name, "--check"], cwd=self.dir,
                                capture_output=True, timeout=60)
        self.assertEqual(result.returncode, 3)
        self.assertRegex(result.stderr.decode(), r"^PE4020: bad\.सूत्र:3:\d+: अर्थदोषः: ")
        self.assertFalse((self.dir / "bad").exists())

    def test_low_level_operations_are_reserved_for_the_runtime(self):
        path = self.dir / "low.सूत्र"
        for body in ("    स्थापय अ = स्मृति.पठ(०);", "    आधार_प्रस्थानम्(०);"):
            with self.subTest(body=body):
                path.write_text(program(body), encoding="utf-8")
                result = subprocess.run([str(self.compiler), path.name, "--check"], cwd=self.dir,
                                        capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 3, result.stdout)

    def test_vyakarana_extended_natives_match_the_reference(self):
        """The grammar natives that used to be missing in सङ्कलक behave like the Python reference."""
        source = """प्रकरण परीक्षा
उपयोग व्याकरण
कार्य दर्श(नाम: अक्षरमाला, मूल्यम्: अक्षरमाला) -> एकक {
    मुद्रय(नाम + ": " + मूल्यम्);
}
कार्य मुख्य() -> एकक {
    दर्श("अन्वेषय", पाठ्यीकरण(व्याकरण.अन्वेषय("वृद्धिः", २)));
    दर्श("अन्वेषय२", पाठ्यीकरण(व्याकरण.अन्वेषय("संज्ञा", ३)));
    दर्श("अधिकार", पाठ्यीकरण(व्याकरण.अधिकारविवरण("8.4.67")));
    दर्श("अधिकार२", पाठ्यीकरण(व्याकरण.अधिकारविवरण("1.1.3")));
    दर्श("साहित्य", पाठ्यीकरण(दैर्घ्य(व्याकरण.साहित्य())));
    दर्श("धातु", पाठ्यीकरण(व्याकरण.धातुरूपावली("भू", "लोट्")));
    दर्श("धातु२", पाठ्यीकरण(व्याकरण.धातुरूपावली("अस्", "लङ्")));
    दर्श("समास", व्याकरण.समासप्रकार("त्रिभुवनम्") + "|" + व्याकरण.समासप्रकार("राजपुरुषः"));
    दर्श("कारक", व्याकरण.कारकविवरण("कर्ता") + "|" + पाठ्यीकरण(दैर्घ्य(व्याकरण.कारकसूची())));
    दर्श("प्रकृति", व्याकरण.प्रकृतिविभाग("रामौ") + "|" + व्याकरण.प्रकृतिविभाग("पठति"));
    दर्श("प्रकृति२", व्याकरण.प्रकृतिविभाग("गच्छति") + "|" + व्याकरण.प्रकृतिविभाग("अज्ञातम्"));
    दर्श("विच्छेद", पाठ्यीकरण(व्याकरण.संधिविच्छेद("रामालयः")) + पाठ्यीकरण(व्याकरण.संधिविच्छेद("कयच्")));
    दर्श("सन्धि", व्याकरण.संधिसत्यापन("राम", "इन्द्रः", "रामेन्द्रः"));
    दर्श("सन्धि२", व्याकरण.संधिसत्यापन("रामः", "अ", "रामोऽ"));
    दर्श("सन्धि३", व्याकरण.संधिसत्यापन("रामः", "ख", "रामख"));
    दर्श("सन्धि४", व्याकरण.संधिसत्यापन("क्", "इ", "कि"));
    दर्श("सन्धि५", व्याकरण.संधिसत्यापन("राम", "च", "रामच"));
    दर्श("सन्धि६", व्याकरण.संधिसत्यापन("क", "क", "ग"));
    दर्श("सन्धि७", व्याकरण.संधिसत्यापन("", "क", "क"));
    दर्श("वाक्य", व्याकरण.वाक्यसाधुत्व("रामः रामः अअ"));
    दर्श("वाक्य२", व्याकरण.वाक्यसाधुत्व("रामः ग्रामं गच्छति"));
    दर्श("वाक्य३", व्याकरण.वाक्यसाधुत्व("रामः गच्छति"));
    दर्श("वाक्य४", व्याकरण.वाक्यसाधुत्व("रामः रामः करोति"));
    दर्श("वाक्य५", व्याकरण.वाक्यसाधुत्व("अअ"));
    दर्श("वाक्य६", व्याकरण.वाक्यसाधुत्व(" "));
    यत्न { व्याकरण.अन्वेषय(""); } गृह्ण (त्रु) { दर्श("दोष१", त्रु); }
    यत्न { व्याकरण.अधिकारविवरण("9.9.9"); } गृह्ण (त्रु) { दर्श("दोष२", त्रु); }
    यत्न { व्याकरण.धातुरूपावली("भू", "लिट्"); } गृह्ण (त्रु) { दर्श("दोष३", त्रु); }
    यत्न { व्याकरण.धातुरूपावली("कृ"); } गृह्ण (त्रु) { दर्श("दोष४", त्रु); }
    यत्न { व्याकरण.प्रकृतिविभाग(""); } गृह्ण (त्रु) { दर्श("दोष५", त्रु); }
    यत्न { व्याकरण.कारकविवरण("ख"); } गृह्ण (त्रु) { दर्श("दोष६", त्रु); }
}
"""
        self.assert_matches_reference(source, "vyakarana_natives")
        named = program('    मुद्रय(पाठ्यीकरण(व्याकरण.अन्वेषय(अन्वेषण: "वृद्धिरादैच्", अवधि: १)));\n'
                        '    मुद्रय(पाठ्यीकरण(व्याकरण.धातुरूपावली("भू", "लोट्")));')
        named = named.replace("प्रकरण परीक्षा\n", "प्रकरण परीक्षा\nउपयोग व्याकरण\n")
        self.assert_matches_reference(named, "vyakarana_named")

    def test_extended_colour_natives_match_the_reference(self):
        source = """प्रकरण परीक्षा
उपयोग रङ्ग
कार्य मुख्य() -> एकक {
    स्थापय अ = रङ्ग.एसआरजीबी(०.८, ०.२, ०.४);
    स्थापय ब = रङ्ग.ओकलैब(०.६, ०.१, -०.०५);
    मुद्रय("srgb " + रङ्ग.शैलीपाठ्य(अ));
    मुद्रय("oklab " + रङ्ग.शैलीपाठ्य(ब));
    मुद्रय("mix " + रङ्ग.शैलीपाठ्य(रङ्ग.मिश्रय(अ, ब, ०.२५)));
    मुद्रय("lighten " + रङ्ग.शैलीपाठ्य(रङ्ग.दीप्तय(अ, ०.१)));
    मुद्रय("darken " + रङ्ग.शैलीपाठ्य(रङ्ग.मन्दय(अ, ०.१)));
    मुद्रय("rotate " + रङ्ग.शैलीपाठ्य(रङ्ग.वर्णभ्रमय(अ, ९०.०)));
    मुद्रय("complement " + रङ्ग.शैलीपाठ्य(रङ्ग.पूरकवर्ण(अ)));
    मुद्रय("lum " + पाठ्यीकरण(रङ्ग.द्युति(अ)));
    मुद्रय("contrast " + पाठ्यीकरण(रङ्ग.विरोधद्युति(अ, ब)));
    प्रति व मध्ये रङ्ग.वर्णावली(४, २) { मुद्रय("pal " + रङ्ग.शैलीपाठ्य(व)); }
    मुद्रय("adapt " + रङ्ग.शैलीपाठ्य(रङ्ग.सामञ्जस्य(अ, "D50")));
    मुद्रय("aces " + रङ्ग.शैलीपाठ्य(रङ्ग.प्रकाशमापन(अ, "aces")));
    मुद्रय("reinhard " + रङ्ग.शैलीपाठ्य(रङ्ग.प्रकाशमापन(अ, "reinhard")));
}
"""
        self.assert_matches_reference(source, "colour_natives")

    def test_extended_ui_natives_match_the_reference(self):
        source = """प्रकरण परीक्षा
उपयोग रङ्ग
उपयोग दृश्य
कार्य मुख्य() -> एकक {
    अधिकार दृश्य;
    स्थापय द = दृश्य.सृज("परीक्षा", ३२०, २४०, रङ्ग.षोडशात्("#ffffff"));
    स्थापय पटल = दृश्य.पटल(द, ०, ०.०, ०.०, ३००.०, २००.०, रङ्ग.षोडशात्("#ffffff"));
    स्थापय बटन = दृश्य.नोदक(द, पटल, "क्लिक", ०.०, ०.०, १००.०, ५०.०, रङ्ग.षोडशात्("#ffffff"), रङ्ग.षोडशात्("#000000"));
    स्थापय सम् = दृश्य.सम्पर्क(द, पटल, "गच्छ", "https://example.com", १००.०, ०.०, १००.०, ५०.०, रङ्ग.षोडशात्("#000000"), १८.०);
    दृश्य.जालक(द, पटल, २, १०.०, ५.०);
    मुद्रय("bounds " + पाठ्यीकरण(दृश्य.परिसीमा(द, बटन)));
    मुद्रय("bounds2 " + पाठ्यीकरण(दृश्य.परिसीमा(द, सम्)));
    दृश्य.बन्धन(द, बटन, "स्पर्श", "वृद्धि");
    स्थापय परिचय = दृश्य.घटनाप्रेषय(द, "स्पर्श", बटन);
    मुद्रय("event " + पाठ्यीकरण(परिचय) + " pending " + पाठ्यीकरण(दृश्य.घटनासंख्या(द)));
    स्थापय घटना = दृश्य.अग्रघटना(द, ०);
    मुद्रय("trace " + पाठ्यीकरण(घटना));
    स्थापय परिचय२ = दृश्य.घटनाप्रेषय(द, "स्पर्श", बटन, १.०, २.०, "", "");
    स्थापय द्वितीयघटना = दृश्य.अग्रघटना(द);
    मुद्रय("event2 " + पाठ्यीकरण(परिचय२) + " " + पाठ्यीकरण(द्वितीयघटना[८]));
    दृश्य.सक्रियतास्थापय(द, पटल, असत्य);
    दृश्य.घटनाप्रेषय(द, "स्पर्श", बटन);
    स्थापय घटना२ = दृश्य.अग्रघटना(द);
    मुद्रय("disabled " + पाठ्यीकरण(घटना२[८]));
    दृश्य.सक्रियतास्थापय(द, पटल, सत्य);
    दृश्य.अवधान(द, बटन);
    दृश्य.घटनाप्रेषय(द, "कुञ्जिका", -१, ०.०, ०.०, "Enter", "");
    स्थापय घटना३ = दृश्य.अग्रघटना(द);
    मुद्रय("focus " + पाठ्यीकरण(घटना३[२]));
    मुद्रय("html " + पाठ्यीकरण(दृश्य.एचटीएमएलपाठ्य(द).अन्तर्भूत("https://example.com")));
}
"""
        self.assert_matches_reference(source, "ui_natives")

    def test_extended_graphics_natives_match_the_python_canvas(self):
        source = """प्रकरण परीक्षा
उपयोग रङ्ग
उपयोग चित्र
कार्य मुख्य() -> एकक {
    अधिकार सञ्चय;
    स्थापय र = रङ्ग.एसआरजीबी(०.८, ०.२, ०.४);
    स्थापय फ = चित्र.चित्रपट्ट(४, ४);
    चित्र.शुद्धय(फ, रङ्ग.एसआरजीबी(०.०, ०.०, ०.०));
    चित्र.रेखा(फ, ०.०, ०.०, ३.०, ३.०, २.०, र);
    चित्र.प्रभा(फ, २.०, २.०, ३.०, र);
    मुद्रय(पाठ्यीकरण(फ.वर्णाः));
    स्थापय अ = चित्र.चित्रपट्ट(३, ३);
    चित्र.शुद्धय(अ, रङ्ग.एसआरजीबी(१.०, १.०, १.०));
    चित्र.रेखा(अ, ०.०, १.५, ३.०, १.५, १.०, र);
    चित्र.शुद्धय(अ, रङ्ग.एसआरजीबी(०.२, ०.४, ०.६));
    चित्र.प्रभा(अ, १.५, १.५, २.०, र);
    मुद्रय(पाठ्यीकरण(अ.वर्णाः));
}
"""
        import ast
        from peacock.frontend.canvas import Canvas
        from peacock.frontend.colour import Color

        def encode(pixel):
            def channel(value):
                value = max(0.0, min(1.0, value))
                if value <= 0.0031308:
                    return int(12.92 * value * 255.0 + 0.5)
                return int((1.055 * (value ** (1.0 / 2.4)) - 0.055) * 255.0 + 0.5)
            return channel(pixel[0]) * 65536 + channel(pixel[1]) * 256 + channel(pixel[2])

        def channels(value):
            return ((value >> 16) & 255, (value >> 8) & 255, value & 255)

        result = self.run_binary(self.build(source, "graphics_natives"))
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.decode("utf-8").splitlines()
        self.assertEqual(len(lines), 2)
        first, second = ([int(v) for v in ast.literal_eval(line)] for line in lines)
        red = Color.from_srgb(0.8, 0.2, 0.4)
        first_canvas = Canvas(4, 4)
        first_canvas.clear(Color.from_srgb(0.0, 0.0, 0.0))
        first_canvas.line(0.0, 0.0, 3.0, 3.0, 2.0, red)
        first_canvas.glow(2.0, 2.0, 3.0, red)
        second_canvas = Canvas(3, 3)
        second_canvas.clear(Color.from_srgb(1.0, 1.0, 1.0))
        second_canvas.line(0.0, 1.5, 3.0, 1.5, 1.0, red)
        second_canvas.clear(Color.from_srgb(0.2, 0.4, 0.6))
        second_canvas.glow(1.5, 1.5, 2.0, red)
        for canvas, produced in ((first_canvas, first), (second_canvas, second)):
            expected = [encode(canvas.pixel(x, y)) for y in range(canvas.height) for x in range(canvas.width)]
            self.assertEqual(len(produced), len(expected))
            for got, want in zip(produced, expected):
                # Canvas stores 8-bit sRGB in compiled programs, so a later pass sees rounded linear values.
                for got_channel, want_channel in zip(channels(got), channels(want)):
                    self.assertLessEqual(abs(got_channel - want_channel), 2, (got, want))

    def test_extended_compute_and_agent_natives(self):
        source = """प्रकरण परीक्षा
उपयोग गणनयन्त्र
उपयोग तन्त्रजाल
उपयोग अभिकर्तृ
कार्य मुख्य() -> एकक {
    अधिकार गणना;
    मुद्रय(पाठ्यीकरण(गणनयन्त्र.पश्चात्तन्त्राणि()));
    स्थापय म१ = [[२.०, १.०], [१.०, ३.०]];
    स्थापय म२ = [[५.०, ६.०], [७.०, ८.०]];
    स्थापय स्तम्भः = [[५.०], [६.०]];
    मुद्रय("mul " + पाठ्यीकरण(गणनयन्त्र.गुणय("क्रमक", म१, म२)));
    मुद्रय("relu " + पाठ्यीकरण(गणनयन्त्र.धनाङ्क("क्रमक", [[-१.०, २.०], [०.०, -३.०]])));
    स्थापय ल = आयामीकरण([[१.०, २.०], [०.५, -१.०]]);
    स्थापय लक्ष्य = आयामीकरण([[०.०, १.०], [१.०, ०.०]]);
    मुद्रय("ce " + पाठ्यीकरण(तन्त्रजाल.अन्तरएन्ट्रॉपी(ल, लक्ष्य).अवयव()));
    स्थापय उत्तर = तन्त्रजाल.समाधाय(आयामीकरण(म१), आयामीकरण(स्तम्भः));
    मुद्रय("solve " + पाठ्यीकरण(उत्तर.मानानि));
    स्थापय यन्त्र = अभिकर्तृ.सृज("मान", "लक्ष्य", १०);
    मुद्रय("facts0 " + पाठ्यीकरण(अभिकर्तृ.तथ्यावली(यन्त्र)));
    अभिकर्तृ.तथ्य(यन्त्र, "मान", "सिद्ध");
    मुद्रय("facts1 " + पाठ्यीकरण(अभिकर्तृ.तथ्यावली(यन्त्र)));
}
"""
        self.assert_runs(source,
                         '["क्रमक"]\n'
                         'mul [[10.0, 6.0], [7.0, 24.0]]\n'
                         'relu [[0.0, 2.0], [0.0, 0.0]]\n'
                         'ce 0.25733748275048773\n'
                         'solve [[1.8], [1.4]]\n'
                         'facts0 []\n'
                         'facts1 ["मान=सिद्ध"]\n',
                         name="compute_agent_natives")

    def test_agent_facts_match_the_reference(self):
        source = """प्रकरण परीक्षा
उपयोग अभिकर्तृ
कार्य मुख्य() -> एकक {
    स्थापय यन्त्र = अभिकर्तृ.सृज("मान", "लक्ष्य", १०);
    मुद्रय("facts0 " + पाठ्यीकरण(अभिकर्तृ.तथ्यावली(यन्त्र)));
    अभिकर्तृ.तथ्य(यन्त्र, "मान", "सिद्ध");
    मुद्रय("facts1 " + पाठ्यीकरण(अभिकर्तृ.तथ्यावली(यन्त्र)));
}
"""
        self.assert_matches_reference(source, "agent_facts")

    def test_vyakarana_rule_apply_matches_the_reference(self):
        source = """प्रकरण परीक्षा
उपयोग व्याकरण
कार्य दर्श(नाम: अक्षरमाला, मूल्यम्: अक्षरमाला) -> एकक { मुद्रय(नाम + ": " + मूल्यम्); }
कार्य मुख्य() -> एकक {
    दर्श("sandhi", व्याकरण.नियमप्रयोग("राम+इन्द्रः", "6.1.87,6.1.101"));
    दर्श("order", व्याकरण.नियमप्रयोग("राम+इन्द्रः", "6.1.101,6.1.87"));
    दर्श("paribhasha", व्याकरण.नियमप्रयोग("राम", "1.1.1,1.4.2,2.1.1"));
    दर्श("unknown", व्याकरण.नियमप्रयोग("राम", "8.4.68,1.1.3,99.9.9"));
    दर्श("duplicate", व्याकरण.नियमप्रयोग("राम", "6.1.87,6.1.87"));
    दर्श("none", व्याकरण.नियमप्रयोग("राम", ""));
}
"""
        self.assert_matches_reference(source, "vyakarana_rule_apply")

    def test_tensor_auto_load_without_import(self):
        source = """प्रकरण परीक्षा
कार्य मुख्य() -> एकक {
    स्थापय अ = आयामीकरण([[१.०, २.०], [३.०, ४.०]]);
    मुद्रय(पाठ्यीकरण(अ));
    स्थापय ब = आयामीकरण([[[[१.०, २.०], [३.०, ४.०]]]]);
    मुद्रय(पाठ्यीकरण(ब));
}
"""
        self.assert_runs(source,
                         "आयाम(दशमलव[2, 2], [[1.0, 2.0], [3.0, 4.0]])\n"
                         "आयाम(दशमलव[1, 1, 2, 2], [[[[1.0, 2.0], [3.0, 4.0]]]])\n",
                         name="tensor_auto_load")

    def test_nn_general_natives_and_model_interop(self):
        from peacock.intelligence.layers import build_model
        from peacock.intelligence.serialization import load_model_with_metadata, save_model
        from peacock.intelligence.tensor import Tensor, conv2d

        work = self.dir / "nn_interop"
        work.mkdir(exist_ok=True)
        py_model = build_model([3], [3], [
            {"type": "dense", "units": 4, "activation": "tanh"},
            {"type": "dense", "units": 3, "activation": "linear"},
        ], seed=42)
        py_path = work / "py_model.ज्ञान"
        native_path = work / "native_model.ज्ञान"
        tampered_path = work / "tampered.ज्ञान"
        save_model(py_model, str(py_path), {"saved_by": "python_test"})
        py_x = Tensor.from_nested([[0.5, -1.0, 2.0], [1.5, 0.25, -0.75]], dtype="Float32")
        py_pred = py_model.predict(py_x).tolist()

        inp = Tensor.from_nested([[[[1.0, 2.0], [3.0, 4.0]]]], dtype="Float32")
        kern = Tensor.from_nested([[[[1.0, 0.0], [0.0, -1.0]]]], dtype="Float32")
        expected_conv_pad = conv2d(inp, kern, stride=1, padding=1).tolist()

        source = f"""प्रकरण परीक्षा
उपयोग तन्त्रजाल
प्रतिमान द्वारम् {{
    निवेश क्ष: आयाम<दशमलव३२, [२]>
    निर्गम य: आयाम<दशमलव३२, [२]>
    क्रम {{
        सघन(एककानि: ८, सक्रियण: धनाङ्क)
        सघन(एककानि: २, सक्रियण: रैखिक)
    }}
}}
कार्य मुख्य() -> एकक {{
    अधिकार सञ्चय;
    स्थापय लक्ष = आयामीकरण([[०.०, ०.०], [०.०, १.०], [१.०, ०.०], [१.०, १.०]]);
    स्थापय लक्ष्य = आयामीकरण([[१.०, ०.०], [०.०, १.०], [०.०, १.०], [१.०, ०.०]]);
    स्थापय द = तन्त्रजाल.दत्तरचना(लक्ष, लक्ष्य);
    स्थापय ज = द्वारम्_प्रारम्भ(७);
    स्थापय ह = तन्त्रजाल.अभ्यासय(ज, द, "अन्तरएन्ट्रॉपी", "आदम", ३००, ०.०५, ४, १);
    मुद्रय("loss_drop=" + पाठ्यीकरण(ह[२९९] < ह[०]));
    मुद्रय("acc=" + पाठ्यीकरण(तन्त्रजाल.शुद्धता(ज, द)));
    मुद्रय("loss_match=" + पाठ्यीकरण(तन्त्रजाल.दोष(ज, द) == तन्त्रजाल.दोष(ज, द, "अन्तरएन्ट्रॉपी")));
    स्थापय ज२ = द्वारम्_प्रारम्भ(३);
    स्थापय ह२ = तन्त्रजाल.अभ्यासय(ज२, द, "माध्यवर्गदोष", "यादृच्छिकअवरोह", ५०, ०.१, २, २);
    मुद्रय("sgd_mse_drop=" + पाठ्यीकरण(ह२[४९] < ह२[०]));
    तन्त्रजाल.रक्ष(ज, "{native_path}");
    स्थापय पठितः = तन्त्रजाल.आहारय("{native_path}");
    मुद्रय("reload_acc=" + पाठ्यीकरण(तन्त्रजाल.शुद्धता(पठितः, द)));
    स्थापय पूर्व = तन्त्रजाल.पूर्वानुमान(पठितः, लक्ष);
    मुद्रय("native_pred=" + पाठ्यीकरण(पूर्व.मानानि));
    स्थापय पा = तन्त्रजाल.आहारय("{py_path}");
    स्थापय क्ष२ = आयामीकरण([[०.५, -१.०, २.०], [१.५, ०.२५, -०.७५]]);
    मुद्रय("py_load_pred=" + पाठ्यीकरण(तन्त्रजाल.पूर्वानुमान(पा, क्ष२).मानानि));
    स्थापय एक = आयामीकरण([[[[१.०, २.०], [३.०, ४.०]]]]);
    स्थापय कर्ण = आयामीकरण([[[[१.०, ०.०], [०.०, -१.०]]]]);
    मुद्रय("conv0=" + पाठ्यीकरण(तन्त्रजाल.अधिकतमनिरपेक्षान्तर(तन्त्रजाल.संवहनद्विक(एक, कर्ण), आयामीकरण([[[[-३.०]]]]))));
    मुद्रय("conv_pad=" + पाठ्यीकरण(तन्त्रजाल.संवहनद्विक(एक, कर्ण, १, १).मानानि));
}}
"""
        binary = self.build(source, "nn_general_interop")
        result = self.run_binary(binary)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        lines = dict(line.split("=", 1) for line in result.stdout.decode("utf-8").strip().splitlines())
        self.assertEqual(lines["loss_drop"], "सत्य")
        self.assertEqual(lines["acc"], "1.0")
        self.assertEqual(lines["loss_match"], "सत्य")
        self.assertEqual(lines["sgd_mse_drop"], "सत्य")
        self.assertEqual(lines["reload_acc"], "1.0")
        self.assertEqual(lines["conv0"], "0.0")
        self.assertEqual(json.loads(lines["conv_pad"]), expected_conv_pad)

        loaded, meta = load_model_with_metadata(str(native_path))
        self.assertEqual(meta.get("saved_by"), "nn.save")
        xor_x = Tensor.from_nested([[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]], dtype="Float32")
        for got_row, want_row in zip(json.loads(lines["native_pred"]), loaded.predict(xor_x).tolist()):
            for got_val, want_val in zip(got_row, want_row):
                self.assertAlmostEqual(got_val, want_val, places=6)
        for got_row, want_row in zip(json.loads(lines["py_load_pred"]), py_pred):
            for got_val, want_val in zip(got_row, want_row):
                self.assertAlmostEqual(got_val, want_val, places=6)

        raw = bytearray(native_path.read_bytes())
        raw[len(raw) // 2] ^= 1
        tampered_path.write_bytes(raw)
        tamper_src = f"""प्रकरण परीक्षा
उपयोग तन्त्रजाल
कार्य मुख्य() -> एकक {{
    अधिकार सञ्चय;
    यत्न {{
        तन्त्रजाल.आहारय("{tampered_path}");
        मुद्रय("BAD");
    }} गृह्ण (त्रु) {{
        मुद्रय(त्रु);
    }}
}}
"""
        tamper_bin = self.build(tamper_src, "nn_tamper")
        t_res = self.run_binary(tamper_bin)
        self.assertEqual(t_res.returncode, 0, t_res.stderr.decode("utf-8", "replace"))
        self.assertIn("SHA-256 mismatch", t_res.stdout.decode("utf-8"))

    def test_runtime_capability_sandbox(self):
        source = """प्रकरण परीक्षा
उपयोग तन्त्रजाल
कार्य मुख्य() -> एकक {
    अधिकार सञ्चय;
    स्थापय तर्काः = प्रक्रिया.तर्कावली();
    स्थापय क्रिया = तर्काः[०];
    यदि क्रिया == "लेखन" {
        सञ्चय.पाठ्यलेखन(तर्काः[१], "नमस्ते");
        मुद्रय(सञ्चय.पाठ्यपठन(तर्काः[१]));
    } अन्यथा यदि क्रिया == "गणना" {
        स्थापय एक = आयामीकरण([[[[१.०, २.०], [३.०, ४.०]]]]);
        स्थापय कर्ण = आयामीकरण([[[[१.०, ०.०], [०.०, -१.०]]]]);
        मुद्रय(पाठ्यीकरण(तन्त्रजाल.संवहनद्विक(एक, कर्ण).मानानि));
    } अन्यथा यदि क्रिया == "पकड़" {
        यत्न {
            सञ्चय.पाठ्यलेखन(तर्काः[१], "x");
            मुद्रय("BAD");
        } गृह्ण (त्रु) {
            मुद्रय(त्रु);
        }
    }
}
"""
        binary = self.build(source, "runtime_sandbox")
        root = self.dir / "sb_root"
        outside = self.dir / "sb_outside"
        root.mkdir(exist_ok=True)
        outside.mkdir(exist_ok=True)
        secret = outside / "secret.txt"
        secret.write_text("outside", encoding="utf-8")
        link = root / "link.txt"
        if link.exists() or link.is_symlink():
            link.unlink()
        link.symlink_to(secret)

        deny_fs = self.run_binary(binary, args=("लेखन", "a.txt", "--sandbox"))
        self.assertEqual(deny_fs.returncode, 3)
        self.assertIn("PE4001", deny_fs.stderr.decode("utf-8"))

        allow_fs = self.run_binary(binary, args=("लेखन", "a.txt", "--sandbox", "--grant", "सञ्चय", "--root", str(root)))
        self.assertEqual(allow_fs.returncode, 0, allow_fs.stderr.decode("utf-8", "replace"))
        self.assertEqual(allow_fs.stdout.decode("utf-8").strip(), "नमस्ते")

        escape = self.run_binary(binary, args=("लेखन", "../sb_outside/bad.txt", "--sandbox", "--grant", "सञ्चय", "--root", str(root)))
        self.assertEqual(escape.returncode, 3)
        self.assertIn("PE4002", escape.stderr.decode("utf-8"))

        sym_escape = self.run_binary(binary, args=("लेखन", "link.txt", "--sandbox", "--grant", "सञ्चय", "--root", str(root)))
        self.assertEqual(sym_escape.returncode, 3)
        self.assertIn("PE4002", sym_escape.stderr.decode("utf-8"))

        deny_compute = self.run_binary(binary, args=("गणना", "--sandbox", "--grant", "सञ्चय"))
        self.assertEqual(deny_compute.returncode, 3)
        self.assertIn("PE4001", deny_compute.stderr.decode("utf-8"))

        allow_compute = self.run_binary(binary, args=("गणना", "--sandbox", "--grant", "गणना"))
        self.assertEqual(allow_compute.returncode, 0, allow_compute.stderr.decode("utf-8", "replace"))
        self.assertEqual(allow_compute.stdout.decode("utf-8").strip(), "[[[[-3.0]]]]")

        caught = self.run_binary(binary, args=("पकड़", "a.txt", "--sandbox"))
        self.assertEqual(caught.returncode, 0, caught.stderr.decode("utf-8", "replace"))
        self.assertIn("has not granted capability", caught.stdout.decode("utf-8"))

        bad_grant = self.run_binary(binary, args=("गणना", "--grant", "अवैध"))
        self.assertEqual(bad_grant.returncode, 3)
        self.assertIn("PE5002", bad_grant.stderr.decode("utf-8"))

        bad_root = self.run_binary(binary, args=("गणना", "--root", str(self.dir / "missing_dir")))
        self.assertEqual(bad_root.returncode, 3)
        self.assertIn("PE5002", bad_root.stderr.decode("utf-8"))

    def test_generated_unicode_tables_are_current(self):
        # tools/generate_native_unicode.सूत्र repacks bootstrap/unicode.inc
        # into सङ्कलक/आधारवर्गः.सूत्र; build it with the self-hosted compiler
        # and verify --check against the tree.
        with tempfile.TemporaryDirectory() as tmp:
            generator = Path(tmp) / "generate_native_unicode"
            subprocess.run([str(sankalak()), "tools/generate_native_unicode.सूत्र", "-o", str(generator)],
                           cwd=REPO_ROOT, check=True, capture_output=True, text=True)
            subprocess.run([str(generator), "--check"], cwd=REPO_ROOT,
                           check=True, capture_output=True, text=True, timeout=60)


if __name__ == "__main__":
    unittest.main()
