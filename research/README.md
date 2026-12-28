# PEACOCK research programme

The [sound-range study](sound-ranges.md) documents the native प्रत्याहार algorithm, sources, marker selection and limits.

For reproducible compiler experiments start with the [native seed procedure](../bootstrap/README.md). The [current verification notes](../docs/release-notes/v0.17.0.md) separate earlier Windows results from historical measurements.

This directory records the research basis, open questions, design decisions and
measurement methodology behind PEACOCK. It exists so that claims in the
repository can be traced to sources, hypotheses and evidence rather than to
enthusiasm.

## Research stance

PEACOCK is an engineering project informed by research, not a venue for novel
results. The project:

* **cites ideas** and implements them independently; it does not copy source
  code from other language implementations, engines or frameworks;
* **separates borrowed mechanisms from original contributions**; nothing in this
  repository is claimed as a new scientific discovery;
* **records negative and inconclusive results** rather than hiding them;
* **never fabricates** citations, measurements, test output or completed
  features;
* **prefers a small verified system** over a broad unverified one.

The reference implementation is deliberately modest: a Python bootstrap, a
stack VM, pure-Python tensor/agent engines, CPU 2-D/3-D rasterisers, a static UI
builder and an offline grammar corpus with a small executable rule subset. That
is the honest substrate for these questions.

## Files

| File | Contents |
|---|---|
| [references.bib](references.bib) | 237 bibliographic entries (papers, books, standards, primary texts, RFCs) covering the areas PEACOCK draws on |
| [primary-texts.md](primary-texts.md) | Primary-source ledger for Sanskrit grammatical and mathematical texts, with separate attested / modern-generalization / conventional / PEACOCK-original classes and session verification limits |
| [symbols.md](symbols.md) | Generated catalogue of 2,185 unique math symbols with provenance, source citations and executable bindings; data in `peacock/math/data/symbols.json` |
| [commands.md](commands.md) | Generated catalogue of 1,153 expanded native commands (1,327 total with the original 174); data in [commands.json](commands.json) |
| [independence-audit.md](independence-audit.md) | Reproducible repository inventory, dependency scan, verifier status and documented boundaries; data in [independence-audit.json](independence-audit.json) |
| [independence-sections.md](independence-sections.md) | Fifteen-section scoped independence audit with evidence, explicit limits, and remaining implementation/platform gaps |
| [../docs/reports/2026-12-28-native-audit-pass.md](../docs/reports/2026-12-28-native-audit-pass.md) | This pass: builtin-profile parity, range semantics, rounding names, integer-literal bound, two new modules — each with the command that produced its result |
| [chandas.md](chandas.md) | Prosody module: attested gaṇa notation versus PEACOCK-original segmentation, metre table with per-entry provenance, measured test values, limits |
| [jyotisha.md](jyotisha.md) | Astronomy module: Sūrya-Siddhānta mean planets and Meeus mean elements with formulas, epoch convention, omitted terms, error bounds, test anchors, limits |
| [native-tensor.md](native-tensor.md) | Executable Sanskrit-native flat tensors, reverse/forward differentiation, native oracles, fixed-point evidence, and scoped limits |
| [native-neural.md](native-neural.md) | Native dense construction, Adam/SGD training, exact stateful resume, activation/checkpoint round-trips, malformed-sidecar faults, observed losses/sizes/timings, and held-out/authentication limits |
| [native-security.md](native-security.md) | Native SHA-256/HMAC/HKDF known-answer and fault evidence, bootstrap parity, and cryptographic review limits |
| [literature-review.md](literature-review.md) | What the literature establishes, what PEACOCK adopts or rejects, and where the implementation is thinner than the state of the art |
| [open-questions.md](open-questions.md) | 18 numbered research questions with hypotheses, experiment designs, metrics, decision rules and current status |
| [architecture-decisions.md](architecture-decisions.md) | ADR-0001 … ADR-0023: context, decision, alternatives, consequences, and what would reverse each decision |
| [benchmark-methodology.md](benchmark-methodology.md) | How measurements are taken, what they do and do not mean, and the anti-comparison policy |

## What research actually influenced what

