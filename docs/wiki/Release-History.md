# Release History

[Home](Home.md) · [Getting Started](Getting-Started.md) · [Roadmap & Status](Roadmap-and-Status.md)

PEACOCK's toolchain version is 0.15.0 and the language version is 0.4. The current [preview 2](../preview.md) adds bootstrap compatibility fixes, 24-example verification, package manifests and the completed सङ्कलक `linux-aarch64` target (all 24 examples verified under Qiling with output identical to x86-64).

- [v0.15.0-preview.1](https://github.com/Raghav549/Peacock/releases/tag/v0.15.0-preview.1): source preview; Sanskrit math registry and expanded reference command catalog.
- [v0.14.0-preview.1](https://github.com/Raghav549/Peacock/releases/tag/v0.14.0-preview.1): limited standalone x86-64 profile and integer perceptron.
- [v0.12.0-preview.1](https://github.com/Raghav549/Peacock/releases/tag/v0.12.0-preview.1): 23 original examples through the native source and PKB paths.
- [Earlier releases](https://github.com/Raghav549/Peacock/releases) · [Changelog](../../CHANGELOG.md).

## How a native preview is published

The [native workflow](../../.github/workflows/native-preview.yml) runs when the release tag matches the version emitted by `python tools/preview.py`. It builds and tests Linux x64, Windows x64 and macOS ARM64 archives and invokes the Python package workflow for a tag. Each ZIP is accompanied by a build manifest. The publishing job checks the commit SHA and archive SHA-256 against the manifests, publishes the exact tag as a prerelease, and includes SHA256SUMS plus the dependency inventory. Do not reuse an existing tag or create assets from an untested commit.

Download the matching OS archive only once it appears in the [release list](https://github.com/Raghav549/Peacock/releases). Compare its SHA-256 with the published value before extracting. Archives are unsigned; checksums do not authenticate executable authorship or assure security.

The full reference build, C-backed preview, direct compiler and Linux standalone सङ्कलक have different capabilities. See [Compiler](Compiler.md) and the [independence audit](../../research/independence-audit.md).
