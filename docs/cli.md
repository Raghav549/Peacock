# CLI reference

`python -m peacock version` reports the reference package and language separately. The native preview tool (`sankalak tools/preview.सूत्र --library bootstrap/library.inc -o preview`, then `./preview`) prints the release tag from `pyproject.toml`: `preview = 0` produces the stable `v<version>` tag, while positive values produce preview tags. It requires a source checkout.

For a Python-free build on Windows run `./bootstrap/build.ps1 -Rebuild -Source examples/tour.सूत्र` from the repository root. The resulting peacockc reads source from stdin and writes C to stdout. The subcommands below belong to the Python CLI.

Entry point: `./bin/peacock` (POSIX) or `bin/peacock.cmd` (Windows). The Python
bootstrap requires 3.11+ and no packages.

```
peacock <command> [options]
```

| Command | Purpose |
|---|---|
| `version` | versions, extension, implementation status |
| `check <file.सूत्र>` | full pipeline; `--json`, `--no-opt`, `--quiet`, `--strict-source`, experimental `--semantic-shadow` |
| `run <file.सूत्र\|file.बीज>` | compile if needed, execute; grants/root/budgets, `--strict-source`, frame/UI hosts and optional host-configured LLM provider |
| `build <file.सूत्र> [-o file.बीज]` | verified image + SHA-256; optional experimental `--semantic-shadow`, `--strict-source` |
| `fmt <file.सूत्र>` | deterministic formatting; `--check` exits non-zero when reformatting is needed |
| `lint <file.सूत्र>` | `check` + `fmt --check`; `--json`, `--strict-source` |
| `native <file.सूत्र> -o BIN` | compile the documented AOT subset to an executable or `--library` shared library; `--cc`, `--keep-c`, `--max-steps`, `--no-opt` |
| `disasm <file>` | human-readable instructions, models, training declarations |
| `audit <file.सूत्र>` | static capability report; `--json` |
| `tokens <file.सूत्र>` | token dump (debug) |
| `ast <file.सूत्र>` | AST dump (debug) |
| `व्याकरण <operation>` | offline sūtra lookup/search, pratyāhāra, sandhi, literature and coverage |
| `bench` | reproducible benchmark suite; `--json PATH`, `--quick` |
| `fuzz` | deterministic fuzzers; `--iterations`, `--seed`, `--json` |
| `test` | run the unittest suite; `-p PATTERN`, `--quiet` |
| `package [DIR]` | validate sources and emit deterministic manifest; `--out DIR`, `--json` |
| `install PKG` | install local package into `peacock_modules/`; `--project-dir DIR`, `--as NAME` |
| `update [PKG]` | re-verify or re-install packages |
| `debug <file>` | detailed diagnostics; `--show-ir`, `--show-bytecode` |
| `train <file>` | run training (grant गणना by default) |
| `infer <file>` | run inference |
| `agent [file]` | list or run agents |
| `scene [file]` | list or run 3D scenes |
| `colour [value]` | colour parsing and conversion |
| `keygen KEYFILE` | create a local Ed25519 signing keyfile (mode 0600) |
| `new <name>` | scaffold a project |
| `init [dir]` | initialise a project in place |
| `doc <file.सूत्र>` | generate Markdown API documentation |

## Sanskrit grammar operations

```bash
./bin/peacock व्याकरण सूत्र 1.1.1
./bin/peacock व्याकरण अन्वेषय गुण --अवधि 5
./bin/peacock व्याकरण प्रत्याहार अच्
./bin/peacock व्याकरण संधि राम इन्द्रः
./bin/peacock व्याकरण साहित्य
./bin/peacock व्याकरण आच्छादन
```

These operations use the installed offline corpus and need no capability grant.
Unknown sūtras, invalid pratyāhāras and unsupported sandhi boundaries produce a
controlled error, not a guessed form. Coverage reports 3,983 sūtra texts and the
separate executable-rule count; see [language/vyakarana.md](language/vyakarana.md).

## Semantic shadow checks (experimental)

`check --semantic-shadow` keeps the Python analyser authoritative and then runs
AST-derived checks through `selfhost/type_model.सूत्र` in the PEACOCK VM. It
covers the currently migrated type relations, expression result rules, local
scope/name probes, declarations/assignments, user-function signatures/calls,
conditions and returns. The JSON stats include `selfhost_type_cases`,
`selfhost_semantic_cases`, `selfhost_builtin_cases` and shadow time. A disagreement
is an internal compiler error; the flag does not change ordinary compilation
acceptance or diagnostics. `build` also accepts the flag to require the same
shadow pass before emitting `.बीज`.

This remains experimental: field/method semantics, native overloads,
model/training checks, diagnostics, IR, bytecode and VM are not migrated.

## Strict Sanskrit source mode

