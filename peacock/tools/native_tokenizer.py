"""Emit a standalone C11 build of the strict PEACOCK tokenizer kernel."""
from __future__ import annotations

import argparse
from pathlib import Path
import unicodedata

from peacock.compiler.pipeline import compile_source
from peacock.native.builder import runtime_sources
from peacock.native.codegen import NativeCGenerator, SUPPORTED_NATIVES


class TokenizerGenerator(NativeCGenerator):
    # Only this host can provide the one virtual stdin file. General native
    # programs retain the original allowlist and cannot read host paths.
    supported_natives = SUPPORTED_NATIVES | {
        "text.char_at", "text.is_alpha", "text.is_digit", "text.is_alnum",
        "text.is_mark", "text.is_space", "process.args", "fs.read_text",
    }
    native_dispatch = "tokenizer_native"


def unicode_ranges():
    """Coalesce consecutive code points with identical VM predicate flags."""
    start = previous = 0
    for cp in range(0x110000):
        ch = chr(cp)
        flags = (int(ch.isalpha()) | (ch.isdecimal() << 1)
                 | (unicodedata.category(ch).startswith("M") << 2)
                 | (ch.isspace() << 3))
        if flags != previous:
            if previous:
                yield start, cp - 1, previous
            previous, start = flags, cp
    if previous:
        yield start, 0x10ffff, previous


def emit(directory: Path) -> None:
    kernel = Path(__file__).resolve().parents[2] / "selfhost" / "tokenizer.सूत्र"
    source = kernel.read_text(encoding="utf-8")
    result = compile_source(source, "selfhost/tokenizer.सूत्र", strict_source=True)
    if not result.ok:
        raise ValueError(result.diagnostics.render_all(source))
    program = TokenizerGenerator(result.image).generate(library=True)
    header, runtime = runtime_sources()
    host = (Path(__file__).resolve().parents[1] / "native" / "tokenizer_host.c").read_text(encoding="utf-8")
    ranges = "".join(f"    {{{lo}, {hi}, {flags}}},\n" for lo, hi, flags in unicode_ranges())
    directory.mkdir(parents=True, exist_ok=True)
    files = {
        "runtime.h": header, "runtime.c": runtime,
        "unicode.inc": f"/* Unicode {unicodedata.unidata_version} */\n" + ranges,
        "tokenizer.c": host + "\n" + program,
    }
    for name, data in files.items():
        (directory / name).write_bytes(data.encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    emit(parser.parse_args().directory)
