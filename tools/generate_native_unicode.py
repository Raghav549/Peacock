#!/usr/bin/env python3
"""Generate सङ्कलक/आधारवर्गः.सूत्र.

The native runtime classifies characters exactly like the C runtime, so both
use the same Unicode tables (bootstrap/unicode.inc). Each range is encoded as
three numbers (gap from the previous range end, length, flags) in a compact
base-32 form.

Case conversion follows Python's str.upper()/str.lower() (full mappings and
the Greek final sigma), taken from this Python's Unicode database when it has
the pinned CASE_UNICODE version; otherwise the checked-in block is kept.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "bootstrap" / "unicode.inc"
TARGET = ROOT / "सङ्कलक" / "आधारवर्गः.सूत्र"
CASE_UNICODE = "14.0.0"  # Python 3.11, as used by CI
CASE_MARKER = "// ── रूपभेदः (बृहदक्षर/लघ्वक्षर) ──"

# 0..31 terminate a number, 32..63 continue it.
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"


def devanagari(number: int) -> str:
    return str(number).translate(str.maketrans("0123456789", "०१२३४५६७८९"))


def encode(number: int) -> str:
    digits = [number % 32]
    number //= 32
    while number:
        digits.append(number % 32)
        number //= 32
    digits.reverse()
    return "".join(ALPHABET[32 + d] for d in digits[:-1]) + ALPHABET[digits[-1]]


def ranges() -> list[tuple[int, int, int]]:
    found = []
    for line in SOURCE.read_text(encoding="utf-8").splitlines():
        match = re.match(r"\s*\{(\d+),\s*(\d+),\s*(\d+)\},", line)
        if match:
            found.append(tuple(int(g) for g in match.groups()))
    if not found:
        raise SystemExit(f"no ranges found in {SOURCE}")
    return found


def code_points():
    return (c for c in range(0x110000) if not 0xD800 <= c < 0xE000)


def runs(values: dict[int, int]) -> list[tuple[int, int, int, int]]:
    """Compress {code point: delta} into (start, count, stride, delta) runs."""
    items = sorted(values.items())
    found, i = [], 0
    while i < len(items):
        start, delta = items[i]
        stride, j = 1, i + 1
        if j < len(items) and items[j][1] == delta and items[j][0] - start in (1, 2):
            stride = items[j][0] - start
            while j < len(items) and items[j][1] == delta and items[j][0] - items[j - 1][0] == stride:
                j += 1
        found.append((start, j - i, stride, delta))
        i = j
    return found


def packed(name: str, values: dict[int, int]) -> str:
    parts, previous = [], 0
    for start, count, stride, delta in runs(values):
        zigzag = 2 * delta if delta >= 0 else -2 * delta - 1
        parts.append(encode(start - previous) + encode(count - 1) + encode(stride) + encode(zigzag))
        previous = start
    encoded = "".join(parts)
    body = "\n".join(f'    भागाः.योजय("{encoded[i : i + 96]}");' for i in range(0, len(encoded), 96))
    return f"""कार्य {name}() -> अक्षरमाला {{
    स्थापय भागाः: सूची<अक्षरमाला> = [];
{body}
    प्रत्यानय भागाः.संयोजय("");
}}
"""


def case_block() -> str:
    upper, lower, special = {}, {}, []
    cased, ignorable = {}, {}
    for c in code_points():
        ch = chr(c)
        up, low = ch.upper(), ch.lower()
        if len(up) > 1:
            special.append(f'    यदि म == {devanagari(c)} {{ प्रत्यानय "{up}"; }}')
        elif up != ch:
            upper[c] = ord(up) - c
        if low != ch and len(low) == 1:
            lower[c] = ord(low) - c
        # CPython's final-sigma rule, probed rather than re-derived.
        if (ch + "\u03a3").lower().endswith("\u03c2"):
            cased[c] = 0
        elif ("A" + ch + "\u03a3").lower().endswith("\u03c2"):
            ignorable[c] = 0
    assert [c for c in code_points() if len(chr(c).lower()) > 1] == [0x130]
    specials = "\n".join(special)
    return f"""{CASE_MARKER}
// मूलम्: Python unicodedata {CASE_UNICODE}। सार्वत्रिकानि २००..२२४: विकूटितसारण्यः।

{packed("आधार_बृहत्सङ्केतः", upper)}
{packed("आधार_लघुसङ्केतः", lower)}
{packed("आधार_अक्षरवत्सङ्केतः", cased)}
{packed("आधार_रूपोपेक्ष्यसङ्केतः", ignorable)}
// एकस्मात् अधिकैः अक्षरैः बृहद्रूपम् (यथा ß → SS)।
कार्य आधार_विशेषबृहत्(म: पूर्णाङ्क) -> अक्षरमाला {{
{specials}
    प्रत्यानय "";
}}

