"""Build the native toolchains once per test process and share them."""

from __future__ import annotations

import atexit
import functools
import gzip
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from tests.support import REPO_ROOT

LINUX_X86_64 = sys.platform.startswith("linux") and platform.machine() in ("x86_64", "AMD64")
CC = shutil.which("cc")


@functools.lru_cache(maxsize=1)
def _directory() -> Path:
    holder = tempfile.TemporaryDirectory(prefix="peacock-native-")
    atexit.register(holder.cleanup)
    return Path(holder.name)


@functools.lru_cache(maxsize=1)
def native_compiler() -> Path:
    """The native compiler builder (tools/native-compiler.सूत्र), built with the checked-in seed."""
    tool = _directory() / "native-compiler"
    seed = _directory() / "seed"
    seed.write_bytes(gzip.decompress(
        (REPO_ROOT / "bootstrap/native/sankalak-linux-x86_64.gz").read_bytes()))
    seed.chmod(0o755)
    subprocess.run([str(seed), "tools/native-compiler.सूत्र", "-o", str(tool)],
                   cwd=REPO_ROOT, check=True, capture_output=True, timeout=600)
    return tool


@functools.lru_cache(maxsize=1)
def sankalak() -> Path:
    """The self-hosted compiler, rebuilt from the native seed with its fixed-point checks."""
    out = _directory() / "build"
    subprocess.run([str(native_compiler()), str(out)],
                   cwd=REPO_ROOT, check=True, capture_output=True, timeout=600)
    return out / "sankalak"


@functools.lru_cache(maxsize=1)
def c_vm() -> Path:
    """The PKB virtual machine built from bootstrap/vm.c."""
    out = _directory() / "peacockvm"
    subprocess.run([CC or "cc", "-std=c11", "-O1", "-I", str(REPO_ROOT / "bootstrap"),
                    "-I", str(REPO_ROOT / "peacock" / "native"), str(REPO_ROOT / "bootstrap" / "vm.c"),
                    str(REPO_ROOT / "peacock" / "native" / "runtime.c"), "-lm", "-o", str(out)],
                   check=True, capture_output=True, timeout=600)
    return out


def run_native(source: str, name: str = "p", *, args: tuple[str, ...] = (), data: bytes = b"",
               options: tuple[str, ...] = (), timeout: float = 60) -> subprocess.CompletedProcess:
    """Compile *source* with सङ्कलक and run the resulting static executable."""
    folder = Path(tempfile.mkdtemp(dir=_directory()))
    path = folder / f"{name}.सूत्र"
    path.write_text(source, encoding="utf-8")
    exe = folder / name
    built = subprocess.run([str(sankalak()), *options, path.name, "-o", str(exe)], cwd=folder,
                           capture_output=True, timeout=timeout)
    if built.returncode:
        return built
    return subprocess.run([str(exe), *args], input=data, capture_output=True, cwd=folder, env={}, timeout=timeout)
