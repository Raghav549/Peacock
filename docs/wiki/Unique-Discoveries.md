# Unique Discoveries & Incidents

Condensed from [`DISCOVERIES.md`](https://github.com/Raghav549/Peacock/blob/v0.17.0/DISCOVERIES.md)
in the source repository, which carries full context, commits and
confidence ratings for each entry. No "world's first / fastest / most
secure" claims are made anywhere in that record; prior-art search was
confined to the repository and general engineering knowledge.

| Finding | Class | Status |
|---|---|---|
| Sanskrit-native toolchain compiles itself at a verified fixed point (5,025,684-byte compiler, byte-identical rebuilds, six targets) | Verified-original | CI-enforced |
| Sanskrit grammar + Devanagari numerals as executable structure | Uncommon | By design |
| Assistant model retrains itself as a build gate (176 files, 93,201 entries must reproduce byte-for-byte) | Verified-original | In test suite |
| AArch64 ppoll pushed seconds instead of timespec pointer → first-spawn hang | Incident | Fixed (slice 58) |
| AArch64 dup2 lowered to `dup` (23) instead of `dup3` (24) → silent stdout bypass | Incident | Fixed (slice 61) |
| fchmodat(fd, NULL,…) lowering was an EINVAL no-op → reverted | Incident | Fixed (slice 62) |
| Checked-in seed drifted from sources' fixed point | Incident | Fixed + CI alarm (slice 58) |
| macOS x86-64 suite stalls (>30 min pattern) | Incident | **Open** — pending full matrix run |
| 1,327-command native parity with exactly one named exception (क्रमगुणन) | Reproduced-known | Documented |

Open questions are labelled open: macOS execution evidence is *pending*
in run `52251193755` (both macOS jobs cancelled before a verdict), and
the portable watchdog exists because some hosted runners lack coreutils
`timeout` — the workaround is verified, the infrastructure cause is not
in this project's control.

See also [Development History](Development-History.md).
