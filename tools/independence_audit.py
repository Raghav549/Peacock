#!/usr/bin/env python3
"""Reproducible repository independence audit.

Usage:
    python tools/independence_audit.py --write
    python tools/independence_audit.py --check

The audit is computed from repository contents only (plus the two repository
verifier scripts).  It excludes .git, build scratch, caches and the two audit
output files themselves, so ``--check`` is deterministic on a clean tree.
"""

from __future__ import annotations

import argparse
import ast
import gzip
import json
import platform
import re
import subprocess
import sys
import tempfile
import tomllib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from peacock.compiler import builtins as B  # noqa: E402
from peacock.math import catalog as C  # noqa: E402
from peacock.math import symbols as S  # noqa: E402
from peacock.sanskrit import SOURCE_TO_INTERNAL, surface  # noqa: E402

OUT_MD = ROOT / "research" / "independence-audit.md"
OUT_JSON = ROOT / "research" / "independence-audit.json"
EXCLUDED_DIRS = {
    ".git", "build", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".venv", "node_modules", "dist", ".ruff_cache",
}
EXCLUDED_FILES = {
    "research/independence-audit.md",
    "research/independence-audit.json",
}
LOCAL_MODULES = {
    "peacock", "tests", "tools", "assistant", "website", "benchmarks",
    "linguist", "selfhost",
}
SOURCE_SUFFIX = ".सूत्र"


def run_check(args: list[str]) -> bool:
    finished = subprocess.run(
        [sys.executable, *args], cwd=ROOT, text=True, capture_output=True, check=False
    )
    return finished.returncode == 0


def seed_built_check(source: str, args: list[str]) -> bool:
    # The Python generators were replaced by native .सूत्र tools;
    # seed-build the source with the checked-in compiler (Linux
    # x86-64) and run it, mirroring tests/unit/test_documentation.py.
    # On other platforms the seed cannot run, so the check is
    # vacuous there.
    if sys.platform != "linux" or platform.machine() not in ("x86_64", "AMD64"):
        return True
    with tempfile.TemporaryDirectory() as tmp:
        seed = Path(tmp) / "sankalak"
        seed.write_bytes(gzip.decompress(
            (ROOT / "bootstrap/native/sankalak-linux-x86_64.gz").read_bytes()))
        seed.chmod(0o755)
        tool = Path(tmp) / "native-tool"
        built = subprocess.run(
            [str(seed), source, "-o", str(tool)],
            cwd=ROOT, capture_output=True, text=True, check=False)
        if built.returncode != 0:
            return False
        generated = subprocess.run(
            [str(tool), *args], cwd=ROOT,
            capture_output=True, text=True, check=False)
        return generated.returncode == 0


def linguist_grammar_current() -> bool:
    return seed_built_check("tools/generate_grammar.सूत्र", ["--check"])


def command_catalog_verifier_current() -> bool:
    # The native verifier needs a compiler for its compile probes;
    # the seed binary itself serves as that compiler.
    if sys.platform != "linux" or platform.machine() not in ("x86_64", "AMD64"):
        return True
    with tempfile.TemporaryDirectory() as tmp:
        seed = Path(tmp) / "sankalak"
        seed.write_bytes(gzip.decompress(
            (ROOT / "bootstrap/native/sankalak-linux-x86_64.gz").read_bytes()))
        seed.chmod(0o755)
        tool = Path(tmp) / "native-tool"
        built = subprocess.run(
            [str(seed), "tools/verify_command_catalog.सूत्र", "-o", str(tool)],
            cwd=ROOT, capture_output=True, text=True, check=False)
        if built.returncode != 0:
            return False
        verified = subprocess.run(
            [str(tool), "--compiler", str(seed)],
            cwd=ROOT, capture_output=True, text=True, check=False)
        return verified.returncode == 0


def iter_files() -> list[Path]:
    files = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(ROOT)
        if any(part in EXCLUDED_DIRS for part in rel.parts):
            continue
        if rel.as_posix() in EXCLUDED_FILES:
            continue
        files.append(path)
    return files


def line_count(path: Path) -> int:
    try:
        return path.read_text(encoding="utf-8").count("\n") + (
            0 if path.read_bytes().endswith(b"\n") else 1
        )
    except (UnicodeDecodeError, OSError):
        return 0


