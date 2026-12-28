# सङ्कलक: self-hosted native compiler

The integration suite (Python-era tests retired in slice 22; their checks now live in the native suite) checks compiler reproduction, output files and VM parity. The separate C bootstrap now supports the portable library’s computation checks and rounding operations, but still denies arbitrary byte-file paths.

`सङ्कलक/` compiles `.सूत्र` programs straight to static Linux executables (x86-64 by default; AArch64 with `--target linux-aarch64`, alias `linux-arm64`). The compiler and its runtime (memory manager, strings, lists, records, formatting, math, traps, files and a loopback server) are written in PEACOCK. The binaries use no C, libc, assembler or dynamic loader, and the compiler rebuilds itself byte for byte.

The default target `linux-x86_64` is the verified self-hosting and native-execution target (byte-for-byte compiler reproduction). For `linux-aarch64` the compiler emits native ELF64 AArch64 binaries; binary inspection confirms the machine type. Historical Qiling 1.4.6 runs of an earlier build passed 24 examples, but those results predate the current source and are not current execution evidence. A later Qiling 1.4.6 hello probe did not complete because its approximately 12 GiB anonymous mapping exceeded Unicorn memory support; current AArch64 execution remains unverified. Other `--target` names are accepted but are not part of the verified native-execution set.

This is a third native path. The [direct PKB backend](direct.md) covers a smaller language profile and its compiler runs on the C VM. The [C AOT backend](native.md) emits C.

## Build

```sh
gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > build/seed && chmod +x build/seed
build/seed tools/native-compiler.सूत्र -o build/native-compiler
build/native-compiler build/sankalak
build/sankalak/sankalak examples/hello.सूत्र -o hello && ./hello
```

The build starts from a checked-in native seed, `bootstrap/native/sankalak-linux-x86_64.gz`, and needs only gzip (to extract the seed) and coreutils (pwd/env/chmod bridges). No C compiler or Python is used. `--c-seed` starts from `bootstrap/seed.c` with a C compiler instead and must end in the same bytes; `--from SANKALAK` starts from any earlier build. The builder stops unless stage 1 reproduces itself and stage 2 equals stage 3.

The seed is the bare fixed point of `सङ्कलक/`: the compiler without the standard library, compiled by itself until the output stops changing (624,292 bytes; 127,261 compressed). `tools/native-compiler.सूत्र` (seed-built) reports whether the checked-in seed still equals that fixed point, and CI builds with `--require-current-seed`, which fails if it does not. After changing a compiler source, refresh the seed and commit it:

```sh
gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > /tmp/seed-bin && chmod +x /tmp/seed-bin
/tmp/seed-bin tools/regenerate-seed.सूत्र -o /tmp/regenerate-seed
/tmp/regenerate-seed /tmp/seed            # from the current seed
/tmp/regenerate-seed /tmp/seed --c-seed   # from bootstrap/seed.c and a C compiler; no earlier PEACOCK binary involved
```

Both commands must write the same seed. The second derives it from C and PEACOCK source alone, which is how to check that the binary contains nothing the sources do not. A compiler source may use a language feature only after a seed that understands the feature has been committed.

To rebuild by hand:

```sh
cd सङ्कलक
../build/sankalak/sankalak --library ../bootstrap/library.inc --library ../bootstrap/grammar.inc --runtime ./ आदेशः.सूत्र -o sankalak-next
```

The compiler carries its own runtime modules (`आधार*.सूत्र`). `--runtime DIR/` reads them from a directory instead. Use it when you change them, otherwise the old text is linked.

Usage: `sankalak [--check] [--catalog] [--library BUNDLE.inc]... [--runtime DIR/] ENTRY.सूत्र [-o OUTPUT]`. `--catalog` (आदेशसूची) prints the native अङ्क/तर्क families — source prefix, index range and result type — one per line; `tests/integration/test_native_catalog.py` cross-checks that table against `peacock.math.catalog`. Local modules are found beside the entry file, then in `peacock_modules/`. The standard library is built in. As with the C VM, compiled programs accept `--output FILE` (निर्गम), `--frames PREFIX` (चित्रावली), `--click X,Y` (स्पर्श) and `--listen` (श्रवणम्).