`check`, `run`, `build` and `lint` accept `--strict-source`, which requires
the executable source to be Devanagari throughout:

* identifiers use letters and combining marks from Devanagari and Devanagari Extended, Devanagari digits and underscore. Other scripts’ marks and variation selectors are rejected
  (PE1101; withdrawn English words still report PE1007 with their Sanskrit
  replacement);
* numeric literals use Devanagari digits only — radix prefixes
  (`0x`/`0b`/`0o`) and exponent markers (`e`/`E`) are unavailable (PE1104);
* identifier input must be NFC (PE1105; the default mode normalises
  silently);
* identifiers may not mix scripts (PE1103) or use scripts outside
  Devanagari/Latin (PE1102) — these two rules apply in **every** mode.

String literals (text, URLs, enum values, FFI names), comments and ASCII
operators are defined escapes and may contain any Unicode. Imported files
inherit strict mode from their importer. The default mode keeps Latin
identifiers and ASCII digits for bootstrap compatibility.

```bash
./bin/peacock check --strict-source app.सूत्र
./bin/peacock run --strict-source app.सूत्र --grant गणना
# PE1101: error: identifier 'foo' violates strict source mode
```

See [SPECIFICATION §2.4–2.5](../SPECIFICATION.md) for the full rules.

## Signed and encrypted artifacts (experimental)

Create a local Ed25519 keyfile once, then sign builds with it and verify them
at run time against the public key:

```bash
./bin/peacock keygen signing.json            # mode 0600, never committed
./bin/peacock build app.सूत्र --sign signing.json
# built app.बीज (724 bytes)
# sha256 <file fingerprint>
# signed keyid b6f052ee8bc32881
./bin/peacock run app.बीज --trust-root signing.json
# Hello from PEACOCK
```

`run --trust-root` rejects unsigned artifacts (PE5011) and artifacts signed
by any other key (PE5011); a corrupt signature or keyid is PE5010. Plain
builds are unchanged: format v1 artifacts keep their exact bytes and the
trust flag is opt-in.

Encrypt the payload with a passphrase supplied through an environment
variable (never on the command line):

```bash
export PEACOCK_PASSPHRASE='correct horse battery staple'
./bin/peacock build app.सूत्र --encrypt --passphrase-env PEACOCK_PASSPHRASE
./bin/peacock run app.बीज --passphrase-env PEACOCK_PASSPHRASE
```

A missing or wrong passphrase is PE5012 (exit 3). Signing and encryption
combine (`--sign` + `--encrypt`); decryption happens before signature
verification. The primitives (ChaCha20-Poly1305, Ed25519, HKDF-SHA256) are
validated against RFC 8439/8032/5869 vectors but are **experimental and not
independently reviewed** — see [SECURITY.md](../SECURITY.md).

### Native build and run (`mayura`)

`peacock build` and `peacock run` above are the Python reference. The native
driver `mayura` does the same job for protected source without Python or C. It
is the `सङ्कलक` compiler and the native `.बीज` container in one executable,
built by `tools/native-compiler.सूत्र` (seed-built) next to `sankalak`:

```bash
gzip -dc bootstrap/native/sankalak-linux-x86_64.gz > build/seed && chmod +x build/seed
build/seed tools/native-compiler.सूत्र -o build/native-compiler
build/native-compiler build/native          # writes build/native/sankalak and build/native/mayura
beej passphrase pass.txt                            # 256 random bits, owner-only file
kunchika keygen signing.key                         # owner-only keyfile

mayura build app.सूत्र -o app.बीज --key signing.key --passphrase-file pass.txt --sequence 5
mayura verify  app.बीज --passphrase-file pass.txt --trust signing.key
mayura run     app.बीज --passphrase-file pass.txt --trust signing.key -- argument
mayura compile app.बीज --passphrase-file pass.txt --trust signing.key -o app
```

`mayura build` checks the program with the compiler, collects the entry file
and every module that is not in the standard library, and seals them line by
line as a version 3 artifact. `verify`, `compile` and `run` authenticate the
artifact, decrypt it in memory and hand the source to the compiler directly;
the source is not written to disk. `run` compiles to an owner-only temporary
executable beside the artifact (or in `--work DIR`), starts it with the
arguments after `--`, returns its exit status and removes the file.
`--state FILE` remembers the highest sequence accepted for each artifact name
and refuses an older artifact afterwards; create the file with `beej state FILE`.

Exit status: 0 success, 1 artifact refused, 2 usage, compile or other error;
`run` returns the program's own status. Limits:

- `mayura run` works on the Windows targets as well (the runtime starts the
  compiled executable with `CreateProcessW`).
- `mayura` executes source. Artifacts written by `peacock build` hold the
  Python pipeline's compiled JSON and are refused with PE5017; rebuild them
  from source. `beej migrate` re-seals such an artifact as version 3 but does
  not make it runnable.
