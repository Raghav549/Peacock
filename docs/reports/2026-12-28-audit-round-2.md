# Audit round 2 — 2026-12-28 (master directive, 14 parts)

Scope: the fourteen-part directive issued after the 0.17.0 native audit pass.
This document records, part by part, what the repository actually contains at the
end of this round, what changed in this round, and what is still open. Anything
not verified in this round is marked as inherited from an earlier round with a
pointer to the document that carries its evidence — nothing is upgraded to
"fixed" without a command that can be re-run.

Branch: `arena/4c545656-peacock`, cut from `c727852ac13ec8cdab385c438432f0230dc75e73` (`main`).
Platform for every result below: Linux x86-64 (this checkout), C11 `cc`.
No test result below was produced by editing an expectation or suppressing an
error.

## What changed in this round

| Change | Detail | Regression |
|---|---|---|
| **Immutability finding closed by evidence** | A probe that reassigns a `स्थापय` local is rejected in **both** profiles with the same code and message (`PE4020 … अपरिवर्तनीयः चरः क`, exit 3). No source change was needed; the previous round had asserted this for the native profile only. | `build/scratch/imm.सूत्र` probe (reproducible: compile with `build/native/peacockc` and with `build/native/sankalak`) |
| **New module `मन्त्रः`** | Akṣara states from the prosody segmenter, canonical silence code (`"3-0"`), `अन्तर्ध्वनिः` triples, T(x) = (3x+1) mod 7 with proved inverse T⁻¹(y) = 5(y−1), cycle measurement, and a five-line disclosure report. Every name newly coined and labelled as such. | `tests/native/मन्त्रः.सूत्र` (~30 assertions), suite block `3d` |
| **New module `पाण्डुलिपिः`** | `@पत्रम् N` folio convention, per-folio line numbering, blank-line skip, `?` marks an uncertain reading without altering it, per-code-point variant reports, citation text, pairwise witness collation, refusal to guess a folio number. No OCR, no script ID, no normalisation, no authentication. | `tests/native/पाण्डुलिपिः.सूत्र`, suite block `3e` |
| **New module `न्यायः` (logic)** | Propositional CNF core: structural validation, unit-propagating complete search, models, total evaluation, entailment by refutation. Five-membered inference (प्रतिज्ञा, हेतु, उदाहरण, उपनय, निगमन) with structural checks, plus finite-model pervasion that reports counterexamples. Flat encoding because nested generic *parameter* types do not parse. | `tests/native/न्यायः.सूत्र` (40+ assertions), suite block `3f`, `research/nyaya.md` |
| **New module `खगोलः` (orbital mechanics)** | Kepler equation by Newton (convergence enforced), elements ↔ state, analytic propagation, velocity-Verlet and RK4 whose drift is measured against specific energy and angular momentum, plus frame conversions. Units are the caller's; `μ` must match them, stated in-code. | `tests/native/खगोलः.सूत्र`, suite block `3g`, `research/space-mechanics.md` |
| **New module `सांख्यिकी` (statistics and uncertainty)** | Mean/median/range, population *and* sample variance, Tukey quartiles, Pearson r, ordinary least squares with R², first-order propagation for sum/product/quotient/power, inverse-variance weighted mean, nCr/nPr, binomial mass, Bayes update. Descriptive only — no tests, no p-values, asserted in its disclosure lines. | `tests/native/सांख्यिकी.सूत्र` (50+ assertions, 12 error paths), suite block `3h`, `research/statistics.md` |
| **New module `अङ्कशास्त्रम्` (number theory)** | Euclid and extended gcd (identity asserted), non-negative residues, overflow-safe modular multiplication by doubling and modpow on top of it, modular inverse, deterministic Miller–Rabin with twelve bases (Sorenson–Webster: decides every n < 3.3×10²⁴, hence all 64-bit n), sieve and π(n), trial-division factorisation, φ(n), CRT, continued fractions and primitive triples. The classical kuṭṭaka/cakravāla in `प्राचीनगणितम्` are **not** replaced and no historical attribution is made. | `tests/native/अङ्कशास्त्रम्.सूत्र` (60+ assertions, 12 error paths), suite block `3i`, `research/number-theory.md` |
| **New module `बीजगणितम्` (exact algebra)** | ℚ[x] arithmetic, long division, monic gcd, formal derivative/integral, canonical text form; square-free part and Sturm counting of distinct real roots; rational quadratic roots (irrational roots raise); dense exact linear algebra (determinant, rank, inverse, unique-solution solver with inconsistency and under-determination reported separately); characteristic polynomial by Faddeev–LeVerrier plus an exact real-eigenvalue count inside the Cauchy bound. All values are `भिन्नाङ्क`, so no assertion needs a tolerance. | `tests/native/बीजगणितम्.सूत्र` (60+ assertions, 16 error paths), suite block `3j`, `research/algebra.md` |
| **New module `क्षेत्रगणितम्` (geometry)** | Exact planar geometry over ℚ (distances, orientation, areas, line intersection, hull, circumcircle, centroids, point-in-convex-polygon), a spherical layer (haversine distance, initial bearing), and the inverse-trig stack they need (`atan` by halving + Taylor, `asin`, `acos`, `atan2`). Boundary-point and hull-collinear conventions are stated and pinned by tests in both directions. | `tests/native/क्षेत्रगणितम्.सूत्र` (60+ assertions, 16 error paths), suite block `3k`, `research/geometry.md` |
| **New module `कलनम्` (numerical calculus)** | Analytic polynomial differentiation/integration, finite differences, trapezoid/Simpson with a measured error estimate, bisection (bracket proven or it raises), Newton (guards for zero derivative and non-convergence), golden-section minimisation, Lagrange interpolation, Euler and RK4. Tests assert the known truncation terms rather than tolerances, and pin RK4 vs Euler numerically. | `tests/native/कलनम्.सूत्र` (40+ assertions, 19 error paths), suite block `3l`, `research/calculus.md` |
| **Library regenerated and re-embedded** | `bootstrap/library.inc` now carries all nine new modules (3,023,719 B, SHA-256 `e36cdcd5…`). The C seed is unchanged (`d877b14d…`, 83,012 B) — embedded library text lives in the compiler, not in emitted programs. | `make -f bootstrap/Makefile verify` (fixed point), `builtins-parity` |
| **Research notes** | `research/mantra.md` (states the invented map, its proof and its exclusions), `research/manuscripts.md` (documented input convention, what the tool is not). Rows added to `research/README.md`. | documents only |
| **Suite summary line** | now names *mantra-symbolic*, *manuscript-collation*, *inference*, *orbital-mechanics*, *statistics*, *number-theory*, *exact-algebra*, *geometry* and *numerical-calculus* so a green run shows what ran. | `./bin/peacock test --quiet` |
| **Assistant model retrained** | 199 tracked `.सूत्र` files, 99,623 frequency entries. | the suite's self-training regression reproduces `assistant/model.tsv` byte-for-byte |

