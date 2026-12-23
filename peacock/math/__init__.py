"""PEACOCK mathematics: symbol registry and expanded native command families.

The package is pure Python and uses only the standard library.  It is the
reference implementation of the native catalog introduced in 0.15.0; the
standalone ``सङ्कलक`` compiler continues to implement the original 174 portable
natives and does not yet embed these tables.
"""

from __future__ import annotations

__all__ = ["symbols"]


def __getattr__(name: str):  # keep import of the package light
    if name in {"symbols", "catalog"}:
        import importlib

        return importlib.import_module(f"peacock.math.{name}")
    raise AttributeError(name)