Only functions reachable from `मुख्य` are emitted, with their string data. On a 2-core x86-64 machine the compiler compiles itself in about 0.4 s using 125 MiB, and `hello.सूत्र` compiles in about 50 ms to a 10 KB binary.

## Runtime behaviour

- Memory is managed by a conservative mark-sweep collector. The heap is capped at half of physical memory (at least 256 MiB); running out fails with `PE4003`.
- Calls use a 64 MiB stack, about two million frames of a small recursive function; the Python VM allows 128 by default. Overflow fails with `PE4003`. There is no step limit.
- `गृह्ण` catches the same faults as the Python runtime (overflow, division by zero, bad index, math domain, failed assertion, I/O errors and `क्षिप`), with the same message text. Resource limits (`PE4003`) cannot be caught. `अन्ते` runs on every way out of its block.
- An uncaught fault prints `PE####: message` to stderr and exits with status 3. There is no stack trace.
- On random inputs, the `गणित` functions and float `**` were within 0.81 ulp of the exact value, except `द्विस्पर्शज्या` (`atan2`, 1.35 ulp). Results can differ from glibc in the last digit. Domain and range faults have the same codes and messages as the Python runtime.
- `विह्वल` cannot be caught and does not run `अन्ते`; like a failed native call it prints `PE4011: message` and exits with status 3.
- **Opt-in run-time capability sandbox.** `अधिकार` is checked at compile time. At run time, compiled binaries remain unrestricted by default for compatibility, and enforce least-privilege grants when passed `--sandbox` (`नियन्त्रित`), `--grant CAPS` (`अनुज्ञा`; comma-separated `सञ्चय`, `गणना`, `दृश्य`, `सञ्जाल` or English equivalents) or `--root DIR` (`मूलपथ`). Unauthorised capability calls trap with `PE4001`; path traversal and symlink escapes outside `--root` (checked via `getcwd` and `readlink`) trap with `PE4002`; unknown grants or missing roots trap with `PE5002`. `सञ्चय`, `दृश्य` frame/touch output, `सञ्जाल` loopback calls and compute-gated `तन्त्रजाल` training/evaluation/convolution calls call into the guard (`आधार_अनुमतिपरीक्षा` / `आधार_पथसुरक्षा`). Embedded `:table` reads are unaffected. The loopback server also binds to 127.0.0.1 only and still requires `--listen`. This is best-effort userspace confinement (not seccomp/landlock).

## Differences from the other implementations

| Behaviour | सङ्कलक | Python | C VM |
|---|---|---|---|
| Nested block redeclares an outer name | error | allowed | error |
| `यत्न` catches runtime faults (bad index, `% ०`) | yes | yes | no |
| `अन्ते` | yes | yes | no |
| `मुद्रय` of a non-text value | error | allowed | error |
| ASCII digits or Latin names in source (`12`, `add`) | error | allowed unless `--strict-source` | error |
| `;` between fields, `१_०००`, `\'` | yes | yes | no |
| Trailing commas, `;` after `प्रकरण`, empty `;` (not in the specification grammar) | error | allowed | error |
| `प्रति` over the characters of a string | yes | error | yes |
| Function values (`कार्य(पूर्णाङ्क) -> पूर्णाङ्क`) | yes | yes | no |
| Named arguments, `*=` `/=` `%=`, `**`, bare `{ }`, `अधिकार क, ख;` | yes | yes | no |
| Reserved words used as names | error | error | allowed |

## Not supported yet

