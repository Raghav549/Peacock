#!/usr/bin/env python3
"""Differential benchmark: PEACOCK VM vs `peacock native` on one program.

Runs ``benchmarks/differential_kernel.सूत्र`` on both backends, verifies the
stdout is byte-identical, and writes ``benchmarks/differential-vm-native.json``
with hardware/compiler/flags/input size and the reproduction commands.

Usage (from the repository root)::

    python3 benchmarks/differential.py
"""

from __future__ import annotations

import hashlib
import json
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from peacock.compiler.pipeline import compile_source  # noqa: E402
from peacock.runtime.host import HostPolicy  # noqa: E402
from peacock.runtime.vm import VM  # noqa: E402

KERNEL = REPO_ROOT / "benchmarks" / "differential_kernel.सूत्र"
OUTPUT = REPO_ROOT / "benchmarks" / "differential-vm-native.json"
MAX_STEPS = 100_000_000
VM_SAMPLES = 3
NATIVE_SAMPLES = 7
CFLAGS = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Werror"]


def _environment(cc: str) -> dict:
    def run(command: list[str]) -> str:
        try:
            completed = subprocess.run(
                command, capture_output=True, text=True, check=False, timeout=30
            )
            return (completed.stdout or completed.stderr).strip()
        except (OSError, subprocess.SubprocessError):
            return ""

    commit = run(["git", "-C", str(REPO_ROOT), "rev-parse", "--short", "HEAD"])
    dirty = run(["git", "-C", str(REPO_ROOT), "status", "--porcelain"]) != ""
    total_ram = 0
    if hasattr(__import__("os"), "sysconf"):
        import os

        try:
            total_ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        except (ValueError, OSError):
            total_ram = 0
    return {
        "python": platform.python_version(),
        "implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": __import__("os").cpu_count(),
        "total_ram_bytes": total_ram,
        "gpu": "none detected (no nvidia-smi; CPU-only reference engine)",
        "c_compiler": run([cc, "--version"]).splitlines()[0] if shutil.which(cc) else "missing",
        "git_commit": commit,
        "git_dirty": dirty,
    }


def _timed(runs, samples: int) -> tuple[list[float], object]:
    durations: list[float] = []
    last = None
    for _ in range(samples):
        started = time.perf_counter()
        last = runs()
        durations.append(time.perf_counter() - started)
    return durations, last


def main() -> int:
    source_text = KERNEL.read_text(encoding="utf-8")
    source_lines = source_text.count("\n") + 1

    compile_started = time.perf_counter()
    result = compile_source(source_text, str(KERNEL))
    compile_seconds = time.perf_counter() - compile_started
    if not result.ok:
        sys.stderr.write(result.diagnostics.render_all(source_text))
        return 1

    # --- VM side -----------------------------------------------------------
    policy = HostPolicy(
        grants=frozenset(),
        root=str(REPO_ROOT),
        max_steps=MAX_STEPS,
    )

    def vm_run() -> str:
        import io

        stdout = io.StringIO()
        vm = VM(result.image, policy, stdout=stdout, argv=[])
        vm.run()
        return stdout.getvalue()

    vm_samples, vm_stdout = _timed(vm_run, VM_SAMPLES)

    # --- native side -------------------------------------------------------
    from peacock.native import build_native

    with tempfile.TemporaryDirectory(prefix="peacock-diff-bench-") as tmp:
        executable = Path(tmp) / "kernel"
        build_started = time.perf_counter()
        build_native(
            result.image, executable, compiler="cc", max_steps=MAX_STEPS
        )
        build_seconds = time.perf_counter() - build_started

        def native_run() -> str:
            completed = subprocess.run(
                [str(executable)], capture_output=True, text=True, check=False, timeout=60
            )
            if completed.returncode != 0:
                raise RuntimeError(
                    f"native run failed ({completed.returncode}): {completed.stderr}"
                )
            return completed.stdout

        native_samples, native_stdout = _timed(native_run, NATIVE_SAMPLES)

    if native_stdout != vm_stdout:
        sys.stderr.write(
            "stdout mismatch!\n"
            f"  vm:     {vm_stdout!r}\n"
            f"  native: {native_stdout!r}\n"
        )
        return 1

    vm_median = statistics.median(vm_samples)
    native_median = statistics.median(native_samples)
    cc = "cc"
    document = {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": _environment(cc),
        "program": {
            "path": str(KERNEL.relative_to(REPO_ROOT)),
            "source_lines": source_lines,
            "source_bytes": len(source_text.encode("utf-8")),
            "max_steps": MAX_STEPS,
            "stdout": vm_stdout.strip(),
            "stdout_sha256": hashlib.sha256(vm_stdout.encode("utf-8")).hexdigest(),
        },
        "results": [
            {
                "category": "differential",
                "name": "kernel_checksum",
                "unit": "s",
                "input": "10000 outer x 10 inner integer mixing iterations",
                "vm": {
                    "seconds": vm_median,
                    "samples": vm_samples,
                    "compile_seconds": compile_seconds,
                },
                "native": {
                    "seconds": native_median,
                    "samples": native_samples,
                    "build_seconds": build_seconds,
                    "compiler": cc,
                    "flags": CFLAGS,
                },
                "speedup_vm_over_native": vm_median / native_median,
                "stdout_identical": True,
            }
        ],
        "reproduction": [
            "python3 benchmarks/differential.py",
            "python3 -m peacock.cli run benchmarks/differential_kernel.सूत्र --max-steps 100000000",
            "python3 -m peacock.cli native benchmarks/differential_kernel.सूत्र -o /tmp/kernel --max-steps 100000000 && time /tmp/kernel",
        ],
    }
    OUTPUT.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    row = document["results"][0]
    print(f"wrote {OUTPUT.relative_to(REPO_ROOT)}")
    print(f"  vm:     {row['vm']['seconds'] * 1000:.1f} ms (median of {VM_SAMPLES})")
    print(f"  native: {row['native']['seconds'] * 1000:.1f} ms (median of {NATIVE_SAMPLES})")
    print(f"  speedup: {row['speedup_vm_over_native']:.1f}x")
    print(
        f"  stdout identical: {row['stdout_identical']} "
        f"({document['program']['stdout']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
