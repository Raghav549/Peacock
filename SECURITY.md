# PEACOCK security policy

This document describes the security model of the PEACOCK 0.17.0 native
toolchain as it actually exists today — including where cryptography is
experimental and unaudited. Read the limitations before relying on any of
it to protect real secrets.

## Supported versions

| Version | Security fixes |
|---|---|
| 0.17.0 (current) | Yes — fixes land on `main` and are released as 0.17.x |
| 0.16.x and older | No — upgrade to 0.17.0 |
| Unreleased `main` | Best effort; report and we will triage against the next release |

The language specification version (0.4) is independent of the toolchain
version. There is no long-term-support branch and no
production-security certification of any kind.

## Reporting a vulnerability

Open a **private security advisory** on the repository (GitHub → Security →
Advisories → Report a vulnerability). Do not open a public issue for an
unfixed vulnerability, and do not include real secrets, private keys or
personal data in a report. We will acknowledge the report, investigate,
and coordinate disclosure. There is no bug-bounty programme.

## Execution profiles and trust boundaries

PEACOCK has several execution profiles; they do not share one trust story.

| Profile | What runs | Trust boundary |
|---|---|---|
| `peacock run` (mayura VM) | `.pkb` bytecode / `.सूत्र` in the VM | Capability grants gate host access (below) |
| Native AOT (`peacock native`) | Standalone ELF/PE/Mach-O executable | The binary is ordinary native code — full process privileges; treat it like any executable you did not build yourself |
| `.बीज` sealed artifacts | Sealed source executed by the `beej`/`mayura` driver | Integrity is digest-based (unkeyed SHA-256 manifest), **not** keyed authentication — see below |
| Seed bootstrap | `bootstrap/native/sankalak-linux-x86_64.gz` compiles the first toolchain | The seed is the trust root of the build; verify its SHA-256 (`2a3b8373…89ac` for 0.17.0) before use |

**The seed deserves emphasis.** Self-hosting removes Python and the C
compiler from the *steady-state* build, but the first compiler is a
checked-in binary produced by earlier tooling. Its integrity is anchored
by (a) the published SHA-256, (b) the fixed-point property — the seed
compiling the current sources reproduces a byte-identical compiler, and
CI fails on drift — and (c) header/section inspection in CI. That is
strong *consistency* evidence, not proof of benign provenance. If you
need a higher bar, rebuild the C seed from `bootstrap/` sources with your
own compiler and confirm the chain yourself; the procedure is in
[`docs/native-bootstrap.md`](docs/native-bootstrap.md).

## The capability sandbox (`run` profile)

The VM driver mediates host access:

- Programs declare capabilities (`सञ्चय` storage, `गणना` compute, `दृश्य`
  display, `सञ्जाल` network); the CLI passes them as
  `--capability …` with an explicit `--sandbox-root DIR`. Storage access
  outside the sandbox root is refused by the path guard.
- The runtime reserves `--grant`/`--root` in program argv for its own
  policy; that is why the user-facing flags are spelled
  `--capability`/`--sandbox-root`.
- Sealed-source execution (`beej`, protected-source driver) verifies
  artifact structure and digests before running and refuses malformed or
  truncated inputs; a stored replay state is integrity-checked, and
  malformed sidecars are rejected with a digest mismatch.
- Freed memory and dead stack slots are wiped by the runtime
  (`प्रक्रिया.स्मृतिमार्जनम्`, regression-tested in the memory-wipe suite).
  Wiping reduces residue; it is not a memory-safety proof — the VM is
  written in PEACOCK and C support code, and memory-safety bugs there
  would be ordinary bugs. Report them.

Limitations, stated plainly:

- **Process start is refused on Windows** (`PE5016`, implemented in the
  `mayura run` driver): nested execution from a PEACOCK program is not
  available on the two Windows targets. The refusal is explicit rather
  than silent.
- Native AOT executables are **not sandboxed**. Capability flags apply to
  the VM/driver path, not to a compiled binary running as your user.
- Native `run` forwards program arguments after `--` only for `.सूत्र`
  sources through the AOT backend; other artifact types remain unsupported.
  This is not a policy bypass: forwarded tokens are opaque program argv,
  and host runtime options must be supplied before the delimiter.

## Cryptography — experimental, unaudited

PEACOCK implements its cryptography in PEACOCK (`bootstrap/portable/गूढलेख.सूत्र`,
`रक्षासङ्केत.सूत्र`):

- SHA-256 (FIPS 180-4), HMAC-SHA256 (RFC 2104/4231), HKDF (RFC 5869)
- ChaCha20-Poly1305 (RFC 8439), X25519 (RFC 7748), scrypt (RFC 7914 §11)
- Ed25519 signing/verification and key expansion (RFC 8032)

Evidence available at 0.17.0:

- A 111-case known-answer suite (`tests/native/cryptography.सूत्र`) checks
  these primitives against the RFC/FIPS test vectors cited in its header;
  a further 452 differential cases compare implementations.
