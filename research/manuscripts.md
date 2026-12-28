# Manuscript collation (पाण्डुलिपिः)

`bootstrap/portable/पाण्डुलिपिः.सूत्र` (module `पाण्डुलिपिः`, embedded in
`bootstrap/library.inc`) compares **transcriptions that a researcher already
typed** for two witnesses of a text. It indexes folios and lines, reports every
differing code point, and marks uncertain readings. It never OCRs an image,
never identifies a script, never fills a lacuna and never normalises a reading.

## Why the module refuses to normalise

Silent normalisation is the classic way a collation tool destroys evidence: a
`ः`/`म्` variant, a virāma written or omitted, an avagraha present or absent —
each of these is data about the witness. Replacing them with a "correct" form
makes a later reader unable to reconstruct what the manuscript actually says.
The module therefore reports differences **per code point**, including virāma
and space, and marks a line with a `?` as uncertain while leaving its characters
untouched. `पाण्डुलिपि_प्रतिवेदनम्()` states this in the program's own output.

## Documented input convention

| Line form | Interpretation |
|---|---|
| `@पत्रम् N` (N ASCII or Devanagari digits) | the following lines belong to folio N; the per-folio line counter resets to 1 |
| any other non-blank line | a text line, numbered 1, 2, 3 … within its folio |
| blank line | skipped; it does not advance the line counter |
| a text line containing `?` | flagged as `अनिश्चिता` (uncertain); characters preserved verbatim |
| `@पत्रम्` with no number | error — the tool refuses to guess a folio number |

The `@पत्रम्` marker is a **PEACOCK convention for plain-text input**, not a
manuscriptological standard. Real projects carry folio numbers in a separate
catalogue; converting such a catalogue into this format is the caller's job and
is not claimed as automatic.

## Functions

| Function | Behaviour |
|---|---|
| `पाण्डुलिपि_वाचनम्(पाठः)` | parse a transcription into `पाण्डुलिपिपङ्क्तिः` records (`पत्रम्`, `पङ्क्तिः`, `पाठः`, `अनिश्चिता`) |
| `पाण्डुलिपि_अक्षरभेदः(अ, ब)` | list of `स्थानम् n: 'x' ≠ 'y'` lines plus `दैर्घ्यम्: m ≠ n`; empty when equal |
| `पाण्डुलिपि_सङ्ग्रहः(प्रथमा, द्वितीया)` | per-line `समानम्` / `भेदः …` / `द्वितीयः साक्षी अनुपलब्धः` |
| `पाण्डुलिपि_उद्धरणम्(पङ्क्तिः, स्रोतः)` | citation text: `स्रोतः, पत्रम् N, पङ्क्तिः M: text`, with `[अनिश्चितवाचनम्]` when flagged |
| `पाण्डुलिपि_अनिश्चिताः(पङ्क्तयः)` | indices of the uncertain lines |
| `पाण्डुलिपि_प्रतिवेदनम्()` | the module's five disclosure lines |

Collation here is **pairwise** (two witnesses per call). Differencing three or
more witnesses means calling it repeatedly; the module does not hide a
majority-vote reconstruction.

## What this is *not*

* **Not OCR.** No image is read, no character is recognised. `research/README.md`
  and the release notes list text recognition as unimplemented.
* **Not script identification.** Script, language and date are supplied by the
  researcher; the module has no paleographic model.
* **Not authority.** `पाण्डुलिपि_प्रतिवेदनम्()[3]` says in the program's own
  words that the tool does not authenticate a source. Citations printed by
  `पाण्डुलिपि_उद्धरणम्` carry whatever source string the caller passed; the
  module cannot verify that a given edition contains a given reading.
* **Not a stemma.** It reports differences; it does not infer a family tree.

## Verified behaviour

`tests/native/पाण्डुलिपिः.सूत्र`, run as block `3e` of `tests/native/run.सूत्र`:

| Input | Result |
|---|---|
| two folios, one blank line | 2 records: folio 1 line 1, folio 2 line 1 |
| `रामः` vs `रामम्` | `["स्थानम् 4: 'ः' ≠ 'म'", "दैर्घ्यम्: 4 ≠ 5"]` |
| `राम` vs `राम` | `[]` |
| differing second line | `पत्रम् 2, पङ्क्तिः 1: भेदः | …` (every differing code point) |
| missing second witness | `… द्वितीयः साक्षी अनुपलब्धः` |
| `@पत्रम्\nपङ्क्तिः` | error, no record produced |

## Related work and honest gap

The collation model here — witnesses, readings, explicit uncertainty — is the
standard descriptive vocabulary of textual criticism; the repository asserts no
specific edition, catalogue or sūtra as its source, because none was collated
while writing this module. Linking it to real manuscript catalogues (NCC,
Sanskrit manuscripts portals) is future work and would need the catalogue data
to be imported by a researcher, not scraped.
