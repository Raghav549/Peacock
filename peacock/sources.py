"""Locate PEACOCK source resources in a checkout or installed distribution."""
from pathlib import Path
import sysconfig


def source_root() -> Path:
    package_root = Path(__file__).resolve().parent.parent
    candidates = (package_root, package_root / "share/peacock",
                  Path(sysconfig.get_path("data")) / "share/peacock")
    for root in candidates:
        if (root / "selfhost/parser.सूत्र").is_file():
            return root
    # The browser bundle runs the reference VM without bootstrap sources.
    return package_root
