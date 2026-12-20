"""Differential bridges to the PEACOCK-native tokenizer and parser kernels.

`selfhost/parser.सूत्र` contains the PEACOCK-written lexer (`lex`) and the
declaration parser (`parse_program`), which prints a canonical AST digest.
Python remains authoritative; these bridges drive the kernel and compare:

* ``shadow_tokenizer_check`` — token-stream parity (``kind|text`` per token)
  between the kernel's ``lex`` and `peacock.compiler.lexer`.
* ``shadow_parser_check`` — canonical AST parity between the kernel's
  ``parse_program`` output and a Python-side renderer that mirrors the
  kernel's ``node()`` / ``वृक्षनाम`` / ``अंशनाम`` naming rules exactly.

The renderer recovers raw source lexemes from node spans: the Python AST
stores *internalised* identifiers (``SOURCE_TO_INTERNAL``), which is
ambiguous for source-level Latin identifiers that collide with internal
names (e.g. a variable literally called ``label``), so the exact bytes the
kernel tokenized are re-read from the span whenever the stored value is an
internal name.

(Test-side twin: ``tests/integration/ast_digest.py`` renders the same
canonical format for the 15-file parser corpus.  Both renderers are pinned
to the kernel's output, so divergence fails one of the two harnesses.)

Both checks are strict: any divergence raises ``SelfHostParserMismatch``.
The renderer covers the declaration/expression subset exercised by the
bootstrap mini-corpus (hello / xor / tour); unsupported constructs raise
with an explicit message so the subset grows deliberately.
"""

from __future__ import annotations

import io
import re
from pathlib import Path
from peacock.sources import source_root

from .diagnostics import DiagnosticBag

_REPO_ROOT = source_root()
_PARSER_LIB = _REPO_ROOT / "selfhost" / "parser.सूत्र"
_CHUNK = 400

# Keyword vocabulary of the kernel's `lex` (selfhost/parser.सूत्र).
KERNEL_KEYWORDS = frozenset(
    {
        "प्रकरण", "उपयोग", "रूपेण", "कार्य", "स्थापय", "परिवर्तनीय", "यदि",
        "अन्यथा", "यावत्", "प्रति", "मध्ये", "प्रत्यानय", "विच्छिन्दु",
        "अनुवर्तय", "संघटन", "प्रतिमान", "अभ्यास", "अधिकार", "यत्न",
        "गृह्ण", "अन्ते", "क्षिप", "निश्चिनु", "सत्य", "असत्य", "तथा",
        "वा", "न",
    }
)

# वृक्षनाम — node-name mapping applied by the kernel's `node()`.
_TREE_NAMES = {
    "ann": "प्रकाराङ्कन",
    "arg": "तर्क",
    "assign": "नियोजन",
    "b": "द्वि",
    "block": "खण्ड",
    "call": "आह्वान",
    "cap": "अधिकार",
    "error": "दोष",
    "expr": "अभिव्यक्ति",
    "field": "क्षेत्र",
    "layer": "स्तर",
    "list": "सूची",
    "opt": "विकल्प",
    "param": "प्राचल",
    "params": "प्राचलावली",
    "ret": "प्रत्यागत",
    "sym": "प्रतीक",
    "t": "प्रकार",
    "tylist": "सूचीप्रकार",
    "u": "एक",
}

# अंशनाम — part-name mapping applied by the kernel's `node()` to each part.
_PART_NAMES = {
    "x": "क्ष",
    "y": "य",
    "a": "अ",
    "b": "ब",
    "c": "च",
    "t": "त",
    "r": "र",
    "g": "ग",
    "e": "घाताधार",
    "x0": "क्ष०",
    "x1": "क्ष१",
    "y0": "य०",
    "y1": "य१",
}

_DEV_DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")

_TOKEN_PROBE_CACHE: dict[str, list[str]] = {}
_AST_PROBE_CACHE: dict[str, str] = {}


class SelfHostParserMismatch(RuntimeError):
    """Raised when the PEACOCK tokenizer/parser kernel disagrees with Python."""


def _chunked_expr(text: str) -> str:
    """Build a PEACOCK string literal expression in chunks (PE1021/PE1002 safe)."""
    parts = [text[i : i + _CHUNK] for i in range(0, len(text), _CHUNK)] or [""]

    def esc(part: str) -> str:
        return (
            part.replace("\\", "\\\\")
            .replace('"', '\\"')
            .replace("\n", "\\n")
            .replace("\r", "\\r")
            .replace("\t", "\\t")
        )

    return " + ".join(f'"{esc(p)}"' for p in parts)