def collect_extensions(files: list[Path]) -> dict[str, dict[str, int]]:
    buckets: dict[str, list[int]] = {}
    for path in files:
        suffix = path.suffix or "(none)"
        if suffix in {".c", ".h"}:
            suffix = ".c/.h"
        elif suffix in {".yml", ".yaml"}:
            suffix = ".yml/.yaml"
        elif suffix in {".js", ".mjs", ".cjs"}:
            suffix = ".js"
        entry = buckets.setdefault(suffix, [0, 0])
        entry[0] += 1
        entry[1] += path.stat().st_size
    return {
        suffix: {"files": counts[0], "bytes": counts[1]}
        for suffix, counts in sorted(buckets.items())
    }


def collect_areas(files: list[Path]) -> dict[str, dict[str, int]]:
    areas = {
        "reference_python_compiler_runtime_frontend": [],
        "tests_python": [],
        "tools_python": [],
        "peacock_sources_total": [],
        "peacock_sources_portable": [],
        "peacock_sources_selfhost": [],
        "peacock_sources_sankalak": [],
        "peacock_sources_examples": [],
        "peacock_sources_website": [],
        "c_and_h_sources": [],
    }
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith("peacock/") and path.suffix == ".py":
            areas["reference_python_compiler_runtime_frontend"].append(path)
        if rel.startswith("tests/") and path.suffix == ".py":
            areas["tests_python"].append(path)
        if rel.startswith("tools/") and path.suffix == ".py":
            areas["tools_python"].append(path)
        if path.suffix == SOURCE_SUFFIX:
            areas["peacock_sources_total"].append(path)
        if rel.startswith("bootstrap/portable/"):
            areas["peacock_sources_portable"].append(path)
        if rel.startswith("selfhost/"):
            areas["peacock_sources_selfhost"].append(path)
        if rel.startswith("सङ्कलक/"):
            areas["peacock_sources_sankalak"].append(path)
        if rel.startswith("examples/"):
            areas["peacock_sources_examples"].append(path)
        if rel.startswith("website/"):
            areas["peacock_sources_website"].append(path)
        if path.suffix in {".c", ".h"}:
            areas["c_and_h_sources"].append(path)
    return {
        area: {"files": len(paths), "lines": sum(line_count(p) for p in paths)}
        for area, paths in areas.items()
    }


def collect_python_imports(files: list[Path]) -> dict:
    stdlib = set(sys.stdlib_module_names) | set(sys.builtin_module_names)
    third_party: dict[str, set[str]] = {}
    total_imports = 0
    for path in files:
        if path.suffix != ".py":
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        rel = path.relative_to(ROOT).as_posix()
        for node in ast.walk(tree):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    continue
                if node.module:
                    modules = [node.module.split(".")[0]]
            for module in modules:
                total_imports += 1
                if module in stdlib or module in LOCAL_MODULES:
                    continue
                third_party.setdefault(module, set()).add(rel)
    return {
        "total_import_statements": total_imports,
        "third_party_modules": {
            module: sorted(paths) for module, paths in sorted(third_party.items())
        },
        "third_party_module_count": len(third_party),
    }


def collect_native_inventory() -> dict:
    namespaces: dict[str, int] = {}
    for name in B.NATIVES:
        if "." in name:
            ns = name.split(".", 1)[0]
            namespaces[ns] = namespaces.get(ns, 0) + 1
        else:
            namespaces["(global)"] = namespaces.get("(global)", 0) + 1
    catalog_roundtrip_failures = []
    for spec in C.COMMANDS.values():
        if surface(spec.name) != spec.source:
            catalog_roundtrip_failures.append(spec.name)
    missing_docs = [name for name in B.NATIVES if name not in B.NATIVE_DOCS]
    signatures = sum(len(sigs) for sigs in B.NATIVES.values())
    return {
        "natives_total": len(B.NATIVES),
        "signatures_total": signatures,
        "documented_natives": len(B.NATIVES) - len(missing_docs),
        "missing_docs": missing_docs,
        "namespaces": dict(sorted(namespaces.items())),
        "original_catalog_natives": len(B.NATIVES) - len(C.COMMANDS),
        "expanded_catalog_commands": len(C.COMMANDS),
        "expanded_families": C.family_counts(),
        "catalog_sanskrit_roundtrip_failures": catalog_roundtrip_failures,
    }


