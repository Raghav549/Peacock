"""Run one program on every backend and normalise the observable result."""

from __future__ import annotations

import io
import re
import subprocess
import tempfile
from pathlib import Path

from peacock.compiler.pipeline import compile_source
from peacock.runtime.errors import RuntimeError_, format_error
from peacock.runtime.host import HostPolicy
from peacock.runtime.vm import VM
from tests.native_toolchain import c_vm, run_native

CODE = re.compile(r"PE\d{4}")


def python_vm(source: str) -> tuple[str, str]:
    result = compile_source(source, "p.सूत्र")
    if not result.ok:
        return "", "compile:" + result.diagnostics.render_all(source)
    out = io.StringIO()
    try:
        VM(result.image, HostPolicy(), stdout=out).run()
    except RuntimeError_ as error:
        found = CODE.search(format_error(error))
        return out.getvalue(), found.group(0) if found else repr(error)
    return out.getvalue(), ""


def _process(done: subprocess.CompletedProcess) -> tuple[str, str]:
    text = done.stderr.decode("utf-8", "replace")
    if not done.returncode:
        return done.stdout.decode("utf-8", "replace"), ""
    found = CODE.search(text)
    return done.stdout.decode("utf-8", "replace"), found.group(0) if found else f"exit {done.returncode}: {text}"


def native(source: str) -> tuple[str, str]:
    return _process(run_native(source))


def c_virtual_machine(source: str) -> tuple[str, str]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "p.सूत्र"
        path.write_text(source, encoding="utf-8")
        return _process(subprocess.run([str(c_vm()), str(path)], capture_output=True, timeout=60))
