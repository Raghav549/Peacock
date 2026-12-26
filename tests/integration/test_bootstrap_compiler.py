"""Exercise the bootstrap compiler through three native generations."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from peacock.tools.bootstrap_compiler import seed
from tests.native_toolchain import sankalak as native_sankalak
from tests.support import REPO_ROOT, run_source

# तन्त्रजाल delegates SHA-256 to गूढलेख (native bitwise dialect), which the
# bootstrap compiler and the Python pipeline cannot parse. Examples that use
# तन्त्रजाल therefore run through the native sankalak here, with the same
# output assertions; the bootstrap-chain assertions still cover every other
# bundled module. See research/native-migration-matrix.md (SHA-256 dedup).
NATIVE_ONLY_EXAMPLES = {"xor", "layernorm_demo", "transformer_demo", "tensors"}


def run_native(source_bytes: bytes):
    """Compile+run one program with the native sankalak; return CompletedProcess."""
    with tempfile.TemporaryDirectory() as folder:
        entry = Path(folder) / "main.सूत्र"
        entry.write_bytes(source_bytes)
        exe = Path(folder) / "prog"
        built = subprocess.run([str(native_sankalak()), str(entry), "-o", str(exe)],
                               cwd=REPO_ROOT, capture_output=True, timeout=300)
        if built.returncode != 0:
            return built
        return subprocess.run([str(exe)], capture_output=True, timeout=300, env={})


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
        vm = (REPO_ROOT / "bootstrap/vm.c").read_bytes().replace(b'"seed.c"', b'"two.c"')
        controller = cls.invoke("two", (REPO_ROOT / "bootstrap/control.सूत्र").read_bytes())
        if controller.returncode or controller.stdout != (REPO_ROOT / "bootstrap/control.inc").read_bytes():
            raise RuntimeError("PEACOCK VM control program needs regeneration")
        (cls.root / "control.inc").write_bytes(controller.stdout)
        cls.build("vm_driver", vm, ["-lws2_32"] if os.name == "nt" else [])

    @classmethod
    def build(cls, name, source=None, flags=()):
        if source is not None:
            (cls.root / (name + ".c")).write_bytes(source)
        subprocess.run([*cls.cc, *flags, "-std=c11", "-O1", "-s", name + ".c", "runtime.c",
                        "-lm", "-o", name + ".exe"], cwd=cls.root, check=True, timeout=180)

    @classmethod
    def invoke(cls, name, data=b"", *args):
        # No subprocess tools available to the native program through PATH.
        return subprocess.run([str(cls.root / (name + ".exe")), *args], input=data,
                              cwd=cls.root, env={**os.environ, "PATH": ""},
                              capture_output=True, timeout=60)

    def test_vm_compiles_its_own_compiler(self):
        emitted = self.invoke("vm_driver", self.source, "--emit")
        self.assertEqual(emitted.returncode, 0, emitted.stderr)
        (self.root / "compiler.pkb").write_bytes(emitted.stdout)
        rebuilt = self.invoke("vm_driver", self.source, "--compile-with", "compiler.pkb")
        self.assertEqual(rebuilt.returncode, 0, rebuilt.stderr)
        self.assertEqual(rebuilt.stdout, emitted.stdout)
        sample = (REPO_ROOT / "examples/tour.सूत्र").read_bytes()
        child = self.invoke("vm_driver", sample, "--compile-with", "compiler.pkb")
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(child.stdout, self.invoke("vm_driver", sample, "--emit").stdout)
        result = self.invoke("vm_driver", self.source, "--run", "compiler.pkb")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (REPO_ROOT / "bootstrap/seed.c").read_bytes())

    def test_vm_rejects_corrupt_images(self):
        source = (REPO_ROOT / "examples/hello.सूत्र").read_bytes()
        image = self.invoke("vm_driver", source, "--emit").stdout
        self.assertTrue(image.startswith(b"PKB\x01"))
        for bad in (b"", b"PKB", image[:-1], image + b"x",
                    image[:4] + b"\xff" + image[5:], image[:5] + b"\xff\xff" + image[7:]):
            result = self.invoke("vm_driver", bad, "--run")
            self.assertEqual(result.returncode, 3)
            self.assertFalse(result.stdout)

    def test_self_rebuild(self):
        third = self.invoke("two", self.source)
        self.assertEqual(third.returncode, 0, third.stderr)
        for name in ("one", "two"):
            self.assertEqual(third.stdout, (self.root / (name + ".c")).read_bytes())
        self.assertIn(b"K_ENTRY(", third.stdout)
        self.assertEqual(third.stdout, (REPO_ROOT / "bootstrap/seed.c").read_bytes())

    def compare(self, source):
        expected = run_source(source)[0]
        first = self.invoke("one", source.encode())
        second = self.invoke("two", source.encode())
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.build(self._testMethodName, second.stdout)
        output = self.invoke(self._testMethodName)
        self.assertEqual(output.returncode, 0, output.stderr)
        self.assertEqual(output.stdout.decode(), expected)
        direct = self.invoke("vm_driver", source.encode())
        self.assertEqual(direct.returncode, 0, direct.stderr)
        self.assertEqual(direct.stdout, output.stdout)
        bytecode = self.invoke("vm_driver", source.encode(), "--emit")
        self.assertEqual(bytecode.returncode, 0, bytecode.stderr)
        replay = self.invoke("vm_driver", bytecode.stdout, "--run")
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(replay.stdout, output.stdout)
        return second.stdout

    def test_bundled_modules(self):
        for name, expected in {
            "motion": "spring samples: 91",
            "agents": "plan: द्वारं गच्छ → गृहं प्रविश",
            "gpu": "matmul: [[19.0, 22.0], [43.0, 50.0]]",
            "xor": "epochs: 400", "layernorm_demo": "epochs: 100",
            "transformer_demo": "params: 976",
            "colour_lab": "gamut: rgb(255 101 81)",
            "tensors": "max abs difference: 0.0",
        }.items():
            with self.subTest(example=name):
                source = (REPO_ROOT / "examples" / (name + ".सूत्र")).read_bytes()
                if name in NATIVE_ONLY_EXAMPLES:
                    direct = run_native(source)
                    self.assertEqual(direct.returncode, 0, direct.stderr)
                    self.assertIn(expected, direct.stdout.decode())
                    if name in ("xor", "layernorm_demo"):
                        self.assertIn(b"accuracy: 1.0", direct.stdout)
                        loss = direct.stdout.split(b"final loss: ")[1].splitlines()[0]
                        self.assertTrue(0 <= float(loss) < 0.01)
                    continue
                direct = self.invoke("vm_driver", source)
                self.assertEqual(direct.returncode, 0, direct.stderr)
                self.assertIn(expected, direct.stdout.decode())
                if name in ("xor", "layernorm_demo"):
                    self.assertIn(b"accuracy: 1.0", direct.stdout)
                    loss = direct.stdout.split(b"final loss: ")[1].splitlines()[0]
                    self.assertTrue(0 <= float(loss) < 0.01)
                emitted = self.invoke("two", source)
                self.assertEqual(emitted.returncode, 0, emitted.stderr)
                self.build(name, emitted.stdout)
                compiled = self.invoke(name)
                self.assertEqual(compiled.returncode, 0, compiled.stderr)
                self.assertEqual(compiled.stdout, direct.stdout)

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

    def test_native_example(self):
        self.compare((REPO_ROOT / "examples/native.सूत्र").read_text(encoding="utf-8"))

    def test_tour(self):
        self.compare((REPO_ROOT / "examples/tour.सूत्र").read_text(encoding="utf-8"))

    def test_code_point_reverse(self):
        self.compare((REPO_ROOT / "examples/viparyaya.सूत्र").read_text(encoding="utf-8"))

    def test_explicit_module_inputs(self):
        folder = REPO_ROOT / "examples/modules"
        main = (folder / "main.सूत्र").read_bytes()
        helper = (folder / "सहायक.सूत्र").read_bytes()
        for bad in (main, main + b"\n" + helper + b"\n" + helper,
                    main + "\nप्रकरण अन्य".encode()):
            result = self.invoke("two", bad)
            self.assertEqual(result.returncode, 3)
            self.assertFalse(result.stdout)
        result = self.invoke("two", main + b"\n" + helper)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.build("module", result.stdout)
        output = self.invoke("module")
        self.assertEqual(output.returncode, 0, output.stderr)
        self.assertEqual(output.stdout.decode().splitlines(),
                         ["वर्ग ५ = 25", "घन ३ = 27", "बिन्दु क्ष = 3"])

    def test_transitive_modules(self):
        root = "प्रकरण मूल उपयोग अ उपयोग ब कार्य मुख्य() { मुद्रय(पाठ्यीकरण(एक() + द्वि())); }"
        left = "प्रकरण अ उपयोग ग कार्य एक() -> पूर्णाङ्क { प्रत्यानय त्रि(); }"
        right = "प्रकरण ब उपयोग ग कार्य द्वि() -> पूर्णाङ्क { प्रत्यानय त्रि() + १; }"
        leaf = "प्रकरण ग कार्य त्रि() -> पूर्णाङ्क { प्रत्यानय ३; }"
        for index, modules in enumerate(((left, right, leaf), (leaf, right, left))):
            result = self.invoke("two", "\n".join((root, *modules)).encode())
            self.assertEqual(result.returncode, 0, result.stderr)
            self.build(f"diamond{index}", result.stdout)
            self.assertEqual(self.invoke(f"diamond{index}").stdout, b"7\n")
        for bad in ("", "प्रकरण ग उपयोग अ", "प्रकरण ग उपयोग ग",
                    leaf + " प्रकरण घ", leaf + " प्रकरण घ उपयोग च प्रकरण च उपयोग घ",
                    "प्रकरण ग उपयोग अ उपयोग अ"):
            result = self.invoke("two", "\n".join((root, left, right, bad)).encode())
            self.assertEqual(result.returncode, 3, bad)
            self.assertFalse(result.stdout)

    def portable(self, example, library):
        import sys
        root = REPO_ROOT / "bootstrap/portable"
        program = root / (example + ".सूत्र")
        data = program.read_bytes() + b"\n" + (root / (library + ".सूत्र")).read_bytes()
        reference = subprocess.run(
            [sys.executable, "-X", "utf8", "-m", "peacock", "run", str(program),
             "--strict-source", "--max-steps", "10000000"],
            cwd=REPO_ROOT, capture_output=True, timeout=90, check=True)
        compiled = self.invoke("two", data)
        self.assertEqual(compiled.returncode, 0, compiled.stderr)
        self.build(example, compiled.stdout)
        output = self.invoke(example)
        self.assertEqual(output.returncode, 0, output.stderr)
        packed = self.invoke("vm_driver", data, "--emit")
        self.assertEqual(packed.returncode, 0, packed.stderr)
        replay = self.invoke("vm_driver", packed.stdout, "--run")
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(replay.stdout, output.stdout)
        return reference.stdout.splitlines(), output.stdout.splitlines()

    def test_portable_training(self):
        reference, native = self.portable("train", "शिक्षणम्")
        self.assertEqual(len(native), 4)
        self.assertEqual(len(reference), 4)
        for prediction, expected, label in zip(native, reference, (0, 1, 1, 0)):
            self.assertAlmostEqual(float(prediction), float(expected), places=10)
            self.assertLess(abs(float(prediction) - label), 0.032)

    def test_portable_attention(self):
        import math
        reference, native = self.portable("attention", "ध्यानम्")
        self.assertEqual(len(native), 2)
        self.assertEqual(len(reference), 2)
        scale = math.exp(1 / math.sqrt(2))
        for output in (reference, native):
            self.assertEqual(float(output[0]), 2)
            self.assertAlmostEqual(float(output[1]), (2+5*scale)/(1+scale), places=10)

    def test_portable_depth(self):
        reference, native = self.portable("depth", "आलेखम्")
        self.assertEqual(reference, native)
        self.assertEqual(native[:3], [b"P3", b"16 16", b"255"])
        self.assertEqual(len(native), 259)
        for y in range(16):
            for x in range(16):
                rgb = b"0 0 0" if x+y > 15 else (b"255 0 0" if x <= 7 else b"0 255 0")
                self.assertEqual(native[3+y*16+x], rgb)

    def test_portable_raster(self):
        reference, native = self.portable("render", "आलेखम्")
        self.assertEqual(reference, native)
        self.assertEqual(native[:3], [b"P3", b"128 96", b"255"])
        pixels = native[3:]
        self.assertEqual(len(pixels), 128 * 96)
        for pixel in pixels:
            channels = [int(c) for c in pixel.split()]
            self.assertEqual(len(channels), 3)
            self.assertTrue(all(0 <= c <= 255 for c in channels))
        self.assertEqual(pixels[0], b"8 17 42")
        self.assertEqual(pixels[36 * 128 + 60], b"230 248 255")
        self.assertEqual(pixels[95 * 128 + 64], b"254 197 81")

    def test_native_matrices_and_sandhi(self):
        source = """उपयोग तन्त्रजाल उपयोग व्याकरण