def _run_kernel_main(main_body: str) -> str:
    """Compile `selfhost/parser.सूत्र` with a generated main and run it on the VM."""
    from peacock.compiler.pipeline import compile_source
    from peacock.runtime.host import HostPolicy
    from peacock.runtime.vm import VM

    library = _PARSER_LIB.read_text(encoding="utf-8")
    marker = "कार्य मुख्य() -> एकक {"
    idx = library.rfind(marker)
    if idx < 0:
        raise SelfHostParserMismatch("parser library missing main")
    combined = library[:idx] + "कार्य मुख्य() -> एकक {\n" + main_body + "\n}\n"
    compiled = compile_source(combined, "<selfhost-parser-shadow>", optimize_ir=False)
    if not compiled.ok:
        raise SelfHostParserMismatch(
            "generated parser shadow failed to compile: "
            + compiled.diagnostics.render_all(combined)
        )
    out = io.StringIO()
    try:
        VM(compiled.image, HostPolicy(root=str(_REPO_ROOT), max_steps=20_000_000), stdout=out).run()
    except Exception as exc:
        raise SelfHostParserMismatch(f"PEACOCK parser kernel failed: {exc}") from exc
    return out.getvalue()


# ---------------------------------------------------------------------------
# Kernel probes
# ---------------------------------------------------------------------------

def _kernel_token_lines(source: str) -> list[str]:
    if source in _TOKEN_PROBE_CACHE:
        return _TOKEN_PROBE_CACHE[source]
    body = (
        f"    स्थापय src = {_chunked_expr(source)};\n"
        "    स्थापय tokens = पदच्छेद(src);\n"
        "    प्रति t मध्ये tokens {\n"
        '        मुद्रय(t.प्रकारक + "|" + t.पाठ्य);\n'
        "    }"
    )
    text = _run_kernel_main(body)
    lines = text.splitlines()
    _TOKEN_PROBE_CACHE[source] = lines
    return lines


def _kernel_ast(source: str) -> str:
    if source in _AST_PROBE_CACHE:
        return _AST_PROBE_CACHE[source]
    body = (
        f"    स्थापय src = {_chunked_expr(source)};\n"
        "    स्थापय tokens = पदच्छेद(src);\n"
        "    स्थापय p = विश्लेषक(tokens, ०, src);\n"
        "    विश्लेषण_कार्यक्रम(p);"
    )
    text = _run_kernel_main(body).strip()
    _AST_PROBE_CACHE[source] = text
    return text


# ---------------------------------------------------------------------------
# Python-side token classification (mirrors the kernel's kind vocabulary)
# ---------------------------------------------------------------------------

def _py_token_lines(source: str, path: str = "<source>") -> list[str]:
    from .lexer import lex as py_lex
    from .tokens import TokenKind

    tokens, diag = py_lex(source, path)
    if isinstance(diag, DiagnosticBag) and diag.has_errors:
        raise SelfHostParserMismatch("python lex failed: " + diag.render_all(source))
    lines: list[str] = []
    for tok in tokens:
        kind = tok.kind
        if kind is TokenKind.INT:
            k = "पूर्णीकरण"
        elif kind is TokenKind.FLOAT:
            k = "दशमलवीकरण"
        elif kind is TokenKind.STRING:
            k = "पाठ्यीकरण"
        elif kind is TokenKind.EOF:
            k = "eof"
        elif kind is TokenKind.IDENT:
            k = "id"
        elif tok.text in KERNEL_KEYWORDS:
            k = "kw"
        elif tok.text.isascii():
            # Operators are ASCII in both lexers.
            k = "op"
        else:
            # Reserved-future keywords (सूचीभेद, मिलान, ...) are plain
            # identifiers for the kernel, which does not reserve them.
            k = "id"
        lines.append(f"{k}|{tok.text}")
    return lines


# ---------------------------------------------------------------------------
# Raw-lexeme recovery
# ---------------------------------------------------------------------------

def _is_internal(stored: str) -> bool:
    from peacock.sanskrit import INTERNAL_TO_SOURCE

    return stored in INTERNAL_TO_SOURCE


def _surface(stored: str) -> str:
    from peacock.sanskrit import INTERNAL_TO_SOURCE

    return INTERNAL_TO_SOURCE.get(stored, stored)


