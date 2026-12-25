# PEACOCK 0.15.0 preview 2

Language 0.4 remains unchanged. The C bootstrap gains trigonometric and rounding operations, Unicode scalar conversion and call-scoped computation grants. The native package verifier checks all 24 top-level examples, including the historical mathematics demo. The सङ्कलक `linux-aarch64` target is complete: all 24 examples were additionally verified under the Qiling 1.4.6 user-mode emulator with exit status and output identical to x86-64. The assistant model is regenerated from the source corpus.

These unsigned archives target Linux x64, Windows x64 and macOS ARM64. Use only trusted programs. The bootstrap VM rejects arbitrary byte-file paths. Full reference language coverage and the 2,185-symbol registry require Python 3.11 or later; the 1,153 expanded `अङ्क`/`तर्क` commands are native in the standalone सङ्कलक build as well (Linux x86-64 and Linux AArch64).

Check SHA256SUMS before extracting. Each platform JSON records the commit, compiler and individual file digests. The dependency inventory describes the source tree. It does not certify operating system libraries or provide a signature.

## Verification and documentation

The preview tag is resolved by `python tools/preview.py` from `pyproject.toml`: package 0.15.0, preview suffix 2. Release verification for this tag: `tools/independence_audit.py` passes, `tools/native-compiler.sh` reproduces the compiler (stage2 == stage3), the x86-64 example gate is byte-identical against the baseline build (24/24), and all 24 examples run correctly on `--target linux-aarch64` under Qiling 1.4.6 (exit code 0, stdout matching x86-64). The native and Python workflows must succeed for the exact tagged source. The [gallery](gallery.md#current-reference-renders) includes newly rendered procedural graphics and a raw CLI transcript. The [Wiki source](wiki/Home.md) and [language status](../STATUS.md) distinguish verified functionality from research and limitations.
