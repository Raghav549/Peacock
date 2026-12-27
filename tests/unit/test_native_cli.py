"""Tests for the native PEACOCK CLI (tools/peacock.सूत्र).

The CLI binary is seed-built into a temp directory; backend-needing
tests use build/native/{sankalak,peacockvm} when present (make verify /
make tools produce them) and skip otherwise.  These tests retire with
the Python suite; the equivalent native checks live in section 11 of
tests/native/run.सूत्र, exercised by the native `test` command.
"""

from __future__ import annotations

import gzip
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED_GZ = ROOT / "bootstrap" / "native" / "sankalak-linux-x86_64.gz"
HELLO = ROOT / "examples" / "hello.सूत्र"


def _run(binary: Path, args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(binary), *args],
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=120,
    )


class NativeCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if sys.platform.startswith("win") or not SEED_GZ.exists():
            raise unittest.SkipTest("native CLI tests need the Linux x86-64 seed")
        cls.tmp = Path(tempfile.mkdtemp(prefix="pk-native-cli-"))
        seed = cls.tmp / "seed"
        seed.write_bytes(gzip.decompress(SEED_GZ.read_bytes()))
        seed.chmod(0o755)
        cls.cli = cls.tmp / "peacock"
        built = subprocess.run(
            [str(seed), "--library", str(ROOT / "bootstrap" / "library.inc"),
             "--library", str(ROOT / "bootstrap" / "grammar.inc"),
             str(ROOT / "tools" / "peacock.सूत्र"), "-o", str(cls.cli)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=300,
        )
        if built.returncode != 0:
            raise unittest.SkipTest(f"seed CLI build failed: {built.stderr}")
        cls.sankalak = ROOT / "build" / "native" / "sankalak"
        cls.vm = ROOT / "build" / "native" / "peacockvm"
        cls.have_backends = cls.sankalak.exists() and cls.vm.exists()

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def workdir(self) -> Path:
        d = Path(tempfile.mkdtemp(dir=self.tmp))
        return d

    def backend_args(self) -> list[str]:
        return ["--sankalak", str(self.sankalak), "--vm", str(self.vm)]

    # -- surface ---------------------------------------------------------
    def test_usage_and_version(self) -> None:
        r = _run(self.cli, [], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PEACOCK native toolchain", r.stdout)
        r = _run(self.cli, ["--version"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("0.16.0", r.stdout)
        self.assertIn("native toolchain", r.stdout)

    def test_unknown_command(self) -> None:
        r = _run(self.cli, ["frobnicate"], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown command 'frobnicate'", r.stderr)

    # -- doc -------------------------------------------------------------
    def test_doc_hello(self) -> None:
        r = _run(self.cli, ["doc", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout,
            f"# hello\n\nSource: `{HELLO}`\n\nप्रकरण: `अभिवादनम्`\n\n## कार्य `मुख्य() -> एकक`\n\n",
        )

    def test_doc_rich(self) -> None:
        src_text = (
            "प्रकरण परीक्षणम्\n\nसंघटन बिन्दुः {\n    क्ष: पूर्णाङ्क,\n"
            "    य: पूर्णाङ्क\n}\n\nप्रतिमान मप्रतिमान {\n"
            "    निवेश क्ष: पूर्णाङ्क\n    निर्गम य: पूर्णाङ्क\n    क्रम {\n"
            "    }\n}\n\nअभ्यास माभ्यास {\n    नाम: \"त\";\n}\n\n"
            "उपयोग सञ्चय रूपेण सञ्च;\nउपयोग पाठ्यीकरणक;\n"
            "उपयोग सूक्ष्माङ्क.परिशिष्ट रूपेण परिशिष्ट;\n\n"
            "कार्य योग(a: पूर्णाङ्क, b: सूची<पूर्णाङ्क>, "
            "c: अक्षरमाला, d: सूची<सूची<पूर्णाङ्क>>) -> पूर्णाङ्क {\n"
            "    अधिकार सञ्चय;\n"
            "    प्रत्यानय a;\n}\n\n"
            "कार्य प्रकारद्वय(x: कार्य(पूर्णाङ्क) -> पूर्णाङ्क) -> एकक {\n"
            "    मुद्रय(१);\n}\n\n"
            "कार्य टेन्सरप्रकार(x: आयाम<दशमलव, [३, ४]>, "
            "y: आयाम<पूर्णाङ्क>) -> एकक {\n    मुद्रय(१);\n}\n"
        )
        work = self.workdir()
        f = work / "richdoc.सूत्र"
        f.write_text(src_text, encoding="utf-8")
        r = _run(self.cli, ["doc", str(f)], work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout,
            "# richdoc\n"
            "\n"
            f"Source: `{f}`\n"
            "\n"
            "प्रकरण: `परीक्षणम्`\n"
            "\n"
            "- उपयोग `सञ्चय रूपेण सञ्च`\n"
            "- उपयोग `पाठ्यीकरणक`\n"
            "- उपयोग `सूक्ष्माङ्क.परिशिष्ट रूपेण परिशिष्ट`\n"
            "\n"
            "## कार्य `योग(a: पूर्णाङ्क, b: सूची<पूर्णाङ्क>, "
            "c: अक्षरमाला, d: सूची<सूची<पूर्णाङ्क>>) -> पूर्णाङ्क`\n"
            "\n"
            "अधिकार: सञ्चय\n"
            "\n"
            "## कार्य `प्रकारद्वय(x: कार्य(पूर्णाङ्क) -> पूर्णाङ्क) -> एकक`\n"
            "\n"
            "## कार्य `टेन्सरप्रकार(x: आयाम<दशमलव, [3, 4]>, "
            "y: आयाम<पूर्णाङ्क>) -> एकक`\n"
            "\n"
            "## संघटन `बिन्दुः`\n"
            "- `क्ष: पूर्णाङ्क`\n"
            "- `य: पूर्णाङ्क`\n"
            "\n"
            "## प्रतिमान `मप्रतिमान`\n"
            "\n"
            "## अभ्यास `माभ्यास`\n"
            "\n",
        )

    def test_doc_output_file(self) -> None:
        work = self.workdir()
        out = work / "doc.md"
        r = _run(self.cli, ["doc", str(HELLO), "-o", str(out)], work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, f"wrote {out}\n")
        self.assertEqual(
            out.read_text(encoding="utf-8"),
            f"# hello\n\nSource: `{HELLO}`\n\nप्रकरण: `अभिवादनम्`\n\n## कार्य `मुख्य() -> एकक`\n",
        )

    def test_doc_errors(self) -> None:
        r = _run(self.cli, ["doc"], self.workdir())
        self.assertEqual(r.returncode, 2)
        r = _run(self.cli, ["doc", str(self.workdir() / "ghost.सूत्र")], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("[Errno 2]", r.stderr)
        r = _run(self.cli, ["doc", str(HELLO), "extra"], self.workdir())
        self.assertEqual(r.returncode, 2)

    # -- audit -----------------------------------------------------------
    def test_audit_hello(self) -> None:
        r = _run(self.cli, ["audit", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout,
            f"capability audit for {HELLO}\n"
            "declared capabilities: none\n"
            "imports: none\n"
            "  कार्य मुख्य: declared=none; privileged calls=none\n",
        )
        r = _run(self.cli, ["audit", "--json", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["module"], "अभिवादनम्")
        self.assertEqual(data["uses"], [])
        self.assertEqual(data["functions"]["main"]["slots"], 2)
        self.assertEqual(data["natives"], ["print"])
        self.assertEqual(data["capabilities_used"], [])

    def test_audit_capability_program(self) -> None:
        src = self.workdir() / "probe.सूत्र"
        src.write_text(
            "प्रकरण परीक्षणम्\n"
            "उपयोग सञ्चय\n\n"
            "कार्य मुख्य() -> एकक {\n"
            "    अधिकार सञ्चय;\n"
            "    मुद्रय(सञ्चय.पाठ्यपठन(\"x\"));\n"
            "}\n",
            encoding="utf-8",
        )
        r = _run(self.cli, ["audit", str(src)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("declared capabilities: सञ्चय\n", r.stdout)
        self.assertIn("imports: सञ्चय\n", r.stdout)
        self.assertIn(
            "  कार्य मुख्य: declared=सञ्चय; privileged calls=सञ्चय.पाठ्यपठन(सञ्चय)\n",
            r.stdout,
        )
        r = _run(self.cli, ["audit", "--json", str(src)], self.workdir())
        data = json.loads(r.stdout)
        self.assertEqual(data["uses"], ["fs"])
        self.assertEqual(data["capabilities_used"], ["fs"])
        self.assertEqual(data["functions"]["main"]["slots"], 3)
        self.assertEqual(
            data["functions"]["main"]["capability_calls"],
            [{"kind": "native", "name": "fs.read_text", "capability": "fs"}],
        )

    def test_audit_file_imports_are_merged(self) -> None:
        # examples/historical_math.सूत्र imports two library modules; the
        # merged declarations are audited like the Python driver's image.
        target = ROOT / "examples" / "historical_math.सूत्र"
        r = _run(self.cli, ["audit", "--json", str(target)], ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(len(data["functions"]), 98)
        self.assertIn("महासङ्ख्या", data["uses"])
        self.assertIn("प्राचीनगणितम्", data["uses"])

    def test_audit_errors(self) -> None:
        r = _run(self.cli, ["audit"], self.workdir())
        self.assertEqual(r.returncode, 2)
        r = _run(self.cli, ["audit", "missing.सूत्र"], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("[Errno 2] No such file or directory", r.stderr)
        broken = self.workdir() / "broken.सूत्र"
        broken.write_text("प्रकरण परीक्षणम्\nकार्य मुख्य( -> एकक {\n}\n", encoding="utf-8")
        r = _run(self.cli, ["audit", str(broken)], self.workdir())
        self.assertEqual(r.returncode, 1)
        self.assertIn("error(s), 0 warning(s)", r.stderr)

    # -- debug -----------------------------------------------------------
    def test_debug_hello(self) -> None:
        r = _run(self.cli, ["debug", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout,
            "module 'अभिवादनम्' ok: 1 fn, 6 instr\n"
            "stats: {\n"
            '  "tokens": 15,\n'
            '  "lex_ms": 0.0,\n'
            '  "parse_ms": 0.0,\n'
            '  "semantic_ms": 0.0,\n'
            '  "ir_ms": 0.0,\n'
            '  "optimizer": {\n'
            '    "constants_folded": 0,\n'
            '    "branches_folded": 0,\n'
            '    "unreachable_removed": 0,\n'
            '    "dead_temps_removed": 0,\n'
            '    "jumps_removed": 0,\n'
            '    "labels_removed": 0\n'
            "  },\n"
            '  "bytecode_ms": 0.0,\n'
            '  "instructions": 6,\n'
            '  "functions": 1,\n'
            '  "total_ms": 0.0\n'
            "}\n",
        )
        r = _run(self.cli, ["debug", "--no-opt", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn('"optimizer"', r.stdout)
        self.assertIn('"instructions": 6,', r.stdout)

    def test_debug_bytecode(self) -> None:
        r = _run(self.cli, ["debug", "--show-bytecode", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("; PEACOCK bytecode 0.4 module='अभिवादनम्'\n", r.stdout)
        self.assertIn("function मुख्य() -> एकक\n", r.stdout)
        self.assertIn("PUSH_CONST 'Hello from PEACOCK'\n", r.stdout)
        self.assertIn("CALL_NATIVE 'मुद्रय', 1\n", r.stdout)
        r = _run(self.cli, ["debug", "--show-ir", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("const %0", r.stdout)
        self.assertIn("call_native", r.stdout)

    def test_debug_file_imports(self) -> None:
        target = ROOT / "examples" / "modules" / "main.सूत्र"
        r = _run(self.cli, ["debug", str(target)], ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("module 'मुख्य' ok: 3 fn, 118 instr\n", r.stdout)
        self.assertIn('"modules_loaded": 1,\n', r.stdout)

    def test_debug_qualified_import_calls(self) -> None:
        work = self.workdir()
        (work / "मॉड्यूलक.सूत्र").write_text(
            "प्रकरण मॉड्यूलक\n\n"
            "कार्य मॉड्यूलक_द्विगुण(अ: पूर्णाङ्क) -> पूर्णाङ्क {\n"
            "    प्रत्यानय अ * २;\n"
            "}\n\n"
            "संघटन बिन्दु {\n"
            "    क्ष: पूर्णाङ्क\n"
            "    य: पूर्णाङ्क\n"
            "}\n",
            encoding="utf-8",
        )
        src = work / "probe.सूत्र"
        src.write_text(
            "प्रकरण परीक्षणम्\n"
            "उपयोग मॉड्यूलक\n\n"
            "कार्य मुख्य() -> एकक {\n"
            "    स्थापय अ = मॉड्यूलक.द्विगुण(५);\n"
            "    स्थापय बि = मॉड्यूलक.बिन्दु(३, ४);\n"
            "    मुद्रय(पाठ्यीकरण(अ + बि.क्ष));\n"
            "}\n",
            encoding="utf-8",
        )
        r = _run(self.cli, ["debug", "--no-opt", "--show-bytecode", str(src)], work)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('"modules_loaded": 1,\n', r.stdout)
        self.assertIn("CALL 'मॉड्यूलक_द्विगुण', 1\n", r.stdout)
        self.assertIn("STRUCT_NEW 'बिन्दु', 2\n", r.stdout)

    def test_debug_nested_try(self) -> None:
        src = self.workdir() / "probe.सूत्र"
        src.write_text(
            "प्रकरण परीक्षणम्\n\n"
            "कार्य आन्तरिकः() -> पूर्णाङ्क {\n"
            "    यत्न {\n"
            "        यत्न { प्रत्यानय १; } गृह्ण (द) { मुद्रय(द); प्रत्यानय २; } अन्ते { }\n"
            "    } गृह्ण (त्र) { मुद्रय(त्र); प्रत्यानय ३; }\n"
            "}\n\n"
            "कार्य मुख्य() -> एकक {\n"
            "    मुद्रय(पाठ्यीकरण(आन्तरिकः()));\n"
            "}\n",
            encoding="utf-8",
        )
        r = _run(self.cli, ["debug", "--show-bytecode", str(src)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.count("TRY_BEGIN"), 2)
        self.assertIn("FINALLY_BEGIN", r.stdout)
        self.assertIn("CATCH", r.stdout)

    def test_debug_errors(self) -> None:
        r = _run(self.cli, ["debug"], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("debug requires a .सूत्र file", r.stderr)
        r = _run(self.cli, ["debug", "missing.सूत्र"], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("[Errno 2] No such file or directory", r.stderr)
        r = _run(self.cli, ["debug", "README.md"], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("canonical PEACOCK source extension", r.stderr)
        broken = self.workdir() / "broken.सूत्र"
        broken.write_text("प्रकरण परीक्षणम्\nकार्य मुख्य( -> एकक {\n}\n", encoding="utf-8")
        r = _run(self.cli, ["debug", str(broken)], self.workdir())
        self.assertEqual(r.returncode, 1)
        self.assertIn("error(s), 0 warning(s)", r.stderr)

    def test_debug_semantic_type_error(self) -> None:
        src = self.workdir() / "typeerr.सूत्र"
        src.write_text(
            "प्रकरण परीक्षणम्\n\n"
            "कार्य मुख्य() {\n"
            "    स्थापय क = १ + \"क\";\n"
            "    मुद्रय(पाठ्यीकरण(क));\n"
            "}\n",
            encoding="utf-8",
        )
        r = _run(self.cli, ["debug", str(src)], self.workdir())
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")
        self.assertIn(
            "PE3003: error: operator '+' is not defined for पूर्णाङ्क and अक्षरमाला; "
            "use str(...) to build strings\n",
            r.stderr,
        )
        self.assertIn("  --> line 4, column 16\n", r.stderr)
        self.assertIn("1 error(s), 0 warning(s)\n", r.stderr)

    def test_debug_semantic_dup_fn(self) -> None:
        src = self.workdir() / "dupfn.सूत्र"
        src.write_text(
            "प्रकरण परीक्षणम्\n\n"
            "कार्य f() -> पूर्णाङ्क { प्रत्यानय १; }\n"
            "कार्य f() -> पूर्णाङ्क { प्रत्यानय २; }\n",
            encoding="utf-8",
        )
        r = _run(self.cli, ["debug", str(src)], self.workdir())
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")
        self.assertIn("PE3001: error: 'f' is already declared\n", r.stderr)
        self.assertIn("  --> line 4, column 7\n", r.stderr)
        self.assertIn("1 error(s), 0 warning(s)\n", r.stderr)

    def test_debug_semantic_warning_only(self) -> None:
        src = self.workdir() / "unused.सूत्र"
        src.write_text(
            "प्रकरण परीक्षणम्\n\n"
            "कार्य मुख्य() {\n"
            "    स्थापय क = १;\n"
            "    मुद्रय(\"अस्ति\");\n"
            "}\n",
            encoding="utf-8",
        )
        r = _run(self.cli, ["debug", str(src)], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok:", r.stdout)
        self.assertIn("PE3100: warning: unused variable 'क'\n", r.stderr)
        self.assertIn("= hint: prefix with '_' if intentional\n", r.stderr)
        self.assertIn("1 warning(s)\n", r.stderr)
        self.assertNotIn("error(s)", r.stderr)

    # -- bench -------------------------------------------------------------
    def test_bench_quick_report(self) -> None:
        r = _run(self.cli, ["bench", "--quick"], ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PEACOCK benchmark results (native bootstrap engine)\n", r.stdout)
        self.assertIn("=" * 78 + "\n", r.stdout)
        self.assertIn("platform       ", r.stdout)
        self.assertIn("cpu_count      ", r.stdout)
        self.assertIn("[compiler]\n", r.stdout)
        self.assertIn("compile_hello", r.stdout)
        self.assertIn("0.000 ms  (6 lines -> 6 instructions)", r.stdout)
        self.assertIn("compile_tour", r.stdout)
        self.assertIn("(63 lines -> 477 instructions)", r.stdout)
        self.assertIn("(235 lines -> 1934 instructions)", r.stdout)
        self.assertIn("(13948 bytes, 206 lines)", r.stdout)
        self.assertIn("[runtime]\n", r.stdout)
        self.assertIn("[intelligence]\n", r.stdout)
        self.assertIn("[frontend]\n", r.stdout)
        self.assertIn("[motion]\n", r.stdout)
        self.assertIn("(2000 substeps)", r.stdout)
        self.assertIn(
            "note: All measurements are deterministic workload counts on the machine listed in environment; "
            "the native VM has no clock, so wall-clock results report 0.0.\n",
            r.stdout,
        )

    def test_bench_json_schema(self) -> None:
        out = self.workdir() / "deep" / "report.json"
        r = _run(self.cli, ["bench", "--quick", "--json", str(out)], ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.endswith(f"\nwrote {out}\n"))
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(list(data), ["schema", "generated_at", "environment", "results", "notes"])
        self.assertEqual(data["schema"], 1)
        self.assertIn("T", data["generated_at"])
        self.assertTrue(data["generated_at"].endswith("+00:00"))
        env = data["environment"]
        self.assertEqual(env["implementation"], "native")
        self.assertNotIn("python", env)
        self.assertGreater(env["cpu_count"], 0)
        self.assertIn("total_ram_bytes", env)
        results = data["results"]
        self.assertEqual(len(results), 21)
        self.assertEqual(
            [r["name"] for r in results],
            [
                "compile_hello", "compile_tour", "compile_selfhost-tokenizer",
                "compile_200_functions", "compile_throughput", "compile_peak_memory_tokenizer",
                "vm_loop_execution", "vm_steps_per_second", "startup_hello",
                "matmul_48x48", "matmul_mflops", "softmax_128x128", "mlp_train_step",
                "train_xor_100_epochs", "inference_latency_single",
                "gradient_320x180", "aurora_160x90", "png_encode_320x180", "ui_frame_512x512",
                "spring_simulation", "easing_calls",
            ],
        )
        self.assertEqual(
            [r["samples"] for r in results],
            [3, 3, 3, 3, 3, 1, 1, 1, 3, 3, 3, 3, 3, 1, 200, 3, 3, 3, 1, 1, 1],
        )
        self.assertTrue(all(r["value"] == 0.0 for r in results))
        self.assertEqual(results[0]["note"], "6 lines -> 6 instructions")
        self.assertEqual(results[2]["note"], "235 lines -> 1934 instructions")
        self.assertEqual(results[3]["note"], "13948 bytes, 206 lines")
        self.assertEqual(len(data["notes"]), 4)
        # Full mode: five samples, 10000 spring substeps.
        out2 = self.workdir() / "full.json"
        r = _run(self.cli, ["bench", "--json=" + str(out2)], ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        full = json.loads(out2.read_text(encoding="utf-8"))
        self.assertEqual(full["results"][0]["samples"], 5)
        self.assertEqual(full["results"][19]["note"], "10000 substeps")

    def test_bench_errors(self) -> None:
        r = _run(self.cli, ["bench", "--json"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn("error: --json requires a value\n", r.stderr)
        r = _run(self.cli, ["bench", "--bogus"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn("error: unrecognized argument: --bogus\n", r.stderr)
        r = _run(self.cli, ["bench", "extra"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn("error: unexpected argument: extra\n", r.stderr)

    # -- fuzz ------------------------------------------------------------

    def test_fuzz_text_counts(self) -> None:
        r = _run(self.cli, ["fuzz", "--iterations", "12", "--seed", "1"], ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout,
            "lexer      OK       handled=   12 crashes=0\n"
            "parser     OK       handled=   12 crashes=0\n"
            "artifact   OK       handled=   12 crashes=0\n"
            "model      OK       handled=   50 crashes=0\n",
        )
        r = _run(self.cli, ["fuzz", "--iterations=0", "--seed=3"], ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            r.stdout,
            "lexer      OK       handled=    0 crashes=0\n"
            "parser     OK       handled=    0 crashes=0\n"
            "artifact   OK       handled=    0 crashes=0\n"
            "model      OK       handled=   50 crashes=0\n",
        )

    def test_fuzz_json_matches_python(self) -> None:
        out = self.workdir() / "deep" / "fuzz.json"
        r = _run(
            self.cli,
            ["fuzz", "--iterations", "25", "--seed", "7", "--json", str(out)],
            ROOT,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(
            [d["target"] for d in data], ["lexer", "parser", "artifact", "model"]
        )
        self.assertEqual([d["iterations"] for d in data], [25, 25, 25, 50])
        self.assertEqual([d["seed"] for d in data], [7, 8, 9, 10])
        self.assertEqual([d["handled"] for d in data], [25, 25, 25, 50])
        self.assertTrue(all(d["ok"] and d["crashes"] == [] for d in data))
        from peacock.fuzzing import run_all

        self.assertEqual(data, [rep.to_dict() for rep in run_all(25, 7)])

    def test_fuzz_errors(self) -> None:
        r = _run(self.cli, ["fuzz", "--iterations"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn("error: --iterations requires a value\n", r.stderr)
        r = _run(self.cli, ["fuzz", "--iterations=abc"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn(
            "error: argument --iterations: invalid int value: 'abc'\n", r.stderr
        )
        r = _run(self.cli, ["fuzz", "--bogus"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn("error: unrecognized argument: --bogus\n", r.stderr)
        r = _run(self.cli, ["fuzz", "extra"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn("error: unexpected argument: extra\n", r.stderr)

    # -- vyakarana --------------------------------------------------------
    def test_vyakarana_sutra(self) -> None:
        r = _run(self.cli, ["व्याकरण", "सूत्र", "1.1.1"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "1.1.1 वृद्धिरादैच्\n")
        r = _run(self.cli, ["व्याकरण", "सूत्र", "9.9.9"], self.workdir())
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stderr, "error: unknown Aṣṭādhyāyī sūtra '9.9.9'\n")

    def test_vyakarana_coverage(self) -> None:
        r = _run(self.cli, ["व्याकरण", "आच्छादन"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "sūtra texts: 3983")
        self.assertTrue(lines[1].startswith("executable rules: 20 (6.1.101,"))
        self.assertIn("executable 46", lines[2])
        self.assertIn("paribhasha 5 sapada 3688 tripadi 295", lines[2])

    def test_vyakarana_sandhi(self) -> None:
        r = _run(self.cli, ["व्याकरण", "संधि", "रामः", "अत्र"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "रामोऽत्र — 6.1.113 अतः रोरप्लुतादप्लुते\n")
        r = _run(self.cli, ["व्याकरण", "संधि", "रामः", "ख"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "रामस्ख — 8.3.34 विसर्जनीयस्य सः\n")

    def test_vyakarana_forms_and_errors(self) -> None:
        r = _run(self.cli, ["व्याकरण", "विभक्तिरूप", "राम", "प्रथमा", "एकवचनम्"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "रामः\n")
        r = _run(self.cli, ["व्याकरण", "विभक्तिरूप", "राम", "foo", "1"], self.workdir())
        self.assertEqual(r.returncode, 1)
        self.assertIn("अज्ञाता विभक्तिः 'foo'", r.stderr)
        r = _run(self.cli, ["व्याकरण", "प्रत्याहार", "अक्"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.split(), ["अ", "इ", "उ", "ऋ", "ऌ"])

    def test_vyakarana_rule_application(self) -> None:
        r = _run(self.cli, ["व्याकरण", "नियमप्रयोग", "रामः", "1.1.1,9.9.9"], self.workdir())
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("प्रारम्भः: रामः", r.stdout)
        self.assertIn("conflicts: [{'error': 'unknown rule 9.9.9'}]", r.stdout)

    def test_vyakarana_usage(self) -> None:
        r = _run(self.cli, ["--help"], self.workdir())
        self.assertIn("व्याकरण <operation>", r.stdout)
        self.assertNotIn("fuzz, व्याकरण", r.stdout)
        r = _run(self.cli, ["व्याकरण"], self.workdir())
        self.assertEqual(r.returncode, 2)

    def test_missing_backend_message(self) -> None:
        r = _run(self.cli, ["check", str(HELLO)], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("sankalak not found", r.stderr)

    # -- check ------------------------------------------------------------
    def test_check(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        args = self.backend_args() + ["check", str(HELLO)]
        r = _run(self.cli, args, ROOT)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("OK ", r.stdout)
        bad = self.workdir() / "bad.सूत्र"
        bad.write_text("कार्य मुख्य() -> एकक { स्थापय क = ; }\n", encoding="utf-8")
        r = _run(self.cli, self.backend_args() + ["check", str(bad)], ROOT)
        self.assertEqual(r.returncode, 1)
        r = _run(self.cli, self.backend_args() + ["check", "README.md"], ROOT)
        self.assertEqual(r.returncode, 2)
        self.assertIn("canonical PEACOCK source extension", r.stderr)

    # -- keygen ------------------------------------------------------------
    def test_keygen(self) -> None:
        d = self.workdir()
        key = d / "k.json"
        r = _run(self.cli, ["keygen", str(key)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(key.exists())
        if os.name == "posix":
            self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        doc = json.loads(key.read_text(encoding="utf-8"))
        self.assertEqual(doc["type"], "peacock-ed25519-v1")
        self.assertEqual(len(doc["public"]), 64)
        sys.path.insert(0, str(ROOT))
        from peacock.security.keyfile import load_keyfile

        loaded = load_keyfile(str(key), require_private=True)
        self.assertEqual(loaded["keyid"], doc["keyid"])
        r = _run(self.cli, ["keygen", str(key)], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("refusing to overwrite", r.stderr)

    # -- scaffolding parity with the Python driver --------------------------
    def _tree(self, base: Path) -> dict[str, str]:
        out = {}
        for p in sorted(base.rglob("*")):
            if p.is_file():
                out[str(p.relative_to(base))] = p.read_text(encoding="utf-8")
        return out

    def test_new_parity(self) -> None:
        d = self.workdir()
        r = _run(self.cli, ["new", "demo"], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        native = self._tree(d / "demo")
        py = d / "py"
        py.mkdir()
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        subprocess.run(
            [sys.executable, "-m", "peacock.cli", "new", "demo"],
            cwd=str(py), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, timeout=120, check=True,
        )
        self.assertEqual(native, self._tree(py / "demo"))

    def test_init_dot_parity(self) -> None:
        d = self.workdir()
        nat = d / "nat"; nat.mkdir()
        r = _run(self.cli, ["init"], nat)
        self.assertEqual(r.returncode, 0, r.stderr)
        native = self._tree(nat)
        py = d / "py"; py.mkdir()
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        subprocess.run(
            [sys.executable, "-m", "peacock.cli", "init"],
            cwd=str(py), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, timeout=120, check=True,
        )
        self.assertEqual(native, self._tree(py))

    # -- VM-backed commands ---------------------------------------------------
    def test_run_build_disasm(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "hi.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        a = self.backend_args()
        r = _run(self.cli, a + ["run", str(src)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("नमस्ते", r.stdout)
        r = _run(self.cli, a + ["run", str(src), "--capability", "bogus"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown grant(s): bogus; known Sanskrit grants: गणना, सञ्चय, दृश्य, सञ्जाल", r.stderr)
        r = _run(self.cli, a + ["build", str(src)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        pkb = d / "hi.pkb"
        self.assertTrue(pkb.exists() and pkb.stat().st_size > 0)
        r = _run(self.cli, a + ["run", str(pkb)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("नमस्ते", r.stdout)
        r = _run(self.cli, a + ["disasm", str(src)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PKB 1", r.stdout)
        r = _run(self.cli, a + ["disasm", str(pkb)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("PKB 1", r.stdout)

    # -- build --sign/--encrypt (slice 13) ----------------------------------
    def _fixed_keyfile(self, d: Path) -> Path:
        from peacock.security import ed25519
        from peacock.security.keyfile import keyid_for

        seed = bytes(range(32))
        public = ed25519.public_key(seed)
        doc = {
            "type": "peacock-ed25519-v1",
            "keyid": keyid_for(public),
            "public": public.hex(),
            "private": seed.hex(),
        }
        key = d / "test.key"
        key.write_text(json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
        key.chmod(0o600)
        return key

    def _run_env(self, binary, args, cwd, extra):
        env = dict(os.environ, **extra)
        return subprocess.run(
            [str(binary), *args], cwd=str(cwd), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120,
        )

    def _python_build(self, args, cwd, extra=None):
        env = dict(os.environ, PYTHONPATH=str(ROOT), **(extra or {}))
        return subprocess.run(
            [sys.executable, "-m", "peacock.cli", *args], cwd=str(cwd), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120,
        )

    def test_build_sign_encrypt_parity(self) -> None:
        d = self.workdir()
        src_text = 'प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n'
        nat = d / "nat"; nat.mkdir()
        py = d / "py"; py.mkdir()
        (nat / "hi.सूत्र").write_text(src_text, encoding="utf-8")
        (py / "hi.सूत्र").write_text(src_text, encoding="utf-8")
        key = self._fixed_keyfile(d)
        passphrase = {"PKPASS": "गुप्तवाक्यांशः १२३"}
        cases = [
            (["--sign", str(key)], {}),
            (["--encrypt", "--passphrase-env", "PKPASS"], passphrase),
            (["--sign", str(key), "--encrypt", "--passphrase-env", "PKPASS"], passphrase),
            (["--sign", str(key), "--no-opt"], {}),
        ]
        for extra_args, extra_env in cases:
            n = self._run_env(self.cli, ["build", "hi.सूत्र", *extra_args, "-o", "out.बीज"], nat, extra_env)
            self.assertEqual(n.returncode, 0, n.stderr)
            p = self._python_build(["build", "hi.सूत्र", *extra_args, "-o", "out.बीज"], py, extra_env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(n.stdout, p.stdout, extra_args)
            self.assertEqual((nat / "out.बीज").read_bytes(), (py / "out.बीज").read_bytes(), extra_args)

    def test_build_signed_artifact_loads_in_python(self) -> None:
        from peacock.runtime.artifact import image_from_bytes
        from peacock.security import ed25519

        d = self.workdir()
        src = d / "hi.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        key = self._fixed_keyfile(d)
        env = {"PKPASS": "गुप्तवाक्यांशः १२३"}
        r = self._run_env(
            self.cli,
            ["build", str(src), "--sign", str(key), "--encrypt", "--passphrase-env", "PKPASS", "-o", str(d / "sealed.बीज")],
            d, env,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        image = image_from_bytes(
            (d / "sealed.बीज").read_bytes(),
            passphrase="गुप्तवाक्यांशः १२३".encode("utf-8"),
            verify_public=ed25519.public_key(bytes(range(32))),
            require_signature=True,
        )
        self.assertEqual(image["module"], "नमस्ते")
        self.assertEqual(list(image["functions"]), ["main"])

    def test_build_crypto_errors(self) -> None:
        d = self.workdir()
        src = d / "hi.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        r = _run(self.cli, ["build", str(src), "--encrypt"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--encrypt requires --passphrase-env VAR", r.stderr)
        r = _run(self.cli, ["build", str(src), "--passphrase-env", "PKPASS"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--passphrase-env requires --encrypt", r.stderr)
        r = _run(self.cli, ["build", str(src), "--encrypt", "--passphrase-env", "PK_NOPE_VAR"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("environment variable 'PK_NOPE_VAR' is not set or empty", r.stderr)
        missing = d / "missing.key"
        r = _run(self.cli, ["build", str(src), "--sign", str(missing)], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn(f"cannot read keyfile {missing}: [Errno 2] No such file or directory: '{missing}'", r.stderr)
        r = _run(self.cli, ["build", str(src), "--sign"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--sign requires a value", r.stderr)

    def test_fmt_and_lint(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "f.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\nमुद्रय( "नमस्ते" );\n}\n', encoding="utf-8")
        a = self.backend_args()
        r = _run(self.cli, a + ["fmt", "--check", str(src)], d)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("would format:", r.stdout)
        r = _run(self.cli, a + ["lint", str(src)], d)
        self.assertEqual(r.returncode, 1)
        r = _run(self.cli, a + ["fmt", str(src)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("formatted:", r.stdout)
        r = _run(self.cli, a + ["fmt", str(src)], d)
        self.assertIn("ok:", r.stdout)
        r = _run(self.cli, a + ["lint", str(src)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("lint ok:", r.stdout)

    # -- run .बीज validation, --json, --report (slice 17) ----------------------
    def _other_keyfile(self, d: Path) -> Path:
        from peacock.security import ed25519
        from peacock.security.keyfile import keyid_for

        seed = bytes(range(32, 64))
        public = ed25519.public_key(seed)
        doc = {
            "type": "peacock-ed25519-v1",
            "keyid": keyid_for(public),
            "public": public.hex(),
            "private": seed.hex(),
        }
        key = d / "other.key"
        key.write_text(json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
        key.chmod(0o600)
        return key

    def test_run_beej_validation_parity(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "hi.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        key = self._fixed_keyfile(d)
        other = self._other_keyfile(d)
        sealed = d / "sealed.बीज"
        enc = d / "enc.बीज"
        env = {"PKPASS": "गुप्तवाक्यांशः १२३"}
        for out, extra in ((sealed, ["--sign", str(key)]), (enc, ["--encrypt", "--passphrase-env", "PKPASS"])):
            r = self._run_env(self.cli, ["build", str(src), *extra, "-o", str(out)], d, env)
            self.assertEqual(r.returncode, 0, r.stderr)

        def both(args, extra=None):
            nr = self._run_env(self.cli, self.backend_args() + ["run", *args], d, extra or {})
            pr = self._python_build(["run", *args], d, extra)
            self.assertEqual((nr.returncode, nr.stdout, nr.stderr), (pr.returncode, pr.stdout, pr.stderr), args)

        both([str(sealed), "--trust-root", str(other)])
        both([str(enc)])
        both([str(enc), "--passphrase-env", "PKPASS"], {"PKPASS": "wrong"})
        both([str(enc), "--passphrase-env", "PK_NOPE_VAR"])
        both([str(src), "--trust-root", str(key)])
        both([str(src), "--passphrase-env", "PKPASS"], env)
        both([str(sealed), "--trust-root", str(d / "missing.key")])
        junk = d / "junk.बीज"
        junk.write_bytes(b"not an artifact at all........")
        both([str(junk)])
        # valid artifacts execute natively with full parity
        both([str(sealed), "--trust-root", str(key)])
        both([str(enc), "--passphrase-env", "PKPASS"], env)


    def test_run_beej_execution(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "prog.सूत्र"
        src.write_text(
            'प्रकरण परीक्षणम्\n\n'
            'कार्य द्विगुणम्(संख्या: पूर्णाङ्क) -> पूर्णाङ्क {\n'
            '    यदि संख्या < ० {\n'
            '        क्षिप "ऋणात्मकः";\n'
            '    }\n'
            '    प्रत्यानय संख्या * २;\n'
            '}\n\n'
            'कार्य मुख्य() -> एकक {\n'
            '    स्थापय परिवर्तनीय योग = ०;\n'
            '    प्रति अंश मध्ये ०..५ {\n'
            '        योग = योग + द्विगुणम्(अंश);\n'
            '    }\n'
            '    मुद्रय("योग: " + पाठ्यीकरण(योग));\n'
            '    यत्न {\n'
            '        स्थापय दोषः = द्विगुणम्(-१);\n'
            '    } गृह्ण (द) {\n'
            '        मुद्रय("पकड्यम्: " + द);\n'
            '    }\n'
            '}\n',
            encoding="utf-8",
        )
        art = d / "prog.बीज"
        r = self._python_build(["build", str(src), "-o", str(art)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        nr = _run(self.cli, self.backend_args() + ["run", str(art)], d)
        pr = self._python_build(["run", str(art)], d)
        self.assertEqual((nr.returncode, nr.stdout, nr.stderr), (pr.returncode, pr.stdout, pr.stderr))
        self.assertEqual(nr.stdout, "योग: 20\nपकड्यम्: ऋणात्मकः\n")
        # the temporary PKB is removed after the run
        self.assertFalse((d / ".pkcli-बीज.pkb").exists())
        # --json envelope over a .बीज artifact
        nr = _run(self.cli, self.backend_args() + ["run", "--json", str(art)], d)
        self.assertEqual(nr.returncode, 0, nr.stderr)
        payload = json.loads(nr.stdout)
        self.assertEqual(payload["ok"], True)
        self.assertEqual(payload["output"], "योग: 20\nपकड्यम्: ऋणात्मकः\n")
        # tampered container: identical integrity failure on both carriers
        raw = bytearray(art.read_bytes())
        raw[-1] ^= 1
        bad = d / "bad.बीज"
        bad.write_bytes(bytes(raw))
        nr = _run(self.cli, self.backend_args() + ["run", str(bad)], d)
        pr = self._python_build(["run", str(bad)], d)
        self.assertEqual((nr.returncode, nr.stdout, nr.stderr), (pr.returncode, pr.stdout, pr.stderr))
        self.assertEqual(nr.returncode, 3)
        self.assertFalse((d / ".pkcli-बीज.pkb").exists())
        # train requires a .सूत्र source on both carriers
        nr = _run(self.cli, self.backend_args() + ["train", str(art)], d)
        pr = self._python_build(["train", str(art)], d)
        self.assertEqual((nr.returncode, nr.stdout, nr.stderr), (pr.returncode, pr.stdout, pr.stderr))
        self.assertEqual(nr.returncode, 2)

    def test_run_beej_portable_embedding(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "prog.सूत्र"
        src.write_text(
            'प्रकरण परीक्षणम्\n\n'
            'उपयोग रङ्ग\nउपयोग गति\nउपयोग व्याकरण\n\n'
            'कार्य मुख्य() -> एकक {\n'
            '    स्थापय वर्णः = रङ्ग.षोडशात्("#3366cc");\n'
            '    मुद्रय("वर्ण: " + रङ्ग.शैलीपाठ्य(वर्णः));\n'
            '    स्थापय विस्तृतवर्णः = रङ्ग.ओकएलसीएच(०.७, ०.५, ३०.०);\n'
            '    मुद्रय("सीमा: " + रङ्ग.शैलीपाठ्य(रङ्ग.वर्णक्षेत्रीकरण(विस्तृतवर्णः)));\n'
            '    मुद्रय("गतिः: " + पाठ्यीकरण(गति.गतिशैली("आरम्भान्तत्रिघात", ०.५)));\n'
            '    मुद्रय("संधिः: " + व्याकरण.संधि("राम", "ईशः"));\n'
            '}\n',
            encoding="utf-8",
        )
        art = d / "prog.बीज"
        r = self._python_build(["build", str(src), "-o", str(art)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        nr = _run(self.cli, self.backend_args() + ["run", str(art)], d)
        pr = self._python_build(["run", str(art)], d)
        self.assertEqual((nr.returncode, nr.stdout, nr.stderr), (pr.returncode, pr.stdout, pr.stderr))
        self.assertEqual(nr.stdout, "वर्ण: rgb(51 102 204)\nसीमा: rgb(255 101 81)\nगतिः: 0.5\nसंधिः: रामेशः\n")
        # embedding agrees with the native source run of the same program
        sr = _run(self.cli, self.backend_args() + ["run", str(src)], d)
        self.assertEqual((sr.returncode, sr.stdout), (nr.returncode, nr.stdout))
        # stub temporaries are cleaned up
        for litter in (".pkcli-बीज.pkb", ".pkcli-बीजपुस्तकालय.सूत्र", ".pkcli-बीजपुस्तकालय.pkb"):
            self.assertFalse((d / litter).exists(), litter)

    def test_run_beej_tensor_embedding(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "tprog.सूत्र"
        src.write_text(
            'प्रकरण परीक्षणम्\n\n'
            'उपयोग तन्त्रजाल\n\n'
            'कार्य मुख्य() -> एकक {\n'
            '    अधिकार गणना;\n'
            '    स्थापय क = आयामीकरण([[१.०, २.०], [३.०, ४.०]]);\n'
            '    स्थापय ख = आयामीकरण([[०.५], [१.५]]);\n'
            '    मुद्रय("गुणनम्: " + पाठ्यीकरण(क.आव्यूहगुणन(ख)));\n'
            '    मुद्रय("आकृतिः: " + पाठ्यीकरण(क.आकृति));\n'
            '    मुद्रय("कोमलम्: " + पाठ्यीकरण(आयामीकरण([[१.०, २.०, ३.०]]).कोमलाधिकतम()));\n'
            '    स्थापय व = तन्त्रजाल.प्राचल([[१.०, २.०], [३.०, ४.०]]);\n'
            '    स्थापय हानिः = तन्त्रजाल.माध्यवर्गदोष(व.आव्यूहगुणन(ख), आयामीकरण([[४.०], [७.०]]));\n'
            '    मुद्रय("हानिः: " + पाठ्यीकरण(हानिः.अवयव()));\n'
            '    हानिः.पश्चप्रसार();\n'
            '    मुद्रय("अवकलः: " + पाठ्यीकरण(व.अवकल));\n'
            '    स्थापय अन्तरम् = क - आयामीकरण([[१.०, २.०], [३.०, ४.०]]);\n'
            '    मुद्रय("शून्यम्: " + पाठ्यीकरण(अन्तरम्));\n'
            '    मुद्रय("द्विगुणम्: " + पाठ्यीकरण(ख * २.०));\n'
            '    मुद्रय("व्यस्तम्: " + पाठ्यीकरण(२.० * ख));\n'
            '    मुद्रय("योगः: " + पाठ्यीकरण(ख + ख));\n'
            '    मुद्रय("अधिकतमम्: " + पाठ्यीकरण(तन्त्रजाल.अधिकतमनिरपेक्षान्तर(व.अवकल, आयामीकरण([[२.१, ०.३], [२.७, ०.६]]))));\n'
            '}\n',
            encoding="utf-8",
        )
        art = d / "tprog.बीज"
        r = self._python_build(["build", str(src), "-o", str(art)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        nr = _run(self.cli, self.backend_args() + ["run", str(art)], d)
        self.assertEqual(nr.returncode, 0, nr.stderr)
        expected = (
            "गुणनम्: आयाम(दशमलव[2, 1], [[3.5], [7.5]])\n"
            "आकृतिः: [2, 2]\n"
            "कोमलम्: आयाम(दशमलव[1, 3], [[0.09003057317038046, 0.24472847105479764, 0.6652409557748218]])\n"
        )
        for line in expected.splitlines():
            self.assertIn(line, nr.stdout)
        self.assertIn("हानिः: 0.25\n", nr.stdout)
        self.assertIn("अवकलः: [[-0.25, -0.75], [0.25, 0.75]]\n", nr.stdout)
        self.assertIn("शून्यम्: आयाम(दशमलव[2, 2], [[0.0, 0.0], [0.0, 0.0]])\n", nr.stdout)
        self.assertIn("द्विगुणम्: आयाम(दशमलव[2, 1], [[1.0], [3.0]])\n", nr.stdout)
        self.assertIn("व्यस्तम्: आयाम(दशमलव[2, 1], [[1.0], [3.0]])\n", nr.stdout)
        self.assertIn("योगः: आयाम(दशमलव[2, 1], [[1.0], [3.0]])\n", nr.stdout)
        self.assertIn("अधिकतमम्: 2.45\n", nr.stdout)
        for litter in (".pkcli-बीज.pkb", ".pkcli-बीजपुस्तकालय.सूत्र", ".pkcli-बीजपुस्तकालय.pkb"):
            self.assertFalse((d / litter).exists(), litter)

    def test_run_beej_model_embedding(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "mprog.सूत्र"
        src.write_text(
            'प्रकरण विषमयोगः\n\n'
            'उपयोग तन्त्रजाल\n\n'
            'प्रतिमान विषमयोगजालम् {\n'
            '    निवेश क्ष: आयाम<दशमलव३२, [२]>\n'
            '    निर्गम य: आयाम<दशमलव३२, [२]>\n'
            '    क्रम {\n'
            '        सघन(एककानि: ८, सक्रियण: धनाङ्क)\n'
            '        सघन(एककानि: २)\n'
            '    }\n'
            '}\n\n'
            'अभ्यास विषमयोगाभ्यासः {\n'
            '    उद्देश्य: "अन्तरएन्ट्रॉपी"\n'
            '    अनुकूलक: "आदम"\n'
            '    आवृत्ति: ४००\n'
            '    अधिगमदर: ०.०५\n'
            '    समूहमान: ४\n'
            '    बीज: ७\n'
            '}\n\n'
            'कार्य मुख्य() -> एकक {\n'
            '    अधिकार गणना;\n'
            '    स्थापय दत्त = तन्त्रजाल.असमानयोग();\n'
            '    स्थापय जालम् = विषमयोगजालम्.प्रारम्भ(बीज: ७);\n'
            '    स्थापय हानयः = विषमयोगाभ्यासः.चलाय(जालम्, दत्त);\n'
            '    स्थापय शुद्धता = विषमयोगाभ्यासः.मूल्याङ्कय(जालम्, दत्त);\n'
            '    मुद्रय("epochs: " + पाठ्यीकरण(दैर्घ्य(हानयः)));\n'
            '    मुद्रय("final loss: " + पाठ्यीकरण(तन्त्रजाल.दोष(जालम्, दत्त, दोष: "अन्तरएन्ट्रॉपी")));\n'
            '    मुद्रय("accuracy: " + पाठ्यीकरण(शुद्धता));\n'
            '}\n',
            encoding="utf-8",
        )
        art = d / "mprog.बीज"
        r = self._python_build(["build", str(src), "-o", str(art)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        nr = _run(self.cli, self.backend_args() + ["run", str(art)], d)
        self.assertEqual(nr.returncode, 0, nr.stderr)
        self.assertIn("epochs: 400\n", nr.stdout)
        self.assertTrue(any(line.startswith("final loss: ") for line in nr.stdout.splitlines()))
        self.assertIn("accuracy: 1.0\n", nr.stdout)
        for litter in (".pkcli-बीज.pkb", ".pkcli-बीजपुस्तकालय.सूत्र", ".pkcli-बीजपुस्तकालय.pkb"):
            self.assertFalse((d / litter).exists(), litter)

    def test_run_json_and_report(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "hi.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    अधिकार सञ्चय;\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        a = self.backend_args()
        r = _run(self.cli, a + ["run", str(src), "--json", "--capability", "सञ्चय,गणना"], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        payload = json.loads(r.stdout)
        self.assertEqual(payload["ok"], True)
        self.assertEqual(payload["output"], "नमस्ते\n")
        self.assertEqual(payload["grants"], ["compute", "fs"])
        self.assertEqual(payload["frames_presented"], 0)
        self.assertEqual(payload["ui_presented"], 0)
        self.assertEqual(payload["steps"], 0)
        self.assertEqual(payload["compiler"], {})
        r = _run(self.cli, a + ["run", str(src), "--report", str(d / "rep.json")], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("नमस्ते", r.stdout)
        self.assertIn("warning: --report requested but the program produced no training report", r.stderr)
        self.assertFalse((d / "rep.json").exists())

    def test_run_flag_validation(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "hi.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        a = self.backend_args()
        r = _run(self.cli, a + ["run", str(src), "--present", "x", "--serve", "8000"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--present, --serve, --ui-serve and --window are mutually exclusive; choose one backend", r.stderr)
        r = _run(self.cli, a + ["run", str(src), "--llm-url", "http://x"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--llm-url and --llm-model must be supplied together", r.stderr)
        r = _run(self.cli, a + ["run", str(src), "--llm-key-env", "PK_NOPE_VAR"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("--llm-key-env requires --llm-url and --llm-model", r.stderr)
        r = _run(self.cli, a + ["run", str(src), "--llm-url", "http://x", "--llm-model", "m", "--llm-key-env", "PK_NOPE_VAR"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("LLM key environment variable 'PK_NOPE_VAR' is not set", r.stderr)
        r = _run(self.cli, ["--listen"] + a + ["run", str(src), "--serve", "abc"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("invalid --serve value: 'abc'", r.stderr)
        r = _run(self.cli, ["--listen"] + a + ["run", str(src), "--serve", "99999"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("cannot serve on 127.0.0.1:99999: bind(): port must be 0-65535", r.stderr)
        r = _run(self.cli, a + ["run", str(src), "--llm-url", "ftp://x/v1", "--llm-model", "m"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("LLM base URL must be an http(s) URL without userinfo", r.stderr)
        r = _run(self.cli, a + ["run", str(src), "--llm-url", "http://example.com/v1", "--llm-model", "m"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("plain HTTP LLM endpoints are limited to loopback; use HTTPS remotely", r.stderr)

    # -- run --present static web backend (slice 18) ---------------------------
    def test_run_present_static_web(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        a = self.backend_args()
        # zero presented frames: only manifest.json (frames: []), like Python
        hello = d / "hi.सूत्र"
        hello.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        ndir, pdir = d / "npres", d / "ppres"
        r = _run(self.cli, a + ["run", str(hello), "--capability", "दृश्य", "--present", str(ndir)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self._python_build(["run", str(hello), "--present", str(pdir)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((ndir / "manifest.json").read_bytes(), (pdir / "manifest.json").read_bytes())
        self.assertTrue((ndir / "frames").is_dir())
        self.assertFalse((ndir / "index.html").exists())
        # two presented frames: manifest + index byte-identical; PNG bytes
        # are the VM encoder's and differ from the carrier's (documented)
        pres = d / "pres.सूत्र"
        pres.write_text(
            'प्रकरण प्रस्तुतिपरीक्षणम्\n\nउपयोग रङ्ग\nउपयोग चित्र\n\nकार्य मुख्य() -> एकक {\n'
            '    अधिकार दृश्य;\n'
            '    स्थापय पट = चित्र.चित्रपट्ट(६४, ४८);\n'
            '    चित्र.पूरय(पट, रङ्ग.ओकएलसीएच(०.५, ०.१, २५०.०));\n'
            '    चित्र.प्रदर्शय(पट);\n'
            '    चित्र.वृत्त(पट, ३२.०, २४.०, १०.०, रङ्ग.ओकएलसीएच(०.८, ०.१, ३०.०));\n'
            '    चित्र.प्रदर्शय(पट);\n}\n',
            encoding="utf-8",
        )
        ndir, pdir = d / "npres2", d / "ppres2"
        r = _run(self.cli, a + ["run", str(pres), "--capability", "दृश्य", "--present", str(ndir)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self._python_build(["run", str(pres), "--grant", "दृश्य", "--present", str(pdir)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((ndir / "manifest.json").read_bytes(), (pdir / "manifest.json").read_bytes())
        self.assertEqual((ndir / "index.html").read_bytes(), (pdir / "index.html").read_bytes())
        for name in ("frame_0000.png", "frame_0001.png", "latest.png"):
            self.assertTrue((ndir / "frames" / name).is_file() if name != "latest.png" else (ndir / name).is_file(), name)
        self.assertEqual((ndir / "latest.png").read_bytes(), (ndir / "frames" / "frame_0001.png").read_bytes())
        # a saved (not presented) frame still yields an empty manifest
        save = d / "save.सूत्र"
        save.write_text(
            'प्रकरण रक्षणम्\n\nउपयोग रङ्ग\nउपयोग चित्र\n\nकार्य मुख्य() -> एकक {\n'
            '    अधिकार सञ्चय;\n'
            '    स्थापय पट = चित्र.चित्रपट्ट(१६, १२);\n'
            '    चित्र.पूरय(पट, रङ्ग.ओकएलसीएच(०.५, ०.१, २५०.०));\n'
            '    चित्र.रक्ष(पट, "saved.png");\n}\n',
            encoding="utf-8",
        )
        ndir = d / "npres3"
        r = _run(self.cli, a + ["run", str(save), "--capability", "दृश्य", "--present", str(ndir)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('"frames": []', (ndir / "manifest.json").read_text(encoding="utf-8"))
        # linger validation matches the carrier's float parse rejection
        r = _run(self.cli, a + ["run", str(hello), "--present", str(d / "npres4"), "--linger", "abc"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("invalid --linger value: 'abc'", r.stderr)

    # -- run --serve/--ui-serve/--window backends (slice 18b) ----------------
    def _free_port(self) -> int:
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        return port

    def _http_get(self, port: int, path: str, timeout: float = 30.0):
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
                    return resp.status, resp.read()
            except urllib.error.HTTPError as exc:
                return exc.code, exc.read()
            except OSError as exc:
                last = exc
                time.sleep(0.2)
        raise AssertionError(f"GET {path} never answered: {last}")

    def _http_post_event(self, port: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/event", data=body,
            headers={"Content-Type": "application/json"}, method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read()

    def _spawn_server(self, args, cwd):
        return subprocess.Popen(
            [str(self.cli), "--listen", *self.backend_args(), *args],
            cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )

    def test_run_serve_backend(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        pres = d / "pres.सूत्र"
        pres.write_text(
            'प्रकरण प्रस्तुतिपरीक्षणम्\n\nउपयोग रङ्ग\nउपयोग चित्र\n\nकार्य मुख्य() -> एकक {\n'
            '    अधिकार दृश्य;\n'
            '    स्थापय पट = चित्र.चित्रपट्ट(६४, ४८);\n'
            '    चित्र.पूरय(पट, रङ्ग.ओकएलसीएच(०.५, ०.१, २५०.०));\n'
            '    चित्र.प्रदर्शय(पट);\n'
            '    चित्र.वृत्त(पट, ३२.०, २४.०, १०.०, रङ्ग.ओकएलसीएच(०.८, ०.१, ३०.०));\n'
            '    चित्र.प्रदर्शय(पट);\n'
            '    मुद्रय("presented 2 frames");\n}\n',
            encoding="utf-8",
        )
        # presented frames: manifest/frame/page routes follow the carrier
        port = self._free_port()
        proc = self._spawn_server(
            ["run", str(pres), "--capability", "दृश्य", "--serve", str(port), "--linger", "6"], d)
        try:
            status, body = self._http_get(port, "/healthz")
            self.assertEqual((status, body), (200, b"ok\n"))
            deadline = time.time() + 30
            manifest = None
            while time.time() < deadline:
                status, body = self._http_get(port, "/manifest.json", timeout=5)
                manifest = json.loads(body)
                if manifest["frames_presented"] >= 2:
                    break
                time.sleep(0.3)
            self.assertEqual(manifest["format"], "peacock-server-frame")
            self.assertEqual(manifest["frames_presented"], 2)
            self.assertEqual(manifest["latest"], {"sequence": 1, "width": 64, "height": 48})
            status, body = self._http_get(port, "/frame.png")
            self.assertEqual(status, 200)
            # the native transport expands frame bytes to UTF-8 text; the
            # unexpanded payload is the VM encoder's PNG
            raw = bytes(ord(ch) for ch in body.decode("utf-8"))
            self.assertEqual(raw[:8], b"\x89PNG\r\n\x1a\n")
            status, body = self._http_get(port, "/")
            self.assertEqual(status, 200)
            self.assertIn(b"latest.png", body)
            status, body = self._http_get(port, "/nope")
            self.assertEqual((status, body), (404, b"not found\n"))
        finally:
            # let the linger expire so the driver's buffered stdout flushes
            out, _err = proc.communicate(timeout=60)
        self.assertIn("presented 2 frames", out)
        # no frames ever: pre-frame routes answer like the carrier
        hello = d / "hi.सूत्र"
        hello.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        port = self._free_port()
        proc = self._spawn_server(
            ["run", str(hello), "--capability", "दृश्य", "--serve", str(port), "--linger", "8"], d)
        try:
            status, body = self._http_get(port, "/")
            self.assertEqual((status, body), (503, b"no frame presented yet\n"))
            status, body = self._http_get(port, "/frame.png")
            self.assertEqual((status, body), (404, b"no frame presented yet\n"))
            status, body = self._http_get(port, "/manifest.json")
            self.assertIsNone(json.loads(body)["latest"])
        finally:
            proc.communicate(timeout=60)

    def test_run_ui_serve_backend(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        ui = d / "ui.सूत्र"
        ui.write_text(
            'प्रकरण उइपरीक्षणम्\n\nउपयोग रङ्ग\nउपयोग दृश्य\n\nकार्य मुख्य() -> एकक {\n'
            '    अधिकार दृश्य;\n'
            '    स्थापय पृष्ठ = रङ्ग.षोडशात्("#fff5f6");\n'
            '    स्थापय अग्र = रङ्ग.षोडशात्("#48202a");\n'
            '    स्थापय श्वेत = रङ्ग.षोडशात्("#ffffff");\n'
            '    स्थापय प्रभा = रङ्ग.षोडशात्("#b42340");\n'
            '    स्थापय रचना = दृश्य.सृज("उइ परीक्षण", ३६०, २४०, पृष्ठ);\n'
            '    स्थापय पटल = दृश्य.पटल(रचना, ०, १०.०, १०.०, ३४०.०, २२०.०, पृष्ठ);\n'
            '    स्थापय पाठ्य = दृश्य.पाठ्य(रचना, पटल, "क्लिक: ०", २०.०, १५.०, ३००.०, ६४.०, अग्र, २६.०);\n'
            '    स्थापय नोदक = दृश्य.नोदक(रचना, पटल, "एकं योजयतु", २०.०, ९५.०, २२०.०, ५६.०, प्रभा, श्वेत);\n'
            '    दृश्य.बन्धन(रचना, नोदक, "स्पर्श", "वृद्धि");\n'
            '    दृश्य.प्रदर्शय(रचना);\n'
            '    स्थापय परिवर्तनीय क = ०;\n'
            '    यावत् क < ३०००००० { क += १; }\n'
            '    मुद्रय("UI done");\n}\n',
            encoding="utf-8",
        )
        port = self._free_port()
        proc = self._spawn_server(
            ["run", str(ui), "--capability", "दृश्य", "--ui-serve", str(port), "--linger", "3"], d)
        try:
            status, body = self._http_get(port, "/")
            self.assertEqual(status, 200)
            self.assertIn(b'data-node="3"', body)
            status, body = self._http_get(port, "/healthz")
            health = json.loads(body)
            self.assertTrue(health["ok"])
            self.assertGreaterEqual(health["revision"], 1)
            self.assertEqual(health["pending"], 0)
            status, body = self._http_post_event(port, {"kind": "click", "node": 3, "x": 50, "y": 60})
            self.assertEqual(status, 202)
            self.assertEqual(json.loads(body), {"ok": True, "id": 1})
            status, body = self._http_post_event(port, {"kind": "click", "node": 9})
            self.assertEqual(status, 400)
            self.assertIn("unknown UI node 9", body.decode("utf-8"))
            status, body = self._http_post_event(port, {"kind": "bogus"})
            self.assertEqual(status, 400)
            self.assertIn("unsupported UI event kind", body.decode("utf-8"))
        finally:
            proc.terminate()
            proc.wait(timeout=30)

    def test_run_window_and_grant_matrix(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        a = self.backend_args()
        pres = d / "pres.सूत्र"
        pres.write_text(
            'प्रकरण प्रस्तुतिपरीक्षणम्\n\nउपयोग रङ्ग\nउपयोग चित्र\n\nकार्य मुख्य() -> एकक {\n'
            '    अधिकार दृश्य;\n'
            '    स्थापय पट = चित्र.चित्रपट्ट(६४, ४८);\n'
            '    चित्र.पूरय(पट, रङ्ग.ओकएलसीएच(०.५, ०.१, २५०.०));\n'
            '    चित्र.प्रदर्शय(पट);\n}\n',
            encoding="utf-8",
        )
        banner = "native X11 window will open on first दृश्य.प्रदर्शय"
        r = _run(self.cli, a + ["run", str(pres), "--window"], d)
        self.assertEqual(r.returncode, 3)
        self.assertIn(banner, r.stderr)
        self.assertIn("PE4001: host has not granted capability 'दृश्य' required by native function 'चित्र.प्रदर्शय'", r.stderr)
        r = _run(self.cli, a + ["run", str(pres), "--capability", "दृश्य", "--window"], d)
        self.assertEqual(r.returncode, 3)
        self.assertIn("PE4006: no presentation backend is attached; run with --present DIR or attach one from an embedding host", r.stderr)
        # grantless --present: backend constructed but PE4001 at first frame
        pdir = d / "grantless"
        r = _run(self.cli, a + ["run", str(pres), "--present", str(pdir)], d)
        self.assertEqual(r.returncode, 3)
        self.assertIn("PE4001: host has not granted capability 'दृश्य'", r.stderr)
        self.assertIn('"frames": []', (pdir / "manifest.json").read_text(encoding="utf-8"))
        self.assertFalse((pdir / "index.html").exists())
        # grantless --serve: banner, then PE4001 at the first frame
        r = _run(self.cli, ["--listen"] + a + ["run", str(pres), "--serve", "0"], d)
        self.assertEqual(r.returncode, 3)
        self.assertIn("serving at http://127.0.0.1:", r.stderr)
        self.assertIn("PE4001: host has not granted capability 'दृश्य'", r.stderr)
        # serve on a held port fails like the carrier's OSError text
        held = socket.socket()
        held.bind(("127.0.0.1", 0))
        held.listen(1)
        try:
            r = _run(self.cli, ["--listen"] + a + ["run", str(pres), "--serve", str(held.getsockname()[1])], d)
        finally:
            held.close()
        self.assertEqual(r.returncode, 2)
        self.assertIn("[Errno 98] Address already in use", r.stderr)
        if os.environ.get("DISPLAY"):
            self.skipTest("DISPLAY present: window would open")
        ui = d / "ui.सूत्र"
        ui.write_text(
            'प्रकरण उइपरीक्षणम्\n\nउपयोग रङ्ग\nउपयोग दृश्य\n\nकार्य मुख्य() -> एकक {\n'
            '    अधिकार दृश्य;\n'
            '    स्थापय पृष्ठ = रङ्ग.षोडशात्("#fff5f6");\n'
            '    स्थापय रचना = दृश्य.सृज("उइ परीक्षण", ३६०, २४०, पृष्ठ);\n'
            '    स्थापय पटल = दृश्य.पटल(रचना, ०, १०.०, १०.०, ३४०.०, २२०.०, पृष्ठ);\n'
            '    दृश्य.प्रदर्शय(रचना);\n}\n',
            encoding="utf-8",
        )
        r = _run(self.cli, a + ["run", str(ui), "--capability", "दृश्य", "--window"], d)
        self.assertEqual(r.returncode, 3)
        self.assertIn("PE5003: interactive UI backend failed: native windows require a working X11 DISPLAY; no display could be opened", r.stderr)


    # -- bin/peacock shim (slice 16) -------------------------------------------
    def test_bin_peacock_grant_spelling(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "h.सूत्र"
        src.write_text('प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    अधिकार सञ्चय;\n    मुद्रय("नमस्ते");\n}\n', encoding="utf-8")
        shim = ROOT / "bin" / "peacock"
        r = _run(shim, ["run", str(src), "--grant", "सञ्चय"], d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("नमस्ते", r.stdout)
        r = _run(shim, ["run", str(src), "--grant=bogus"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("unknown grant(s): bogus", r.stderr)

    # -- formatter unification (slice 15) --------------------------------------
    def test_fmt_braces_in_strings_and_comments(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        src = d / "b.सूत्र"
        src.write_text(
            'प्रकरण परीक्षणम्\n\nकार्य मुख्य() -> एकक {\nमुद्रय("{");\nमुद्रय("}");\n        मुद्रय("साधारणम्");\n// टिप्पणी } {\n}\n',
            encoding="utf-8",
        )
        a = self.backend_args()
        r = _run(self.cli, a + ["fmt", str(src)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            src.read_text(encoding="utf-8"),
            'प्रकरण परीक्षणम्\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("{");\n    मुद्रय("}");\n    मुद्रय("साधारणम्");\n    // टिप्पणी } {\n}\n',
        )
        # idempotent: a second run reports ok and changes nothing
        r = _run(self.cli, a + ["fmt", str(src)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("ok:", r.stdout)

    # -- lint --json (slice 14) ----------------------------------------------
    def test_lint_json_parity(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        cases = {
            "clean": 'प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n',
            "messy": 'प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\nमुद्रय( "नमस्ते" );\n}\n',
            "warn": 'प्रकरण परीक्षणम्\n\nकार्य मुख्य() -> एकक {\n    स्थापय क = १;\n    मुद्रय("अस्ति");\n}\n',
            "typeerr": 'प्रकरण परीक्षणम्\n\nकार्य मुख्य() -> एकक {\n    स्थापय क = १ + "क";\n    मुद्रय(पाठ्यीकरण(क));\n}\n',
        }
        for name, text in cases.items():
            src = d / f"{name}.सूत्र"
            src.write_text(text, encoding="utf-8")
            a = self.backend_args()
            nat = _run(self.cli, a + ["lint", "--json", str(src)], d)
            py = self._python_cli(["lint", "--json", str(src)], d)
            self.assertEqual(nat.returncode, py.returncode, (name, nat.stderr, py.stderr))
            npayload = json.loads(nat.stdout)
            ppayload = json.loads(py.stdout)
            self.assertEqual(npayload["check_ok"], ppayload["check_ok"], name)
            self.assertEqual(npayload["diagnostics"], ppayload["diagnostics"], name)
            self.assertEqual(nat.stdout.endswith("\n"), py.stdout.endswith("\n"), name)
            if name != "typeerr":
                # fmt_ok follows the mayura formatter natively; the
                # Python formatter disagrees on the type-error source
                # (formatter unification is a later slice).
                self.assertEqual(npayload["fmt_ok"], ppayload["fmt_ok"], name)
                self.assertEqual(nat.stdout, py.stdout, name)

    def test_lint_json_errors(self) -> None:
        r = _run(self.cli, ["lint", "--json"], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("lint requires a .सूत्र file", r.stderr)
        r = _run(self.cli, ["lint", "--json", "missing.सूत्र"], self.workdir())
        self.assertEqual(r.returncode, 2)
        self.assertIn("[Errno 2] No such file or directory", r.stderr)
        self.assertEqual(r.stdout, "")

    # -- colour parity with the Python driver -------------------------------
    def _python_cli(self, args: list[str], cwd: Path) -> subprocess.CompletedProcess:
        env = dict(os.environ, PYTHONPATH=str(ROOT))
        return subprocess.run(
            [sys.executable, "-m", "peacock.cli", *args],
            cwd=str(cwd), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, timeout=120,
        )

    def test_colour_parity(self) -> None:
        d = self.workdir()
        cases = [
            ["#ff0000"], ["#ff0000", "--to", "oklab"], ["#ff0000", "--to", "xyz"],
            ["#336699", "--to", "oklab"], ["#ff000080"], ["#0f08"], ["#abc"],
            ["#00ff00", "--to", "oklab"], ["#123456", "--to", "xyz"],
            ["red"], ["#zzzzzz"], ["#12"], ["#ff0000", "--to", "lab"],
        ]
        for case in cases:
            py = self._python_cli(["colour", *case], d)
            nat = _run(self.cli, ["colour", *case], d)
            self.assertEqual(nat.returncode, py.returncode, (case, nat.stderr))
            self.assertEqual(nat.stdout, py.stdout, case)
            self.assertEqual(nat.stderr, py.stderr, case)

    # -- package / install / update parity ----------------------------------
    def _demo_project(self, base: Path) -> Path:
        proj = base / "demo"
        (proj / "sub").mkdir(parents=True)
        (proj / "peacock.toml").write_text(
            '[package]\nname = "demo"\nversion = "1.2.3"\n\n[dependencies]\nfoo = "0.1"\n',
            encoding="utf-8",
        )
        (proj / "main.सूत्र").write_text(
            'प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("x");\n}\n', encoding="utf-8",
        )
        (proj / "sub" / "उप.सूत्र").write_text(
            'प्रकरण उप\n\nकार्य उपकार्यम्() -> एकक {\n    मुद्रय("u");\n}\n\nकार्य मुख्य() -> एकक {\n    उपकार्यम्();\n}\n',
            encoding="utf-8",
        )
        return proj

    def test_package_parity(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        proj = self._demo_project(d)
        a = self.backend_args()
        py = self._python_cli(["package", str(proj)], d)
        nat = _run(self.cli, a + ["package", str(proj)], d)
        self.assertEqual(py.returncode, 0, py.stderr)
        self.assertEqual(nat.returncode, 0, nat.stderr)
        self.assertEqual(nat.stdout, py.stdout)
        # --out writes the identical manifest file (paths differ by dir name).
        pyout = d / "pyout"; natout = d / "natout"
        self._python_cli(["package", str(proj), "--out", str(pyout)], d)
        r = _run(self.cli, a + ["package", str(proj), "--out", str(natout)], d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(
            (pyout / "demo-1.2.3.json").read_bytes(),
            (natout / "demo-1.2.3.json").read_bytes(),
        )

    def test_install_update_parity(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        proj = self._demo_project(d)
        a = self.backend_args()
        pyhost = d / "pyhost"; pyhost.mkdir()
        nathost = d / "nathost"; nathost.mkdir()
        py = self._python_cli(["install", str(proj), "--project-dir", str(pyhost)], d)
        nat = _run(self.cli, a + ["install", str(proj), "--project-dir", str(nathost)], d)
        self.assertEqual(py.returncode, 0, py.stderr)
        self.assertEqual(nat.returncode, 0, nat.stderr)
        self.assertEqual(
            nat.stdout.replace(str(nathost), "HOST"),
            py.stdout.replace(str(pyhost), "HOST"),
        )
        self.assertEqual(self._tree(pyhost), self._tree(nathost))
        # update with no path lists installed modules.
        py = self._python_cli(["update", "--project-dir", str(pyhost)], d)
        nat = _run(self.cli, ["update", "--project-dir", str(nathost)], d)
        self.assertEqual(sorted(nat.stdout.splitlines()), sorted(py.stdout.splitlines()))
        # fingerprint mismatch: manifest outside its project dir.
        man = d / "elsewhere.json"
        man.write_text(
            (d / "pyhost" / "peacock_modules" / "demo" / "peacock.install.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        py = self._python_cli(["install", str(man), "--project-dir", str(pyhost)], d)
        nat = _run(self.cli, ["install", str(man), "--project-dir", str(nathost)], d)
        self.assertEqual(py.returncode, 1)
        self.assertEqual(nat.returncode, 1)
        self.assertEqual(nat.stderr, py.stderr)

    def test_package_errors(self) -> None:
        if not self.have_backends:
            self.skipTest("build/native backends absent (run make verify)")
        d = self.workdir()
        a = self.backend_args()
        empty = d / "empty"; empty.mkdir()
        for target, args in [
            (empty, ["package"]),  # no peacock.toml
        ]:
            py = self._python_cli(args + [str(target)], d)
            nat = _run(self.cli, a + args + [str(target)], d)
            self.assertEqual(nat.returncode, py.returncode)
            self.assertEqual(nat.stderr, py.stderr)
        noname = d / "noname.json"
        noname.write_text('{"version": "9"}\n', encoding="utf-8")
        py = self._python_cli(["install", str(noname)], d)
        nat = _run(self.cli, ["install", str(noname)], d)
        self.assertEqual(nat.returncode, py.returncode)
        self.assertEqual(nat.stderr, py.stderr)

    # -- tokens parity with the Python driver -------------------------------
    def test_tokens_parity(self) -> None:
        d = self.workdir()
        sources = {
            "bad1": 'कार्य मुख्य() -> एकक {\n    स्थापय क = १ & २ | ३;\n    मुद्रय("ठीक");\n}\n',
            "bad2": 'fn main() {\n    print("hi");\n}\n',
            "bad3": 'कार्य मुख्य() -> एकक {\n    स्थापय स = "अधूरा;\n}\n',
            "bad4": '/* खुला\nकार्य मुख्य() -> एकक {\n}\n',
            "bad5": 'कार्य mixedनाम() -> एकक {\n}\n',
            "nums": 'कार्य मुख्य() -> एकक {\n    स्थापय अ = 0x1F + 0b101;\n    स्थापय ब = १२३.४५;\n    स्थापय क = १_०००;\n}\n',
            "esc": 'कार्य मुख्य() -> एकक {\n    मुद्रय("a\\nTab\\t\\"q\\" \\u{1F600}");\n}\n',
            "escbad": 'कार्य मुख्य() -> एकक {\n    मुद्रय("a\\q b");\n    मुद्रय("c\\u12");\n    मुद्रय("d\\u{110000}");\n}\n',
            "big": 'स्थापय क = ९२२३३७२०३६८५४७७५८०८;\n',
            "radix": 'स्थापय क = 0x;\nस्थापय ख = 0b102;\nस्थापय ग = 0o8;\n',
            "under": 'स्थापय क = १__०;\nस्थापय ख = १_;\n',
            "addit": 'स्थापय क = ' + chr(69716) + chr(69727) + ';\nस्थापय ख = ' + chr(68161) + chr(68166) + ';\n',
            "punct": 'स्थापय क = १ ! २ @ ३ # ४;\nस्थापय ख = १ => २;\n',
            "comment": '/* एक /* दो */ तीन */\nकार्य मुख्य() -> एकक { // टिप्पणी\n}\n',
            "expo": 'स्थापय क = १.५e१०;\nस्थापय ख = १.५E-२;\n',
            "stresc": 'मुद्रय("a\\0b\\\'c");\n',
            "mark": 'स्थापय क\u0301 = १;\n',
            "greek": 'स्थापय α = १;\n',
            "latin": 'स्थापय hello = १;\n',
            "joiner": 'स्थापय क = ' + chr(69759) + ';\n',
        }
        for name, src in sources.items():
            p = d / (name + ".सूत्र")
            p.write_text(src, encoding="utf-8")
            py = self._python_cli(["tokens", str(p)], d)
            nat = _run(self.cli, ["tokens", str(p)], d)
            self.assertEqual(nat.returncode, py.returncode, name)
            self.assertEqual(nat.stdout, py.stdout, name)
            self.assertEqual(nat.stderr, py.stderr, name)

    def test_tokens_files(self) -> None:
        d = self.workdir()

        def parity(args: list[str]) -> subprocess.CompletedProcess:
            py = self._python_cli(args, d)
            nat = _run(self.cli, args, d)
            self.assertEqual(nat.returncode, py.returncode, args)
            self.assertEqual(nat.stdout, py.stdout, args)
            self.assertEqual(nat.stderr, py.stderr, args)
            return nat

        # A clean corpus file.
        r = parity(["tokens", str(HELLO)])
        self.assertEqual(r.returncode, 0)
        # Missing file.
        r = parity(["tokens", str(d / "nope.सूत्र")])
        self.assertEqual(r.returncode, 2)
        # Wrong extension (checked before the read).
        wrong = d / "x.txt"
        wrong.write_text("कार्य\n", encoding="utf-8")
        r = parity(["tokens", str(wrong)])
        self.assertEqual(r.returncode, 2)
        # Invalid UTF-8 bytes: CPython codec message, exit 2.
        bad = d / "badutf.सूत्र"
        bad.write_bytes(b"\xff\xfe abc")
        r = parity(["tokens", str(bad)])
        self.assertEqual(r.returncode, 2)

    # -- ast parity with the Python driver -----------------------------------
    def test_ast_parity(self) -> None:
        d = self.workdir()
        sources = {
            "hello": 'प्रकरण नमस्ते\n\nकार्य मुख्य() -> एकक {\n    मुद्रय("नमस्ते");\n}\n',
            "exprs": 'कार्य क(अ: पूर्णाङ्क) -> पूर्णाङ्क {\n    स्थापय परिवर्तनीय योगः = अ + २ * ३ - ४ / ५ % ६ ** २;\n    स्थापय स = [१, २.५, "तीन", सत्य];\n    स्थापय प = १..१०;\n    यदि योगः >= १०० तथा न असत्य वा योगः == ० { योगः += १; } अन्यथा यदि योगः < १० { योगः = -योगः; }\n    यावत् योगः < १००० { योगः = योगः ** २; }\n    प्रति तत्व मध्ये स { यदि तत्व == १ { अनुवर्तय; } विच्छिन्दु; }\n    अधिकार सञ्चय;\n    यत्न { क्षिप योगः; } गृह्ण(दोषः) { निश्चिनु(दोषः); } अन्ते { निश्चिनु सत्य, "ठीक"; }\n    प्रत्यानय योगः;\n}\n',
            "types": 'संघटन वृक्षः {\n    नाम: अक्षरमाला,\n    बालाः: सूची<वृक्षः>\n    तापः: आयाम<दशमलव३२, [२, ३]>,\n    फलम्: कार्य(पूर्णाङ्क) -> सत्यता,\n    सामान्य: कोष<पूर्णाङ्क>\n}\n',
            "model": 'प्रतिमान सरल {\n    निवेश x: आयाम<दशमलव३२, [३]>\n    निर्गम z: पूर्णाङ्क\n    क्रम {\n        घनत्व(एककानि: १२८, सक्रियण: धनाङ्क)\n    }\n}\n\nअभ्यास अभ्यासः {\n    शिक्षादरः: ०.०१,\n    अनुकूलकः: आदम\n}\n',
            "call": 'कार्य क() -> एकक {\n    स्थापय अ = ख(१, २, नाम: ३);\n    स्थापय ब = सूची[०].क्षेत्र;\n    प्रत्यानय;\n}\n',
            "missing_semi": 'कार्य मुख्य() -> एकक {\n    स्थापय क = १\n    मुद्रय("x");\n}\n',
            "chained": 'कार्य मुख्य() -> एकक {\n    स्थापय क = ० <= १ <= २;\n}\n',
            "named_after": 'कार्य मुख्य() -> एकक {\n    स्थापय अ = ख(नाम: १, २);\n}\n',
            "bad_model": 'प्रतिमान बुरा {\n    निवेश x: पूर्णाङ्क\n    अन्यविवरण y: पूर्णाङ्क\n}\n',
            "model_incomplete": 'प्रतिमान अधूरा {\n    निवेश x: पूर्णाङ्क\n}\n',
            "tensor_nodtype": 'कार्य मुख्य() -> एकक {\n    स्थापय क: आयाम = १;\n}\n',
            "tensor_zero": 'कार्य मुख्य() -> एकक {\n    स्थापय क: आयाम<दशमलव३२, [०]> = १;\n}\n',
            "bad_type": 'कार्य मुख्य() -> एकक {\n    स्थापय क: १०० = १;\n}\n',
            "bad_assign": 'कार्य मुख्य() -> एकक {\n    १ + २ = ३;\n}\n',
            "future_item": 'सूचीभेद क\nकार्य मुख्य() -> एकक {\n    प्रत्यानय;\n}\n',
            "future_stmt": 'कार्य मुख्य() -> एकक {\n    सार्वजनिक;\n    प्रत्यानय;\n}\n',
            "lex_error": 'कार्य मुख्य() -> एकक {\n    स्थापय स = "अधूरा;\n}\n',
            "try_bare": 'कार्य मुख्य() -> एकक {\n    यत्न {\n        प्रत्यानय;\n    }\n}\n',
            "unclosed": 'कार्य मुख्य() -> एकक {\n    यदि सत्य {\n        प्रत्यानय;\n}\n',
            "nums": 'कार्य मुख्य() -> एकक {\n    स्थापय अ = १२३.४५e-३;\n    स्थापय ब = ' + chr(69716) + chr(69727) + ';\n    स्थापय क = 0x1F;\n}\n',
        }
        for name, src in sources.items():
            p = d / (name + ".सूत्र")
            p.write_text(src, encoding="utf-8")
            py = self._python_cli(["ast", str(p)], d)
            nat = _run(self.cli, ["ast", str(p)], d)
            self.assertEqual(nat.returncode, py.returncode, name)
            self.assertEqual(nat.stdout, py.stdout, name)
            self.assertEqual(nat.stderr, py.stderr, name)

    def test_ast_files(self) -> None:
        d = self.workdir()

        def parity(args: list[str]) -> subprocess.CompletedProcess:
            py = self._python_cli(args, d)
            nat = _run(self.cli, args, d)
            self.assertEqual(nat.returncode, py.returncode, args)
            self.assertEqual(nat.stdout, py.stdout, args)
            self.assertEqual(nat.stderr, py.stderr, args)
            return nat

        # A clean corpus file.
        r = parity(["ast", str(HELLO)])
        self.assertEqual(r.returncode, 0)
        # Missing file.
        r = parity(["ast", str(d / "nope.सूत्र")])
        self.assertEqual(r.returncode, 2)
        # Wrong extension (checked before the read).
        wrong = d / "x.txt"
        wrong.write_text("कार्य\n", encoding="utf-8")
        r = parity(["ast", str(wrong)])
        self.assertEqual(r.returncode, 2)
        # Invalid UTF-8 bytes: CPython codec message, exit 2.
        bad = d / "badutf.सूत्र"
        bad.write_bytes(b"\xff\xfe abc")
        r = parity(["ast", str(bad)])
        self.assertEqual(r.returncode, 2)

    # -- test command rejections (full runs go through tests/native/run.सूत्र) --
    def test_test_command_rejections(self) -> None:
        d = self.workdir()
        r = _run(self.cli, ["test", "--pattern", "nomatch*.py"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("test --pattern has no native meaning", r.stderr)
        r = _run(self.cli, ["test", "--bogus"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("unrecognized argument: --bogus", r.stderr)
        r = _run(self.cli, ["test"], d)
        self.assertEqual(r.returncode, 2)
        self.assertIn("sankalak not found", r.stderr)


if __name__ == "__main__":
    unittest.main()
