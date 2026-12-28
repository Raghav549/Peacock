# Unique discoveries, incidents and engineering findings

An evidence-based record of what was genuinely unusual, genuinely broken,
and genuinely learned while building PEACOCK (2026-10-17 → 0.17.0,
2026-12-28). Each entry gives its context, the commits involved, the
observed behaviour, the explanation, a reproduction path, significance,
limits, and a confidence rating.

**Classification key**

- **Verified-original** — implemented and demonstrated in this repository;
  "original" means original *to this project*, not a claim of world priority.
- **Uncommon** — known in principle elsewhere, but rarely combined this way.
- **Reproduced-known** — a textbook/known phenomenon reproduced here.
- **Incident** — a defect or failure that was root-caused.
- **Hypothesis** — plausible explanation not yet proven.

**Prior-art limits.** Search for this document was confined to the
repository (333 commits), its research notes, and general engineering
knowledge. No external literature database was exhaustively searched, so
no entry claims to be the world's first, fastest or most secure instance
of anything. Where prior art is conceptually obvious (self-hosting
compilers, fixed-point builds), it is acknowledged.

---

## 1. A Sanskrit-native toolchain that compiles itself at a verified fixed point

- **Class:** Verified-original (engineering), uncommon completeness.
- **Commits:** `caf4a5f` (reproducible seed, Python-free build),
  `5578642` (self-hosted x86-64 compiler in PEACOCK), `c6fa8a5` (PKB emit
  in PEACOCK, two rebuilds checked), seed refreshes in slices 58–62.
- **Behaviour:** `bootstrap/native/sankalak-linux-x86_64.gz` (SHA-256
  `2a3b8373…89ac`) compiles the compiler sources under `सङ्कलक/` to a
  5,025,684-byte native compiler that is byte-identical to the output of
  compiling those sources with itself. CI regenerates and compares.
- **Why it matters:** the entire steady-state build (compiler, VM driver,
  CLI, tools) needs no Python and no C compiler; trust is anchored in one
  small seed plus a reproducibility proof anyone can rerun.
- **Limits:** the seed itself is a checked-in binary from earlier
  tooling — fixed-point equality proves *consistency*, not benign
  provenance (see [SECURITY.md](SECURITY.md)). Self-hosting compilers are
  prior art (e.g. many bootstrapped languages); the unusual part is doing
  it for a Sanskrit/Devanagari language with six code-generation targets.
- **Repro:** `docs/native-bootstrap.md`.
- **Confidence:** high (reproduced repeatedly in CI and locally).

## 2. Grammar and numerals as executable data, not surface syntax

- **Class:** Uncommon.
- **Commits:** `562cdc8` (v0.1 language), vyakarana corpus work throughout.
- **Behaviour:** PEACOCK keywords, module names and identifiers are
  Sanskrit; numerals are Devanagari literals (`१२३`) — ASCII digits in
  code positions are parse errors, by design. Sanskrit grammar
  (`peacock/vyakarana/`) is stored as corpus data the tools query
  (`peacock व्याकरण …` commands), so grammatical rules are versionable
  data rather than hard-coded lexer tables. The math registry
  (`peacock/math/data/symbols.json`, 2,185 symbols) links classical
  results (archaic unit-fraction and radical families among them) to
  executable commands.
- **Significance:** the language's identity is structural — you cannot
  write a PEACOCK program by transliterating another language's keywords.
- **Limits:** this is a design stance, not a measured advantage; no claim
  is made that Sanskrit identifiers improve program correctness.
- **Confidence:** high (directly observable in sources and tests).

## 3. The assistant that retrains itself as a regression test

- **Class:** Verified-original mechanism.
- **Commits:** slice protocol throughout; failure observed 2026-12-28
  during the 0.17.0 audit.
- **Behaviour:** `assistant/model.tsv` is trained by `tools/assistant-train.सूत्र`
  over every tracked `.सूत्र` file. The native suite retrains from
  `git ls-files` and requires **byte-for-byte** equality with the
  checked-in model. During the 0.17.0 version bump, editing three
  tracked sources (version strings) changed the corpus; the suite failed
  at the trainer regression (`तुलनचक्रम् failed`) until the model was
  retrained (176 files, 93,201 entries).
- **Significance:** any unrecorded source change is caught by the build —
  the model acts as a whole-corpus checksum with a semantic choice
  (frequency entries) behind it.
- **Limits:** sensitivity is also friction — every tracked-source edit
  requires a retrain commit. The mechanism detects change; it does not
  judge it.
- **Repro:** `tests/native/run.सूत्र` trainer-regression section (§9).
- **Confidence:** high (failure and fix both reproduced 2026-12-28).

## 4. Incident: AArch64 ppoll slept forever on a seconds value (slice 58)

- **Class:** Incident, root-caused.
- **Commits:** `a8593b4` (slice 58), diagnosed across slices 53–57.
- **Problem:** on Linux AArch64 the native runner hung in its first
  process spawn: start returned, wait never did.
- **Explanation:** the AArch64 ppoll lowering computed the timespec
  pointer in a register, then pushed the *seconds value* (0) instead.
  The kernel received a NULL timeout and slept indefinitely before the
  child's exit could be reaped. Six slices of stderr markers split
  hang-in-start from hang-in-wait before the emitted-code audit found it.
- **Lesson recorded:** when a cross-built binary hangs, disassemble the
  emitted spawn path; source-level review of the lowering table had
  already "verified" the arguments once and missed the register.
- **Confidence:** high (fix verified by disassembly + green matrix).

## 5. Incident: `dup` is not `dup2` (slice 61)

