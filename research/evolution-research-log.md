# Research log — architectural evolution pass

## Bootstrap compatibility at 0b8d8d6

Expanding portable modules exposed missing bootstrap operations even in examples that never call the new functions. The compiler checks complete imported modules. Package verification now checks all 24 top-level names and runs the historical mathematics demo.

## Earlier implementation evidence

The [native bootstrap](../bootstrap/README.md) reached a C fixed point for its own source. The result covers a subset. The literature entries below retain their original dates and claims.

Date: 2026-12-15 · Branch `arena/c1075bae-peacock`
Purpose: satisfy the "research before implementation" rule for the 17-point
evolution task. Each entry records what was consulted, what it changed in the
implementation plan, and how trustworthy the source is. Citation keys resolve
in [`references.bib`](references.bib).

## Sources consulted (2026-12-15)

| # | Source | Type | Link | Used for |
|---|---|---|---|---|
| 1 | Unicode UTS #39, *Unicode Security Mechanisms* (Unicode Consortium, 2025) [unicode2025uts39] | Industry standard | https://www.unicode.org/reports/tr39/ | Strict-source mode: mixed-script detection (C3), confusable detection (C2), identifier restriction levels. Plan A adopts the **highly-restrictive** profile (single script per identifier) with Devanagari as the canonical script and explicitly whitelisted Latin contexts (strings, comments, FFI/URL data). |
| 2 | *Bootstrapping (compilers)* (Wikipedia, 2025) [wiki2025bootstrapping] | Tertiary | https://en.wikipedia.org/wiki/Bootstrapping_(compilers) | Confirms the stage-0…stage-3 model and the standard proof of self-hosting: stage 2 produced by stage 1, stage 3 byte-identical to stage 2. PEACOCK's Phase 9 acceptance criterion mirrors this; the native subset and the full reference pipeline are evaluated separately. |
| 3 | RFC 8439 — ChaCha20 and Poly1305 for IETF Protocols (IETF, 2018) [rfc8439chacha] | Standards track (peer review: IETF) | https://www.rfc-editor.org/rfc/rfc8439 | Plan E: AEAD primitive. §2.1.1/§2.2.1/§2.8.2 test vectors become the acceptance gate for `peacock/security/chacha20poly1305.py`. |
| 4 | RFC 8032 — Edwards-Curve Digital Signature Algorithm (EdDSA) (IETF, 2017) [rfc8032ed25519] | Informational (IETF) | https://www.rfc-editor.org/rfc/rfc8032 | Plan E: signature primitive for signed `.बीज` artifacts. §7.1 vectors (TEST 1/2/3, ABC) are the acceptance gate. |
| 5 | RFC 5869 — HKDF (IETF, 2010) [rfc5869hkdf] | Informational (IETF) | https://www.rfc-editor.org/rfc/rfc5869 | Plan E: key derivation for passphrase→AEAD keys. Test vector sets 1–7 (SHA-256) are the acceptance gate. |
| 6 | CIE 159:2004 CIECAM02 [cie2004cam02] + CIECAM02 reference description (Wikipedia, accessed 2026-12-15) | Standard + tertiary cross-check | https://en.wikipedia.org/wiki/CIECAM02 | Plan D: M_CAT02 matrix for chromatic adaptation. Matrix values cross-checked against two independent renderings of the published matrix before use. |
| 7 | Narkowicz, *ACES Filmic Tone Mapping Curve* (2016) — already cited [narkowicz2016aces]; Reinhard et al. 2002 [reinhard2002photographic] | Practitioner fit (CC0/MIT) + peer-reviewed paper | knarkowicz.wordpress.com | Plan D: tone-mapping operators for HDR linear values. The Narkowicz fit is explicitly labelled a *fit*, not the full ACES ODT. |
| 8 | Rajpopat, Cambridge PhD dissertation (2022) [rajpopat2022panini] | Peer-reviewed thesis | doi:10.17863/CAM.80099 | Vyakarana engine: right-hand-side priority reading of metarule 1.4.2. **Contested**: Kiparsky (2026) argues the proposal fails on a large class of cases. Both positions are recorded; PEACOCK's rule-conflict resolution stays labelled an *interpretation*, not a settled result. |
| 9 | Kawabata, *Integration and Resource Estimation of Cryoelectronics for Superconducting FTQC*, IEICE Trans. Electronics E109-C (2026) [kawabata2026cryoelectronics] | Peer-reviewed journal | arXiv:2601.03922 | Superconducting/quantum-resistant hardware *research track only*: credible published power/latency figures for SFQ/AQFP/cryo-CMOS. PEACOCK claims **no hardware**; this entry exists so the track cites real literature instead of speculation. |
| 10 | Griewank & Walther, *Evaluating Derivatives*, 2nd ed. (2008) — already cited [griewank2008evaluating] | Peer-reviewed monograph (SIAM) | — | Confirms reverse-mode AD as the basis of the tensor engine; conv2d gradients (Plan C) must pass finite-difference checks in the same style as existing AD tests. |

## Peer-reviewed / standard vs speculative

**Standards & peer-reviewed (drive implementation directly):** UTS #39, RFC 8439,
RFC 8032, RFC 5869, CIE 159:2004, Reinhard 2002, Griewank & Walther 2008,
Rajpopat 2022 (with recorded controversy), Kawabata/IEICE 2026.

**Practitioner (usable, labelled as fits/approximations):** Narkowicz ACES fit
(max fit error 0.0138 per the author; not the reference ODT).

**Tertiary (orientation only, never a sole basis for a claim):** Wikipedia
bootstrapping article, Wikipedia CIECAM02 description (used only to
cross-check the CIE matrix values).

**Explicitly speculative and excluded from implementation claims:** any
superconducting/quantum *hardware* claim for PEACOCK, AGI claims, "complete
Aṣṭādhyāyī" claims, and production-grade cryptography claims before
independent review.

## How the research changed the plan

1. UTS #39 → Plan A restriction level chosen (**highly restrictive**) with a
   documented deviation list (Latin allowed only in string/comment/FFI
   contexts), exactly as UTS #39 requires for declared deviations.
2. Bootstrap stage model → Plan B's acceptance criterion restated as
   stage-1/stage-2 agreement; no "self-hosting" wording until it holds.
3. RFC vectors → Plan E gates are byte-exact vector comparisons, not
   self-consistency tests.
4. CIE matrix + ACES fit → Plan D implements published constants and validates
   them against published reference behaviours (white-point invariance,
   monotonicity, round-trip), never against itself alone.
5. Rajpopat/Kiparsky controversy → vyakarana conflict-resolution docs must
   present both readings; no "solved Pāṇini" claim.
6. Kawabata 2026 → superconducting track stays a *citations-only* research
   note with zero hardware claims.