कार्य मुख्य() {
    अधिकार गणना;
    स्थापय अ = तन्त्रजाल.प्राचल([[२.०, ३.०]]);
    स्थापय ब = आयामीकरण([[४.०], [५.०]]);
    स्थापय द = तन्त्रजाल.माध्यवर्गदोष(अ.आव्यूहगुणन(ब), आयामीकरण([[२०.०]]));
    द.पश्चप्रसार();
    निश्चिनु अ.अवकल[०][०] == २४.० तथा अ.अवकल[०][१] == ३०.०;
    निश्चिनु व्याकरण.संधि("देव", "इन्द्रः") == "देवेन्द्रः";
    मुद्रय(व्याकरण.सूत्र("8.4.68"));
}"""
        result = run_native(source.encode())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("8.4.68 अ अ".encode(), result.stdout)

    def test_compute_permission_follows_call_scope(self):
        check = 'प्रक्रिया.अनुमतिपरीक्षा("गणना");'
        for grant, expected in ((True, 0), (False, 1)):
            source = (
                'कार्य परीक्षा() { ' + check + ' } '
                'कार्य अनुमतिः() { अधिकार गणना; परीक्षा(); } '
                'कार्य मुख्य() { अनुमतिः(); ' +
                ('अधिकार गणना; ' if grant else '') + 'परीक्षा(); }'
            )
            result = self.invoke("vm_driver", source.encode())
            if expected:
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"PE4002", result.stderr)
            else:
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_native_capabilities(self):
        for name in ("http_server", "ui_builder", "ui_events", "scene3d"):
            source = (REPO_ROOT / "examples" / (name + ".सूत्र")).read_bytes()
            with self.subTest(name=name):
                result = self.invoke("vm_driver", source)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(b"PE4002", result.stderr)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "मयूर.html"
            source = (REPO_ROOT / "examples/ui_builder.सूत्र").read_bytes()
            target.write_text("keep", encoding="utf8")
            failed = self.invoke("vm_driver", source, "--output", target)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(target.read_bytes(), b"keep")

    def test_native_sequence_shapes(self):
        source = (REPO_ROOT / "examples/transformer_demo.सूत्र").read_text(encoding="utf8")
        narrower = source.replace("अग्रविस्तार: १६", "अग्रविस्तार: ८")
        output = run_native(narrower.encode())
        self.assertEqual(output.returncode, 0, output.stderr)
        self.assertIn(b"params: 840", output.stdout)
        bad = source.replace("शीर्षसंख्या: २", "शीर्षसंख्या: ३")
        self.assertNotEqual(run_native(bad.encode()).returncode, 0)
        short = (REPO_ROOT / "examples/spiral.सूत्र").read_text(encoding="utf8")
        short = short.replace("आवृत्ति: २५०", "आवृत्ति: २")
        result = run_native(short.encode())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"samples: 48", result.stdout)
        self.assertIn(b"epochs: 2", result.stdout)
        self.assertEqual(result.stdout, run_native(short.encode()).stdout)

    def test_native_source_tools(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            main = root / "मूल लेख.सूत्र"
            shared = root / "peacock_modules"
            shared.mkdir()
            main.write_text("/* उपयोग अभाव /* nested */ */ प्रकरण मूल उपयोग क उपयोग ख "
                            "कार्य मुख्य() { मुद्रय(पाठ्यीकरण(एक() + द्वि())); }", encoding="utf-8-sig")
            (root / "क.सूत्र").write_text("प्रकरण क उपयोग ग कार्य एक() -> पूर्णाङ्क { प्रत्यानय त्रि(); }", encoding="utf8")
            (root / "ख.सूत्र").write_text("प्रकरण ख उपयोग ग कार्य द्वि() -> पूर्णाङ्क { प्रत्यानय त्रि() + १; }", encoding="utf8")
            leaf = shared / "ग.सूत्र"

            def invoke(*args, data=b""):
                return self.invoke("vm_driver", data, *args)

            self.assertNotEqual(invoke(main).returncode, 0)
            leaf.write_text("प्रकरण गलत", encoding="utf8")
            self.assertNotEqual(invoke("--check", main).returncode, 0)
            leaf.write_text("प्रकरण ग उपयोग क", encoding="utf8")
            self.assertNotEqual(invoke(main).returncode, 0)
            leaf.write_text("प्रकरण ग कार्य त्रि() -> पूर्णाङ्क { प्रत्यानय ३; }", encoding="utf8")
            self.assertEqual(invoke("परीक्षस्व", main).stdout.decode().strip(), "सिद्धम्")
            self.assertEqual(invoke(main).stdout.strip(), b"7")
            self.assertEqual(invoke("चालय", main).stdout.strip(), b"7")
            image = invoke("सङ्कलय", main).stdout
            self.assertTrue(image.startswith(b"PKB"))
            listing = invoke("निरीक्षस्व", main).stdout
            self.assertIn(b"CALL", listing)
            self.assertEqual(invoke("विवृणु", data=image).stdout, listing)
            self.assertEqual(invoke("निष्पादय", data=image).stdout.strip(), b"7")
            self.assertNotEqual(invoke("--steps", "1", main).returncode, 0)
            self.assertEqual(invoke("--steps", "-1", main).returncode, 2)
            # Only the trusted compiler may look up adjacent files.
            guest = 'उपयोग सञ्चय कार्य मुख्य() { अधिकार सञ्चय; मुद्रय(सञ्चय.पाठ्यपठन(":क")); }'
            main.write_text(guest, encoding="utf8")
            self.assertNotIn("प्रकरण क".encode(), invoke(main).stdout)
            raw = 'कार्य मुख्य() {\nमुद्रय("नमस्ते");\n}\n'
            main.write_bytes(raw.encode())
            formatted = invoke("प्रारूपय", main).stdout
            self.assertEqual(formatted.decode(), raw.replace("मुद्रय", "    मुद्रय"))
            self.assertEqual(formatted, invoke("--format", data=formatted).stdout)
            self.assertEqual(main.read_bytes(), raw.encode())

    @unittest.skipUnless(shutil.which("pwsh"), "requires PowerShell 7")
    def test_native_module_launcher(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shared = root / "peacock_modules"
            shared.mkdir()
            main = root / "demo.सूत्र"
            main.write_text("/* उपयोग अ /* nested */ */ प्रकरण मूल उपयोग क; उपयोग ख "
                            "कार्य मुख्य() { मुद्रय(पाठ्यीकरण(एक() + द्वि())); }", encoding="utf8")
            (root / "क.सूत्र").write_text("प्रकरण क उपयोग ग कार्य एक() -> पूर्णाङ्क { प्रत्यानय त्रि(); }", encoding="utf8")
            (root / "ख.सूत्र").write_text("प्रकरण ख उपयोग ग कार्य द्वि() -> पूर्णाङ्क { प्रत्यानय त्रि() + १; }", encoding="utf8")
            leaf = shared / "ग.सूत्र"
            cmd = ["pwsh", "-NoProfile", "-File", str(REPO_ROOT / "bootstrap/run.ps1"),
                   str(main), "-VM", str(self.root / "vm_driver.exe")]
            missing = subprocess.run(cmd, capture_output=True, timeout=20)
            self.assertNotEqual(missing.returncode, 0)
            leaf.write_text("प्रकरण ग कार्य त्रि() -> पूर्णाङ्क { प्रत्यानय ३; }", encoding="utf8")
            valid = subprocess.run(cmd, capture_output=True, timeout=20)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertEqual(valid.stdout.strip(), b"7")
            leaf.write_text("प्रकरण ग उपयोग क", encoding="utf8")
            cycle = subprocess.run(cmd, capture_output=True, timeout=20)
            self.assertNotEqual(cycle.returncode, 0)
            self.assertFalse(cycle.stdout)

    def test_kernel_bootstrap(self):
        stages = sorted(path.stem for path in (REPO_ROOT / "selfhost").glob("*.सूत्र"))
        self.assertGreaterEqual(len(stages), 10)
        for stage in stages:
            with self.subTest(stage=stage):
                source = (REPO_ROOT / "selfhost" / (stage + ".सूत्र")).read_text(encoding="utf-8")
                result = self.invoke("two", source.encode())
                self.assertEqual(result.returncode, 0, result.stderr)
                flags = ["-DPEACOCK_PARSER=1"] if stage == "parser" else []
                if stage == "formatter":
                    flags = ["-DPEACOCK_FILTER=1"]
                self.build(stage, result.stdout, flags)
                packed = self.invoke("vm_driver", source.encode(), "--emit")
                self.assertEqual(packed.returncode, 0, packed.stderr)
                (self.root / "stage.pkb").write_bytes(packed.stdout)
                if stage == "formatter":
                    sample = "कार्य मुख्य() {\nमुद्रय(\"नमस्ते\");\n}\n"
                    with tempfile.TemporaryDirectory() as folder:
                        path = Path(folder) / "sample.सूत्र"
                        path.write_bytes(sample.encode())
                        run_source(source, grants=("fs",), root=folder, argv=(path.name,))
                        formatted = path.read_text(encoding="utf-8").encode()
                    self.assertNotEqual(formatted, sample.encode())
                    for data in (sample.encode(), formatted):
                        output = self.invoke(stage, data)
                        self.assertEqual(output.returncode, 0, output.stderr)
                        self.assertEqual(output.stdout, formatted)
                        vm = self.invoke("vm_driver", data, "--filter", "stage.pkb")
                        self.assertEqual(vm.returncode, 0, vm.stderr)
                        self.assertEqual(vm.stdout, formatted)
                    continue
                if stage in ("parser", "tokenizer"):
                    from peacock.compiler.lexer import lex
                    from peacock.compiler.parser import parse
                    from peacock.compiler.selfhost_parser import _render_module

                    tokens, diagnostics = lex(source, strict=True)
                    self.assertFalse(diagnostics.has_errors)
                    expected = str(len(tokens) - 1) if stage == "tokenizer" else _render_module(
                        parse(tokens, source)[0], source)
                    result = self.invoke(stage, source.encode())
                else:
                    expected = run_source(source)[0]
                    result = self.invoke(stage)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.decode().strip(), expected.strip())
                data = source.encode() if stage in ("parser", "tokenizer") else b""
                vm = self.invoke("vm_driver", data, "--run", "stage.pkb")
                self.assertEqual(vm.returncode, 0, vm.stderr)
                self.assertEqual(vm.stdout, result.stdout)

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