- **Class:** Incident, root-caused.
- **Commits:** `90c9eb3` (slice 61), cured with slice 62 `446ab72`.
- **Problem:** AArch64 suite compiles passed but captured stdout was
  empty; the registry `count` assertion failed with a successful exit
  code.
- **Explanation:** abstract dup2 (33) was mapped to raw syscall 23,
  which on asm-generic AArch64 is `dup()` — it returns the lowest free
  fd instead of redirecting onto 0/1. Every spawned child's stdout
  bypassed the capture file. Correct mapping: 24 (`dup3(old,new,0)`);
  both callers already pass flags 0.
- **Why it evaded detection:** compile sections assert on exit codes and
  output files, not stdout; only capture-dependent assertions saw it.
- **Confidence:** high (kernel-number audit + matrix green).

## 6. Incident: a plausible fix that was a no-op (slice 62)

- **Class:** Incident / negative result.
- **Commits:** `90c9eb3` (added), `446ab72` (reverted).
- **Problem:** after slice 61, the freshly compiled stage1 binary still
  died at spawn (`rc=127`, execve failure) on Linux AArch64.
- **Behaviour:** slice 61 had routed fchmod through
  `fchmodat(fd, NULL, mode, 0)` for AArch64 (no fchmod there). Kernel
  testing showed `fchmodat` with a NULL path returns **EINVAL** — the
  call silently did nothing, and the file already received mode 0755
  from its open. Reverting to the generic lowering (slice 62), while
  keeping dup3, turned the matrix green.
- **Lesson recorded:** test syscall hypotheses against a kernel before
  regenerating a seed around them; a "more correct-looking" lowering can
  be behaviourally empty.
- **Confidence:** high (EINVAL reproduced on Linux; matrix green after
  revert, run `52251193755`).

## 7. Incident: the checked-in seed had drifted from its own sources (slice 58)

- **Class:** Incident, root-caused.
- **Commits:** `a8593b4`.
- **Behaviour:** the seed archive in-tree no longer matched the fixed
  point of the then-current compiler sources — builds still "worked",
  but the reproducibility anchor had silently rotted. Regeneration plus
  the CI fail-on-drift gate closed the hole.
- **Significance:** self-hosting claims decay without a drift alarm;
  the alarm, not the claim, is the discovery.
- **Confidence:** high.

## 8. Open incident: macOS x86-64 suite stalls (unresolved at 0.17.0)

- **Class:** Incident, **open**.
- **Evidence:** slice 54–59 logs show macos-x86_64 spawn lines completing
  steadily until the time bound (rc=1/2 lines are expected negative-test
  deaths, e.g. beej/mayura refusals); instruction-level audit found the
  spawn path (list construction, append, fork/execve/wait4, string
  objects) correct. In run `52251193755` the job was cancelled after
  >10 min still in progress and macos-arm64 was cancelled infra-side —
  **no verdict either way**.
- **Working hypothesis:** the Intel runner is simply slow at fixed point
  + full suite and needed more than the previous 1800 s bound (raised to
  3300 s in slice 59). A persistent wait4-error spin in the wait loop is
  a secondary suspect.
- **Status/next step:** the next complete matrix run's `== cli` stderr
  death markers are positioned to name the exact stall point. Until
  then, macOS execution is recorded as *pending*, never as passed.
- **Confidence:** medium that it is a throughput/bound issue; low for any
  specific code defect (none found).

## 9. Reproduced-known: one semantic diff in 1,327 native commands

- **Class:** Reproduced-known boundary.
- **Evidence:** `research/commands.md` provenance record. सङ्कलक resolves
  all 1,153 expanded commands natively at compile time; exactly one
  differs from the reference: क्रमगुणन returns exact decimal text where
  the reference yields a bigint.
- **Significance:** parity claims must name their exceptions; the catalog
  regenerates byte-identically (`tools/generate_command_catalog.सूत्र
  --write/--check`) so the exception cannot silently grow.
- **Confidence:** high (catalog regen + checks exercised 2026-12-28).

## 10. Hypothesis: runner variance forced a portable watchdog (slice 54)

- **Class:** Hypothesis with an engineering workaround.
- **Commits:** `6970a4a`.
- **Behaviour:** hosted macOS images lack coreutils `timeout`; a hang
  there previously sailed past the bound untouched. A background +
  watchdog fallback now bounds every run regardless of runner tools.
- **Limit:** the variance is infrastructure-dependent; the root cause of
  the missing tools is not in this repository's control or knowledge.
- **Confidence:** high that the workaround is needed on those images;
  no claim about why they differ.

---

## Summary table

| # | Finding | Class | Confidence |
|---|---|---|---|
| 1 | Self-hosting fixed point, six targets | Verified-original / uncommon | High |
| 2 | Sanskrit grammar + Devanagari numerals as structure | Uncommon | High |
| 3 | Self-retraining assistant as build gate | Verified-original | High |
| 4 | AArch64 ppoll register bug | Incident (fixed) | High |
| 5 | dup(23) ≠ dup2; dup3(24) | Incident (fixed) | High |
| 6 | fchmodat EINVAL no-op, reverted | Incident (fixed) | High |
| 7 | Seed drift without alarm | Incident (fixed) | High |
| 8 | macOS x86-64 stalls | Incident (**open**) | Medium |
| 9 | 1,327-command parity, one named exception | Reproduced-known | High |
| 10 | Portable watchdog for timeout-less runners | Hypothesis + workaround | High (workaround) |

Detailed commit history: [`docs/development-history.md`](docs/development-history.md) ·
Showcase reproductions: [`docs/showcase.md`](docs/showcase.md)