- CLI signing is functional: `peacock keygen` writes a mode-0600 keyfile
  and prints its keyid/public key; `peacock build … --sign KEYFILE`
  stamps the artifact SHA-256 and signer keyid; small-order Ed25519 keys
  are rejected (`गूढलेख_हस्ताक्षर_कुञ्चिकावैधता` and driver checks).
- The showcase program `examples/showcase/crypto-demo.सूत्र` reproduces
  the FIPS SHA-256("abc") answer and an Ed25519 sign/verify round-trip
  (accepting the genuine signature, rejecting a tampered message)
  entirely in PEACOCK code.

What this evidence does **not** establish:

- **No independent audit has been performed.** The implementations have
  not been reviewed by external cryptographers, and no formal analysis
  exists. "Passes known-answer tests" means "agrees with the standards
  on those vectors" — it does not mean the code is free of exploitable
  defects.
- **Constant-time behaviour is not claimed.** The arithmetic is portable
  PEACOCK code executed on a VM and on five instruction sets;
  timing/cache side channels have not been analysed or mitigated. Do not
  use these primitives where secret-dependent timing is in scope.
- **Do not protect real secrets with PEACOCK cryptography yet.** Use it
  for integrity experiments, artifact signing within your own trust
  domain, and research. For production confidentiality or signatures
  that third parties must trust, use an audited library.

Artifact integrity note: `.बीज` containers and model sidecars are
protected by **unkeyed** SHA-256 digests. That detects corruption and
tampering by someone who does not recompute the digest; it is not
authentication against an active attacker who can rewrite the file.
Keyed authenticity comes only from Ed25519 signing (`--sign`), whose
verification keys you must distribute out-of-band.

## Key management

- Generate keys with `./bin/peacock keygen KEYFILE` (mode 0600, JSON
  keyfile with keyid + seed). Keep the keyfile private; the public half
  and keyid are safe to publish.
- The showcase demo uses a fixed, published seed so its output is
  reproducible. **Never** reuse that pattern for real keys.
- There is no key escrow, revocation list or rotation tooling in 0.17.0.
  Compromised signer keys must be treated as compromised forever for
  artifacts already stamped with them; distribute replacement public
  keys out-of-band.

## Release artifacts

Release archives (`.zip` per platform plus JSON manifests and
`SHA256SUMS`) are **unsigned**. The manifest JSON records the commit,
compiler version line and per-file digests, and the publishing job
verifies manifest commit == tag commit and archive digest before
creating the release — but there is no code-signing identity behind
them. Verify `SHA256SUMS`, then decide whether you trust the source
commit. See [`docs/preview.md`](docs/preview.md) for the exact gates.

## Dependencies and supply chain

- Steady-state builds need no network, Python or C compiler.
- Tracked Python is limited to two evidence utilities
  (`tools/evidence/elfrun.py`, `tools/evidence/wipe_patterns.py`); they
  are not part of shipped executables. A CI foreign-code guard fails the
  build if tracked source drifts outside the reviewed ledger
  (`research/foreign-code-ledger.md`).
- The full dependency picture (including the seed, the C bootstrap
  sources and system tools used at build time) is in
  [DEPENDENCIES.md](DEPENDENCIES.md).

## Regression evidence (0.17.0)

`./bin/peacock test` on 2026-12-28 ran the full native suite green,
including: registry/JSON parity, neural round-trips, binary64 known
answers and resumable-training checkpoint integrity, exact-rational
(`भिन्नाङ्क`), tensor (`सङ्ख्यमात्रिका`), key-derivation
(`रक्षासङ्केत`), integer (2,765 checks), serialization (4,000
round-trips), cryptography (111 known answers), memory wipe,
differential (452 cases), signing tool, artifact, digest parity,
process, assistant, native CLI and the protected-source driver. A
passing suite is evidence, not a guarantee — report gaps via advisories.

Six-target CI (run `52251193755`): Ubuntu cross-build, Linux x86-64,
Linux AArch64, Windows x86-64 and Windows ARM64 green; both macOS jobs
did not conclude in that run and their execution status is recorded as
pending in [STATUS.md](STATUS.md), not claimed.

## Out of scope

- Memory-safety or sandbox-escape guarantees for native AOT binaries
  (they are ordinary executables).
- Side-channel resistance of any primitive (see above).
- Security of programs PEACOCK compiles: the compiler faithfully
  compiles what it is given, including hostile input, subject to the VM
  profile boundaries above.
- Availability/DoS resistance of the recursive-descent toolchain on
  adversarial inputs beyond the step/time bounds the driver enforces;
  pathological-input reports are still welcome as advisories.

## Historical note

Earlier versions of this file described a Python reference
implementation and capabilities that have since been retired or changed
in the native migration. The 0.17.0 rewrite above replaces them; the
pre-migration text remains available in git history (see
[`docs/development-history.md`](docs/development-history.md)).
