# Troubleshooting

Start by identifying your profile and exact version. A failed old release does not establish a main-branch regression. Check the [current CI evidence](Roadmap-and-Status.md); never bypass Windows protections for unsigned archives. Verify file hashes and run trusted programs only.

An installed OpenCL loader can report zero available platforms. Choose the CPU backend when no supported GPU or accelerator is available.

If native tests skip for missing cc, point PEACOCK_ZIG at zig.exe before launching unittest. For a mismatched seed inspect line endings and compare build/native/one.c with two.c.

[Home](Home.md) · [Getting Started](Getting-Started.md) · [CLI Reference](CLI-Reference.md)

## Installation & startup

**`./bin/peacock: Permission denied`**
```bash
chmod +x bin/peacock     # or run: bash bin/peacock version
```

**`Python 3.11 required` / syntax errors on import**
You're on an older Python. Check `python3 --version`; the reference CLI needs **3.11+** and has zero third-party runtime dependencies. Native builds/tests and optional assistant training have separate requirements.

**Windows**
Use `bin/peacock.cmd` for the reference CLI. For a published Windows native package use its matching executable; the separate standalone सङ्कलक compiler requires Linux x86-64.

## Capability errors

**`PE4001` — capability missing**
Two-sided check failed. A protected call needs *both*:
```text
अधिकार सञ्चय;              // inside the function body (not inherited by callees!)
```
```bash
./bin/peacock run app.सूत्र --grant सञ्चय   # and on the host
```

**`PE4006` — presentation refused**
You used `--present`/`दृश्य` without an attached backend or grant. Attach a
host backend, or write frames with `--grant सञ्चय --root .`.

**File not found inside sandbox**
Path resolved against `--root`, not your shell cwd. Pass `--root .` from the
repo root, or use paths under the sandbox root. Traversal/absolute-path escapes
are rejected by design — see [Security](Security.md).

## Compilation

**Empty list type error**
```text
स्थापय xs: सूची<पूर्णाङ्क> = [];   // annotation required
```

**`क्षिप` at runtime**
`throw` is catchable with `यत्न … गृह्ण`. Uncaught: the run exits non-zero with
a stack trace (function, line, column).

**Unicode/Devanagari looks mangled in your editor**
Files are UTF-8 with NFC-normalised identifiers. Ensure your editor saves UTF-8
(no BOM). VS Code grammar: `editors/vscode/`.

## Tests & CI

**Two tests skipped — is that a failure?**
No. In headless environments OpenCL device-parity and X11 open/draw/close tests
gate themselves off (documented in STATUS.md). Expected: `OK (skipped=2)`.

**Fuzz found a crash**
Re-run with the reported seed: `./bin/peacock fuzz --iterations N --seed S`.
Attach the JSON to a bug report (see issue templates).

## Performance

**Bench numbers differ from the README**
Benchmarks are machine-dependent. Reference machine: CPython 3.11.2, Linux
x86_64, 2 CPUs / 3.8 GiB. Re-measure on your hardware:
`./bin/peacock bench --json my-bench.json`.

## Grammar tool

**`व्याकरण` returns a controlled error**
Unknown sūtras, invalid pratyāhāras and unsupported sandhi boundaries *never*
guess — that's a feature. Check the ID (`1.1.1`–`8.4.68`) and valid pratyāhāra
form; search instead: `./bin/peacock व्याकरण अन्वेषय <term>`.

## Still stuck?

1. `./bin/peacock debug file.सूत्र --show-ir` for stage-by-stage diagnostics.
2. Search [existing issues](https://github.com/Raghav549/Peacock/issues).
3. Open a bug with the templates — include `peacock version` output and a
   minimal `.सूत्र` reproduction.

**Next:** [Contributing](Contributing.md) · [Home](Home.md)
