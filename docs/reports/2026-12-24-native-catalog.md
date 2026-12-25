# Development report — native अङ्क/तर्क command families (2026-12-24)

> Historical development report. The current package release is **0.16.0** (`v0.16.0`); the measurements and source identifiers below retain their original context.

Scope of this increment: the 1,153 expanded `अङ्क`/`तर्क` commands in the preceding preview line were documented as a *Python-reference-only* component. They are now
implemented by the self-hosted native compiler सङ्कलक itself, verified command
by command against the Python reference, and every affected document has been
resynchronised. Nothing in this report is extrapolated: each claim names the
command that produces the evidence.

## Initial repository state

- Source basis: `main` at `3db3e600bd742812cff8947461a90c5cf` (`3db3e60`), branch
  `arena/4124b6cd-peacock`.
- Package version at the time of this report: the preceding preview line; language 0.4. The current release is 0.16.0 (`v0.16.0`).
- Test baseline before any change: `python3 -m unittest discover -s tests -t .`
  → **1,010 tests, OK (3 skipped)**, 272 s.
- सङ्कलक built from the checked-in native seed and reached a byte-identical
  fixed point of **2,669,968 bytes** in ~2 s with no C compiler and no Python.
- Gap recorded in `ROADMAP.md`, `STATUS.md`, `docs/sankalak.md`,
  `research/commands.md` and the Wiki: the 1,153 expanded commands and the
  2,185-symbol registry were Python-reference components; सङ्कलक covered the
  original 174 catalogued natives only.

## What was implemented

### 1. Native resolution of the expanded command families (सङ्कलक)

The catalog names an operation in the surname: `अङ्क.अभाज्य_२५`,
`तर्क.सत्यत्रिक_१७०`. सङ्कलक now parses that Devanagari index, range-checks it
at compile time and passes it to a PEACOCK runtime function as a compile-time
constant.

| File | Change |
|---|---|
| `सङ्कलक/आधारगणितम्.सूत्र` | +85 lines: `आधार_अभाज्यता`, `आधार_अभाज्य`, `आधार_क्रमगुणन` (decimal digit-list multiplication), `आधार_भिन्नाङ्क`, `आधार_अङ्कमूल`, `आधार_सत्यत्रिक` — all PEACOCK, no C |
| `सङ्कलक/अर्थ.सूत्र` | +95 lines: `अर्थ_देवसङ्ख्या`, `अर्थ_अङ्कउपसर्गः`, `अर्थ_अङ्कसङ्ख्यापाठः`, `अर्थ_अङ्कविधिः`; hooked into `अर्थ_विधिः` for the `अङ्क`/`तर्क` namespaces, with per-family arity, parameter types, index bounds and diagnostics |
| `सङ्कलक/उत्पादक.सूत्र` | +12 lines: family dispatch in `उ_निर्मितम्`, `उ_स्थिरप्रक्षेपः` (push a constant) |
| `सङ्कलक/आदेशः.सूत्र` | `--catalog`/`आदेशसूची` prints the native family table; help text updated |
| `सङ्कलक/सङ्कलनम्.सूत्र` | `सं_अन्तर्निहितम्` treats `अङ्क` and `तर्क` as built-in namespaces so `उपयोग अङ्क;` / `उपयोग तर्क;` resolve on every profile |

Ranges and result types: primes 1..300 → `पूर्णाङ्क`; factorials 2..150 →
`अक्षरमाला`; unit fractions 2..200 → `दशमलव`; radicals 2..250 → `दशमलव`;
ternary truth functions 0..255 → `सत्यता`.

**Documented signature difference.** `अङ्क.क्रमगुणन_क` returns the exact decimal
digits as text, not an arbitrary-precision integer: सङ्कलक's native value
representation is 64-bit and 21! already overflows it. Printed output is
identical to the Python reference; arithmetic on the result needs the
`महासङ्ख्या` text functions. No other member of the five families differs.

### 2. Verification

New `tests/integration/test_native_catalog.py` (9 tests):

1. catalogue shape: 1,153 entries, five families, provenance `conventional`;
2. **one generated program calls all 1,153 commands**; every printed line is
   compared with `peacock.math.catalog.expected_value` — 1,153/1,153 identical;
3. exact spot checks at the largest indices (`अभाज्य_३००` = 1987, `१५०!` full
   decimal, `भिन्नाङ्क_२००`, `अङ्कमूल_२५०`, `सत्यत्रिक_२५५`);
4. out-of-range indices produce `PE4020` with the family bound;
5. unknown member / missing index / unknown family diagnostics;
6. arity and type diagnostics (`तर्कसङ्ख्या न मिलति`, `अपेक्षितः सत्यता`);
7. factorial text is usable inside PEACOCK (`दैर्घ्य`, equality, arithmetic on
   integer families in the same program);
