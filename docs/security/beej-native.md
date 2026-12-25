# The native `.बीज` container and the `beej` tool

`bootstrap/portable/बीजकोश.सूत्र` reads and writes `.बीज` artifacts in PEACOCK
source on the native cryptography library `गूढलेख`. `tools/beej.सूत्र` is the
command-line front end. Neither needs Python, C or any external library at
build time or at run time.

**Status: experimental and not independently reviewed.** The limits at the end
of this page are part of the description, not a footnote.

## Building the tool

```sh
bash tools/native-compiler.sh build/sankalak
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

## Formats

Versions 1 and 2 are the formats of `peacock/runtime/artifact.py`. The native
writer produces the same bytes for the same inputs; `tests/native/artifact.सूत्र`
compares against fixtures written by that Python code.

Version 3 is new and exists only in the native implementation and in the
independent reference `tests/fixtures/beej/reference.py`. Integers are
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

`tests/native/run.sh` compiles and runs `tests/native/artifact.सूत्र` and an
end-to-end `beej` session. The test checks byte equality with the eight
fixtures, round trips with random salts, an empty payload and a 5000-byte
payload, and sixty rejections. For version 3 these include: a flipped bit in
a record, a tag, the suite, reserved, flags, sequence, name, salt, file
identifier and commitment fields (with the digest recomputed, as an attacker
would); truncation and trailing bytes; two records swapped; the last record
dropped and a record duplicated, with and without the count and total fields
adjusted; a record moved in from a second file sealed with the same
passphrase; wrong and missing passphrase; wrong trust key; unsigned artifact
where a signature is required; changed name; lower sequence.

The fixtures were written by `tests/fixtures/beej/reference.py`, which uses the
Python reference implementation. The test itself reads only the fixture files.

## Limits

- **No independent review** of the format or of the code.
- **Not constant-time**, and secret erasure is best effort; see
  `research/native-security.md`.
- **An unsigned, unencrypted version 3 artifact is protected only by its
  digest.** Anyone can change it and recompute the digest. Use
  `--require-signature` with `--trust`, or encryption, when integrity matters.
- **The rollback check is only as good as the number you pass.**
  `--min-sequence` compares against a value the caller supplies; the tool keeps
  no record of the highest sequence it has seen.
- **Record lengths, the record count, the name and the sequence are visible**
  in an encrypted artifact. Only record contents are hidden.
- **The whole artifact is held in memory**; there is no streaming reader.
- **The Python reference does not read version 3**, and `peacock build` and
  `peacock run` still use their own Python implementation of versions 1 and 2.
  The native compiler does not yet produce or execute `.बीज` files itself; the
  container carries bytes, not a native program format.
- A passphrase chosen by a person is only as strong as that person's choice;
  `beej passphrase` generates one with 256 random bits.