// [आरम्भः, अन्तः, पदम्, भेदः]* क्रमेण विकूटयति।
कार्य आधार_रूपसारणी(स्थानम्: पूर्णाङ्क) -> सूची<पूर्णाङ्क> {{
    स्थापय वै = स्मृति.सार्वत्रिकम्();
    यदि स्मृति.पठ(वै + स्थानम्) != ० {{ प्रत्यानय स्मृति.पूर्णाङ्कसूची(स्मृति.पठ(वै + स्थानम्)); }}
    स्थापय परिवर्तनीय सङ्केतः = "";
    यदि स्थानम् == २०० {{ सङ्केतः = आधार_बृहत्सङ्केतः(); }}
    अन्यथा यदि स्थानम् == २०८ {{ सङ्केतः = आधार_लघुसङ्केतः(); }}
    अन्यथा यदि स्थानम् == २१६ {{ सङ्केतः = आधार_अक्षरवत्सङ्केतः(); }}
    अन्यथा {{ सङ्केतः = आधार_रूपोपेक्ष्यसङ्केतः(); }}
    स्थापय सङ्ख्याः: सूची<पूर्णाङ्क> = [];
    स्थापय परिवर्तनीय सञ्चितम् = ०;
    प्रति क्र मध्ये ०..पाठ्य.अष्टकसंख्या(सङ्केतः) {{
        स्थापय म = आधार_वर्णाङ्कमानम्(स्मृति.पठाष्टकम्(स्मृति.पतिः(सङ्केतः) + ४० + क्र));
        यदि म >= {devanagari(32)} {{ सञ्चितम् = सञ्चितम् * {devanagari(32)} + म - {devanagari(32)}; }}
        अन्यथा {{ सङ्ख्याः.योजय(सञ्चितम् * {devanagari(32)} + म); सञ्चितम् = ०; }}
    }}
    स्थापय सारणी: सूची<पूर्णाङ्क> = [];
    स्थापय परिवर्तनीय आरम्भः = ०;
    स्थापय परिवर्तनीय क्र = ०;
    यावत् क्र < दैर्घ्य(सङ्ख्याः) {{
        आरम्भः += सङ्ख्याः[क्र];
        स्थापय पदम् = सङ्ख्याः[क्र + २];
        स्थापय भेदः = सङ्ख्याः[क्र + ३];
        सारणी.योजय(आरम्भः);
        सारणी.योजय(आरम्भः + सङ्ख्याः[क्र + १] * पदम्);
        सारणी.योजय(पदम्);
        यदि भेदः % २ == ० {{ सारणी.योजय(भेदः / २); }} अन्यथा {{ सारणी.योजय(-(भेदः / २) - १); }}
        क्र += ४;
    }}
    स्मृति.लिख(वै + स्थानम्, स्मृति.पतिः(सारणी));
    प्रत्यानय सारणी;
}}
"""


def pinned_case_block() -> str:
    if unicodedata.unidata_version == CASE_UNICODE:
        return case_block()
    text = TARGET.read_text(encoding="utf-8") if TARGET.is_file() else ""
    if CASE_MARKER not in text:
        raise SystemExit(f"case tables need Unicode {CASE_UNICODE}, this Python has {unicodedata.unidata_version}")
    return text[text.index(CASE_MARKER) :]


def render() -> str:
    table = []
    previous = 0
    for low, high, flags in ranges():
        table.append(encode(low - previous) + encode(high - low) + encode(flags))
        previous = high
    encoded = "".join(table)
    chunks = [encoded[i : i + 96] for i in range(0, len(encoded), 96)]
    body = "\n".join(f'    भागाः.योजय("{chunk}");' for chunk in chunks)
    count = len(table)
    return f"""// आधारवर्गः — tools/generate_native_unicode.py इत्यनेन निर्मितम्; मा सम्पादयत।
// मूलम्: bootstrap/unicode.inc ({count} सीमाः)। ध्वजाः: १ वर्णः, २ अङ्कः, ४ चिह्नमात्रा, ८ रिक्तिः।
// सार्वत्रिकम् १३६: विकूटितसारणी।
प्रकरण आधारवर्गः

कार्य आधार_वर्गसङ्केतः() -> अक्षरमाला {{
    स्थापय भागाः: सूची<अक्षरमाला> = [];
{body}
    प्रत्यानय भागाः.संयोजय("");
}}

