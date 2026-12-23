# सङ्कलक: self-hosted native compiler

`सङ्कलक/` compiles `.सूत्र` programs straight to static x86-64 Linux executables. The compiler and its runtime (memory manager, strings, lists, records, formatting, math, traps, files and a loopback server) are written in PEACOCK. The binaries use no C, libc, assembler or dynamic loader, and the compiler rebuilds itself byte for byte.

This is a third native path. The [direct PKB backend](direct.md) covers a smaller language profile and its compiler runs on the C VM. The [C AOT backend](native.md) emits C.

## Build

```sh
tools/native-compiler.sh build/sankalak
build/sankalak/sankalak examples/hello.सूत्र -o hello && ./hello
```

The build starts from a checked-in native seed, `bootstrap/native/sankalak-linux-x86_64.gz`, and needs only bash, gzip and coreutils. No C compiler or Python is used. `--c-seed` starts from `bootstrap/seed.c` with a C compiler instead and must end in the same bytes; `--from SANKALAK` starts from any earlier build. The script stops unless stage 1 reproduces itself and stage 2 equals stage 3.

To rebuild by hand:

```sh
cd सङ्कलक
../build/sankalak/sankalak --library ../bootstrap/library.inc --library ../bootstrap/grammar.inc --runtime ./ आदेशः.सूत्र -o sankalak-next
```

The compiler carries its own runtime modules (`आधार*.सूत्र`). `--runtime DIR/` reads them from a directory instead. Use it when you change them, otherwise the old text is linked.

Usage: `sankalak [--check] [--library BUNDLE.inc]... [--runtime DIR/] ENTRY.सूत्र [-o OUTPUT]`. Local modules are found beside the entry file, then in `peacock_modules/`. The standard library is built in. As with the C VM, compiled programs accept `--output FILE` (निर्गम), `--frames PREFIX` (चित्रावली), `--click X,Y` (स्पर्श) and `--listen` (श्रवणम्).

Only functions reachable from `मुख्य` are emitted, with their string data. On a 2-core x86-64 machine the compiler compiles itself in about 0.4 s using 125 MiB, and `hello.सूत्र` compiles in about 50 ms to a 10 KB binary.

## Runtime behaviour

- Memory is managed by a conservative mark-sweep collector. The heap is capped at half of physical memory (at least 256 MiB); running out fails with `PE4003`.
- Calls use a 64 MiB stack, about two million frames of a small recursive function; the Python VM allows 128 by default. Overflow fails with `PE4003`. There is no step limit.
- `गृह्ण` catches the same faults as the Python runtime (overflow, division by zero, bad index, math domain, failed assertion, I/O errors and `क्षिप`), with the same message text. Resource limits (`PE4003`) cannot be caught. `अन्ते` runs on every way out of its block.
- An uncaught fault prints `PE####: message` to stderr and exits with status 3. There is no stack trace.
- On random inputs, the `गणित` functions and float `**` were within 0.81 ulp of the exact value, except `द्विस्पर्शज्या` (`atan2`, 1.35 ulp). Results can differ from glibc in the last digit. Domain and range faults have the same codes and messages as the Python runtime.
- `विह्वल` cannot be caught and does not run `अन्ते`; like a failed native call it prints `PE4011: message` and exits with status 3.
- **There is no sandbox.** `अधिकार` is checked at compile time only. A compiled program can read and write anything its user can: there are no run-time grants and no filesystem root. The server binds to 127.0.0.1 only and needs `--listen`.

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

- 35 of the 174 native functions in the Python catalog, listed by their English identifiers:
  - global: `tensor`
  - colour: `srgb`, `oklab`, `mix`, `lighten`, `darken`, `rotate_hue`, `complement`, `luminance`, `contrast`, `palette`, `adapt`, `tone_map`
  - agent: `facts`; gpu: `backends`, `multiply`, `relu`
  - nn: `cross_entropy`, `dataset`, `train`, `accuracy`, `loss`, `predict`, `conv2d`, `solve`, `save`, `load`

## व्याकरण natives in सङ्कलक

