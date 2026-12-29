# PEACOCK 0.17.0 release

PEACOCK **0.17.0** is the current stable release. The language
specification remains **0.4** (`.सूत्र` sources, `.बीज` sealed artifacts,
`.pkb` bytecode). The stable tag is **`v0.17.0`**.

```bash
./bin/peacock version
# PEACOCK AI 0.17.0 (native toolchain)
# language version: 0.4
```

## Highlights

- **Native-migration CI repair series completed (slices 53–62).** The
  six-target native matrix is green on Ubuntu cross-build, Linux x86-64,
  Linux AArch64, Windows x86-64 and Windows ARM64 (run `52251193755`).
  Four Linux AArch64 syscall-lowering defects were found by emitted-code
  audit and fixed in sequence: ppoll timespec pointer (slice 58), getcwd
  number 79 (60), dup2→dup3 number 24 (61), and an EINVAL-proven fchmodat
  lowering reverted (62). See [CHANGELOG.md](../CHANGELOG.md) and
  [DISCOVERIES.md](../DISCOVERIES.md).
- **Seed at the verified fixed point.** `sankalak-linux-x86_64.gz`
  (133,389 bytes compressed, SHA-256 `2a3b8373…89ac`) compiles the
  compiler sources to the byte-identical 5,025,684-byte fixed-point
  compiler (SHA-256 `9092865b…2`). CI fail-on-drift remains in force.
- **1,327 native commands, regenerated.** The catalog
  ([`research/commands.md`](../research/commands.md)) regenerates
  byte-identically from `tools/generate_command_catalog.सूत्र` and now
  records compiler version 0.17.0.
- **Release version source unified.** The preview/release tool resolves
  the tag from the root `VERSION` file (the Python package, and with it
  `pyproject.toml`, was retired in slice 22).
- **Assistant retrained** on 176 tracked `.सूत्र` files (93,201 entries);
  the self-training regression in the suite enforces byte-reproduction.
- **Documentation reconstructed from the verified implementation** and a
  new authentic visual showcase rendered by PEACOCK itself
  ([`docs/showcase.md`](showcase.md), [`docs/gallery.md`](gallery.md)).
  Pre-0.17 screenshots were retired; every 0.17.0 image is reproducible
  from `examples/showcase/`.

## Native packages

The native release workflow builds and tests Linux x64, Windows x64 and
macOS ARM64 archives. Each archive is accompanied by a JSON manifest
containing the commit, compiler, archive digest and individual file
digests. The publishing job verifies each manifest's commit against the
tag commit and each archive digest before creating the GitHub release.
Stable tags publish as normal releases; `v<version>-preview.<n>` tags
publish as prereleases using per-version notes under
[`release-notes/`](release-notes/).

Download only the archive for your platform after the tagged workflows
have passed, and check `SHA256SUMS` before extracting. Archives are
**unsigned** — see the security notices below.

## Verification (0.17.0)

- `./bin/peacock test` — full native regression suite green on
  2026-12-28, including registry/JSON parity (1,327 commands,
  2,185-symbol math registry), neural and resumable-training regressions,
  exact-rational and tensor suites, 2,765 integer checks, 4,000
  serialization round-trips, 111 cryptographic known answers
  (FIPS 180-4; RFC 2104/4231, 5869, 7748, 7914, 8032, 8439), memory wipe,
  452 differential VM/native cases, signing-tool, artifact, digest
  parity, process, assistant self-training, native CLI and
  protected-source driver regressions.
- Six-target matrix run `52251193755`: Ubuntu cross-build ✓, foreign-code
  guard ✓, linux-x86_64 ✓, linux-aarch64 ✓, windows-x86_64 ✓,
  windows-arm64 ✓. The two macOS jobs were cancelled before a verdict in
  that run (one infra-side); macOS execution evidence is therefore
  recorded as **pending re-verification**, not claimed. Cross-build
  output for macOS targets is produced and header-inspected by the same
  matrix.
- Independence audit and foreign-code guard green in CI
  ([`research/independence-audit.md`](../research/independence-audit.md)).

## Platform support

| Target | Output | Native execution |
|---|---|---|
| Linux x86-64 | ELF | ✓ verified |
| Linux AArch64 | ELF | ✓ verified |
| Windows x86-64 | PE | ✓ verified (process-start refused with PE5016 by design) |
| Windows ARM64 | PE | ✓ verified (same refusal) |
| macOS ARM64 | Mach-O | Cross-build ✓ · execution pending re-run |
| macOS x86-64 | Mach-O | Cross-build ✓ · execution pending re-run |

## Security notices

- **Cryptography is experimental and unaudited.** Known-answer tests
  pass; no independent audit and no constant-time guarantees exist. Do
  not use PEACOCK cryptography to protect real secrets. Full policy:
  [SECURITY.md](../SECURITY.md).
- **Archives are unsigned.** Verify `SHA256SUMS`; run only trusted
  programs. Native AOT executables are not sandboxed.
- `.बीज` integrity digests are unkeyed SHA-256 (tamper-evident, not
  authentication). Use `peacock keygen` + `--sign` where signer
  authenticity matters, and distribute public keys out-of-band.

## Migrating from 0.16.0

- No language changes: specification remains 0.4; existing `.सूत्र`
  sources and `.pkb` artifacts (PKB 1) are unaffected.
- Toolchain/cache note: rebuild local artifacts with the 0.17.0 compiler
  so `compiler_version` metadata matches (`0.17.0`).
- `pyproject.toml` no longer exists (retired with the Python package in
  slice 22, before 0.16.0 shipped its native archives); the release
  version now lives in the root `VERSION` file. Python-era entry points
  such as `python -m peacock` are gone — use `./bin/peacock`.
- The pre-0.17 screenshot set under `docs/assets/screenshots/current/`
  was retired; use [`docs/showcase.md`](showcase.md) assets instead.

## Known limitations

- Native `run` forwards arguments after `--` for `.सूत्र` sources through
  the AOT backend; other artifact types remain unsupported.
- macOS native-execution evidence pending (see table above).
- VM/native profile subset boundaries are documented in
  [`sankalak.md`](sankalak.md); commands not yet ported fail explicitly.

## Documentation

Wiki: <https://github.com/Raghav549/Peacock/wiki> ·
Specification: [SPECIFICATION.md](../SPECIFICATION.md) ·
Status: [STATUS.md](../STATUS.md) ·
Changelog: [CHANGELOG.md](../CHANGELOG.md) ·
Discoveries: [DISCOVERIES.md](../DISCOVERIES.md) ·
History: [development-history.md](development-history.md)
