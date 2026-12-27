# The native `.बीज` container and the `beej` tool

`bootstrap/portable/बीजकोश.सूत्र` reads and writes `.बीज` artifacts in PEACOCK
source on the native cryptography library `गूढलेख`. `tools/beej.सूत्र` is the
command-line front end. Neither needs Python, C or any external library at
build time or at run time.

**Status: experimental and not independently reviewed.** The limits at the end
of this page are part of the description, not a footnote.

## Building the tool

```sh
gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > build/seed && chmod +x build/seed
build/seed tools/native-compiler.सूत्र -o build/native-compiler
build/native-compiler build/sankalak
build/sankalak/sankalak tools/beej.सूत्र -o beej
build/sankalak/sankalak tools/kunchika.सूत्र -o kunchika
```

## Commands

```sh
./beej passphrase app.pass          # 256 random bits as 64 hex digits, owner-only file
./kunchika keygen app.key           # Ed25519 keyfile, owner-only file

./beej seal --lines --name app.सूत्र --sequence 7 \
       --passphrase-file app.pass --key app.key app.सूत्र app.बीज
./beej inspect app.बीज               # header and manifest; nothing is decrypted
./beej verify --passphrase-file app.pass --trust app.key \
       --require-signature --name app.सूत्र --min-sequence 7 app.बीज
./beej open --passphrase-file app.pass --trust app.key app.बीज app.out
```

| Option | Command | Meaning |
|---|---|---|
| `--lines` | seal | one record per line (line terminators stay inside the record) |
| `--block N` | seal | one record per `N` bytes (default 4096) |
| `--name NAME` | seal, open, verify | name stored in the artifact; on open it must match exactly |
| `--sequence N` | seal | sequence number stored in the artifact |
| `--min-sequence N` | open, verify | refuse an artifact with a lower sequence number |
| `--passphrase-file FILE` | seal, open, verify | encrypt or decrypt; the file must be owner-only |
| `--iterations N` | seal | PBKDF2 iteration count, 1000..10,000,000 (default 600,000) |
| `--key KEYFILE` | seal | sign with this Ed25519 keyfile; the file must be owner-only |
| `--trust KEYFILE\|HEX` | open, verify | accept only this public key |
| `--require-signature` | open, verify | refuse an unsigned artifact |
| `--legacy` | seal | write format version 2 instead of 3 |

Exit status: `0` success, `1` the artifact was refused, `2` usage or any other
error. Refusals print `beej: rejected:` and the reason; the reasons carry the
same codes as the reference loader (PE5010 signature, PE5011 trust or missing
signature, PE5012 passphrase) plus PE5014 (sequence too low) and PE5015 (name
mismatch).

Passphrases are never taken from the command line. A passphrase file or a
private keyfile is read through `सञ्चय.गुप्तपठन`, which refuses symbolic links,
files that are not regular files, files owned by another user, and files that
anyone but the owner can access (POSIX mode bits; on Windows a protected DACL
with exactly one owner-rights entry). One trailing LF or CRLF is removed from
the passphrase.

`open` writes the plaintext of an **encrypted** artifact with
`सञ्चय.गुप्तलेखन`: a new owner-only file, never over an existing one.

## Building and running protected source: `mayura`

`सङ्कलक/मयूरः.सूत्र` is the compiler driver (`सङ्कलक/चालकः.सूत्र`) and this container
linked into one executable. `tools/native-compiler.सूत्र` (seed-built) `OUT` writes it as
`OUT/mayura`.

```
mayura build   SOURCE.सूत्र -o OUT.बीज [--name NAME] [--sequence N]
               [--passphrase-file FILE] [--iterations N] [--key KEYFILE]
mayura compile ARTIFACT -o EXECUTABLE [--target T] [OPEN-OPTIONS]
mayura run     ARTIFACT [OPEN-OPTIONS] [--work DIR] [-- ARGUMENT...]
mayura verify  ARTIFACT [OPEN-OPTIONS]
OPEN-OPTIONS:  [--passphrase-file FILE] [--trust KEYFILE|PUBLIC-HEX] [--require-signature]
               [--name NAME] [--min-sequence N] [--state FILE]
```

- **build** runs the compiler's checks on the program, then seals the source
  line by line (version 3, record type "lines"), so every source line is its
  own authenticated and, with a passphrase, encrypted record bound to its
  position, the artifact name, the sequence number and the file identifier.
  Modules that the entry imports and that are not in the standard library
  (found beside the entry or under `peacock_modules/`) are sealed into the
  same artifact. Before sealing, the bundle is compiled once more from memory
  to prove that it is self-contained.
- **verify**, **compile** and **run** authenticate the artifact, decrypt it in
  memory and pass the source to the compiler in the same process. No source
  file is written, and when compiling from an artifact the compiler does not
  read any source from the file system: a module that is not in the artifact
  or the standard library is an error.
