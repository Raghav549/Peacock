"""End-to-end compilation pipeline: source -> tokens -> AST -> types -> PIR -> bytecode.

The pipeline is pure with respect to the outside world (no file I/O) and returns
either a program image or structured diagnostics. Tooling and tests share it.
"""

from __future__ import annotations

import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .bytecode import BytecodeError, BytecodeResult, compile_bytecode, verify_image
from .diagnostics import DiagnosticBag
from .ir import IRModule, IRVerificationError, build_ir, verify_ir
from .lexer import lex
from .optimizer import optimize
from .parser import parse
from .semantic import SemanticAnalyzer, TypedProgram
from peacock.sanskrit import SOURCE_EXTENSION, internalise


class InternalCompilerError(Exception):
    """Raised when a compiler invariant is violated. This is a bug, not a user error."""


@dataclass
class CompileResult:
    source: str
    path: str
    diagnostics: DiagnosticBag = field(default_factory=DiagnosticBag)
    tokens: list | None = None
    module: Any = None
    typed: TypedProgram | None = None
    ir: IRModule | None = None
    image: dict[str, Any] | None = None
    stats: dict[str, Any] = field(default_factory=dict)
    optimize: bool = True

    @property
    def ok(self) -> bool:
        return not self.diagnostics.has_errors and self.image is not None


def compile_source(
    source: str,
    path: str = "<source>",
    *,
    optimize_ir: bool = True,
    semantic_mode: str = "python",
    strict_source: bool = False,
) -> CompileResult:
    if semantic_mode not in {"python", "shadow"}:
        raise ValueError("semantic_mode must be 'python' or 'shadow'")
    result = CompileResult(source=source, path=path, optimize=optimize_ir)
    start_total = time.perf_counter()

    t0 = time.perf_counter()
    tokens, lex_diag = lex(source, path, strict=strict_source)
    result.stats["tokens"] = len(tokens) - 1
    result.stats["lex_ms"] = (time.perf_counter() - t0) * 1000.0
    result.diagnostics.extend(lex_diag)
    result.tokens = tokens
    if lex_diag.has_errors:
        result.stats["total_ms"] = (time.perf_counter() - start_total) * 1000.0
        return result

    t0 = time.perf_counter()
    module, parse_diag = parse(tokens, source, path)
    result.stats["parse_ms"] = (time.perf_counter() - t0) * 1000.0
    result.diagnostics.extend(parse_diag)
    result.module = module
    if parse_diag.has_errors:
        result.stats["total_ms"] = (time.perf_counter() - start_total) * 1000.0
        return result

    # Resolve user-file imports (उपयोग mylib;) before semantic analysis.
    # This keeps the Python bootstrap authoritative but enables genuine
    # multi-file PEACOCK programs and is the foundation for self-hosting
    # the compiler. Builtin namespaces (fs/net/ui etc.) are preserved;
    # file imports are merged flat (their top-level decls become available).
    try:
        _resolve_file_imports(module, path, result, strict_source=strict_source)
    except Exception as exc:
        raise InternalCompilerError(f"import resolution failed: {exc}") from exc
    if result.diagnostics.has_errors:
        result.stats["total_ms"] = (time.perf_counter() - start_total) * 1000.0
        return result

    t0 = time.perf_counter()
    file_mods = getattr(module, "file_modules", {})
    alias_map = getattr(module, "native_aliases", {})
    typed = SemanticAnalyzer(module, result.diagnostics, file_modules=file_mods, native_aliases=alias_map).analyze()
    result.stats["semantic_ms"] = (time.perf_counter() - t0) * 1000.0
    result.typed = typed

    if semantic_mode == "shadow":
        # Run the PEACOCK-written semantic kernel against the annotations and
        # diagnostics produced by the bootstrap. It stays explicitly opt-in;
        # the Python analyser remains authoritative until broader parity gates
        # are met.
        from .selfhost_types import SelfHostTypeMismatch, shadow_check

        t0 = time.perf_counter()
        try:
            shadow_stats = shadow_check(module, typed)
            result.stats["selfhost_type_cases"] = shadow_stats["type_cases"]
            result.stats["selfhost_semantic_cases"] = shadow_stats["semantic_cases"]
            result.stats["selfhost_builtin_cases"] = shadow_stats["builtin_cases"]
        except SelfHostTypeMismatch as exc:
            raise InternalCompilerError(str(exc)) from exc
        result.stats["selfhost_shadow_ms"] = (time.perf_counter() - t0) * 1000.0
    if result.diagnostics.has_errors:
        result.stats["total_ms"] = (time.perf_counter() - start_total) * 1000.0
        return result

    t0 = time.perf_counter()
    ir = build_ir(typed, source, path)
    result.stats["ir_ms"] = (time.perf_counter() - t0) * 1000.0
    try:
        verify_ir(ir)
        if optimize_ir:
            ir, opt_stats = optimize(ir)
            verify_ir(ir)
            result.stats["optimizer"] = opt_stats
        t0 = time.perf_counter()
        bc: BytecodeResult = compile_bytecode(ir)
        result.stats["bytecode_ms"] = (time.perf_counter() - t0) * 1000.0
        verify_image(bc.image)
    except (IRVerificationError, BytecodeError) as exc:
        raise InternalCompilerError(str(exc)) from exc
    result.ir = ir
    result.image = bc.image
    result.stats["instructions"] = bc.instruction_count
    result.stats["functions"] = len(ir.functions)
    result.stats["total_ms"] = (time.perf_counter() - start_total) * 1000.0
    return result


