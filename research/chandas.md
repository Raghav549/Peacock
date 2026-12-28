# Chandas: prosody in the native library

`bootstrap/portable/छन्दस्.सूत्र` (module `छन्दस्`, embedded in
`bootstrap/library.inc`) computes the light/heavy (लघु/गुरु) weight of each
syllable of a Devanagari line, the resulting gaṇa sequence, and the name of a
matching classical metre. It is a deterministic string algorithm over the
Unicode syllable inventory; it is not a prosody engine that understands
Saṃskṛta morphology.

## What is attested, and what this code adds

| Element | Status | Where |
|---|---|---|
| Eight triads य `LGG`, म `GGG`, त `GGL`, र `GLG`, ज `LGL`, भ `GLL`, न `LLL`, स `LLG`; single ल `L`, ग `G` | The gaṇa notation of the Chandaḥśāstra tradition. The triads are the classical mnemonic groups; the assignment above is the standard one used in prosody manuals. | `छन्दस्_गणाः`, `छन्दस्_गणपाठः` |
| Weight rules: a long vowel is heavy; a vowel followed by anusvāra/visarga is heavy; a vowel followed by a conjunct consonant is heavy; a line-final syllable is optionally heavy (pādānta) | Classical rules, applied mechanically. The pādānta option is exposed as an explicit flag, never applied silently. | `छन्दस्_खण्डस्वरः` |
| Metre definitions (इन्द्रवज्रा, उपेन्द्रवज्रा, वसन्ततिलका, मालिनी, मन्दाक्रान्ता, शिखरिणी, हरिणी, शार्दूलविक्रीडितम्, स्रग्धरा, भुजङ्गप्रयातम्) | The gaṇa strings are the ones transmitted in the Piṅgala tradition and repeated in later prosody handbooks (e.g. *Vṛttaratnākara*). This repository asserts **no sūtra number** for any of them: the printed editions were not collated during this work, and each record carries a `स्रोतः` field saying so. | `छन्दस्_वृत्तकोशः` |
| आर्या as a mātrā-counting (jāti) metre | The mātrā bands (12/18/12/15 with the gīti variants) follow the traditional description; the band table here is a computational restatement. | `छन्दस्_आर्याविभागः` |
| Syllable segmentation from Unicode classes, the virāma-final chunk merge at pādānta, the `छन्दस्_सङ्केतवृत्तम्` / `छन्दस्_सङ्केताक्षराणि` test hooks | **PEACOCK-original engineering**, not from any text. These are heuristics that make the weight computation total and testable. | `छन्दस्_खण्डाः` |

Terminology note: the identifiers in this module (e.g. `छन्दस्_खण्डस्वरः`,
`छन्दस्_सङ्केताक्षराणि`) are newly coined names for code, not historical terms.
The user-facing metre names are the traditional ones.

## What it does not do

* No sandhi splitting, no lexicon, no morphological analysis. A chunk is split
  by vowel/consonant classes only, so a written conjunct that a reader would
  resolve differently is segmented the way the code points say.
* No prāṇa/gaṇa-mātrā treatment of आर्या beyond the simple mātrā bands.
* No claim about any poet's composition: the output is a weight sequence, and
  the library states this in its own header.
* The metre table is a small attested subset, not a full catalogue.

## Verified behaviour

`tests/native/छन्दस्.सूत्र` (run by `./bin/peacock test`, also directly with
`./build/native/sankalak --library bootstrap/library.inc tests/native/छन्दस्.सूत्र -o out && ./out`)
pins, among others:

| Input | Chunks | Weights |
|---|---|---|
| `राम` | `[रा][म]` | `G L` |
| `सोऽयम्` | `[सो][यम्]` | `G G` |
| `रामम्` | `[रा][मम्]` | `G G` |
| `धर्म` | `[ध][र्म]` | `G L` |
| `कृष्ण` | `[कृ][ष्ण]` | `G L` |
| `कमल` | `[क][म][ल]` | `L L L` |
| `ॐ` | `[ॐ]` | `G` |
| `रामः अत्र । १` | `[रा][मः][अ][त्र]` | `G G G L` |

and the gaṇa expansions (`"य म न स भ ल ग"` → `LGGGGGLLLLLGGLLLG`), one
āryā band result (30 syllables → vibhāga 1, 32 → gīti, 6 → −1), and the
line-independent `G/L` constructors.

## Sources

* Piṅgala, *Chandaḥśāstra* — gaṇa notation and the combinatorial sūtras. In
  this repository: `anandajoti2004chandas`, `shah2013pingala` (both recorded as
  located but not collated critically here).
* Later prosody handbooks (*Vṛttaratnākara* and successors) — the named
  samavṛtta patterns. Not collated here; the module says so per entry.
* The Unicode syllable classes used for segmentation come from the Devanagari
  block itself, not from a text.