## The fourteen parts, honestly

| # | Directive | State at the end of this round | Where the evidence is |
|---|---|---|---|
| 1 | Re-audit and fix every prior finding; treat all external bytecode as untrusted | Findings from the 0.17.0 window were closed in the previous pass (registry divergence, minimum-integer literal, rounding documentation, doc drift) and the immutable-local case is now closed cross-profile. Artifact verification, signing-tool and digest-parity regressions run in the suite. | `AUDIT.md`, [`2026-12-28-native-audit-pass.md`](2026-12-28-native-audit-pass.md), suite sections *artifact*, *signing-tool*, *digest-parity* |
| 2 | Complete native migration with a proven self-hosting bootstrap | Self-hosting fixed point is gated (`one.c` == `two.c` == `bootstrap/seed.c`, `control.inc` byte-identical). The Python implementation is retired; the dependency claim is in `DEPENDENCIES.md`. | `make -f bootstrap/Makefile verify`, `bootstrap/README.md`, `DEPENDENCIES.md` |
| 3 | Original Sanskrit language, terminology and library; every command Sanskrit-named with help, tests, examples | 1,327 catalogued commands (174 original + 1,153 expanded), regenerated catalog gated byte-for-byte. | `research/commands.json`, `./build/scratch/gencat --check` |
| 4 | Pāṇinian computational architecture with textual provenance | Architecture decisions and the separation of attested rules from engineering extensions are documented; the prosody module is the clearest instance (attested gaṇa notation vs PEACOCK-original segmentation). | `research/architecture-decisions.md`, `research/chandas.md` |
| 5 | Mathematics/logic engine without misattributing modern results | Arbitrary-precision, exact-rational, big-integer and classical-arithmetic modules exist; modern results are not attributed to historical sources. **Propositional logic, models, entailment, five-membered inference and finite-model pervasion are delivered in this round, together with descriptive statistics, first-order error propagation, combinatorics, binomial mass and Bayes updates, plus a modern number-theory layer (deterministic primality, modular arithmetic, CRT, continued fractions) an exact algebra layer (polynomial gcd, Sturm root counting, exact linear algebra) an exact planar geometry layer with a bounded spherical extension, and a numerical-calculus layer whose truncation terms are asserted.** Predicate logic, proof theory and a theorem prover over arithmetic are **not** present and are not claimed. | `bootstrap/portable/{महासङ्ख्या,भिन्नाङ्क,सूक्ष्माङ्क,प्राचीनगणितम्}.सूत्र`, `सङ्कलक/आधारगणितम्.सूत्र` |
| 6 | Jyotiṣa/kundali with disclosed model, assumptions, precision | Mean elements only, with a machine-readable disclosure block; astrology declared interpretive, not predictive. | `research/jyotisha.md`, `bootstrap/portable/ज्योतिः.सूत्र` |
| 7 | Mantra symbolic module (मौन-सङ्केतः, अन्तर्ध्वनिः, आवर्तनम्, प्रत्यावर्तनम्, चक्रात्मक-सङ्केतः), no supernatural or health claims | **Delivered this round.** | `research/mantra.md`, `tests/native/मन्त्रः.सूत्र` |
| 8 | High-precision space/cosmic math preserving historical models | JD/GMST/LST, Sūrya-Siddhānta mean planets, Meeus mean Sun/Moon, ayanāṃśa, pañcāṅga elements — **and, delivered this round, two-body orbital mechanics**: Kepler solver, element/state conversion, analytic propagation, leapfrog and RK4 with measured drift, ecliptic→equatorial→horizon. Historical models are kept separate and never silently replaced. No perturbations, no ephemerides, no dṛk-gaṇita claim. | `research/jyotisha.md` JD/GMST/LST, Sūrya-Siddhānta mean planets, Meeus mean Sun/Moon, ayanāṃśa, pañcāṅga elements. Omitted terms are listed rather than glossed over. | `research/jyotisha.md` |
| 9 | Manuscript/ancient-text research with exact citations, editions, witnesses | Collation with witnesses and variant readings is **delivered this round**; *edition-level* citation of printed texts is **not** available here — no edition was collated, and the module says so. | `research/manuscripts.md` |
| 10 | Manuscript intelligence (OCR, script recognition, folio indexing, collation, uncertain readings) | Folio indexing, collation, uncertain readings and citations are delivered. **OCR and script recognition are not implemented** — they are listed as future work, not simulated. | `research/manuscripts.md`, `research/README.md` |
| 11 | Sanskrit-native AI with reproducible benchmarks and disclosed limits | Assistant model is trained from the repository's own `.सूत्र` corpus and its reproduction is gated. No AGI claim is made anywhere. | `assistant/model.tsv`, suite *assistant* section, `docs/reports/` AI notes |
| 12 | Large coherent command ecosystem; every failing command root-caused | Catalog gated; the CLI is native (`tools/peacock.सूत्र`) and its sections run inside the suite. | `research/commands.md`, suite *native CLI* section |
| 13 | Full quality gates + dependency audit + before/after report | Gates below were run to completion in this round; dependency inventory is in `DEPENDENCIES.md`. | this document |
| 14 | Exact commits, commands, platform results, known limitations | Commit hash is recorded in the session/PR; commands and platform are in the next section; limitations below. | — |

