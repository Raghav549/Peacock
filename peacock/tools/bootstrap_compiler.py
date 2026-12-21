"""Generate the initial compiler seed. Later generations need only C and PEACOCK."""
from pathlib import Path
from peacock.sources import source_root
import argparse

from peacock.compiler.pipeline import compile_source
from peacock.native.builder import runtime_sources
from peacock.tools.native_tokenizer import KernelGenerator, unicode_table


def seed(directory: Path) -> None:
    root = source_root()
    source = (root / "bootstrap/compiler.सूत्र").read_text(encoding="utf-8")
    result = compile_source(source, "bootstrap/compiler.सूत्र", strict_source=True)
    if not result.ok:
        raise ValueError(result.diagnostics.render_all(source))
    program = KernelGenerator(result.image).generate(library=True)
    header, runtime = runtime_sources()
    files = {
        "runtime.h": header, "runtime.c": runtime, "unicode.inc": unicode_table(),
        "host.h": (Path(__file__).resolve().parents[1] / "native/tokenizer_host.c").read_text(encoding="utf-8"),
        "library.inc": (root / "bootstrap/library.inc").read_text(encoding="utf-8"),
        "grammar.inc": (root / "bootstrap/grammar.inc").read_text(encoding="utf-8"),
        "formatter.inc": (root / "bootstrap/formatter.inc").read_text(encoding="utf-8"),
        "loopback.h": (root / "bootstrap/loopback.h").read_text(encoding="utf-8"),
        "source.h": (root / "bootstrap/source.h").read_text(encoding="utf-8"),
        "support.h": (root / "bootstrap/support.h").read_text(encoding="utf-8"),
        "bootstrap.h": (root / "bootstrap/bootstrap.h").read_text(encoding="utf-8"),
        "compiler.सूत्र": source,
        "seed.c": '#define PEACOCK_PARSER 1\n#define PEACOCK_CHECKS 0\n#include "host.h"\n' + program,
    }
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (directory / name).write_bytes(data.encode("utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    seed(parser.parse_args().directory)