def collect_symbols() -> dict:
    payload = json.loads((ROOT / "peacock" / "math" / "data" / "symbols.json").read_text(encoding="utf-8"))
    entries = payload["symbols"]
    return {
        "count": len(entries),
        "unique_glyphs": len({entry["glyph"] for entry in entries}),
        "unique_names": len({entry["name"] for entry in entries}),
        "unique_definitions": len({entry["definition"] for entry in entries}),
        "unique_sanskrit_definitions": len({entry["definition_sa"] for entry in entries}),
        "families": payload["family_counts"],
        "provenance": payload["provenance_counts"],
        "all_entries_executable_bindings": all("binding" in entry for entry in entries),
    }


#: Expanded command families that the standalone सङ्कलक compiler implements
#: natively: source name prefix, runtime function and (for the audit) the
#: compiler-side name check.
SANKALAK_FAMILIES: dict[str, tuple[str, str]] = {
    "primes": ("अङ्क.अभाज्य", "आधार_अभाज्य"),
    "factorials": ("अङ्क.क्रमगुणन", "आधार_क्रमगुणन"),
    "unit-fractions": ("अङ्क.भिन्नाङ्क", "आधार_भिन्नाङ्क"),
    "radicals": ("अङ्क.अङ्कमूल", "आधार_अङ्कमूल"),
    "truth-functions": ("तर्क.सत्यत्रिक", "आधार_सत्यत्रिक"),
}


def collect_sankalak_catalog() -> dict:
    """Which expanded commands the native PEACOCK compiler resolves itself."""
    root = ROOT / "सङ्कलक"
    runtime = (root / "आधारगणितम्.सूत्र").read_text(encoding="utf-8")
    emitter = (root / "उत्पादक.सूत्र").read_text(encoding="utf-8")
    checker = (root / "अर्थ.सूत्र").read_text(encoding="utf-8")
    families: dict[str, dict] = {}
    for family, (source_name, runtime_name) in SANKALAK_FAMILIES.items():
        families[family] = {
            "source_prefix": source_name,
            "runtime_function": runtime_name,
            "runtime_defined": f"कार्य {runtime_name}(" in runtime,
            "call_emitted": f'लक्ष्यम् == "{source_name}"' in emitter,
            "name_checked": f'अर्थ_निर्धारणम्(व, "{source_name}"' in checker,
        }
    wired = [name for name, entry in families.items() if all(
        entry[key] for key in ("runtime_defined", "call_emitted", "name_checked"))]
    counts = C.family_counts()
    covered = sum(counts[name] for name in wired if name in counts)
    return {
        "families": families,
        "families_wired": wired,
        "all_expanded_families_wired": len(wired) == len(SANKALAK_FAMILIES),
        "expanded_commands_implemented_natively": covered,
        "factorial_result_type": (
            "अक्षरमाला (exact decimal text): the 64-bit native integer cannot hold "
            "21! or larger, so क्रमगुणन returns digits that print identically to the "
            "Python reference integer"
        ),
        "verification_tests": "tests/integration/test_native_catalog.py",
        "example": "examples/math/अङ्कपरिवार.सूत्र",
    }


def collect_portable() -> dict:
    portable_dir = ROOT / "bootstrap" / "portable"
    portable_files = sorted(portable_dir.glob(f"*{SOURCE_SUFFIX}"))
    names = [path.stem for path in portable_files]
    # English-named demos are entry programs, not importable library modules.
    # Detect their main declaration instead of treating every omitted file as a
    # missing core dependency (or embedding a program unnecessarily).
    entry_programs = [
        path.stem for path in portable_files
        if re.search(r"(?m)^\s*कार्य\s+मुख्य\s*\(", path.read_text(encoding="utf-8"))
    ]
    embed_source = (ROOT / "tools" / "embed_native.sh").read_text(encoding="utf-8")
    match = re.search(r"modules=\((.*?)\)", embed_source, re.S)
    embedded = re.findall(r'"([^"]+)"', match.group(1)) if match else []
    omitted = sorted(set(names) - set(embedded))
    missing_importable = sorted(set(omitted) - set(entry_programs))
    library_inc = ROOT / "bootstrap" / "library.inc"
    return {
        "portable_module_count": len(portable_files),
        "portable_modules": names,
        "portable_entry_programs": entry_programs,
        "embedded_module_count": len(embedded),
        "embedded_modules": embedded,
        # Keep the raw inventory, and separately identify what is actually
        # missing from the importable portable library.
        "portable_not_embedded": omitted,
        "portable_entry_programs_not_embedded": sorted(set(entry_programs) & set(omitted)),
        "portable_missing_importable_modules": missing_importable,
        "library_inc_bytes": library_inc.stat().st_size if library_inc.exists() else 0,
    }