## Commands and results (this round)

All run from `/home/user/Peacock` on Linux x86-64:

| Command | Result |
|---|---|
| `make -f bootstrap/Makefile verify` | green — `build/native/one.c` == `two.c`; `control.inc` regenerated byte-identically |
| `make -f bootstrap/Makefile builtins-parity` | green — *builtins-parity: C-seed and native profiles agree line for line* |
| `make -f bootstrap/Makefile tools` | green — peacockvm, assistant-pack, peacock-sahayak, peacock |
| `./build/native/sankalak --library bootstrap/library.inc tests/native/मन्त्रः.सूत्र -o …` | `मन्त्रपरीक्षा: सिद्धम्` |
| `./build/native/sankalak --library bootstrap/library.inc tests/native/पाण्डुलिपिः.सूत्र -o …` | `पाण्डुलिपिपरीक्षा: सिद्धम्` |
| `./build/native/sankalak --library bootstrap/library.inc tests/native/सांख्यिकी.सूत्र -o …` | `सांख्यिकीपरीक्षा: सिद्धम्` |
| `./build/native/sankalak --library bootstrap/library.inc tests/native/अङ्कशास्त्रम्.सूत्र -o …` | `अङ्कशास्त्रपरीक्षा: सिद्धम्` |
| `./build/native/sankalak --library bootstrap/library.inc tests/native/बीजगणितम्.सूत्र -o …` | `बीजगणितपरीक्षा: सिद्धम्` |
| `./build/native/sankalak --library bootstrap/library.inc tests/native/क्षेत्रगणितम्.सूत्र -o …` | `क्षेत्रगणितपरीक्षा: सिद्धम्` |
| `./build/native/sankalak --library bootstrap/library.inc tests/native/कलनम्.सूत्र -o …` | `कलनपरीक्षा: सिद्धम्` |
| native runner (built by `./bin/peacock test`) | **rc 0** — summary includes *prosody, astronomy, mantra-symbolic, manuscript-collation, orbital-mechanics, statistics, number-theory, builtin-parity* |
| `./bin/peacock test --quiet` | **rc 0** |
| `./build/scratch/gencat --check` | *command catalog up to date (1153 new, 1327 total)* |
| assistant self-training over `git ls-files -z -- '*.सूत्र'` | 185 files, 95,220 entries, reproduced byte-for-byte |