def _raw(stored: str, span, source: str, pattern: str | None = None) -> str:
    """Recover the source lexeme for an internalised identifier.

    The Python AST stores ``SOURCE_TO_INTERNAL`` values.  When the stored
    value is an internal name it is ambiguous with a source-level Latin
    identifier of the same spelling (source ``label`` and source ``नामपट्ट``
    both store ``label``), so the exact bytes the kernel tokenized are
    re-read from the node span.  Non-lexicon identifiers are already raw.
    """
    if not _is_internal(stored):
        return stored
    if span is None:
        return _surface(stored)
    text = source[span.start : span.end]
    if pattern is not None:
        m = re.search(pattern, text)
        if m:
            return m.group(1)
    return text.strip()


# ---------------------------------------------------------------------------
# Python-side AST renderer (mirrors node()/वृक्षनाम/अंशनाम exactly)
# ---------------------------------------------------------------------------

def _tree(name: str, parts: list[str]) -> str:
    title = _TREE_NAMES.get(name, name)
    if not parts:
        return f"({title})"
    mapped = [_PART_NAMES.get(p, p) if isinstance(p, str) else p for p in parts]
    return "(" + title + " " + " ".join(mapped) + ")"


def _render_type(ty, source: str) -> str:
    from .ast_nodes import ListTypeExpr, NamedTypeExpr, TensorTypeExpr

    if isinstance(ty, TensorTypeExpr):
        dtype = _raw(ty.dtype, getattr(ty, "dtype_span", None), source)
        parts = [dtype]
        if ty.shape is not None:
            shape_span = getattr(ty, "shape_span", None)
            if shape_span is not None:
                raw = re.findall(
                    r"[0-9०-९]+", source[shape_span.start : shape_span.end]
                )
                if raw:
                    dims = raw
                else:
                    dims = [str(d).translate(_DEV_DIGITS) for d in ty.shape]
            else:
                dims = [str(d).translate(_DEV_DIGITS) for d in ty.shape]
            parts.append(_tree("आकृति", dims))
        return _tree("आयामीकरण", parts)
    if isinstance(ty, ListTypeExpr):
        return _tree("tylist", [_render_type(ty.element, source)])
    if isinstance(ty, NamedTypeExpr):
        name = _raw(ty.name, ty.span, source, r"^([^\s<]+)")
        if ty.args:
            return _tree("t", [name] + [_render_type(a, source) for a in ty.args])
        return _tree("t", [name])
    raise SelfHostParserMismatch(
        f"renderer subset: unsupported type node {type(ty).__name__}"
    )


def _render_expr(e, source: str) -> str:
    from . import ast_nodes as A

    if isinstance(e, A.IntLit):
        return _tree("पूर्णीकरण", [])
    if isinstance(e, A.FloatLit):
        return _tree("दशमलवीकरण", [])
    if isinstance(e, A.StringLit):
        return _tree("पाठ्यीकरण", [])
    if isinstance(e, A.BoolLit):
        return _tree("सत्य" if e.value else "असत्य", [])
    if isinstance(e, A.Name):
        return _tree("नाम", [_raw(e.ident, e.span, source)])
    if isinstance(e, A.Unary):
        operator = "न" if e.op == "not" else e.op
        return _tree("u", [operator, _render_expr(e.operand, source)])
    if isinstance(e, A.Binary):
        operator = {"and": "तथा", "or": "वा"}.get(e.op, e.op)
        return _tree(
            "b", [operator, _render_expr(e.left, source), _render_expr(e.right, source)]
        )
    if isinstance(e, A.RangeExpr):
        return _tree(
            "परिसर", [_render_expr(e.start, source), _render_expr(e.end, source)]
        )
    if isinstance(e, A.ListLit):
        return _tree("list", [_render_expr(x, source) for x in e.elements])
    if isinstance(e, A.Call):
        parts = [_render_expr(e.callee, source)]
        names = list(e.arg_names) + [None] * (len(e.args) - len(e.arg_names))
        for name, arg in zip(names, e.args):
            label = "_" if name is None else _raw(str(name), None, source)
            parts.append(_tree("arg", [label, _render_expr(arg, source)]))
        return _tree("call", parts)
    if isinstance(e, A.Field):
        return _tree(
            "field",
            [_render_expr(e.base, source), _raw(e.name, e.name_span, source)],
        )
    if isinstance(e, A.Index):
        return _tree(
            "सूचक", [_render_expr(e.base, source), _render_expr(e.index, source)]
        )
    raise SelfHostParserMismatch(
        f"renderer subset: unsupported expression node {type(e).__name__}"
    )