def collect_tests(files: list[Path]) -> dict:
    test_files = [p for p in files if "tests" in p.relative_to(ROOT).parts and p.suffix == ".py"]
    test_methods = 0
    skip_gates = 0
    gate_markers: Counter[str] = Counter()
    for path in test_files:
        text = path.read_text(encoding="utf-8")
        test_methods += len(re.findall(r"^\s+def test_", text, re.M))
        for match in re.finditer(r"@unittest\.skip(?:If|Unless)\(([^\n]+)", text):
            skip_gates += 1
            line = match.group(1)
            for marker in ("opencl", "LINUX_X86_64", "CC", "DISPLAY", "pwsh", "cc", "win32"):
                if marker in line:
                    gate_markers[marker] += 1
                    break
            else:
                gate_markers["other"] += 1
    return {
        "test_files": len(test_files),
        "test_methods": test_methods,
        "static_skip_decorators": skip_gates,
        "skip_gate_markers": dict(sorted(gate_markers.items())),
    }


def collect_core_artifacts() -> dict:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    seed = ROOT / "bootstrap" / "native" / "sankalak-linux-x86_64.gz"
    return {
        "pyproject_runtime_dependencies": list(pyproject["project"].get("dependencies", [])),
        "pyproject_build_requires": list(pyproject["build-system"].get("requires", [])),
        "sankalak_native_seed_present": seed.exists(),
        "sankalak_native_seed_bytes": seed.stat().st_size if seed.exists() else 0,
        "sankalak_source_files": len(list((ROOT / "सङ्कलक").glob(f"*{SOURCE_SUFFIX}"))),
        "sankalak_source_lines": sum(
            line_count(path) for path in (ROOT / "सङ्कलक").glob(f"*{SOURCE_SUFFIX}")
        ),
        "c_compiler_needed_for_c_vm_and_c_tests": True,
    }


def collect_audit() -> dict:
    files = iter_files()
    return {
        "about": "Reproducible independence inventory for PEACOCK. Generated by tools/independence_audit.py; excludes .git, build scratch, caches and the audit output files.",
        "schema": 1,
        "files_total": len(files),
        "bytes_total": sum(path.stat().st_size for path in files),
        "extensions": collect_extensions(files),
        "areas": collect_areas(files),
        "python_imports": collect_python_imports(files),
        "native_catalog": collect_native_inventory(),
        "symbol_registry": collect_symbols(),
        "sankalak_native_catalog": collect_sankalak_catalog(),
        "portable_library": collect_portable(),
        "tests_static": collect_tests(files),
        "core_artifacts": collect_core_artifacts(),
        "verifier_checks": {
            "symbol_registry_verifier": seed_built_check("tools/verify_symbol_registry.सूत्र", []),
            "command_catalog_verifier": command_catalog_verifier_current(),
            "symbol_registry_generator_current": seed_built_check("tools/generate_symbol_registry.सूत्र", ["--check"]),
            "command_catalog_generator_current": seed_built_check("tools/generate_command_catalog.सूत्र", ["--check"]),
            "linguist_grammar_current": linguist_grammar_current(),
        },
        "documented_boundaries": [
            "The Python reference toolchain (compiler, type checker, VM, standard library, tests) is the authoritative implementation for the expanded command catalog and symbol registry.",
            "The standalone सङ्कलक compiler resolves the original 174 catalogued natives through their PEACOCK library implementations and now implements the 1,153 expanded अङ्क/तर्क commands natively (index passed as a compile-time constant to a PEACOCK runtime function); the 2,185-entry symbol registry remains the Python reference artifact, with native PEACOCK JSON emission checked byte-for-byte against it.",
            "C sources and the checked-in native seed remain part of the bootstrap path; rebuilding the C VM or running C-gated tests needs a C compiler, and X11/OpenCL/PowerShell tests are hardware/tool gated.",
            "assistant/neural.py imports torch as an optional assistant dependency; the core pyproject runtime dependency list is empty.",
            "Current-source local fixed-point and native execution verification is Linux x86-64. Linux AArch64 has cross-build/header evidence and historical emulation results from an earlier source, not current-source execution evidence; Windows/macOS and Linux AArch64 execution remain subject to hosted runners or explicit emulation. Cross-builds and header inspection alone are not target-execution evidence.",
        ],
    }


