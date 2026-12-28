# क्षेत्रगणितम्: exact planar geometry, bounded spherical geometry

`bootstrap/portable/क्षेत्रगणितम्.सूत्र` (module `क्षेत्रगणितम्`) is split into
two layers on purpose, and the split is the honest part:

* **Planar** — points, lines, distances, areas, orientation, hulls,
  circumcircles, centroids: all computed in exact rationals (`भिन्नाङ्क`). There
  is no tolerance anywhere, so "collinear", "inside", "on the boundary" are
  decisions, not guesses.
* **Spherical** — great-circle distance and initial bearing: floating point, with
  the error stated and the reference values in the test fixed to 1e-9 (and the
  one hand-computed distance to 1e-6).

## Planar surface

| Function | Gives |
|---|---|
| `क्षेत्र_बिन्दु`, `क्षेत्र_बिन्दुपरीक्षा`, `क्षेत्र_बिन्दुपाठ्यम्` | construction, arity check, canonical text |
| `क्षेत्र_दूरीवर्ग`, `क्षेत्र_मध्यबिन्दुः` | squared distance, midpoint |
| `क्षेत्र_वज्रम्`, `क्षेत्र_चिह्नम्`, `क्षेत्र_समरेखम्` | 2-D cross product, its sign, collinearity |
| `क्षेत्र_त्रिभुजफलम्`, `क्षेत्र_छायाफलम्`, `क्षेत्र_बहुभुजफलम्` | triangle area, signed shoelace, absolute polygon area |
| `क्षेत्र_रेखा`, `क्षेत्र_रेखाछेदः`, `क्षेत्र_रेखादूरीवर्ग` | line through two points, exact intersection, squared point–line distance |
| `क्षेत्र_उत्तलम्`, `क्षेत्र_उत्तलस्थः` | convexity test; point-in-**convex**-polygon |
| `क्षेत्र_क्रमबद्धम्`, `क्षेत्र_उत्तलावरणम्` | exact ordering; convex hull (monotone chain) |
| `क्षेत्र_परिवृत्तम्` | circumcircle `[cx, cy, r²]` |
| `क्षेत्र_शीर्षकेन्द्रम्`, `क्षेत्र_क्षेत्रकेन्द्रम्` | vertex centroid, area centroid |

Two conventions are stated rather than assumed:

1. **A boundary point counts as inside.** `क्षेत्र_उत्तलस्थः` returns true for a
   point on an edge. This is a convention, not a mathematical fact, and the
   test pins it in both directions (edge → true, just outside → false).
2. **The hull drops collinear points.** Only the endpoints of a collinear run
   survive, so 3 collinear input points yield a 2-point hull — again pinned by a
   test.

## Exactness in practice

* The circumcentre of any rational triangle is itself rational, so
  `क्षेत्र_परिवृत्तम्` returns an exact centre and an exact `r²`:
  `(0,0),(4,0),(0,3)` → centre `(2, 3/2)`, `r² = 25/4`; `(0,0),(6,0),(3,4)` →
  centre `(3, 7/8)`, `r² = 625/64` (solved by hand from `9 + k² = (4−k)²`).
* Area centroid and vertex centroid genuinely differ, and the test shows it on a
  quadrilateral `(0,0),(4,0),(4,1),(0,2)`: area centroid `(16/9, 7/9)`, vertex
  centroid `(2, 3/4)`. In a triangle they coincide, which is why a
  quadrilateral — not a triangle — is the discriminating test.
* A fractional intersection is asserted exactly: lines `(0,0)–(3,1)` and
  `(0,1)–(2,0)` meet at `(6/5, 2/5)`.

## Spherical layer and its inverse trig

There is no `asin`/`atan` builtin, so the module implements them:

* `क्षेत्र_स्पर्शचाप` (atan) uses **argument halving** — `t → t/(1+√(1+t²))`, each
  step doubling the angle — until `|t| ≤ 0.05`, then a 30-term Taylor series.
  At that range the truncation error is ~1e-24, so double precision dominates.
* `क्षेत्र_उलटज्या` = `atan(x/√(1−x²))`, `क्षेत्र_उलटकोटिज्या` = `π/2 − asin`,
  `क्षेत्र_द्विचाप` is `atan2` with the four quadrant branches made explicit.

Verified against angles that are known exactly: `atan(1) = 45°`,
`asin(1/2) = 30°`, `acos(0) = 90°`, `atan2(0,−1) = 180°`, and `4·atan(1) = π`
within 1e-12.

Then `क्षेत्र_गोलीयदूरी` (haversine) and `क्षेत्र_दिगंश` (initial bearing):
equator points 90° apart → 90°; pole distance → 90°; antipodes → 180°; due east
→ 90°, due west → 270°; and `(0,0)–(30°,60°) → 64.341094°`, a reference value
computed independently (not read off this implementation).

## What is deliberately absent

* **No 3-D geometry, no solids, no projections.** The celestial work lives in
  `खगोलः` and `ज्योतिः`.
* **No point-in-polygon for concave polygons.** Ray casting is not implemented;
  the function raises instead of returning a wrong answer for a non-convex
  input.
* **No ellipsoidal geodesics.** The Earth is treated as a sphere, and the
  discrepancy (up to ~0.3 % for long distances at high latitudes) is stated in
  the module's disclosure lines rather than corrected silently.
* **No polygon boolean operations, no Voronoi/Delaunay, no general arrangement.**
* Duplicate input points are collapsed by exact equality; near-duplicates are
  not merged, because merging would be a rounding decision in an exact module.
