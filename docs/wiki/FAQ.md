# Frequently Asked Questions

[Home](Home.md) · [Getting Started](Getting-Started.md) · [Roadmap & Status](Roadmap-and-Status.md)

## Do I need Python?

The reference CLI requires Python 3.11 or later. The C-backed native VM runs selected examples without a local Python, C compiler or Node installation. Its build and model-generation tools still have dependencies. The [standalone Linux compiler](../sankalak.md) can rebuild from its native seed without Python or a C compiler, but supports only a documented subset.

## Why are there two version numbers?

Toolchain 0.16.0 implements language specification 0.4. A preview counter distinguishes package candidates when `preview > 0`; stable 0.16.0 uses `preview = 0` and `v0.16.0`, not a new language grammar. Run `python -m peacock version` and check [Release History](Release-History.md).

## Are all 1,327 command entries native?

No. The Python reference registers 174 original keys and 1,153 expanded operations; some keys represent aliases or overloads. The standalone [सङ्कलक](../sankalak.md) compiler resolves all 1,153 expanded commands natively. Registry evaluation remains Python-authoritative; the separate native `dump-json` command is covered by byte-for-byte parity tests. See [Standard Library](Standard-Library.md).

## Is PEACOCK a complete implementation of classical Sanskrit grammar?

No. It has a formal Sanskrit-vocabulary syntax, an indexed sūtra corpus and bounded grammar operations; these do not make all Sanskrit prose executable or establish unrestricted derivation correctness.

## Can I run unfamiliar binaries?

Do not execute untrusted programs. Native packages are unsigned and native executables inherit OS permissions. Checksums detect file mismatches, not trustworthiness. See [Security](Security.md).

## Is full language independence complete?

The fixed-point Linux compiler is a meaningful milestone, but the overall repository still uses Python, C, data-generation tools and optional PyTorch. See the [independence audit](../../research/independence-audit.md).