- **run** writes the compiled program with `सञ्चय.गुप्तनिष्पाद्यलेखन` (new file
  only, no symbolic link followed, mode 0700) under a random name
  `.mayura-<32 hex digits>.run`, clears free memory, starts the program with
  `प्रक्रिया.धावनम्`, waits, removes the file and exits with the program's
  status. The child receives an empty environment.

The bundle inside the artifact is plain text. With a single module it is the
source file itself, so `beej open` returns the original file. With several
modules it starts with the line `#!मयूरपोटली १`, followed by one section per
module: a header line `@ NAME LINE-COUNT` (`*` for the entry) and then that many
lines.

Exit status: 0 success; 1 artifact refused; 2 usage error, compile error or
any other failure; `run` returns the status of the program (128 + signal number
if a signal ended it, 127 if it could not be started).

## Stored replay state

`--min-sequence N` compares against a number supplied by the caller.
`--state FILE` (in `beej open`, `beej verify` and the three `mayura` commands
that open an artifact) stores it instead: the file holds, for each artifact
name, the highest sequence that has been accepted, and an artifact with a lower
sequence is refused with PE5014. Create the file with `beej state FILE`.

- The artifact must be authenticated: encrypted and opened with its
  passphrase, or signed and opened with `--trust`. Otherwise anyone could
  write an arbitrary sequence, and the tool refuses with PE5011.
- Only version 3 carries a sequence. Versions 1 and 2 are refused when
  `--state` is given.
- The state file is read with `सञ्चय.गुप्तपठन` (owner-only, regular file, no
  symbolic link). A missing file is an error, not an empty state, so deleting
  it does not silently disable the check.
- The same sequence is accepted again; the check stops an older artifact, not
  a second use of the current one.

This is protection against an old artifact being delivered again. It is not
protection against the local user, who can edit or recreate the state file.
The update is atomic: the complete new state is written to an owner-only
temporary sibling file and renamed over the state file in one operation
(renameat2 on Linux, renameat on Darwin, MoveFileExW on Windows), so an
interrupted process leaves either the old state or the complete new one,
never an empty file. No directory fsync is performed, so durability across
a power loss is not claimed.

## Migrating older artifacts

```
beej migrate [--passphrase-file FILE] [--trust KEYFILE|PUBLIC-HEX] [--require-signature]
             [--lines | --block N] [--name NAME] [--sequence N]
             [--new-passphrase-file FILE] [--iterations N] [--key KEYFILE] INPUT OUTPUT
```

`migrate` opens a version 1, 2 or 3 artifact with the usual checks and seals its
payload again as version 3, without writing the payload to disk. The old
signature is not carried over; sign again with `--key`. An encrypted artifact is
migrated only when `--new-passphrase-file` is given, so encryption is never
dropped silently.

Artifacts written by `peacock build` contain the compiled JSON of the Python
pipeline, not source. `mayura` refuses them with PE5017, before and after
migration; the way to run such a program natively is `mayura build` from its
source. A version 1 or 2 artifact that contains source (`beej seal --legacy`)
is accepted by `mayura`.

## Formats

Versions 1 and 2 are the formats of `peacock/runtime/artifact.py`. The native
writer produces the same bytes for the same inputs; `tests/native/artifact.सूत्र`
compares against fixtures written by that Python code.

Version 3 is new and exists only in the native implementation and in the
independent reference generator `tests/fixtures/beej/generate.सूत्र` (a
seed-built native program sharing no code with the library). Integers are
little-endian.

```
header    8  "PEACOCK\x1a"
          2  version = 3
          2  flags: bit 0 encrypted, bit 1 signed; other bits must be zero
          4  manifest length
manifest  1  suite = 1
          1  record kind: 0 blocks, 1 lines
          2  reserved, must be zero
          4  PBKDF2 iterations (0 when not encrypted)
         16  salt
         16  file identifier
          8  sequence number
          8  total plaintext length
          4  record count
          2  name length, then the UTF-8 name
         32  key commitment (zero when not encrypted)
records   4  body length, then the body
             body = plaintext, or ciphertext followed by a 16-byte tag
digest   32  SHA-256 of every preceding byte
tail      6  "PKSIG3", 32-byte Ed25519 public key, 64-byte signature
             (present exactly when the signed flag is set)
```

Key schedule for an encrypted artifact:

```
master      = PBKDF2-HMAC-SHA256(passphrase, salt, iterations, 32 bytes)
prk         = HKDF-Extract(salt = file identifier, ikm = master)
record key  = HKDF-Expand(prk, "peacock-beej-v3 record encryption", 32)
commit key  = HKDF-Expand(prk, "peacock-beej-v3 key commitment", 32)
commitment  = HMAC-SHA256(commit key, header ‖ manifest without the commitment)
```

