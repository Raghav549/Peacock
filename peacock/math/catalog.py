"""Expanded native command catalog for PEACOCK 0.15.0 (reference runtime).

The original 174 natives remain unchanged.  This module adds four systematic
families with Sanskrit technical names:

* ``anka`` (अङ्क): indexed primes, factorials, unit fractions and radicals;
* ``tarka`` (तर्क): all 256 ternary Boolean truth functions.

Every command is a distinct operation with an explicit signature, Sanskrit
documentation, a Sanskrit source example and an executable binding.  The
Python reference compiler, type checker and VM dispatch these commands.  The
standalone ``सङ्कलक`` compiler still implements the original 174 portable
natives; this boundary is documented in ``docs/sankalak.md`` and
``research/commands.md``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

DEVA = str.maketrans("0123456789", "०१२३४५६७८९")


def deva(n: int | str) -> str:
    return str(n).translate(DEVA)


class CommandArgumentError(ValueError):
    """Raised when a catalog command receives the wrong arity or types."""


@dataclass(frozen=True, slots=True)
class CommandSpec:
    name: str
    namespace: str
    member: str
    namespace_source: str
    member_source: str
    source: str
    params: tuple[tuple[str, str], ...]
    returns: str
    doc_en: str
    doc_sa: str
    example: str
    family: str
    provenance: str
    binding: dict[str, Any]

    @property
    def arity(self) -> int:
        return len(self.params)


def _first_primes(count: int) -> list[int]:
    limit = 16 if count < 6 else int(count * (math.log(count) + math.log(math.log(count)))) + 8
    while True:
        sieve = bytearray(b"\x01") * (limit + 1)
        sieve[0:2] = b"\x00\x00"
        for p in range(2, int(limit ** 0.5) + 1):
            if sieve[p]:
                sieve[p * p : limit + 1 : p] = b"\x00" * (((limit - p * p) // p) + 1)
        primes = [i for i, flag in enumerate(sieve) if flag]
        if len(primes) >= count:
            return primes[:count]
        limit *= 2


def _nth_prime(n: int) -> int:
    # Small direct cache keeps lookup cheap without sharing state with symbols.py.
    sieve_limit = 16 if n < 6 else int(n * (math.log(n) + math.log(math.log(n)))) + 8
    while True:
        sieve = bytearray(b"\x01") * (sieve_limit + 1)
        sieve[0:2] = b"\x00\x00"
        for p in range(2, int(sieve_limit ** 0.5) + 1):
            if sieve[p]:
                sieve[p * p : sieve_limit + 1 : p] = b"\x00" * (((sieve_limit - p * p) // p) + 1)
        primes = [i for i, flag in enumerate(sieve) if flag]
        if len(primes) >= n:
            return primes[n - 1]
        sieve_limit *= 2


#: Namespace source spellings are kept here as data; the compiler's vocabulary
#: table maps them and the generated member names through peacock.sanskrit.
NAMESPACE_SOURCE = {"anka": "अङ्क", "tarka": "तर्क"}
MEMBER_SOURCE = {
    "anka": {
        "abhaajya": "अभाज्य",
        "kramagunana": "क्रमगुणन",
        "bhinnanka": "भिन्नाङ्क",
        "ankamoola": "अङ्कमूल",
    },
    "tarka": {"satyatrika": "सत्यत्रिक"},
}


def _add(
    commands: dict[str, CommandSpec],
    namespace: str,
    member_base: str,
    index: int,
    returns: str,
    params: tuple[tuple[str, str], ...],
    doc_en: str,
    doc_sa: str,
    example: str,
    family: str,
    binding: dict[str, Any],
) -> None:
    member = f"{member_base}_{index}"
    source_member = f"{MEMBER_SOURCE[namespace][member_base]}_{deva(index)}"
    namespace_source = NAMESPACE_SOURCE[namespace]
    spec = CommandSpec(
        name=f"{namespace}.{member}",
        namespace=namespace,
        member=member,
        namespace_source=namespace_source,
        member_source=source_member,
        source=f"{namespace_source}.{source_member}",
        params=params,
        returns=returns,
        doc_en=doc_en,
        doc_sa=doc_sa,
        example=example,
        family=family,
        provenance="conventional",
        binding=binding,
    )
    if spec.name in commands:
        raise RuntimeError(f"duplicate command {spec.name}")
    commands[spec.name] = spec


def _build() -> dict[str, CommandSpec]:
    commands: dict[str, CommandSpec] = {}

    primes = _first_primes(300)
    for n, prime in enumerate(primes, 1):
        _add(
            commands, "anka", "abhaajya", n, "I", (),
            f"Return the {n}th prime number ({prime}) in the PEACOCK indexed-prime command family.",
            f"अभाज्यसंख्या {deva(n)} (मूल्यम् {deva(prime)}) प्रत्यानयति।",
            f"अङ्क.अभाज्य_{deva(n)}()",
            "primes",
            {"op": "nth_prime", "n": n},
        )

    for n in range(2, 151):
        _add(
            commands, "anka", "kramagunana", n, "I", (),
            f"Return {n}! (the product 1*2*...*{n}) as an arbitrary-precision integer.",
            f"क्रमगुणनम् {deva(n)}! इत्यस्य मूल्यं प्रत्यानयति।",
            f"अङ्क.क्रमगुणन_{deva(n)}()",
            "factorials",
            {"op": "factorial", "n": n},
        )

    for n in range(2, 201):
        _add(
            commands, "anka", "bhinnanka", n, "F", (),
            f"Return the unit fraction 1/{n} as a binary64 Float.",
            f"एकभागम् १/{deva(n)} दशमलवरूपेण प्रत्यानयति।",
            f"अङ्क.भिन्नाङ्क_{deva(n)}()",
            "unit-fractions",
            {"op": "unit_fraction", "n": n},
        )

    for n in range(2, 251):
        _add(
            commands, "anka", "ankamoola", n, "F", (),
            f"Return the principal square root of {n} as a binary64 Float.",
            f"{deva(n)} इत्यस्य धनात्मकं वर्गमूलं प्रत्यानयति।",
            f"अङ्क.अङ्कमूल_{deva(n)}()",
            "radicals",
            {"op": "radical", "n": n},
        )

    param_names = (("a", "B"), ("b", "B"), ("c", "B"))
    for index in range(256):
        bits = [bool((index >> pos) & 1) for pos in range(8)]
        bit_text = "".join("१" if bit else "०" for bit in bits)
        _add(
            commands, "tarka", "satyatrika", index, "B", param_names,
            f"Evaluate ternary Boolean truth table #{index}: bits {bit_text} for input order (F,F,F)..(T,T,T).",
            f"त्रिचरसत्यफलम् {deva(index)} (सत्यसारणी {bit_text}) त्रीणि सत्यतामूल्यानि गृहीत्वा फलं प्रत्यानयति।",
            f"तर्क.सत्यत्रिक_{deva(index)}(सत्य, असत्य, सत्य)",
            "truth-functions",
            {"op": "truth3", "index": index},
        )

    return commands


COMMANDS: dict[str, CommandSpec] = _build()


def family_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for spec in COMMANDS.values():
        counts[spec.family] = counts.get(spec.family, 0) + 1
    return counts


def commands_by_family() -> dict[str, list[CommandSpec]]:
    result: dict[str, list[CommandSpec]] = {}
    for spec in COMMANDS.values():
        result.setdefault(spec.family, []).append(spec)
    return result


def invoke(name: str, args: list | tuple) -> Any:
    """Execute a catalog command with strict arity/type checks."""

    try:
        spec = COMMANDS[name]
    except KeyError as exc:
        raise CommandArgumentError(f"unknown PEACOCK command '{name}'") from exc
    if spec.arity != len(args):
        raise CommandArgumentError(
            f"{spec.source} expects {spec.arity} argument(s), got {len(args)}"
        )
    op = spec.binding["op"]
    if op == "truth3":
        a, b, c = args
        if not all(isinstance(value, bool) for value in (a, b, c)):
            raise CommandArgumentError(f"{spec.source} expects three सत्यता values")
        position = (4 if a else 0) + (2 if b else 0) + (1 if c else 0)
        return bool((int(spec.binding["index"]) >> position) & 1)
    if op == "nth_prime":
        return _nth_prime(int(spec.binding["n"]))
    if op == "factorial":
        return math.factorial(int(spec.binding["n"]))
    if op == "unit_fraction":
        return 1.0 / int(spec.binding["n"])
    if op == "radical":
        return math.sqrt(int(spec.binding["n"]))
    raise CommandArgumentError(f"unknown catalog binding op '{op}'")


def expected_value(spec: CommandSpec) -> Any:
    """Value produced by invoking *spec* on its canonical example arguments."""

    if spec.binding["op"] == "truth3":
        return invoke(spec.name, [True, False, True])
    return invoke(spec.name, [])