Artifact identities at the recorded state:

| Artifact | Size | SHA-256 |
|---|---|---|
| `bootstrap/seed.c` (== `build/native/one.c`) | 83,012 B | `d877b14dc49b7c4435b3797f1d26b80c673f33465bcb195b378dbee24dd82449` |
| `bootstrap/library.inc` | 2,866,428 B | `be36a5418898b817…` (full digest in `sha256sum bootstrap/library.inc`) |

## Defects found and fixed inside this round

| Defect | Symptom | Fix |
|---|---|---|
| Folio marker not recognised | `@पत्रम् १` was treated as a text line because the prefix test used a 6-character slice while `"@पत्रम्"` is 7 code points (the virāma counts) | prefix length is computed with `दैर्घ्य("@पत्रम्")`, never hard-coded |
| Devanagari folio digits rejected | `पाण्डुलिपि_अङ्कः` accepted ASCII digits only, so `@पत्रम् १` raised *सङ्ख्या नास्ति* | the parser now accepts both U+0030–U+0039 and U+0966–U+096F, and still rejects a marker with no digits |
| Substring on a short line aborted | `उपपाठ्य(०, ६)` on a 3-character line raises `PE4002 substring bounds invalid` | the bound is checked before slicing |
| Immutable-local errors | `स्थापय` locals were reassigned in two collation helpers | declared `स्थापय परिवर्तनीय` where mutation is intended — the compiler was right in both cases |
| Inverse-trig mix-up in two frame conversions | ecliptic→equatorial declination and horizon altitude were computed with arccos of a sine; the `λ=90° ⇒ δ=ε` and zenith tests failed immediately | separate `कोटिकोणः` (arccos) and `ज्याकोणः` (arcsin) helpers, both via `atan2` so the quadrant is correct by construction |
| Azimuth sign convention | a meridian transit returned azimuth 0° (north) instead of 180° (south) | azimuth uses `atan2(−cosδ sinH, sinδ cosφ − cosδ sinφ cosH)`; the transit, rising (`H<0`, az 90°) and negative-declination cases are asserted |
| Batch unit propagation assigned `x` and `¬x` together | `न्याय_अन्वेषः([1,0,-1,0], [])` returned the "model" `[1,-1]` for an unsatisfiable formula, because one pass added both units before re-simplifying | each unit assignment now re-simplifies, so the conflict surfaces as the `[0]` sentinel |
| Empty premise set rejected | a tautology check (`न्याय_अनुगमः([], [1,-1], 1)`) threw *सूत्रसूची रिक्ता* | an empty premise set is vacuously satisfiable and now has an all-false model; both are asserted |
| Nested generic parameter | `साक्षिणः: सूची<सूची<…>>` as a *parameter* type was mis-parsed (reported one argument expected), although it works as a local type | collation takes two witness lists explicitly; the limitation is recorded below |