def _render_stmt(s, source: str) -> str:
    from . import ast_nodes as A

    if isinstance(s, A.Block):
        return _tree("block", [_render_stmt(x, source) for x in s.statements])
    if isinstance(s, A.LetStmt):
        parts: list[str] = []
        if s.mutable:
            parts.append("परिवर्तनीय")
        parts.append(
            _raw(s.name, s.span, source, r"स्थापय\s+(?:परिवर्तनीय\s+)?([^:\s=]+)")
        )
        if s.annotation is not None:
            parts.append(_tree("ann", [_render_type(s.annotation, source)]))
        parts.append(_render_expr(s.init, source))
        return _tree("स्थापय", parts)
    if isinstance(s, A.AssignStmt):
        return _tree(
            "assign",
            [s.op, _render_expr(s.target, source), _render_expr(s.value, source)],
        )
    if isinstance(s, A.ExprStmt):
        return _tree("expr", [_render_expr(s.expr, source)])
    if isinstance(s, A.IfStmt):
        parts = [_render_expr(s.condition, source), _render_stmt(s.then_block, source)]
        if s.else_branch is not None:
            parts.append(_render_stmt(s.else_branch, source))
        return _tree("यदि", parts)
    if isinstance(s, A.WhileStmt):
        return _tree(
            "यावत्", [_render_expr(s.condition, source), _render_stmt(s.body, source)]
        )
    if isinstance(s, A.ForStmt):
        return _tree(
            "प्रति",
            [
                _raw(s.name, s.span, source, r"प्रति\s+(\S+)\s+मध्ये"),
                _render_expr(s.iterable, source),
                _render_stmt(s.body, source),
            ],
        )
    if isinstance(s, A.ReturnStmt):
        return _tree(
            "प्रत्यानय",
            [] if s.value is None else [_render_expr(s.value, source)],
        )
    if isinstance(s, A.BreakStmt):
        return _tree("विच्छिन्दु", [])
    if isinstance(s, A.ContinueStmt):
        return _tree("अनुवर्तय", [])
    if isinstance(s, A.CapabilityStmt):
        caps = [
            _raw(name, sp, source)
            for name, sp in zip(s.capabilities, list(s.spans) + [None] * len(s.capabilities))
        ]
        return _tree("cap", caps)
    if isinstance(s, A.ThrowStmt):
        return _tree("क्षिप", [_render_expr(s.value, source)])
    if isinstance(s, A.TryStmt):
        parts = [_render_stmt(s.body, source)]
        if s.catch_name is not None:
            parts.append(
                _raw(s.catch_name, s.span, source, r"गृह्ण\s*\(\s*([^\s)]+)")
            )
        if s.catch_body is not None:
            parts.append(_render_stmt(s.catch_body, source))
        if s.finally_body is not None:
            parts.append(_tree("अन्ते", [_render_stmt(s.finally_body, source)]))
        return _tree("यत्न", parts)
    if isinstance(s, A.AssertStmt):
        parts = [_render_expr(s.condition, source)]
        if s.message is not None:
            parts.append(_render_expr(s.message, source))
        return _tree("निश्चिनु", parts)
    raise SelfHostParserMismatch(
        f"renderer subset: unsupported statement node {type(s).__name__}"
    )


def _render_layer(layer, source: str) -> str:
    name = _raw(layer.name, layer.span, source, r"^([^\s(]+)")
    parts = [name]
    for arg in layer.args:
        arg_name = _raw(arg.name, arg.span, source, r"^([^:\s]+)")
        if arg.symbol is not None:
            sym = _raw(arg.symbol, arg.span, source, r":\s*([^\s,)]+)")
            parts.append(_tree("arg", [arg_name, _tree("sym", [sym])]))
        else:
            parts.append(_tree("arg", [arg_name, _render_expr(arg.value, source)]))
    return _tree("layer", parts)


def _module_name(module, source: str) -> str:
    if not module.name:
        return ""
    m = re.search(r"प्रकरण\s+([^\s;]+)", source)
    if m:
        return m.group(1)
    return _surface(module.name)


