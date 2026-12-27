# PEACOCK 0.16.0 release

PEACOCK **0.16.0** is the current package release. The language specification remains **0.4**. The stable tag is **`v0.16.0`**; the native preview tool (`tools/preview.सूत्र`, compiled with sankalak) resolves that tag from `pyproject.toml` (`preview = 0`). Positive preview values continue to use the `v<version>-preview.<n>` convention.

See the [complete 0.16.0 release notes](release-notes/v0.16.0.md) for the native registry JSON parity work, documentation refresh, verification results, and boundaries.

## Native packages

The native release workflow builds and tests Linux x64, Windows x64, and macOS ARM64 archives. Each archive is accompanied by a JSON manifest containing the commit, compiler, archive digest, and individual file digests. The publishing job checks those manifests and the commit SHA before creating the GitHub release. Stable tags are published as normal releases; preview tags remain prereleases.

Download only the archive for your platform after the tagged workflows have passed. Check `SHA256SUMS` before extracting. Archives are unsigned and must be used only with trusted programs.

## Verification and documentation

The release gates are:

- `tools/independence_audit.सूत्र --check` (built with the checked-in seed compiler)
- the native compiler builder `tools/native-compiler.सूत्र` (seed-built) with `--from <baseline-compiler>` for fixed-point comparisons
- seed-build `tests/native/run.सूत्र`, then `run <compiler> <test-output-dir> linux-x86_64` for registry, JSON parity, arguments, neural regressions, and the remaining native suites
- the Python package tests and lint workflow
- extracted archive replay on each native target

The [gallery](gallery.md#reference-renders-and-historical-captures) contains reproducible programs and historical captures, with their original commit or measurement context identified. The [Wiki source](wiki/Home.md) and [language status](../STATUS.md) distinguish verified functionality from research and limitations.