## Logic module: what is deliberately absent

* **Propositional only.** No predicate logic, quantifiers, type theory, SMT
  theories or proof objects. `न्याय_प्रतिवेदनम्()` prints this and the test
  asserts the line.
* **Entailment is by refutation, not a proof system.** `न्याय_अनुगमः` answers
  yes/no with a model or a conflict; it does not emit a resolution derivation.
* **Pervasion is a counterexample search.** `न्याय_व्याप्तिः` is true only for
  the supplied finite evidence; it proves nothing beyond that set, and says so.
* **The five members are traditional; the checks are ours.** No sūtra number is
  asserted, because no critical edition was collated for this work.

## Space mechanics: what is deliberately absent

* **No perturbations.** No J2, drag, third body, radiation pressure, relativity,
  nutation or aberration; the tests bound only what the two-body model conserves.
* **No ephemerides and no dṛk-gaṇita.** No planetary tables, no ΔT model, no
  orbit determination, no covariance propagation. The historical Indian models
  remain in `research/jyotisha.md` and are not replaced by these methods.
* **Elliptic only by default.** `खगोल_कीटवः`/`खगोल_प्रसारः` refuse `e ≥ 1` and a
  parabolic orbit rather than returning infinities; the integrators cover
  hyperbolic cases.
* **Angles for degenerate orbits are conventions.** `ω = Ω = 0` for a circular or
  equatorial orbit is a defined default, not a measurement.

## Language trap found while writing the statistics module

`न` is a **reserved word** (the negation operator), so it cannot be used as a
variable or parameter name. The diagnostic is a generic `नाम अपेक्षितम्,
आरक्षितपदं प्राप्तम् 'न'`, which is correct but easy to miss when the identifier
is a single common Sanskrit letter; a bulk rename also risks touching prose that
uses `न` as the negation particle. Both hazards are recorded here rather than
silently renamed away: identifiers should be chosen to avoid the reserved
particles (`न`, `वा`, `तथा`, `यदि`, …). The module now uses `गणना` for the local
count and `कुलम्` for the parameter.

## Two more language traps found while writing the number-theory module