def _render_module(module, source: str) -> str:
    lines: list[str] = [f"(प्रकरण {_module_name(module, source)})"]
    for use in module.uses:
        text = source[use.span.start : use.span.end]
        m = re.search(r"उपयोग\s+([^\s;]+)", text) or re.match(r"\s*([^\s;]+)", text)
        if m:
            path = m.group(1)
        else:
            path = ".".join(_surface(p) for p in use.path)
        parts = [path]
        if use.alias is not None:
            parts.append("रूपेण")
            parts.append(_raw(use.alias, use.span, source, r"रूपेण\s+([^\s;]+)"))
        lines.append(_tree("उपयोग", parts))
    for st in module.structs:
        name = _raw(st.name, st.name_span, source)
        parts = [name]
        for f in st.fields:
            fname = _raw(f.name, f.span, source, r"^([^:\s]+)")
            parts.append(_tree("field", [fname, _render_type(f.annotation, source)]))
        lines.append(_tree("संघटन", parts))
    for fn in module.functions:
        ret = (
            _render_type(fn.return_type, source)
            if fn.return_type is not None
            else _tree("t", ["एकक"])
        )
        params = _tree(
            "params",
            [
                _tree(
                    "param",
                    [
                        _raw(p.name, p.span, source, r"^([^:\s]+)"),
                        _render_type(p.annotation, source),
                    ],
                )
                for p in fn.params
            ],
        )
        fname = _raw(fn.name, fn.name_span, source)
        lines.append(
            _tree(
                "कार्य",
                [fname, params, _tree("ret", [ret]), _render_stmt(fn.body, source)],
            )
        )
    for model in module.models:
        name = _raw(model.name, model.name_span, source)
        parts = [name]
        for f in model.inputs:
            fname = _raw(f.name, f.span, source, r"^([^:\s]+)")
            parts.append(_tree("निवेश", [fname, _render_type(f.annotation, source)]))
        for f in model.outputs:
            fname = _raw(f.name, f.span, source, r"^([^:\s]+)")
            parts.append(_tree("निर्गम", [fname, _render_type(f.annotation, source)]))
        parts.append(_tree("क्रम", [_render_layer(l, source) for l in model.layers]))
        lines.append(_tree("प्रतिमान", parts))
    for training in module.trainings:
        name = _raw(training.name, training.name_span, source)
        parts = [name]
        for f in training.fields:
            fname = _raw(f.name, f.span, source, r"^([^:\s]+)")
            parts.append(_tree("opt", [fname, _render_expr(f.value, source)]))
        lines.append(_tree("अभ्यास", parts))
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Public checks
# ---------------------------------------------------------------------------

def _first_diff(expected: list[str], actual: list[str]) -> str:
    for i, (a, b) in enumerate(zip(expected, actual)):
        if a != b:
            return f"line {i + 1}: expected {a!r} != actual {b!r}"
    if len(expected) != len(actual):
        return f"length {len(expected)} != {len(actual)}"
    return "unknown"


def shadow_tokenizer_check(source: str, path: str = "<source>") -> dict:
    """Token-stream parity: kernel `lex` vs the Python lexer."""
    kernel_lines = _kernel_token_lines(source)
    py_lines = _py_token_lines(source, path)
    if kernel_lines != py_lines:
        raise SelfHostParserMismatch(
            "token stream mismatch: " + _first_diff(py_lines, kernel_lines)
        )
    return {"tokens": len(py_lines), "verified": True}


def shadow_parser_check(source: str, path: str = "<source>") -> dict:
    """Canonical AST parity: kernel `parse_program` vs the Python renderer."""
    from .lexer import lex as py_lex
    from .parser import parse as py_parse

    kernel_ast = _kernel_ast(source)
    tokens, lex_diag = py_lex(source, path)
    if lex_diag.has_errors:
        raise SelfHostParserMismatch(
            "python lex failed: " + lex_diag.render_all(source)
        )
    module, parse_diag = py_parse(tokens, source, path)
    if parse_diag.has_errors:
        raise SelfHostParserMismatch(
            "python parse failed: " + parse_diag.render_all(source)
        )
    py_ast = _render_module(module, source)
    if kernel_ast.strip() != py_ast.strip():
        raise SelfHostParserMismatch(
            "AST mismatch: "
            + _first_diff(py_ast.splitlines(), kernel_ast.splitlines())
        )
    return {
        "parse_cases": (
            len(module.functions)
            + len(module.structs)
            + len(module.models)
            + len(module.trainings)
            + len(module.uses)
        ),
        "verified": True,
    }