| Area | Sources used as background | Artifact in this repository | Depth |
|---|---|---|---|
| Sanskrit grammar and native technical vocabulary | [panini1x1x1], [panini1x3x2], [panini3x1x1], [krishna2015derivative], [dave2020sandhi], [jayanti2026indic] | `sanskrit.py`, Unicode lexer, `vyakarana/`, generated editor grammars | 3,983 vendored texts, generic pratyāhāra, 20 registered reference sandhi IDs and 46 overlapping ordered-rule hooks (including annotation/identity hooks); bounded morphology, not a complete derivation engine |
| Sanskrit prosody | `shah2013pingala`, `anandajoti2004chandas`, Piṅgala tradition and later *Vṛttaratnākara* handbooks (not collated here) | `bootstrap/portable/छन्दस्.सूत्र`, `research/chandas.md` | gaṇa notation and a 10-metre attested subset; segmentation is PEACOCK-original; no sūtra numbers asserted |
| Audit round 2 (14-part directive) | — | [`docs/reports/2026-12-28-audit-round-2.md`](../docs/reports/2026-12-28-audit-round-2.md) | part-by-part state, this round's changes, gates, and the defects found while writing the two new modules |
| Mantra-shaped symbolic algebra | None: the names are newly coined, the map is invented and proved here | `bootstrap/portable/मन्त्रः.सूत्र`, `research/mantra.md` | Z/7 bijection T(x)=3x+1 with proved inverse, fixed point 3, cycles of period 1 or 6; no sound, health or supernatural claim |
| Numerical calculus | Differentiation, quadrature, root finding, minimisation, interpolation and RK4 over polynomials and point tables (the language has no first-class functions, which is stated) | `bootstrap/portable/कलनम्.सूत्र`, `research/calculus.md` | truncation terms asserted rather than tolerated — trapezoid `h²f″/12`, central difference `h²f‴/6`, Simpson exact for cubics; bisection only with a proven bracket; odd Simpson interval count raises; no adaptive steps, no PDEs, no certified error bounds |
| Geometry | Planar geometry is exact over ℚ (no tolerance anywhere: collinearity, inside/outside, circumcentres); spherical distance/bearing are floating point with a stated bound, resting on a newly written inverse-trig stack | `bootstrap/portable/क्षेत्रगणितम्.सूत्र`, `research/geometry.md` | distances, areas, orientation, line intersection, convex hull, circumcircle, vertex and area centroids, point-in-convex-polygon; haversine distance and initial bearing with atan/asin/atan2 implemented here; no 3-D, no concave point-in-polygon, no ellipsoidal geodesics |
| Exact algebra | Polynomial and linear algebra over ℚ in exact rationals — no floating point anywhere, so determinants, ranks and Sturm root counts are identities rather than approximations | `bootstrap/portable/बीजगणितम्.सूत्र`, `research/algebra.md` | ℚ[x] arithmetic and gcd, formal derivative/integral, Sturm counting of distinct real roots, rational quadratic roots (irrational ones raise), Gaussian elimination, inverse, rank, Faddeev–LeVerrier characteristic polynomial, real-eigenvalue counts; no numerical root-finding, no eigenvectors, no factorisation |
| Number theory | Classical kuṭṭaka/cakravāla stay in `प्राचीनगणितम्`; this module is modern (Euclid, Miller–Rabin, CRT) and is *not* attributed to any historical text | `bootstrap/portable/अङ्कशास्त्रम्.सूत्र`, `research/number-theory.md` | deterministic 12-base Miller–Rabin (decides all 64-bit n), overflow-safe modmul/modpow, sieve, factorisation, φ, CRT, continued fractions, primitive triples; no Pollard rho, no arbitrary precision |
| Statistics and uncertainty | None: descriptive statistics and first-order propagation are modern; no historical attribution | `bootstrap/portable/सांख्यिकी.सूत्र`, `research/statistics.md` | mean/median/variance (population *and* sample), Tukey quartiles, Pearson r, OLS, first-order error propagation, nCr/nPr, binomial mass, Bayes update; no inference, no tests, no p-values |
| Orbital mechanics | None: two-body Newtonian mechanics is post-Newtonian and is never attributed to a historical author | `bootstrap/portable/खगोलः.सूत्र`, `research/space-mechanics.md` | Kepler solver, element/state conversion, analytic propagation, leapfrog and RK4 with *measured* drift, ecliptic→equatorial→horizon; no perturbations, no ephemerides |
| Logic and inference | Nyāya five-membered inference (pratijñā…nigamana) as transmitted; no sūtra number asserted | `bootstrap/portable/न्यायः.सूत्र`, `research/nyaya.md` | propositional CNF satisfaction/models/entailment by refutation; structural pañcāvayava checks and finite-model pervasion are PEACOCK-original; no predicate logic, no proof theory claim |
| Manuscript collation | None asserted; descriptive vocabulary of textual criticism, no edition collated | `bootstrap/portable/पाण्डुलिपिः.सूत्र`, `research/manuscripts.md` | pairwise witness collation over researcher-supplied transcriptions; per-code-point variants; no OCR, no script ID, no authentication, no normalisation |
| Classical and modern astronomy | `burgess1860suryasiddhanta`, Meeus (1998) *Astronomical Algorithms* | `bootstrap/portable/ज्योतिः.सूत्र`, `research/jyotisha.md` | mean elements only: no equation of centre, nodes, nutation or dṛk-gaṇita; calendrical names are computational definitions |
| Sanskrit mathematics, notation and logic | [aryabhata2020aryabhatiya], [clark1930aryabhatiya], [ctlf2026pratyahara], [shastri1874chandahsutra], [katapayadi2026jnanasangraha], [bhutasamkhya2026jnanasangraha] | `peacock/math/symbols.py`, `peacock/math/catalog.py`, `research/primary-texts.md` | 2,185 executable symbols (528 attested, 43 modern generalizations, 10 conventional, 1,604 PEACOCK-original) and 1,153 conventional commands in the Python reference; primary texts verified at the stated level only |
| Recursive-descent parsing, diagnostics | [aho2006compilers], [cooper2011engineering] | `lexer.py`, `parser.py`, `diagnostics.py` | textbook subset |
| Static typing, scopes | [pierce2002types], [milner1978theory], [wright1994syntactic] | `types.py`, `semantic.py` (monomorphic, no inference) | small subset |
| IR and optimisation | [click1995simple], [muchnick1997advanced], [cytron1991ssa] | linear PIR, folding/DCE, verifier | no SSA, no register allocation |
| Stack VM and bytecode | [lindholm2014jvm], [ertl2003interpreters], [smith2005virtual] | `bytecode.py`, `vm.py` | interpreter only |
| Capability security | [dennis1966programming], [saltzer1975protection], [levy1984capability], [miller2006robust], [hardy1988confused] | static + VM + host checks | best-effort confinement, not a kernel sandbox |
| Automatic differentiation | [baydin2018automatic], [griewank2008evaluating], [rumelhart1986learning] | reverse-mode tape in `tensor.py`; scoped native forward/reverse tape in `सङ्ख्यमात्रिका.सूत्र` | dense reference ops only; native supported ops only, no higher-order mode |
| Optimisers and initialisation | [kingma2015adam], [robbins1951stochastic], [glorot2010understanding], [he2015delving] | SGD/momentum, Adam, Xavier/He | standard algorithms |
| Numerical behaviour | [goldberg1991what], [higham2002accuracy], [ieee754] | checked ints, Float32 storage, binary64 compute | documented deviations |
| Colour | [iec61966], [cie2004colorimetry], [fairchild2013color], [ottosson2020oklab], [w3ccsscolor4] | sRGB/XYZ/Lab/Oklab/Oklch, WCAG, CIEDE2000, weighted mixing and gamut mapping | no ICC/spectral; approximate subtractive model |
| Raster graphics | [porter1984compositing], [crow1977aliasing], [pharr2023pbr] | 4×4 coverage AA, premultiplied source-over, CPU perspective/depth/lights | no GPU, textures or smooth normals |
| Bounded agents | [miller2006robust], [yao2022react] (contrast/background) | `intelligence/agent.py`, native `अभिकर्तृ` API | deterministic symbolic planning; no LLM/ReAct/host tools |
| Procedural imagery | [perlin1985image], [perlin2002improving], [gustavson2005simplex] | artistic fBm aurora | not a physical sky model |
| Motion and physics | [lasseter1987principles], [penner2001easing], [ogata2010modern], [eberly2010game], [catto2009modeling] | easing, springs, timelines, AABB rigid bodies | no joints/rotation |
| Layout and UI | [cssflexbox], [badros2001cassowary] | one-pass flex stacks, retained UI flow/grid, hit testing and HTML | no constraint solver, events or native shaping |
| Benchmarking | [georges2007statistically], [mytkowicz2009producing], [hoefler2015scientific], [beyer2019reliable] | `benchmarks.py`, `reference-machine.json` | medians only, no confidence intervals |
| Testing | [claessen2000quickcheck], [miller1990empirical], [jia2011analysis] | deterministic fuzzers, unit/integration suite | no coverage-guided fuzzing |

