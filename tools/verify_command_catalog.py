#!/usr/bin/env python3
"""Verify the expanded PEACOCK native command catalog."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from peacock.compiler import builtins as B  # noqa: E402
from peacock.compiler.pipeline import compile_source  # noqa: E402
from peacock.math import catalog as C  # noqa: E402
from peacock.math.catalog import CommandArgumentError  # noqa: E402
from peacock.sanskrit import internalise, surface  # noqa: E402

REGISTRY = ROOT / "research" / "commands.json"
TYPE_MAP = {"I": B.I, "F": B.F, "B": B.B}


class CheckFailure(AssertionError):
    pass


def check(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailure(message)


def independent_prime(n: int) -> int:
    count = 0
    candidate = 2
    while True:
        is_prime = True
        divisor = 2
        while divisor * divisor <= candidate:
            if candidate % divisor == 0:
                is_prime = False
                break
            divisor += 1
        if is_prime:
            count += 1
            if count == n:
                return candidate
        candidate += 1


def has_devanagari(text: str) -> bool:
    return any(0x0900 <= ord(ch) <= 0x097F for ch in text)


def independent_expected(spec: C.CommandSpec) -> list[tuple[tuple, object]]:
    """Return independent (args, expected) pairs for a command."""

    binding = spec.binding
    if spec.returns == "B":
        index = binding["index"]
        pairs = []
        for pos in range(8):
            a = bool((pos >> 2) & 1)
            b = bool((pos >> 1) & 1)
            c = bool(pos & 1)
            expected = bool((index >> pos) & 1)
            pairs.append(((a, b, c), expected))
        return pairs
    n = binding["n"]
    if binding["op"] == "nth_prime":
        return [((), independent_prime(n))]
    if binding["op"] == "factorial":
        return [((), math.factorial(n))]
    if binding["op"] == "unit_fraction":
        return [((), 1.0 / n)]
    if binding["op"] == "radical":
        return [((), math.sqrt(n))]
    raise CheckFailure(f"unknown binding op {binding['op']}")


def verify() -> dict:
    payload = json.loads(REGISTRY.read_text(encoding="utf-8"))
    entries = payload["commands"]
    check(payload["schema"] == 1, "unexpected manifest schema")
    check(payload["new_command_count"] == len(entries), "manifest count mismatch")
    check(len(entries) == len(C.COMMANDS), "manifest/catalog size mismatch")
    check(payload["total_native_count"] == 174 + len(entries), "total count mismatch")
    check(len(B.NATIVES) >= 1001, f"only {len(B.NATIVES)} native commands; need > 1,000")
    original = sorted(set(B.NATIVES) - set(C.COMMANDS))
    check(len(original) == 174, f"expected 174 original natives, found {len(original)}")
    check(payload["family_counts"] == C.family_counts(), "family counts mismatch")

    seen_sources: set[str] = set()
    seen_examples: set[str] = set()
    seen_docs: set[str] = set()
    truth_tables: set[tuple[bool, ...]] = set()
    family_values: dict[str, list] = {}
    semantics: dict[str, set] = {}

    for spec in C.COMMANDS.values():
        label = spec.name
        # Manifest completeness.
        check(spec.name in B.NATIVES, f"{label}: missing from NATIVES")
        check(spec.name in B.NATIVE_DOCS, f"{label}: missing from NATIVE_DOCS")
        check(bool(spec.doc_en and spec.doc_sa and spec.example), f"{label}: empty documentation/example")
        check(has_devanagari(spec.doc_sa), f"{label}: Sanskrit documentation lacks Devanagari")
        check(spec.example.startswith(spec.source + "("), f"{label}: example does not call the command")
        check(spec.provenance == "conventional", f"{label}: unexpected provenance")
        check(spec.source == f"{spec.namespace_source}.{spec.member_source}", f"{label}: source mismatch")
        check(spec.source not in seen_sources, f"{label}: duplicate source spelling")
        seen_sources.add(spec.source)
        check(spec.doc_en not in seen_docs or len(C.COMMANDS) < 1000, f"{label}: duplicate English doc")
        seen_docs.add(spec.doc_en)
        check(spec.example not in seen_examples, f"{label}: duplicate example")
        seen_examples.add(spec.example)

        # Sanskrit vocabulary round-trip.
        check(internalise(spec.namespace_source) == spec.namespace, f"{label}: namespace internalise mismatch")
        check(surface(spec.namespace) == spec.namespace_source, f"{label}: namespace surface mismatch")
        check(internalise(spec.member_source) == spec.member, f"{label}: member internalise mismatch")
        check(surface(spec.member) == spec.member_source, f"{label}: member surface mismatch")
        check(surface(spec.name) == spec.source, f"{label}: full surface mismatch")

        # Signature and static overload resolution.
        sigs = B.NATIVES[spec.name]
        check(len(sigs) == 1, f"{label}: expected one signature")
        sig = sigs[0]
        check(sig.capability is None, f"{label}: unexpected capability")
        check(sig.returns == TYPE_MAP[spec.returns], f"{label}: return type mismatch")
        check(len(sig.params) == len(spec.params), f"{label}: parameter count mismatch")
        for param, (pname, ptype) in zip(sig.params, spec.params):
            check(param.name == pname, f"{label}: parameter name mismatch")
            check(param.ty == TYPE_MAP[ptype], f"{label}: parameter type mismatch")
        valid_types = [TYPE_MAP[ptype] for _, ptype in spec.params]
        check(B.resolve_overload(sigs, valid_types) is not None, f"{label}: valid call rejected")
        wrong_arity = [*valid_types, B.I]
        check(B.resolve_overload(sigs, wrong_arity) is None, f"{label}: wrong arity accepted")
        if spec.returns == "B":
            check(B.resolve_overload(sigs, [B.I, B.I, B.I]) is None, f"{label}: wrong argument types accepted")

        # Executable success + independent recomputation.
        pairs = independent_expected(spec)
        produced = []
        for args, expected in pairs:
            value = C.invoke(spec.name, list(args))
            check(value == expected, f"{label}: invoke mismatch ({value!r} != {expected!r})")
            produced.append(value)
        if spec.returns == "B":
            table = tuple(produced)
            check(table not in truth_tables, f"{label}: duplicate truth table")
            truth_tables.add(table)
            check(C.expected_value(spec) == produced[5], f"{label}: expected_value mismatch")
        else:
            family_values.setdefault(spec.family, []).append(produced[0])
            check(C.expected_value(spec) == produced[0], f"{label}: expected_value mismatch")

        # Runtime failure: wrong arity, and wrong types for truth functions.
        wrong = [True] * (spec.arity + 1)
        try:
            C.invoke(spec.name, wrong)
        except CommandArgumentError:
            pass
        else:
            raise CheckFailure(f"{label}: wrong arity was not rejected")
        if spec.returns == "B":
            try:
                C.invoke(spec.name, [1, 2, 3])
            except CommandArgumentError:
                pass
            else:
                raise CheckFailure(f"{label}: non-Boolean arguments were not rejected")

    check(len(truth_tables) == 256, "expected 256 distinct ternary truth tables")
    for family in ("primes", "factorials", "unit-fractions", "radicals"):
        values = family_values.get(family, [])
        check(values, f"{family}: no values")
        check(len(values) == len(set(values)), f"{family}: duplicate results")

    # Manifest entries must match the live catalog.
    by_name = {entry["name"]: entry for entry in entries}
    for spec in C.COMMANDS.values():
        entry = by_name.get(spec.name)
        check(entry is not None, f"{spec.name}: missing from manifest")
        check(entry["source"] == spec.source, f"{spec.name}: manifest source mismatch")
        check(entry["doc_sa"] == spec.doc_sa, f"{spec.name}: manifest Sanskrit doc mismatch")
        check(entry["example"] == spec.example, f"{spec.name}: manifest example mismatch")
        expected = C.expected_value(spec)
        check(entry["expected_example"] == expected, f"{spec.name}: manifest expected mismatch")

    # Every Sanskrit example must compile in one program (and thus exercise
    # namespace imports, name mapping and the type checker for all commands).
    lines = ["उपयोग अङ्क", "उपयोग तर्क", "कार्य मुख्य() -> एकक {"]
    for spec in C.COMMANDS.values():
        lines.append(f"    मुद्रय({spec.example});")
    lines.append("}")
    source = "\n".join(lines) + "\n"
    compiled = compile_source(source, "command-catalog.सूत्र")
    if not compiled.ok:
        errors = compiled.diagnostics.errors()
        raise CheckFailure(
            "catalog example program failed to compile: "
            + "; ".join(f"{d.code}: {d.message}" for d in errors[:5])
        )

    return {
        "total_natives": len(B.NATIVES),
        "original_natives": len(original),
        "new_commands": len(entries),
        "families": C.family_counts(),
        "truth_tables": len(truth_tables),
        "examples_compiled": len(entries),
    }


def main() -> int:
    try:
        summary = verify()
    except CheckFailure as exc:
        print(f"command catalog verification FAILED: {exc}", file=sys.stderr)
        return 1
    print("command catalog verified")
    print(f"  total native commands: {summary['total_natives']}")
    print(f"  original preserved: {summary['original_natives']}")
    print(f"  new commands: {summary['new_commands']}")
    print(f"  families: {summary['families']}")
    print(f"  distinct ternary truth tables: {summary['truth_tables']}")
    print(f"  examples compiled: {summary['examples_compiled']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