def _find_import_file(base_path: str, import_path: list[str]) -> Path | None:
    """Locate a file for `use a.b;` as a/b.सूत्र relative to base_path.

    Handles both internal (e.g. 'math') and surface (e.g. 'गणित') names
    for Devanagari file names, and supports dotted paths.
    """
    from peacock.sanskrit import surface as sans_surface

    if base_path == "<source>" or not base_path:
        return _library_file(import_path)

    base_dir = Path(base_path).parent
    # Build both internal and surface variants for robustness
    internal_rel = Path("/".join(import_path)).with_suffix(SOURCE_EXTENSION)
    # Surface variant: map each internal component to its Sanskrit surface if possible
    surface_parts = [sans_surface(p) for p in import_path]
    surface_rel = Path("/".join(surface_parts)).with_suffix(SOURCE_EXTENSION)
    candidates: list[Path | None] = [
        base_dir / internal_rel,
        base_dir / surface_rel,
        base_dir / (import_path[0] + SOURCE_EXTENSION) if len(import_path) == 1 else None,
        base_dir / (surface_parts[0] + SOURCE_EXTENSION) if len(import_path) == 1 else None,
        base_dir / "peacock_modules" / internal_rel,
        base_dir / "peacock_modules" / surface_rel,
        base_dir.parent / internal_rel if base_dir != Path(".") else None,
        base_dir.parent / surface_rel if base_dir != Path(".") else None,
    ]
    for cand in candidates:
        if cand is None:
            continue
        if cand.is_file():
            return cand
    return _library_file(import_path)


def _library_file(import_path: list[str]) -> Path | None:
    """The PEACOCK-source library shared with the native toolchain (source tree or installed data)."""
    if len(import_path) != 1:
        return None
    for root in (Path(__file__).resolve().parents[2], Path(sys.prefix) / "share" / "peacock"):
        path = root / "bootstrap" / "portable" / (import_path[0] + SOURCE_EXTENSION)
        if path.is_file():
            return path
    return None


