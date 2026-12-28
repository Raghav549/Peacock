# सांख्यिकी: descriptive statistics, uncertainty, probability

`bootstrap/portable/सांख्यिकी.सूत्र` (module `सांख्यिकी`) computes summary
statistics, first-order error propagation and elementary probability. It is
**descriptive mathematics**: it does not test hypotheses, does not report
p-values, and does not claim confidence. The module says this in its own
disclosure report and the test asserts the line.

## Conventions, fixed in code and pinned by tests

| Quantity | Convention | Test |
|---|---|---|
| median | even count → mean of the two middle values | `[1,2,3,4] → 2.5` |
| variance | **two** functions: population (÷n) and sample (÷n−1, Bessel) | `[1…5] → 2.0` and `2.5` |
| standard deviation | square root of the **sample** variance | `→ 1.5811388300841898` |
| quartiles | Tukey median-of-halves, no linear interpolation; for odd *n* the middle value is excluded from both halves | `[1…5] → [1.5, 3, 4.5]`, `[1,2,3,4] → [1.5, 2.5, 3.5]` |
| correlation | Pearson *r*; zero variance raises instead of returning NaN | `±1` on monotone data |
| regression | ordinary least squares, returns `[slope, intercept, R²]` | `y=2x+1 → [2, 1, 1]` |
| error propagation | independent quantities, first-order (linearised) | `√(σ₁²+σ₂²)` for sums |
| weighted mean | weights `1/σ²` | equal weights → arithmetic mean |
| sorting | stable insertion sort | order of `[3,1,2]` |

Every one of those is a *choice*: other textbooks interpolate quartiles
differently and some use ÷n for every variance. Because the difference is
visible in the fourth digit, the conventions are documented here, restated in
the module header, and each one is asserted with a number.

## Functions

| Function | Gives |
|---|---|
| `सांख्यिकी_मध्यमा`, `_मध्यमकम्`, `_परिसरः` | mean, median, `[min, max, range]` |
| `सांख्यिकी_जनविसरणम्`, `_नमूनाविसरणम्`, `_मानकविचलनम्` | population/sample variance, sample SD |
| `सांख्यिकी_चतुर्थकम्` | `[q1, q2, q3]` |
| `सांख्यिकी_सहसम्बन्धः`, `_रेखीयसमाश्रयः` | Pearson *r*; OLS slope/intercept/R² |
| `सांख्यिकी_त्रुटियोगः`, `_त्रुटिगुणः`, `_त्रुटिभागः`, `_त्रुटिघातः` | first-order propagation for `a+b`, `a·b`, `a/b`, `xᵖ` |
| `सांख्यिकी_भारमध्यमा` | inverse-variance weighted mean |
| `सांख्यिकी_क्रमचयः`, `_संचयः` | nPr, nCr (integer arithmetic, overflow unchecked — see limits) |
| `सांख्यिकी_द्विपदप्रायिकता` | binomial mass `C(n,k)pᵏ(1−p)ⁿ⁻ᵏ` |
| `सांख्यिकी_बायेसः` | posterior from priors and likelihoods; priors must sum to 1 |

Verified identities in `tests/native/सांख्यिकी.सूत्र` (50+ assertions):
`C(n,r)=C(n,n−r)`, `C(n,0)=C(n,n)=1`, `C(52,5)=2598960`, `P(6,6)=720`,
`B(4,2,½)=3/8`, `Σ B(4,k,½)=1`, posteriors sum to 1, an uninformative
likelihood leaves the prior unchanged, and twelve error paths (empty list,
single-sample variance, length mismatch, zero-variance correlation, `r>n`,
`p>1`, priors not summing to 1, impossible evidence, zero divisor, …) all raise.

## What this is not

* **No inference.** No t-test, χ², ANOVA, confidence interval, p-value or
  Bayesian posterior over a continuous parameter. Reporting a "significant"
  result from this module would be unsupported by its own contents.
* **No assumptions checking.** Normality, independence and homoscedasticity are
  the caller's responsibility; nothing here tests them.
* **Independence is assumed** in every propagation formula. Correlated inputs
  need a covariance term the module does not accept; treating them as
  independent understates the error, and the disclosure line says so.
* **First-order only.** For large relative uncertainties the linearisation is
  optimistic; a Monte-Carlo propagation is not implemented here.
* **Integer overflow is not checked** in `nCr`/`nPr`; the disclosure line points
  at the arbitrary-precision module (`महासङ्ख्या`) for large values.
* **Probability is combinatorial.** The functions evaluate a stated model; they
  say nothing about the world.

## Provenance

These are standard descriptive statistics and first-order propagation, all
post-17th-century mathematics. No historical Indian text is cited as their
source — the repository's genuine historical mathematics lives in
`bootstrap/portable/प्राचीनगणितम्.सूत्र` and `research/` notes, and is never
blended into this module's claims.