8. `--catalog` output is cross-checked against the Python registry's own bounds
   and result types;
9. `examples/math/अङ्कपरिवार.सूत्र` compiled natively must print **byte-identical
   output** to the Python reference.

`examples/math/अङ्ककोश.सूत्र` is now portable (`पाठ्यीकरण` instead of printing
integers directly), so it runs on the Python reference and on सङ्कलक.

### 3. Generated inventories and documentation

- `tools/independence_audit.py` now derives native family coverage from the
  सङ्कलक sources (`runtime_defined` / `call_emitted` / `name_checked` per
  family) and reports **1,153 of 1,153**; regenerated
  `research/independence-audit.{md,json}`.
- `tools/generate_command_catalog.py` boundary text updated and
  `research/commands.{md,json}` regenerated.
- Resynchronised: `README.md`, `ROADMAP.md`, `STATUS.md`, `CHANGELOG.md`,
  `DEPENDENCIES.md`, `SPECIFICATION.md`, `ARCHITECTURE.md`,
  `docs/sankalak.md`, `docs/mathematics.md`, `docs/preview.md`, and the Wiki
  sources `Home`, `Roadmap-and-Status`, `Standard-Library`, `API-Reference`,
  `Compiler`, `FAQ`, `Getting-Started`, `Tutorials`.

## Reproduction commands and observed results

Run from the repository root on Linux x86-64:

```sh
tools/native-compiler.sh build/nc            # 1.7 s; no C, no Python for stages 1-3
build/nc/sankalak --catalog                  # five family lines
build/nc/sankalak examples/hello.सूत्र -o h   # 39 ms → 9,617-byte static ELF
python3 -m unittest tests.integration.test_native_catalog -v
```

Observed:

| Check | Result |
|---|---|
| `stage1` self-reproduction (`cmp stage1 stage1-self`) | identical |
| `stage2 == stage3` (library-linked compiler) | identical, **2,681,448 bytes** |
| Two independent builds in different directories | same sha256 `2122df535d67e0cf83e510faf95fb2b1615976c6d5f9fa0c3ffcc1aab49142c2` |
| 1,153-command sweep program | compiles in **74 ms**, runs in **19 ms**, all values equal to Python |
| `examples/math/अङ्कपरिवार.सूत्र` | natively compiled output == Python output (byte-identical) |
| Full suite | see “Test results” below |

## Test results

- `python3 -m unittest tests.integration.test_native_catalog` → **9 tests OK**.
- Full suite after the change: 1,018 tests, **1 failure** before the audit was
  regenerated (the generated-inventory drift test), **0 failures** once
  `tools/independence_audit.py --write` had been re-run as the final step;
  the audit `--check` gate then reports “independence audit up to date”.
- `python3 tools/generate_command_catalog.py --check` → “command catalog up to
  date (1153 new, 1327 total)”.

## Dependency and platform boundaries that remain

1. **Historical Linux x86-64 boundary.** At the time of this report, सङ्कलक emitted
   one target and no other platform was executed or claimed. The current 0.16.0
   documentation separately identifies the later Linux AArch64 verification.
2. **The checked-in native seed** (`bootstrap/native/sankalak-linux-x86_64.gz`,
   85 KB) is the historical bootstrap. It is a PEACOCK-generated binary from an
   earlier revision; `tools/native-compiler.sh --c-seed` rebuilds the same fixed
   point from `bootstrap/seed.c` with a C compiler, so the seed can be derived
   from source, but the repository does not yet ship a proof that regenerates
   the seed itself without a C compiler.
3. **Historical registry boundary.** The 2,185-symbol registry was Python-reference
   only, as were the Python compiler, VM, standard library, tests and generators.
   Only the 1,153 expanded commands moved to the native path in this increment.
   Current 0.16.0 adds native PEACOCK JSON emission with byte-for-byte parity.
4. **The C VM, C AOT backend, X11/OpenCL hosts and mobile shells are unchanged**
   and still need their platform toolchains and hardware; nothing in this
   increment alters those gates.
5. **`assistant/neural.py` still imports torch** as an optional dependency; the
   native `तन्त्रजाल` path is unaffected.
6. No release tag or GitHub Release was published in this historical increment.
   The 0.16.0 release is published separately from an exact tagged commit
   after the hosted CI gates pass.

## Files added, moved and modified

- Added: `tests/integration/test_native_catalog.py`,
  `examples/math/अङ्कपरिवार.सूत्र`, this report.
- Moved: `examples/math/अङ्ककोश.सूत्र` content split into the portable compact
  example (same path) and the new family tour.
- Modified: the six सङ्कलक modules listed above, `tools/independence_audit.py`,
  `tools/generate_command_catalog.py`, and the documentation listed in §3.