def _resolve_file_imports(module, base_path: str, result: CompileResult, *, strict_source: bool = False) -> None:
    """Merge file-based `use` imports into `module` in-place.

    Only `use` entries whose first component is not a known builtin namespace
    are considered file imports. For each such import we locate the .सूत्र file,
    lex/parse it, recursively resolve its own imports, and merge its top-level
    declarations. File imports are kept as valid uses for qualified
    `सहायक.वर्ग` calls, and also merged flat for unqualified calls.
    If the file cannot be found we keep the use so the existing diagnostic is
    preserved. A file that is still being resolved when it is imported again is a
    cycle; a finished file may be imported from several places and is parsed once.
    """
    from . import builtins as B

    resolving: list[str] = [str(Path(base_path).resolve())] if base_path and base_path != "<source>" else []
    finished: dict[str, Any] = {}
    # file_modules maps effective import name (alias or short name) -> imported Module
    if not hasattr(module, "file_modules"):
        module.file_modules = {}
    if not hasattr(module, "native_aliases"):
        module.native_aliases = {}

    def _merge_import(imported_path: Path, parent_module, import_name: str) -> None:
        key = str(imported_path.resolve())
        if key in resolving:
            result.diagnostics.error(
                "PE3001",
                f"circular import of '{imported_path}'",
                parent_module.span if hasattr(parent_module, "span") else None,
            )
            return
        imported_mod = finished.get(key)
        if imported_mod is None:
            try:
                src = imported_path.read_text(encoding="utf-8")
            except OSError as exc:
                result.diagnostics.error("PE3006", f"cannot read import '{imported_path}': {exc}", parent_module.span if hasattr(parent_module, "span") else None)
                return
            toks, lex_diag = lex(src, str(imported_path), strict=strict_source)
            result.diagnostics.extend(lex_diag)
            if lex_diag.has_errors:
                return
            imported_mod, parse_diag = parse(toks, src, str(imported_path))
            result.diagnostics.extend(parse_diag)
            if parse_diag.has_errors:
                return
            # Recurse for nested imports first
            resolving.append(key)
            _resolve_file_imports_inner(imported_mod, str(imported_path), result)
            resolving.pop()
            finished[key] = imported_mod
        # Record for qualified access (by short name, e.g. last component of dotted import)
        parent_module.file_modules[import_name] = imported_mod
        # Also propagate its file_modules for transitive qualified? (e.g. a imports b, b imports c)
        if hasattr(imported_mod, "file_modules"):
            for k, v in imported_mod.file_modules.items():
                if k not in parent_module.file_modules:
                    parent_module.file_modules[k] = v
        # Merge declarations flat for unqualified access, checking for collisions
        # (the same declaration may arrive through more than one import path)
        merged = {id(d) for kind in ("functions", "structs", "models", "trainings") for d in getattr(parent_module, kind)}
        existing_funcs = {f.name for f in parent_module.functions}
        existing_structs = {s.name for s in parent_module.structs}
        existing_models = {m.name for m in parent_module.models}
        existing_trainings = {t.name for t in parent_module.trainings}
        for fn in imported_mod.functions:
            if id(fn) in merged:
                continue
            if fn.name in existing_funcs:
                result.diagnostics.error("PE3001", f"duplicate function '{fn.name}' from import '{imported_path}'", fn.name_span)
                continue
            parent_module.functions.append(fn)
            existing_funcs.add(fn.name)
        for st in imported_mod.structs:
            if id(st) in merged:
                continue
            if st.name in existing_structs:
                result.diagnostics.error("PE3001", f"duplicate struct '{st.name}' from import '{imported_path}'", st.name_span)
                continue
            parent_module.structs.append(st)
            existing_structs.add(st.name)
        for m in imported_mod.models:
            if id(m) in merged:
                continue
            if m.name in existing_models:
                result.diagnostics.error("PE3001", f"duplicate model '{m.name}' from import '{imported_path}'", m.name_span)
                continue
            parent_module.models.append(m)
        for tr in imported_mod.trainings:
            if id(tr) in merged:
                continue
            if tr.name in existing_trainings:
                result.diagnostics.error("PE3001", f"duplicate training '{tr.name}' from import '{imported_path}'", tr.name_span)
                continue
            parent_module.trainings.append(tr)
        # Merge builtin uses and alias maps from imported module
        used = {internalise(u.path[0]) for u in parent_module.uses if len(u.path) == 1 and not u.alias}
        for u in imported_mod.uses:
            if len(u.path) == 1 and not u.alias and internalise(u.path[0]) in B.NAMESPACES and internalise(u.path[0]) not in used:
                parent_module.uses.append(u)
                used.add(internalise(u.path[0]))
        if hasattr(imported_mod, "native_aliases"):
            if not hasattr(parent_module, "native_aliases"):
                parent_module.native_aliases = {}
            for k, v in imported_mod.native_aliases.items():
                if k not in parent_module.native_aliases:
                    parent_module.native_aliases[k] = v

    def _resolve_file_imports_inner(mod, mod_path: str, res: CompileResult) -> None:
        if not hasattr(mod, "file_modules"):
            mod.file_modules = {}
        if not hasattr(mod, "native_aliases"):
            mod.native_aliases = {}
        # Work on a snapshot so we can mutate mod.uses
        remaining = []
        own_uses = list(mod.uses)
        for use in own_uses:
            if not use.path:
                remaining.append(use)
                continue
            first = internalise(use.path[0])
            # Builtin namespace import (with optional alias)
            if first in B.NAMESPACES and len(use.path) == 1:
                if use.alias:
                    mod.native_aliases[use.alias] = first
                remaining.append(use)
                continue
            # Attempt file import (handle dotted path, last component is short name)
            found = _find_import_file(mod_path, use.path)
            if found is None:
                # Keep for semantic error reporting (unknown module)
                remaining.append(use)
                continue
            # File found: keep the use as file-module namespace for qualified calls
            remaining.append(use)
            effective = use.alias or use.path[-1]
            _merge_import(found, mod, effective)
            # Record successful file import for stats
            res.stats["modules_loaded"] = res.stats.get("modules_loaded", 0) + 1
        # _merge_import appended the built-in modules that the imported files need.
        mod.uses = remaining + mod.uses[len(own_uses):]

    _resolve_file_imports_inner(module, base_path, result)


def parse_source(source: str, path: str = "<source>") -> tuple[Any, DiagnosticBag, list]:
    tokens, lex_diag = lex(source, path)
    if lex_diag.has_errors:
        return None, lex_diag, tokens
    module, parse_diag = parse(tokens, source, path)
    lex_diag.extend(parse_diag)
    return module, lex_diag, tokens
