# Release History

[Home](Home.md) · [Getting Started](Getting-Started.md) · [Roadmap & Status](Roadmap-and-Status.md)

PEACOCK's current toolchain version is **0.17.0** and the language version is **0.4**. The current stable release is [`v0.17.0`](https://github.com/Raghav549/Peacock/releases/tag/v0.17.0), with the [release notes](https://github.com/Raghav549/Peacock/blob/v0.17.0/docs/release-notes/v0.17.0.md) and [release overview](https://github.com/Raghav549/Peacock/blob/v0.17.0/docs/preview.md).

- [`v0.17.0`](https://github.com/Raghav549/Peacock/releases/tag/v0.17.0): native-migration CI repair series completed (Linux AArch64 green; macOS execution pending re-verification), seed at verified fixed point, catalog regenerated at 0.17.0, documentation and Wiki reconstructed, authentic PEACOCK-rendered showcase. See [Unique Discoveries](Unique-Discoveries.md).
- [`v0.16.0`](https://github.com/Raghav549/Peacock/releases/tag/v0.16.0): stable package and documentation release; native registry JSON parity and stable release-tag support.
- [Earlier preview and stable releases](https://github.com/Raghav549/Peacock/releases): historical native packages, source checkpoints, and implementation evidence.
- [Earlier releases](https://github.com/Raghav549/Peacock/releases) · [Changelog](../../CHANGELOG.md).

## How native releases are published

The [native workflow](https://github.com/Raghav549/Peacock/blob/v0.17.0/.github/workflows/native-preview.yml) runs when the release tag matches the version emitted by the native preview tool (`tools/preview.सूत्र`, resolved from the root `VERSION` file). It builds and tests Linux x64, Windows x64 and macOS ARM64 archives. Each ZIP is accompanied by a build manifest. The publishing job checks the commit SHA and archive SHA-256 against the manifests before creating the release. Stable tags are published as normal releases; tags containing `-preview.` are published as prereleases. Each release includes SHA256SUMS and the dependency inventory. Do not reuse an existing tag or create assets from an untested commit.

Download the matching OS archive only after the tagged workflows pass. Compare its SHA-256 with the published value before extracting. Archives are unsigned; checksums do not authenticate executable authorship or assure security.

The full reference build, C-backed preview, direct compiler and Linux standalone सङ्कलक have different capabilities. See [Compiler](Compiler.md) and the [independence audit](../../research/independence-audit.md).
