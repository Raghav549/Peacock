# Jyotiṣa: astronomy in the native library

`bootstrap/portable/ज्योतिः.सूत्र` (module `ज्योतिः`) provides Julian-day
conversion, sidereal time, mean planetary longitudes under two disclosed
models, ayanāṃśa, and the calendrical quantities tithi, nakshatra, yoga,
karana, vāra, plus ascendant and sunrise/sunset. Everything is computed from
the arguments passed in; no ephemeris file and no external service is used.

**Scope statement that the module repeats in its own output
(`ज्योतिः_प्रतिवेदनम्`):** these are *mean-element* models. They are not true
(dṛk) planetary positions, and the calendrical names are computational
definitions from the Indian calendrical tradition, **not** predictions,
fortunes or health claims.

## Model 1 — Sūrya-Siddhānta mean planets

Revolution counts in one Mahāyuga of 4,320,000 years, with 1,577,917,828
civil (sāvana) days:

| Body | Revolutions per Mahāyuga |
|---|---|
| Sun | 4,320,000 |
| Moon | 57,753,336 |
| Mars | 2,296,824 |
| Mercury | 17,937,020 |
| Jupiter | 364,220 |
| Venus | 7,023,889 |
| Saturn | 1,465,668 |
| Moon's apogee (चन्द्रोच्च) | 488,219 |
| Rāhu (node, retrograde) | −232,238 |

