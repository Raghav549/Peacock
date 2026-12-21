"""Regenerate native linguistic data from the attributed PEACOCK reference tables.

Ashtadhyayi.com compilation. See peacock/vyakarana/data/PROVENANCE.md.
Only immutable data is embedded. Queries, joins and analyses run in PEACOCK.
"""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from peacock.vyakarana import (corpus, dhatu, pratyahara, samasa, sandhi, shabda,
                              sutra_engine, varna)


def pack(name, rows):
    rows = list(rows)
    lines = []
    for row in rows:
        if any("\t" in x or "\n" in x for x in row):
            raise ValueError(row)
        lines.append("\t".join(row))
    source = [f'if (path->length == sizeof(":{name}")-1 && !memcmp(path->data, ":{name}", path->length)) return p_cstring(']
    source.extend(json.dumps(x + ("\n" if i+1 < len(lines) else ""), ensure_ascii=False).replace("?", "\\?")
                  for i, x in enumerate(lines))
    return "\n".join(source) + ");\n"


def sutras():
    for rule in corpus.all_sutras():
        meta = sutra_engine.rule_detail(rule.id)
        yield (rule.id, rule.text, "~".join(r.display() for r in rule.anuvritti),
               "~".join(meta["adhikara"]), meta["kind"], meta["domain"], meta["description"])


def boundaries():
    # Compile productive vowel, visarga and consonant boundaries, with an
    # invariant prefix to detect replacements spanning more than one letter.
    endings = ["क"+x for x in sandhi.VOWEL_SIGNS.values()] + ["कः", "काः", "इः", "उः"]
    endings += [c+"्" for c in sorted(sandhi.CONSONANTS)]
    endings += sorted(sandhi.VOWELS)
    for ending in dict.fromkeys(endings):
        for first in sorted(sandhi.VOWELS | sandhi.CONSONANTS):
            try:
                result = sandhi.join("प"+ending, first+"म")
            except sandhi.SandhiError:
                continue
            if result.text.startswith("प") and result.text.endswith("म"):
                yield ending, first, result.text[1:-1], result.rule_id


def sounds():
    for c in sorted(sandhi.VOWELS | sandhi.CONSONANTS):
        yield c, varna.classify_varna(c)
        for m in sorted(pratyahara._MARKERS):
            term = c+m
            try:
                yield term, "~".join(pratyahara.expand(term))
            except pratyahara.PratyaharaError:
                pass


def declensions():
    for base in shabda.PARADIGMS:
        for form in shabda.all_rupas(base):
            yield base, form.vibhakti, form.vachana, form.rupa, form.sutra


def verbs():
    for base, entry in dhatu.DHATUS.items():
        for mode in dhatu.LAKARAS:
            forms = entry.get(mode)
            if mode == "लट्" and forms is None:
                forms = entry.get("लट्_पर") or entry.get("लट्_आत्म")
            if forms:
                for person, row in zip(dhatu.PURUSHAS, forms):
                    for number, word in zip(dhatu.VACHANAS, row):
                        yield base, mode, person, number, word, entry.get("सूत्र", "")


if __name__ == "__main__":
    tables = {
        "सूत्रकोशः": sutras(), "सन्धिकोशः": boundaries(), "वर्णकोशः": sounds(),
        "सुबन्तकोशः": declensions(), "तिङ्कोशः": verbs(),
        "धातुकोशः": ((r["dhatu"], r["artha"], r["gana"]) for r in dhatu.list_dhatus()),
        "समासकोशः": ((k, v["type"], v["vigraha"], v["sutra"]) for k, v in samasa.KNOWN_SAMASAS.items()),
    }
    payload = "".join(pack(k, v) for k, v in tables.items())
    (ROOT / "bootstrap/grammar.inc").write_bytes(payload.encode())
