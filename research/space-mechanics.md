# खगोलः: two-body orbital mechanics

`bootstrap/portable/खगोलः.सूत्र` (module `खगोलः`) computes orbits and celestial
frame conversions. Its scope is deliberately narrow and stated in the module's
own header: **two point masses under Newtonian gravity, nothing else.**

## Units are the caller's

No unit is baked in. Every function takes the gravitational parameter `म्यू` in
whatever units the caller uses; distance, time, `म्यू` and the resulting angles
must be mutually consistent. If distances are given in AU and times in days then
`μ = G(M+m)` in AU³/day² is required (for the Sun, ≈ 2.959122082855911×10⁻⁴).
Mixing units produces a wrong answer that looks plausible — the header says so
in the program, not only here.

## What is implemented

| Function | Meaning | Checked against |
|---|---|---|
| `खगोल_आवर्तकालः(a, μ)` | `T = 2π√(a³/μ)` | Kepler's third law: `T(a=1,μ=1)=2π`, `T(a=2)=2√2·2π`, halving under `μ→4μ` |
| `खगोल_कीटवः(M, e)` | solve `M = E − e·sin E` by Newton iteration (≤100 steps, throws if not converged) | residual `< 1e-12` at `e=0.5` and `e=0.9`; `M=0 ⇒ E=0` |
| `खगोल_सत्यकोणः` / `उत्केन्द्रकोणः` | eccentric ↔ true anomaly | round trip within `1e-12` |
| `खगोल_कक्षातत्वानि(r, v, μ)` | state → `[a, e, i, Ω, ω, ν]` | circular orbit gives `[1,0,0,…]`; state round trip within `1e-9` |
| `खगोल_स्थितिवेगौ(elements, μ)` | elements → state `[x,y,z,vx,vy,vz]` | same round trip |
| `खगोल_प्रसारः(r, v, μ, t)` | propagate analytically (elements + Kepler) | one full period returns to the start within `1e-8`; half a period from perihelion reaches `r = a(1+e)` |
| `खगोल_लेपफ्रॉग्` | velocity-Verlet / leapfrog integrator | energy drift `≈1.1×10⁻¹⁵` over 1000 steps at `h=T/1000` |
| `खगोल_रुङ्गकुट्टा` | classical RK4 | energy drift `<1×10⁻⁸` over 200 steps |
| `खगोल_विशेषशक्तिः` | `ε = v²/2 − μ/r` | `ε = −0.5` for the unit circular orbit, matching `−μ/2a` |
| `खगोल_कोणीयसङ्केतः` | `h = r × v` | `|h| = 1` preserved by leapfrog within `1e-5` |
| `खगोल_विषुवतः(λ,β,ε)` | ecliptic → equatorial | `λ=90° ⇒ δ=ε`; ecliptic pole `⇒ δ = 90°−ε` |
| `खगोल_क्षितिजतः(α,δ,φ,H)` | equatorial → horizon | zenith case `alt=90°`; meridian transit `az=180°`; rising `az=90°` |

The integrators are *not* trusted by construction: the tests measure their drift
against the conserved quantities and bound it. The test prints the measured
specific energy so a reviewer sees the number rather than a claim.

## Conventions that are chosen, not derived

* **Azimuth** is measured from north through east, `atan2(−cosδ sinH, sinδ cosφ − cosδ sinφ cosH)`,
  wrapped to `[0, 2π)`. Negative hour angle means the object is east of the
  meridian (rising).
* **Degenerate elements.** For a circular orbit (`e < 1e-12`) or an equatorial
  one (node vector below the same threshold) the undefined angles are set to
  zero rather than invented; the header states this. A reviewer must not read
  `ω=0` as a measurement.
* **Obliquity** is a plain argument: the module neither knows the date nor
  interpolates a nutation model. `23.4392911°` is the value used in the tests.
* **Prograde only, elliptic only** for `खगोल_प्रसारः` and `खगोल_कीटवः`
  (`0 ≤ e < 1`); a parabolic orbit (`a` infinite) raises an error rather than
  returning `inf`, and hyperbolic elements are reported by `खगोल_कक्षातत्वानि`
  with `a < 0` but cannot be propagated here — the leapfrog/RK4 integrators can.

## What is deliberately absent

* No perturbations: no J2 oblateness, no drag, no third body, no solar radiation
  pressure, no relativity, no precession, no nutation, no aberration.
* No ephemerides: no JPL/NAIF tables, no planetary elements, no ΔT model. This
  is a **model** engine; `research/jyotisha.md` covers the mean-element
  astronomy that exists elsewhere in the repository, and neither claims
  dṛk-gaṇita accuracy.
* No orbit determination, no least-squares fitting, no covariance propagation.
* No visualisation; scene drawing is a separate subsystem.

## Provenance

The algorithms are textbook classical mechanics (Kepler's equation, Gauss's
element extraction, velocity-Verlet, RK4, standard spherical astronomy). **No
historical text is claimed as their source**, because these derivations are
post-Newtonian: attributing them to Āryabhaṭa or the Sūrya-Siddhānta would be
false. The historical Indian models that the repository *does* implement
(`research/jyotisha.md`, `bootstrap/portable/प्राचीनगणितम्.सूत्र`) are kept
separate and are never silently replaced by these modern methods.