## Citation status (honest)

The historical bibliography was compiled from published literature and is not
all machine-verified. For the Sanskrit-native migration, the primary Pāṇinian
sūtra pages, the catalogue record for the *Mahābhāṣya* edition, the digital
*Vākyapadīya* contents, and all eight added arXiv abstracts/metadata were fetched
and checked on **2026-10-22**. Those new entries carry explicit verification
notes. On **2026-12-23** the Sanskrit mathematical and grammatical primary-text
sources listed in [primary-texts.md](primary-texts.md) were fetched and checked
at the limits stated there; 23 new entries were added, bringing the bibliography
to 237 keys. This does not retroactively verify every older identifier. Before
citing the file externally, verify each entry against its publisher/DOI resolver.
If an error is found, correct it in a pull request — do not add an entry you
cannot verify.

This is why the review below says "the literature establishes X" only for
well-established results and labels contested or implementation-specific claims
as such.

## What this programme is not

* It is **not** a claim that PEACOCK has produced research results. Apart from
  measurements of this implementation, there are none.
* It is **not** a claim of AGI capability. The "AGI research tooling" deliverable
  is a planned phase (see [../ROADMAP.md](../ROADMAP.md)); v0.3 provides
  deterministic training/evaluation primitives, bounded symbolic agents, seeds,
  reports and provenance, not an AGI system or a novel learning algorithm.
* It is **not** a literature-complete survey. It covers the mechanisms this
  project uses or plans to use; entire fields (compilers for ML, distributed
  training, formal verification, HCI evaluation) are only touched.
* It is **not** a licence to reuse code. Ideas are cited; implementations here
  are original and written for this repository.

## Adding research

1. Add a verified entry to `references.bib` (or mark it `note = {unverified}` and
   do not cite it in a claim).
2. State in the review what the source establishes and what this project does
   differently.
3. If it motivates an experiment, add a numbered question in `open-questions.md`
   with a falsifiable metric and a decision rule.
4. If it changes a design, add an ADR. Do not rewrite an accepted ADR silently;
   supersede it.
5. Never cite a source you have not read enough to characterise accurately.
