#!/usr/bin/env python3
"""Verify the PEACOCK math symbol registry independently.

The checks here do not trust the generator's prose: they recompute numeric
families independently, compare every binding with its stored expectation,
validate provenance and bibliography citations, and assert global uniqueness.
"""

from __future__ import annotations

import json
import math
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from peacock.math import symbols as S  # noqa: E402
from peacock.math.symbols import PROVENANCE_CLASSES  # noqa: E402
from peacock.vyakarana.pratyahara import SHIVA_SUTRAS  # noqa: E402

REGISTRY = ROOT / "peacock" / "math" / "data" / "symbols.json"
BIB = ROOT / "research" / "references.bib"


class CheckFailure(AssertionError):
    pass


def check(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailure(message)


def independent_prime(n: int) -> int:
    """Return the n-th prime (1-indexed) by trial division."""
    if n < 1:
        raise ValueError(n)
    found = []
    candidate = 2
    while len(found) < n:
        is_prime = True
        divisor = 2
        while divisor * divisor <= candidate:
            if candidate % divisor == 0:
                is_prime = False
                break
            divisor += 1
        if is_prime:
            found.append(candidate)
        candidate += 1
    return found[-1]


def independent_fib(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def independent_pratyahara(start: str, marker: str) -> list[str]:
    """Recompute a row-local pratyāhāra directly from the row table."""
    out: list[str] = []
    started = False
    for sounds, row_marker in SHIVA_SUTRAS:
        for sound in sounds:
            if not started and sound == start:
                started = True
            if started and sound not in out:
                out.append(sound)
        if started and row_marker == marker:
            return out
        if started:
            # A marker inside a row ends the range only when it matches.
            continue
    raise CheckFailure(f"row-local pratyāhāra {start+marker} did not terminate")


def verify() -> dict:
    payload = json.loads(REGISTRY.read_text(encoding="utf-8"))
    symbols = payload["symbols"]
    check(payload["schema"] == 1, "unexpected schema")
    check(payload["count"] == len(symbols), "count field does not match symbols length")
    check(len(symbols) >= 2000, f"registry has only {len(symbols)} symbols; need >= 2000")

    # Uniqueness across the whole registry.
    for field in ("id", "glyph", "name", "definition", "definition_sa"):
        values = [entry[field] for entry in symbols]
        check(len(values) == len(set(values)), f"duplicate {field} values")
        check(all(isinstance(v, str) and v.strip() for v in values), f"empty {field}")
    for entry in symbols:
        check(entry["glyph"] == unicodedata.normalize("NFC", entry["glyph"]), "glyph not NFC")

    # Family and provenance accounting.
    families: dict[str, int] = {}
    provenance: dict[str, int] = {}
    for entry in symbols:
        families[entry["family"]] = families.get(entry["family"], 0) + 1
        provenance[entry["provenance"]] = provenance.get(entry["provenance"], 0) + 1
        check(entry["provenance"] in PROVENANCE_CLASSES, f"bad provenance {entry['provenance']}")
    check(families == payload["family_counts"], "family_counts mismatch")
    check(provenance == payload["provenance_counts"], "provenance_counts mismatch")

    # Bibliography citations: every cited key exists. Original families must not
    # borrow historical authority; attested symbols must cite at least one key.
    bib_text = BIB.read_text(encoding="utf-8")
    bib_keys = set(re.findall(r"@\w+\{([^,]+),", bib_text))
    for entry in symbols:
        citations = entry.get("citations", [])
        for key in citations:
            check(key in bib_keys, f"{entry['id']}: unknown citation key {key}")
        if entry["provenance"] == "attested":
            check(bool(citations), f"{entry['id']}: attested symbol has no citation")
        if entry["provenance"] == "peacock-original":
            check(not citations, f"{entry['id']}: peacock-original symbol cites a historical source")

    # Load through the public API and check lookup/evaluation of every entry.
    loaded = S.load_symbols()
    check(len(loaded) == len(symbols), "loader size mismatch")
    truth_tables: set[tuple[bool, ...]] = set()
    by_id = {entry["id"]: entry for entry in symbols}
    for entry in symbols:
        symbol = S.lookup(entry["id"])
        if symbol.is_function:
            # Order: (F,F,F), (F,F,T), ..., (T,T,T).
            table = tuple(
                S.evaluate(symbol, a, b, c)
                for a in (False, True)
                for b in (False, True)
                for c in (False, True)
            )
            check(list(table) == entry["expected"], f"{entry['id']}: truth table mismatch")
            check(table not in truth_tables, f"{entry['id']}: duplicate truth table")
            truth_tables.add(table)
        else:
            value = S.evaluate(symbol)
            check(value == entry["expected"], f"{entry['id']}: binding != expected ({value!r} vs {entry['expected']!r})")

    check(len(truth_tables) == 256, "expected exactly 256 distinct truth tables")

    # Attested families: independent spot/structural checks.
    arya = {entry["glyph"]: entry["expected"] for entry in symbols if entry["family"] == "aryabhata-numeration"}
    check(len(arya) == 297, "Āryabhaṭa family must contain 297 syllables")
    check(arya["क"] == 1 and arya["ख"] == 2 and arya["म"] == 25, "varga values wrong")
    check(arya["य"] == 30 and arya["र"] == 40 and arya["ह"] == 100, "avarga values wrong")
    check(arya["कि"] == 100 and arya["गि"] == 300 and arya["ङु"] == 50000, "vowel place values wrong")
    # Clark's worked example: ca ya gi yi ṅu śu chlṛ = 57,753,336.
    worked = (
        arya["च"] + arya["य"] + arya["गि"] + arya["यि"]
        + arya["ङु"] + arya["शु"] + (7 + 50) * (100 ** 3)
    )
    check(worked == 57753336, f"cayagiyiṅuśuchlṛ decode gave {worked}")
    check(S.evaluate("arya-001") == 1, "first Āryabhaṭīya symbol should be ka=1")

    kata_expected = {
        "क": 1, "ख": 2, "ग": 3, "घ": 4, "ङ": 5, "च": 6, "छ": 7, "ज": 8, "झ": 9, "ञ": 0,
        "ट": 1, "ठ": 2, "ड": 3, "ढ": 4, "ण": 5, "त": 6, "थ": 7, "द": 8, "ध": 9, "न": 0,
        "प": 1, "फ": 2, "ब": 3, "भ": 4, "म": 5,
        "य": 1, "र": 2, "ल": 3, "व": 4, "श": 5, "ष": 6, "स": 7, "ह": 8,
    }
    kata = [entry for entry in symbols if entry["family"] == "katapayadi"]
    check(len(kata) == 33, "Kaṭapayādi family must contain 33 consonants")
    for entry in kata:
        consonant = entry["binding"]["consonant"]
        check(entry["expected"] == kata_expected[consonant], f"Kaṭapayādi wrong for {consonant}")
        check(entry["glyph"] == consonant + "\u094d", "Kaṭapayādi glyph should use virāma")

    shiva = [entry for entry in symbols if entry["family"] == "maheshvara-sutra"]
    check(len(shiva) == 14, "expected 14 Māheśvara sūtras")
    for i, entry in enumerate(shiva, 1):
        expected_text = " ".join((*SHIVA_SUTRAS[i - 1][0], SHIVA_SUTRAS[i - 1][1]))
        check(entry["expected"] == expected_text, f"Māheśvara sūtra {i} mismatch")
        check(S.evaluate(entry["id"]) == expected_text, f"Māheśvara sūtra {i} evaluation mismatch")

    praty = [entry for entry in symbols if entry["family"] == "pratyahara"]
    check(len(praty) == 43, f"expected 43 row-local pratyāhāras, found {len(praty)}")
    for entry in praty:
        binding = entry["binding"]
        expected_expansion = independent_pratyahara(binding["start"], binding["marker"])
        check(entry["expected"] == expected_expansion, f"{entry['glyph']}: bad stored expansion")
        check(S.evaluate(entry["id"]) == expected_expansion, f"{entry['glyph']}: bad evaluated expansion")

    gana_patterns = {
        "य": "लग्ग", "म": "गगग", "त": "गगल", "र": "गलग",
        "ज": "लगल", "भ": "गलल", "न": "ललल", "स": "ललग",
    }
    ganas = [entry for entry in symbols if entry["family"] == "pingala-gana"]
    check(len(ganas) == 8, "expected 8 Piṅgala gaṇas")
    for entry in ganas:
        letter = entry["binding"]["letter"]
        check(entry["expected"] == gana_patterns[letter], f"gaṇa {letter} pattern wrong")
        check(S.evaluate(entry["id"]) == gana_patterns[letter], f"gaṇa {letter} evaluation wrong")

    places = [entry for entry in symbols if entry["family"] == "aryabhata-place"]
    check(len(places) == 10, "expected 10 Āryabhaṭīya place names")
    for exponent, entry in enumerate(places):
        check(entry["expected"] == 10 ** exponent, f"place name exponent {exponent} wrong")
        check(S.evaluate(entry["id"]) == 10 ** exponent, f"place name evaluation wrong")

    bhuta_known = {
        ("शून्य", 0), ("चन्द्र", 1), ("नेत्र", 2), ("गुण", 3), ("वेद", 4),
        ("भूत", 5), ("रस", 6), ("मुनि", 7), ("वसु", 8), ("नन्द", 9),
        ("दिश्", 10), ("रुद्र", 11), ("सूर्य", 12), ("तिथि", 15), ("नक्षत्र", 27),
    }
    bhuta_entries = [entry for entry in symbols if entry["family"] == "bhutasamkhya"]
    bhuta_pairs = {(entry["binding"]["word"], entry["binding"]["value"]) for entry in bhuta_entries}
    for word, value in bhuta_known:
        check((word, value) in bhuta_pairs, f"missing Bhūtasaṃkhyā {word}={value}")
    for entry in bhuta_entries:
        check(entry["expected"] == entry["binding"]["value"], f"{entry['id']}: bad Bhūtasaṃkhyā value")
        check(S.evaluate(entry["id"]) == entry["binding"]["value"], f"{entry['id']}: evaluation mismatch")

    digits = [entry for entry in symbols if entry["family"] == "devanagari-digits"]
    check(len(digits) == 10, "expected 10 Devanagari digits")
    check([entry["expected"] for entry in digits] == list(range(10)), "digit values wrong")
    check("".join(entry["glyph"] for entry in digits) == "०१२३४५६७८९", "digit glyph set wrong")

    # PEACOCK-original families: independent recomputation.
    for entry in symbols:
        if entry["provenance"] != "peacock-original":
            continue
        family = entry["family"]
        binding = entry["binding"]
        if family == "radicals":
            n = binding["n"]
            check(entry["expected"] == math.sqrt(n), f"{entry['id']}: radical expected wrong")
        elif family == "unit-fractions":
            n = binding["n"]
            check(entry["expected"] == 1.0 / n, f"{entry['id']}: fraction expected wrong")
        elif family == "factorials":
            n = binding["n"]
            check(entry["expected"] == math.factorial(n), f"{entry['id']}: factorial expected wrong")
        elif family == "primes":
            n = binding["n"]
            check(entry["expected"] == independent_prime(n), f"{entry['id']}: prime expected wrong")
        elif family == "fibonacci":
            n = binding["n"]
            check(entry["expected"] == independent_fib(n), f"{entry['id']}: Fibonacci expected wrong")
        elif family == "squares":
            n = binding["n"]
            check(entry["expected"] == n * n, f"{entry['id']}: square expected wrong")
        elif family == "truth-functions":
            index = binding["index"]
            expected_bits = [bool((index >> pos) & 1) for pos in range(8)]
            check(entry["expected"] == expected_bits, f"{entry['id']}: truth bits wrong")
            check(S.evaluate(entry["id"], True, False, True) == expected_bits[5], f"{entry['id']}: truth eval wrong")
        else:
            raise CheckFailure(f"unexpected peacock-original family {family}")

    # Pairwise distinct evaluated values where mathematically expected.
    def values(family: str) -> list:
        return [S.evaluate(entry["id"]) for entry in symbols if entry["family"] == family]

    for distinct_family in (
        "aryabhata-numeration", "pingala-gana", "aryabhata-place",
        "radicals", "unit-fractions", "factorials", "primes", "squares",
    ):
        vals = values(distinct_family)
        # Āryabhaṭīya notation has genuine value collisions (e.g. ki = ha = 100).
        if distinct_family == "aryabhata-numeration":
            check(len(set(vals)) > 250, "too many distinct Āryabhaṭīya values collapsed")
        else:
            check(len(vals) == len(set(vals)), f"{distinct_family}: duplicate evaluated values")

    summary = {
        "symbols": len(symbols),
        "families": families,
        "provenance": provenance,
        "unique_glyphs": len({entry["glyph"] for entry in symbols}),
        "unique_names": len({entry["name"] for entry in symbols}),
        "unique_definitions": len({entry["definition"] for entry in symbols}),
        "unique_sanskrit_definitions": len({entry["definition_sa"] for entry in symbols}),
        "truth_tables": len(truth_tables),
        "citations_checked": len(bib_keys),
        "worked_aryabhata_example": worked,
    }
    return summary


def main() -> int:
    try:
        summary = verify()
    except CheckFailure as exc:
        print(f"symbol registry verification FAILED: {exc}", file=sys.stderr)
        return 1
    print("symbol registry verified")
    print(f"  symbols: {summary['symbols']}")
    print(f"  unique glyphs/names/definitions: {summary['unique_glyphs']}/{summary['unique_names']}/{summary['unique_definitions']}")
    print(f"  unique Sanskrit definitions: {summary['unique_sanskrit_definitions']}")
    print(f"  truth tables: {summary['truth_tables']}")
    print(f"  provenance: {summary['provenance']}")
    print(f"  families: {summary['families']}")
    print(f"  bibliography keys available: {summary['citations_checked']}")
    print(f"  Āryabhaṭīya worked example: {summary['worked_aryabhata_example']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
