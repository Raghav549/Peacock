# PEACOCK development history

From the first commit to PEACOCK 0.17.0, reconstructed from the git
record (333 commits, 40 merges, 2026-10-17 → 2026-12-28). Dates are the
commit dates as recorded in the repository. For incidents and root
causes, see [`../DISCOVERIES.md`](../DISCOVERIES.md).

## 2026-10-17 — v0.1 in a single day

- `755fbc8` *Initial commit*, followed the same day by `562cdc8`
  *Implement PEACOCK v0.1: language, compiler, VM, AI and frontend
  engines* — the language, a Python reference implementation, a bytecode
  VM and frontend/AI engines landed as one large change.
- `374a75b` merges PR #1; `d39f0b1` adds shadow validation for
  self-hosted type rules (an early interest in checking the language
  against itself); PR #2 merges; `afddb2d` adds `python-package.yml` and
  `8e34cb2` aligns the CI Python matrix.

## Python-reference era (2026-10 → 2026-12)

The reference implementation grew around the language definition:
stable releases v0.4.0 and v0.5.0 ("Fledgling"), then a sequence of
native previews (v0.8.0-preview.1 through v0.15.0-preview.2). This era
established the language specification (now 0.4), the `.pkb` bytecode
format, the 2,185-symbol Sanskrit math registry and the 1,327-entry
command catalog (174 original natives plus 1,153 expanded
prime/factorial/unit-fraction/radical/truth-function commands). Graphics,
UI and AI experiments of this era produced the historical screenshots
retired in 0.17.0; their textual record remains in git history and in
[`gallery.md`](gallery.md).

## 2026-12-20 → 2026-12-23 — portability and the seed

- `425e1cd` (12-20): seven existing PEACOCK kernels compiled with the
  self-hosted compiler; native program parity tested.
- `5074e92` (12-21): a two-layer network trained in portable PEACOCK,
  predictions compared across VM, AOT and reference.
- `2ed5434` (12-21): clipped lines, filled circles and portable pixmaps
  rendered in native PEACOCK — the graphics stack leaves Python.
- `caf4a5f` (12-21): reproducible compiler seed and Python-free native
  build commands — the bootstrap contract that still anchors releases.
- `d0b778a` (12-21): PR #18 merges `native/portable-runtime`.
- `c6fa8a5` (12-22): PKB emitted directly in PEACOCK; two rebuilds
  checked against the seed and 23 example images.
- `05fc016`, `5578642` (12-23): seed-limit overrides; the self-hosted
  x86-64 compiler and runtime written in PEACOCK itself.

## 2026-12-25 — six-target validation and v0.16.0

- `d4f014e`: native self-hosted cross-platform validation added to CI.
- `ae7d2b1`: the native `.बीज` sealed container documented; migration
  matrix introduced.
- **v0.16.0 published 2026-12-25** (Linux x64, Windows x64, macOS ARM64
  archives with JSON manifests and `SHA256SUMS`). The release workflow —
  build, manifest verification, `gh release create` from
  `docs/preview.md` — dates from this point and publishes 0.17.0 the
  same way.

## 2026-12-26 — the Python retirement

- `53e2278`: freed-memory/stack wiping in the runtime; seed regenerated
  as the bare fixed point.
- `b8a90d5`: 452 seeded differential cases become a checked-in fixture.
- `8146710`: evidence tables, migration matrix, seed procedure,
  six-target status; assistant model regenerated.
- `bd1b067`: foreign-code guard ratchet repaired; portable native runner.
- `ff169c1`: गूढलेख arithmetic made seed-parseable; bootstrap catalogue
  parity.
- `4d3ac95`: cross/target/seed orchestration tools ported to native
  PEACOCK.
- **`4ec7c4c` (slice 22): the Python implementation is deleted.** Only
  two evidence utilities under `tools/evidence/` remain Python. From
  here, "the reference implementation" is the native toolchain, and any
  document still describing a Python frontend is stale (several were
  corrected for 0.17.0).

## 2026-12-27 — platform bring-up (slices 23–52)

Thirty slices of platform work: Darwin lseek mapping (`4920c0a`,
slice 23), portable-library embedding for `.बीज` execution
(`f952022`, slice 20), the documented PE5016 Windows process-start
refusal implemented in `mayura run` (`e74454f`, slice 34), PE stack
reserve raised to 32 MiB (`0603d80`, slice 36), and the long bench/spawn
debugging sequence that turned both Windows targets green end-to-end
(slice 52: first fully green Windows runs).

## 2026-12-28 — the AArch64 saga (slices 53–62) and 0.17.0

- Slices 53–57: bounded the hosted runs, moved markers to stderr
  (stdout is block-buffered in native binaries), and split hang-in-start
  from hang-in-wait on Linux AArch64.
- `a8593b4` (58): ppoll lowering pushed a seconds value instead of the
  timespec pointer — first-spawn hang root-caused; seed also found
  drifted from the sources' fixed point and refreshed.
- `46eb2fb` (59): native-run bound 1800 s → 3300 s (job 75 min); suite
  markers gain the `== cli` prefix the workflow's deaths window greps.
- `e1494e1` (60): getcwd abstract 79 mapped to 17 (prctl); corrected to
  79.
- `90c9eb3` (61): dup2 abstract 33 mapped to `dup` (23); corrected to
  `dup3` (24). Every other table entry re-audited; an fchmod→fchmodat
  lowering added.
- `446ab72` (62): kernel test proved `fchmodat(fd, NULL, …)` is EINVAL —
  the lowering was a no-op; reverted, dup3 kept. **Run `52251193755`:
  Ubuntu ✓, guard ✓, linux-x86_64 ✓, linux-aarch64 ✓, windows-x86_64 ✓,
  windows-arm64 ✓**; both macOS jobs cancelled before verdict.
- Later the same day: the 0.17.0 audit — full-history inspection,
  version bump to 0.17.0 everywhere current (CLI banner/bytecode
  metadata, tests, catalog, VS Code manifest, issue template), root
  `VERSION` file resurrecting tag resolution for `tools/preview.सूत्र`
  (broken since slice 22 deleted `pyproject.toml`), assistant retrain
  (176 files, 93,201 entries), authentic showcase renders, documentation
  reconstruction (README/SECURITY/STATUS/AUDIT/CHANGELOG/DISCOVERIES,
  this history, Wiki sync) and the v0.17.0 release.

## Open threads carried past 0.17.0

- macOS native-execution evidence: pending a complete matrix run
  (see DISCOVERIES #8).
- Program arguments after `--` in the native `run` backend.
- Independent audit of the PEACOCK cryptography (currently
  known-answer-tested only).
- Roadmap phases (frontend completeness, motion, performance) as tracked
  in [`../ROADMAP.md`](../ROADMAP.md).