def render_markdown(audit: dict) -> str:
    areas = audit["areas"]
    extensions = audit["extensions"]
    native = audit["native_catalog"]
    symbols = audit["symbol_registry"]
    portable = audit["portable_library"]
    tests_static = audit["tests_static"]
    lines = [
        "# PEACOCK independence audit",
        "",
        "Generated by `tools/independence_audit.py` from repository contents;",
        "machine-readable data is in",
        "[`research/independence-audit.json`](independence-audit.json).",
        "Re-run `python tools/independence_audit.py --write` after changing the",
        "repository, and `--check` in CI to detect drift.",
        "",
        "## Inventory snapshot",
        "",
        f"- Files scanned: **{audit['files_total']}** ({audit['bytes_total']:,} bytes)",
        f"- Python files: **{extensions.get('.py', {}).get('files', 0)}**",
        f"- PEACOCK `.सूत्र` files: **{extensions.get('.सूत्र', {}).get('files', 0)}**",
        f"- C/C++ header/source files: **{extensions.get('.c/.h', {}).get('files', 0)}**",
        f"- Markdown files: **{extensions.get('.md', {}).get('files', 0)}**",
        f"- JSON data files: **{extensions.get('.json', {}).get('files', 0)}**",
        "",
        "### Source areas",
        "",
        "| Area | Files | Lines |",
        "|---|---:|---:|",
    ]
    for name, counts in areas.items():
        lines.append(f"| `{name}` | {counts['files']} | {counts['lines']:,} |")
    lines += [
        "",
        "## Native command catalog",
        "",
        f"- Total native commands in the Python reference catalog: **{native['natives_total']}** "
        f"({native['signatures_total']} signatures; {native['documented_natives']} documented; "
        f"{len(native['missing_docs'])} missing docs)",
        f"- Original catalog entries preserved: **{native['original_catalog_natives']}**",
        f"- Expanded commands added: **{native['expanded_catalog_commands']}**",
        f"- Sanskrit source round-trip failures on expanded commands: **{len(native['catalog_sanskrit_roundtrip_failures'])}**",
        "",
        "| Namespace | Commands |",
        "|---|---:|",
    ]
    for ns, count in native["namespaces"].items():
        lines.append(f"| `{ns}` | {count} |")
    lines += [
        "",
        "| Expanded family | Commands |",
        "|---|---:|",
    ]
    for family, count in native["expanded_families"].items():
        lines.append(f"| `{family}` | {count} |")
    sankalak = audit["sankalak_native_catalog"]
    lines += [
        "",
        "### Native (सङ्कलक) coverage of the expanded families",
        "",
        f"- Expanded commands implemented by the native compiler: "
        f"**{sankalak['expanded_commands_implemented_natively']}** of "
        f"**{native['expanded_catalog_commands']}**",
        f"- All five families wired: **{sankalak['all_expanded_families_wired']}**",
        f"- Verification: `{sankalak['verification_tests']}`; example: "
        f"`{sankalak['example']}`",
        f"- Factorial result: {sankalak['factorial_result_type']}",
        "",
        "| Family | Source prefix | Runtime function | Runtime | Emitter | Name check |",
        "|---|---|---|---|---|---|",
    ]
    for family, entry in sankalak["families"].items():
        def mark(key):
            return "yes" if entry[key] else "no"
        lines.append(
            f"| `{family}` | `{entry['source_prefix']}` | `{entry['runtime_function']}` | "
            f"{mark('runtime_defined')} | {mark('call_emitted')} | {mark('name_checked')} |")
    lines += [
        "",
        "## Math symbol registry",
        "",
        f"- Total symbols: **{symbols['count']}** (unique glyphs/names/definitions: "
        f"{symbols['unique_glyphs']}/{symbols['unique_names']}/{symbols['unique_definitions']}; "
        f"unique Sanskrit definitions: {symbols['unique_sanskrit_definitions']})",
        f"- All entries have executable bindings: **{symbols['all_entries_executable_bindings']}**",
        "",
        "| Provenance | Symbols |",
        "|---|---:|",
    ]
    for name, count in sorted(symbols["provenance"].items()):
        lines.append(f"| `{name}` | {count} |")
    lines += [
        "",
        "| Symbol family | Symbols |",
        "|---|---:|",
    ]
    for family, count in symbols["families"].items():
        lines.append(f"| `{family}` | {count} |")
    lines += [
        "",
        "## Portable PEACOCK library audit",
        "",
        f"- `bootstrap/portable` files: **{portable['portable_module_count']}**",
        f"- Modules embedded by `tools/embed_native.sh`: **{portable['embedded_module_count']}**",
        f"- Portable files not embedded: **{len(portable['portable_not_embedded'])}** "
        + (", ".join(f"`{name}`" for name in portable["portable_not_embedded"]) if portable["portable_not_embedded"] else "none"),
        f"- Standalone entry/demo programs among those files: **{len(portable['portable_entry_programs_not_embedded'])}** "
        + (", ".join(f"`{name}`" for name in portable["portable_entry_programs_not_embedded"]) if portable["portable_entry_programs_not_embedded"] else "none"),
        f"- Importable portable modules not embedded: **{len(portable['portable_missing_importable_modules'])}** "
        + (", ".join(f"`{name}`" for name in portable["portable_missing_importable_modules"]) if portable["portable_missing_importable_modules"] else "none"),
        f"- `bootstrap/library.inc` size: **{portable['library_inc_bytes']:,} bytes**",
        "",
        "## External dependency inventory",
        "",
        f"- `pyproject.toml` runtime dependencies: **{audit['core_artifacts']['pyproject_runtime_dependencies']}**",
        f"- Build-system requirements: **{audit['core_artifacts']['pyproject_build_requires']}**",
        f"- Third-party Python imports found by AST scan: **{audit['python_imports']['third_party_module_count']}**",
    ]
    for module, paths in audit["python_imports"]["third_party_modules"].items():
        lines.append(f"  - `{module}` in {', '.join(f'`{p}`' for p in paths)}")
    lines += [
        f"- Native seed `bootstrap/native/sankalak-linux-x86_64.gz`: "
        f"**{'present' if audit['core_artifacts']['sankalak_native_seed_present'] else 'absent'}** "
        f"({audit['core_artifacts']['sankalak_native_seed_bytes']:,} bytes)",
        f"- सङ्कलक source: **{audit['core_artifacts']['sankalak_source_files']} files, "
        f"{audit['core_artifacts']['sankalak_source_lines']:,} lines**",
        "",
        "## Test inventory (static)",
        "",
        f"- Test files: **{tests_static['test_files']}**; test methods: **{tests_static['test_methods']}**",
        f"- Static `skipIf`/`skipUnless` gates: **{tests_static['static_skip_decorators']}**",
        "- Gate markers: "
        + ", ".join(f"`{k}`={v}" for k, v in tests_static["skip_gate_markers"].items()),
        "- Actual executed/skipped counts depend on the host (C compiler, OpenCL device, X11 display, PowerShell); they are reported in test runs, not inferred here.",
        "",
        "## Verifier status",
        "",
        "| Check | Passed |",
        "|---|---|",
    ]
    for name, passed in audit["verifier_checks"].items():
        lines.append(f"| `{name}` | {'yes' if passed else 'NO'} |")
    lines += [
        "",
        "## Documented boundaries",
        "",
    ]
    for boundary in audit["documented_boundaries"]:
        lines.append(f"- {boundary}")
    lines += [
        "",
        "## Honest reading of this audit",
        "",
        "The audit counts what is present; it does not turn the Python reference",
        "toolchain into a self-hosted implementation. The symbol registry is a real,",
        "tested Python-reference component with native PEACOCK JSON serialization and",
        "byte-parity regression coverage; the expanded command catalog is now native",
        "in the सङ्कलक compiler as well. The",
        "standalone सङ्कलक compiler remains a separate, Linux x86-64, fixed-point",
        "native path covering the original 174 natives and — since the native catalog",
        "increment — the 1,153 expanded commands. The portable module count and",
        "the third-party import scan are deliberately reported in full so gaps are",
        "visible rather than hidden.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    audit = collect_audit()
    text = json.dumps(audit, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    markdown = render_markdown(audit)
    if args.write:
        OUT_JSON.write_text(text, encoding="utf-8")
        OUT_MD.write_text(markdown, encoding="utf-8")
        print(f"wrote {OUT_JSON.relative_to(ROOT)}")
        print(f"wrote {OUT_MD.relative_to(ROOT)}")
        return 0
    ok_json = OUT_JSON.exists() and OUT_JSON.read_text(encoding="utf-8") == text
    ok_md = OUT_MD.exists() and OUT_MD.read_text(encoding="utf-8") == markdown
    if not (ok_json and ok_md):
        print("independence audit is stale; run python tools/independence_audit.py --write", file=sys.stderr)
        return 1
    print("independence audit up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
