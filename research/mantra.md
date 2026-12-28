# Mantra as a symbolic module (मन्त्रः)

`bootstrap/portable/मन्त्रः.सूत्र` (module `मन्त्रः`, embedded in
`bootstrap/library.inc`) turns a written mantra line into a small,
deterministic piece of algebra over **Z/7**. It is a symbolic-computation
module with a mantra-shaped interface, and nothing more: no sound, no
recitation, no health, no astrology, no supernatural claim of any kind. Every
name below is either a plain Sanskrit word used in its ordinary sense or a
newly coined identifier, and the module header says so.

## Newly coined terminology (not historical)

| Identifier | Meaning in this code | Provenance |
|---|---|---|
| `मन्त्र_मौनसङ्केतः` (silence code) | the canonical text form of an akṣara-state vector, e.g. `राम` → `"3-0"` | PEACOCK-original name and format |
| `मन्त्र_अन्तर्ध्वनिः` (inner tone) | the per-akṣara numeric triple `(guru?, mātrā, index)` derived from the written text | PEACOCK-original; *not* a claim about acoustics |
| `मन्त्र_आवर्तन` (cycling) | the map T(x) = (3x + 1) mod 7 applied per state | PEACOCK-original |
| `मन्त्र_प्रत्यावर्तन` (inverse cycling) | T⁻¹(y) = 5(y − 1) mod 7 | PEACOCK-original |
| `मन्त्र_चक्रः`, `मन्त्र_चक्रात्मकः` (cycle) | iteration count and the first *n* iterates | PEACOCK-original |

None of these five are described anywhere as "ancient". They are programming
constructs that use mantra vocabulary; the module states this in its own
comment block so that no reader can mistake the engineering for a tradition.

## The mathematics, stated exactly

* Akṣara states: `मात्रा ∈ {1,2,3}` (hrasva/dīrgha/pluta) and `guru ∈ {0,1}`
  give the state `(mātrā − 1)·2 + guru ∈ {0,…,5}`. State 6 is unused by the
  encoder but accepted by the arithmetic, so the domain of T is `0…6`.
* 7 is prime, and 3 · 5 = 15 ≡ 1 (mod 7). Hence T(x) = 3x + 1 is a bijection on
  Z/7 with inverse T⁻¹(y) = 5(y − 1).
* T has the unique fixed point x = 3 (3·3 + 1 = 10 ≡ 3). Every other point lies
  on a cycle of period 6, because the multiplicative order of 3 mod 7 is 6.
  So a cycle length can only be 1 (all states 3) or 6.
* `मन्त्र_चक्रः([३])` = 1, `मन्त्र_चक्रः([०])` = 6, `मन्त्र_चक्रः([०,३])` = 6.

These facts are elementary and are proved by the three-line argument above;
the module repeats them in its header and `tests/native/मन्त्रः.सूत्र` asserts
the numeric consequences (`T` then `T⁻¹` is the identity on all 7 states,
orbits, fixed point, period).

## Attribution

The akṣara weighting used for the state comes from the prosody module
`bootstrap/portable/छन्दस्.सूत्र` (see [chandas.md](chandas.md)), i.e. the
traditional light/heavy rules that are already documented there. The algebra
above is textbook modular arithmetic; no historical text is claimed as its
source, and no sūtra number is asserted.

## What it does not do

* No audio, no pitch, no tempo, no "vibration" analysis. The state comes from
  the **written** characters only, via the prosody segmenter.
* No claim about religious efficacy, meditation, memory, healing or well-being.
  Nothing in the module measures, predicts or promises such an effect.
* No claim that any tradition ever used this particular map. It is an invented,
  fully specified toy algebra, chosen because a 7-element bijection is small
  enough to prove exhaustively.
* `मन्त्र_प्रतिवेदनम्()` exists so that a caller can print the module's own
  limits; the tests assert that it discloses (a) no audio analysis,
  (b) no supernatural claim, (c) no health claim, and (d) the invented mapping.

## Verified behaviour

`tests/native/मन्त्रः.सूत्र` (~30 assertions, also run as block `3d` of
`tests/native/run.सूत्र`):

| Input | Result |
|---|---|
| `मन्त्र_स्थितयः("राम")` | `[3, 0]`, silence code `"3-0"` |
| `मन्त्र_सङ्केतवाचनम्("3-0-3")` | `[3, 0, 3]`; malformed codes raise |
| `मन्त्र_आवर्तन([०,१,२,३,४,५,६])` | `[1,4,0,3,6,2,5]` |
| `मन्त्र_प्रत्यावर्तन(मन्त्र_आवर्तन(x))` | `x` for every state |
| `मन्त्र_चक्रः([०])` / `([३])` | 6 / 1 |
| `मन्त्र_अन्तर्ध्वनिः("रामः अत्र")` | 4 akṣaras → 12 numbers |
