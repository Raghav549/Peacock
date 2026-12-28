# Development History

333 commits, 40 merges, 2026-10-17 → 2026-12-28. Full detail:
[`docs/development-history.md`](https://github.com/Raghav549/Peacock/blob/v0.17.0/docs/development-history.md);
incidents: [Unique Discoveries](Unique-Discoveries.md).

- **2026-10-17** — Initial commit and v0.1 (language, compiler, VM, AI
  and frontend engines) land the same day; PRs #1–#2 merge.
- **Python-reference era** — specification 0.4, `.pkb` format, the
  2,185-symbol math registry and 1,327-command catalog take shape;
  releases v0.4.0/v0.5.0 and native previews v0.8–v0.15.
- **2026-12-20/21** — Portable kernels compiled by the self-hosted
  compiler with parity tests; reproducible seed and Python-free build
  commands (`caf4a5f`); PR #18 merges the portable runtime; native
  graphics (clipped lines, circles, pixmaps) and portable neural-net
  training land.
- **2026-12-22/23** — PKB emitted in PEACOCK with rebuild-vs-seed checks;
  self-hosted x86-64 compiler and runtime written in PEACOCK (`5578642`).
- **2026-12-25** — Six-target self-hosted validation joins CI; **v0.16.0
  released** with per-platform archives, JSON manifests and `SHA256SUMS`.
- **2026-12-26** — Memory wipe, 452-case differential fixture,
  foreign-code guard, native orchestration tools; **slice 22 deletes the
  Python implementation** (`4ec7c4c`) — only two evidence utilities stay
  Python.
- **2026-12-27** — Platform bring-up slices 23–52: Darwin fixes, PE5016
  Windows refusal, 32 MiB PE stack; both Windows targets go fully green.
- **2026-12-28** — Slices 53–62 root-cause the Linux AArch64 hang chain
  (ppoll pointer → getcwd 79 → dup3 24 → fchmodat revert); run
  `52251193755` green on Ubuntu, Linux x86-64/AArch64, Windows x86-64/
  ARM64 (macOS jobs cancelled pre-verdict, recorded pending). Then the
  0.17.0 audit: version unification (`VERSION` file), catalog and
  assistant regeneration, authentic showcase renders, documentation
  reconstruction, and the **v0.17.0 release**.

Open threads: macOS execution evidence, program-args-after-`--` support,
independent audit of the experimental cryptography.