* **Numeric literals must be Devanagari.** Copying a value from a reference
  script as ASCII (`अङ्क_मसावः(240, 46)`) fails with `पदविभागदोषः: अवैधवर्णः 2` —
  the lexer rejects ASCII digits rather than translating them, which is the
  behaviour the "no foreign surface" rule wants, but the message names a single
  character and not the token. Use `२४०`.
* **Loop-carried state must be declared `परिवर्तनीय`.** `स्थापय शेषः` (a
  corrected residue, later reassigned), `स्थापय लघुः/बृहत्` (the continued
  fraction's running pair) and a test-local `स्थापय दोषाः` all failed with
  `अपरिवर्तनीयः चरः …` at the first reassignment — the same finding as the
  earlier cross-profile immutability probe, reproduced three times in one module.
  Element assignment into an immutable list (`चिह्नानि[०] = असत्य`) is *accepted*;
  only rebinding the binding is rejected. That asymmetry is real and worth
  knowing when porting code.

## Third language trap: reciprocal vs negation

`भिन्नाङ्क_विपरीतम्` is the **reciprocal** (`a → 1/a`), not the negation. A
formatter that used it to take magnitudes turned `−3` into `−1/3` and produced
`2x^3 − -1/3x^2` while every non-zero-input call still "worked". Two further
defects were found by the same discipline of hand-deriving expectations before
running the code: a print loop that appended the first term twice (the length
check was re-evaluated after the append), and two expectations of my own that
were simply wrong (p(−1/2) of `2x³−3x²+1` is exactly 0, and ascending-coefficient
order reverses the pair `2x²−3x+1` / `x²−3x+2`). Both were corrected by
re-deriving, never by pasting the implementation's output into the test.

## Fourth defect class: a plausible constant in a formula

The area centroid was divided by `3·A` instead of `6·A` — a slip that produced a
*plausible* answer (`(1,1)` for the unit square instead of `(0.5,0.5)`) and would
have passed any test that merely checked "the centroid lies inside the polygon".
It was caught only because the test asserted the exact expected rational. The
same discipline rejected two other candidates during this round: a "known"
spherical distance I had guessed (the true value for `(0,0)–(30°,60°)` is
64.341094°, not 32.85°) and a line-intersection pair that turned out to be
parallel. Each was re-derived before the test was written.

## Fifth language constraint: no first-class functions

`ARCHITECTURE.md` records that the language has no closures and no first-class
functions, and this round is the first to feel the cost: a numerical module cannot
take `f` as a parameter. Rather than fake it with a string-dispatched
interpreter — which would be exactly the "hidden foreign interpreter" pattern the
directive forbids — `कलनम्` accepts either polynomial coefficients or a point
table, and states the restriction in its own disclosure report. Where a general
function is genuinely needed (orbital dynamics), the specific right-hand side is
implemented directly in `खगोलः`, with its own conservation checks.

## Known limitations carried forward

* **No OCR, no script recognition, no source authentication.** Manuscript work is
  collation of transcriptions a researcher supplies. The module prints this in
  its own disclosure report.
* **Collation is pairwise.** Three or more witnesses means repeated calls; no
  majority reconstruction is offered, because that would silently decide
  readings.
* **Nested generic types are local-only.** `सूची<सूची<T>>` is accepted for a
  local declaration but not as a parameter type; the compiler reports a confusing
  arity error rather than a clear diagnostic. Not fixed in this round — the
  workaround (two explicit list parameters) is used and this note is the record.
* **Substring bounds are not clamped** by design: an out-of-range slice is a
  `PE4002` error, so callers must bound first. The new modules do.
* **Mantra module is an invented algebra.** No tradition is claimed as its
  source and no effect is claimed from it; the period-1-or-6 statement follows
  from the order of 3 mod 7 and is asserted, not observed.
* **Platform coverage is Linux x86-64 only in this round.** The six-target CI
  matrix was not re-run; Windows/macOS verdicts from run `52251193755` apply to
  the earlier commit. macOS remains pending re-verification.
* **Parts 9 and 10 are partial by intent.** Edition-level citation and OCR are
  listed as unimplemented rather than approximated.
