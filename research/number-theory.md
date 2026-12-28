# अङ्कशास्त्रम्: number theory with bounded, stated guarantees

`bootstrap/portable/अङ्कशास्त्रम्.सूत्र` (module `अङ्कशास्त्रम्`) does integer
number theory: gcd and extended gcd, overflow-safe modular arithmetic,
deterministic primality, sieve, factorisation, Euler's totient, CRT and
continued fractions. Every guarantee is bounded and the bound is printed by the
module's own disclosure report.

## The guarantees, exactly

| Guarantee | Scope | Why it holds |
|---|---|---|
| Modular multiplication never overflows | any modulus ≤ 2⁶² | `अङ्क_गुणशेषः` is Russian-peasant doubling with `mod` after each addition, so no intermediate product ever exists |
| Modular exponentiation is exact | exponent ≥ 0, modulus ≥ 1 | built on the multiplication above, square-and-multiply |
| Primality is **deterministic** | all 64-bit integers | Miller–Rabin with bases {2,3,5,7,11,13,17,19,23,29,31,37}; Sorenson–Webster proved 12 bases decide every n < 3.3×10²⁴, which contains the whole 64-bit range |
| Factorisation is correct **and slow** | any n, but O(√n) | trial division; no Pollard rho, no quadratic sieve — the report says so |

The test asserts the overflow claim directly: `3037000499² mod (2⁶³−1)` is
computed both ways, and the expected residue places the true product far above
2⁶³, so an overflow would produce a visibly different number rather than a
plausible one.

## Primality: both sides of the boundary

Tested primes: 2, 3, 97, 1000003, 2³¹−1, 2⁶¹−1 (2305843009213693951).
Tested composites include the ones that defeat naive Fermat tests:

* 561, 1105, 1729 — Carmichael numbers (Fermat liars for every coprime base);
* 25326001 — strong pseudoprime to bases 2, 3, 5;
* 3215031751 — strong pseudoprime to bases 2, 3, 5, 7.

A 12-base Miller–Rabin rejects all of them. The test also cross-checks the sieve
against the primality predicate for every integer 2…40, so the two independent
implementations must agree.

## What is here

| Function | Gives |
|---|---|
| `अङ्क_मसावः`, `अङ्क_विस्तृतमसावः` | gcd; `[g, x, y]` with `ax + by = g` (identity asserted) |
| `अङ्क_धनशेषः`, `अङ्क_गुणशेषः`, `अङ्क_घातशेषः` | non-negative residue, safe product, modpow |
| `अङ्क_विलोमः` | modular inverse; raises when the modulus is not coprime |
| `अङ्क_अभाज्यता` | deterministic primality |
| `अङ्क_चालनी`, `अङ्क_अभाज्यसङ्ख्या` | sieve and π(n) (π(100)=25, π(1000)=168 asserted) |
| `अङ्क_गुणनखण्डाः` | prime factors with multiplicity (product-reconstruction asserted) |
| `अङ्क_संस्कारकः` | φ(n) via distinct prime factors (φ(36)=12, φ(30)=8) |
| `अङ्क_चीनीशेषः` | CRT over pairwise coprime moduli; refuses non-coprime input |
| `अङ्क_सततभिन्नम्`, `अङ्क_सन्निकर्षः` | continued fraction `[4;2,6,7]` for 415/93, and the convergent that returns 415/93 |
| `अङ्क_पाइथागोरसी` | primitive triples `a²+b²=c²` with `c ≤ सीमा` |

## Relation to the classical modules

The repository already contains genuinely historical algorithms in
`bootstrap/portable/प्राचीनगणितम्.सूत्र`: the **कुट्टक** (a linear Diophantine
solver, i.e. the pulveriser), **चक्रवाल** (the cyclic method for Pell-type
equations), **भावना** (composition), and the varga/cube-root procedures of
Āryabhaṭa and Bhāskara. Those are documented with their own provenance notes.
This module is the *modern* layer — Euclid's algorithm, Miller–Rabin, CRT as
usually taught — and **no historical text is claimed for any of it**. The two
layers are kept separate on purpose: the classical methods are not replaced by
this module, and this module is not dressed up as classical.

## Deliberately absent

* Arbitrary precision (that is `महासङ्ख्या`); 64-bit only here.
* Fast factorisation: no Pollard rho, no quadratic sieve, no ECM.
* Discrete logarithms, elliptic curves, lattices, or any cryptographic claim.
* Diophantine solving beyond the classical kuṭṭaka in `प्राचीनगणितम्`.
* Probabilistic primality: the module is deterministic, which is why the bound
  is stated rather than hidden.
