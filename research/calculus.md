# कलनम्: numerical calculus where the error is named, not hidden

`bootstrap/portable/कलनम्.सूत्र` (module `कलनम्`) is the numerical layer of the
mathematics engine: differentiation, quadrature, root finding, minimisation,
interpolation and one ODE solver, all over `दशमलव` (binary64).

## The design constraint, stated first

The language has **no first-class functions** — a function cannot be passed as a
parameter. So a "function" here is one of two data shapes:

1. **coefficient list** (ascending): `[c₀, c₁, …]` for a polynomial. This makes
   differentiation *exact* rather than approximate: `कलन_अवकलगुणकाः` returns the
   derivative's coefficients, and `कलन_अवकलः` evaluates them.
2. **point list** `[[x₀,y₀], …]`: used where only measurements exist, i.e.
   interpolation.

This is a workaround for the type system, and the module's own disclosure report
says so. It is not a design triumph and is not presented as one.

## Where a theorem replaces a tolerance

Numerical code is usually tested with "close enough". Here the *known leading
term of the truncation error* is asserted instead, so a formula slip cannot hide:

| Claim | What the test asserts |
|---|---|
| Trapezoid error for `f = x²` on [0,1], n=10 | `T − 1/3 = h²(b−a)f″/12 = 1/600` within 1e-12 |
| Central-difference error for `f = x³` at 2, h=0.01 | `D − 12 = h²f‴/6 = 1e-4` within 1e-8 |
| Halving the step reduces that error by 4 | h=0.001 → `|D−12| < 1e-6` |
| Simpson is exact for cubics | `∫₀¹x² = 1/3` and `∫₀¹x³ = 1/4` within 1e-15 |
| Forward + backward difference | `अग्र − पश्च = h·f″` for `f = x²` |
| Simpson error estimate | `|S(10) − S(20)| ≈ 1.25e-5` for `x⁴` |

The last one is honestly labelled an **estimate**, not a bound: the module has no
interval arithmetic, so it cannot certify an error everywhere, only measure its
own convergence.

## Surface

| Function | Gives |
|---|---|
| `कलन_मूल्यम्`, `_अवकलगुणकाः`, `_समाकलगुणकाः` | Horner evaluation, derivative coefficients, antiderivative coefficients |
| `कलन_अवकलः`, `कलन_समाकलः` | exact analytic derivative value; analytic definite integral (`∫₀³x² = 9`) |
| `_अग्रअन्तर`, `_पश्चअन्तर`, `_केन्द्रीयअन्तर`, `_द्वितीयकेन्द्रीय` | finite differences; non-positive step raises |
| `_त्रापेज`, `_सिम्पसन`, `_सिम्पसनदोषः` | composite quadrature; **odd interval count raises** instead of being silently adjusted |
| `_द्विभाजन` | bisection, **only** with a proven sign change (otherwise it raises) |
| `_न्यूटन` | Newton with a zero-derivative guard and a convergence guard |
| `_स्वर्णखण्डः` | golden-section minimum (bracket, tolerance) |
| `_लैग्राञ्ज्` | Lagrange interpolation; duplicate abscissae raise |
| `_ऑय्लर`, `_ऋक्४` | Euler and RK4 for `y′ = p(y)` |

## Root finding without lying

`कलन_द्विभाजन(गुणकाः, १, २, 1e-9)` on `x² − 2` returns
`1.4142135619…` — the midpoint of the final bracket, not a claimed exact root, and
its distance from √2 is under the requested 1e-9. If the user hands an interval
with no sign change, it **raises** `कलनम्: अन्तराले चिह्नपरिवर्तनं नास्ति` rather
than returning an endpoint. Newton is tested on the classical `x³ − 2x − 5`
(2.0945514815423265 to 1e-14) and forced to fail three ways: zero derivative at
the start point, `अधिकतमम् = 0`, and `अधिकतमम् = 1` without reaching tolerance.

## ODE: RK4 versus Euler, measured

`y′ = y`, `y(0)=1`, to `t=1`, 100 steps: RK4 gives `2.718281828234404`
(error 2.2e-10, asserted to 1e-9), Euler gives `2.704813829421526`
(error 1.3e-2, also asserted). The test pins both numbers, so the claim "RK4 is
better here" is a measurement in the suite, not a slogan in a comment.

## What is absent

* No partial derivatives, no vector calculus, no PDEs.
* No adaptive step control (fixed steps only), no stiff solvers, no symplectic
  integrators here — the leapfrog that conserves energy lives in `खगोलः`, where
  its drift is measured against energy and angular momentum.
* No root isolation or guaranteed global root counts: `बीजगणितम्` does exact
  Sturm counting, and this module does local numerical refinement only.
* No certified error bounds (no interval arithmetic), no extrapolation to high
  order beyond the Simpson estimate.
* No interpolation error term for arbitrary data (Runge phenomena are not
  analysed; interpolating many equidistant points is known to be unstable and
  this module does not warn per-call).
