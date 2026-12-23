#!/usr/bin/env python3
"""Generate the PEACOCK symbol registry and its research documentation.

Usage:
    python tools/generate_symbol_registry.py --write
    python tools/generate_symbol_registry.py --check

The generator is deterministic and has no third-party dependencies.  It checks
uniqueness of ids, glyphs, names, English definitions and Sanskrit definitions
before writing anything.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from peacock.math.symbols import (  # noqa: E402
    ARYABHATA_AVARGA,
    ARYABHATA_VARGA,
    ARYABHATA_VOWELS,
    GANA_PATTERNS,
    KATAPAYADI,
    PROVENANCE_CLASSES,
)
from peacock.vyakarana.pratyahara import MAHESHVARA_TEXT, SHIVA_SUTRAS, expand  # noqa: E402

OUTPUT = ROOT / "peacock" / "math" / "data" / "symbols.json"
DOC = ROOT / "research" / "symbols.md"

DEVA = str.maketrans("0123456789", "०१२३४५६७८९")


def deva(n: int | str) -> str:
    return str(n).translate(DEVA)


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def first_n_primes(count: int) -> list[int]:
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


def fibonacci(n: int) -> int:
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


VOWEL_SIGNS = {
    "अ": "",
    "इ": "\u093f",
    "उ": "\u0941",
    "ऋ": "\u0943",
    "ऌ": "\u0962",
    "ए": "\u0947",
    "ऐ": "\u0948",
    "ओ": "\u094b",
    "औ": "\u094c",
}

BHUTA_TABLE: tuple[tuple[int, tuple[str, ...]], ...] = (
    (0, ("बिन्दु", "नभस्", "रन्ध्र", "ख", "आकाश", "अभ्र", "वियत्", "पूर्ण", "व्योमन्", "अम्बर", "जलधर", "शून्य", "ब्रह्मन्")),
    (1, ("आदि", "मुख", "कु", "वाच्", "भूमि", "रूप", "भू", "चन्द्र", "वदन", "ब्रह्मन्", "इन्दु", "कलि")),
    (2, ("नेत्र", "अयन", "हस्त", "युग्म", "यम", "युगल", "अश्विन", "चक्षुस्", "पक्ष", "अक्षि", "पाणि")),
    (3, ("शूल", "गुण", "शरीर", "ग्राम", "अग्नि", "शक्ति", "लोक", "वह्नि", "पुर", "राम", "काल")),
    (4, ("उपाय", "आम्नाय", "समुद्र", "आश्रम", "कृत", "जलधि", "अब्धि", "वेद", "वर्ण", "युग")),
    (5, ("अर्थ", "भूत", "प्राण", "पाण्डव", "बाण", "तन्मात्र", "इन्द्रिय", "वायु", "काम")),
    (6, ("तर्क", "ऋतु", "रस", "रिपु", "दर्शन", "गुहवक्त्र", "चक्रार्ध", "अरि", "अङ्ग", "कृत्तिका", "काल")),
    (7, ("अचल", "वासर", "द्वीप", "पर्वत", "स्वर", "अश्व", "मुनि", "तुरग", "अद्रि", "शैल")),
    (8, ("गज", "सर्प", "नाग", "दिग्गज", "वसु", "सिद्धि")),
    (9, ("द्वार", "गो", "रन्ध्र", "रस", "निधि", "अङ्क", "नन्द", "छिद्र", "दुर्गा", "ग्रह")),
    (10, ("अवतार", "अङ्गुलि", "पङ्क्ति", "दिश्", "आशा", "दिक्पाल")),
    (11, ("मदनारि", "शिव", "रुद्र", "शम्भु", "ईश")),
    (12, ("चक्र", "राशि", "गण", "अर्क", "आदित्य", "मास", "सूर्य")),
    (13, ("अघोष", "विश्वेदेव")),
    (14, ("भुवन", "मनु", "विद्या")),
    (15, ("तिथि",)),
    (16, ("कला", "अष्टि", "भूपति", "यज्ञ", "नृप")),
    (17, ("अत्यष्टि",)),
    (18, ("धृति",)),
    (19, ("अतिधृति",)),
    (20, ("नख", "अङ्गुलि", "कृति")),
    (21, ("स्वर", "प्रकृति", "उत्कृति", "मूर्च्छना", "स्वर्ग")),
    (22, ("जाति",)),
    (23, ("विकृति", "सङ्कृति", "आकृति")),
    (24, ("गायत्री", "सिद्ध", "जिन")),
    (25, ("तत्व", "तत्त्व", "अतिकृति")),
    (26, ("उत्कृति",)),
    (27, ("भा", "नक्षत्र")),
    (30, ("अमा",)),
    (32, ("दन्त", "दाशन", "द्विज")),
    (33, ("सुर", "देव")),
    (40, ("नरक",)),
    (48, ("जगती",)),
    (49, ("तान",)),
    (64, ("कला",)),
)

PLACE_NAMES: tuple[tuple[str, int], ...] = (
    ("एक", 0),
    ("दश", 1),
    ("शत", 2),
    ("सहस्र", 3),
    ("अयुत", 4),
    ("नियुत", 5),
    ("प्रयुत", 6),
    ("कोटि", 7),
    ("अर्बुद", 8),
    ("वृन्द", 9),
)


def build_symbols() -> list[dict]:
    entries: list[dict] = []

    def add(
        family: str,
        ident: str,
        glyph: str,
        name: str,
        provenance: str,
        definition: str,
        definition_sa: str,
        binding: dict,
        expected,
        citations: list[str],
        notes: str = "",
    ) -> None:
        assert provenance in PROVENANCE_CLASSES, provenance
        entries.append(
            {
                "id": ident,
                "glyph": nfc(glyph),
                "name": nfc(name),
                "family": family,
                "provenance": provenance,
                "definition": definition,
                "definition_sa": nfc(definition_sa),
                "binding": binding,
                "expected": expected,
                "citations": citations,
                "notes": notes,
            }
        )

    # 1. Devanagari digits -------------------------------------------------
    digits = "०१२३४५६७८९"
    for value, glyph in enumerate(digits):
        add(
            "devanagari-digits",
            f"digit-{value}",
            glyph,
            f"देवनागरी_अङ्क_{glyph}",
            "conventional",
            f"Modern Devanagari decimal digit glyph {glyph} with numeric value {value}.",
            f"देवनागरी-अङ्कः {glyph} = {deva(value)}।",
            {"op": "digit", "value": value},
            value,
            [],
            "Unicode Devanagari digit form; decimal place-value is historically attested but these glyph shapes are a modern standardisation.",
        )

    # 2. Aryabhata numeration ---------------------------------------------
    consonants = [*ARYABHATA_VARGA, *ARYABHATA_AVARGA]
    idx = 0
    for consonant in consonants:
        base_value = (ARYABHATA_VARGA | ARYABHATA_AVARGA)[consonant]
        kind = "varga" if consonant in ARYABHATA_VARGA else "avarga"
        for v_index, vowel in enumerate(ARYABHATA_VOWELS):
            glyph = nfc(consonant + VOWEL_SIGNS[vowel])
            value = base_value * (100 ** v_index)
            idx += 1
            add(
                "aryabhata-numeration",
                f"arya-{idx:03d}",
                glyph,
                f"आर्यभटसंज्ञा_{consonant}_{vowel}",
                "attested",
                f"Āryabhaṭīya syllable {glyph} ({consonant} + {vowel}): {kind} consonant {consonant}={base_value}, vowel {vowel}=100^{v_index}, value {value}.",
                f"आर्यभटसंज्ञा: {glyph} ({kind} {consonant}, स्वर {vowel}) = {deva(value)}।",
                {"op": "aryabhata", "consonant": consonant, "vowel": vowel},
                value,
                ["aryabhata2020aryabhatiya", "clark1930aryabhatiya"],
                "Consonant clusters add their consonant values before multiplication (Clark 1930, Daśagītikā B).",
            )

    # 3. Katapayadi consonants --------------------------------------------
    for i, (consonant, value) in enumerate(KATAPAYADI.items(), 1):
        glyph = nfc(consonant + "\u094d")
        add(
            "katapayadi",
            f"katapayadi-{i:02d}",
            glyph,
            f"कटपयादि_{consonant}्",
            "attested",
            f"Kaṭapayādi consonant {glyph} ({consonant}) denotes digit {value}; digits in a word are read right-to-left.",
            f"कटपयादि: {glyph} = {deva(value)}।",
            {"op": "katapayadi", "consonant": consonant},
            value,
            ["katapayadi2026jnanasangraha", "sarma2008yuktibhasa"],
            "The table follows the Sadratnamālā rows quoted by IIT Kanpur Jñānasangraha.",
        )

    # 4. Maheshvara sutras ------------------------------------------------
    for i, text in enumerate(MAHESHVARA_TEXT, 1):
        add(
            "maheshvara-sutra",
            f"shiva-{i:02d}",
            text,
            f"शिवसूत्र_{deva(i)}",
            "attested",
            f"Māheśvara sūtra {i}: {text} (ordinary sounds plus final it marker).",
            f"शिवसूत्रम् {deva(i)}: {text}।",
            {"op": "shiva", "index": i},
            text,
            ["ctlf2026pratyahara", "panini2020astadhyayi"],
        )

    # 5. Row-local pratyaharas --------------------------------------------
    seen_pratyahara: set[str] = set()
    p_idx = 0
    for sounds, marker in SHIVA_SUTRAS:
        for start_sound in sounds:
            form = start_sound + marker
            if form in seen_pratyahara:
                continue
            seen_pratyahara.add(form)
            expansion = list(expand(form))
            p_idx += 1
            add(
                "pratyahara",
                f"pratyahara-{p_idx:02d}",
                form,
                f"प्रत्याहार_{form}",
                "modern-generalization",
                "Row-local pratyāhāra formed from a Māheśvara row's start sound and its own final marker: " + form + " -> " + " ".join(expansion),
                f"प्रत्याहारः {form} = {' '.join(expansion)}।",
                {"op": "pratyahara", "start": start_sound, "marker": marker},
                expansion,
                ["ctlf2026pratyahara", "panini2020astadhyayi"],
                "All 43 row-local combinations are generated. Traditional inventories count a smaller set of forms actually used in the Aṣṭādhyāyī; this family is a systematic enumeration, not a claim that all 43 are used.",
            )

    # 6. Pingala ganas ----------------------------------------------------
    for i, (letter, pattern) in enumerate(GANA_PATTERNS.items(), 1):
        add(
            "pingala-gana",
            f"gana-{i:02d}",
            nfc("गण·" + letter),
            f"पिङ्गलगण_{letter}",
            "attested",
            f"Piṅgala gaṇa {letter}: {pattern} (ल = laghu, ग = guru).",
            f"पिङ्गलगणः {letter} = {pattern}।",
            {"op": "gana", "letter": letter},
            pattern,
            ["shastri1874chandahsutra", "anandajoti2004chandas", "sridharan2005prosody"],
            "Patterns follow the traditional mnemonic yamātārājabhānasalagā.",
        )

    # 7. Aryabhata place names --------------------------------------------
    for i, (word, exponent) in enumerate(PLACE_NAMES, 1):
        value = 10 ** exponent
        add(
            "aryabhata-place",
            f"place-{i:02d}",
            word,
            f"आर्यभटस्थान_{word}",
            "attested",
            f"Āryabhaṭīya place-name {word} = 10^{exponent} = {value}; each place is ten times the preceding one (II.2).",
            f"आर्यभटस्थानम् {word} = १०^{deva(exponent)} = {deva(value)}।",
            {"op": "place", "exponent": exponent},
            value,
            ["aryabhata2020aryabhatiya", "clark1930aryabhatiya"],
        )

    # 8. Bhutasamkhya words -----------------------------------------------
    from collections import Counter

    word_counts = Counter(word for _, words in BHUTA_TABLE for word in words)
    b_idx = 0
    for value, words in BHUTA_TABLE:
        for word in words:
            b_idx += 1
            ambiguous = word_counts[word] > 1
            glyph = "भूत·" + word + (f"·{deva(value)}" if ambiguous else "")
            add(
                "bhutasamkhya",
                f"bhuta-{b_idx:03d}",
                glyph,
                f"भूतसंख्या_{word}_{deva(value)}",
                "attested",
                f"Bhūtasaṃkhyā word-numeral {word} = {value} (IIT Kanpur Jñānasangraha list).",
                f"भूतसंख्या {word} = {deva(value)}।",
                {"op": "bhutasamkhya", "value": value, "word": word},
                value,
                ["bhutasamkhya2026jnanasangraha", "petrocchi2017bhutasamkhya"],
                "The cited list uses this word for more than one number; the glyph is value-qualified to keep one symbol per reading."
                if ambiguous
                else "",
            )

    # 9. PEACOCK-original ternary Boolean truth functions ------------------
    for index in range(256):
        bits = [bool((index >> pos) & 1) for pos in range(8)]
        bit_text = "".join("१" if bit else "०" for bit in bits)
        add(
            "truth-functions",
            f"truth-{index:03d}",
            nfc("तर्क·" + deva(index)),
            f"तर्कत्रिक_{deva(index)}",
            "peacock-original",
            f"PEACOCK ternary Boolean truth function #{index}; bits b0..b7={bit_text} for (F,F,F),(F,F,T),(F,T,F),(F,T,T),(T,F,F),(T,F,T),(T,T,F),(T,T,T) where index=sum(2^i*b_i).",
            f"PEACOCK-सत्यत्रिकफलम् {deva(index)}: अष्टौ b0..b7 = {bit_text}।",
            {"op": "truth3", "index": index},
            bits,
            [],
            "Modern Boolean truth-functional object; not attributed to any Sanskrit text.",
        )

    # 10. PEACOCK-original radicals ---------------------------------------
    for n in range(2, 301):
        value = math.sqrt(n)
        add(
            "radicals",
            f"radical-{n:03d}",
            nfc("√" + deva(n)),
            f"मूलचिह्न_{deva(n)}",
            "peacock-original",
            f"PEACOCK custom radical symbol √{n}: principal (non-negative) square root of {n}.",
            f"PEACOCK-मूलचिह्नम् √{deva(n)}: {deva(n)} इत्यस्य धनात्मकः वर्गमूलः।",
            {"op": "radical", "n": n},
            value,
            [],
            "Computed with the standard principal square root; not a historical notation claim.",
        )

    # 11. PEACOCK-original unit fractions --------------------------------
    for n in range(2, 201):
        add(
            "unit-fractions",
            f"fraction-{n:03d}",
            nfc("१/" + deva(n)),
            f"एकभाग_{deva(n)}",
            "peacock-original",
            f"PEACOCK custom unit-fraction symbol 1/{n}.",
            f"PEACOCK-एकभागः १/{deva(n)}।",
            {"op": "unit_fraction", "n": n},
            1.0 / n,
            [],
            "Exact rational 1/n represented as a binary64 value by the evaluator.",
        )

    # 12. PEACOCK-original factorials -------------------------------------
    for n in range(2, 151):
        add(
            "factorials",
            f"factorial-{n:03d}",
            nfc(deva(n) + "!"),
            f"क्रमगुणन_{deva(n)}",
            "peacock-original",
            f"PEACOCK custom factorial symbol {n}! = 1*2*...*{n}.",
            f"PEACOCK-क्रमगुणनम् {deva(n)}! = १×२×...×{deva(n)}।",
            {"op": "factorial", "n": n},
            math.factorial(n),
            [],
        )

    # 13. PEACOCK-original primes -----------------------------------------
    primes = first_n_primes(300)
    for n, prime in enumerate(primes, 1):
        add(
            "primes",
            f"prime-{n:03d}",
            nfc("अभाज्य·" + deva(n)),
            f"अभाज्यसंख्या_{deva(n)}",
            "peacock-original",
            f"PEACOCK custom index symbol for prime #{n}, which is {prime}.",
            f"PEACOCK-अभाज्याङ्कः {deva(n)} = {deva(prime)}।",
            {"op": "nth_prime", "n": n},
            prime,
            [],
            "Indexing starts at 1; 1 is not prime.",
        )

    # 14. PEACOCK-original Fibonacci-indexed values -----------------------
    for n in range(0, 201):
        add(
            "fibonacci",
            f"fib-{n:03d}",
            nfc("स्वर्ण·" + deva(n)),
            f"स्वर्णसंख्या_{deva(n)}",
            "peacock-original",
            f"PEACOCK custom Fibonacci-index symbol F_{n} with F_0=0, F_1=1, F_n=F_(n-1)+F_(n-2).",
            f"PEACOCK-स्वर्णाङ्कः F_{deva(n)}।",
            {"op": "fibonacci", "n": n},
            fibonacci(n),
            [],
            "Historical additive sequences are documented separately in research/algorithms.json; this modern indexing is not attributed to Piṅgala.",
        )

    # 15. PEACOCK-original squares ---------------------------------------
    for n in range(1, 201):
        add(
            "squares",
            f"square-{n:03d}",
            nfc(deva(n) + "²"),
            f"वर्गसंख्या_{deva(n)}",
            "peacock-original",
            f"PEACOCK custom square symbol {n}² = {n*n}.",
            f"PEACOCK-वर्गाङ्कः {deva(n)}² = {deva(n * n)}।",
            {"op": "square", "n": n},
            n * n,
            [],
        )

    # Global uniqueness invariants.
    for field in ("id", "glyph", "name", "definition", "definition_sa"):
        values = [entry[field] for entry in entries]
        duplicates = sorted({value for value in values if values.count(value) > 1})
        if duplicates:
            raise SystemExit(f"duplicate {field}: {duplicates[:5]}")
    return entries


def build_payload() -> dict:
    symbols = build_symbols()
    counts: dict[str, int] = {}
    provenance: dict[str, int] = {}
    for entry in symbols:
        counts[entry["family"]] = counts.get(entry["family"], 0) + 1
        provenance[entry["provenance"]] = provenance.get(entry["provenance"], 0) + 1
    return {
        "about": "Executable Sanskrit and PEACOCK-custom math symbol registry. Generated by tools/generate_symbol_registry.py; verified by tools/verify_symbol_registry.py.",
        "schema": 1,
        "checked": "2026-12-23",
        "count": len(symbols),
        "family_counts": counts,
        "provenance_counts": provenance,
        "symbols": symbols,
    }


def render_doc(payload: dict) -> str:
    symbols = payload["symbols"]
    by_family: dict[str, list[dict]] = {}
    for entry in symbols:
        by_family.setdefault(entry["family"], []).append(entry)
    family_notes = {
        "devanagari-digits": ("0–9", "conventional", "Unicode Devanagari digit forms; decimal place-value is historical, the glyph set is modern."),
        "aryabhata-numeration": ("297", "attested", "Varga k–m = 1–25, avarga y–h = 30–100, nine vowels mark powers of 100. [aryabhata2020aryabhatiya], [clark1930aryabhatiya]"),
        "katapayadi": ("33", "attested", "Sadratnamālā consonant rows read right-to-left. [katapayadi2026jnanasangraha]"),
        "maheshvara-sutra": ("14", "attested", "Fourteen ordered rows with final it markers. [ctlf2026pratyahara]"),
        "pratyahara": ("43", "modern-generalization", "Row-local start+own-marker expansions; not all are claimed as used in the Aṣṭādhyāyī."),
        "pingala-gana": ("8", "attested", "य म त र ज भ न स with ल/ग patterns. [shastri1874chandahsutra]"),
        "aryabhata-place": ("10", "attested", "एक through वृन्द as tenfold place names (II.2). [clark1930aryabhatiya]"),
        "bhutasamkhya": (str(len(by_family["bhutasamkhya"])), "attested", "Word-numeral list from the IIT Kanpur Jñānasangraha table; ambiguous words carry a value-qualified glyph. [bhutasamkhya2026jnanasangraha]"),
        "truth-functions": ("256", "peacock-original", "All ternary Boolean truth tables; no historical attribution."),
        "radicals": ("299", "peacock-original", "√2 through √300 evaluated as principal square roots."),
        "unit-fractions": ("199", "peacock-original", "1/2 through 1/200."),
        "factorials": ("149", "peacock-original", "2! through 150!."),
        "primes": ("300", "peacock-original", "p₁ through p₃₀₀ (the 300th prime is 1987)."),
        "fibonacci": ("201", "peacock-original", "F₀ through F₂₀₀ with F₀=0, F₁=1."),
        "squares": ("200", "peacock-original", "1² through 200²."),
    }
    lines = [
        "# PEACOCK math symbol registry",
        "",
        "Generated by `tools/generate_symbol_registry.py`; verified by",
        "`tools/verify_symbol_registry.py`. The machine-readable registry is",
        "[`peacock/math/data/symbols.json`](../peacock/math/data/symbols.json).",
        "",
        f"**Total: {payload['count']} unique symbols** across {len(by_family)} families.",
        "",
        "Each entry has a unique id, glyph, name, English definition and Sanskrit",
        "definition, a provenance class, an executable binding and (where applicable)",
        "bibliography citations. `peacock.math.symbols` looks symbols up by any of",
        "id/name/glyph and evaluates the binding.",
        "",
        "## Provenance",
        "",
        "| Class | Count | Meaning |",
        "|---|---:|---|",
    ]
    meanings = {
        "attested": "Stated in a Sanskrit primary text or a named edition/translation.",
        "modern-generalization": "Systematic completion derived from an attested rule; not claimed as historical usage.",
        "conventional": "Modern standard notation with a Sanskrit technical name.",
        "peacock-original": "Defined for PEACOCK; no historical attribution.",
    }
    for name in PROVENANCE_CLASSES:
        lines.append(f"| `{name}` | {payload['provenance_counts'].get(name, 0)} | {meanings[name]} |")
    lines += [
        "",
        "The full source audit is in [primary-texts.md](primary-texts.md). No",
        "historical author is credited for a `peacock-original` family.",
        "",
        "## Families",
        "",
        "| Family | Count | Provenance | Description | Example glyphs |",
        "|---|---:|---|---|---|",
    ]
    for family, entries in by_family.items():
        count = len(entries)
        _, provenance, note = family_notes[family]
        examples = " ".join(e["glyph"] for e in entries[:4])
        lines.append(f"| `{family}` | {count} | `{provenance}` | {note} | {examples} |")
    lines += [
        "",
        "## Examples",
        "",
        "| Id | Glyph | Name | Value |",
        "|---|---|---|---|",
    ]
    for entry in symbols:
        if entry["id"] in {
            "arya-001", "arya-011", "arya-025", "katapayadi-01", "katapayadi-10",
            "shiva-01", "pratyahara-01", "gana-01", "place-01", "bhuta-001",
            "truth-000", "truth-006", "truth-255", "radical-002", "radical-300",
            "fraction-002", "factorial-005", "prime-001", "prime-300", "fib-010",
            "square-012",
        }:
            expected = entry["expected"]
            if isinstance(expected, list):
                expected_text = "".join("1" if x else "0" for x in expected)
            else:
                expected_text = str(expected)
            lines.append(
                f"| `{entry['id']}` | {entry['glyph']} | `{entry['name']}` | `{expected_text[:60]}` |"
            )
    lines += [
        "",
        "## Evaluation API",
        "",
        "```python",
        "from peacock.math import symbols",
        "",
        "symbols.lookup('√२').glyph        # '√२'",
        "symbols.evaluate('truth-006', False, False, True)  # True (bit 1 of table #6)",
        "symbols.evaluate('prime-001')     # 2",
        "symbols.families()                # counts per family",
        "```",
        "",
        "## Verification",
        "",
        "For callable operations and their Sanskrit examples see the [command catalog](commands.md).",
        "",
        "```sh",
        "python tools/generate_symbol_registry.py --check",
        "python tools/verify_symbol_registry.py",
        "python -m unittest tests.unit.test_symbol_registry -q",
        "```",
        "",
        "The verifier independently recomputes prime/factorial/Fibonacci/square/radical",
        "values, checks all 256 truth tables are pairwise distinct, checks Āryabhaṭīya",
        "worked examples (`cayagiyiṅuśuchlṛ` = 57,753,336, `kha` = 2, `ya` = 30,",
        "`gi` = 300), checks Kaṭapayādi rows, checks every pratyāhāra against the",
        "grammar module, checks every citation key exists in `research/references.bib`,",
        "and rejects duplicate ids/glyphs/names/definitions.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true", help="write symbols.json and research/symbols.md")
    group.add_argument("--check", action="store_true", help="check generated files are up to date")
    args = parser.parse_args(argv)
    payload = build_payload()
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    doc = render_doc(payload)
    if args.write:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(text, encoding="utf-8")
        DOC.write_text(doc, encoding="utf-8")
        print(f"wrote {OUTPUT.relative_to(ROOT)} ({payload['count']} symbols)")
        print(f"wrote {DOC.relative_to(ROOT)}")
        return 0
    current_ok = OUTPUT.exists() and OUTPUT.read_text(encoding="utf-8") == text
    doc_ok = DOC.exists() and DOC.read_text(encoding="utf-8") == doc
    if not (current_ok and doc_ok):
        print("symbol registry is out of date; run python tools/generate_symbol_registry.py --write", file=sys.stderr)
        return 1
    print(f"symbol registry up to date ({payload['count']} symbols)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