कार्य आधार_वर्णाङ्कमानम्(म: पूर्णाङ्क) -> पूर्णाङ्क {{
    यदि म >= {devanagari(ord('a'))} तथा म <= {devanagari(ord('z'))} {{ प्रत्यानय म - {devanagari(ord('a'))} + {devanagari(26)}; }}
    यदि म >= {devanagari(ord('A'))} तथा म <= {devanagari(ord('Z'))} {{ प्रत्यानय म - {devanagari(ord('A'))}; }}
    यदि म >= {devanagari(ord('0'))} तथा म <= {devanagari(ord('9'))} {{ प्रत्यानय म - {devanagari(ord('0'))} + {devanagari(52)}; }}
    यदि म == {devanagari(ord('+'))} {{ प्रत्यानय {devanagari(62)}; }}
    प्रत्यानय {devanagari(63)};
}}

// [आरम्भः, अन्तः, ध्वजाः]* क्रमेण विकूटयति।
कार्य आधार_वर्गसारणी() -> सूची<पूर्णाङ्क> {{
    स्थापय वै = स्मृति.सार्वत्रिकम्();
    यदि स्मृति.पठ(वै + १३६) != ० {{ प्रत्यानय स्मृति.पूर्णाङ्कसूची(स्मृति.पठ(वै + १३६)); }}
    स्थापय सङ्केतः = आधार_वर्गसङ्केतः();
    स्थापय सारणी: सूची<पूर्णाङ्क> = [];
    स्थापय परिवर्तनीय सञ्चितम् = ०;
    स्थापय परिवर्तनीय पूर्वान्तः = ०;
    स्थापय परिवर्तनीय पदम् = ०;
    प्रति क्र मध्ये ०..पाठ्य.अष्टकसंख्या(सङ्केतः) {{
        स्थापय म = आधार_वर्णाङ्कमानम्(स्मृति.पठाष्टकम्(स्मृति.पतिः(सङ्केतः) + ४० + क्र));
        यदि म >= {devanagari(32)} {{
            सञ्चितम् = सञ्चितम् * {devanagari(32)} + म - {devanagari(32)};
            अनुवर्तय;
        }}
        स्थापय सङ्ख्या = सञ्चितम् * {devanagari(32)} + म;
        सञ्चितम् = ०;
        यदि पदम् == ० {{
            सारणी.योजय(पूर्वान्तः + सङ्ख्या);
        }} अन्यथा यदि पदम् == १ {{
            पूर्वान्तः = सारणी[दैर्घ्य(सारणी) - १] + सङ्ख्या;
            सारणी.योजय(पूर्वान्तः);
        }} अन्यथा {{
            सारणी.योजय(सङ्ख्या);
        }}
        पदम् = (पदम् + १) % ३;
    }}
    स्मृति.लिख(वै + १३६, स्मृति.पतिः(सारणी));
    प्रत्यानय सारणी;
}}

कार्य आधार_वर्गमानम्(म: पूर्णाङ्क) -> पूर्णाङ्क {{
    यदि म < {devanagari(128)} {{
        यदि (म >= {devanagari(ord('a'))} तथा म <= {devanagari(ord('z'))}) वा (म >= {devanagari(ord('A'))} तथा म <= {devanagari(ord('Z'))}) {{ प्रत्यानय १; }}
        यदि म >= {devanagari(ord('0'))} तथा म <= {devanagari(ord('9'))} {{ प्रत्यानय २; }}
        यदि म == {devanagari(32)} वा (म >= {devanagari(9)} तथा म <= {devanagari(13)}) वा (म >= {devanagari(28)} तथा म <= {devanagari(31)}) {{ प्रत्यानय ८; }}
        प्रत्यानय ०;
    }}
    स्थापय सारणी = आधार_वर्गसारणी();
    स्थापय परिवर्तनीय निम्नम् = ०;
    स्थापय परिवर्तनीय उच्चम् = दैर्घ्य(सारणी) / ३;
    यावत् निम्नम् < उच्चम् {{
        स्थापय मध्यम् = निम्नम् + (उच्चम् - निम्नम्) / २;
        यदि म < सारणी[३ * मध्यम्] {{ उच्चम् = मध्यम्; }}
        अन्यथा यदि म > सारणी[३ * मध्यम् + १] {{ निम्नम् = मध्यम् + १; }}
        अन्यथा {{ प्रत्यानय सारणी[३ * मध्यम् + २]; }}
    }}
    प्रत्यानय ०;
}}

कार्य आधार_वर्गः(प: पूर्णाङ्क) -> पूर्णाङ्क {{
    प्रत्यानय आधार_वर्गमानम्(आधार_अक्षराङ्कः(प));
}}

""" + pinned_case_block()


def main() -> int:
    text = render()
    if "--check" in sys.argv[1:]:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != text:
            print(f"{TARGET.relative_to(ROOT)} is stale; run {Path(__file__).name}", file=sys.stderr)
            return 1
        return 0
    TARGET.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