- All 174 original catalogued native functions in the Python catalog now have native implementations in compiled programs when bundled with `bootstrap/library.inc` and `bootstrap/grammar.inc` (all 9 remaining `tensor`/`nn` gaps are closed below). The 1,153 expanded `अङ्क`/`तर्क` commands are **native** (see [the families](#expanded-अङ्कतर्क-families-native)); the 2,185-entry math symbol registry remains Python-authoritative, with native PEACOCK JSON emission checked byte-for-byte against it; see [mathematics](mathematics.md#symbol-registry-and-expanded-commands-0160-python-reference).
- Some signatures still differ from Python, following the C backend or portable types: `colour.oklch`, `graphics.save`, `server.respond`, `nn.parameter`, `nn.max_abs_diff`, `scene3d.rotate` and `scene3d.material` take different arguments, and `ui.next_event` needs `अधिकार दृश्य`. `nn.save`/`nn.load` serialize dense sequential models (`.ज्ञान` v1 binary with IEEE-754 float32 payload and pure-PEACOCK SHA-256 integrity check), and `nn.conv2d` operates on 4-D `चतुरायाम` (NCHW/OIHW) tensors without optional bias/autograd.
- Some natives require arguments that are optional in Python.
- `उपयोग` with a dotted path or a `रूपेण` alias.
- The `\0` and `\u{…}` string escapes. Exponents and `0x`/`0b`/`0o` literals are also rejected, as in `--strict-source`.
- `आयाम<…>` type annotations outside `प्रतिमान`, and arithmetic operators on tensors (`अ + अ`, `अ * २.०`).
- `प्रतिमान` and `अभ्यास` must follow the layout of the examples: the same sections and options in the same order, without `,` or `;` between them.
- `अन्तर्भूत` and `सूचकाङ्क` on a list of lists or records fail at run time with `PE4006`; Python compares them by value.
- `प्रक्रिया.खण्डम्` and `प्रक्रिया.स्थापनम्` are VM internals, so `bootstrap/control.सूत्र` does not compile.
- Without debug information. The current verified native-execution target is Linux x86-64 (default). Linux AArch64 (`--target linux-aarch64`) has cross-build/header evidence, but its earlier emulation results do not verify the current source; Windows, macOS, and Linux AArch64 execution remain unverified here.

## Ordinary library coverage

All 174 original catalogued native functions now have PEACOCK implementations in `bootstrap/portable/*.सूत्र`, bundled through `bootstrap/library.inc`. This is the complete सङ्कलक portable catalog; the 1,153 expanded commands are native compiler features rather than library code, and the 2,185-entry symbol registry remains Python-authoritative, with a separate native JSON parity CLI (see above).

- `भिन्नाङ्क`: exact arbitrary-precision rational construction, parsing, arithmetic, comparison, powers, and greedy unit-fraction expansion. Its native regression is `tests/native/fractions.सूत्र` and also runs on the reference and C VMs.
- `सङ्ख्यमात्रिका`: experimental flat N-dimensional tensors with right-aligned broadcasting for supported elementwise binary operations, rank-two matrix multiplication, stable softmax/cross-entropy, MSE, unary operations, and reverse-mode gradients for those operations. It is PEACOCK source in `bootstrap/portable/सङ्ख्यमात्रिका.सूत्र`; its native regression is `tests/native/tensor.सूत्र`. General dtypes, batched/general matrix operations, layer/model parity, optimizer checkpoints, and full Python tensor parity remain open; see [the implementation ledger](../research/native-tensor.md).
- `गूढलेख`: PEACOCK-source cryptography on the native bitwise operators — SHA-256, SHA-512, HMAC-SHA-256, HKDF, PBKDF2-HMAC-SHA-256, ChaCha20, Poly1305, ChaCha20-Poly1305 AEAD, X25519, Ed25519, hex/UTF-8 helpers and `peacock-ed25519-v1` keyfiles. Native-only (it uses the bitwise words below). `tests/native/cryptography.सूत्र` holds 95 known answers and fault cases; `tools/kunchika.सूत्र` is the signing tool built on it. Known-answer verification only: no independent review and no constant-time claim; see [the security ledger](../research/native-security.md).
- `बीजकोश`: the native `.बीज` container on `गूढलेख` — versions 1 and 2 byte-identical with the Python writer, and the record-based version 3. See [security/beej-native.md](security/beej-native.md).
- `रक्षासङ्केत`: the earlier names for SHA-256, HMAC-SHA256, HKDF-Extract and HKDF-Expand, kept as calls into `गूढलेख`. New code should import `गूढलेख`. `tests/native/security.सूत्र` covers FIPS multi-block SHA-256, RFC 4231 HMAC cases 1 and 6, all RFC 5869 HKDF vectors, and invalid byte/length/key inputs through these names. Native-only since it now needs the bitwise words. Known-answer verification, not an independent review; see [the security ledger](../research/native-security.md).
- `अष्टकक्रम`: binary serialization and memory operations over byte lists. See [language/serialization.md](language/serialization.md).
- Global `आयामीकरण` (`tensor`): `सङ्कलक` now auto-loads `तन्त्रजाल` (from the embedded library) when source tokens call `आयामीकरण` without importing `तन्त्रजाल` or `गणनयन्त्र`, supporting both 2-D `मात्रिका` and 4-D `चतुरायाम` literals.
- `तन्त्रजाल` (general `nn` natives): `दत्तरचना` (`nn.dataset`), `अभ्यासय` (`nn.train` with `अन्तरएन्ट्रॉपी`/`माध्यवर्गदोष` and `आदम`/`यादृच्छिकअवरोह`, finite loss/grad guards and seeded shuffling), `शुद्धता` (`nn.accuracy`), generalized `दोष` (`nn.loss` with optional objective defaulting to `अन्तरएन्ट्रॉपी`), `पूर्वानुमान` (`nn.predict`), `संवहनद्विक` (`nn.conv2d` over 4-D NCHW/OIHW `चतुरायाम` with optional stride/padding), `रक्ष` (`nn.save`) and `आहारय` (`nn.load`). Model save/load implements the exact `.ज्ञान` v1 binary format (magic `PEACOCKM`, uint16 version, uint32 header len, canonical JSON header, little-endian IEEE-754 float32 payload, and a pure-PEACOCK SHA-256 digest) on top of sandboxed binary byte-list I/O (`सञ्चय.अष्टकपठन`/`सञ्चय.अष्टकलेखन`), verified bi-directionally with Python `peacock.intelligence.serialization`. Earlier additions `अन्तरएन्ट्रॉपी` and `समाधाय` remain.
- Stateful training adds `तन्त्रजाल_प्रशिक्षण_आरम्भ`, `तन्त्रजाल_प्रशिक्षण_चालु`, `तन्त्रजाल_प्रशिक्षण_रक्ष`, and `तन्त्रजाल_प्रशिक्षण_आहारय`. The companion `.state` sidecar stores exact binary64 weights, optimizer moments/correction factors, counters, RNG and shuffle state with dataset/model hashes. `tests/native/resume.सूत्र` proves exact Adam and SGD 2+4 versus uninterrupted six-epoch continuation, including all six caller-visible losses, weights, optimizer moments/correction factors, counters, RNG and shuffle order; it also checks legacy v1 loading and rejection of wrong-binding, tampered, truncated, and malformed sidecars. Its SHA-256 is unkeyed integrity protection, not keyed authentication; see `research/native-neural.md` for the boundary.
- `रङ्ग`: all twelve missing colour operations (`srgb`, `oklab`, `mix`, `lighten`, `darken`, `rotate_hue`, `complement`, `luminance`, `contrast`, `palette`, `adapt`, `tone_map`). Compiled output matches the Python reference for the tested inputs.
- `चित्र`: `शुद्धय` (`clear`), `रेखा` (`line`) and `प्रभा` (`glow`). The portable canvas stores 8-bit sRGB pixels, so lines and glows composite linear-light contributions from that rounded buffer; tests compare the resulting channels within 2/255 of the Python canvas.
- `गणनयन्त्र`: `पश्चात्तन्त्राणि` (`backends`, CPU model), `गुणय` (`multiply`) and `धनाङ्क` (`relu`) over the 2-D `सूची<सूची<दशमलव>>` matrices of compiled programs. Their signatures follow the C backend rather than Python tensor objects.
- `तन्त्रजाल`: `अन्तरएन्ट्रॉपी` (`cross_entropy`) and `समाधाय` (`solve`, LU with partial pivoting and matrix right-hand sides). Their numeric outputs match `training.cross_entropy_loss` and `linalg.solve` for the tested dense inputs. (The 8 general `nn` natives are detailed above.)
- `अभिकर्तृ`: `तथ्यावली` (`facts`), with explicit fact-presence tracking (`[]` before `अभिकर्तृ.तथ्य`, `[name=value]` after).
- `दृश्य`: `सम्पर्क` (`link`), `जालक` (`grid`), `परिसीमा` (`bounds`), `एचटीएमएलपाठ्य` (`to_html`), `घटनाप्रेषय` (`post_event`), `घटनासंख्या` (`pending_events`), `सक्रियतास्थापय` (`set_enabled`) and `अवधान` (`focus`). Events carry the Python `UIEvent` field order; hit testing, bubbling, disabled subtrees and focus resolve as in the Python reference.
- `व्याकरण`: `नियमप्रयोग` (`rule_apply`) ports `sutra_engine.apply_rules`, including numeric sapāda/tripādī ordering, executable-rule effects, non-executable notes and exact conflict strings. With the earlier eleven functions, all twelve व्याकरण natives documented in [the grammar guide](language/vyakarana.md) now run as native PEACOCK code in `bootstrap/portable/व्याकरण.सूत्र`. They read the existing embedded tables; `अधिकारविवरण` also reads the `अधिकारकोशः` table generated by `tools/embed_grammar.सूत्र`. Named arguments to these module functions work in सङ्कलक and the Python VM; the C VM's bootstrap compiler (`bootstrap/compiler.सूत्र`) does not accept named arguments for module functions.

## Expanded अङ्क/तर्क families (native)

The 1,153 expanded commands are resolved by the compiler itself, so compiled
programs use them without Python, an interpreter or a library bundle. The name
carries the index in Devanagari digits (`अङ्क.अभाज्य_२५`, `तर्क.सत्यत्रिक_१७०`);
`अर्थ` parses the suffix, range-checks it and fixes the result type, and
`उत्पादक` pushes the index as a compile-time constant before calling a PEACOCK
runtime function in `आधारगणितम्.सूत्र`. `उपयोग अङ्क;` / `उपयोग तर्क;` are
accepted as built-in namespaces (`सं_अन्तर्निहितम्`), so a portable program keeps
its import lines.

| Family | Source name | Runtime (PEACOCK) | Range | Result |
|---|---|---|---|---|
| primes | `अङ्क.अभाज्य_क` | `आधार_अभाज्य` (trial division) | 1..300 | `पूर्णाङ्क` |
| factorials | `अङ्क.क्रमगुणन_क` | `आधार_क्रमगुणन` (decimal digit list) | 2..150 | `अक्षरमाला` |
| unit fractions | `अङ्क.भिन्नाङ्क_क` | `आधार_भिन्नाङ्क` | 2..200 | `दशमलव` |
| radicals | `अङ्क.अङ्कमूल_क` | `आधार_अङ्कमूल` | 2..250 | `दशमलव` |
| ternary truth functions | `तर्क.सत्यत्रिक_स` | `आधार_सत्यत्रिक` | 0..255 | `सत्यता` |

Diagnostics are compile-time (`PE4020`): an out-of-range index reports the
family limit (`अङ्क.अभाज्य सीमा १..३००`), a member without a `_सङ्ख्या` suffix
reports `उपसर्ग_सङ्ख्या अपेक्षिता`, an unknown member reports
`अज्ञातविधिः`, a wrong argument count reports `तर्कसङ्ख्या न मिलति`, and a
non-`सत्यता` truth argument reports `अपेक्षितः सत्यता`.

The compiler publishes the same table itself: `sankalak --catalog` prints
`अङ्क.अभाज्य १ ३०० पूर्णाङ्क`, `अङ्क.क्रमगुणन २ १५० अक्षरमाला`,
`अङ्क.भिन्नाङ्क २ २०० दशमलव`, `अङ्क.अङ्कमूल २ २५० दशमलव` and
`तर्क.सत्यत्रिक ० २५५ सत्यता`, and the test suite checks that table against the
Python registry's own family bounds and result types.

**Signature difference.** `अङ्क.क्रमगुणन_क` returns the exact decimal digits as
`अक्षरमाला`, not an arbitrary-precision integer: the native value
representation is 64-bit, and 21! already overflows it. Printed output is
identical to the Python reference (`मुद्रय(अङ्क.क्रमगुणन_२५())` prints
`15511210043330985984000000`), but arithmetic on the result needs the
`महासङ्ख्या` text functions. Every other member of the five families returns a
value bit-identical to the Python reference.

## Historical verification and current fixed point

The current source increment's local fixed-point rebuild is **4,956,596 bytes**, SHA-256 `8f3d643c3f7279bcadad4eb691039a23eef414fd0390d4fc54bd9cb47d9172e7`; native registry JSON parity, neural training/checkpoint reload, binary64 exact resume, exact-rational, forward/reverse tensor, transformer-block training, atomic replay-state rename, and security regressions pass. Native-seed and C-seed routes produce byte-identical compilers ; the checked-in seed was regenerated from these sources and is their bare fixed point. General dense construction, three-class Adam and SGD/MSE training, activation-aware checkpoint reload, and exact stateful resume are recorded in `research/native-neural.md`. Six target compilers were cross-built and header-inspected, and the full native suite was executed on all six hosted targets (run 51967478851 at `716cafc`; macos-arm64 succeeded on attempt 3 after two no-runner cancellations). The earlier development measurements below are retained as historical evidence.

`python3 -m unittest tests.integration.test_sankalak` builds the compiler from the seed and checks the fixed point, the static ELF layout, behaviour against the C VM and the Python implementation, garbage collection, traps and math precision. All 24 top-level examples compile. With their output files, 23 match the C VM byte for byte; `spiral` differs only in the 14th digit of its final loss. `website/site.सूत्र` writes byte-identical pages to the Python implementation.

`python3 -m unittest tests.integration.test_native_catalog` covers the expanded
families: one generated program calls all 1,153 commands and every printed value
is compared with `peacock.math.catalog.expected_value`; range, name, arity and
type diagnostics are checked per family; `examples/math/अङ्कपरिवार.सूत्र` is
compiled natively and its output must equal the Python reference output
byte for byte. On the machine used for this increment the full sweep compiles in
about 0.1 s and runs in a few milliseconds, and the compiler's own fixed point is
2,681,448 bytes (stage2 == stage3). The reproducible evidence for this
increment is recorded in [the 2026-12-24 development report](reports/2026-12-24-native-catalog.md).

## Bitwise operators, random bytes and secret files (native compiler only)

These exist in `सङ्कलक` and not yet in the Python reference or the C VM.

| Word | Meaning | Notes |
|---|---|---|
| `अ उभय ब` | bitwise and | |
| `अ अन्यतर ब` | bitwise or | |
| `अ विषम ब` | bitwise exclusive or | |
| `अ वामगति न` | shift left | bits shifted out are lost; no overflow fault |
| `अ दक्षिणगति न` | shift right | arithmetic: the sign bit is copied in |
| `व्यत्यय अ` | bitwise not | unary |

Both operands must be `पूर्णाङ्क` (64-bit two's complement). A shift count outside 0..63 raises PE4002, which `यत्न`/`गृह्ण` can catch. The six words are reserved and cannot be used as names.

Precedence, lowest to highest: `वा`, `तथा`, comparisons, `..`, `अन्यतर`, `विषम`, `उभय`, shifts, `+ -`, `* / %`, unary (`-`, `न`, `व्यत्यय`), `**`. Unlike C, a comparison binds looser than a bitwise operator, so `क उभय ३ == २` means `(क उभय ३) == २`.

`सङ्कलक` also has six modular words (`चक्रयोग`, `चक्रान्तर`, `चक्रगुण` for arithmetic modulo 2⁶⁴; `शून्यगति` for the logical shift; `वामावर्त` and `दक्षिणावर्त` for rotation), base-16 literals `०ष…` and base-2 literals `०द…`, and the library `सूक्ष्माङ्क`. The full specification is in [language/integers.md](language/integers.md).

`प्रक्रिया.यादृच्छिकाष्टकाः(n)` returns `n` bytes (0..65536) from the operating system as `सूची<पूर्णाङ्क>`: `getrandom` on Linux, `/dev/urandom` on macOS, `BCryptGenRandom` on Windows. There is no fallback: if the source fails the call raises PE5002.

`सञ्चय.गुप्तलेखन(पथः, अष्टकाः)` needs `अधिकार सञ्चय`. It creates the file with `O_CREAT|O_EXCL|O_NOFOLLOW` and mode 0600 and raises PE5002 if the file exists. On Windows the file is created with `CREATE_NEW` and a protected DACL whose only entry grants the owner full access.

`सञ्चय.गुप्तपठन(पथः)` needs `अधिकार सञ्चय` and returns the bytes of a secret file. It raises PE5013 for a symbolic link, a file that is not a regular file, a file owned by another user, or a file that anyone other than the owner can access (any group or other mode bit on POSIX; any DACL other than the one above on Windows).

`प्रक्रिया.स्मृतिमार्जनम्()` takes no argument and returns nothing. It runs a garbage collection and then writes zeros over every free heap cell, every free heap page, the unused tail of large objects, and the 256 KiB of the program stack below the caller. Use it after working with secrets: strings and intermediate lists that held key material cannot be zeroed by the program once they are unreachable, and this call clears them. It does not touch live objects, the frames of the callers, or processor registers; a secret that is still referenced stays in memory. `tools/kunchika.सूत्र` and `tools/beej.सूत्र` call it before they exit. The measured effect is in [research/native-security.md](../research/native-security.md).

`यन्त्र.लक्ष्यम्()` returns the target the program was compiled for: 0 linux-x86_64, 1 linux-aarch64, 2 windows-x86_64, 3 windows-arm64, 4 macos-x86_64, 5 macos-arm64.

```sh
build/sankalak/sankalak tools/kunchika.सूत्र -o kunchika
./kunchika keygen my.key              # owner-only keyfile, never overwritten
./kunchika sign my.key release.zip    # prints a 128-digit hex signature
./kunchika verify my.key release.zip SIGNATURE   # exit 0 valid, 1 invalid, 2 error

build/sankalak/sankalak tools/beej.सूत्र -o beej
./beej passphrase my.pass             # owner-only passphrase file, never overwritten
./beej seal --lines --name app.सूत्र --sequence 1 --passphrase-file my.pass --key my.key app.सूत्र app.बीज
./beej verify --passphrase-file my.pass --trust my.key --require-signature app.बीज
```

The `.बीज` container format, every `beej` option and the limits are in [security/beej-native.md](security/beej-native.md).

## Process start, private executables and the protected-source driver (native compiler only)

`प्रक्रिया.धावनम्(पथः, तर्काः)` starts the executable at `पथः` with the argument list `तर्काः` (the path itself becomes `argv[0]`), waits for it and returns its exit status: 0 to 255 for a normal exit, 128 plus the signal number if a signal ended it, 127 if the file could not be executed. The child gets an empty environment and inherits the standard streams. Buffered output is flushed before the child starts. It is implemented with `fork`/`clone`, `execve` and `wait4` on Linux and macOS, x86-64 and AArch64, and with `CreateProcessW`/`WaitForSingleObject`/`GetExitCodeProcess` on the Windows targets (abstract calls 317/319/320/321; the runtime builds the MSVC-quoted command line and retries extensionless names with a `.exe` suffix, mirroring Windows convention; the full 32-bit exit code is returned there). It is refused inside the sandbox (PE4001).

`सञ्चय.गुप्तनिष्पाद्यलेखन(पथः, अष्टकाः)` is `सञ्चय.गुप्तलेखन` with mode 0700: a new file only, no symbolic link followed, executable by the owner alone. `सञ्चय.लोपः(पथः)` removes a file and raises PE5002 if that fails. Both need `अधिकार सञ्चय`.

The compiler's command line now lives in `सङ्कलक/चालकः.सूत्र` as the function `आदेश_धावनम्`; `आदेशः.सूत्र` is a ten-line entry that calls it. The same function can compile from source held in memory and return the executable's bytes instead of writing them. `सङ्कलक/मयूरः.सूत्र` uses that to build, verify, compile and run sealed source; see [security/beej-native.md](security/beej-native.md). `tools/native-compiler.सूत्र` writes `mayura` next to `sankalak`. `यन्त्र.लक्ष्यम्()` (0 to 5: the target the running executable was compiled for, in the order of the target list above) may be called from any module; `mayura` uses it to compile for its own target by default, whereas `sankalak` without `--target` always produces linux-x86_64. On the two Windows targets the directory of the entry file is found by splitting at `/` or `\`.

Test: `tests/native/process.सूत्र` starts itself as a child 24 times and checks arguments (including an empty one and one with a space), exit statuses, a missing executable, the owner-only copy, the refusal to overwrite, and removal.