Mean longitude = 360° × fractional part of `revolutions × ahargana /
1,577,917,828`, with ahargana = JD − epoch. Because the model is purely mean,
it carries no equation of centre, no evection/variation, no nodal correction
and no bīja (Sūrya-Siddhānta's own longitude correction). Its deviation from a
true position is therefore of order the omitted terms — degrees for the Moon,
under two degrees for the Sun — and it must not be used where an almanac is
required.

**Epoch used here:** ahargana is counted from JD 588465.5, i.e. 0h UT on
18 February 3102 BCE in the Julian calendar, the conventional Kali epoch. The
classical tradition anchors the same date at mean sunrise in Ujjain; that
anchor is at most ~0.04 day later, which shifts a mean longitude by at most
~0.02° (Sun) and ~0.5° (Moon). The choice is stated here rather than buried,
and `ज्योतिः_कलियुग_जेडी()` returns the constant.

Source: Sūrya-Siddhānta, the revolution table (Burgess's 1860 translation is
the edition recorded in `references.bib` as `burgess1860suryasiddhanta`). The
numbers above are the standard transmitted values; this repository asserts no
verse number and did not collate a printed edition for them.

## Model 2 — modern mean elements (Meeus)

For comparison and for the calendrical functions' sanity:

* mean solar longitude `L₀ = 280.46646° + 36000.76983°·T + 0.0003032°·T²`
* mean lunar longitude `L₀ = 218.3164477° + 481267.88123421°·T − 0.0015786°·T²`
* mean sidereal time at Greenwich `GMST = 280.46061837° + 360.98564736629°·d`

with `T` in Julian centuries and `d` in days from J2000.0. These are the
linear parts of Meeus, *Astronomical Algorithms* (2nd ed., 1998), §25.2, §47.1
and §12.4. The omitted terms (the T²/T³ sidereal term, the equation of centre
≈ ±1.91°, lunar periodic terms of order degrees) bound the accuracy: this
module is a mean-element calculator, not an ephemeris.

Meeus's book is a published reference; it was **not** downloaded or checked
online during this work, and no page image or equation transcription was
verified against it here. The three constants above are the values the module
uses and are the values the test file asserts at J2000.0.

## Ayanāṃśa

A linear approximation to the Lahiri (Chitrapakṣa) ayanāṃśa:

```
ayanāṃśa(JD) = 23.857083° + 50.290966″ × (JD − 2451545.0) / 365.2425
```

23.857083° = 23°51′25.5″ at 2000.0. The rate is the mean precession-derived
value used by the Indian Astronomical Ephemeris convention. Over 1900–2100 the
residual against the official polynomial is of order one arcminute, and this
linear form is **not** a substitute for the published formula. Sidereal
(nirayaṇa) longitude is `tropical − ayanāṃśa`, wrapped to [0°, 360°).

## Calendrical quantities (computational definitions)

| Quantity | Definition used here | Notes |
|---|---|---|
| tithi | `floor(((λ_moon − λ_sun) mod 360°) / 12°) + 1`, 1–30; 1–15 śukla, 16–30 kṛṣṇa | the standard 12° elongation step |
| nakshatra | `floor((λ_sidereal mod 360°) / (360°/27)) + 1`, 1–27 | equal 13°20′ divisions; the traditional unequal (yogatārā) scheme is **not** used |
| yoga | `floor(((λ_sun + λ_moon) mod 360°) / (360°/27)) + 1`, 1–27 | arithmetic definition |
| karana | `floor(((λ_moon − λ_sun) mod 360°) / 6°) + 1`, 1–60 | half-tithi; the seven movable + four fixed names are used, with kṛṣṇa-caturdaśī's sequence respected by name only |
| vāra | `floor(JD + 1.5) mod 7`, 0 = Sunday | JD 2451545.0 is a Saturday |

The names (tithi, nakshatra, yoga, karana, vāra, the twelve rāśis and the
twelve bhāvas) are traditional labels. The bhāva list in `ज्योतिः_भावनामानि()`
is a name list only: **no bhāva interpretation is computed or endorsed.**

## Ascendant and sunrise

* Ascendant: `λ = atan2(cos θ, −(sin θ·cos ε + tan φ·sin ε))`, with θ the local
  apparent sidereal angle and ε = 23.4392911°. Tropical result, wrapped.
* Sunrise/sunset: hour angle from `cos H = (sin(−0.833°) − sin φ·sin δ) /
  (cos φ·cos δ)`, then `12h ∓ H/15` converted from local mean time to UT by
  `−λ/15`, wrapped into [0h, 24h). δ is the **mean** solar declination, and no
  equation of time, refraction model or parallax is applied, so the result is
  good to a few minutes, not seconds. A latitude where the Sun does not rise
  (|cos H| > 1) raises an error instead of returning a plausible-looking value.

## Test anchors

`tests/native/ज्योतिः.सूत्र` checks, by hand or by published identity:

* JD(2000-01-01 12:00 UT) = 2451545.0; JD(1582-10-15) = 2299160.5 (Gregorian
  start) versus JD(1582-10-04) = 2299159.5 (Julian); JD(0001-01-01, Julian) =
  1721423.5; JD(2026-12-28) = 2461402.5; JD(−3101-02-18) = 588465.5.
* GMST(J2000.0) = 280.46061837°; mean solar L₀ = 280.46646°; mean lunar
  L₀ = 218.3164477°.
* ayanāṃśa(2000.0) = 23.857083°, and its 100-year increment.
* nirayaṇa Sun at J2000.0 = 256.609377° → rāśi 9 (dhanuḥ), nakshatra 20
  (pūrvāṣāḍhā).
* tithi/karana/yoga boundary values, vāra for JD 2451545.0 (Saturday).
* Ascendant at (J2000.0, φ = 0, λ = 0) = 11.378° ± 0.01°; at φ = 23.5°,
  λ = 75.78° = 96.450° ± 0.01°.
* Sunrise at the equinox on the equator = 5.944 h ± 0.05 h UT, sunset −
  sunrise = 12.111 h ± 0.1 h, and 15° of longitude moves it by exactly one
  hour; the polar no-rise case raises.

## Limits

No nutation, aberration, parallax, refraction, equation of centre, true
planets, dṛk-gaṇita, pañcāṅga cross-checks, or historical time-scale (ΔT)
handling. Dates are proleptic (astronomical year numbering, year 0 = 1 BCE).
Nothing here is a basis for prediction; the cultural interpretation of the
computed names is outside the library.