Record `i` of `n` is sealed with ChaCha20-Poly1305 under the record key with
nonce `00 00 00 00 ‖ u64(i)` and associated data
`SHA-256(header ‖ manifest) ‖ u64(i) ‖ u64(n) ‖ u32(plaintext length)`.
The salt and the file identifier are fresh random values for every artifact, so
a (key, nonce) pair is not reused across artifacts even with one passphrase.

The signature is Ed25519 over `"peacock-beej-v3 signature\x00" ‖ digest`.

What the reader checks, in this order: magic, version, flags, lengths and the
exact end of the file; the digest; the signature whenever one is present, then
the trust and signature-required rules; name and minimum sequence; the key
commitment (a wrong passphrase stops here, before any record is decrypted);
each record's tag; the total length. A record that fails is never returned.

What this buys compared with version 2:

| Property | v2 | v3 |
|---|---|---|
| Passphrase stretching | none (one HKDF) | PBKDF2, 600,000 iterations by default |
| Nonce | derived from the plaintext | random per-file key, counter per record |
| Wrong passphrase | detected by the tag of the whole payload | detected by the commitment before decryption |
| Records | one blob | independent records; reorder, drop, duplicate and cross-file splice are rejected |
| Name and sequence | not stored | stored and authenticated; rollback check on open |
| Signature | verified only when the caller asks | verified whenever present, domain-separated |

## Evidence

`tests/native/run.सूत्र` compiles and runs `tests/native/artifact.सूत्र`, an
end-to-end `beej` session and an end-to-end `mayura` session (build with local
modules, refusals, compile, run, stored replay state, migration). The test checks byte equality with the eight
fixtures, round trips with random salts, an empty payload and a 5000-byte
payload, and sixty rejections. For version 3 these include: a flipped bit in
a record, a tag, the suite, reserved, flags, sequence, name, salt, file
identifier and commitment fields (with the digest recomputed, as an attacker
would); truncation and trailing bytes; two records swapped; the last record
dropped and a record duplicated, with and without the count and total fields
adjusted; a record moved in from a second file sealed with the same
passphrase; wrong and missing passphrase; wrong trust key; unsigned artifact
where a signature is required; changed name; lower sequence.

The fixtures were written by the independent native generator
`tests/fixtures/beej/generate.सूत्र` (formerly the Python `reference.py`, whose
output it reproduces byte for byte). The test itself reads only the fixture files.

## Limits

- **No independent review** of the format or of the code.
- **Not constant-time as a whole**, and secret erasure is best effort.
  The secret comparisons that matter (`गूढलेख_समकालसमता` in AEAD tag
  verification, Ed25519 verification, keypair consistency and the .बीज
  integrity checks) are branchless XOR-accumulation over every byte — a
  dynamic timing check over 20,000 comparisons of 8 KiB inputs found no
  early-exit signal (equal 0.609 s vs differ-at-first-byte 0.608 s) — and
  the X25519 ladder uses the branchless conditional swap
  `गूढलेख_क्षेत्र_वरणम्`. Hash/compression internals are data-independent
  but cache and microarchitectural behaviour is unanalysed; see
  `research/native-security.md`.
- **An unsigned, unencrypted version 3 artifact is protected only by its
  digest.** Anyone can change it and recompute the digest. Use
  `--require-signature` with `--trust`, or encryption, when integrity matters.
- **The rollback check needs a reference value.** `--min-sequence` compares
  against a number the caller supplies; `--state FILE` stores the highest
  accepted sequence, with the limits listed under "Stored replay state".
- **Record lengths, the record count, the name and the sequence are visible**
  in an encrypted artifact. Only record contents are hidden.
- **The whole artifact is held in memory**; there is no streaming reader.
- **The Python reference does not read version 3**, and `peacock build` and
  `peacock run` still use their own Python implementation of versions 1 and 2.
  `mayura` is the native path; it does not execute the compiled JSON payload
  of those artifacts.
- **`mayura run` leaves a compiled executable on disk while the program runs**
  (owner-only, random name). If `mayura` is killed during the run the file
  stays. The executable contains machine code and the program's string
  constants, not the source text.
- **`mayura run` on Windows uses `CreateProcessW`** with the same empty
  environment and inherited streams as on Unix; the child exit code is the
  full Win32 code. Executed on the hosted Windows x86-64/ARM64 runners as
  part of run 51964388612 (all six targets green).
- **Memory clearing in `mayura` has not been measured.** It calls
  `प्रक्रिया.स्मृतिमार्जनम्` before starting the program and before exit; the
  residue scans in `research/native-security.md` cover `kunchika`, not `mayura`.
- **Small-order Ed25519 keys are refused** as signers and as trust roots; see
  `research/native-security.md`.
- A passphrase chosen by a person is only as strong as that person's choice;
  `beej passphrase` generates one with 256 random bits.