All twelve व्याकरण natives that were missing are now PEACOCK functions in `bootstrap/portable/व्याकरण.सूत्र`, bundled through `bootstrap/library.inc`: `व्याकरण.अन्वेषय` (`search`, 1 or 2 arguments), `व्याकरण.अधिकारविवरण` (`adhikara_info`), `व्याकरण.साहित्य` (`literature`), `व्याकरण.धातुरूपावली` (`conjugation_table`, 1 or 2 arguments), `व्याकरण.समासप्रकार` (`samasa_type`), `व्याकरण.कारकविवरण` (`karaka_info`), `व्याकरण.कारकसूची` (`karaka_list`), `व्याकरण.प्रकृतिविभाग` (`prakriti_vibhaga`), `व्याकरण.संधिविच्छेद` (`viccheda`), `व्याकरण.संधिसत्यापन` (`sandhi_validate`), `व्याकरण.वाक्यसाधुत्व` (`validation_sentence`) and `व्याकरण.नियमप्रयोग` (`rule_apply`). They read the existing embedded tables; `अधिकारविवरण` also reads the new `अधिकारकोशः` table generated by `tools/embed_grammar.py` from the same corpus. `नियमप्रयोग` applies the requested rules in textual order, sapāda before tripādī, and writes the same trace, result and conflict list as the Python engine for the directly executable rules (the Python operations that read `left`/`right` from a context never receive one through this call, so those rules leave the form unchanged in both implementations). Compiled programs, the Python VM and the C VM give the same results and fault messages; `tests.integration.test_sankalak` checks the compiled output against the Python VM. Named arguments to these module functions work in सङ्कलक and the Python VM; the C VM's bootstrap compiler (`bootstrap/compiler.सूत्र`) does not accept named arguments for module functions.
  - ui: `link`, `grid`, `bounds`, `to_html`, `post_event`, `pending_events`, `set_enabled`, `focus`
- Some signatures differ, following the C backend: `colour.oklch`, `graphics.save`, `server.respond`, `nn.parameter`, `nn.max_abs_diff`, `scene3d.rotate` and `scene3d.material` take different arguments, and `ui.next_event` needs `अधिकार दृश्य`.
- Some natives require arguments that are optional in Python.
- `उपयोग` with a dotted path or a `रूपेण` alias.
- The `\0` and `\u{…}` string escapes. Exponents and `0x`/`0b`/`0o` literals are also rejected, as in `--strict-source`.
- `आयाम<…>` type annotations outside `प्रतिमान`, and arithmetic operators on tensors (`अ + अ`, `अ * २.०`).
- `प्रतिमान` and `अभ्यास` must follow the layout of the examples: the same sections and options in the same order, without `,` or `;` between them.
- `अन्तर्भूत` and `सूचकाङ्क` on a list of lists or records fail at run time with `PE4006`; Python compares them by value.
- `प्रक्रिया.खण्डम्` and `प्रक्रिया.स्थापनम्` are VM internals, so `bootstrap/control.सूत्र` does not compile.
- Linux x86-64 only, without debug information.

## Graphics natives in सङ्कलक

`चित्र.शुद्धय` (`clear`, 2 arguments), `चित्र.रेखा` (`line`, 7 arguments) and `चित्र.प्रभा` (`glow`, 5 arguments) are PEACOCK functions in `bootstrap/portable/चित्र.सूत्र`. They draw on the compiled canvas (`चित्रफलम्`), which stores packed sRGB bytes, not the Python float RGBA canvas. `शुद्धय` fills the canvas with one colour (like `पूरय`), `रेखा` anti-aliases a thick segment with 4×4 coverage and mixes it into the existing pixels, and `प्रभा` adds a squared radial falloff within its radius. Compiled programs and the C VM give the same pixels; the output differs from the Python VM's canvas, which has a different pixel model and alpha compositing.

## Verification

`python3 -m unittest tests.integration.test_sankalak` builds the compiler from the seed and checks the fixed point, the static ELF layout, behaviour against the C VM and the Python implementation, garbage collection, traps and math precision. All 24 top-level examples compile. With their output files, 23 match the C VM byte for byte; `spiral` differs only in the 14th digit of its final loss. `website/site.सूत्र` writes byte-identical pages to the Python implementation.
