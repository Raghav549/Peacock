# बीजगणितम्: exact algebra over ℚ, and what "exact" buys

`bootstrap/portable/बीजगणितम्.सूत्र` (module `बीजगणितम्`) does polynomial and
linear algebra in **exact rationals** (`भिन्नाङ्क`, itself built on
`महासङ्ख्या`). No operation rounds, so no result depends on a tolerance.

## Why exactness is the whole design

Two of the operations here are meaningless without it:

* **Determinants and row reduction** decide whether a system is consistent,
  under-determined or unique. With floating point, a singular matrix can look
  invertible after rounding; here `det([[1,2],[3,4]]) = −2` and
  `det([[1,2,3],[4,5,6],[7,8,9]]) = 0` are *identities*, not approximations.
* **Sturm counting** counts sign changes of an exact polynomial chain at exact
  rational points. A single rounding error can change a count. Here the count is
  a theorem applied literally: the number of distinct real roots in (a, b].

The test suite therefore asserts exact fractions — `1/5`, `3/5`, `3/2`, `1/2` —
and never a tolerance.

## Surface

| Function | Gives |
|---|---|
| `बीज_बहुपदी`, `बीज_शोधितम्`, `बीज_श्रेणी`, `बीज_अंशः` | construction from integers, trimming, degree, safe coefficient access |
| `बीज_योगः`, `बीज_अन्तरम्`, `बीज_गुणनम्`, `बीज_अदिशगुणनम्`, `बीज_विपरीतम्` | ℚ[x] arithmetic |
| `बीज_मूल्यम्` | exact Horner evaluation |
| `बीज_भागफलम्` | long division, `[quotient, remainder]`; the identity `a = q·b + r` and `deg r < deg b` are both asserted |
| `बीज_मसावः` | Euclidean gcd, returned monic; divisibility of both inputs is asserted |
| `बीज_अवकलः`, `बीज_समाकलः` | formal derivative and antiderivative (exact, so `d(∫p) = p` holds literally) |
| `बीज_पाठ्यम्` | canonical text form (`2x^3 − 3x^2 + 1`) |
| `बीज_वर्गमुक्तम्`, `बीज_स्तुर्र्म्श्रेणी`, `बीज_चिह्नपरिवर्तनाः`, `बीज_वास्तवमूलसङ्ख्या` | square-free part and Sturm's theorem |
| `बीज_पूर्णवर्गः`, `बीज_वर्गमूलम्`, `बीज_विवेचकः`, `बीज_परिमेयमूलानि` | perfect-square test on rationals, quadratic roots when rational |
| `बीज_आव्यूहः`, `बीज_सदिशः`, `बीज_निर्धारकः`, `बीज_कोटिः`, `बीज_व्युत्क्रमः`, `बीज_रैखिकहलः`, `बीज_आव्यूहगुणनम्` | exact dense linear algebra |
| `बीज_अभिलक्षणिकबहुपदी`, `बीज_वास्तवअभिलक्षणिकसङ्ख्या` | characteristic polynomial (Faddeev–LeVerrier) and the exact count of *real* eigenvalues |

## Sturm counting, concretely

For `x² − 2` the module reports 2 distinct real roots in (−2, 2], 1 in (0, 2],
1 in (−2, 0] and 0 in (2, 3] — all exact, with no root ever computed. For
`(x−1)²` it reports **1**, because Sturm counts *distinct* roots: the chain is
built from the square-free part `p / gcd(p, p′)`. For `x² + 1` it reports 0.

The same machinery counts real eigenvalues: `[[2,1],[1,2]]` → 2,
`[[0,−1],[1,0]]` (a rotation) → 0, `diag(1,2,3)` → 3. The Cauchy bound
`1 + max|aᵢ|` supplies a window guaranteed to contain every root, so the count
is over all of ℝ, not a chosen interval.

## What this module deliberately does not do

* **No numerical root-finding.** There is no Newton iteration, no QR, no
  companion-matrix eigenvalue solver. Irrational roots cause an exception rather
  than a plausible-looking decimal: `बीज_परिमेयमूलानि(x² − 2)` raises
  `अपरिमेयमूलानि`. Guessing a root is exactly the failure mode this module
  refuses.
* **No eigenvector** and no Jordan form — only the characteristic polynomial and
  the count of real roots.
* **Dense matrices only**, and `बीज_अभिलक्षणिकबहुपदी` is O(n⁴) as implemented;
  it is meant for small exact examples, not large numerics.
* **No factorisation** of a general polynomial over ℤ or ℚ (no Berlekamp, no
  van Hoeij); only gcd, square-free part and rational roots of quadratics.
* **No stability analysis**, because there is nothing to stabilise: exact
  arithmetic has no condition number.

## Relation to the classical modules

`प्राचीनगणितम्` holds the historically attested material — the kuṭṭaka, the
cakravāla, the varga/cube-root procedures. This module is the modern exact
layer and **claims no historical text for any of it**. The two are kept
separate so a reader can never mistake a modern algorithm for a Sanskrit one,
nor lose the classical method behind a modern re-implementation.

## A defect found while writing it

`भिन्नाङ्क_विपरीतम्` is the **reciprocal**, not the negation; negation of a
rational is `बीज_उलटम्` here. Using the wrong one silently turned `−3` into
`−1/3` inside the text formatter. The module now defines `बीज_उलटम्` explicitly
with a comment recording the distinction, and the formatter assertion
`2x^3 − 3x^2 + 1` pins it.