- `peacock run` does not read version 3.

See [security/beej-native.md](security/beej-native.md) for the format, the
`beej` tool and the limits of the protection.

## Grants and sandbox

Nothing is granted by default. On PE4001 (host has not granted capability) the CLI prints a hint: `hint: add --grant गणना` (or `सञ्चय/दृश्य/सञ्जाल`) with both Sanskrit and internal names.

```bash
./bin/peacock run app.सूत्र --grant सञ्चय
./bin/peacock run app.सूत्र --grant गणना --root ./sandbox
./bin/peacock run app.सूत्र --grant सञ्चय,गणना
./bin/peacock run app.सूत्र --grant दृश्य --present out/preview
```

`--root` defaults to the current directory. Paths in a program are resolved under
that root; escapes are rejected. The program itself must also declare the
capability in the function that uses it.

`--present DIR` attaches the static-web presentation backend: every
`चित्र.प्रदर्शय(चित्रपट्ट)` writes `frames/frame_NNNN.png`, updates `latest.png`
and `index.html`, and the run ends with `manifest.json`. The backend is a host
object; the VM only sees a native call. `दृश्य` grants presentation, not input.

```bash
./bin/peacock run examples/present.सूत्र --grant दृश्य --present out/preview
# stdout: presented 4 frames
# out/preview/manifest.json lists four 320x180 frames
```

`--serve PORT` attaches the HTTP host instead of writing files. The server is
available while the program runs; `--linger SECONDS` keeps the last frame
available afterwards (`-1` serves until interrupted). `--serve-host` defaults to
`127.0.0.1`; use `0.0.0.0` only for a deliberate container preview.

```bash
./bin/peacock run examples/present.सूत्र --grant दृश्य --serve 8099 --linger 30
# stderr: serving at http://127.0.0.1:8099/
# routes: /  /frame.png  /manifest.json  /healthz
```

`--present`, `--serve`, `--ui-serve` and `--window` are mutually exclusive
(exit 2). A port that cannot be bound is a host error. The HTTP hosts have no
authentication or TLS.

### Interactive UI and native window

`--ui-serve PORT` lazily attaches the interactive retained-UI host on the first
`दृश्य.प्रदर्शय`; `--serve-host` controls its bind address and `--linger` also
applies after completion. `--window` instead attaches the native X11 host and
requires a working `DISPLAY`. Both deliver events to `दृश्य.अग्रघटना`.

```bash
./bin/peacock run examples/ui_events.सूत्र --grant दृश्य --ui-serve 8080
./bin/peacock run examples/ui_events.सूत्र --grant दृश्य --window
```

### Host-configured LLM agent

`अभिकर्तृ.स्वायत्त` needs both source/host `सञ्जाल` authority and a provider
configured with `--llm-url URL --llm-model NAME`. The URL is an
OpenAI-compatible `/v1` base; remote HTTP is rejected in favour of HTTPS.
`--llm-key-env VAR` optionally reads the bearer key from that environment
variable. The key is not accepted as a source argument or included in traces.

```bash
./bin/peacock run examples/autonomous_agent.सूत्र --grant सञ्जाल \
  --llm-url http://127.0.0.1:8000/v1 --llm-model local-model
```

No provider is contacted unless the program actually invokes the agent. See
[the agent manual](ai-engine/agents.md) and [native AOT](native.md).

## Arguments

Arguments after `--` are passed to `प्रक्रिया.तर्कावली()`:

```bash
./bin/peacock run selfhost/tokenizer.सूत्र --grant सञ्चय -- examples/tour.सूत्र --dump
```

## Exit codes

| Code | Meaning |
|---:|---|
| 0 | success |
| 1 | compilation/grammar operation diagnostics or failing tests |
| 2 | usage error (bad extension, unknown grant/command) |
| 3 | runtime fault, capability denial, invalid artifact |
| 4 | internal compiler error (bug) |
| 5 | fuzzing found a crash |
| 130 | interrupted |

## Machine-readable output

`check --json`, `run --json`, `audit --json` and `bench --json` print stable JSON.
`run --report FILE` writes the last `TrainingReport` plus environment metadata.
For tooling compatibility, audit JSON retains stable internal capability/native IDs;
the human-readable audit and disassembly render their Sanskrit source spellings.

## Notes

* `.बीज` programs run without source; the image is re-verified.
* `check` on a `.pk`/`.peacock` file fails with a usage error: rename to `.सूत्र`.
* The CLI never downloads dependencies or compiler inputs. Network access occurs
  only for explicit server natives or an explicitly configured LLM provider.
  Credentials are read only from the variable named by `--llm-key-env`; do not
  put keys in source, command arguments or committed files.
